"""Helper utilities for formatting dates, currency, warranty calculation, and input validation."""

import re
from datetime import date, datetime, timedelta
from typing import Optional, Tuple
from dateutil.relativedelta import relativedelta
from config import CURRENCY_SYMBOL, DATE_FORMAT, EXPIRING_SOON_THRESHOLD_DAYS


def parse_date(date_val) -> Optional[date]:
    """Parse a date value (string or date/datetime) into a date object."""
    if date_val is None or date_val == "":
        return None
    if isinstance(date_val, date) and not isinstance(date_val, datetime):
        return date_val
    if isinstance(date_val, datetime):
        return date_val.date()
    if isinstance(date_val, str):
        # Try Indian standard format DD-MM-YYYY first, then ISO YYYY-MM-DD
        for fmt in [DATE_FORMAT, "%Y-%m-%d", "%d/%m/%Y"]:
            try:
                return datetime.strptime(date_val.strip(), fmt).date()
            except ValueError:
                continue
    return None


def format_date(date_val) -> str:
    """Format a date into Indian standard format DD-MM-YYYY."""
    d = parse_date(date_val)
    if d is None:
        return "N/A"
    return d.strftime(DATE_FORMAT)


def format_inr(amount: Optional[float]) -> str:
    """Format a numerical amount into Indian Rupee format (e.g. ₹ 1,50,000.00)."""
    if amount is None:
        return f"{CURRENCY_SYMBOL} 0.00"
    try:
        val = float(amount)
    except (ValueError, TypeError):
        return f"{CURRENCY_SYMBOL} 0.00"

    is_negative = val < 0
    val = abs(val)

    # Format with 2 decimal places
    parts = f"{val:.2f}".split(".")
    integer_part = parts[0]
    decimal_part = parts[1]

    # Indian number grouping: right-most 3 digits, then groups of 2
    if len(integer_part) > 3:
        last_three = integer_part[-3:]
        remaining = integer_part[:-3]
        groups = []
        while len(remaining) > 2:
            groups.insert(0, remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.insert(0, remaining)
        formatted_int = ",".join(groups) + "," + last_three
    else:
        formatted_int = integer_part

    prefix = "-" if is_negative else ""
    return f"{prefix}{CURRENCY_SYMBOL} {formatted_int}.{decimal_part}"


def calculate_warranty_expiry(purchase_date_val, duration_months: int) -> Optional[date]:
    """Calculate warranty expiry date from purchase date and duration in months."""
    p_date = parse_date(purchase_date_val)
    if p_date is None or duration_months is None or duration_months < 0:
        return None
    return p_date + relativedelta(months=int(duration_months))


def calculate_warranty_status(expiry_date_val, reference_date: Optional[date] = None) -> Tuple[str, int]:
    """
    Calculate warranty status and remaining days relative to reference_date (defaults to today).
    Returns (status: 'Active' | 'Expiring Soon' | 'Expired', days_remaining: int).
    """
    exp_date = parse_date(expiry_date_val)
    if exp_date is None:
        return "Expired", 0

    today = reference_date or date.today()
    remaining = (exp_date - today).days

    if remaining < 0:
        return "Expired", remaining
    elif remaining <= EXPIRING_SOON_THRESHOLD_DAYS:
        return "Expiring Soon", remaining
    else:
        return "Active", remaining


def validate_serial_number(serial: str) -> Tuple[bool, str]:
    """Validate that serial number is non-empty, alphanumeric with allowed separators."""
    if not serial or not serial.strip():
        return False, "Serial number cannot be empty."
    s = serial.strip()
    if len(s) < 3 or len(s) > 50:
        return False, "Serial number must be between 3 and 50 characters."
    if not re.match(r"^[A-Za-z0-9\-_./]+$", s):
        return False, "Serial number may only contain letters, numbers, hyphens, underscores, dots, and slashes."
    return True, ""


def validate_product_inputs(
    name: str,
    manufacturer: str,
    category: str,
    serial_number: str,
    price: float,
    usage_hours_per_day: float,
    warranty_months: int,
) -> Tuple[bool, str]:
    """Validate product registration form inputs."""
    if not name or len(name.strip()) < 2:
        return False, "Product Name must have at least 2 characters."
    if not manufacturer or len(manufacturer.strip()) < 2:
        return False, "Manufacturer Name must have at least 2 characters."
    if not category or not category.strip():
        return False, "Please select a valid Product Category."

    is_valid_serial, serial_err = validate_serial_number(serial_number)
    if not is_valid_serial:
        return False, serial_err

    if price is None or price < 0:
        return False, "Product price must be a non-negative number."
    if usage_hours_per_day is None or usage_hours_per_day < 0 or usage_hours_per_day > 24:
        return False, "Usage hours per day must be between 0 and 24 hours."
    if warranty_months is None or warranty_months < 0 or warranty_months > 240:
        return False, "Warranty duration must be between 0 and 240 months."

    return True, ""
