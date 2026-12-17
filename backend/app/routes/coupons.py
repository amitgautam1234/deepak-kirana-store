from datetime import datetime, timezone
from decimal import Decimal
from flask import Blueprint, request
from app.models import Coupon
from app.services.pricing import validate_coupon
from app.utils.validators import error_response, success_response

coupons_bp = Blueprint("coupons", __name__, url_prefix="/api/coupons")


@coupons_bp.route("/active", methods=["GET"])
def active_coupons():
    now = datetime.now(timezone.utc)
    coupons = Coupon.query.filter_by(is_active=True).order_by(Coupon.min_order_amount.asc()).all()
    valid = []
    for c in coupons:
        if c.expires_at:
            exp = c.expires_at if c.expires_at.tzinfo else c.expires_at.replace(tzinfo=timezone.utc)
            if exp < now:
                continue
        if c.usage_limit is not None and c.used_count >= c.usage_limit:
            continue
        valid.append(c.to_dict())
    return success_response(data=valid)


@coupons_bp.route("/validate", methods=["POST"])
def check_coupon():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    subtotal = Decimal(str(data.get("subtotal") or 0))
    coupon, discount, err = validate_coupon(code, subtotal)
    if err:
        return error_response(err, 400)
    return success_response(
        data={
            "coupon": coupon.to_dict(),
            "discount_amount": float(discount),
        }
    )
