"""Product Registration, Editing, Deletion and Inventory Management module."""

import os
import shutil
import sys
from datetime import date
from pathlib import Path
from PIL import Image
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from config import (
    DATE_FORMAT,
    PRODUCT_CATEGORIES,
    PRODUCT_IMAGE_DIR,
)
from database.db import (
    create_product,
    delete_product,
    get_product_by_id,
    list_products,
    product_exists_by_serial,
    update_product,
)
from modules.qr_generator import generate_product_qr_code, get_or_create_qr_code, get_qr_image_bytes
from utils.helpers import (
    format_date,
    format_inr,
    parse_date,
    validate_product_inputs,
)
from utils.security import generate_product_id


def render_product_management() -> None:
    """Render Product Management tabs: Registration, Catalog, Edit, and Actions."""
    st.markdown(
        """
        <div style="margin-bottom: 20px;">
            <h1 style="color: #1E3A8A; margin: 0; font-size: 28px; font-weight: 700;">
                🏭 Equipment & Product Management
            </h1>
            <p style="color: #64748B; margin-top: 4px; font-size: 14px;">
                Register manufactured machinery, generate unique Digital Passports, and maintain catalog specifications.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_register, tab_catalog, tab_edit = st.tabs([
        "➕ Register New Product",
        "📋 Equipment Catalog",
        "✏️ Edit / Delete Equipment",
    ])

    # ==========================================
    # TAB 1: PRODUCT REGISTRATION
    # ==========================================
    with tab_register:
        st.markdown("##### 📝 Register Machinery & Issue Digital Passport")
        st.caption("All fields marked with an asterisk (*) are mandatory.")

        # Suggest next Product ID
        if "new_prod_id" not in st.session_state:
            st.session_state["new_prod_id"] = generate_product_id()

        col_id1, col_id2 = st.columns([3, 1])
        with col_id1:
            st.info(f"🆔 Auto-Generated Passport ID: **{st.session_state['new_prod_id']}**")
        with col_id2:
            if st.button("🔄 Generate New ID"):
                st.session_state["new_prod_id"] = generate_product_id()
                st.rerun()

        with st.form("product_registration_form", clear_on_submit=False):
            col1, col2 = st.columns(2)
            with col1:
                p_name = st.text_input("Product Name *", placeholder="e.g. Industrial Multistage Water Pump")
                p_mfg = st.text_input("Manufacturer Name *", placeholder="e.g. Kirloskar Machinery Pvt Ltd")
                p_cat = st.selectbox("Product Category *", PRODUCT_CATEGORIES)
                p_model = st.text_input("Model Number", placeholder="e.g. KB-MSP-500-HD")
                p_serial = st.text_input("Serial Number * (Must be unique)", placeholder="e.g. SN-2024-88412")
                p_contact = st.text_input("Manufacturer Support Contact", placeholder="e.g. support@manufacturer.in | +91 98765 43210")

            with col2:
                m_date = st.date_input("Manufacturing Date *", value=date.today())
                p_date = st.date_input("Purchase / Commissioning Date *", value=date.today())
                p_warranty = st.number_input("Warranty Duration (in Months) *", min_value=0, max_value=240, value=12, step=1)
                p_price = st.number_input("Product Price (INR ₹) *", min_value=0.0, value=50000.0, step=1000.0)
                p_hours = st.number_input("Estimated Usage Hours Per Day *", min_value=0.0, max_value=24.0, value=8.0, step=0.5)
                p_desc = st.text_area("Product Description & Specs", placeholder="Technical specifications, voltage, pressure, capacity...")

            p_image = st.file_uploader("Upload Product Photo (Optional - JPG, PNG)", type=["jpg", "jpeg", "png"])

            submitted = st.form_submit_button("🚀 Register Product & Generate Passport", use_container_width=True)

            if submitted:
                # Validation
                valid, msg = validate_product_inputs(
                    name=p_name,
                    manufacturer=p_mfg,
                    category=p_cat,
                    serial_number=p_serial,
                    price=p_price,
                    usage_hours_per_day=p_hours,
                    warranty_months=p_warranty,
                )

                if not valid:
                    st.error(f"Validation Error: {msg}")
                elif product_exists_by_serial(p_serial):
                    st.error(f"Duplicate Error: Serial number '{p_serial}' is already registered in the system.")
                else:
                    # Handle Image upload
                    saved_img_path = None
                    if p_image is not None:
                        try:
                            clean_id = st.session_state["new_prod_id"].replace("/", "_")
                            ext = p_image.name.split(".")[-1]
                            dest = PRODUCT_IMAGE_DIR / f"{clean_id}.{ext}"
                            with open(dest, "wb") as f:
                                f.write(p_image.getbuffer())
                            saved_img_path = str(dest)
                        except Exception as e:
                            st.warning(f"Could not save uploaded image: {e}")

                    try:
                        product = create_product(
                            name=p_name,
                            manufacturer=p_mfg,
                            category=p_cat,
                            description=p_desc,
                            model_number=p_model,
                            serial_number=p_serial,
                            manufacturing_date=format_date(m_date),
                            purchase_date=format_date(p_date),
                            warranty_duration_months=int(p_warranty),
                            price_inr=float(p_price),
                            image_path=saved_img_path,
                            usage_hours_per_day=float(p_hours),
                            contact_info=p_contact,
                            product_id=st.session_state["new_prod_id"],
                        )

                        # Generate QR Code immediately
                        qr_path = generate_product_qr_code(
                            product_id=product["product_id"],
                            passport_token=product["passport_token"],
                        )

                        st.success(f"✅ Product '{p_name}' successfully registered with ID {product['product_id']}!")
                        st.session_state["new_prod_id"] = generate_product_id()  # Reset for next
                        st.rerun()

                    except Exception as e:
                        st.error(f"Registration Failed: {e}")

    # ==========================================
    # TAB 2: EQUIPMENT CATALOG
    # ==========================================
    with tab_catalog:
        products = list_products()
        st.markdown(f"##### 📦 Registered Equipment Directory ({len(products)} Items)")

        if not products:
            st.info("No equipment currently registered. Register an item in the 'Register New Product' tab.")
        else:
            # Display Table
            table_data = []
            for p in products:
                table_data.append({
                    "Product ID": p["product_id"],
                    "Name": p["name"],
                    "Category": p["category"],
                    "Manufacturer": p["manufacturer"],
                    "Serial Number": p["serial_number"],
                    "Commissioned": p["purchase_date"],
                    "Warranty": f"{p['warranty_duration_months']} mos",
                    "Price": format_inr(p["price_inr"]),
                    "Duty Cycle": f"{p['usage_hours_per_day']} h/d",
                })
            st.dataframe(pd.DataFrame(table_data), use_container_width=True, hide_index=True)

            st.markdown("---")
            st.markdown("##### 🔍 Inspect Equipment Details & Download QR Passport")
            selected_pid = st.selectbox(
                "Select Product to View Full Passport Details:",
                options=[p["product_id"] for p in products],
                format_func=lambda x: f"{x} - {next((p['name'] for p in products if p['product_id'] == x), '')}",
            )

            if selected_pid:
                selected_prod = get_product_by_id(selected_pid)
                if selected_prod:
                    d_col1, d_col2 = st.columns([2, 1])

                    with d_col1:
                        st.markdown(f"### {selected_prod['name']}")
                        st.markdown(f"**Manufacturer:** {selected_prod['manufacturer']}")
                        st.markdown(f"**Category:** `{selected_prod['category']}`")
                        st.markdown(f"**Model Number:** {selected_prod['model_number'] or 'N/A'}")
                        st.markdown(f"**Serial Number:** `{selected_prod['serial_number']}`")
                        st.markdown(f"**Manufacturing Date:** {selected_prod['manufacturing_date']}")
                        st.markdown(f"**Purchase Date:** {selected_prod['purchase_date']}")
                        st.markdown(f"**Price:** {format_inr(selected_prod['price_inr'])}")
                        st.markdown(f"**Duty Cycle:** {selected_prod['usage_hours_per_day']} hours/day")
                        st.markdown(f"**Support Contact:** {selected_prod['contact_info'] or 'Not provided'}")
                        if selected_prod["description"]:
                            st.markdown(f"**Description:**\n> {selected_prod['description']}")

                        if selected_prod["image_path"] and os.path.exists(selected_prod["image_path"]):
                            st.image(selected_prod["image_path"], caption=selected_prod["name"], width=300)

                    with d_col2:
                        st.markdown("#### 📱 Digital Passport QR")
                        qr_file = get_or_create_qr_code(
                            product_id=selected_prod["product_id"],
                            passport_token=selected_prod["passport_token"],
                        )
                        st.image(str(qr_file), width=220)
                        qr_bytes = get_qr_image_bytes(qr_file)
                        if qr_bytes:
                            st.download_button(
                                label="⬇️ Download QR Code (PNG)",
                                data=qr_bytes,
                                file_name=f"{selected_prod['product_id']}_QR.png",
                                mime="image/png",
                                use_container_width=True,
                            )
                        st.caption(f"Token: `{selected_prod['passport_token'][:12]}...` (Non-guessable)")

    # ==========================================
    # TAB 3: EDIT / DELETE
    # ==========================================
    with tab_edit:
        st.markdown("##### ✏️ Modify or Retire Equipment Record")
        products = list_products()
        if not products:
            st.info("No equipment available to edit.")
        else:
            edit_pid = st.selectbox(
                "Choose Product to Edit or Delete:",
                options=[p["product_id"] for p in products],
                format_func=lambda x: f"{x} - {next((p['name'] for p in products if p['product_id'] == x), '')}",
                key="edit_product_selector",
            )

            target = get_product_by_id(edit_pid)
            if target:
                m_date_val = parse_date(target["manufacturing_date"]) or date.today()
                p_date_val = parse_date(target["purchase_date"]) or date.today()

                with st.form("edit_product_form"):
                    st.markdown(f"**Editing Product:** `{target['product_id']}`")
                    e_col1, e_col2 = st.columns(2)
                    with e_col1:
                        e_name = st.text_input("Product Name", value=target["name"])
                        e_mfg = st.text_input("Manufacturer", value=target["manufacturer"])
                        cat_index = PRODUCT_CATEGORIES.index(target["category"]) if target["category"] in PRODUCT_CATEGORIES else 0
                        e_cat = st.selectbox("Category", PRODUCT_CATEGORIES, index=cat_index)
                        e_model = st.text_input("Model Number", value=target["model_number"] or "")
                        e_serial = st.text_input("Serial Number", value=target["serial_number"])
                        e_contact = st.text_input("Support Contact", value=target["contact_info"] or "")

                    with e_col2:
                        e_m_date = st.date_input("Manufacturing Date", value=m_date_val)
                        e_p_date = st.date_input("Purchase Date", value=p_date_val)
                        e_warranty = st.number_input("Warranty Duration (Months)", min_value=0, max_value=240, value=int(target["warranty_duration_months"]))
                        e_price = st.number_input("Price (INR ₹)", min_value=0.0, value=float(target["price_inr"]), step=1000.0)
                        e_hours = st.number_input("Usage Hours/Day", min_value=0.0, max_value=24.0, value=float(target["usage_hours_per_day"]), step=0.5)
                        e_desc = st.text_area("Description", value=target["description"] or "")

                    e_submitted = st.form_submit_button("💾 Save Changes", use_container_width=True)

                    if e_submitted:
                        valid, err = validate_product_inputs(
                            name=e_name,
                            manufacturer=e_mfg,
                            category=e_cat,
                            serial_number=e_serial,
                            price=e_price,
                            usage_hours_per_day=e_hours,
                            warranty_months=e_warranty,
                        )
                        if not valid:
                            st.error(f"Validation Error: {err}")
                        elif product_exists_by_serial(e_serial, exclude_id=target["product_id"]):
                            st.error(f"Duplicate Error: Serial number '{e_serial}' is already used by another product.")
                        else:
                            try:
                                update_product(
                                    product_id=target["product_id"],
                                    name=e_name,
                                    manufacturer=e_mfg,
                                    category=e_cat,
                                    description=e_desc,
                                    model_number=e_model,
                                    serial_number=e_serial,
                                    manufacturing_date=format_date(e_m_date),
                                    purchase_date=format_date(e_p_date),
                                    warranty_duration_months=int(e_warranty),
                                    price_inr=float(e_price),
                                    usage_hours_per_day=float(e_hours),
                                    contact_info=e_contact,
                                )
                                st.success(f"Product '{target['product_id']}' updated successfully!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Update Failed: {e}")

                # Deletion section with confirmation
                st.markdown("---")
                st.markdown("##### 🗑️ Danger Zone: Retire / Delete Equipment")
                st.warning("Deleting a product permanently removes its warranty and all associated service history. This action cannot be undone.")

                confirm_delete = st.checkbox(f"Yes, I confirm I want to permanently delete {target['product_id']} ({target['name']})")
                if st.button("🗑️ Delete Product Record", type="primary", disabled=not confirm_delete):
                    if delete_product(target["product_id"]):
                        st.success(f"Product {target['product_id']} has been deleted.")
                        st.rerun()
                    else:
                        st.error("Failed to delete product record.")
