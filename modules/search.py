"""Search and Advanced Filter Module for Machinery, Warranties, and Maintenance Risk."""

import sys
from pathlib import Path
from typing import List
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import PRODUCT_CATEGORIES, STATUS_COLORS
from database.db import (
    get_service_records_by_product,
    get_warranty_by_product_id,
    list_products,
)
from models.predict import compute_features_for_product, predict_maintenance_risk
from utils.helpers import format_inr


def render_search_and_filter() -> None:
    """Render Search and Multi-Dimensional Filtering interface."""
    st.markdown(
        """
        <div style="margin-bottom: 20px;">
            <h1 style="color: #1E3A8A; margin: 0; font-size: 28px; font-weight: 700;">
                🔎 Enterprise Search & Multi-Filter Registry
            </h1>
            <p style="color: #64748B; margin-top: 4px; font-size: 14px;">
                Filter equipment across catalog metadata, warranty validity, and AI maintenance risk classifications.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    products = list_products()
    if not products:
        st.info("No equipment registered in the database yet.")
        return

    # Enrich product records with real-time warranty status and maintenance risk
    enriched_data = []
    manufacturers = sorted(list({p["manufacturer"] for p in products if p["manufacturer"]}))

    for p in products:
        w = get_warranty_by_product_id(p["product_id"])
        srv = get_service_records_by_product(p["product_id"])
        feat = compute_features_for_product(p, srv)
        pred = predict_maintenance_risk(
            product_age_days=feat["product_age_days"],
            usage_hours_per_day=feat["usage_hours_per_day"],
            total_usage_hours=feat["total_usage_hours"],
            previous_service_count=feat["previous_service_count"],
            days_since_last_service=feat["days_since_last_service"],
            product_category=feat["product_category"],
        )

        w_status = w["status"] if w else "Unknown"
        w_days = w["remaining_days"] if w else 0

        enriched_data.append({
            "product_id": p["product_id"],
            "name": p["name"],
            "category": p["category"],
            "manufacturer": p["manufacturer"],
            "serial_number": p["serial_number"],
            "purchase_date": p["purchase_date"],
            "price_inr": p["price_inr"],
            "usage_hours_per_day": p["usage_hours_per_day"],
            "warranty_status": w_status,
            "warranty_days_left": w_days,
            "maintenance_risk": pred["risk_level"],
            "risk_confidence": pred["confidence"],
            "risk_factors": ", ".join(pred["factors"]),
            "passport_token": p["passport_token"],
        })

    # Search & Filter Controls Panel
    with st.expander("🛠️ Advanced Search & Filter Options", expanded=True):
        col_search, col_cat, col_mfg = st.columns([2, 1, 1])
        with col_search:
            search_query = st.text_input(
                "Keyword Search (Name, Product ID, Serial Number):",
                placeholder="e.g. Pump, DPP-2024, or SAMPLE-CMP",
            )
        with col_cat:
            filter_cat = st.selectbox(
                "Filter by Category:",
                options=["All Categories"] + PRODUCT_CATEGORIES,
            )
        with col_mfg:
            filter_mfg = st.selectbox(
                "Filter by Manufacturer:",
                options=["All Manufacturers"] + manufacturers,
            )

        col_warr, col_risk = st.columns(2)
        with col_warr:
            filter_warranty = st.selectbox(
                "Filter by Warranty Status:",
                options=["All Warranties", "Active", "Expiring Soon", "Expired"],
            )
        with col_risk:
            filter_risk = st.selectbox(
                "Filter by AI Maintenance Risk:",
                options=["All Risk Levels", "Low", "Medium", "High"],
            )

    # Apply Filters
    results = enriched_data

    # 1. Text Search
    if search_query:
        sq = search_query.strip().lower()
        results = [
            r for r in results
            if sq in r["name"].lower()
            or sq in r["product_id"].lower()
            or sq in r["serial_number"].lower()
        ]

    # 2. Category
    if filter_cat != "All Categories":
        results = [r for r in results if r["category"] == filter_cat]

    # 3. Manufacturer
    if filter_mfg != "All Manufacturers":
        results = [r for r in results if r["manufacturer"] == filter_mfg]

    # 4. Warranty Status
    if filter_warranty != "All Warranties":
        results = [r for r in results if r["warranty_status"] == filter_warranty]

    # 5. Maintenance Risk
    if filter_risk != "All Risk Levels":
        results = [r for r in results if r["maintenance_risk"] == filter_risk]

    # Summary and Export
    st.markdown(f"##### 🎯 Matched Records ({len(results)} of {len(enriched_data)})")

    if not results:
        st.warning("No equipment matches the selected search filters.")
    else:
        # Display Table
        display_rows = []
        for r in results:
            rem_str = "Expired" if r["warranty_days_left"] < 0 else f"{r['warranty_days_left']} days"
            display_rows.append({
                "Product ID": r["product_id"],
                "Equipment Name": r["name"],
                "Category": r["category"],
                "Manufacturer": r["manufacturer"],
                "Serial Number": r["serial_number"],
                "Commissioned": r["purchase_date"],
                "Warranty Status": r["warranty_status"],
                "Warranty Days": rem_str,
                "AI Maintenance Risk": r["maintenance_risk"],
                "Duty Cycle": f"{r['usage_hours_per_day']} h/d",
            })

        df_display = pd.DataFrame(display_rows)
        st.dataframe(df_display, use_container_width=True, hide_index=True)

        # Download CSV
        csv_data = df_display.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="📥 Export Filtered Results (CSV)",
            data=csv_data,
            file_name="filtered_equipment_registry.csv",
            mime="text/csv",
        )

        # Detailed Inspection Accordion
        st.markdown("---")
        st.markdown("##### 📋 Equipment Drill-Down")
        for r in results[:10]:
            r_color = {"Low": "#10B981", "Medium": "#F59E0B", "High": "#EF4444"}.get(r["maintenance_risk"], "#3B82F6")
            with st.expander(f"{r['product_id']} — {r['name']} ({r['manufacturer']})"):
                c1, c2, c3 = st.columns(3)
                with c1:
                    st.markdown(f"**Category:** {r['category']}")
                    st.markdown(f"**Serial:** `{r['serial_number']}`")
                    st.markdown(f"**Price:** {format_inr(r['price_inr'])}")
                with c2:
                    st.markdown(f"**Warranty Status:** `{r['warranty_status']}`")
                    st.markdown(f"**Commissioned:** {r['purchase_date']}")
                    st.markdown(f"**Daily Duty:** {r['usage_hours_per_day']} hrs/day")
                with c3:
                    st.markdown(f"**AI Risk:** <b style='color: {r_color};'>{r['maintenance_risk']}</b>", unsafe_allow_html=True)
                    st.markdown(f"**Confidence:** {r['risk_confidence'] * 100:.1f}%")
                    st.caption(f"Factors: {r['risk_factors']}")
