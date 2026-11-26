"""Unit tests for Warranty calculation, date math, and dynamic status."""

import os
import sys
import tempfile
from datetime import date, timedelta
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db import (
    create_product,
    get_warranty_by_product_id,
    init_db,
    update_warranty,
)
from utils.helpers import (
    calculate_warranty_expiry,
    calculate_warranty_status,
    format_date,
    format_inr,
    parse_date,
)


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


def test_warranty_expiry_calculation():
    """Verify month addition for warranty expiry."""
    p_date = date(2024, 1, 15)
    exp_12 = calculate_warranty_expiry(p_date, 12)
    assert exp_12 == date(2025, 1, 15)

    exp_18 = calculate_warranty_expiry(p_date, 18)
    assert exp_18 == date(2025, 7, 15)


def test_warranty_status_determination():
    """Verify Active, Expiring Soon, and Expired classifications based on reference date."""
    today = date(2024, 6, 1)

    # Expired
    past_exp = today - timedelta(days=10)
    status_exp, rem_exp = calculate_warranty_status(past_exp, reference_date=today)
    assert status_exp == "Expired"
    assert rem_exp < 0

    # Expiring soon (e.g. 15 days left)
    soon_exp = today + timedelta(days=15)
    status_soon, rem_soon = calculate_warranty_status(soon_exp, reference_date=today)
    assert status_soon == "Expiring Soon"
    assert rem_soon == 15

    # Active (e.g. 180 days left)
    active_exp = today + timedelta(days=180)
    status_act, rem_act = calculate_warranty_status(active_exp, reference_date=today)
    assert status_act == "Active"
    assert rem_act == 180


def test_update_warranty(temp_db):
    """Test modifying warranty duration in database."""
    today = date.today()
    p_str = format_date(today)

    prod = create_product(
        name="Chiller Unit",
        manufacturer="BlueStar HVAC",
        category="HVAC & Industrial Cooling",
        description="10 TR Air-cooled chiller",
        model_number="BS-CH-10",
        serial_number="CHILLER-SN-8821",
        manufacturing_date=p_str,
        purchase_date=p_str,
        warranty_duration_months=12,
        price_inr=450000.0,
        db_path=temp_db,
    )

    pid = prod["product_id"]
    w_initial = get_warranty_by_product_id(pid, db_path=temp_db)
    assert w_initial["duration_months"] == 12

    # Extend warranty to 36 months
    update_warranty(pid, duration_months=36, terms_conditions="Extended AMC Agreement", db_path=temp_db)

    w_updated = get_warranty_by_product_id(pid, db_path=temp_db)
    assert w_updated["duration_months"] == 36
    assert w_updated["terms_conditions"] == "Extended AMC Agreement"


def test_inr_formatting():
    """Verify Indian Rupee currency string formatting."""
    assert "₹" in format_inr(150000)
    assert "1,50,000.00" in format_inr(150000)
    assert "₹ 0.00" == format_inr(0)
    assert "₹ 9,99,999.00" in format_inr(999999)
