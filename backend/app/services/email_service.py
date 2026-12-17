import logging
from datetime import datetime, timezone
from flask import current_app, render_template
from flask_mail import Message
from app.extensions import db, mail
from app.models import EmailOutbox

logger = logging.getLogger(__name__)


def _store_context():
    return {
        "store_name": current_app.config.get("STORE_NAME", "Deepak Kirana Store"),
        "store_owner_name": current_app.config.get("STORE_OWNER_NAME", "Deepak Kumar"),
        "store_phone": current_app.config.get("STORE_SUPPORT_PHONE", "+91 98765 43210"),
        "store_address": current_app.config.get("STORE_ADDRESS", ""),
        "store_email": current_app.config.get("STORE_ADMIN_EMAIL", "admin@deepakkirana.store"),
        "frontend_url": current_app.config.get("FRONTEND_URL", "http://localhost:8080"),
    }


def create_email_outbox(
    event_type: str,
    recipient_email: str,
    subject: str,
    template_name: str,
    context: dict,
    idempotency_key: str = None,
) -> EmailOutbox | None:
    """Create an EmailOutbox record within the caller's active DB transaction."""
    if not recipient_email:
        return None
    if idempotency_key:
        existing = EmailOutbox.query.filter_by(idempotency_key=idempotency_key).first()
        if existing:
            return existing
    record = EmailOutbox(
        event_type=event_type,
        recipient_email=recipient_email.strip(),
        subject=subject,
        template_name=template_name,
        context_json=context or {},
        status="pending",
        idempotency_key=idempotency_key,
    )
    db.session.add(record)
    db.session.flush()
    return record


def enqueue_outbox_emails(outbox_ids: list[int]) -> None:
    """Dispatch outbox email IDs to Celery without ever blocking or crashing the HTTP request."""
    if not outbox_ids:
        return
    try:
        from app.tasks.email_tasks import send_outbox_email_task

        for oid in outbox_ids:
            if not oid:
                continue
            if current_app.config.get("CELERY_TASK_ALWAYS_EAGER"):
                send_outbox_email_task.apply(args=[oid])
            else:
                send_outbox_email_task.delay(oid)
    except Exception as exc:
        # Redis may be temporarily unavailable; record stays 'pending' in EmailOutbox
        # and Celery Beat's dispatch_pending_outbox_emails_task will relay it once Redis recovers.
        logger.warning("Could not enqueue outbox emails %s to Celery: %s", outbox_ids, exc)


def send_outbox_email_now(outbox_id: int) -> bool:
    """Render HTML + plain-text templates and send an EmailOutbox record via Flask-Mail."""
    record = db.session.get(EmailOutbox, outbox_id)
    if not record:
        logger.warning("EmailOutbox %s not found.", outbox_id)
        return False
    if record.status == "sent":
        return True

    record.attempts += 1
    ctx = {**_store_context(), **(record.context_json or {})}

    html_body = render_template(f"emails/{record.template_name}.html", **ctx)
    text_body = render_template(f"emails/{record.template_name}.txt", **ctx)

    msg = Message(
        subject=record.subject,
        recipients=[record.recipient_email],
        body=text_body,
        html=html_body,
    )

    try:
        mail.send(msg)
        record.status = "sent"
        record.sent_at = datetime.now(timezone.utc)
        record.last_error = None
        db.session.commit()
        return True
    except Exception as exc:
        record.status = "failed"
        record.last_error = str(exc)[:1000]
        db.session.commit()
        logger.error("Failed sending EmailOutbox %s: %s", outbox_id, exc)
        raise
