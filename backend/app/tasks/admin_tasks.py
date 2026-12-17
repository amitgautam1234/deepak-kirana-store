import logging
from datetime import datetime, timedelta, timezone
from flask import current_app
from sqlalchemy import func
from app.extensions import db
from app.models import Notification, Order, OrderItem, Product
from app.services.email_service import create_email_outbox, send_outbox_email_now
from app.tasks.celery_init import celery

logger = logging.getLogger(__name__)


@celery.task(
    name="app.tasks.admin_tasks.check_low_stock_task",
    soft_time_limit=60,
    time_limit=90,
)
def check_low_stock_task():
    low_items = (
        Product.query.filter(
            Product.is_available.is_(True),
            Product.stock_quantity <= Product.low_stock_threshold,
        )
        .order_by(Product.stock_quantity.asc())
        .all()
    )
    if not low_items:
        return {"low_stock_count": 0}

    products_ctx = [
        {"name": p.name, "sku": p.sku, "stock": p.stock_quantity, "unit": p.unit}
        for p in low_items
    ]
    today_key = datetime.now(timezone.utc).strftime("%Y-%m-%d-%H")
    admin_email = current_app.config.get("STORE_ADMIN_EMAIL")

    ob = create_email_outbox(
        event_type="scheduled_low_stock",
        recipient_email=admin_email,
        subject=f"Low Stock Alert ({len(low_items)} products) - Deepak Kirana Store",
        template_name="low_stock_alert",
        context={"products": products_ctx},
        idempotency_key=f"scheduled_low_stock:{today_key}",
    )
    db.session.add(
        Notification(
            role_target="admin",
            title=f"Low Stock Alert: {len(low_items)} items",
            message=", ".join(p.name for p in low_items[:5]),
            type="low_stock",
        )
    )
    db.session.commit()

    if ob and ob.status != "sent":
        send_outbox_email_now(ob.id)
    return {"low_stock_count": len(low_items)}


@celery.task(
    name="app.tasks.admin_tasks.send_daily_sales_summary_task",
    soft_time_limit=60,
    time_limit=90,
)
def send_daily_sales_summary_task():
    now = datetime.now(timezone.utc)
    start_of_day = now.replace(hour=0, minute=0, second=0, microsecond=0)
    report_date = start_of_day.strftime("%Y-%m-%d")

    day_orders = Order.query.filter(Order.created_at >= start_of_day).all()
    total_orders = len(day_orders)
    delivered_orders = sum(1 for o in day_orders if o.status == "Delivered")
    pending_orders = sum(1 for o in day_orders if o.status == "Pending")
    cancelled_orders = sum(1 for o in day_orders if o.status == "Cancelled")
    total_revenue = sum(float(o.total_amount) for o in day_orders if o.status != "Cancelled")

    top_rows = (
        db.session.query(
            OrderItem.product_name,
            func.sum(OrderItem.quantity).label("qty"),
            func.sum(OrderItem.line_total).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.created_at >= start_of_day, Order.status != "Cancelled")
        .group_by(OrderItem.product_name)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
        .all()
    )
    top_products = [
        {"name": r.product_name, "qty": int(r.qty or 0), "revenue": float(r.revenue or 0)}
        for r in top_rows
    ]
    low_stock_count = Product.query.filter(
        Product.is_available.is_(True),
        Product.stock_quantity <= Product.low_stock_threshold,
    ).count()

    admin_email = current_app.config.get("STORE_ADMIN_EMAIL")
    ob = create_email_outbox(
        event_type="daily_sales_summary",
        recipient_email=admin_email,
        subject=f"Daily Sales Summary ({report_date}) - Deepak Kirana Store",
        template_name="daily_sales_summary",
        context={
            "report_date": report_date,
            "total_orders": total_orders,
            "delivered_orders": delivered_orders,
            "pending_orders": pending_orders,
            "cancelled_orders": cancelled_orders,
            "total_revenue": total_revenue,
            "low_stock_count": low_stock_count,
            "top_products": top_products,
        },
        idempotency_key=f"daily_sales_summary:{report_date}",
    )
    db.session.commit()
    if ob and ob.status != "sent":
        send_outbox_email_now(ob.id)
    return {"report_date": report_date, "total_orders": total_orders, "total_revenue": total_revenue}
