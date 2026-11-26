"""QR Code generation and management module for Digital Product Passports."""

import io
from pathlib import Path
from typing import Optional
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import SolidFillColorMask
from PIL import Image

from config import COLORS, PUBLIC_BASE_URL, QR_CODE_DIR


def build_passport_url(passport_token: str, base_url: Optional[str] = None) -> str:
    """
    Construct the public passport URL.
    Uses query parameter '?token=<passport_token>' so Streamlit can route directly to the passport page.
    """
    url_base = (base_url or PUBLIC_BASE_URL).rstrip("/")
    return f"{url_base}/?token={passport_token}"


def generate_product_qr_code(
    product_id: str,
    passport_token: str,
    base_url: Optional[str] = None,
    save_dir: Path = QR_CODE_DIR,
    fill_color: str = COLORS["primary"],
    back_color: str = "#FFFFFF",
) -> Path:
    """
    Generate and save a high-resolution QR code image linking to the public passport URL.
    Returns the Path to the saved PNG file.
    """
    save_dir.mkdir(parents=True, exist_ok=True)
    clean_id = product_id.replace("/", "_").replace("\\", "_")
    output_path = save_dir / f"{clean_id}.png"

    passport_url = build_passport_url(passport_token, base_url=base_url)

    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=3,
    )
    qr.add_data(passport_url)
    qr.make(fit=True)

    img = qr.make_image(
        fill_color=fill_color,
        back_color=back_color,
    )

    img.save(str(output_path))
    return output_path


def get_qr_image_bytes(output_path: Path) -> Optional[bytes]:
    """Read QR code image as bytes for Streamlit download buttons."""
    if output_path.exists():
        with open(output_path, "rb") as f:
            return f.read()
    return None


def get_or_create_qr_code(
    product_id: str,
    passport_token: str,
    base_url: Optional[str] = None,
    save_dir: Path = QR_CODE_DIR,
) -> Path:
    """Retrieve existing QR code or generate a fresh one if missing."""
    clean_id = product_id.replace("/", "_").replace("\\", "_")
    output_path = save_dir / f"{clean_id}.png"
    if not output_path.exists():
        return generate_product_qr_code(
            product_id=product_id,
            passport_token=passport_token,
            base_url=base_url,
            save_dir=save_dir,
        )
    return output_path
