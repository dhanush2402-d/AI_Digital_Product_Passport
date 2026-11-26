"""Security utilities: PBKDF2 password hashing, secure token generation, and product ID creation."""

import hashlib
import hmac
import os
import random
import secrets
import string
from datetime import datetime

PBKDF2_ITERATIONS = 200_000
HASH_ALGORITHM = "sha256"


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a secure random salt."""
    if not password or not isinstance(password, str):
        raise ValueError("Password must be a non-empty string.")
    salt = os.urandom(16)
    key = hashlib.pbkdf2_hmac(
        HASH_ALGORITHM,
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"{salt.hex()}${key.hex()}"


def verify_password(password: str, hashed: str) -> bool:
    """Verify a plaintext password against a stored salt$hash string."""
    if not password or not hashed or "$" not in hashed:
        return False
    try:
        salt_hex, key_hex = hashed.split("$", 1)
        salt = bytes.fromhex(salt_hex)
        expected_key = bytes.fromhex(key_hex)
        computed_key = hashlib.pbkdf2_hmac(
            HASH_ALGORITHM,
            password.encode("utf-8"),
            salt,
            PBKDF2_ITERATIONS,
        )
        return hmac.compare_digest(expected_key, computed_key)
    except Exception:
        return False


def generate_passport_token(length: int = 32) -> str:
    """Generate a non-guessable, URL-safe random token for public passport access."""
    return secrets.token_urlsafe(length)


def generate_product_id(prefix: str = "DPP") -> str:
    """Generate a standardized unique product ID: DPP-YYYY-XXXXX."""
    year = datetime.now().year
    random_suffix = "".join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(5))
    return f"{prefix}-{year}-{random_suffix}"
