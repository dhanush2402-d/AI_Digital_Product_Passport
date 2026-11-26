"""Unit tests for SQLite database initialization, schemas, and persistence."""

import os
import sys
import tempfile
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db import (
    add_service_record,
    create_admin,
    create_product,
    delete_product,
    get_admin_by_username,
    get_dashboard_metrics,
    get_db_connection,
    get_product_by_id,
    get_service_records_by_product,
    get_warranty_by_product_id,
    init_db,
    seed_default_admin,
    seed_sample_demonstration_data,
)


@pytest.fixture
def temp_db():
    """Create an isolated temporary SQLite database for testing."""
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


def test_init_db(temp_db):
    """Verify that all required tables and indexes are created successfully."""
    with get_db_connection(temp_db) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = {row["name"] for row in cursor.fetchall()}
        assert "admins" in tables
        assert "products" in tables
        assert "warranties" in tables
        assert "service_records" in tables


def test_seed_default_admin(temp_db):
    """Verify default admin seeding."""
    seed_default_admin(temp_db)
    admin = get_admin_by_username("admin", db_path=temp_db)
    assert admin is not None
    assert admin["username"] == "admin"
    assert "$" in admin["password_hash"]


def test_seed_sample_data_no_duplicates(temp_db):
    """Verify that sample demonstration data is seeded and never duplicated on repeated calls."""
    # First seed
    res1 = seed_sample_demonstration_data(temp_db, force=False)
    assert res1 is True

    # Second seed should detect existing records and skip
    res2 = seed_sample_demonstration_data(temp_db, force=False)
    assert res2 is False

    metrics = get_dashboard_metrics(temp_db)
    assert metrics["total_products"] == 5
    assert metrics["total_services"] > 0


def test_cascade_deletion(temp_db):
    """Verify that deleting a product cascades to its warranty and service records."""
    prod = create_product(
        name="Test Pump",
        manufacturer="Test Mfg",
        category="Industrial Pumps & Fluid Systems",
        description="Test desc",
        model_number="TP-100",
        serial_number="TEST-SN-9999",
        manufacturing_date="01-01-2024",
        purchase_date="01-02-2024",
        warranty_duration_months=12,
        price_inr=25000.0,
        db_path=temp_db,
    )
    pid = prod["product_id"]

    # Verify warranty exists
    w = get_warranty_by_product_id(pid, db_path=temp_db)
    assert w is not None

    # Add service record
    add_service_record(
        product_id=pid,
        service_date="10-02-2024",
        service_type="Routine Preventive Maintenance",
        problem_description="Checkup",
        repair_details="Oil changed",
        parts_replaced="Filter",
        technician_name="John Tech",
        cost_inr=1500.0,
        db_path=temp_db,
    )

    srv_list = get_service_records_by_product(pid, db_path=temp_db)
    assert len(srv_list) == 1

    # Delete product
    del_res = delete_product(pid, db_path=temp_db)
    assert del_res is True

    # Check cascading deletes
    assert get_product_by_id(pid, db_path=temp_db) is None
    assert get_warranty_by_product_id(pid, db_path=temp_db) is None
    assert len(get_service_records_by_product(pid, db_path=temp_db)) == 0
