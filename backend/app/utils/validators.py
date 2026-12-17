import re
from flask import jsonify


def success_response(data=None, message=None, status=200, meta=None):
    payload = {"success": True}
    if message:
        payload["message"] = message
    if data is not None:
        payload["data"] = data
    if meta is not None:
        payload["meta"] = meta
    return jsonify(payload), status


def error_response(message, status=400, errors=None, code=None):
    payload = {"success": False, "error": message}
    if errors:
        payload["errors"] = errors
    if code:
        payload["code"] = code
    return jsonify(payload), status


def slugify(text: str) -> str:
    text = (text or "").strip().lower()
    text = re.sub(r"[^a-z0-9\s-]", "", text)
    text = re.sub(r"[\s_-]+", "-", text)
    return text.strip("-") or "item"


def is_valid_email(email: str) -> bool:
    if not email or not isinstance(email, str):
        return False
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email.strip()))


def is_valid_phone(phone: str) -> bool:
    if not phone or not isinstance(phone, str):
        return False
    digits = re.sub(r"\D", "", phone)
    return 10 <= len(digits) <= 13


def is_valid_pincode(pincode: str) -> bool:
    if not pincode or not isinstance(pincode, str):
        return False
    return bool(re.match(r"^\d{6}$", pincode.strip()))
