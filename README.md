# 🛡️ AI Digital Product Passport (DPP) Generator for MSMEs

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30%2B-FF4B4B.svg)](https://streamlit.io/)
[![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-1.3%2B-F7931E.svg)](https://scikit-learn.org/)
[![SQLite](https://img.shields.io/badge/Database-SQLite3-003B57.svg)](https://www.sqlite.org/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Currency](https://img.shields.io/badge/Currency-INR%20(%E2%82%B9)-brightgreen.svg)]()
[![Date%20Format](https://img.shields.io/badge/Date%20Format-DD--MM--YYYY-informational.svg)]()

> **Empowering Indian Micro, Small, and Medium Enterprises (MSMEs) with end-to-end industrial equipment traceability, tamper-evident digital warranty passports, dynamic lifecycle service tracking, and AI-driven predictive maintenance.**

---

## 📑 Table of Contents
1. [Project Overview](#-project-overview)
2. [Problem Statement](#-problem-statement)
3. [Proposed Solution](#-proposed-solution)
4. [Key Objectives](#-key-objectives)
5. [Feature Highlights](#-feature-highlights)
6. [Technology Stack](#-technology-stack)
7. [System Architecture](#-system-architecture)
8. [Folder Structure](#-folder-structure)
9. [Database Schema & Architecture](#-database-schema--architecture)
10. [Installation & Windows Environment Setup](#-installation--windows-environment-setup)
11. [Running the Application](#-running-the-application)
12. [Default Administrator Credentials & Security](#-default-administrator-credentials--security)
13. [How QR Code Passports Work](#-how-qr-code-passports-work)
14. [Machine Learning Methodology](#-machine-learning-methodology)
15. [Actual Model Evaluation Results](#-actual-model-evaluation-results)
16. [Screenshots & UI Showcase](#-screenshots--ui-showcase)
17. [Limitations & Honest Engineering Disclosures](#-limitations--honest-engineering-disclosures)
18. [Future Enhancements & Roadmap](#-future-enhancements--roadmap)
19. [Publishing to GitHub](#-publishing-to-github)
20. [Author & Acknowledgments](#-author--acknowledgments)

---

## 🌟 Project Overview
The **AI Digital Product Passport (DPP) Generator for MSMEs** is an enterprise-grade full-stack web application designed to help manufacturing and engineering MSMEs modernize their machinery lifecycle operations. Inspired by the European Union Digital Product Passport (EU DPP) regulatory frameworks and tailored specifically for Indian manufacturing standards (using Indian Rupee **₹** and **DD-MM-YYYY** timestamps), this system bridges the gap between physical machinery and cloud-accessible digital twins.

Each manufactured unit is registered with a cryptographically secure, non-guessable token, generating a high-resolution QR code that can be metal-etched, printed, or attached to equipment nameplates. Field technicians, auditors, and customers can scan this QR code to immediately view public warranty certificates and certified maintenance histories without administrative authentication barriers, while proprietary enterprise operations remain securely protected.

---

## ⚠️ Problem Statement
Micro, Small, and Medium Enterprises (MSMEs) represent over 30% of India's GDP and roughly 45% of manufacturing output. However, their post-sale lifecycle management faces severe vulnerabilities:
- **Paper-Based Inefficiency:** Physical warranty cards, paper receipts, and user manuals are routinely misplaced, leading to disputed warranty claims and delayed repairs.
- **Counterfeit Spares & Unverified Repairs:** Without a transparent service log, equipment owners cannot verify whether replaced components (seals, bearings, impellers) are genuine OEM parts or uncertified aftermarket substitutes.
- **Unplanned Machine Downtime:** MSMEs typically rely on reactive maintenance (repairing only after breakdown). Catastrophic equipment failures cause expensive factory-floor halts.
- **Lack of Traceability:** Sub-tier suppliers lack lightweight, affordable digital tools to prove product provenance, serial number authenticity, and carbon/operating duty compliance.

---

## 💡 Proposed Solution
Our system solves these challenges by providing:
1. **Zero-Friction Product Digitalization:** Instant registration of machinery with automated uniqueness validation, duplicate serial prevention, and dynamic DPP identifiers (`DPP-YYYY-XXXXX`).
2. **Public-Facing Digital Product Passport:** Clean, tamper-evident certificate accessible via non-guessable URL tokens. Completely read-only for public visitors; never exposes administrative passwords or internal records.
3. **Automated Warranty Lifecycles:** Real-time computation of Active, Expiring Soon (within 30 days), and Expired statuses using current calendar math.
4. **Maintenance History & Cost Ledger:** Certified technician service logging with problems reported, corrective repairs performed, parts replaced, and costs tracked in Indian Rupees (`₹`).
5. **AI Predictive Maintenance Risk Engine:** Scikit-Learn Random Forest pipeline that analyzes age, daily duty cycles, cumulative operating hours, and service recency to classify maintenance risk (`Low`, `Medium`, `High`) with transparent explainability factors.

---

## 🎯 Key Objectives
- **Modernize MSME Operations:** Replace paper warranty booklets with standardized Digital Product Passports.
- **Facilitate Trust & Transparency:** Allow customers and inspectors to audit maintenance logs via physical QR scans.
- **Prevent Claim Fraud:** Ensure strict serial number uniqueness and calculate warranty validity dynamically.
- **Provide Actionable Early Warnings:** Highlight equipment operating under excessive duty cycles or overdue for preventive service.
- **Maintain Low Total Cost of Ownership:** Built completely with free, open-source libraries without recurring cloud API fees or vendor lock-in.

---

## 🚀 Feature Highlights

### 🛡️ Administrative Portal & Security
- **PBKDF2-HMAC-SHA256 Password Hashing:** With 200,000 hashing rounds and individual 16-byte random salts.
- **Session-Based Access Control:** Unauthorized users cannot access management or edit interfaces.
- **Secondary Admin Registration:** Facility managers can register secondary operator accounts.

### 📊 Real-Time Analytics Dashboard
- **Live Fleet KPIs:** Total registered equipment, active warranties, expiring/expired units, service events, and AI high-risk flags.
- **Interactive Plotly Visualizations:**
  - Product Category Distribution (Donut Chart)
  - Warranty Status Breakdown (Bar Chart)
  - AI Maintenance Risk Distribution (Pie Chart)
  - Equipment Registration Timeline (Spline Chart)
- **High-Risk Attention Ledger:** Automatically highlights machines requiring urgent inspection.

### 🏭 Equipment Registration & Management
- **Pre-Validation:** Enforces minimum string lengths, valid numeric ranges (0–24 hours/day), and positive costs.
- **Duplicate Prevention:** SQLite unique constraint prevents identical serial numbers.
- **Image Upload:** Upload product photos saved to local asset directories.
- **Full CRUD:** Full editing, specifications update, and cascade deletion with explicit confirmation checkbox.

### 📱 QR Code Engine
- **Standardized Generation:** Generates high-resolution PNG QR codes using the `qrcode` library.
- **Safe Deep-Linking:** Links directly to `/?token=<passport_token>`.
- **Configurable Base URL:** Public base URL can be customized via environment variables (`DPP_PUBLIC_BASE_URL`) for local development or production domain deployments.
- **Instant Download:** One-click PNG file download button in the admin interface.

### 🌐 Customer Digital Product Passport
- **No Login Required:** Customers and technicians simply scan the QR code.
- **Tamper-Evident Layout:** Features official product name, model number, serial number, commissioning date, image, and support contacts.
- **Commercial Warranty Badge:** Shows real-time Active/Expiring/Expired status with remaining days count.
- **Service Ledger:** Displays complete chronological history of repairs, replaced parts, and certified technician signatures.

### 🤖 AI Maintenance Prediction
- **Scikit-Learn Pipeline:** Features `StandardScaler` for numeric metrics and `OneHotEncoder` for categories, driving a balanced `RandomForestClassifier`.
- **Fleet Assessment:** Inspects existing machines in the database, evaluating duty cycles and days since last service.
- **What-If Scenario Simulator:** Allows facility engineers to adjust hypothetical operating sliders (daily hours, service frequency) and observe predicted risk levels and class probabilities.
- **Evaluation Reporting:** In-app metrics review displaying accuracy, macro precision, recall, F1-score, and Plotly confusion matrix heatmap.

### 🔎 Multi-Dimensional Search & Filtering
- Combined search across Product Name, Product ID, and Serial Number.
- Dropdown filtering by Category, Manufacturer, Warranty Status, and Maintenance Risk Level.
- One-click CSV export of filtered equipment registries.

---

## 💻 Technology Stack

| Layer | Technology | Purpose |
|---|---|---|
| **Programming Language** | Python 3.10+ | Core language environment |
| **Frontend Framework** | Streamlit | Responsive web application and dashboard |
| **Relational Database** | SQLite 3 | Persistent data storage with foreign keys and cascade rules |
| **Machine Learning** | Scikit-learn (1.3+) | Feature scaling, one-hot encoding, and Random Forest classification |
| **Data Processing** | Pandas, NumPy | Data manipulation, telemetry synthesis, and table formatting |
| **Visualization** | Plotly Express & Graph Objects | Dynamic, responsive analytical charts |
| **QR Code Generation** | `qrcode[pil]`, Pillow | QR code rendering and PNG export |
| **Model Persistence** | Joblib | Serialization and caching of trained ML pipelines |
| **Date Arithmetic** | `python-dateutil` | Calendar-accurate month additions and delta calculations |
| **Testing Framework** | Pytest | Automated unit and integration testing suite |

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    subgraph Client Layer
        A[Mobile QR Scanner / Customer Browser] -->|Scan QR / Deep Link| B[Public Digital Passport]
        C[Admin Desktop / Tablet Browser] -->|Authenticate| D[Admin Dashboard Portal]
    end

    subgraph Application Layer Streamlit
        D --> E[Product Management]
        D --> F[Warranty Lifecycle]
        D --> G[Service & Repair Ledger]
        D --> H[AI Maintenance Risk Engine]
        D --> I[Advanced Search & Export]
        B --> J[Read-Only Passport Verification]
    end

    subgraph Intelligence & Services
        H --> K[Scikit-Learn Pipeline]
        K --> L[Feature Scaler + OneHotEncoder]
        L --> M[Random Forest Classifier]
        E --> N[QR Code Generator Module]
    end

    subgraph Data & Storage Layer
        E & F & G & J --> O[(SQLite Database: dpp.db)]
        O --> P[(admins)]
        O --> Q[(products)]
        O --> R[(warranties)]
        O --> S[(service_records)]
        N --> T[assets/qr_codes/*.png]
        M --> U[models/saved_model/*.joblib]
    end
```

---

## 📂 Folder Structure

```
AI_Digital_Product_Passport/
│
├── app.py                      # Main Streamlit application entry point
├── config.py                   # Centralized configuration, paths, categories & branding
├── requirements.txt            # Python dependencies
├── README.md                   # Comprehensive documentation & setup manual
├── .gitignore                  # Git ignore specifications
│
├── database/
│   ├── __init__.py
│   └── db.py                   # SQLite schema, foreign keys, cascade logic, CRUD & seeders
│
├── modules/
│   ├── __init__.py
│   ├── auth.py                 # Admin authentication, session state & registration
│   ├── dashboard.py            # KPI metrics & Plotly interactive analytical charts
│   ├── product.py              # Product registration, validation, editing & deletion
│   ├── qr_generator.py         # QR code rendering, deep link builder & bytes export
│   ├── passport.py             # Public read-only digital product passport viewer
│   ├── warranty.py             # Warranty tracking, dynamic expiry & terms update
│   ├── service.py              # Service visit logging, technician notes & repair history
│   ├── maintenance.py          # AI maintenance risk inference, simulator & metrics
│   └── search.py               # Multi-filter search registry & CSV export
│
├── models/
│   ├── __init__.py
│   ├── train_model.py          # Dataset generation, pipeline construction, training & eval
│   ├── predict.py              # Feature compilation & model inference routines
│   └── saved_model/
│       └── maintenance_model.joblib # Serialized Random Forest pipeline & metrics bundle
│
├── assets/
│   ├── qr_codes/               # Generated PNG QR code files
│   └── product_images/         # Uploaded equipment photos
│
├── utils/
│   ├── __init__.py
│   ├── helpers.py              # Date formatting, INR currency formatter & validators
│   └── security.py             # PBKDF2 hashing, passport token & product ID generator
│
├── tests/
│   ├── __init__.py
│   ├── test_database.py        # Database schema, foreign keys & cascade tests
│   ├── test_auth.py            # Password hashing & authentication tests
│   ├── test_products.py        # Product registration, duplicate serial & edit tests
│   ├── test_warranty.py        # Expiry calculations & status classification tests
│   ├── test_qr.py              # QR generation & byte read tests
│   └── test_model.py           # ML training, feature compilation & inference tests
│
├── data/
│   └── sample_maintenance_data.csv # Synthetic demonstration dataset (1,500 rows)
│
└── screenshots/                # Application UI screenshots
```

---

## 🗄️ Database Schema & Architecture

SQLite relational database engine (`database/dpp.db`) configured with `PRAGMA foreign_keys = ON;`.

```mermaid
erDiagram
    admins {
        INTEGER id PK
        TEXT username UK
        TEXT password_hash
        TEXT full_name
        TEXT email
        TIMESTAMP created_at
    }

    products {
        INTEGER id PK
        TEXT product_id UK
        TEXT passport_token UK
        TEXT name
        TEXT manufacturer
        TEXT category
        TEXT description
        TEXT model_number
        TEXT serial_number UK
        TEXT manufacturing_date
        TEXT purchase_date
        INTEGER warranty_duration_months
        REAL price_inr
        TEXT image_path
        REAL usage_hours_per_day
        TEXT contact_info
        TIMESTAMP created_at
        TIMESTAMP updated_at
    }

    warranties {
        INTEGER id PK
        TEXT product_id FK,UK
        TEXT start_date
        INTEGER duration_months
        TEXT expiry_date
        TEXT status
        INTEGER remaining_days
        TEXT terms_conditions
        TIMESTAMP updated_at
    }

    service_records {
        INTEGER id PK
        TEXT product_id FK
        TEXT service_date
        TEXT service_type
        TEXT problem_description
        TEXT repair_details
        TEXT parts_replaced
        TEXT technician_name
        REAL cost_inr
        TEXT next_recommended_service_date
        TIMESTAMP created_at
    }

    products ||--|| warranties : "has one"
    products ||--o{ service_records : "has many"
```

---

## ⚙️ Installation & Windows Environment Setup

### 1. Prerequisites
- **Python 3.10 to 3.13** installed on Windows.
- Ensure `python` and `pip` are accessible in your system PATH.

### 2. Clone or Open Workspace
Open Windows PowerShell and navigate to the project directory:
```powershell
cd c:\Users\dhanu\Desktop\AI_Digital_Product_Passport
```

### 3. Create a Virtual Environment
```powershell
python -m venv venv
```

### 4. Activate the Virtual Environment
```powershell
# Windows PowerShell:
.\venv\Scripts\Activate.ps1

# If execution policy blocks activation, temporarily enable for current process:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope Process
.\venv\Scripts\Activate.ps1
```

### 5. Install Dependencies
```powershell
pip install -r requirements.txt
```

---

## ▶️ Running the Application

Launch the application using Streamlit:
```powershell
streamlit run app.py
```

Once started, Streamlit will display the local access URL:
```
Local URL: http://localhost:8501
Network URL: http://<your-lan-ip>:8501
```
Open your browser to `http://localhost:8501`.

---

## 🔐 Default Administrator Credentials & Security

The system automatically initializes a secure administrator account upon first launch:

| Field | Default Value | Notes |
|---|---|---|
| **Username** | `admin` | Case-insensitive match |
| **Password** | `AdminPassword@123` | Stored as PBKDF2-HMAC-SHA256 salted hash |
| **Role** | Lead Operations Admin | Full creation, modification, and deletion access |

> 🔒 **Security Best Practice:** Administrators can register secondary administrator accounts directly from the **Admin Portal Sign In** tab. Passwords are never saved in plain text.

---

## 📱 How QR Code Passports Work

1. **Generation:** When a product is registered, a 32-character cryptographically secure token (`passport_token`) is generated (e.g. `token_water_pump_sample_001_secure`).
2. **Deep URL Composition:** The QR code encodes:
   ```
   http://localhost:8501/?token=<passport_token>
   ```
3. **Configuring Production URLs:** To generate QR codes pointing to a live domain after deployment, set the environment variable:
   ```powershell
   $env:DPP_PUBLIC_BASE_URL="https://passport.yourcompany.com"
   streamlit run app.py
   ```
4. **Instant Verification:** Anyone scanning the physical QR code with their mobile phone or tablet opens the public digital passport directly. No login is prompted, and no sensitive admin controls are exposed.

---

## 🧠 Machine Learning Methodology

### 1. Objective & Formulation
The predictive maintenance task is framed as a **3-class supervised classification problem**:
$$\text{Target} \in \{\text{Low Risk}, \text{Medium Risk}, \text{High Risk}\}$$

### 2. Feature Vector
The model ingests 6 operational variables:
1. `product_age_days`: Time elapsed since commissioning (in days).
2. `usage_hours_per_day`: Daily operational duty cycle (range: 0–24 hours).
3. `total_usage_hours`: Cumulative operating hours ($\text{Age} \times \text{Daily Hours}$).
4. `previous_service_count`: Count of past preventive/corrective visits.
5. `days_since_last_service`: Recency of last maintenance visit.
6. `product_category`: Categorical machine family (8 major industrial categories).

### 3. Pipeline Architecture
```
Raw Features
  ├── Numerical Metrics ────────> StandardScaler() ─────────────┐
  └── Product Category  ────────> OneHotEncoder(ignore_unknown) ──┼──> RandomForestClassifier
                                                                  │    (n_estimators=100, max_depth=8,
                                                                  │     class_weight='balanced')
                                                                  ▼
                                                          [Low / Medium / High Risk]
```

---

## 📊 Actual Model Evaluation Results

Trained on 1,500 synthetic industrial records with an **80/20 stratified split** (1,200 training rows, 300 test rows):

| Metric | Result | Evaluation Assessment |
|---|---|---|
| **Overall Accuracy** | **83.67%** | High discriminative accuracy across categories |
| **Macro Precision** | **0.8344** | Balanced positive predictive value |
| **Macro Recall** | **0.8351** | Strong detection across low, medium, and high risk |
| **Macro F1-Score** | **0.8341** | Harmonized balance without majority-class bias |

### Confusion Matrix Breakdown (Test Partition - 300 Samples)

| Actual \ Predicted | Low Risk (Predicted) | Medium Risk (Predicted) | High Risk (Predicted) |
|---|:---:|:---:|:---:|
| **Low Risk (Actual)** | **92** | 12 | 1 |
| **Medium Risk (Actual)** | 10 | **84** | 11 |
| **High Risk (Actual)** | 0 | 15 | **75** |

---

## 🖼️ Screenshots & UI Showcase

Add your captured screenshots directly into the `screenshots/` directory using the filenames below. Once added, GitHub will automatically render them here.

### 1. Executive Operations & KPI Dashboard
![Executive Dashboard](screenshots/01_admin_dashboard.png)
*Real-time KPI metric cards, high-risk banners, and 4 Plotly interactive charts.*

### 2. Product Registration & Validation
![Product Registration](screenshots/02_product_registration.png)
*Industrial equipment registration with auto-generated ID, duplicate serial prevention, and photo upload.*

### 3. Equipment Catalog & QR Passports
![Equipment Catalog](screenshots/03_equipment_catalog_qr.png)
*Searchable master equipment catalog with one-click QR code inspection and PNG download.*

### 4. Public Digital Product Passport
![Public Digital Passport](screenshots/04_public_digital_passport.png)
*Customer-facing official verification certificate displaying active warranty status badge and service timeline.*

### 5. Warranty Lifecycle Matrix
![Warranty Lifecycle](screenshots/05_warranty_lifecycle.png)
*Dynamic tracking of Active, Expiring Soon, and Expired coverage with real-time day countdowns.*

### 6. Service & Maintenance Ledger
![Service Records](screenshots/06_service_history_ledger.png)
*Chronological repair logs, technician signatures, replaced components, and costs in INR (₹).*

### 7. AI Maintenance Risk & What-If Simulator
![AI Maintenance Simulator](screenshots/07_ai_maintenance_simulator.png)
*Random Forest telemetry risk prediction and interactive parameter slider simulator.*

### 8. Multi-Dimensional Search & CSV Export
![Advanced Search & Filter](screenshots/08_search_and_multi_filter.png)
*Multi-filter criteria across categories, manufacturers, warranty status, and AI risk with CSV export.*

---

## ⚠️ Limitations & Honest Engineering Disclosures

1. **Synthetic Demonstration Data:** The initial machine learning model is trained on heuristically generated synthetic operational data. While mathematically consistent with industrial physics, **it has not been validated against certified real-world industrial stress-testing**. It should not be used as the sole basis for safety-critical maintenance decisions.
2. **Telemetry Manual Input:** In the current version, daily usage hours are entered at registration or during service visits. Full commercial deployment requires real-time IoT vibration, thermal, and current sensor telemetry.
3. **Single Database Deployment:** The current implementation uses SQLite for simplicity, portability, and zero-configuration setups. For multi-factory enterprise clusters, PostgreSQL with row-level security is recommended.

---

## 🔮 Future Enhancements & Roadmap
- [ ] **IoT Telemetry Ingestion:** MQTT / HTTP ingestion endpoints for real-time ESP32 / Raspberry Pi vibration and temperature monitoring.
- [ ] **Cryptographic Proof-of-Origin:** Anchoring passport hashes to a tamper-proof distributed ledger or OpenTimestamps.
- [ ] **Automated PDF Export:** One-click generation of printable, ISO-compliant PDF warranty certificates and compliance reports.
- [ ] **Multi-Language Localization:** Support for Hindi, Tamil, Telugu, Marathi, and Gujarati for factory-floor technicians.
- [ ] **Automated WhatsApp / SMS Alerts:** Scheduled notifications when warranties or AMC contracts are within 30 days of expiry.

---

## 🚀 Publishing to GitHub

To publish this project to your GitHub account:

```powershell
# 1. Initialize Git repository
git init

# 2. Add files
git add .

# 3. Commit changes
git commit -m "Initial release: AI Digital Product Passport Generator for MSMEs"

# 4. Create repository on GitHub, then link remote:
git remote add origin https://github.com/<your-username>/AI_Digital_Product_Passport.git

# 5. Push to main branch
git branch -M main
git push -u origin main
```

---

## 👨‍💻 Author & License
- **Developed for:** Indian MSMEs seeking affordable, modern digital traceability.
- **License:** Open-source under the [MIT License](LICENSE).
