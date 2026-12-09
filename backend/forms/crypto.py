"""Field-level encryption (decision 0003, D14): AES-256-GCM, key from PV_FIELD_KEY."""

import base64
import os

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured

NONCE_BYTES = 12


def _key() -> bytes:
    raw = getattr(settings, "PV_FIELD_KEY", "")
    if not raw:
        raise ImproperlyConfigured("PV_FIELD_KEY must be set (base64, 32 bytes)")
    key = base64.b64decode(raw)
    if len(key) != 32:
        raise ImproperlyConfigured("PV_FIELD_KEY must decode to 32 bytes")
    return key


def encrypt(plaintext: str, aad: bytes) -> bytes:
    # aad binds the value to its form and field, so a ciphertext cannot be moved elsewhere.
    nonce = os.urandom(NONCE_BYTES)
    return nonce + AESGCM(_key()).encrypt(nonce, plaintext.encode("utf-8"), aad)


def decrypt(blob: bytes, aad: bytes) -> str:
    # Raises cryptography.exceptions.InvalidTag on a wrong key, wrong aad or tampered data.
    nonce, body = blob[:NONCE_BYTES], blob[NONCE_BYTES:]
    return AESGCM(_key()).decrypt(nonce, body, aad).decode("utf-8")


def field_aad(form_id: int, field_id: int) -> bytes:
    return f"{form_id}:{field_id}".encode()
