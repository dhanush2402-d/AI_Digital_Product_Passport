"""Service History Module: logging repairs, maintenance visits, costs, and technician logs."""

import sys
from datetime import date, timedelta
from pathlib import Path
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import SERVICE_TYPES
from database.db import (
    add_service_record,
    delete_service_record,
    get_service_records_by_product,
    list_all_service_records,
    list_products,
)
from utils.helpers import format_date, format_inr, parse_date


def render_service_management() -> None:
    """Render the Service and Maintenance Records interface."""
    st.markdown(
        """
        <div style="margin-bottom: 20px;">
            <h1 style="color: #1E3A8A; margin: 0; font-size: 28px; font-weight: 700;">
                🛠️ Equipment Service & Maintenance Records
            </h1>
            <p style="color: #64748B; margin-top: 4px; font-size: 14px;">
                Record preventative servicing, track corrective breakdown repairs, log replaced components, and monitor costs in INR (₹).
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_add, tab_history = st.tabs([
        "➕ Log New Service Record",
        "📋 Master Service Log & Product History",
    ])

    products = list_products()

    # ==========================================
    # TAB 1: ADD SERVICE RECORD
    # ==========================================
    with tab_add:
        st.markdown("##### 📝 Create Service Event Entry")

        if not products:
            st.warning("Please register at least one equipment in the Product Catalog before adding service records.")
        else:
            with st.form("add_service_form", clear_on_submit=True):
                col1, col2 = st.columns(2)
                with col1:
                    p_choice = st.selectbox(
                        "Target Equipment *",
                        options=[p["product_id"] for p in products],
                        format_func=lambda pid: f"{pid} - {next((p['name'] for p in products if p['product_id'] == pid), '')}",
                    )
                    s_type = st.selectbox("Service Classification *", SERVICE_TYPES)
                    s_date = st.date_input("Service Date *", value=date.today())
                    s_tech = st.text_input("Certified Technician / Service Agency *", placeholder="e.g. Ramesh Kumar (Senior Mech Eng)")
                    s_cost = st.number_input("Service Cost (INR ₹) *", min_value=0.0, value=2500.0, step=500.0)

                with col2:
                    s_problem = st.text_area("Problem / Fault Reported", placeholder="Describe client complaint, error code, or preventive schedule...")
                    s_repair = st.text_area("Work Details / Action Taken", placeholder="Steps performed, adjustments made, fluid change...")
                    s_parts = st.text_input("Parts Replaced (Comma-separated)", placeholder="e.g. O-ring Seal Kit, Ball Bearing 6205, Air Filter")
                    next_s_date = st.date_input("Next Recommended Service Date (Optional)", value=date.today() + timedelta(days=180))

                submitted = st.form_submit_button("💾 Save Service Record", use_container_width=True)

                if submitted:
                    if not s_tech or not s_tech.strip():
                        st.error("Technician Name is required.")
                    else:
                        try:
                            add_service_record(
                                product_id=p_choice,
                                service_date=format_date(s_date),
                                service_type=s_type,
                                problem_description=s_problem,
                                repair_details=s_repair,
                                parts_replaced=s_parts,
                                technician_name=s_tech,
                                cost_inr=float(s_cost),
                                next_recommended_service_date=format_date(next_s_date) if next_s_date else None,
                            )
                            st.success(f"Service record for equipment '{p_choice}' logged successfully!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to log service record: {e}")

    # ==========================================
    # TAB 2: SERVICE HISTORY & LOGS
    # ==========================================
    with tab_history:
        all_records = list_all_service_records()
        st.markdown(f"##### 📜 Master Service Registry ({len(all_records)} Logged Visits)")

        if not all_records:
            st.info("No service history recorded yet.")
        else:
            col_filter, col_inspect = st.columns([1, 1])
            with col_filter:
                filter_pid = st.selectbox(
                    "Filter by Specific Equipment:",
                    options=["All Equipment"] + [p["product_id"] for p in products],
                    format_func=lambda x: x if x == "All Equipment" else f"{x} - {next((p['name'] for p in products if p['product_id'] == x), '')}",
                )

            records_to_display = all_records
            if filter_pid != "All Equipment":
                records_to_display = [r for r in all_records if r["product_id"] == filter_pid]

            table_rows = []
            for r in records_to_display:
                table_rows.append({
                    "Record ID": r["id"],
                    "Product ID": r["product_id"],
                    "Equipment": r["product_name"],
                    "Date": r["service_date"],
                    "Type": r["service_type"],
                    "Technician": r["technician_name"],
                    "Cost (₹)": format_inr(r["cost_inr"]),
                    "Next Service": r["next_recommended_service_date"] or "N/A",
                })

            st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

            # Detail view and deletion
            st.markdown("---")
            st.markdown("##### 🔍 Inspection & Record Deletion")
            sel_rec_id = st.selectbox(
                "Select Record to Review Detailed Work or Delete:",
                options=[r["id"] for r in records_to_display],
                format_func=lambda rid: f"Record #{rid} ({next(r['product_id'] for r in records_to_display if r['id'] == rid)} - {next(r['service_date'] for r in records_to_display if r['id'] == rid)})",
            )

            if sel_rec_id:
                rec = next((r for r in records_to_display if r["id"] == sel_rec_id), None)
                if rec:
                    st.markdown(
                        f"""
                        <div style="background: white; border: 1px solid #CBD5E1; border-radius: 8px; padding: 16px; margin-bottom: 12px;">
                            <h4 style="color: #1E3A8A; margin: 0;">{rec['service_type']} &mdash; {rec['service_date']}</h4>
                            <p style="color: #64748B; font-size: 13px; margin: 4px 0 12px 0;">Equipment: <b>{rec['product_name']}</b> (<code>{rec['product_id']}</code>)</p>
                            <div style="font-size: 14px; line-height: 1.6;">
                                <b>Problem Reported:</b> {rec['problem_description'] or 'Routine / None'}<br>
                                <b>Action Taken:</b> {rec['repair_details'] or 'Inspection'}<br>
                                <b>Parts Replaced:</b> {rec['parts_replaced'] or 'None'}<br>
                                <b>Technician:</b> {rec['technician_name']} &nbsp;|&nbsp; <b>Cost:</b> {format_inr(rec['cost_inr'])}<br>
                                <b>Next Recommended Service:</b> {rec['next_recommended_service_date'] or 'N/A'}
                            </div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    del_confirm = st.checkbox(f"Confirm deletion of Service Record #{rec['id']}")
                    if st.button("🗑️ Delete Service Record", type="primary", disabled=not del_confirm):
                        if delete_service_record(rec["id"]):
                            st.success(f"Record #{rec['id']} deleted.")
                            st.rerun()
                        else:
                            st.error("Failed to delete record.")
