from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from flask import current_app
from app.models import Coupon


def _round_money(val) -> Decimal:
    return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def validate_coupon(code: str, subtotal: Decimal):
    """Validate a coupon code against subtotal. Returns (coupon, discount_amount, error_message)."""
    if not code:
        return None, Decimal("0.00"), None

    normalized = code.strip().upper()
    coupon = Coupon.query.filter_by(code=normalized).first()
    if not coupon or not coupon.is_active:
        return None, Decimal("0.00"), "Invalid or inactive coupon code."

    now = datetime.now(timezone.utc)
    if coupon.expires_at:
        exp = coupon.expires_at
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        if exp < now:
            return None, Decimal("0.00"), "This coupon has expired."

    if coupon.usage_limit is not None and coupon.used_count >= coupon.usage_limit:
        return None, Decimal("0.00"), "This coupon has reached its usage limit."

    min_order = _round_money(coupon.min_order_amount or 0)
    if subtotal < min_order:
        return (
            None,
            Decimal("0.00"),
            f"Minimum order amount of Rs. {float(min_order):.0f} required for coupon {normalized}.",
        )

    if coupon.discount_type == "percent":
        discount = _round_money((subtotal * Decimal(str(coupon.discount_value))) / Decimal("100"))
        if coupon.max_discount_amount is not None:
            max_disc = _round_money(coupon.max_discount_amount)
            discount = min(discount, max_disc)
    else:
        discount = _round_money(coupon.discount_value)

    discount = min(discount, subtotal)
    return coupon, discount, None


def calculate_cart_summary(cart_items, coupon_code=None):
    """Backend authoritative pricing calculator. Never trusts frontend totals."""
    min_order_amount = _round_money(current_app.config.get("MIN_ORDER_AMOUNT", 99))
    free_delivery_threshold = _round_money(current_app.config.get("FREE_DELIVERY_THRESHOLD", 499))
    base_delivery_charge = _round_money(current_app.config.get("DELIVERY_CHARGE", 29))

    subtotal = Decimal("0.00")
    mrp_total = Decimal("0.00")
    item_count = 0
    stock_issues = []

    for item in cart_items:
        prod = item.product
        if not prod:
            continue
        qty = int(item.quantity)
        selling = _round_money(prod.selling_price)
        original = _round_money(prod.original_price)
        subtotal += selling * qty
        mrp_total += original * qty
        item_count += qty

        if not prod.is_available or prod.stock_quantity <= 0:
            stock_issues.append(f"{prod.name} is currently out of stock.")
        elif prod.stock_quantity < qty:
            stock_issues.append(
                f"Only {prod.stock_quantity} unit(s) of {prod.name} available."
            )

    subtotal = _round_money(subtotal)
    mrp_total = _round_money(mrp_total)
    product_savings = _round_money(max(mrp_total - subtotal, Decimal("0.00")))

    coupon, coupon_discount, coupon_error = validate_coupon(coupon_code, subtotal)
    applied_coupon = coupon.code if coupon else None

    discounted_subtotal = _round_money(max(subtotal - coupon_discount, Decimal("0.00")))

    if item_count == 0:
        delivery_charge = Decimal("0.00")
    elif discounted_subtotal >= free_delivery_threshold:
        delivery_charge = Decimal("0.00")
    else:
        delivery_charge = base_delivery_charge

    grand_total = _round_money(discounted_subtotal + delivery_charge)
    meets_minimum_order = subtotal >= min_order_amount if item_count > 0 else False
    amount_for_free_delivery = _round_money(
        max(free_delivery_threshold - discounted_subtotal, Decimal("0.00"))
    )

    return {
        "item_count": item_count,
        "mrp_total": float(mrp_total),
        "subtotal": float(subtotal),
        "product_savings": float(product_savings),
        "coupon_code": applied_coupon,
        "coupon_discount": float(coupon_discount),
        "coupon_error": coupon_error,
        "delivery_charge": float(delivery_charge),
        "total_amount": float(grand_total),
        "total_savings": float(_round_money(product_savings + coupon_discount)),
        "min_order_amount": float(min_order_amount),
        "free_delivery_threshold": float(free_delivery_threshold),
        "meets_minimum_order": meets_minimum_order,
        "amount_for_free_delivery": float(amount_for_free_delivery),
        "stock_issues": stock_issues,
        "_decimals": {
            "subtotal": subtotal,
            "discount_amount": coupon_discount,
            "delivery_charge": delivery_charge,
            "total_amount": grand_total,
        },
        "_coupon": coupon,
    }
