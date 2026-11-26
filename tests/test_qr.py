"""Unit tests for QR code generation and passport URL formatting."""

import os
import sys
import tempfile
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from modules.qr_generator import (
    build_passport_url,
    generate_product_qr_code,
    get_or_create_qr_code,
    get_qr_image_bytes,
)


@pytest.fixture
def temp_assets_dir():
    with tempfile.TemporaryDirectory() as tmp_dir:
        yield Path(tmp_dir)


def test_passport_url_construction():
    """Verify passport URL contains base URL and non-guessable token without credentials."""
    token = "sec_token_abc1234567890"
    url = build_passport_url(token, base_url="https://passport.msme.gov.in")
    assert url == "https://passport.msme.gov.in/?token=sec_token_abc1234567890"
    assert "password" not in url
    assert "admin" not in url


def test_generate_product_qr_code(temp_assets_dir):
    """Verify high-resolution QR image is created on disk as valid PNG file."""
    product_id = "DPP-2024-TEST01"
    token = "token_unique_xyz987"
    qr_path = generate_product_qr_code(
        product_id=product_id,
        passport_token=token,
        save_dir=temp_assets_dir,
    )

    assert qr_path.exists()
    assert qr_path.suffix == ".png"
    assert qr_path.stat().st_size > 0

    # Test reading bytes
    qr_bytes = get_qr_image_bytes(qr_path)
    assert qr_bytes is not None
    assert len(qr_bytes) > 100
    # PNG signature check: \x89PNG\r\n\x1a\n
    assert qr_bytes.startswith(b"\x89PNG")


def test_get_or_create_qr_code_reuse(temp_assets_dir):
    """Verify get_or_create_qr_code does not rewrite file if it already exists."""
    product_id = "DPP-2024-REUSE"
    token = "token_reuse_123"

    p1 = get_or_create_qr_code(product_id, token, save_dir=temp_assets_dir)
    mtime1 = p1.stat().st_mtime

    p2 = get_or_create_qr_code(product_id, token, save_dir=temp_assets_dir)
    mtime2 = p2.stat().st_mtime

    assert p1 == p2
    assert mtime1 == mtime2
