"""SQLite Database management, schema definition, and CRUD operations."""

import os
import sqlite3
import sys
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import (
    DB_PATH,
    DATE_FORMAT,
    PRODUCT_CATEGORIES,
)
from utils.helpers import (
    calculate_warranty_expiry,
    calculate_warranty_status,
    format_date,
    parse_date,
)
from utils.security import (
    generate_passport_token,
    generate_product_id,
    hash_password,
)


@contextmanager
def get_db_connection(db_path: Path = DB_PATH):
    """Context manager for SQLite connections with row factories and foreign key support."""
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Path = DB_PATH) -> None:
    """Initialize database tables with constraints and indexes."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()

        # 1. Admins Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS admins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                full_name TEXT NOT NULL,
                email TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # 2. Products Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT UNIQUE NOT NULL,
                passport_token TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                manufacturer TEXT NOT NULL,
                category TEXT NOT NULL,
                description TEXT,
                model_number TEXT,
                serial_number TEXT UNIQUE NOT NULL,
                manufacturing_date TEXT NOT NULL,
                purchase_date TEXT NOT NULL,
                warranty_duration_months INTEGER NOT NULL,
                price_inr REAL NOT NULL,
                image_path TEXT,
                usage_hours_per_day REAL NOT NULL DEFAULT 8.0,
                contact_info TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

        # 3. Warranties Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS warranties (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT UNIQUE NOT NULL,
                start_date TEXT NOT NULL,
                duration_months INTEGER NOT NULL,
                expiry_date TEXT NOT NULL,
                status TEXT NOT NULL,
                remaining_days INTEGER NOT NULL,
                terms_conditions TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            );
            """
        )

        # 4. Service Records Table
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS service_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id TEXT NOT NULL,
                service_date TEXT NOT NULL,
                service_type TEXT NOT NULL,
                problem_description TEXT,
                repair_details TEXT,
                parts_replaced TEXT,
                technician_name TEXT NOT NULL,
                cost_inr REAL NOT NULL DEFAULT 0.0,
                next_recommended_service_date TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(product_id) ON DELETE CASCADE
            );
            """
        )

        # Indexes for fast lookups
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_pid ON products(product_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_token ON products(passport_token);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_products_serial ON products(serial_number);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_warranties_pid ON warranties(product_id);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_service_pid ON service_records(product_id);")


# ==========================================
# ADMIN AUTHENTICATION
# ==========================================

def get_admin_by_username(username: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve admin record by username."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM admins WHERE username = ?;", (username.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def create_admin(
    username: str,
    password: str,
    full_name: str,
    email: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> bool:
    """Create a new administrator account with PBKDF2 hashed password."""
    if not username or not password or not full_name:
        raise ValueError("Username, password, and full name are required.")
    hashed = hash_password(password)
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO admins (username, password_hash, full_name, email)
            VALUES (?, ?, ?, ?);
            """,
            (username.strip(), hashed, full_name.strip(), (email or "").strip()),
        )
        return True


def seed_default_admin(db_path: Path = DB_PATH) -> None:
    """Ensure at least one admin account exists for first run."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM admins;")
        row = cursor.fetchone()
        if row and row["count"] == 0:
            create_admin(
                username="admin",
                password="AdminPassword@123",
                full_name="Lead Operations Admin",
                email="admin@msme-dpp.local",
                db_path=db_path,
            )


# ==========================================
# PRODUCT CRUD
# ==========================================

def product_exists_by_serial(serial_number: str, exclude_id: Optional[str] = None, db_path: Path = DB_PATH) -> bool:
    """Check if a serial number already exists in the database."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if exclude_id:
            cursor.execute(
                "SELECT 1 FROM products WHERE serial_number = ? AND product_id != ?;",
                (serial_number.strip(), exclude_id),
            )
        else:
            cursor.execute(
                "SELECT 1 FROM products WHERE serial_number = ?;",
                (serial_number.strip(),),
            )
        return cursor.fetchone() is not None


def create_product(
    name: str,
    manufacturer: str,
    category: str,
    description: str,
    model_number: str,
    serial_number: str,
    manufacturing_date: str,
    purchase_date: str,
    warranty_duration_months: int,
    price_inr: float,
    image_path: Optional[str] = None,
    usage_hours_per_day: float = 8.0,
    contact_info: Optional[str] = None,
    product_id: Optional[str] = None,
    passport_token: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> Dict[str, Any]:
    """Register a new product and automatically initialize its warranty."""
    clean_serial = serial_number.strip()
    if product_exists_by_serial(clean_serial, db_path=db_path):
        raise ValueError(f"Serial number '{clean_serial}' is already registered.")

    pid = product_id or generate_product_id()
    token = passport_token or generate_passport_token()

    m_date_obj = parse_date(manufacturing_date)
    p_date_obj = parse_date(purchase_date)
    if not m_date_obj or not p_date_obj:
        raise ValueError("Invalid manufacturing or purchase date.")

    m_date_str = format_date(m_date_obj)
    p_date_str = format_date(p_date_obj)

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO products (
                product_id, passport_token, name, manufacturer, category,
                description, model_number, serial_number, manufacturing_date,
                purchase_date, warranty_duration_months, price_inr,
                image_path, usage_hours_per_day, contact_info
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                pid,
                token,
                name.strip(),
                manufacturer.strip(),
                category.strip(),
                (description or "").strip(),
                (model_number or "").strip(),
                clean_serial,
                m_date_str,
                p_date_str,
                int(warranty_duration_months),
                float(price_inr),
                image_path,
                float(usage_hours_per_day),
                (contact_info or "").strip(),
            ),
        )

        # Compute initial warranty
        exp_date_obj = calculate_warranty_expiry(p_date_obj, int(warranty_duration_months))
        exp_date_str = format_date(exp_date_obj)
        status, remaining_days = calculate_warranty_status(exp_date_obj)

        cursor.execute(
            """
            INSERT INTO warranties (
                product_id, start_date, duration_months, expiry_date,
                status, remaining_days, terms_conditions
            ) VALUES (?, ?, ?, ?, ?, ?, ?);
            """,
            (
                pid,
                p_date_str,
                int(warranty_duration_months),
                exp_date_str,
                status,
                remaining_days,
                "Standard manufacturer commercial warranty covering mechanical and electrical defects.",
            ),
        )

    return get_product_by_id(pid, db_path=db_path)


def get_product_by_id(product_id: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetch product details by unique product_id."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE product_id = ?;", (product_id.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def get_product_by_token(token: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Fetch product details by non-guessable passport token for public view."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products WHERE passport_token = ?;", (token.strip(),))
        row = cursor.fetchone()
        return dict(row) if row else None


def list_products(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """List all products ordered by registration date descending."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM products ORDER BY id DESC;")
        return [dict(row) for row in cursor.fetchall()]


def update_product(
    product_id: str,
    name: str,
    manufacturer: str,
    category: str,
    description: str,
    model_number: str,
    serial_number: str,
    manufacturing_date: str,
    purchase_date: str,
    warranty_duration_months: int,
    price_inr: float,
    usage_hours_per_day: float,
    contact_info: Optional[str] = None,
    image_path: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> bool:
    """Update product details and recalculate warranty."""
    clean_serial = serial_number.strip()
    if product_exists_by_serial(clean_serial, exclude_id=product_id, db_path=db_path):
        raise ValueError(f"Serial number '{clean_serial}' is used by another product.")

    m_date_obj = parse_date(manufacturing_date)
    p_date_obj = parse_date(purchase_date)
    if not m_date_obj or not p_date_obj:
        raise ValueError("Invalid manufacturing or purchase date.")

    m_date_str = format_date(m_date_obj)
    p_date_str = format_date(p_date_obj)

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        if image_path is not None:
            cursor.execute(
                """
                UPDATE products SET
                    name = ?, manufacturer = ?, category = ?, description = ?,
                    model_number = ?, serial_number = ?, manufacturing_date = ?,
                    purchase_date = ?, warranty_duration_months = ?, price_inr = ?,
                    usage_hours_per_day = ?, contact_info = ?, image_path = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE product_id = ?;
                """,
                (
                    name.strip(),
                    manufacturer.strip(),
                    category.strip(),
                    (description or "").strip(),
                    (model_number or "").strip(),
                    clean_serial,
                    m_date_str,
                    p_date_str,
                    int(warranty_duration_months),
                    float(price_inr),
                    float(usage_hours_per_day),
                    (contact_info or "").strip(),
                    image_path,
                    product_id,
                ),
            )
        else:
            cursor.execute(
                """
                UPDATE products SET
                    name = ?, manufacturer = ?, category = ?, description = ?,
                    model_number = ?, serial_number = ?, manufacturing_date = ?,
                    purchase_date = ?, warranty_duration_months = ?, price_inr = ?,
                    usage_hours_per_day = ?, contact_info = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE product_id = ?;
                """,
                (
                    name.strip(),
                    manufacturer.strip(),
                    category.strip(),
                    (description or "").strip(),
                    (model_number or "").strip(),
                    clean_serial,
                    m_date_str,
                    p_date_str,
                    int(warranty_duration_months),
                    float(price_inr),
                    float(usage_hours_per_day),
                    (contact_info or "").strip(),
                    product_id,
                ),
            )

        # Update corresponding warranty
        exp_date_obj = calculate_warranty_expiry(p_date_obj, int(warranty_duration_months))
        exp_date_str = format_date(exp_date_obj)
        status, remaining_days = calculate_warranty_status(exp_date_obj)

        cursor.execute(
            """
            UPDATE warranties SET
                start_date = ?, duration_months = ?, expiry_date = ?,
                status = ?, remaining_days = ?, updated_at = CURRENT_TIMESTAMP
            WHERE product_id = ?;
            """,
            (p_date_str, int(warranty_duration_months), exp_date_str, status, remaining_days, product_id),
        )
        return True


def delete_product(product_id: str, db_path: Path = DB_PATH) -> bool:
    """Delete a product and cascade delete warranties and service records."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM products WHERE product_id = ?;", (product_id,))
        return cursor.rowcount > 0


# ==========================================
# WARRANTY MANAGEMENT
# ==========================================

def get_warranty_by_product_id(product_id: str, db_path: Path = DB_PATH) -> Optional[Dict[str, Any]]:
    """Retrieve warranty record for a product and dynamically refresh status for today."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM warranties WHERE product_id = ?;", (product_id,))
        row = cursor.fetchone()
        if not row:
            return None

        w_dict = dict(row)
        # Recalculate based on real-time current date
        exp_date = parse_date(w_dict["expiry_date"])
        status, remaining = calculate_warranty_status(exp_date)
        w_dict["status"] = status
        w_dict["remaining_days"] = remaining
        return w_dict


def list_warranties_with_products(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """List all warranties combined with product metadata and refreshed statuses."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                w.id as warranty_id,
                w.product_id,
                p.name as product_name,
                p.category,
                p.manufacturer,
                p.serial_number,
                w.start_date,
                w.duration_months,
                w.expiry_date,
                w.terms_conditions
            FROM warranties w
            JOIN products p ON w.product_id = p.product_id
            ORDER BY w.id DESC;
            """
        )
        rows = cursor.fetchall()
        result = []
        for r in rows:
            item = dict(r)
            status, remaining = calculate_warranty_status(item["expiry_date"])
            item["status"] = status
            item["remaining_days"] = remaining
            result.append(item)
        return result


def update_warranty(
    product_id: str,
    duration_months: int,
    terms_conditions: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> bool:
    """Update warranty duration and terms, syncing with product purchase date."""
    prod = get_product_by_id(product_id, db_path=db_path)
    if not prod:
        return False

    p_date = parse_date(prod["purchase_date"])
    exp_date = calculate_warranty_expiry(p_date, int(duration_months))
    exp_str = format_date(exp_date)
    status, remaining = calculate_warranty_status(exp_date)

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            UPDATE warranties SET
                duration_months = ?, expiry_date = ?, status = ?,
                remaining_days = ?, terms_conditions = coalesce(?, terms_conditions),
                updated_at = CURRENT_TIMESTAMP
            WHERE product_id = ?;
            """,
            (int(duration_months), exp_str, status, remaining, terms_conditions, product_id),
        )
        cursor.execute(
            """
            UPDATE products SET
                warranty_duration_months = ?, updated_at = CURRENT_TIMESTAMP
            WHERE product_id = ?;
            """,
            (int(duration_months), product_id),
        )
        return True


# ==========================================
# SERVICE RECORDS CRUD
# ==========================================

def add_service_record(
    product_id: str,
    service_date: str,
    service_type: str,
    problem_description: str,
    repair_details: str,
    parts_replaced: str,
    technician_name: str,
    cost_inr: float,
    next_recommended_service_date: Optional[str] = None,
    db_path: Path = DB_PATH,
) -> int:
    """Add a new service and maintenance record."""
    s_date_obj = parse_date(service_date)
    if not s_date_obj:
        raise ValueError("Invalid service date.")
    s_date_str = format_date(s_date_obj)

    next_date_str = None
    if next_recommended_service_date:
        next_obj = parse_date(next_recommended_service_date)
        if next_obj:
            next_date_str = format_date(next_obj)

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO service_records (
                product_id, service_date, service_type, problem_description,
                repair_details, parts_replaced, technician_name,
                cost_inr, next_recommended_service_date
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                product_id,
                s_date_str,
                service_type.strip(),
                (problem_description or "").strip(),
                (repair_details or "").strip(),
                (parts_replaced or "").strip(),
                technician_name.strip(),
                float(cost_inr or 0.0),
                next_date_str,
            ),
        )
        return cursor.lastrowid


def get_service_records_by_product(product_id: str, db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """Retrieve all service records for a product ordered by service date descending."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM service_records WHERE product_id = ? ORDER BY id DESC;",
            (product_id,),
        )
        return [dict(row) for row in cursor.fetchall()]


def list_all_service_records(db_path: Path = DB_PATH) -> List[Dict[str, Any]]:
    """List all service records joined with product information."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT 
                s.*,
                p.name as product_name,
                p.category,
                p.serial_number
            FROM service_records s
            JOIN products p ON s.product_id = p.product_id
            ORDER BY s.id DESC;
            """
        )
        return [dict(row) for row in cursor.fetchall()]


def delete_service_record(record_id: int, db_path: Path = DB_PATH) -> bool:
    """Delete a service record by its ID."""
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM service_records WHERE id = ?;", (record_id,))
        return cursor.rowcount > 0


# ==========================================
# AGGREGATIONS & DASHBOARD STATS
# ==========================================

def get_dashboard_metrics(db_path: Path = DB_PATH) -> Dict[str, Any]:
    """Calculate key database metrics for the admin dashboard."""
    warranties = list_warranties_with_products(db_path=db_path)
    total_products = len(warranties)
    active_warranties = sum(1 for w in warranties if w["status"] == "Active")
    expiring_soon = sum(1 for w in warranties if w["status"] == "Expiring Soon")
    expired_warranties = sum(1 for w in warranties if w["status"] == "Expired")

    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count, COALESCE(SUM(cost_inr), 0) as total_cost FROM service_records;")
        srv = cursor.fetchone()
        total_services = srv["count"] if srv else 0
        total_service_cost = srv["total_cost"] if srv else 0.0

    return {
        "total_products": total_products,
        "active_warranties": active_warranties,
        "expiring_soon": expiring_soon,
        "expired_warranties": expired_warranties,
        "total_services": total_services,
        "total_service_cost": total_service_cost,
    }


# ==========================================
# SAMPLE DEMONSTRATION DATA SEEDER
# ==========================================

def seed_sample_demonstration_data(db_path: Path = DB_PATH, force: bool = False) -> bool:
    """
    Seed 5 representative industrial sample products with warranty and service history.
    Guaranteed not to duplicate records on repeated application launches.
    """
    with get_db_connection(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM products WHERE serial_number LIKE 'SAMPLE-%';")
        sample_count = cursor.fetchone()["count"]

    if sample_count >= 5 and not force:
        return False  # Already seeded

    today = date.today()

    sample_products = [
        {
            "name": "Industrial Multistage Water Pump (5 HP)",
            "product_id": "DPP-2024-PUMP01",
            "passport_token": "token_water_pump_sample_001_secure",
            "manufacturer": "Kirloskar Brothers Machinery Ltd",
            "category": "Industrial Pumps & Fluid Systems",
            "description": "Heavy-duty centrifugal multistage pump with stainless steel impellers, mechanical seal, and Class F insulation.",
            "model_number": "KB-MSP-500",
            "serial_number": "SAMPLE-WP-2024-9841",
            "m_days_ago": 420,
            "p_days_ago": 390,
            "warranty_months": 24,
            "price_inr": 85000.0,
            "usage_hours": 12.0,
            "contact_info": "support@kirloskar-sample.in | +91 20 2744 2000",
            "services": [
                {
                    "days_ago": 180,
                    "type": "Routine Preventive Maintenance",
                    "problem": "Scheduled semi-annual maintenance checkup.",
                    "repair": "Lubricated bearings, inspected mechanical seal, aligned coupling.",
                    "parts": "SKF Ball Bearings, Synthetic Grease, Gasket Kit",
                    "tech": "Ramesh Kumar (Senior Tech)",
                    "cost": 6500.0,
                    "next_days": 180,
                },
                {
                    "days_ago": 45,
                    "type": "Corrective Breakdown Repair",
                    "problem": "Minor seal leakage observed during high-pressure cycle.",
                    "repair": "Replaced worn primary mechanical seal face and tested pressure.",
                    "parts": "Silicon Carbide Mechanical Seal",
                    "tech": "Sunil Verma",
                    "cost": 4200.0,
                    "next_days": 120,
                },
            ],
        },
        {
            "name": "Three-Phase Induction Electric Motor (15 kW)",
            "product_id": "DPP-2024-MTR02",
            "passport_token": "token_electric_motor_sample_002_secure",
            "manufacturer": "Bharat Bijlee Engineering",
            "category": "Electric Motors & Drives",
            "description": "High-efficiency IE3 Squirrel Cage induction motor, 415V, 50Hz, IP55 enclosed for harsh industrial plant environments.",
            "model_number": "BBE-IE3-15KW",
            "serial_number": "SAMPLE-MTR-2024-4112",
            "m_days_ago": 300,
            "p_days_ago": 280,
            "warranty_months": 18,
            "price_inr": 62000.0,
            "usage_hours": 16.0,
            "contact_info": "service@bb-motors.example.com | 1800-209-1234",
            "services": [
                {
                    "days_ago": 90,
                    "type": "Routine Preventive Maintenance",
                    "problem": "Vibration analysis showed slight high-frequency anomaly.",
                    "repair": "Cleaned terminal box, balanced rotor dynamically, re-torqued mount bolts.",
                    "parts": "Terminal Lugs, Anti-vibration pads",
                    "tech": "Anand Mohan",
                    "cost": 3800.0,
                    "next_days": 90,
                }
            ],
        },
        {
            "name": "Rotary Screw Industrial Air Compressor (20 HP)",
            "product_id": "DPP-2023-CMP03",
            "passport_token": "token_air_compressor_sample_003_secure",
            "manufacturer": "Elgi Equipments Coimbatore",
            "category": "Air Compressors & Pneumatics",
            "description": "Oil-lubricated rotary screw air compressor with integrated refrigerated air dryer and micro-controller.",
            "model_number": "EG-20-8.5B",
            "serial_number": "SAMPLE-CMP-2023-7729",
            "m_days_ago": 600,
            "p_days_ago": 580,
            "warranty_months": 12,
            "price_inr": 210000.0,
            "usage_hours": 18.0,
            "contact_info": "care@elgi-industrial.example.com | +91 422 2589 000",
            "services": [
                {
                    "days_ago": 365,
                    "type": "Routine Preventive Maintenance",
                    "problem": "Annual 2000-hour comprehensive service package.",
                    "repair": "Replaced air/oil filters, separator element, refilled synthetic oil.",
                    "parts": "Air Filter, Oil Filter, Air-Oil Separator, Ultra-Coolant",
                    "tech": "P. Selvaraj",
                    "cost": 18500.0,
                    "next_days": 180,
                },
                {
                    "days_ago": 60,
                    "type": "Overhaul & Reconditioning",
                    "problem": "Elevated discharge temperature alert on panel.",
                    "repair": "Cleaned aftercooler radiator fins and replaced thermal valve.",
                    "parts": "Thermostatic Valve Cartridge",
                    "tech": "K. Murugan",
                    "cost": 9200.0,
                    "next_days": 120,
                },
            ],
        },
        {
            "name": "Silent Diesel Industrial Generator (50 kVA)",
            "product_id": "DPP-2024-GEN04",
            "passport_token": "token_generator_sample_004_secure",
            "manufacturer": "Mahindra Powerol Gensets",
            "category": "Power Generators & Alternators",
            "description": "CPCB-IV compliant soundproof diesel generator set with AMF panel, water-cooled turbocharged engine.",
            "model_number": "MP-50-KVA-SILENT",
            "serial_number": "SAMPLE-GEN-2024-3310",
            "m_days_ago": 150,
            "p_days_ago": 130,
            "warranty_months": 24,
            "price_inr": 485000.0,
            "usage_hours": 6.0,
            "contact_info": "powerol.support@mahindra.example.in | 1800-419-1999",
            "services": [
                {
                    "days_ago": 40,
                    "type": "Routine Preventive Maintenance",
                    "problem": "First 100-hour break-in inspection and fluid change.",
                    "repair": "Changed lube oil, replaced primary diesel fuel filter, tested AMF switchover.",
                    "parts": "15W40 Engine Oil, Fuel Filter Element",
                    "tech": "Virendra Singh",
                    "cost": 7500.0,
                    "next_days": 150,
                }
            ],
        },
        {
            "name": "Automatic Form-Fill-Seal Packaging Machine",
            "product_id": "DPP-2023-PKG05",
            "passport_token": "token_packaging_sample_005_secure",
            "manufacturer": "Nichrome Packaging Solutions",
            "category": "Packaging & Processing Machinery",
            "description": "High-speed vertical form-fill-seal pouch packaging machine with multi-head weigh scale and PLC touchscreen controller.",
            "model_number": "NC-VFFS-900",
            "serial_number": "SAMPLE-PKG-2023-1188",
            "m_days_ago": 400,
            "p_days_ago": 370,
            "warranty_months": 12,
            "price_inr": 740000.0,
            "usage_hours": 14.0,
            "contact_info": "service@nichrome-sample.com | +91 20 6601 1000",
            "services": [
                {
                    "days_ago": 190,
                    "type": "Calibration & Inspection",
                    "problem": "Routine calibration of load cells and temperature controllers.",
                    "repair": "Calibrated four-head load cells against Class F certified weights.",
                    "parts": "Sealing Jaws Teflon Tape, Thermocouple Probe",
                    "tech": "Deepak Joshi",
                    "cost": 11000.0,
                    "next_days": 180,
                },
                {
                    "days_ago": 20,
                    "type": "Corrective Breakdown Repair",
                    "problem": "Pneumatic cylinder sticking on horizontal sealing jaw.",
                    "repair": "Replaced pneumatic cylinder seal kit and lubricated guide shafts.",
                    "parts": "Pneumatic Cylinder Seal Kit",
                    "tech": "Deepak Joshi",
                    "cost": 5400.0,
                    "next_days": 90,
                },
            ],
        },
    ]

    for p in sample_products:
        m_date = today - timedelta(days=p["m_days_ago"])
        p_date = today - timedelta(days=p["p_days_ago"])

        # Check if already exists by product_id or serial
        existing = get_product_by_id(p["product_id"], db_path=db_path)
        if existing:
            continue

        try:
            create_product(
                name=p["name"],
                manufacturer=p["manufacturer"],
                category=p["category"],
                description=p["description"],
                model_number=p["model_number"],
                serial_number=p["serial_number"],
                manufacturing_date=format_date(m_date),
                purchase_date=format_date(p_date),
                warranty_duration_months=p["warranty_months"],
                price_inr=p["price_inr"],
                image_path=None,
                usage_hours_per_day=p["usage_hours"],
                contact_info=p["contact_info"],
                product_id=p["product_id"],
                passport_token=p["passport_token"],
                db_path=db_path,
            )

            # Add services
            for s in p["services"]:
                s_date = today - timedelta(days=s["days_ago"])
                next_date = s_date + timedelta(days=s["next_days"])
                add_service_record(
                    product_id=p["product_id"],
                    service_date=format_date(s_date),
                    service_type=s["type"],
                    problem_description=s["problem"],
                    repair_details=s["repair"],
                    parts_replaced=s["parts"],
                    technician_name=s["tech"],
                    cost_inr=s["cost"],
                    next_recommended_service_date=format_date(next_date),
                    db_path=db_path,
                )
        except Exception as e:
            # Continue gracefully if single item fails
            continue

    return True
