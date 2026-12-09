"""Local file storage for development; the same interface maps to S3-compatible storage later."""

import uuid
from pathlib import Path

from django.conf import settings


def _root() -> Path:
    root = Path(settings.PV_STORAGE_DIR)
    root.mkdir(parents=True, exist_ok=True)
    return root


def save(user_id: int, data: bytes) -> str:
    key = f"{user_id}/{uuid.uuid4().hex}"
    path = _root() / key
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return key


def path_for(key: str) -> Path:
    root = _root().resolve()
    path = (root / key).resolve()
    if root not in path.parents:
        raise ValueError("storage key escapes the storage root")
    return path


def delete(key: str) -> None:
    path_for(key).unlink(missing_ok=True)
