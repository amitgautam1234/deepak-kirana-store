import secrets
from datetime import datetime, timezone
from decimal import Decimal
from flask import current_app
from app.extensions import db
from app.models import (
    ALLOWED_STATUS_TRANSITIONS,
    CUSTOMER_CANCELLABLE_STATUSES,
    Cart,
    CustomerProfile,
    InventoryTransaction,
    Notification,
    Order,
    OrderItem,
    Payment,
    Product,
)
from app.services.email_service import create_email_outbox, enqueue_outbox_emails
from app.services.pricing import calculate_cart_summary


class OrderServiceError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _generate_order_number() -> str:
    today = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = secrets.token_hex(3).upper()
    return f"DKS-{today}-{suffix}"


def _lock_products(product_ids: list[int]) -> dict[int, Product]:
    """Lock products in deterministic ID order to avoid deadlocks on PostgreSQL."""
    if not product_ids:
        return {}
    sorted_ids = sorted(set(product_ids))
    query = Product.query.filter(Product.id.in_(sorted_ids)).order_by(Product.id.asc())
    if db.engine.dialect.name != "sqlite":
        query = query.with_for_update()
    products = query.all()
    return {p.id: p for p in products}


def create_order_from_cart(
    cart: Cart,
    user,
    customer_name: str,
    customer_phone: str,
    customer_email: str | None,
    delivery_address: str,
    landmark: str | None,
    pincode: str,
    delivery_instructions: str | None,
    payment_method: str = "COD",
    coupon_code: str | None = None,
    idempotency_key: str | None = None,
) -> tuple[Order, bool]:
    """
    Create an order atomically with inventory validation, stock deduction,
    historical price preservation, payment record, admin notification, and
    transactional EmailOutbox entries.
    Returns (order, created_new).
    """
    if idempotency_key:
        existing = Order.query.filter_by(idempotency_key=idempotency_key).first()
        if existing:
            return existing, False

    if not cart or not cart.items:
        raise OrderServiceError("Your cart is empty.", 400)

    effective_coupon = coupon_code if coupon_code is not None else cart.coupon_code
    summary = calculate_cart_summary(cart.items, coupon_code=effective_coupon)

    if not summary["meets_minimum_order"]:
        raise OrderServiceError(
            f"Minimum order amount is Rs. {summary['min_order_amount']:.0f}.", 400
        )

    if summary["coupon_error"] and effective_coupon:
        raise OrderServiceError(summary["coupon_error"], 400)

    outbox_ids: list[int] = []

    try:
        product_ids = [ci.product_id for ci in cart.items]
        locked_products = _lock_products(product_ids)

        for ci in cart.items:
            prod = locked_products.get(ci.product_id)
            if not prod or not prod.is_available:
                raise OrderServiceError(
                    f"Product '{prod.name if prod else ci.product_id}' is unavailable.", 400
                )
            if prod.stock_quantity < ci.quantity:
                raise OrderServiceError(
                    f"Insufficient stock for '{prod.name}'. Only {prod.stock_quantity} left.", 400
                )

        decimals = summary["_decimals"]
        order = Order(
            order_number=_generate_order_number(),
            idempotency_key=idempotency_key,
            user_id=user.id if user else None,
            customer_name=customer_name.strip(),
            customer_phone=customer_phone.strip(),
            customer_email=customer_email.strip() if customer_email else (user.email if user else None),
            delivery_address=delivery_address.strip(),
            landmark=landmark.strip() if landmark else None,
            pincode=pincode.strip(),
            delivery_instructions=delivery_instructions.strip() if delivery_instructions else None,
            status="Pending",
            subtotal=decimals["subtotal"],
            discount_amount=decimals["discount_amount"],
            delivery_charge=decimals["delivery_charge"],
            total_amount=decimals["total_amount"],
            coupon_code=summary["coupon_code"],
            payment_method=payment_method or "COD",
            payment_status="Pending",
        )
        db.session.add(order)
        db.session.flush()

        low_stock_products = []
        order_items_ctx = []

        for ci in cart.items:
            prod = locked_products[ci.product_id]
            prev_stock = prod.stock_quantity
            new_stock = prev_stock - ci.quantity
            prod.stock_quantity = new_stock

            line_total = Decimal(str(prod.selling_price)) * ci.quantity
            order_item = OrderItem(
                order_id=order.id,
                product_id=prod.id,
                product_name=prod.name,
                product_sku=prod.sku,
                unit=prod.unit,
                product_image_url=prod.image_url,
                unit_original_price=prod.original_price,
                unit_selling_price=prod.selling_price,
                quantity=ci.quantity,
                line_total=line_total,
            )
            db.session.add(order_item)

            inv_tx = InventoryTransaction(
                product_id=prod.id,
                order_id=order.id,
                change_amount=-ci.quantity,
                previous_stock=prev_stock,
                new_stock=new_stock,
                reason=f"Order {order.order_number} placed",
                actor_user_id=user.id if user else None,
            )
            db.session.add(inv_tx)

            order_items_ctx.append(
                {
                    "name": prod.name,
                    "unit": prod.unit,
                    "quantity": ci.quantity,
                    "price": float(prod.selling_price),
                    "line_total": float(line_total),
                }
            )
            if new_stock <= prod.low_stock_threshold:
                low_stock_products.append(
                    {"name": prod.name, "sku": prod.sku, "stock": new_stock, "unit": prod.unit}
                )

        # Payment record (extensible for Razorpay/Stripe/UPI in future)
        payment = Payment(
            order_id=order.id,
            provider="offline_cod" if order.payment_method == "COD" else "online_gateway",
            method=order.payment_method,
            amount=order.total_amount,
            status="Pending",
        )
        db.session.add(payment)

        # Increment coupon usage
        coupon_obj = summary.get("_coupon")
        if coupon_obj:
            coupon_obj.used_count += 1

        # Update customer profile metrics
        if user:
            profile = user.customer_profile
            if not profile:
                profile = CustomerProfile(user_id=user.id, total_orders=0, total_spent=Decimal("0.00"))
                db.session.add(profile)
            profile.total_orders = (profile.total_orders or 0) + 1
            profile.total_spent = Decimal(str(profile.total_spent or 0)) + order.total_amount

        # Admin in-app notification
        admin_notif = Notification(
            role_target="admin",
            title=f"New Order {order.order_number}",
            message=f"{order.customer_name} placed an order of Rs. {float(order.total_amount):.2f} ({order.payment_method}).",
            type="order_new",
            reference_id=order.order_number,
        )
        db.session.add(admin_notif)

        # Customer in-app notification
        if user:
            db.session.add(
                Notification(
                    user_id=user.id,
                    role_target="customer",
                    title=f"Order {order.order_number} Placed",
                    message=f"Thank you! Your order of Rs. {float(order.total_amount):.2f} has been received.",
                    type="order_placed",
                    reference_id=order.order_number,
                )
            )

        # Clear cart items & coupon
        for ci in list(cart.items):
            db.session.delete(ci)
        cart.coupon_code = None

        # Transactional Outbox: customer confirmation + admin notification
        order_email_ctx = {
            "order_number": order.order_number,
            "customer_name": order.customer_name,
            "customer_phone": order.customer_phone,
            "delivery_address": order.delivery_address,
            "landmark": order.landmark,
            "pincode": order.pincode,
            "items": order_items_ctx,
            "subtotal": float(order.subtotal),
            "discount_amount": float(order.discount_amount),
            "delivery_charge": float(order.delivery_charge),
            "total_amount": float(order.total_amount),
            "payment_method": order.payment_method,
            "status": order.status,
        }

        if order.customer_email:
            cust_outbox = create_email_outbox(
                event_type="order_confirmation",
                recipient_email=order.customer_email,
                subject=f"Order Confirmed: {order.order_number} - Deepak Kirana Store",
                template_name="order_confirmation",
                context=order_email_ctx,
                idempotency_key=f"order_confirm:{order.order_number}:customer",
            )
            if cust_outbox:
                outbox_ids.append(cust_outbox.id)

        admin_email = current_app.config.get("STORE_ADMIN_EMAIL")
        if admin_email:
            admin_outbox = create_email_outbox(
                event_type="admin_new_order",
                recipient_email=admin_email,
                subject=f"[New Order] {order.order_number} - Rs. {float(order.total_amount):.2f}",
                template_name="order_confirmation",
                context={**order_email_ctx, "is_admin_copy": True},
                idempotency_key=f"order_confirm:{order.order_number}:admin",
            )
            if admin_outbox:
                outbox_ids.append(admin_outbox.id)

            if low_stock_products:
                low_outbox = create_email_outbox(
                    event_type="low_stock_alert",
                    recipient_email=admin_email,
                    subject=f"Low Stock Alert ({len(low_stock_products)} items) - Deepak Kirana Store",
                    template_name="low_stock_alert",
                    context={"products": low_stock_products},
                    idempotency_key=f"low_stock:{order.order_number}",
                )
                if low_outbox:
                    outbox_ids.append(low_outbox.id)

        db.session.commit()
    except OrderServiceError:
        db.session.rollback()
        raise
    except Exception:
        db.session.rollback()
        raise

    # Enqueue outbox emails AFTER commit so workers see committed rows
    enqueue_outbox_emails(outbox_ids)
    return order, True


def _restore_order_inventory(order: Order, actor_user_id: int | None, reason: str):
    product_ids = [item.product_id for item in order.items if item.product_id]
    locked = _lock_products(product_ids)
    for item in order.items:
        if not item.product_id:
            continue
        prod = locked.get(item.product_id)
        if not prod:
            continue
        prev_stock = prod.stock_quantity
        new_stock = prev_stock + item.quantity
        prod.stock_quantity = new_stock
        db.session.add(
            InventoryTransaction(
                product_id=prod.id,
                order_id=order.id,
                change_amount=item.quantity,
                previous_stock=prev_stock,
                new_stock=new_stock,
                reason=reason,
                actor_user_id=actor_user_id,
            )
        )


def cancel_order(order: Order, actor_user, reason: str = "Cancelled by request", is_admin: bool = False) -> Order:
    if order.status == "Cancelled":
        raise OrderServiceError("Order is already cancelled.", 400)
    if order.status == "Delivered":
        raise OrderServiceError("Delivered orders cannot be cancelled.", 400)
    if not is_admin and order.status not in CUSTOMER_CANCELLABLE_STATUSES:
        raise OrderServiceError(
            f"Orders in '{order.status}' status can no longer be cancelled online. Please contact the store.",
            400,
        )

    outbox_ids = []
    try:
        _restore_order_inventory(
            order,
            actor_user_id=actor_user.id if actor_user else None,
            reason=f"Order {order.order_number} cancelled: {reason}",
        )
        order.status = "Cancelled"
        order.cancel_reason = reason
        order.cancelled_at = datetime.now(timezone.utc)
        if order.payment_status == "Pending":
            order.payment_status = "Cancelled"
        for p in order.payments:
            if p.status == "Pending":
                p.status = "Cancelled"

        if order.user_id:
            db.session.add(
                Notification(
                    user_id=order.user_id,
                    role_target="customer",
                    title=f"Order {order.order_number} Cancelled",
                    message=f"Your order has been cancelled. Reason: {reason}",
                    type="order_cancelled",
                    reference_id=order.order_number,
                )
            )

        if order.customer_email:
            ob = create_email_outbox(
                event_type="order_cancelled",
                recipient_email=order.customer_email,
                subject=f"Order Cancelled: {order.order_number} - Deepak Kirana Store",
                template_name="order_cancelled",
                context={
                    "order_number": order.order_number,
                    "customer_name": order.customer_name,
                    "total_amount": float(order.total_amount),
                    "cancel_reason": reason,
                    "items": [i.to_dict() for i in order.items],
                },
                idempotency_key=f"order_cancelled:{order.order_number}",
            )
            if ob:
                outbox_ids.append(ob.id)

        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    enqueue_outbox_emails(outbox_ids)
    return order


def update_order_status(order: Order, new_status: str, actor_user, cancel_reason: str | None = None) -> Order:
    if new_status == "Cancelled":
        return cancel_order(
            order,
            actor_user=actor_user,
            reason=cancel_reason or "Cancelled by store admin",
            is_admin=True,
        )

    allowed = ALLOWED_STATUS_TRANSITIONS.get(order.status, [])
    if new_status not in allowed:
        raise OrderServiceError(
            f"Cannot change order status from '{order.status}' to '{new_status}'.", 400
        )

    outbox_ids = []
    try:
        order.status = new_status
        if new_status == "Delivered":
            order.delivered_at = datetime.now(timezone.utc)
            if order.payment_method == "COD":
                order.payment_status = "Paid"
                for p in order.payments:
                    p.status = "Paid"

        status_email_map = {
            "Confirmed": (
                "order_accepted",
                f"Order Accepted: {order.order_number} - Deepak Kirana Store",
                "order_accepted",
            ),
            "Out for Delivery": (
                "order_dispatched",
                f"Out for Delivery: {order.order_number} - Deepak Kirana Store",
                "order_dispatched",
            ),
            "Delivered": (
                "order_delivered",
                f"Order Delivered: {order.order_number} - Deepak Kirana Store",
                "order_delivered",
            ),
        }

        if order.user_id:
            db.session.add(
                Notification(
                    user_id=order.user_id,
                    role_target="customer",
                    title=f"Order {order.order_number}: {new_status}",
                    message=f"Your order status is now '{new_status}'.",
                    type="order_status",
                    reference_id=order.order_number,
                )
            )

        if new_status in status_email_map and order.customer_email:
            event_type, subject, template_name = status_email_map[new_status]
            ob = create_email_outbox(
                event_type=event_type,
                recipient_email=order.customer_email,
                subject=subject,
                template_name=template_name,
                context={
                    "order_number": order.order_number,
                    "customer_name": order.customer_name,
                    "delivery_address": order.delivery_address,
                    "pincode": order.pincode,
                    "total_amount": float(order.total_amount),
                    "payment_method": order.payment_method,
                    "status": new_status,
                    "items": [i.to_dict() for i in order.items],
                },
                idempotency_key=f"{event_type}:{order.order_number}",
            )
            if ob:
                outbox_ids.append(ob.id)

        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    enqueue_outbox_emails(outbox_ids)
    return order
