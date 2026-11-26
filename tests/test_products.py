"""Unit tests for Product Registration, validation, duplicate prevention, and editing."""

import os
import sys
import tempfile
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db import (
    create_product,
    get_product_by_id,
    get_product_by_token,
    init_db,
    product_exists_by_serial,
    update_product,
)
from utils.helpers import validate_product_inputs
from utils.security import generate_product_id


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


def test_product_registration(temp_db):
    """Test standard product registration and token generation."""
    prod = create_product(
        name="CNC Milling Machine",
        manufacturer="BFW Machining India",
        category="Packaging & Processing Machinery",
        description="High precision 3-axis CNC vertical milling machine.",
        model_number="BFW-VF-300",
        serial_number="CNC-IND-5521",
        manufacturing_date="15-03-2024",
        purchase_date="20-03-2024",
        warranty_duration_months=24,
        price_inr=950000.0,
        usage_hours_per_day=16.0,
        db_path=temp_db,
    )

    assert prod is not None
    assert prod["product_id"].startswith("DPP-")
    assert len(prod["passport_token"]) >= 20
    assert prod["serial_number"] == "CNC-IND-5521"

    # Lookup by token
    by_token = get_product_by_token(prod["passport_token"], db_path=temp_db)
    assert by_token is not None
    assert by_token["product_id"] == prod["product_id"]


def test_duplicate_serial_prevention(temp_db):
    """Verify that registering duplicate serial numbers is strictly prevented."""
    create_product(
        name="Air Compressor 10HP",
        manufacturer="Atlas Industrial",
        category="Air Compressors & Pneumatics",
        description="Direct drive rotary compressor",
        model_number="AT-10",
        serial_number="DUP-SN-1001",
        manufacturing_date="01-01-2024",
        purchase_date="05-01-2024",
        warranty_duration_months=12,
        price_inr=120000.0,
        db_path=temp_db,
    )

    assert product_exists_by_serial("DUP-SN-1001", db_path=temp_db) is True

    with pytest.raises(ValueError, match="already registered"):
        create_product(
            name="Air Compressor 10HP (Copy)",
            manufacturer="Other Vendor",
            category="Air Compressors & Pneumatics",
            description="Duplicate attempt",
            model_number="AT-10",
            serial_number="DUP-SN-1001",  # Same serial
            manufacturing_date="01-01-2024",
            purchase_date="05-01-2024",
            warranty_duration_months=12,
            price_inr=120000.0,
            db_path=temp_db,
        )


def test_product_update(temp_db):
    """Verify updating product details and price."""
    prod = create_product(
        name="Hydraulic Press",
        manufacturer="Godrej Tooling",
        category="General Industrial Equipment",
        description="20 Ton hydraulic press",
        model_number="HP-20T",
        serial_number="HP-SN-3301",
        manufacturing_date="10-02-2024",
        purchase_date="15-02-2024",
        warranty_duration_months=12,
        price_inr=300000.0,
        db_path=temp_db,
    )

    pid = prod["product_id"]

    success = update_product(
        product_id=pid,
        name="Hydraulic Press 20T Upgraded",
        manufacturer="Godrej Tooling",
        category="General Industrial Equipment",
        description="20 Ton upgraded with digital pressure readout",
        model_number="HP-20T-V2",
        serial_number="HP-SN-3301",
        manufacturing_date="10-02-2024",
        purchase_date="15-02-2024",
        warranty_duration_months=18,
        price_inr=340000.0,
        usage_hours_per_day=10.0,
        db_path=temp_db,
    )

    assert success is True
    updated = get_product_by_id(pid, db_path=temp_db)
    assert updated["name"] == "Hydraulic Press 20T Upgraded"
    assert updated["price_inr"] == 340000.0
    assert updated["warranty_duration_months"] == 18


def test_input_validation():
    """Verify input validation helper rules."""
    valid, _ = validate_product_inputs(
        name="Valid Name",
        manufacturer="Valid Mfg",
        category="Industrial Pumps & Fluid Systems",
        serial_number="SN-12345",
        price=5000.0,
        usage_hours_per_day=8.0,
        warranty_months=12,
    )
    assert valid is True

    invalid, msg = validate_product_inputs(
        name="",  # Empty name
        manufacturer="Valid Mfg",
        category="Industrial Pumps & Fluid Systems",
        serial_number="SN-12345",
        price=5000.0,
        usage_hours_per_day=8.0,
        warranty_months=12,
    )
    assert invalid is False
    assert "Product Name" in msg
