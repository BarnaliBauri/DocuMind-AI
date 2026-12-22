

import os
from pathlib import Path, PurePosixPath
from urllib.parse import quote

import httpx

from app.core.config import APP_ENV


BACKEND_DIR = Path(__file__).resolve().parents[2]
LOCAL_STORAGE_DIR = BACKEND_DIR / "storage" / "documents"

LOCAL_STORAGE_DIR.mkdir(parents=True, exist_ok=True)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_SECRET_KEY = os.getenv("SUPABASE_SECRET_KEY", "")
SUPABASE_STORAGE_BUCKET = os.getenv(
    "SUPABASE_STORAGE_BUCKET",
    "documents",
)

USE_SUPABASE = APP_ENV == "production"


def _storage_key(user_id: str, filename: str) -> str:
    """Create a safe user-specific storage path."""

    safe_user_id = Path(user_id).name
    safe_filename = Path(filename).name

    if not safe_user_id or not safe_filename:
        raise ValueError("Invalid document storage path.")

    return f"{safe_user_id}/{safe_filename}"


def _local_path(stored_filename: str) -> Path:
    """Resolve a local storage path without allowing traversal."""

    relative_path = PurePosixPath(stored_filename)

    if relative_path.is_absolute() or ".." in relative_path.parts:
        raise ValueError("Invalid document storage path.")

    path = (LOCAL_STORAGE_DIR / Path(*relative_path.parts)).resolve()

    if not path.is_relative_to(LOCAL_STORAGE_DIR.resolve()):
        raise ValueError("Invalid document storage path.")

    return path


def _supabase_headers() -> dict:
    if not SUPABASE_URL or not SUPABASE_SECRET_KEY:
        raise RuntimeError(
            "Supabase Storage configuration is missing."
        )

    return {
        "apikey": SUPABASE_SECRET_KEY,
        "Authorization": f"Bearer {SUPABASE_SECRET_KEY}",
    }


def _supabase_object_url(stored_filename: str) -> str:
    encoded_path = quote(stored_filename, safe="/")

    return (
        f"{SUPABASE_URL}/storage/v1/object/"
        f"{SUPABASE_STORAGE_BUCKET}/{encoded_path}"
    )


def save_document_file(
    user_id: str,
    filename: str,
    content: bytes,
) -> str:
    """Save a document locally or in Supabase Storage."""

    stored_filename = _storage_key(user_id, filename)

    if USE_SUPABASE:
        headers = _supabase_headers()
        headers["Content-Type"] = "application/octet-stream"
        headers["x-upsert"] = "false"

        response = httpx.post(
            _supabase_object_url(stored_filename),
            headers=headers,
            content=content,
            timeout=60.0,
        )

        if response.status_code not in (200, 201):
            raise RuntimeError(
                f"Supabase upload failed: {response.text}"
            )

    else:
        path = _local_path(stored_filename)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)

    return stored_filename


def read_document_file(stored_filename: str) -> bytes:
    """Read a document from local or Supabase Storage."""

    if USE_SUPABASE:
        response = httpx.get(
            _supabase_object_url(stored_filename),
            headers=_supabase_headers(),
            timeout=60.0,
        )

        if response.status_code == 404:
            raise FileNotFoundError(stored_filename)

        response.raise_for_status()
        return response.content

    path = _local_path(stored_filename)

    if not path.is_file():
        raise FileNotFoundError(stored_filename)

    return path.read_bytes()


def delete_document_file(stored_filename: str) -> bool:
    """Delete a document from local or Supabase Storage."""

    if USE_SUPABASE:
        response = httpx.delete(
            (
                f"{SUPABASE_URL}/storage/v1/object/"
                f"{SUPABASE_STORAGE_BUCKET}"
            ),
            headers={
                **_supabase_headers(),
                "Content-Type": "application/json",
            },
            json={"prefixes": [stored_filename]},
            timeout=60.0,
        )

        if response.status_code in (200, 204):
            return True

        if response.status_code == 404:
            return False

        response.raise_for_status()
        return False

    path = _local_path(stored_filename)

    if not path.is_file():
        return False

    path.unlink()
    return True
