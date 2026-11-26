"""Unit tests for Administrator Authentication, password hashing, and verification."""

import os
import sys
import tempfile
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db import create_admin, get_admin_by_username, init_db
from utils.security import hash_password, verify_password


@pytest.fixture
def temp_db():
    fd, path_str = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_path = Path(path_str)
    init_db(db_path)
    yield db_path
    if db_path.exists():
        try:
            os.remove(db_path)
        except Exception:
            pass


def test_password_hashing():
    """Verify PBKDF2 password hashing produces salted hashes that verify correctly."""
    plain = "SuperSecretPassword123!"
    hashed = hash_password(plain)
    assert hashed != plain
    assert "$" in hashed
    assert verify_password(plain, hashed) is True
    assert verify_password("WrongPassword", hashed) is False
    assert verify_password("", hashed) is False


def test_admin_creation_and_lookup(temp_db):
    """Verify creating admin and fetching by username."""
    created = create_admin(
        username="lead_operator",
        password="ValidPassword!789",
        full_name="Vikram Patel",
        email="vikram@msme.example.in",
        db_path=temp_db,
    )
    assert created is True

    admin = get_admin_by_username("lead_operator", db_path=temp_db)
    assert admin is not None
    assert admin["full_name"] == "Vikram Patel"
    assert verify_password("ValidPassword!789", admin["password_hash"]) is True
