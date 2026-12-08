"""Password hashing with Argon2id (decision 0003).

The hasher's defaults are Argon2id. Only the encoded hash is stored;
the plaintext password is never kept.
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

MIN_PASSWORD_LENGTH = 12

_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(stored_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(stored_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def is_long_enough(password: str) -> bool:
    return len(password) >= MIN_PASSWORD_LENGTH
