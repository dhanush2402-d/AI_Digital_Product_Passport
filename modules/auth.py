"""Authentication and Session Management module for Streamlit."""

import sys
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from database.db import create_admin, get_admin_by_username
from utils.security import verify_password


def init_session_state() -> None:
    """Initialize authentication session state variables."""
    if "authenticated" not in st.session_state:
        st.session_state["authenticated"] = False
    if "admin_user" not in st.session_state:
        st.session_state["admin_user"] = None
    if "admin_name" not in st.session_state:
        st.session_state["admin_name"] = None


def login(username: str, password: str) -> bool:
    """Authenticate administrator credentials against PBKDF2 hash."""
    admin = get_admin_by_username(username)
    if not admin:
        return False
    if verify_password(password, admin["password_hash"]):
        st.session_state["authenticated"] = True
        st.session_state["admin_user"] = admin["username"]
        st.session_state["admin_name"] = admin["full_name"]
        return True
    return False


def logout() -> None:
    """Clear session authentication state."""
    st.session_state["authenticated"] = False
    st.session_state["admin_user"] = None
    st.session_state["admin_name"] = None
    st.rerun()


def render_login_page() -> None:
    """Render the professional Admin Login and Registration interface."""
    init_session_state()

    st.markdown(
        """
        <div style="text-align: center; margin-bottom: 24px;">
            <div style="font-size: 48px; margin-bottom: 8px;">🛡️</div>
            <h2 style="color: #1E3A8A; margin: 0; font-weight: 700;">MSME Digital Passport Portal</h2>
            <p style="color: #64748B; margin-top: 4px; font-size: 15px;">
                Secure Enterprise Administration & Equipment Lifecycle Tracking
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        tab_login, tab_register = st.tabs(["🔐 Admin Sign In", "➕ Register New Admin"])

        with tab_login:
            st.markdown(
                """
                <div style="background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 16px; margin-bottom: 16px;">
                    <span style="font-size: 13px; color: #475569;">
                        <b>Initial Admin Credentials:</b><br>
                        Username: <code style="color: #1E3A8A;">admin</code><br>
                        Password: <code style="color: #1E3A8A;">AdminPassword@123</code>
                    </span>
                </div>
                """,
                unsafe_allow_html=True,
            )

            with st.form("admin_login_form", clear_on_submit=False):
                username = st.text_input("Username", placeholder="e.g. admin")
                password = st.text_input("Password", type="password", placeholder="Enter password")
                submitted = st.form_submit_button("Sign In to Portal", use_container_width=True)

                if submitted:
                    if not username or not password:
                        st.error("Please provide both username and password.")
                    else:
                        if login(username, password):
                            st.success(f"Welcome back, {st.session_state['admin_name']}!")
                            st.rerun()
                        else:
                            st.error("Invalid credentials. Please verify your username and password.")

        with tab_register:
            st.markdown("##### Create Secondary Administrator Account")
            with st.form("admin_reg_form", clear_on_submit=True):
                new_user = st.text_input("New Username", placeholder="e.g. operations_mgr")
                new_name = st.text_input("Full Name", placeholder="e.g. Rajesh Sharma")
                new_email = st.text_input("Email Address", placeholder="e.g. rajesh@company.com")
                new_pass = st.text_input("Password", type="password", placeholder="Minimum 8 characters")
                confirm_pass = st.text_input("Confirm Password", type="password")
                reg_submitted = st.form_submit_button("Register Administrator", use_container_width=True)

                if reg_submitted:
                    if not new_user or not new_name or not new_pass:
                        st.error("All required fields must be filled.")
                    elif len(new_pass) < 8:
                        st.error("Password must be at least 8 characters long.")
                    elif new_pass != confirm_pass:
                        st.error("Passwords do not match.")
                    elif get_admin_by_username(new_user):
                        st.error(f"Username '{new_user}' is already taken.")
                    else:
                        try:
                            create_admin(new_user, new_pass, new_name, new_email)
                            st.success(f"Admin '{new_user}' registered successfully! You may now sign in.")
                        except Exception as e:
                            st.error(f"Failed to create admin: {e}")


def is_authenticated() -> bool:
    """Check if current session has verified admin privileges."""
    init_session_state()
    return st.session_state.get("authenticated", False)
