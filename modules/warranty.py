"""Warranty Management Module: tracking, status calculations, and term modifications."""

import sys
from datetime import date
from pathlib import Path
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import STATUS_COLORS
from database.db import (
    get_product_by_id,
    get_warranty_by_product_id,
    list_warranties_with_products,
    update_warranty,
)
from utils.helpers import format_date, format_inr, parse_date


def render_warranty_management() -> None:
    """Render Warranty Management tabbed interface."""
    st.markdown(
        """
        <div style="margin-bottom: 20px;">
            <h1 style="color: #1E3A8A; margin: 0; font-size: 28px; font-weight: 700;">
                📜 Warranty Lifecycle Management
            </h1>
            <p style="color: #64748B; margin-top: 4px; font-size: 14px;">
                Monitor active coverage, calculate real-time expiration timelines, and update commercial terms.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_overview, tab_search, tab_update = st.tabs([
        "📊 Warranty Directory & Status",
        "🔍 Search & Inspection",
        "⚙️ Extend / Update Warranty",
    ])

    warranties = list_warranties_with_products()

    # ==========================================
    # TAB 1: OVERVIEW & STATUS FILTER
    # ==========================================
    with tab_overview:
        c1, c2, c3 = st.columns(3)
        active_count = sum(1 for w in warranties if w["status"] == "Active")
        soon_count = sum(1 for w in warranties if w["status"] == "Expiring Soon")
        expired_count = sum(1 for w in warranties if w["status"] == "Expired")

        with c1:
            st.metric("🟢 Active Coverage", active_count, "In Good Standing")
        with c2:
            st.metric("🟡 Expiring Soon", soon_count, "Within 30 Days")
        with c3:
            st.metric("🔴 Expired Coverage", expired_count, "Requires AMC Renewal")

        st.markdown("---")
        status_filter = st.radio(
            "Filter by Warranty Status:",
            options=["All", "Active", "Expiring Soon", "Expired"],
            horizontal=True,
        )

        filtered_w = warranties
        if status_filter != "All":
            filtered_w = [w for w in warranties if w["status"] == status_filter]

        st.markdown(f"**Showing {len(filtered_w)} equipment records:**")

        if not filtered_w:
            st.info(f"No equipment found with warranty status: {status_filter}")
        else:
            w_rows = []
            for w in filtered_w:
                rem = w["remaining_days"]
                rem_str = "Expired" if rem < 0 else f"{rem} days left"
                w_rows.append({
                    "Product ID": w["product_id"],
                    "Equipment Name": w["product_name"],
                    "Category": w["category"],
                    "Serial Number": w["serial_number"],
                    "Coverage (Mos)": w["duration_months"],
                    "Start Date": w["start_date"],
                    "Expiry Date": w["expiry_date"],
                    "Status": w["status"],
                    "Remaining Time": rem_str,
                })
            st.dataframe(pd.DataFrame(w_rows), use_container_width=True, hide_index=True)

    # ==========================================
    # TAB 2: SEARCH & INSPECTION
    # ==========================================
    with tab_search:
        st.markdown("##### 🔎 Lookup Warranty by Product ID or Serial Number")
        search_query = st.text_input("Enter Product ID or Serial Number:", placeholder="e.g. DPP-2024-PUMP01 or SAMPLE-WP-2024-9841")

        if search_query:
            clean_q = search_query.strip().lower()
            matched = [
                w for w in warranties
                if clean_q in w["product_id"].lower()
                or clean_q in w["serial_number"].lower()
                or clean_q in w["product_name"].lower()
            ]

            if not matched:
                st.warning("No matching equipment warranty records found.")
            else:
                for target in matched:
                    st.markdown(
                        f"""
                        <div style="background: white; border: 1px solid #CBD5E1; border-radius: 8px; padding: 18px; margin-bottom: 12px;">
                            <div style="display: flex; justify-content: space-between; align-items: center;">
                                <div>
                                    <h3 style="color: #1E3A8A; margin: 0;">{target['product_name']}</h3>
                                    <span style="color: #64748B; font-size: 13px;">ID: <code>{target['product_id']}</code> | Serial: <code>{target['serial_number']}</code></span>
                                </div>
                                <span style="background: {STATUS_COLORS.get(target['status'], '#64748B')}; color: white; padding: 4px 12px; border-radius: 20px; font-size: 12px; font-weight: 700;">
                                    {target['status'].upper()}
                                </span>
                            </div>
                            <hr style="margin: 12px 0; border: none; border-top: 1px solid #E2E8F0;">
                            <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; font-size: 14px;">
                                <div><b style="color: #64748B;">Category:</b><br>{target['category']}</div>
                                <div><b style="color: #64748B;">Effective Date:</b><br>{target['start_date']}</div>
                                <div><b style="color: #64748B;">Expiry Date:</b><br>{target['expiry_date']}</div>
                                <div><b style="color: #64748B;">Days Remaining:</b><br>{'Expired' if target['remaining_days'] < 0 else f"{target['remaining_days']} days"}</div>
                            </div>
                            <div style="margin-top: 12px; font-size: 13px; color: #475569;">
                                <b>Terms:</b> {target.get('terms_conditions', 'Standard commercial warranty terms apply.')}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

    # ==========================================
    # TAB 3: UPDATE WARRANTY
    # ==========================================
    with tab_update:
        st.markdown("##### ✏️ Extend Warranty or Revise Commercial Terms")
        if not warranties:
            st.info("No warranties available to update.")
        else:
            w_choice = st.selectbox(
                "Select Equipment to Modify:",
                options=[w["product_id"] for w in warranties],
                format_func=lambda pid: f"{pid} - {next((w['product_name'] for w in warranties if w['product_id'] == pid), '')}",
                key="warranty_edit_picker",
            )

            current_w = get_warranty_by_product_id(w_choice)
            if current_w:
                prod = get_product_by_id(w_choice)
                st.caption(f"Original Purchase Date: **{prod['purchase_date'] if prod else 'N/A'}**")

                with st.form("update_warranty_form"):
                    new_months = st.number_input(
                        "New Warranty Duration (Months from Purchase)",
                        min_value=1,
                        max_value=240,
                        value=int(current_w["duration_months"]),
                        step=1,
                    )
                    new_terms = st.text_area(
                        "Updated Warranty Terms & Conditions",
                        value=current_w.get("terms_conditions") or "Standard manufacturer warranty.",
                    )

                    save_w = st.form_submit_button("💾 Save Warranty Updates", use_container_width=True)

                    if save_w:
                        try:
                            update_warranty(
                                product_id=w_choice,
                                duration_months=int(new_months),
                                terms_conditions=new_terms,
                            )
                            st.success(f"Warranty for {w_choice} has been successfully updated!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to update warranty: {e}")
