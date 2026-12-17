from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity
from app.extensions import db
from app.models import Address, Notification, User
from app.utils.decorators import customer_required
from app.utils.validators import error_response, is_valid_phone, is_valid_pincode, success_response

customers_bp = Blueprint("customers", __name__, url_prefix="/api/customers")


@customers_bp.route("/profile", methods=["GET"])
@customer_required
def get_profile():
    user = db.session.get(User, int(get_jwt_identity()))
    data = user.to_dict()
    data["profile"] = user.customer_profile.to_dict() if user.customer_profile else None
    data["addresses"] = [a.to_dict() for a in user.addresses.order_by(Address.is_default.desc()).all()]
    return success_response(data=data)


@customers_bp.route("/profile", methods=["PUT", "PATCH"])
@customer_required
def update_profile():
    user = db.session.get(User, int(get_jwt_identity()))
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or user.name).strip()
    phone = (data.get("phone") if "phone" in data else user.phone) or ""
    phone = phone.strip()

    if len(name) < 2:
        return error_response("Name must be at least 2 characters.", 400)
    if phone and not is_valid_phone(phone):
        return error_response("Please provide a valid mobile number.", 400)

    user.name = name
    user.phone = phone or None
    db.session.commit()
    return success_response(data=user.to_dict(), message="Profile updated successfully.")


@customers_bp.route("/addresses", methods=["GET"])
@customer_required
def list_addresses():
    user_id = int(get_jwt_identity())
    addresses = (
        Address.query.filter_by(user_id=user_id)
        .order_by(Address.is_default.desc(), Address.created_at.desc())
        .all()
    )
    return success_response(data=[a.to_dict() for a in addresses])


@customers_bp.route("/addresses", methods=["POST"])
@customer_required
def add_address():
    user_id = int(get_jwt_identity())
    data = request.get_json(silent=True) or {}
    full_name = (data.get("full_name") or "").strip()
    phone = (data.get("phone") or "").strip()
    address_line = (data.get("address_line") or "").strip()
    pincode = (data.get("pincode") or "").strip()

    if len(full_name) < 2 or not is_valid_phone(phone) or len(address_line) < 6 or not is_valid_pincode(pincode):
        return error_response("Valid full name, phone, address line, and 6-digit pincode are required.", 400)

    is_default = bool(data.get("is_default", False))
    if is_default:
        Address.query.filter_by(user_id=user_id, is_default=True).update({"is_default": False})

    addr = Address(
        user_id=user_id,
        label=(data.get("label") or "Home").strip()[:50],
        full_name=full_name,
        phone=phone,
        address_line=address_line,
        landmark=(data.get("landmark") or "").strip() or None,
        city=(data.get("city") or "").strip() or None,
        state=(data.get("state") or "").strip() or None,
        pincode=pincode,
        is_default=is_default,
    )
    db.session.add(addr)
    db.session.commit()
    return success_response(data=addr.to_dict(), message="Address saved.", status=201)


@customers_bp.route("/addresses/<int:addr_id>", methods=["DELETE"])
@customer_required
def delete_address(addr_id):
    user_id = int(get_jwt_identity())
    addr = Address.query.filter_by(id=addr_id, user_id=user_id).first()
    if not addr:
        return error_response("Address not found.", 404)
    db.session.delete(addr)
    db.session.commit()
    return success_response(message="Address deleted.")


@customers_bp.route("/notifications", methods=["GET"])
@customer_required
def customer_notifications():
    user_id = int(get_jwt_identity())
    notifs = (
        Notification.query.filter_by(user_id=user_id)
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    return success_response(data=[n.to_dict() for n in notifs])
