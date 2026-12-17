import os
from pathlib import Path
from flask import Flask, send_from_directory
from flask_cors import CORS
from app.config import CONFIG_MAP
from app.extensions import db, jwt, limiter, mail, migrate
from app.tasks.celery_init import init_celery
from app.utils.validators import error_response


def create_app(config_name: str | None = None) -> Flask:
    env_name = config_name or os.environ.get("FLASK_ENV", "development")
    config_cls = CONFIG_MAP.get(env_name, CONFIG_MAP["development"])

    frontend_dist = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
    app = Flask(
        __name__,
        static_folder="static",
        static_url_path="/static",
        template_folder="templates",
    )
    app.config.from_object(config_cls)

    # Enforce PostgreSQL in production (never SQLite)
    if env_name == "production" and app.config["SQLALCHEMY_DATABASE_URI"].startswith("sqlite"):
        raise RuntimeError(
            "SQLite is not permitted in production. Configure DATABASE_URL for PostgreSQL."
        )

    # Initialize extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    mail.init_app(app)
    limiter.init_app(app)
    CORS(
        app,
        resources={r"/api/*": {"origins": app.config.get("CORS_ORIGINS", ["*"])}},
        supports_credentials=True,
    )
    init_celery(app)

    # Ensure models are imported for SQLAlchemy & Flask-Migrate
    with app.app_context():
        from app import models  # noqa: F401

    # Register blueprints
    from app.routes.admin import admin_bp
    from app.routes.auth import auth_bp
    from app.routes.cart import cart_bp
    from app.routes.categories import categories_bp
    from app.routes.checkout import checkout_bp
    from app.routes.contact import contact_bp
    from app.routes.coupons import coupons_bp
    from app.routes.customers import customers_bp
    from app.routes.health import health_bp
    from app.routes.orders import orders_bp
    from app.routes.products import products_bp

    for bp in (
        health_bp,
        auth_bp,
        categories_bp,
        products_bp,
        cart_bp,
        coupons_bp,
        checkout_bp,
        orders_bp,
        customers_bp,
        contact_bp,
        admin_bp,
    ):
        app.register_blueprint(bp)

    # JWT error handlers
    @jwt.unauthorized_loader
    def _jwt_missing(reason):
        return error_response("Authentication token is required.", 401, code="UNAUTHORIZED")

    @jwt.invalid_token_loader
    def _jwt_invalid(reason):
        return error_response("Invalid authentication token.", 401, code="INVALID_TOKEN")

    @jwt.expired_token_loader
    def _jwt_expired(jwt_header, jwt_payload):
        return error_response("Session expired. Please log in again.", 401, code="TOKEN_EXPIRED")

    # Generic JSON error handlers for /api/*
    @app.errorhandler(404)
    def _handle_404(err):
        return error_response("Resource not found.", 404, code="NOT_FOUND")

    @app.errorhandler(429)
    def _handle_429(err):
        return error_response("Too many requests. Please slow down and try again.", 429, code="RATE_LIMITED")

    @app.errorhandler(500)
    def _handle_500(err):
        return error_response("An unexpected server error occurred.", 500, code="SERVER_ERROR")

    # Serve Vue 2 production build if present
    if frontend_dist.exists():
        @app.route("/", defaults={"path": ""})
        @app.route("/<path:path>")
        def serve_spa(path):
            if path.startswith("api/") or path.startswith("static/"):
                return error_response("Endpoint not found.", 404)
            target = frontend_dist / path
            if path and target.is_file():
                return send_from_directory(str(frontend_dist), path)
            return send_from_directory(str(frontend_dist), "index.html")

    return app
