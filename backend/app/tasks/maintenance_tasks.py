from datetime import datetime, timedelta, timezone
from app.extensions import db
from app.models import Cart, Notification, Order, User
from app.tasks.celery_init import celery


@celery.task(
    name="app.tasks.maintenance_tasks.cleanup_expired_records_task",
    soft_time_limit=60,
    time_limit=90,
)
def cleanup_expired_records_task():
    now = datetime.now(timezone.utc)
    # 1. Clear expired password reset tokens
    expired_users = User.query.filter(
        User.reset_token_expires_at.isnot(None),
        User.reset_token_expires_at < now,
    ).all()
    for user in expired_users:
        user.reset_token_hash = None
        user.reset_token_expires_at = None

    # 2. Remove stale anonymous guest carts older than 14 days
    cutoff = now - timedelta(days=14)
    stale_carts = Cart.query.filter(
        Cart.user_id.is_(None),
        Cart.updated_at < cutoff,
    ).all()
    stale_count = len(stale_carts)
    for c in stale_carts:
        db.session.delete(c)

    db.session.commit()
    return {
        "cleared_reset_tokens": len(expired_users),
        "deleted_stale_carts": stale_count,
    }


@celery.task(
    name="app.tasks.maintenance_tasks.send_scheduled_reminders_task",
    soft_time_limit=60,
    time_limit=90,
)
def send_scheduled_reminders_task():
    """Notify admin about orders still Pending for more than 30 minutes."""
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=30)
    overdue_orders = Order.query.filter(
        Order.status == "Pending",
        Order.created_at <= cutoff,
    ).all()
    if not overdue_orders:
        return {"reminded_orders": 0}

    db.session.add(
        Notification(
            role_target="admin",
            title=f"{len(overdue_orders)} Pending Order(s) Awaiting Confirmation",
            message="Orders waiting > 30 mins: " + ", ".join(o.order_number for o in overdue_orders[:5]),
            type="order_reminder",
        )
    )
    db.session.commit()
    return {"reminded_orders": len(overdue_orders)}
