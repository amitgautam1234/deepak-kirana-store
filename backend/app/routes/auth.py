import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from flask import Blueprint, current_app, request
from flask_jwt_extended import create_access_token, get_jwt_identity, jwt_required
from app.extensions import db, limiter
from app.models import Cart, CartItem, CustomerProfile, User
from app.services.email_service import create_email_outbox, enqueue_outbox_emails
from app.utils.decorators import customer_required
from app.utils.validators import error_response, is_valid_email, is_valid_phone, success_response

auth_bp = Blueprint("auth", __name__, url_prefix="/api/auth")


def _merge_guest_cart(user: User, session_id: str | None):
    if not session_id:
        return
    guest_cart = Cart.query.filter_by(session_id=session_id, user_id=None).first()
    if not guest_cart or not guest_cart.items:
        return
    user_cart = Cart.query.filter_by(user_id=user.id).first()
    if not user_cart:
        guest_cart.user_id = user.id
        guest_cart.session_id = None
        return
    existing_by_prod = {item.product_id: item for item in user_cart.items}
    for g_item in list(guest_cart.items):
        if g_item.product_id in existing_by_prod:
            existing_by_prod[g_item.product_id].quantity += g_item.quantity
        else:
            db.session.add(
                CartItem(
                    cart_id=user_cart.id,
                    product_id=g_item.product_id,
                    quantity=g_item.quantity,
                )
            )
    if guest_cart.coupon_code and not user_cart.coupon_code:
        user_cart.coupon_code = guest_cart.coupon_code
    db.session.delete(guest_cart)


@auth_bp.route("/register", methods=["POST"])
@limiter.limit("10 per minute")
def register():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    password = data.get("password") or ""

    if len(name) < 2:
        return error_response("Please provide your full name (at least 2 characters).", 400)
    if not is_valid_email(email):
        return error_response("Please provide a valid email address.", 400)
    if phone and not is_valid_phone(phone):
        return error_response("Please provide a valid 10-digit mobile number.", 400)
    if len(password) < 6:
        return error_response("Password must be at least 6 characters long.", 400)

    if User.query.filter_by(email=email).first():
        return error_response("An account with this email already exists.", 409)

    user = User(name=name, email=email, phone=phone or None, role="customer", is_active=True)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()

    db.session.add(CustomerProfile(user_id=user.id))

    session_id = request.headers.get("X-Cart-Session") or data.get("cart_session_id")
    _merge_guest_cart(user, session_id)

    ob = create_email_outbox(
        event_type="customer_welcome",
        recipient_email=user.email,
        subject=f"Welcome to {current_app.config.get('STORE_NAME', 'Deepak Kirana Store')}!",
        template_name="welcome",
        context={"customer_name": user.name},
        idempotency_key=f"welcome:{user.id}",
    )
    db.session.commit()

    if ob:
        enqueue_outbox_emails([ob.id])

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return success_response(
        data={"user": user.to_dict(), "access_token": token},
        message="Account created successfully.",
        status=201,
    )


@auth_bp.route("/login", methods=["POST"])
@limiter.limit("15 per minute")
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return error_response("Invalid email or password.", 401)
    if not user.is_active:
        return error_response("Your account has been deactivated. Contact store support.", 403)

    session_id = request.headers.get("X-Cart-Session") or data.get("cart_session_id")
    if user.role == "customer":
        _merge_guest_cart(user, session_id)
        db.session.commit()

    token = create_access_token(identity=str(user.id), additional_claims={"role": user.role})
    return success_response(
        data={"user": user.to_dict(), "access_token": token},
        message="Logged in successfully.",
    )


@auth_bp.route("/admin/login", methods=["POST"])
@limiter.limit("10 per minute")
def admin_login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    user = User.query.filter_by(email=email, role="admin").first()
    if not user or not user.check_password(password):
        return error_response("Invalid admin credentials.", 401)
    if not user.is_active:
        return error_response("Admin account is inactive.", 403)

    token = create_access_token(identity=str(user.id), additional_claims={"role": "admin"})
    return success_response(
        data={"user": user.to_dict(), "access_token": token},
        message="Admin login successful.",
    )


@auth_bp.route("/me", methods=["GET"])
@customer_required
def me():
    user = db.session.get(User, int(get_jwt_identity()))
    data = user.to_dict()
    if user.customer_profile:
        data["profile"] = user.customer_profile.to_dict()
    if user.admin_profile:
        data["admin_profile"] = user.admin_profile.to_dict()
    return success_response(data={"user": data})


@auth_bp.route("/password-reset/request", methods=["POST"])
@limiter.limit("5 per minute")
def request_password_reset():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    if not is_valid_email(email):
        return error_response("Please provide a valid email address.", 400)

    user = User.query.filter_by(email=email).first()
    if user and user.is_active:
        raw_token = secrets.token_urlsafe(32)
        token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
        user.reset_token_hash = token_hash
        user.reset_token_expires_at = datetime.now(timezone.utc) + timedelta(hours=1)

        reset_url = f"{current_app.config.get('FRONTEND_URL', 'http://localhost:8080')}/reset-password?token={raw_token}"
        ob = create_email_outbox(
            event_type="password_reset",
            recipient_email=user.email,
            subject="Password Reset Request - Deepak Kirana Store",
            template_name="password_reset",
            context={
                "customer_name": user.name,
                "reset_url": reset_url,
                "reset_token": raw_token,
            },
        )
        db.session.commit()
        if ob:
            enqueue_outbox_emails([ob.id])

    return success_response(
        message="If an account with that email exists, password reset instructions have been sent."
    )


@auth_bp.route("/password-reset/confirm", methods=["POST"])
@limiter.limit("10 per minute")
def confirm_password_reset():
    data = request.get_json(silent=True) or {}
    raw_token = (data.get("token") or "").strip()
    new_password = data.get("new_password") or ""

    if not raw_token or len(new_password) < 6:
        return error_response("Valid reset token and new password (min 6 chars) are required.", 400)

    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    user = User.query.filter_by(reset_token_hash=token_hash).first()
    if not user or not user.reset_token_expires_at:
        return error_response("Invalid or expired reset token.", 400)

    exp = user.reset_token_expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        return error_response("Reset token has expired. Please request a new one.", 400)

    user.set_password(new_password)
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    db.session.commit()
    return success_response(message="Password updated successfully. You can now log in.")


@auth_bp.route("/change-password", methods=["POST"])
@jwt_required()
def change_password():
    data = request.get_json(silent=True) or {}
    current_password = data.get("current_password") or ""
    new_password = data.get("new_password") or ""

    if len(new_password) < 6:
        return error_response("New password must be at least 6 characters.", 400)

    user = db.session.get(User, int(get_jwt_identity()))
    if not user or not user.check_password(current_password):
        return error_response("Current password is incorrect.", 400)

    user.set_password(new_password)
    db.session.commit()
    return success_response(message="Password changed successfully.")
