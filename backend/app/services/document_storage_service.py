"""Private document storage with local-development and Supabase modes."""
from pathlib import Path
import os

import httpx

from app.core.config import SUPABASE_URL, SUPABASE_SECRET_KEY, SUPABASE_STORAGE_BUCKET

BACKEND_DIR = Path(__file__).resolve().parents[2]
LOCAL_DOCUMENT_DIR = BACKEND_DIR / "storage" / "documents"
LOCAL_DOCUMENT_DIR.mkdir(parents=True, exist_ok=True)


def cloud_storage_enabled() -> bool:
    return bool(SUPABASE_URL and SUPABASE_SECRET_KEY)


def _headers() -> dict:
    if not cloud_storage_enabled():
        raise RuntimeError("Supabase Storage is not configured.")
    return {"Authorization": f"Bearer {SUPABASE_SECRET_KEY}", "apikey": SUPABASE_SECRET_KEY}


def save_document_file(user_id: str, filename: str, content: bytes) -> str:
    """Persist bytes and return the storage key saved in documents.stored_filename."""
    if not cloud_storage_enabled():
        (LOCAL_DOCUMENT_DIR / filename).write_bytes(content)
        return filename

    storage_key = f"{user_id}/{filename}"
    url = f"{SUPABASE_URL}/storage/v1/object/{SUPABASE_STORAGE_BUCKET}/{storage_key}"
    headers = {**_headers(), "Content-Type": "application/octet-stream", "x-upsert": "false"}
    with httpx.Client(timeout=httpx.Timeout(60.0, connect=15.0)) as client:
        response = client.post(url, content=content, headers=headers)
        response.raise_for_status()
    return storage_key


def read_document_file(storage_key: str) -> bytes:
    if not cloud_storage_enabled():
        path = LOCAL_DOCUMENT_DIR / storage_key
        if not path.is_file():
            raise FileNotFoundError("The original document file was not found.")
        return path.read_bytes()

    url = f"{SUPABASE_URL}/storage/v1/object/{SUPABASE_STORAGE_BUCKET}/{storage_key}"
    with httpx.Client(timeout=httpx.Timeout(60.0, connect=15.0)) as client:
        response = client.get(url, headers=_headers())
        response.raise_for_status()
        return response.content


def delete_document_file(storage_key: str) -> bool:
    try:
        if not cloud_storage_enabled():
            (LOCAL_DOCUMENT_DIR / storage_key).unlink(missing_ok=True)
            return True
        url = f"{SUPABASE_URL}/storage/v1/object/{SUPABASE_STORAGE_BUCKET}/{storage_key}"
        with httpx.Client(timeout=30.0) as client:
            response = client.delete(url, headers=_headers())
            if response.status_code not in (200, 204, 404):
                response.raise_for_status()
        return True
    except (OSError, httpx.HTTPError):
        return False
