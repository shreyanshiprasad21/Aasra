
"""Durable document storage with a local-development fallback."""
import os
import uuid
import logging

import requests

from app.config import get_settings

logger = logging.getLogger(__name__)


class StorageError(Exception):
    """Raised when the configured durable document store is unavailable."""


def _store_locally(content: bytes, filename: str) -> str:
    settings = get_settings()
    upload_dir = os.path.abspath(settings.UPLOAD_DIR)
    os.makedirs(upload_dir, exist_ok=True)
    local_path = os.path.join(upload_dir, filename)

    with open(local_path, "wb") as output_file:
        output_file.write(content)

    return local_path


def store_document(content: bytes, extension: str, content_type: str) -> str:
    """Store a document privately in Supabase Storage, or locally in development."""
    settings = get_settings()
    filename = f"{uuid.uuid4()}{extension}"

    if not settings.SUPABASE_URL or not settings.SUPABASE_SERVICE_ROLE_KEY:
        return _store_locally(content, filename)

    base_url = settings.SUPABASE_URL.rstrip("/")
    bucket = settings.SUPABASE_STORAGE_BUCKET

    headers = {
        "Authorization": f"Bearer {settings.SUPABASE_SERVICE_ROLE_KEY}",
        "apikey": settings.SUPABASE_SERVICE_ROLE_KEY,
    }

    # Upload directly to the existing private Supabase bucket.
    object_path = f"documents/{filename}"

    try:
        upload = requests.post(
            f"{base_url}/storage/v1/object/{bucket}/{object_path}",
            headers={
                **headers,
                "Content-Type": content_type,
                "x-upsert": "false",
            },
            data=content,
            timeout=60,
        )

        if upload.status_code not in (200, 201):
            logger.error(
                "Supabase upload failed: status=%s response=%s",
                upload.status_code,
                upload.text[:1000],
            )
            raise StorageError("Could not save the uploaded document")

    except requests.RequestException:
        logger.exception("Supabase Storage connection failed")
        raise StorageError("Could not connect to secure document storage")

    return f"supabase://{bucket}/{object_path}"
