"""Configuration settings for AI Digital Product Passport System."""

import os
from pathlib import Path

# Base Paths
BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DB_PATH = DATABASE_DIR / "dpp.db"
ASSETS_DIR = BASE_DIR / "assets"
QR_CODE_DIR = ASSETS_DIR / "qr_codes"
PRODUCT_IMAGE_DIR = ASSETS_DIR / "product_images"
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
SAVED_MODEL_DIR = MODELS_DIR / "saved_model"
MODEL_PATH = SAVED_MODEL_DIR / "maintenance_model.joblib"
SAMPLE_DATA_PATH = DATA_DIR / "sample_maintenance_data.csv"
SCREENSHOTS_DIR = BASE_DIR / "screenshots"

# Ensure runtime directories exist
for path in [
    DATABASE_DIR,
    ASSETS_DIR,
    QR_CODE_DIR,
    PRODUCT_IMAGE_DIR,
    DATA_DIR,
    SAVED_MODEL_DIR,
    SCREENSHOTS_DIR,
]:
    path.mkdir(parents=True, exist_ok=True)

# App Branding & Meta
APP_TITLE = "AI Digital Product Passport | MSME Portal"
APP_SUBTITLE = "Traceability, Lifecycle Warranty & Predictive Maintenance for MSMEs"
APP_ICON = "🏷️"
COMPANY_TAGLINE = "Empowering Indian MSMEs with Smart Traceability & Predictive Maintenance"

# Localization & Formatting
CURRENCY_SYMBOL = "₹"
DATE_FORMAT = "%d-%m-%Y"
DATE_DISPLAY_FORMAT = "DD-MM-YYYY"
EXPIRING_SOON_THRESHOLD_DAYS = 30

# Network & Base URL for Public Passport (Configurable via ENV)
# For local preview: http://localhost:8501
# For production: Set DPP_PUBLIC_BASE_URL=https://your-domain.com
PUBLIC_BASE_URL = os.getenv("DPP_PUBLIC_BASE_URL", "http://localhost:8501")

# Standard MSME Industrial Product Categories
PRODUCT_CATEGORIES = [
    "Industrial Pumps & Fluid Systems",
    "Electric Motors & Drives",
    "Air Compressors & Pneumatics",
    "Power Generators & Alternators",
    "Packaging & Processing Machinery",
    "Material Handling Equipment",
    "HVAC & Industrial Cooling",
    "General Industrial Equipment",
]

# Service Record Types
SERVICE_TYPES = [
    "Routine Preventive Maintenance",
    "Corrective Breakdown Repair",
    "Warranty Claim Service",
    "Calibration & Inspection",
    "Overhaul & Reconditioning",
    "Installation & Commissioning",
]

# Risk Classifications
RISK_LEVELS = ["Low", "Medium", "High"]

# UI Color Palette (Professional Blue, Light Grey, and Slate Theme)
COLORS = {
    "primary": "#1E3A8A",      # Deep Navy Blue
    "primary_light": "#3B82F6",# Vibrant Blue
    "secondary": "#0F172A",    # Dark Slate
    "background": "#F8FAFC",   # Light Slate Background
    "surface": "#FFFFFF",      # Pure White
    "border": "#E2E8F0",       # Muted Grey Border
    "text": "#0F172A",         # Deep Text
    "text_muted": "#64748B",   # Secondary Text
    "success": "#10B981",      # Emerald Green
    "warning": "#F59E0B",      # Amber Warning
    "danger": "#EF4444",       # Crimson Alert
    "info": "#0284C7",         # Sky Blue Info
}

# Warranty Status Color Badges
STATUS_COLORS = {
    "Active": "#10B981",
    "Expiring Soon": "#F59E0B",
    "Expired": "#EF4444",
}
