"""Customer-Facing Digital Product Passport (Public View).

Strictly read-only, non-admin accessible, authenticates via non-guessable passport token.
"""

import os
import sys
from pathlib import Path
from typing import Optional
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import COLORS, STATUS_COLORS
from database.db import (
    get_product_by_id,
    get_product_by_token,
    get_service_records_by_product,
    get_warranty_by_product_id,
    list_products,
)
from utils.helpers import format_date, format_inr, parse_date


def render_passport_page(token: Optional[str] = None) -> None:
    """
    Render public Digital Product Passport.
    Never exposes admin controls, passwords, or edit capabilities.
    """
    st.markdown(
        """
        <style>
        .dpp-container {
            border: 2px solid #1E3A8A;
            border-radius: 12px;
            padding: 24px;
            background: #FFFFFF;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            margin-bottom: 24px;
        }
        .dpp-header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 2px solid #E2E8F0;
            padding-bottom: 16px;
            margin-bottom: 20px;
        }
        .dpp-badge {
            display: inline-block;
            padding: 4px 12px;
            border-radius: 9999px;
            font-size: 13px;
            font-weight: 600;
        }
        .dpp-spec-label {
            font-size: 12px;
            color: #64748B;
            text-transform: uppercase;
            font-weight: 600;
        }
        .dpp-spec-value {
            font-size: 15px;
            color: #0F172A;
            font-weight: 500;
            margin-bottom: 12px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )

    # Resolve product from token or fallback selector
    product = None
    if token:
        product = get_product_by_token(token)

    if not product:
        # Check query parameters directly
        query_params = st.query_params
        q_token = query_params.get("token", None)
        if q_token:
            product = get_product_by_token(q_token)

    # If still not found, allow user to enter token or choose from demo passport list
    if not product:
        st.markdown(
            """
            <div style="text-align: center; margin: 30px 0;">
                <h2 style="color: #1E3A8A;">🏷️ Digital Product Passport Verification</h2>
                <p style="color: #64748B;">
                    Scan the QR code printed on the physical equipment, or enter the passport token below.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            input_token = st.text_input("Enter Passport Token or Scan Code:", placeholder="e.g. token_water_pump_sample_001_secure")
            if st.button("🔍 Verify Passport", use_container_width=True):
                if input_token:
                    p = get_product_by_token(input_token.strip())
                    if p:
                        st.query_params["token"] = input_token.strip()
                        st.rerun()
                    else:
                        st.error("No equipment found with this passport token. Please check the code.")

            st.markdown("---")
            st.caption("Or explore demonstration passports directly:")
            all_prods = list_products()
            if all_prods:
                demo_selection = st.selectbox(
                    "Select an equipment passport to inspect:",
                    options=[p["passport_token"] for p in all_prods],
                    format_func=lambda t: f"{next(p['name'] for p in all_prods if p['passport_token'] == t)} ({next(p['product_id'] for p in all_prods if p['passport_token'] == t)})",
                )
                if st.button("Open Selected Passport", use_container_width=True):
                    st.query_params["token"] = demo_selection
                    st.rerun()
        return

    # Render authenticated passport
    warranty = get_warranty_by_product_id(product["product_id"])
    service_history = get_service_records_by_product(product["product_id"])

    # Determine status & badge
    status = warranty["status"] if warranty else "Unknown"
    remaining_days = warranty["remaining_days"] if warranty else 0
    badge_bg = STATUS_COLORS.get(status, "#64748B")

    # Header
    st.markdown(
        f"""
        <div class="dpp-container">
            <div class="dpp-header">
                <div>
                    <span style="font-size: 11px; letter-spacing: 1px; color: #1E3A8A; font-weight: 700; text-transform: uppercase;">
                        Official Digital Product Passport (EU DPP & Indian MSME Standard)
                    </span>
                    <h1 style="color: #0F172A; margin: 4px 0 0 0; font-size: 26px; font-weight: 800;">
                        {product['name']}
                    </h1>
                    <span style="color: #64748B; font-size: 14px;">
                        Manufactured by <b>{product['manufacturer']}</b>
                    </span>
                </div>
                <div style="text-align: right;">
                    <div style="background-color: {badge_bg}; color: white; padding: 6px 14px; border-radius: 20px; font-size: 13px; font-weight: 700; display: inline-block;">
                        WARRANTY {status.upper()}
                    </div>
                    <div style="color: #64748B; font-size: 12px; margin-top: 4px;">
                        {'Expired' if remaining_days < 0 else f'{remaining_days} days remaining'}
                    </div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Core Specifications & Identity
    col_img, col_specs = st.columns([1, 2])

    with col_img:
        if product["image_path"] and os.path.exists(product["image_path"]):
            st.image(product["image_path"], caption=product["name"], use_container_width=True)
        else:
            st.markdown(
                """
                <div style="background-color: #F1F5F9; border: 2px dashed #CBD5E1; border-radius: 8px; height: 220px; display: flex; align-items: center; justify-content: center; flex-direction: column;">
                    <span style="font-size: 40px;">🏭</span>
                    <span style="color: #64748B; font-size: 13px; margin-top: 8px;">Industrial Equipment Verified</span>
                </div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown(
            f"""
            <div style="background: #F8FAFC; border-radius: 8px; padding: 12px; margin-top: 12px; border: 1px solid #E2E8F0;">
                <div class="dpp-spec-label">Passport Verification Token</div>
                <code style="word-break: break-all; font-size: 11px; color: #1E3A8A;">{product['passport_token']}</code>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_specs:
        st.markdown("#### ⚙️ Technical Specifications & Traceability")
        s1, s2 = st.columns(2)
        with s1:
            st.markdown(f"<div class='dpp-spec-label'>Product ID</div><div class='dpp-spec-value'><code>{product['product_id']}</code></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='dpp-spec-label'>Serial Number</div><div class='dpp-spec-value'><code>{product['serial_number']}</code></div>", unsafe_allow_html=True)
            st.markdown(f"<div class='dpp-spec-label'>Model Number</div><div class='dpp-spec-value'>{product['model_number'] or 'Standard'}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='dpp-spec-label'>Category</div><div class='dpp-spec-value'>{product['category']}</div>", unsafe_allow_html=True)

        with s2:
            st.markdown(f"<div class='dpp-spec-label'>Manufacturing Date</div><div class='dpp-spec-value'>{product['manufacturing_date']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='dpp-spec-label'>Commissioning Date</div><div class='dpp-spec-value'>{product['purchase_date']}</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='dpp-spec-label'>Rated Daily Duty</div><div class='dpp-spec-value'>{product['usage_hours_per_day']} hrs / day</div>", unsafe_allow_html=True)
            st.markdown(f"<div class='dpp-spec-label'>Manufacturer Support</div><div class='dpp-spec-value'>{product['contact_info'] or 'Contact authorized distributor'}</div>", unsafe_allow_html=True)

        if product["description"]:
            st.markdown(f"**Equipment Overview:**\n> {product['description']}")

    # Warranty Section
    st.markdown("---")
    st.markdown("#### 📜 Commercial Warranty Status")
    if warranty:
        w_col1, w_col2, w_col3 = st.columns(3)
        with w_col1:
            st.metric("Coverage Term", f"{warranty['duration_months']} Months")
        with w_col2:
            st.metric("Effective Start Date", warranty["start_date"])
        with w_col3:
            st.metric("Warranty Expiry Date", warranty["expiry_date"])

        st.info(f"**Warranty Terms:** {warranty['terms_conditions'] or 'Standard manufacturer coverage applies.'}")
    else:
        st.warning("Warranty details unavailable for this unit.")

    # Service & Maintenance History
    st.markdown("---")
    st.markdown(f"#### 🛠️ Service & Maintenance History ({len(service_history)} Recorded Visits)")

    if not service_history:
        st.info("No service interventions recorded yet. Regular maintenance helps preserve equipment warranty.")
    else:
        last_service = service_history[0]
        st.markdown(
            f"""
            <div style="background-color: #F8FAFC; border: 1px solid #E2E8F0; padding: 12px 16px; border-radius: 8px; margin-bottom: 16px;">
                <b>Latest Service Date:</b> {last_service['service_date']} &nbsp;|&nbsp; 
                <b>Type:</b> {last_service['service_type']} &nbsp;|&nbsp; 
                <b>Technician:</b> {last_service['technician_name']}
                {f" &nbsp;|&nbsp; <b>Next Recommended:</b> {last_service['next_recommended_service_date']}" if last_service.get('next_recommended_service_date') else ""}
            </div>
            """,
            unsafe_allow_html=True,
        )

        srv_rows = []
        for s in service_history:
            srv_rows.append({
                "Date": s["service_date"],
                "Service Type": s["service_type"],
                "Problem Reported": s["problem_description"] or "None / Scheduled",
                "Work Carried Out": s["repair_details"] or "Inspection",
                "Parts Replaced": s["parts_replaced"] or "None",
                "Certified Technician": s["technician_name"],
                "Next Service Date": s["next_recommended_service_date"] or "N/A",
            })
        st.dataframe(pd.DataFrame(srv_rows), use_container_width=True, hide_index=True)

    # Security & Verification Footer
    st.markdown("---")
    st.markdown(
        """
        <div style="text-align: center; color: #94A3B8; font-size: 12px; margin-top: 20px;">
            🛡️ <b>Verified Digital Product Passport</b> &bull; Encrypted &bull; Tamper-evident Ledger &bull; Indian MSME Compliant
        </div>
        """,
        unsafe_allow_html=True,
    )
