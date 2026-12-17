import csv
import io
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from flask import Blueprint, Response, request
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import func, or_
from app.extensions import db
from app.models import (
    Category,
    ContactMessage,
    Coupon,
    InventoryTransaction,
    Notification,
    Order,
    OrderItem,
    Product,
    User,
)
from app.services.order_service import OrderServiceError, cancel_order, update_order_status
from app.services.storage_service import upload_image
from app.utils.decorators import admin_required
from app.utils.validators import error_response, slugify, success_response

admin_bp = Blueprint("admin", __name__, url_prefix="/api/admin")


# ---------------------------------------------------------------------------
# Dashboard Overview
# ---------------------------------------------------------------------------
@admin_bp.route("/dashboard", methods=["GET"])
@admin_required
def dashboard_overview():
    now = datetime.now(timezone.utc)
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    total_orders = Order.query.count()
    todays_orders = Order.query.filter(Order.created_at >= today_start).count()
    pending_orders = Order.query.filter(Order.status == "Pending").count()
    total_customers = User.query.filter_by(role="customer").count()

    total_revenue = (
        db.session.query(func.coalesce(func.sum(Order.total_amount), 0))
        .filter(Order.status != "Cancelled")
        .scalar()
    )
    todays_revenue = (
        db.session.query(func.coalesce(func.sum(Order.total_amount), 0))
        .filter(Order.created_at >= today_start, Order.status != "Cancelled")
        .scalar()
    )

    low_stock_products = (
        Product.query.filter(Product.stock_quantity <= Product.low_stock_threshold)
        .order_by(Product.stock_quantity.asc())
        .limit(10)
        .all()
    )
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(10).all()

    # 7-day sales chart
    sales_chart = []
    for days_ago in range(6, -1, -1):
        day_start = (now - timedelta(days=days_ago)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        day_end = day_start + timedelta(days=1)
        day_orders = Order.query.filter(
            Order.created_at >= day_start,
            Order.created_at < day_end,
            Order.status != "Cancelled",
        ).all()
        sales_chart.append(
            {
                "date": day_start.strftime("%d %b"),
                "iso_date": day_start.strftime("%Y-%m-%d"),
                "orders": len(day_orders),
                "revenue": round(sum(float(o.total_amount) for o in day_orders), 2),
            }
        )

    unread_notifications = Notification.query.filter_by(
        role_target="admin", is_read=False
    ).count()

    return success_response(
        data={
            "metrics": {
                "total_orders": total_orders,
                "todays_orders": todays_orders,
                "total_revenue": round(float(total_revenue or 0), 2),
                "todays_revenue": round(float(todays_revenue or 0), 2),
                "pending_orders": pending_orders,
                "total_customers": total_customers,
                "low_stock_count": len(low_stock_products),
                "unread_notifications": unread_notifications,
            },
            "low_stock_products": [p.to_dict() for p in low_stock_products],
            "recent_orders": [o.to_dict(include_items=False) for o in recent_orders],
            "sales_chart": sales_chart,
        }
    )


# ---------------------------------------------------------------------------
# Product Management
# ---------------------------------------------------------------------------
@admin_bp.route("/products", methods=["GET"])
@admin_required
def admin_list_products():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category_id", type=int)
    low_stock = request.args.get("low_stock")
    availability = request.args.get("availability")
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 20, type=int), 1), 100)

    query = Product.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(Product.name.ilike(like), Product.sku.ilike(like), Product.brand.ilike(like))
        )
    if category_id:
        query = query.filter(Product.category_id == category_id)
    if low_stock in ("1", "true", "yes"):
        query = query.filter(Product.stock_quantity <= Product.low_stock_threshold)
    if availability == "available":
        query = query.filter(Product.is_available.is_(True))
    elif availability == "unavailable":
        query = query.filter(Product.is_available.is_(False))

    pagination = query.order_by(Product.created_at.desc(), Product.id.desc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return success_response(
        data=[p.to_dict() for p in pagination.items],
        meta={
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        },
    )


@admin_bp.route("/products", methods=["POST"])
@admin_required
def admin_create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    category_id = data.get("category_id")
    unit = (data.get("unit") or "1 kg").strip()

    if len(name) < 2 or not category_id:
        return error_response("Product name and category_id are required.", 400)

    category = db.session.get(Category, int(category_id))
    if not category:
        return error_response("Selected category does not exist.", 404)

    try:
        original_price = Decimal(str(data.get("original_price", 0)))
        selling_price = Decimal(str(data.get("selling_price", original_price)))
        stock_quantity = int(data.get("stock_quantity", 0))
        low_stock_threshold = int(data.get("low_stock_threshold", 10))
    except Exception:
        return error_response("Prices and stock values must be valid numbers.", 400)

    if original_price <= 0 or selling_price <= 0 or selling_price > original_price:
        return error_response("Selling price must be > 0 and <= original price.", 400)
    if stock_quantity < 0:
        return error_response("Stock quantity cannot be negative.", 400)

    base_slug = slugify(name)
    slug = base_slug
    if Product.query.filter_by(slug=slug).first():
        slug = f"{base_slug}-{secrets.token_hex(3)}"

    sku = (data.get("sku") or f"DKS-{secrets.token_hex(4).upper()}").strip().upper()
    if Product.query.filter_by(sku=sku).first():
        return error_response("A product with this SKU already exists.", 409)

    product = Product(
        category_id=category.id,
        name=name,
        slug=slug,
        sku=sku,
        brand=(data.get("brand") or "").strip() or None,
        description=(data.get("description") or "").strip() or None,
        unit=unit,
        original_price=original_price,
        selling_price=selling_price,
        stock_quantity=stock_quantity,
        low_stock_threshold=low_stock_threshold,
        is_available=bool(data.get("is_available", True)),
        is_featured=bool(data.get("is_featured", False)),
        is_bestseller=bool(data.get("is_bestseller", False)),
        is_demo=bool(data.get("is_demo", False)),
        image_url=(data.get("image_url") or "").strip() or None,
    )
    db.session.add(product)
    db.session.flush()

    if stock_quantity > 0:
        db.session.add(
            InventoryTransaction(
                product_id=product.id,
                change_amount=stock_quantity,
                previous_stock=0,
                new_stock=stock_quantity,
                reason="Initial product stock",
                actor_user_id=int(get_jwt_identity()),
            )
        )
    db.session.commit()
    return success_response(data=product.to_dict(), message="Product created.", status=201)


@admin_bp.route("/products/<int:product_id>", methods=["PUT", "PATCH"])
@admin_required
def admin_update_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found.", 404)

    data = request.get_json(silent=True) or {}
    if "category_id" in data:
        cat = db.session.get(Category, int(data["category_id"]))
        if not cat:
            return error_response("Category not found.", 404)
        product.category_id = cat.id

    if "name" in data and (data["name"] or "").strip():
        product.name = data["name"].strip()
    if "brand" in data:
        product.brand = (data["brand"] or "").strip() or None
    if "description" in data:
        product.description = (data["description"] or "").strip() or None
    if "unit" in data and (data["unit"] or "").strip():
        product.unit = data["unit"].strip()
    if "image_url" in data:
        product.image_url = (data["image_url"] or "").strip() or None
    if "is_available" in data:
        product.is_available = bool(data["is_available"])
    if "is_featured" in data:
        product.is_featured = bool(data["is_featured"])
    if "is_bestseller" in data:
        product.is_bestseller = bool(data["is_bestseller"])
    if "is_demo" in data:
        product.is_demo = bool(data["is_demo"])
    if "low_stock_threshold" in data:
        product.low_stock_threshold = max(int(data["low_stock_threshold"]), 0)

    if "original_price" in data or "selling_price" in data:
        orig = Decimal(str(data.get("original_price", product.original_price)))
        sell = Decimal(str(data.get("selling_price", product.selling_price)))
        if orig <= 0 or sell <= 0 or sell > orig:
            return error_response("Selling price must be > 0 and <= original price.", 400)
        product.original_price = orig
        product.selling_price = sell

    if "stock_quantity" in data:
        new_stock = int(data["stock_quantity"])
        if new_stock < 0:
            return error_response("Stock cannot be negative.", 400)
        if new_stock != product.stock_quantity:
            prev = product.stock_quantity
            product.stock_quantity = new_stock
            db.session.add(
                InventoryTransaction(
                    product_id=product.id,
                    change_amount=new_stock - prev,
                    previous_stock=prev,
                    new_stock=new_stock,
                    reason=(data.get("stock_reason") or "Admin inventory update")[:200],
                    actor_user_id=int(get_jwt_identity()),
                )
            )

    db.session.commit()
    return success_response(data=product.to_dict(), message="Product updated.")


@admin_bp.route("/products/<int:product_id>", methods=["DELETE"])
@admin_required
def admin_delete_product(product_id):
    product = db.session.get(Product, product_id)
    if not product:
        return error_response("Product not found.", 404)
    db.session.delete(product)
    db.session.commit()
    return success_response(message="Product deleted.")


@admin_bp.route("/products/upload-image", methods=["POST"])
@admin_required
def admin_upload_product_image():
    file_obj = request.files.get("image")
    try:
        url = upload_image(file_obj, folder="products")
    except ValueError as exc:
        return error_response(str(exc), 400)
    except Exception as exc:
        return error_response(f"Image upload failed: {exc}", 500)
    return success_response(data={"image_url": url}, message="Image uploaded.", status=201)


# ---------------------------------------------------------------------------
# Category Management
# ---------------------------------------------------------------------------
@admin_bp.route("/categories", methods=["GET"])
@admin_required
def admin_list_categories():
    cats = Category.query.order_by(Category.display_order.asc(), Category.name.asc()).all()
    return success_response(data=[c.to_dict(include_count=True) for c in cats])


@admin_bp.route("/categories", methods=["POST"])
@admin_required
def admin_create_category():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if len(name) < 2:
        return error_response("Category name is required.", 400)

    slug = slugify(data.get("slug") or name)
    if Category.query.filter(or_(Category.name.ilike(name), Category.slug == slug)).first():
        return error_response("A category with this name already exists.", 409)

    cat = Category(
        name=name,
        slug=slug,
        description=(data.get("description") or "").strip() or None,
        image_url=(data.get("image_url") or "").strip() or None,
        is_active=bool(data.get("is_active", True)),
        display_order=int(data.get("display_order", 0)),
    )
    db.session.add(cat)
    db.session.commit()
    return success_response(data=cat.to_dict(include_count=True), message="Category created.", status=201)


@admin_bp.route("/categories/<int:category_id>", methods=["PUT", "PATCH"])
@admin_required
def admin_update_category(category_id):
    cat = db.session.get(Category, category_id)
    if not cat:
        return error_response("Category not found.", 404)

    data = request.get_json(silent=True) or {}
    if "name" in data and (data["name"] or "").strip():
        cat.name = data["name"].strip()
    if "description" in data:
        cat.description = (data["description"] or "").strip() or None
    if "image_url" in data:
        cat.image_url = (data["image_url"] or "").strip() or None
    if "is_active" in data:
        cat.is_active = bool(data["is_active"])
    if "display_order" in data:
        cat.display_order = int(data["display_order"])

    db.session.commit()
    return success_response(data=cat.to_dict(include_count=True), message="Category updated.")


@admin_bp.route("/categories/<int:category_id>", methods=["DELETE"])
@admin_required
def admin_delete_category(category_id):
    cat = db.session.get(Category, category_id)
    if not cat:
        return error_response("Category not found.", 404)
    if cat.products.count() > 0:
        return error_response(
            "Cannot delete a category that still contains products. Move or delete its products first.",
            400,
        )
    db.session.delete(cat)
    db.session.commit()
    return success_response(message="Category deleted.")


@admin_bp.route("/categories/upload-image", methods=["POST"])
@admin_required
def admin_upload_category_image():
    file_obj = request.files.get("image")
    try:
        url = upload_image(file_obj, folder="categories")
    except ValueError as exc:
        return error_response(str(exc), 400)
    except Exception as exc:
        return error_response(f"Image upload failed: {exc}", 500)
    return success_response(data={"image_url": url}, message="Category image uploaded.", status=201)


# ---------------------------------------------------------------------------
# Order Management
# ---------------------------------------------------------------------------
@admin_bp.route("/orders", methods=["GET"])
@admin_required
def admin_list_orders():
    q = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "").strip()
    date_from = (request.args.get("date_from") or "").strip()
    date_to = (request.args.get("date_to") or "").strip()
    page = max(request.args.get("page", 1, type=int), 1)
    per_page = min(max(request.args.get("per_page", 15, type=int), 1), 100)

    query = Order.query
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(
                Order.order_number.ilike(like),
                Order.customer_name.ilike(like),
                Order.customer_phone.ilike(like),
                Order.customer_email.ilike(like),
            )
        )
    if status:
        query = query.filter(Order.status == status)
    if date_from:
        try:
            dt_from = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
            query = query.filter(Order.created_at >= dt_from)
        except ValueError:
            pass
    if date_to:
        try:
            dt_to = datetime.fromisoformat(date_to).replace(tzinfo=timezone.utc) + timedelta(days=1)
            query = query.filter(Order.created_at < dt_to)
        except ValueError:
            pass

    pagination = query.order_by(Order.created_at.desc()).paginate(
        page=page, per_page=per_page, error_out=False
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


@admin_bp.route("/orders/<int:order_id>", methods=["GET"])
@admin_required
def admin_get_order(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return error_response("Order not found.", 404)
    return success_response(data=order.to_dict(include_items=True))


@admin_bp.route("/orders/<int:order_id>/status", methods=["PATCH"])
@admin_required
def admin_update_order_status(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return error_response("Order not found.", 404)

    data = request.get_json(silent=True) or {}
    new_status = (data.get("status") or "").strip()
    cancel_reason = (data.get("reason") or "").strip() or None
    admin_user = db.session.get(User, int(get_jwt_identity()))

    try:
        updated = update_order_status(order, new_status, actor_user=admin_user, cancel_reason=cancel_reason)
    except OrderServiceError as exc:
        return error_response(exc.message, exc.status_code)

    return success_response(
        data=updated.to_dict(include_items=True),
        message=f"Order status updated to '{updated.status}'.",
    )


@admin_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@admin_required
def admin_cancel_order(order_id):
    order = db.session.get(Order, order_id)
    if not order:
        return error_response("Order not found.", 404)

    data = request.get_json(silent=True) or {}
    reason = (data.get("reason") or "Cancelled by store admin").strip()
    admin_user = db.session.get(User, int(get_jwt_identity()))

    try:
        updated = cancel_order(order, actor_user=admin_user, reason=reason, is_admin=True)
    except OrderServiceError as exc:
        return error_response(exc.message, exc.status_code)

    return success_response(
        data=updated.to_dict(include_items=True),
        message="Order cancelled and stock restored.",
    )


# ---------------------------------------------------------------------------
# Customer Management
# ---------------------------------------------------------------------------
@admin_bp.route("/customers", methods=["GET"])
@admin_required
def admin_list_customers():
    q = (request.args.get("q") or "").strip()
    query = User.query.filter_by(role="customer")
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(User.name.ilike(like), User.email.ilike(like), User.phone.ilike(like))
        )
    customers = query.order_by(User.created_at.desc()).all()
    result = []
    for c in customers:
        d = c.to_dict()
        d["total_orders"] = c.orders.count()
        d["total_spent"] = round(
            sum(float(o.total_amount) for o in c.orders.filter(Order.status != "Cancelled").all()), 2
        )
        result.append(d)
    return success_response(data=result)


@admin_bp.route("/customers/<int:customer_id>", methods=["GET"])
@admin_required
def admin_customer_detail(customer_id):
    customer = User.query.filter_by(id=customer_id, role="customer").first()
    if not customer:
        return error_response("Customer not found.", 404)
    d = customer.to_dict()
    d["profile"] = customer.customer_profile.to_dict() if customer.customer_profile else None
    d["addresses"] = [a.to_dict() for a in customer.addresses.all()]
    d["orders"] = [
        o.to_dict(include_items=True)
        for o in customer.orders.order_by(Order.created_at.desc()).all()
    ]
    return success_response(data=d)


@admin_bp.route("/customers/<int:customer_id>/status", methods=["PATCH"])
@admin_required
def admin_toggle_customer(customer_id):
    customer = User.query.filter_by(id=customer_id, role="customer").first()
    if not customer:
        return error_response("Customer not found.", 404)
    data = request.get_json(silent=True) or {}
    if "is_active" in data:
        customer.is_active = bool(data["is_active"])
    db.session.commit()
    return success_response(data=customer.to_dict(), message="Customer status updated.")


# ---------------------------------------------------------------------------
# Coupons Management
# ---------------------------------------------------------------------------
@admin_bp.route("/coupons", methods=["GET"])
@admin_required
def admin_list_coupons():
    coupons = Coupon.query.order_by(Coupon.created_at.desc()).all()
    return success_response(data=[c.to_dict() for c in coupons])


@admin_bp.route("/coupons", methods=["POST"])
@admin_required
def admin_create_coupon():
    data = request.get_json(silent=True) or {}
    code = (data.get("code") or "").strip().upper()
    if len(code) < 3:
        return error_response("Coupon code must be at least 3 characters.", 400)
    if Coupon.query.filter_by(code=code).first():
        return error_response("Coupon code already exists.", 409)

    coupon = Coupon(
        code=code,
        description=(data.get("description") or "").strip() or None,
        discount_type=data.get("discount_type", "percent"),
        discount_value=Decimal(str(data.get("discount_value", 10))),
        min_order_amount=Decimal(str(data.get("min_order_amount", 0))),
        max_discount_amount=(
            Decimal(str(data["max_discount_amount"]))
            if data.get("max_discount_amount") not in (None, "")
            else None
        ),
        usage_limit=int(data["usage_limit"]) if data.get("usage_limit") not in (None, "") else None,
        is_active=bool(data.get("is_active", True)),
    )
    db.session.add(coupon)
    db.session.commit()
    return success_response(data=coupon.to_dict(), message="Coupon created.", status=201)


@admin_bp.route("/coupons/<int:coupon_id>", methods=["DELETE"])
@admin_required
def admin_delete_coupon(coupon_id):
    c = db.session.get(Coupon, coupon_id)
    if not c:
        return error_response("Coupon not found.", 404)
    db.session.delete(c)
    db.session.commit()
    return success_response(message="Coupon deleted.")


# ---------------------------------------------------------------------------
# Reports & CSV Export
# ---------------------------------------------------------------------------
@admin_bp.route("/reports", methods=["GET"])
@admin_required
def admin_reports():
    period = (request.args.get("period") or "monthly").strip().lower()
    days = {"daily": 1, "weekly": 7, "monthly": 30}.get(period, 30)
    since = datetime.now(timezone.utc) - timedelta(days=days)

    orders = Order.query.filter(Order.created_at >= since).order_by(Order.created_at.desc()).all()
    valid_orders = [o for o in orders if o.status != "Cancelled"]
    total_revenue = round(sum(float(o.total_amount) for o in valid_orders), 2)
    avg_order_value = round(total_revenue / len(valid_orders), 2) if valid_orders else 0.0

    best_sellers = (
        db.session.query(
            OrderItem.product_name,
            OrderItem.unit,
            func.sum(OrderItem.quantity).label("units_sold"),
            func.sum(OrderItem.line_total).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.created_at >= since, Order.status != "Cancelled")
        .group_by(OrderItem.product_name, OrderItem.unit)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(10)
        .all()
    )

    status_counts = {}
    for o in orders:
        status_counts[o.status] = status_counts.get(o.status, 0) + 1

    return success_response(
        data={
            "period": period,
            "days": days,
            "summary": {
                "total_orders": len(orders),
                "completed_or_active_orders": len(valid_orders),
                "cancelled_orders": len(orders) - len(valid_orders),
                "total_revenue": total_revenue,
                "average_order_value": avg_order_value,
            },
            "status_breakdown": status_counts,
            "best_selling_products": [
                {
                    "product_name": r.product_name,
                    "unit": r.unit,
                    "units_sold": int(r.units_sold or 0),
                    "revenue": round(float(r.revenue or 0), 2),
                }
                for r in best_sellers
            ],
        }
    )


@admin_bp.route("/reports/export/csv", methods=["GET"])
@admin_required
def admin_export_reports_csv():
    period = (request.args.get("period") or "monthly").strip().lower()
    days = {"daily": 1, "weekly": 7, "monthly": 30, "all": 3650}.get(period, 30)
    since = datetime.now(timezone.utc) - timedelta(days=days)

    orders = Order.query.filter(Order.created_at >= since).order_by(Order.created_at.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Order Number",
            "Date (UTC)",
            "Customer Name",
            "Phone",
            "Email",
            "Status",
            "Payment Method",
            "Payment Status",
            "Subtotal",
            "Discount",
            "Delivery Charge",
            "Total Amount",
        ]
    )
    for o in orders:
        writer.writerow(
            [
                o.order_number,
                o.created_at.strftime("%Y-%m-%d %H:%M:%S") if o.created_at else "",
                o.customer_name,
                o.customer_phone,
                o.customer_email or "",
                o.status,
                o.payment_method,
                o.payment_status,
                f"{float(o.subtotal):.2f}",
                f"{float(o.discount_amount):.2f}",
                f"{float(o.delivery_charge):.2f}",
                f"{float(o.total_amount):.2f}",
            ]
        )

    csv_data = buf.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={
            "Content-Disposition": f"attachment; filename=deepak_kirana_sales_{period}.csv"
        },
    )


# ---------------------------------------------------------------------------
# Messages & Notifications
# ---------------------------------------------------------------------------
@admin_bp.route("/messages", methods=["GET"])
@admin_required
def admin_messages():
    msgs = ContactMessage.query.order_by(ContactMessage.created_at.desc()).limit(50).all()
    return success_response(data=[m.to_dict() for m in msgs])


@admin_bp.route("/notifications", methods=["GET"])
@admin_required
def admin_notifications():
    notifs = (
        Notification.query.filter_by(role_target="admin")
        .order_by(Notification.created_at.desc())
        .limit(30)
        .all()
    )
    return success_response(data=[n.to_dict() for n in notifs])


@admin_bp.route("/notifications/mark-read", methods=["POST"])
@admin_required
def admin_mark_notifications_read():
    Notification.query.filter_by(role_target="admin", is_read=False).update({"is_read": True})
    db.session.commit()
    return success_response(message="Notifications marked as read.")
