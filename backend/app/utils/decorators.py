from functools import wraps
from flask_jwt_extended import get_jwt, get_jwt_identity, verify_jwt_in_request
from app.extensions import db
from app.models import User
from app.utils.validators import error_response


def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        claims = get_jwt()
        user_id = int(get_jwt_identity())
        user = db.session.get(User, user_id)
        if not user or not user.is_active or user.role != "admin" or claims.get("role") != "admin":
            return error_response("Admin access required.", status=403, code="FORBIDDEN")
        return fn(*args, **kwargs)

    return wrapper


def customer_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        user_id = int(get_jwt_identity())
        user = db.session.get(User, user_id)
        if not user or not user.is_active:
            return error_response("Account is inactive or not found.", status=401, code="UNAUTHORIZED")
        return fn(*args, **kwargs)

    return wrapper


def get_optional_user():
    try:
        verify_jwt_in_request(optional=True)
        identity = get_jwt_identity()
        if identity is None:
            return None
        user = db.session.get(User, int(identity))
        if user and user.is_active:
            return user
    except Exception:
        return None
    return None
