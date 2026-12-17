import os
import secrets
from pathlib import Path
from flask import current_app
from werkzeug.utils import secure_filename

ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "webp", "gif"}


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_IMAGE_EXTENSIONS


def upload_image(file_storage, folder: str = "products") -> str:
    """
    Upload image to Cloudinary when configured (required for Render production).
    Falls back to local static storage for local development.
    """
    if not file_storage or not file_storage.filename:
        raise ValueError("No image file provided.")

    if not _allowed_file(file_storage.filename):
        raise ValueError("Unsupported image format. Allowed: png, jpg, jpeg, webp, gif.")

    cloud_name = current_app.config.get("CLOUDINARY_CLOUD_NAME")
    api_key = current_app.config.get("CLOUDINARY_API_KEY")
    api_secret = current_app.config.get("CLOUDINARY_API_SECRET")

    if cloud_name and api_key and api_secret:
        import cloudinary
        import cloudinary.uploader

        cloudinary.config(
            cloud_name=cloud_name,
            api_key=api_key,
            api_secret=api_secret,
            secure=True,
        )
        result = cloudinary.uploader.upload(
            file_storage,
            folder=f"deepak_kirana/{folder}",
            resource_type="image",
        )
        return result["secure_url"]

    # Local dev fallback
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"]) / folder
    upload_dir.mkdir(parents=True, exist_ok=True)
    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    safe_stem = secure_filename(file_storage.filename.rsplit(".", 1)[0])[:40] or "img"
    filename = f"{safe_stem}_{secrets.token_hex(6)}.{ext}"
    file_path = upload_dir / filename
    file_storage.save(str(file_path))
    return f"/static/uploads/{folder}/{filename}"
