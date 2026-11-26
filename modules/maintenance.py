"""AI-Based Predictive Maintenance Module: inference, live telemetry scoring, what-if simulator, and model evaluation."""

import sys
from datetime import date
from pathlib import Path
import pandas as pd
import plotly.express as px
import plotly.figure_factory as ff
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import PRODUCT_CATEGORIES, RISK_LEVELS
from database.db import (
    get_product_by_id,
    get_service_records_by_product,
    list_products,
)
from models.predict import (
    compute_features_for_product,
    get_model_bundle,
    predict_maintenance_risk,
)
from models.train_model import train_and_evaluate_model


def render_maintenance_prediction() -> None:
    """Render the AI Maintenance Prediction and Machine Learning interface."""
    st.markdown(
        """
        <div style="margin-bottom: 20px;">
            <h1 style="color: #1E3A8A; margin: 0; font-size: 28px; font-weight: 700;">
                🤖 AI-Powered Equipment Maintenance Risk
            </h1>
            <p style="color: #64748B; margin-top: 4px; font-size: 14px;">
                Predictive risk classification leveraging Random Forest pipelines trained on industrial operational telemetry.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Mandatory Ethical AI Disclosure Banner
    st.markdown(
        """
        <div style="background-color: #EFF6FF; border-left: 4px solid #3B82F6; padding: 14px 18px; border-radius: 6px; margin-bottom: 20px;">
            <b style="color: #1E3A8A; font-size: 14px;">ℹ️ Synthetic Demonstration Model Notice & Engineering Disclaimer:</b>
            <p style="color: #1E40AF; font-size: 13px; margin: 4px 0 0 0; line-height: 1.5;">
                This AI predictive system is trained on <b>heuristically synthesized industrial usage data</b> for proof-of-concept,
                operational demonstration, and workflow validation. It is <b>not validated for real mission-critical industrial machinery</b>
                or life-safety systems. Actual enterprise deployments require continuous sensor telemetry (IoT vibration, acoustic, temperature)
                and real-world historical breakdown records. Never treat this model's outputs as guaranteed equipment failure predictions.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_fleet, tab_simulator, tab_model_metrics = st.tabs([
        "🏭 Fleet Telemetry Risk Assessment",
        "🎛️ What-If Scenario Simulator",
        "📈 ML Model Architecture & Evaluation",
    ])

    products = list_products()

    # ==========================================
    # TAB 1: FLEET ASSESSMENT
    # ==========================================
    with tab_fleet:
        st.markdown("##### 🔍 Live Equipment Risk Matrix")
        if not products:
            st.info("No registered equipment available to evaluate.")
        else:
            sel_pid = st.selectbox(
                "Select Equipment from Registry to Predict:",
                options=[p["product_id"] for p in products],
                format_func=lambda pid: f"{pid} - {next((p['name'] for p in products if p['product_id'] == pid), '')}",
            )

            target_p = get_product_by_id(sel_pid)
            if target_p:
                services = get_service_records_by_product(sel_pid)
                features = compute_features_for_product(target_p, services)

                col_f1, col_f2 = st.columns([1, 1])

                with col_f1:
                    st.markdown("###### 📊 Operational Telemetry Inputs")
                    st.markdown(
                        f"""
                        <div style="background: white; border: 1px solid #E2E8F0; border-radius: 8px; padding: 16px;">
                            <table style="width: 100%; font-size: 14px; border-collapse: collapse;">
                                <tr style="border-bottom: 1px solid #F1F5F9;"><td style="color: #64748B; padding: 6px 0;">Product Category:</td><td style="font-weight: 600; text-align: right;">{features['product_category']}</td></tr>
                                <tr style="border-bottom: 1px solid #F1F5F9;"><td style="color: #64748B; padding: 6px 0;">Equipment Age:</td><td style="font-weight: 600; text-align: right;">{features['product_age_days']} days (~{features['product_age_days']//30} months)</td></tr>
                                <tr style="border-bottom: 1px solid #F1F5F9;"><td style="color: #64748B; padding: 6px 0;">Rated Duty Cycle:</td><td style="font-weight: 600; text-align: right;">{features['usage_hours_per_day']:.1f} hrs/day</td></tr>
                                <tr style="border-bottom: 1px solid #F1F5F9;"><td style="color: #64748B; padding: 6px 0;">Cumulative Operating Hours:</td><td style="font-weight: 600; text-align: right;">{features['total_usage_hours']:,.0f} hours</td></tr>
                                <tr style="border-bottom: 1px solid #F1F5F9;"><td style="color: #64748B; padding: 6px 0;">Past Service Count:</td><td style="font-weight: 600; text-align: right;">{features['previous_service_count']} visits</td></tr>
                                <tr><td style="color: #64748B; padding: 6px 0;">Days Since Last Service:</td><td style="font-weight: 600; text-align: right;">{features['days_since_last_service']} days</td></tr>
                            </table>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                with col_f2:
                    st.markdown("###### 🎯 AI Model Prediction")
                    pred = predict_maintenance_risk(
                        product_age_days=features["product_age_days"],
                        usage_hours_per_day=features["usage_hours_per_day"],
                        total_usage_hours=features["total_usage_hours"],
                        previous_service_count=features["previous_service_count"],
                        days_since_last_service=features["days_since_last_service"],
                        product_category=features["product_category"],
                    )

                    risk = pred["risk_level"]
                    color_map = {"Low": "#10B981", "Medium": "#F59E0B", "High": "#EF4444"}
                    risk_color = color_map.get(risk, "#3B82F6")

                    st.markdown(
                        f"""
                        <div style="background: white; border: 2px solid {risk_color}; border-radius: 8px; padding: 20px; text-align: center;">
                            <span style="font-size: 13px; color: #64748B; font-weight: 600; text-transform: uppercase;">Estimated Maintenance Risk</span>
                            <div style="font-size: 32px; font-weight: 800; color: {risk_color}; margin: 8px 0;">
                                {risk.upper()} RISK
                            </div>
                            <span style="font-size: 14px; color: #475569;">
                                Model Confidence: <b>{pred['confidence'] * 100:.1f}%</b>
                            </span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.markdown("###### 💡 Contributing Explainability Factors:")
                    for f in pred["factors"]:
                        st.markdown(f"- 🔸 {f}")

                # Probabilities Bar Chart
                st.markdown("---")
                st.markdown("###### 📈 Class Probability Distribution")
                probs = pred["probabilities"]
                prob_df = pd.DataFrame([
                    {"Risk Level": k, "Probability (%)": v * 100}
                    for k, v in probs.items()
                ])
                fig_prob = px.bar(
                    prob_df,
                    x="Risk Level",
                    y="Probability (%)",
                    color="Risk Level",
                    color_discrete_map={"Low": "#10B981", "Medium": "#F59E0B", "High": "#EF4444"},
                    text="Probability (%)",
                )
                fig_prob.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
                fig_prob.update_layout(height=240, margin=dict(l=10, r=10, t=20, b=10), yaxis=dict(range=[0, 110]))
                st.plotly_chart(fig_prob, use_container_width=True)

    # ==========================================
    # TAB 2: WHAT-IF SCENARIO SIMULATOR
    # ==========================================
    with tab_simulator:
        st.markdown("##### 🎛️ Interactive Operating Condition Simulator")
        st.caption("Adjust hypothetical operating variables to observe how duty cycles, neglected maintenance, and age affect risk classification.")

        sim_c1, sim_c2 = st.columns(2)
        with sim_c1:
            sim_cat = st.selectbox("Simulated Equipment Category", PRODUCT_CATEGORIES, key="sim_cat")
            sim_age = st.slider("Product Age (Days)", min_value=10, max_value=2000, value=365, step=15)
            sim_daily_hrs = st.slider("Operating Hours Per Day", min_value=1.0, max_value=24.0, value=12.0, step=0.5)

        with sim_c2:
            sim_srv_count = st.slider("Past Preventive Service Count", min_value=0, max_value=15, value=2, step=1)
            sim_days_since_srv = st.slider("Days Elapsed Since Last Service", min_value=0, max_value=sim_age, value=min(120, sim_age), step=10)
            sim_total_hrs = sim_age * sim_daily_hrs
            st.metric("Computed Total Cumulative Hours", f"{sim_total_hrs:,.0f} hrs")

        sim_pred = predict_maintenance_risk(
            product_age_days=sim_age,
            usage_hours_per_day=sim_daily_hrs,
            total_usage_hours=sim_total_hrs,
            previous_service_count=sim_srv_count,
            days_since_last_service=sim_days_since_srv,
            product_category=sim_cat,
        )

        s_risk = sim_pred["risk_level"]
        s_color = {"Low": "#10B981", "Medium": "#F59E0B", "High": "#EF4444"}.get(s_risk, "#3B82F6")

        st.markdown(
            f"""
            <div style="background-color: white; border: 2px dashed {s_color}; border-radius: 8px; padding: 18px; margin: 16px 0; text-align: center;">
                <span style="font-size: 13px; color: #64748B;">Simulated Output Result:</span>
                <h2 style="color: {s_color}; margin: 6px 0;">{s_risk} Maintenance Risk (Confidence: {sim_pred['confidence']*100:.1f}%)</h2>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown("###### Factors Driving This Scenario:")
        for factor in sim_pred["factors"]:
            st.markdown(f"- 🔹 {factor}")

    # ==========================================
    # TAB 3: MODEL ARCHITECTURE & METRICS
    # ==========================================
    with tab_model_metrics:
        st.markdown("##### 🔬 Scikit-Learn Pipeline Architecture & Honest Evaluation Metrics")

        bundle = get_model_bundle()
        m = bundle.get("metrics", {})

        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Model Accuracy", f"{m.get('accuracy', 0.0) * 100:.2f}%")
        with m2:
            st.metric("Macro Precision", f"{m.get('precision_macro', 0.0):.4f}")
        with m3:
            st.metric("Macro Recall", f"{m.get('recall_macro', 0.0):.4f}")
        with m4:
            st.metric("Macro F1-Score", f"{m.get('f1_macro', 0.0):.4f}")

        st.markdown("---")
        c_left, c_right = st.columns(2)

        with c_left:
            st.markdown("###### 🧮 Confusion Matrix (Test Partition)")
            cm = m.get("confusion_matrix")
            labels = m.get("labels", RISK_LEVELS)
            if cm:
                fig_cm = px.imshow(
                    cm,
                    text_auto=True,
                    x=labels,
                    y=labels,
                    labels=dict(x="Predicted Risk", y="Actual Synthetic Risk", color="Count"),
                    color_continuous_scale="Blues",
                )
                fig_cm.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(fig_cm, use_container_width=True)

        with c_right:
            st.markdown("###### 📋 Classification Report Breakdown")
            rep = m.get("classification_report", {})
            if rep:
                rep_rows = []
                for label in RISK_LEVELS:
                    if label in rep:
                        rep_rows.append({
                            "Class": label,
                            "Precision": f"{rep[label]['precision']:.3f}",
                            "Recall": f"{rep[label]['recall']:.3f}",
                            "F1-Score": f"{rep[label]['f1-score']:.3f}",
                            "Support": rep[label]["support"],
                        })
                st.dataframe(pd.DataFrame(rep_rows), use_container_width=True, hide_index=True)

        st.markdown("---")
        st.markdown("###### ⚙️ Pipeline Specifications")
        st.markdown(
            f"""
            - **Algorithm:** Scikit-Learn `RandomForestClassifier` (100 estimators, max depth 8, balanced class weighting)
            - **Preprocessing:** `ColumnTransformer` with `StandardScaler` for numerical metrics and `OneHotEncoder(handle_unknown='ignore')` for equipment categories
            - **Training Sample Count:** {m.get('train_samples', 1200)} records
            - **Test Partition Count:** {m.get('test_samples', 300)} records (Stratified 80/20 split)
            - **Model Last Trained:** `{m.get('trained_at', 'N/A')}`
            """
        )

        if st.button("🔄 Retrain ML Pipeline on Fresh Data"):
            with st.spinner("Retraining Random Forest model..."):
                train_and_evaluate_model(save=True)
                st.success("Model successfully retrained and saved to disk!")
                st.rerun()
