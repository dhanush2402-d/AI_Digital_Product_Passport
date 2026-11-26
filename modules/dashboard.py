"""Admin Dashboard module with metrics, Plotly visualizations, and equipment status overview."""

import sys
from datetime import datetime
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import COLORS, STATUS_COLORS
from database.db import (
    get_dashboard_metrics,
    get_service_records_by_product,
    list_products,
    list_warranties_with_products,
)
from models.predict import compute_features_for_product, predict_maintenance_risk
from utils.helpers import format_date, format_inr


def render_dashboard() -> None:
    """Render the executive admin dashboard with live metrics and Plotly charts."""
    st.markdown(
        """
        <div style="margin-bottom: 20px;">
            <h1 style="color: #1E3A8A; margin: 0; font-size: 28px; font-weight: 700;">
                📊 Operational Overview & Analytics
            </h1>
            <p style="color: #64748B; margin-top: 4px; font-size: 14px;">
                Real-time lifecycle telemetry, active warranty status, and AI-driven maintenance risk scoring.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    metrics = get_dashboard_metrics()
    products = list_products()
    warranties = list_warranties_with_products()

    # Pre-evaluate maintenance risk for all registered products
    risk_counts = {"Low": 0, "Medium": 0, "High": 0}
    high_risk_products = []

    for p in products:
        srv_list = get_service_records_by_product(p["product_id"])
        feat = compute_features_for_product(p, srv_list)
        pred = predict_maintenance_risk(
            product_age_days=feat["product_age_days"],
            usage_hours_per_day=feat["usage_hours_per_day"],
            total_usage_hours=feat["total_usage_hours"],
            previous_service_count=feat["previous_service_count"],
            days_since_last_service=feat["days_since_last_service"],
            product_category=feat["product_category"],
        )
        r_level = pred["risk_level"]
        risk_counts[r_level] = risk_counts.get(r_level, 0) + 1
        if r_level == "High":
            high_risk_products.append({
                "product_id": p["product_id"],
                "name": p["name"],
                "category": p["category"],
                "daily_hours": p["usage_hours_per_day"],
                "total_hours": feat["total_usage_hours"],
                "last_service_days": feat["days_since_last_service"],
                "reason": pred["factors"][0] if pred["factors"] else "High wear indicator",
            })

    # Top KPI Metrics Cards
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(
            f"""
            <div style="background: white; border-radius: 10px; padding: 16px; border: 1px solid #E2E8F0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748B; font-size: 12px; font-weight: 600; text-transform: uppercase;">Registered Products</div>
                <div style="color: #1E3A8A; font-size: 28px; font-weight: 700; margin-top: 4px;">{metrics['total_products']}</div>
                <div style="color: #3B82F6; font-size: 11px; margin-top: 4px;">Active in catalog</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c2:
        st.markdown(
            f"""
            <div style="background: white; border-radius: 10px; padding: 16px; border: 1px solid #E2E8F0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748B; font-size: 12px; font-weight: 600; text-transform: uppercase;">Active Warranties</div>
                <div style="color: #10B981; font-size: 28px; font-weight: 700; margin-top: 4px;">{metrics['active_warranties']}</div>
                <div style="color: #10B981; font-size: 11px; margin-top: 4px;">Under OEM coverage</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c3:
        st.markdown(
            f"""
            <div style="background: white; border-radius: 10px; padding: 16px; border: 1px solid #E2E8F0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748B; font-size: 12px; font-weight: 600; text-transform: uppercase;">Expired / Expiring</div>
                <div style="color: #F59E0B; font-size: 28px; font-weight: 700; margin-top: 4px;">{metrics['expired_warranties'] + metrics['expiring_soon']}</div>
                <div style="color: #EF4444; font-size: 11px; margin-top: 4px;">{metrics['expiring_soon']} expiring soon</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c4:
        st.markdown(
            f"""
            <div style="background: white; border-radius: 10px; padding: 16px; border: 1px solid #E2E8F0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748B; font-size: 12px; font-weight: 600; text-transform: uppercase;">Service Actions</div>
                <div style="color: #0284C7; font-size: 28px; font-weight: 700; margin-top: 4px;">{metrics['total_services']}</div>
                <div style="color: #64748B; font-size: 11px; margin-top: 4px;">Total cost: {format_inr(metrics['total_service_cost'])}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with c5:
        st.markdown(
            f"""
            <div style="background: white; border-radius: 10px; padding: 16px; border: 1px solid #E2E8F0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);">
                <div style="color: #64748B; font-size: 12px; font-weight: 600; text-transform: uppercase;">AI High Risk Alerts</div>
                <div style="color: {'#EF4444' if risk_counts['High'] > 0 else '#10B981'}; font-size: 28px; font-weight: 700; margin-top: 4px;">{risk_counts['High']}</div>
                <div style="color: #64748B; font-size: 11px; margin-top: 4px;">Require inspection</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.markdown("<div style='height: 24px;'></div>", unsafe_allow_html=True)

    # 4 Interactive Plotly Charts
    chart_col1, chart_col2 = st.columns(2)

    with chart_col1:
        st.markdown("##### 📦 Category Distribution")
        if products:
            cat_df = pd.DataFrame(products)
            cat_counts = cat_df["category"].value_counts().reset_index()
            cat_counts.columns = ["Category", "Count"]

            fig_cat = px.pie(
                cat_counts,
                names="Category",
                values="Count",
                hole=0.45,
                color_discrete_sequence=px.colors.sequential.Blues_r,
            )
            fig_cat.update_layout(
                margin=dict(l=20, r=20, t=20, b=20),
                height=280,
                legend=dict(orientation="h", yanchor="bottom", y=-0.3),
            )
            st.plotly_chart(fig_cat, use_container_width=True)
        else:
            st.info("No products registered yet.")

    with chart_col2:
        st.markdown("##### 🛡️ Warranty Status Overview")
        w_data = {
            "Status": ["Active", "Expiring Soon", "Expired"],
            "Count": [metrics["active_warranties"], metrics["expiring_soon"], metrics["expired_warranties"]],
        }
        fig_w = px.bar(
            pd.DataFrame(w_data),
            x="Status",
            y="Count",
            color="Status",
            color_discrete_map=STATUS_COLORS,
            text="Count",
        )
        fig_w.update_layout(
            margin=dict(l=20, r=20, t=20, b=20),
            height=280,
            showlegend=False,
            yaxis=dict(allowstep=False, dtick=1),
        )
        st.plotly_chart(fig_w, use_container_width=True)

    chart_col3, chart_col4 = st.columns(2)

    with chart_col3:
        st.markdown("##### ⚠️ AI Maintenance Risk Breakdown")
        r_df = pd.DataFrame([
            {"Risk": "Low", "Count": risk_counts["Low"], "Color": "#10B981"},
            {"Risk": "Medium", "Count": risk_counts["Medium"], "Color": "#F59E0B"},
            {"Risk": "High", "Count": risk_counts["High"], "Color": "#EF4444"},
        ])
        fig_risk = px.pie(
            r_df,
            names="Risk",
            values="Count",
            hole=0.45,
            color="Risk",
            color_discrete_map={"Low": "#10B981", "Medium": "#F59E0B", "High": "#EF4444"},
        )
        fig_risk.update_layout(
            margin=dict(l=20, r=20, t=20, b=20),
            height=280,
            legend=dict(orientation="h", yanchor="bottom", y=-0.3),
        )
        st.plotly_chart(fig_risk, use_container_width=True)

    with chart_col4:
        st.markdown("##### 📅 Registration Timeline")
        if products:
            p_dates = []
            for p in products:
                try:
                    dt = datetime.strptime(p["created_at"].split()[0], "%Y-%m-%d")
                    p_dates.append(dt.strftime("%Y-%m"))
                except Exception:
                    p_dates.append("Current")
            timeline_df = pd.Series(p_dates).value_counts().sort_index().reset_index()
            timeline_df.columns = ["Month", "Registrations"]

            fig_time = px.line(
                timeline_df,
                x="Month",
                y="Registrations",
                markers=True,
                line_shape="spline",
            )
            fig_time.update_traces(line_color="#1E3A8A", marker=dict(size=8, color="#3B82F6"))
            fig_time.update_layout(
                margin=dict(l=20, r=20, t=20, b=20),
                height=280,
                yaxis=dict(allowstep=False, dtick=1),
            )
            st.plotly_chart(fig_time, use_container_width=True)
        else:
            st.info("No registration history available.")

    # High Risk Attention Section
    if high_risk_products:
        st.markdown("---")
        st.markdown(
            """
            <div style="background-color: #FEF2F2; border-left: 4px solid #EF4444; padding: 12px 16px; border-radius: 4px; margin-bottom: 16px;">
                <h4 style="color: #991B1B; margin: 0; font-size: 16px;">⚠️ Attention: Equipment Flagged for High Maintenance Risk</h4>
                <p style="color: #7F1D1D; margin: 4px 0 0 0; font-size: 13px;">
                    The following machines exceed duty cycle thresholds or have extended days without preventive servicing.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        hr_df = pd.DataFrame(high_risk_products)
        hr_df.columns = ["Product ID", "Equipment Name", "Category", "Hrs/Day", "Total Operating Hrs", "Days Since Last Service", "Primary Risk Factor"]
        st.dataframe(hr_df, use_container_width=True, hide_index=True)

    # Recently Registered Products
    st.markdown("---")
    st.markdown("##### 🆕 Recently Registered Products")
    if products:
        recent = products[:5]
        display_list = []
        for r in recent:
            display_list.append({
                "Product ID": r["product_id"],
                "Product Name": r["name"],
                "Category": r["category"],
                "Manufacturer": r["manufacturer"],
                "Serial Number": r["serial_number"],
                "Purchase Date": r["purchase_date"],
                "Price": format_inr(r["price_inr"]),
                "Daily Hours": f"{r['usage_hours_per_day']} hrs/day",
            })
        st.dataframe(pd.DataFrame(display_list), use_container_width=True, hide_index=True)
    else:
        st.info("No products currently in the database.")
