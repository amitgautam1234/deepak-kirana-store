import secrets
from flask import Blueprint, request
from app.extensions import db
from app.models import Cart, CartItem, Product
from app.services.pricing import calculate_cart_summary, validate_coupon
from app.utils.decorators import get_optional_user
from app.utils.validators import error_response, success_response

cart_bp = Blueprint("cart", __name__, url_prefix="/api/cart")


def get_or_create_cart(create_if_missing=True):
    user = get_optional_user()
    if user:
        cart = Cart.query.filter_by(user_id=user.id).first()
        if not cart and create_if_missing:
            cart = Cart(user_id=user.id)
            db.session.add(cart)
            db.session.flush()
        return cart, None

    session_id = (request.headers.get("X-Cart-Session") or "").strip()
    if not session_id:
        if not create_if_missing:
            return None, None
        session_id = f"guest_{secrets.token_hex(12)}"

    cart = Cart.query.filter_by(session_id=session_id, user_id=None).first()
    if not cart and create_if_missing:
        cart = Cart(session_id=session_id)
        db.session.add(cart)
        db.session.flush()
    return cart, session_id


def _serialize_cart(cart: Cart | None, session_id: str | None = None):
    items = cart.items if cart else []
    coupon_code = cart.coupon_code if cart else None
    summary = calculate_cart_summary(items, coupon_code=coupon_code)
    public_summary = {k: v for k, v in summary.items() if not k.startswith("_")}
    return {
        "cart_id": cart.id if cart else None,
        "session_id": session_id or (cart.session_id if cart else None),
        "items": [item.to_dict() for item in items],
        "summary": public_summary,
    }


@cart_bp.route("", methods=["GET"])
def get_cart():
    cart, session_id = get_or_create_cart(create_if_missing=False)
    return success_response(data=_serialize_cart(cart, session_id))


@cart_bp.route("/items", methods=["POST"])
def add_cart_item():
    data = request.get_json(silent=True) or {}
    product_id = data.get("product_id")
    quantity = data.get("quantity", 1)

    if not product_id or not isinstance(quantity, int) or quantity < 1:
        return error_response("Valid product_id and positive integer quantity are required.", 400)

    product = db.session.get(Product, int(product_id))
    if not product or not product.is_available:
        return error_response("Product is unavailable.", 404)
    if product.stock_quantity <= 0:
        return error_response(f"{product.name} is currently out of stock.", 400)

    cart, session_id = get_or_create_cart(create_if_missing=True)
    item = CartItem.query.filter_by(cart_id=cart.id, product_id=product.id).first()
    new_qty = (item.quantity + quantity) if item else quantity

    if new_qty > product.stock_quantity:
        return error_response(
            f"Only {product.stock_quantity} unit(s) of {product.name} available in stock.", 400
        )

    if item:
        item.quantity = new_qty
    else:
        item = CartItem(cart_id=cart.id, product_id=product.id, quantity=new_qty)
        db.session.add(item)

    db.session.commit()
    db.session.refresh(cart)
    return success_response(
        data=_serialize_cart(cart, session_id),
        message=f"Added {product.name} to cart.",
        status=201,
    )


@cart_bp.route("/items/<int:item_id>", methods=["PATCH"])
def update_cart_item(item_id):
    data = request.get_json(silent=True) or {}
    quantity = data.get("quantity")
    if not isinstance(quantity, int):
        return error_response("Quantity must be an integer.", 400)

    cart, session_id = get_or_create_cart(create_if_missing=False)
    if not cart:
        return error_response("Cart not found.", 404)

    item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first()
    if not item:
        return error_response("Cart item not found.", 404)

    if quantity <= 0:
        db.session.delete(item)
        db.session.commit()
        db.session.refresh(cart)
        return success_response(data=_serialize_cart(cart, session_id), message="Item removed.")

    if not item.product or not item.product.is_available or quantity > item.product.stock_quantity:
        avail = item.product.stock_quantity if item.product else 0
        return error_response(f"Only {avail} unit(s) available in stock.", 400)

    item.quantity = quantity
    db.session.commit()
    db.session.refresh(cart)
    return success_response(data=_serialize_cart(cart, session_id), message="Cart updated.")


@cart_bp.route("/items/<int:item_id>", methods=["DELETE"])
def remove_cart_item(item_id):
    cart, session_id = get_or_create_cart(create_if_missing=False)
    if not cart:
        return error_response("Cart not found.", 404)

    item = CartItem.query.filter_by(id=item_id, cart_id=cart.id).first()
    if not item:
        return error_response("Cart item not found.", 404)

    db.session.delete(item)
    db.session.commit()
    db.session.refresh(cart)
    return success_response(data=_serialize_cart(cart, session_id), message="Item removed from cart.")


@cart_bp.route("", methods=["DELETE"])
def clear_cart():
    cart, session_id = get_or_create_cart(create_if_missing=False)
    if cart:
        for item in list(cart.items):
            db.session.delete(item)
        cart.coupon_code = None
        db.session.commit()
        db.session.refresh(cart)
    return success_response(data=_serialize_cart(cart, session_id), message="Cart cleared.")


@cart_bp.route("/coupon", methods=["POST"])
def apply_coupon():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    if not code:
        return error_response("Coupon code is required.", 400)

    cart, session_id = get_or_create_cart(create_if_missing=False)
    if not cart or not cart.items:
        return error_response("Add items to your cart before applying a coupon.", 400)

    summary = calculate_cart_summary(cart.items)
    coupon, discount, err = validate_coupon(code, summary["_decimals"]["subtotal"])
    if err:
        return error_response(err, 400)

    cart.coupon_code = coupon.code
    db.session.commit()
    db.session.refresh(cart)
    return success_response(
        data=_serialize_cart(cart, session_id),
        message=f"Coupon {coupon.code} applied! You saved Rs. {float(discount):.2f}.",
    )


@cart_bp.route("/coupon", methods=["DELETE"])
def remove_coupon():
    cart, session_id = get_or_create_cart(create_if_missing=False)
    if cart:
        cart.coupon_code = None
        db.session.commit()
        db.session.refresh(cart)
    return success_response(data=_serialize_cart(cart, session_id), message="Coupon removed.")
