import redis
from flask import Blueprint, current_app
from sqlalchemy import text
from app.extensions import db
from app.utils.validators import success_response

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.route("/health", methods=["GET"])
def health_check():
    db_ok = False
    redis_ok = False

    try:
        db.session.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False

    try:
        r = redis.from_url(
            current_app.config.get("REDIS_URL", "redis://localhost:6379/0"),
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        redis_ok = bool(r.ping())
    except Exception:
        redis_ok = False

    status_code = 200 if db_ok else 503
    return success_response(
        data={
            "status": "healthy" if db_ok else "degraded",
            "database": "ok" if db_ok else "error",
            "redis": "ok" if redis_ok else "unavailable",
            "store": current_app.config.get("STORE_NAME", "Deepak Kirana Store"),
        },
        status=status_code,
    )
