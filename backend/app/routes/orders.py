from flask import Blueprint, request
from flask_jwt_extended import get_jwt_identity
from app.extensions import db
from app.models import Order, User
from app.services.order_service import OrderServiceError, cancel_order
from app.utils.decorators import customer_required, get_optional_user
from app.utils.validators import error_response, success_response

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


@orders_bp.route("", methods=["GET"])
@customer_required
def list_my_orders():
    user_id = int(get_jwt_identity())
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 10, type=int), 1), 50)

    pagination = (
        Order.query.filter_by(user_id=user_id)
        .order_by(Order.created_at.desc())
        .paginate(page=page, per_page=per_page, error_out=False)
    )
    return success_response(
        data=[o.to_dict(include_items=True) for o in pagination.items],
        meta={
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        },
    )


@orders_bp.route("/<string:order_ref>", methods=["GET"])
def get_order_detail(order_ref):
    user = get_optional_user()
    if order_ref.isdigit():
        order = db.session.get(Order, int(order_ref))
    else:
        order = Order.query.filter_by(order_number=order_ref.strip().upper()).first()

    if not order:
        return error_response("Order not found.", 404)

    # Allow access if: admin, owning customer, or guest lookup by order_number + phone query param
    if user and user.role == "admin":
        return success_response(data=order.to_dict(include_items=True))
    if user and order.user_id == user.id:
        return success_response(data=order.to_dict(include_items=True))

    phone = (request.args.get("phone") or "").strip()
    if phone and phone == order.customer_phone:
        return success_response(data=order.to_dict(include_items=True))

    return error_response("Unauthorized to view this order.", 403)


@orders_bp.route("/<int:order_id>/cancel", methods=["POST"])
@customer_required
def cancel_my_order(order_id):
    user = db.session.get(User, int(get_jwt_identity()))
    order = Order.query.filter_by(id=order_id, user_id=user.id).first()
    if not order:
        return error_response("Order not found.", 404)

    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "Cancelled by customer").strip()[:250]

    try:
        updated = cancel_order(order, actor_user=user, reason=reason, is_admin=False)
    except OrderServiceError as exc:
        return error_response(exc.message, exc.status_code)

    return success_response(
        data=updated.to_dict(include_items=True),
        message="Order cancelled and inventory restored.",
    )
