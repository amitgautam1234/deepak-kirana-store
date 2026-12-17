import logging
from app.models import EmailOutbox
from app.services.email_service import send_outbox_email_now
from app.tasks.celery_init import celery

logger = logging.getLogger(__name__)


@celery.task(
    bind=True,
    name="app.tasks.email_tasks.send_outbox_email_task",
    max_retries=3,
    default_retry_delay=30,
    soft_time_limit=45,
    time_limit=60,
)
def send_outbox_email_task(self, outbox_id: int):
    try:
        sent = send_outbox_email_now(outbox_id)
        return {"outbox_id": outbox_id, "sent": sent}
    except Exception as exc:
        logger.warning(
            "EmailOutbox %s failed (attempt %s/%s): %s",
            outbox_id,
            self.request.retries + 1,
            self.max_retries + 1,
            exc,
        )
        if self.request.retries < self.max_retries:
            countdown = min(30 * (2 ** self.request.retries), 300)
            raise self.retry(exc=exc, countdown=countdown)
        return {"outbox_id": outbox_id, "sent": False, "error": str(exc)}


@celery.task(
    name="app.tasks.email_tasks.dispatch_pending_outbox_emails_task",
    soft_time_limit=60,
    time_limit=90,
)
def dispatch_pending_outbox_emails_task(batch_size: int = 50):
    """Idempotent transactional-outbox relay: picks up unsent or retryable emails."""
    pending_rows = (
        EmailOutbox.query.filter(
            EmailOutbox.status.in_(["pending", "failed"]),
            EmailOutbox.attempts < 5,
        )
        .order_by(EmailOutbox.created_at.asc())
        .limit(batch_size)
        .all()
    )
    dispatched = 0
    for row in pending_rows:
        send_outbox_email_now(row.id)
        dispatched += 1
    return {"dispatched": dispatched}
