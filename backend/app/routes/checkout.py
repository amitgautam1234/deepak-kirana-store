from flask import Blueprint, request
from app.routes.cart import get_or_create_cart
from app.services.order_service import OrderServiceError, create_order_from_cart
from app.utils.decorators import get_optional_user
from app.utils.validators import (
    error_response,
    is_valid_email,
    is_valid_phone,
    is_valid_pincode,
    success_response,
)

checkout_bp = Blueprint("checkout", __name__, url_prefix="/api/checkout")


@checkout_bp.route("", methods=["POST"])
def place_order():
    data = request.get_json(silent=True) or {}
    user = get_optional_user()
    cart, _ = get_or_create_cart(create_if_missing=False)

    customer_name = (data.get("customer_name") or (user.name if user else "")).strip()
    customer_phone = (data.get("customer_phone") or (user.phone if user else "") or "").strip()
    customer_email = (data.get("customer_email") or (user.email if user else "") or "").strip()
    delivery_address = (data.get("delivery_address") or "").strip()
    landmark = (data.get("landmark") or "").strip()
    pincode = (data.get("pincode") or "").strip()
    delivery_instructions = (data.get("delivery_instructions") or "").strip()
    payment_method = (data.get("payment_method") or "COD").strip().upper()
    coupon_code = data.get("coupon_code")
    idempotency_key = (
        request.headers.get("X-Idempotency-Key") or data.get("idempotency_key") or ""
    ).strip() or None

    errors = {}
    if len(customer_name) < 2:
        errors["customer_name"] = "Customer name is required."
    if not is_valid_phone(customer_phone):
        errors["customer_phone"] = "Valid 10-digit mobile number is required."
    if customer_email and not is_valid_email(customer_email):
        errors["customer_email"] = "Please provide a valid email address."
    if len(delivery_address) < 8:
        errors["delivery_address"] = "Complete delivery address is required."
    if not is_valid_pincode(pincode):
        errors["pincode"] = "Valid 6-digit pincode is required."
    if payment_method not in ("COD",):
        errors["payment_method"] = "Currently Cash on Delivery (COD) is supported."

    if errors:
        return error_response("Please correct the highlighted checkout fields.", 400, errors=errors)

    try:
        order, created = create_order_from_cart(
            cart=cart,
            user=user,
            customer_name=customer_name,
            customer_phone=customer_phone,
            customer_email=customer_email or None,
            delivery_address=delivery_address,
            landmark=landmark or None,
            pincode=pincode,
            delivery_instructions=delivery_instructions or None,
            payment_method=payment_method,
            coupon_code=coupon_code,
            idempotency_key=idempotency_key,
        )
    except OrderServiceError as exc:
        return error_response(exc.message, exc.status_code)

    return success_response(
        data=order.to_dict(include_items=True),
        message="Order placed successfully!" if created else "Order already processed.",
        status=201 if created else 200,
    )
