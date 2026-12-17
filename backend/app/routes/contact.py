from flask import Blueprint, current_app, request
from app.extensions import db, limiter
from app.models import ContactMessage, Notification
from app.services.email_service import create_email_outbox, enqueue_outbox_emails
from app.utils.validators import error_response, is_valid_email, success_response

contact_bp = Blueprint("contact", __name__, url_prefix="/api/contact")


@contact_bp.route("", methods=["POST"])
@limiter.limit("5 per minute")
def submit_contact():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    email = (data.get("email") or "").strip()
    phone = (data.get("phone") or "").strip()
    subject = (data.get("subject") or "Store Inquiry").strip()
    message = (data.get("message") or "").strip()

    if len(name) < 2:
        return error_response("Please enter your name.", 400)
    if not is_valid_email(email):
        return error_response("Please enter a valid email address.", 400)
    if len(message) < 10:
        return error_response("Please enter a message of at least 10 characters.", 400)

    msg = ContactMessage(
        name=name,
        email=email,
        phone=phone or None,
        subject=subject[:200],
        message=message,
        status="open",
    )
    db.session.add(msg)
    db.session.flush()

    db.session.add(
        Notification(
            role_target="admin",
            title=f"Contact Message: {subject[:80]}",
            message=f"From {name} ({email}): {message[:150]}",
            type="contact",
            reference_id=str(msg.id),
        )
    )

    admin_email = current_app.config.get("STORE_ADMIN_EMAIL")
    ob = create_email_outbox(
        event_type="contact_notification",
        recipient_email=admin_email,
        subject=f"[Contact Form] {subject} - from {name}",
        template_name="contact_notification",
        context={
            "sender_name": name,
            "sender_email": email,
            "sender_phone": phone,
            "contact_subject": subject,
            "contact_message": message,
        },
        idempotency_key=f"contact:{msg.id}",
    )
    db.session.commit()

    if ob:
        enqueue_outbox_emails([ob.id])

    return success_response(
        data=msg.to_dict(),
        message="Thank you for reaching out! Deepak Kirana Store will get back to you soon.",
        status=201,
    )
