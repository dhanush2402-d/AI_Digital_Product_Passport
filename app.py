"""AI Digital Product Passport Generator for MSMEs.

Main application entry point orchestrating sidebar navigation, responsive styling,
database lifecycle, authentication, and submodules.
"""

import sys
from pathlib import Path
import streamlit as st

# Configure project root in path
BASE_DIR = Path(__file__).resolve().parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import (
    APP_ICON,
    APP_SUBTITLE,
    APP_TITLE,
    COLORS,
    COMPANY_TAGLINE,
    PUBLIC_BASE_URL,
)
from database.db import (
    init_db,
    seed_default_admin,
    seed_sample_demonstration_data,
)
from models.predict import get_model_bundle
from modules.auth import is_authenticated, logout, render_login_page
from modules.dashboard import render_dashboard
from modules.maintenance import render_maintenance_prediction
from modules.passport import render_passport_page
from modules.product import render_product_management
from modules.search import render_search_and_filter
from modules.service import render_service_management
from modules.warranty import render_warranty_management

# Page Setup
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Professional Blue & Slate Theme CSS
st.markdown(
    """
    <style>
    /* Global theme enhancements */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Top Header Bar styling */
    .stApp {
        background-color: #F8FAFC;
    }

    /* Clean Card styling */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 12px 16px;
        box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
    }

    /* Primary buttons */
    .stButton>button {
        border-radius: 6px;
        font-weight: 600;
        transition: all 0.2s ease-in-out;
    }
    .stButton>button:hover {
        border-color: #1E3A8A;
        box-shadow: 0 2px 4px rgba(30, 58, 138, 0.2);
    }

    /* Sidebar aesthetics */
    section[data-testid="stSidebar"] {
        background-color: #0F172A;
        color: #F8FAFC;
    }
    section[data-testid="stSidebar"] h1, 
    section[data-testid="stSidebar"] h2, 
    section[data-testid="stSidebar"] h3, 
    section[data-testid="stSidebar"] span, 
    section[data-testid="stSidebar"] p {
        color: #F8FAFC !important;
    }
    section[data-testid="stSidebar"] .stRadio label {
        color: #E2E8F0 !important;
        font-size: 14px;
        padding: 4px 0;
    }

    /* Tabs styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 6px 6px 0 0;
        padding: 10px 16px;
        font-weight: 600;
    }

    /* Dataframe polish */
    div[data-testid="stDataFrame"] {
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        background-color: #FFFFFF;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def bootstrap_application():
    """Perform one-time application startup bootstrapping."""
    init_db()
    seed_default_admin()
    seed_sample_demonstration_data()
    # Pre-warm ML model
    try:
        get_model_bundle()
    except Exception as e:
        print(f"Model warm-up note: {e}")
    return True


def render_about_page() -> None:
    """Render About & Architectural overview of the MSME DPP solution."""
    st.markdown(
        """
        <div style="margin-bottom: 24px;">
            <h1 style="color: #1E3A8A; font-weight: 800; font-size: 30px;">
                🛡️ AI Digital Product Passport (DPP) for MSMEs
            </h1>
            <p style="color: #475569; font-size: 16px; line-height: 1.6;">
                A comprehensive traceability and lifecycle intelligence platform designed specifically for 
                Indian Micro, Small and Medium Enterprises (MSMEs).
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns(2)
    with col1:
        st.markdown(
            """
            ### 🎯 Core Objectives & Solutions
            - **Traceability & Proof of Origin:** Provide each industrial unit with a non-guessable, verifiable digital passport.
            - **Instant QR Verification:** Allow field technicians, distributors, and customers to scan QR codes and inspect lifecycle history without authentication barriers.
            - **Dynamic Warranty Management:** Prevent disputed warranty claims by computing real-time expiry dates and active coverage days.
            - **Service History Ledger:** Maintain a clean maintenance log (repairs, parts replaced, costs in INR ₹).
            - **Predictive AI Risk Scoring:** Estimate equipment servicing requirements from operational duty cycles and age metrics using Scikit-Learn pipelines.
            """
        )

    with col2:
        st.markdown(
            """
            ### 🏗️ Technical Architecture
            - **Frontend:** Streamlit responsive web dashboard with custom CSS theme.
            - **Database:** SQLite relational engine with foreign keys and cascade deletions.
            - **Machine Learning:** Scikit-learn Random Forest Classifier with ColumnTransformer and StandardScaler.
            - **Data Handling:** Pandas, NumPy, and Joblib.
            - **Visualizations:** Plotly Interactive Analytics.
            - **QR Code Engine:** `qrcode` with PIL rendering and configurable public base URLs.
            """
        )

    st.markdown("---")
    st.markdown(
        """
        ### 👨‍💻 Quick Start Instructions
        1. **Sign In as Admin:** Use username `admin` and password `AdminPassword@123` via the **Admin Portal Sign In** tab.
        2. **Inspect Pre-Loaded Equipment:** 5 realistic industrial machines (Water Pump, Electric Motor, Compressor, Generator, Packaging Machine) are pre-loaded with service records.
        3. **Test QR Codes:** Download any QR code from the **Product Management** catalog or inspect the **Public Digital Passport**.
        4. **Simulate AI Maintenance:** Visit **AI Maintenance Risk** to run what-if scenario simulations on duty cycles and service neglect.
        """
    )


def main():
    """Main routing and execution flow."""
    bootstrap_application()

    # Query Parameter Routing: Direct Public Passport Access via QR Code scan
    query_params = st.query_params
    url_token = query_params.get("token", None)

    # Sidebar Header
    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding: 10px 0 16px 0; border-bottom: 1px solid #334155; margin-bottom: 16px;">
                <div style="font-size: 28px; display: inline-block;">🏷️</div>
                <h3 style="color: #FFFFFF; margin: 4px 0 0 0; font-size: 18px; font-weight: 700;">AI MSME DPP</h3>
                <p style="color: #94A3B8; font-size: 11px; margin: 0;">Digital Product Passport Platform</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        # Direct link if token in URL
        if url_token:
            st.info("🔗 Viewing Scanned Product Passport")
            if st.button("⬅️ Back to Main Navigation"):
                del st.query_params["token"]
                st.rerun()

        # Admin Session Status
        authenticated = is_authenticated()
        if authenticated:
            admin_name = st.session_state.get("admin_name", "Administrator")
            st.markdown(
                f"""
                <div style="background-color: #1E293B; border-radius: 6px; padding: 10px; margin-bottom: 16px; border-left: 3px solid #10B981;">
                    <span style="font-size: 11px; color: #94A3B8; text-transform: uppercase;">Signed in as</span><br>
                    <b style="color: #FFFFFF; font-size: 14px;">{admin_name}</b>
                </div>
                """,
                unsafe_allow_html=True,
            )

            # Authenticated Navigation Menu
            nav_options = [
                "📊 Dashboard & Analytics",
                "🏭 Product Management",
                "📜 Warranty Lifecycle",
                "🛠️ Service Records",
                "🤖 AI Maintenance Risk",
                "🔎 Search & Filter",
                "🌐 Public Passport Viewer",
                "ℹ️ About System",
            ]
            selection = st.radio("Navigation Menu:", nav_options, label_visibility="collapsed")

            st.markdown("---")
            if st.button("🚪 Sign Out", use_container_width=True):
                logout()

        else:
            # Guest / Public Navigation Menu
            public_options = [
                "🌐 Public Digital Passport",
                "🔐 Admin Portal Sign In",
                "ℹ️ About System",
            ]
            selection = st.radio("Public Navigation:", public_options, label_visibility="collapsed")

            st.markdown("---")
            st.markdown(
                """
                <div style="background: #1E293B; border-radius: 6px; padding: 10px; font-size: 12px; color: #94A3B8;">
                    <b>Default Admin Credentials:</b><br>
                    User: <code>admin</code><br>
                    Pass: <code>AdminPassword@123</code>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Footer in Sidebar
        st.markdown(
            """
            <div style="position: fixed; bottom: 12px; font-size: 11px; color: #64748B;">
                MSME Traceability &bull; v1.0.0
            </div>
            """,
            unsafe_allow_html=True,
        )

    # Route Execution
    if url_token:
        render_passport_page(token=url_token)
    elif authenticated:
        if selection == "📊 Dashboard & Analytics":
            render_dashboard()
        elif selection == "🏭 Product Management":
            render_product_management()
        elif selection == "📜 Warranty Lifecycle":
            render_warranty_management()
        elif selection == "🛠️ Service Records":
            render_service_management()
        elif selection == "🤖 AI Maintenance Risk":
            render_maintenance_prediction()
        elif selection == "🔎 Search & Filter":
            render_search_and_filter()
        elif selection == "🌐 Public Passport Viewer":
            render_passport_page()
        elif selection == "ℹ️ About System":
            render_about_page()
    else:
        # Unauthenticated / Public Mode
        if selection == "🌐 Public Digital Passport":
            render_passport_page()
        elif selection == "🔐 Admin Portal Sign In":
            render_login_page()
        elif selection == "ℹ️ About System":
            render_about_page()


if __name__ == "__main__":
    main()
