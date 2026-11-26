"""Machine Learning model training for maintenance risk prediction using Random Forest and Scikit-learn Pipeline."""

import datetime
import os
import sys
from pathlib import Path
from typing import Any, Dict, Tuple

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from config import (
    MODEL_PATH,
    PRODUCT_CATEGORIES,
    RISK_LEVELS,
    SAMPLE_DATA_PATH,
    SAVED_MODEL_DIR,
)

NUMERICAL_FEATURES = [
    "product_age_days",
    "usage_hours_per_day",
    "total_usage_hours",
    "previous_service_count",
    "days_since_last_service",
]

CATEGORICAL_FEATURES = ["product_category"]

ALL_FEATURES = NUMERICAL_FEATURES + CATEGORICAL_FEATURES


def generate_synthetic_maintenance_dataset(
    n_samples: int = 1500, random_state: int = 42
) -> pd.DataFrame:
    """
    Generate synthetic demonstration dataset for predictive maintenance.
    DISCLAIMER: This dataset is artificially synthesized for development,
    demonstration, and testing purposes only. It is not derived from real
    telemetry sensors or certified industrial stress testing.
    """
    np.random.seed(random_state)

    categories = np.random.choice(PRODUCT_CATEGORIES, size=n_samples)
    # Product age in days: between 30 and 1800 days (1 month to 5 years)
    age_days = np.random.randint(30, 1800, size=n_samples)
    # Usage hours per day: 2 to 24 hours
    usage_hours_per_day = np.round(np.random.uniform(2.0, 22.0, size=n_samples), 1)
    # Total hours accumulated
    total_hours = age_days * usage_hours_per_day

    # Previous service count: depends roughly on age
    service_counts = np.clip(
        np.random.poisson(lam=age_days / 180.0), 0, 15
    )

    # Days since last service: capped by age
    days_since_service = []
    for i in range(n_samples):
        if service_counts[i] == 0:
            days_since_service.append(age_days[i])
        else:
            # Random interval since last routine visit
            val = np.random.randint(10, min(max(age_days[i] // (service_counts[i] + 1) * 2, 30), age_days[i] + 1))
            days_since_service.append(val)
    days_since_service = np.array(days_since_service)

    # Risk scoring formula based on engineering heuristics + controlled stochastic noise
    risk_labels = []
    for i in range(n_samples):
        tot_hrs = total_hours[i]
        daily_hrs = usage_hours_per_day[i]
        d_last_srv = days_since_service[i]
        srv_cnt = service_counts[i]

        # Base risk points
        score = 0.0

        # High usage penalty
        if daily_hrs > 16.0:
            score += 2.0
        elif daily_hrs > 10.0:
            score += 1.0

        # Accumulated wear
        if tot_hrs > 15000:
            score += 3.0
        elif tot_hrs > 8000:
            score += 1.5

        # Service neglect / overdue
        if d_last_srv > 240:
            score += 3.5
        elif d_last_srv > 150:
            score += 2.0
        elif d_last_srv < 60:
            score -= 1.5

        # Lack of preventive care
        if srv_cnt == 0 and tot_hrs > 4000:
            score += 2.5

        # Random noise mimicking unmodeled mechanical factors (+/- 1.0)
        score += np.random.normal(0, 0.7)

        # Categorize
        if score < 2.0:
            risk = "Low"
        elif score < 4.8:
            risk = "Medium"
        else:
            risk = "High"

        risk_labels.append(risk)

    df = pd.DataFrame({
        "product_age_days": age_days,
        "usage_hours_per_day": usage_hours_per_day,
        "total_usage_hours": total_hours,
        "previous_service_count": service_counts,
        "days_since_last_service": days_since_service,
        "product_category": categories,
        "maintenance_risk": risk_labels,
    })

    return df


def build_pipeline() -> Pipeline:
    """Build a Scikit-learn Pipeline with ColumnTransformer and Random Forest Classifier."""
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERICAL_FEATURES),
            (
                "cat",
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                CATEGORICAL_FEATURES,
            ),
        ]
    )

    clf = RandomForestClassifier(
        n_estimators=100,
        max_depth=8,
        min_samples_split=4,
        random_state=42,
        class_weight="balanced",
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", clf),
        ]
    )
    return pipeline


def train_and_evaluate_model(
    save: bool = True,
    data_path: Path = SAMPLE_DATA_PATH,
    model_path: Path = MODEL_PATH,
) -> Tuple[Pipeline, Dict[str, Any]]:
    """
    Train Random Forest model on the demonstration dataset, evaluate it,
    and save the pipeline bundle.
    """
    # 1. Load or generate dataset
    if data_path.exists():
        try:
            df = pd.read_csv(data_path)
            # Check necessary columns
            if not all(col in df.columns for col in ALL_FEATURES + ["maintenance_risk"]):
                df = generate_synthetic_maintenance_dataset()
                df.to_csv(data_path, index=False)
        except Exception:
            df = generate_synthetic_maintenance_dataset()
            df.to_csv(data_path, index=False)
    else:
        data_path.parent.mkdir(parents=True, exist_ok=True)
        df = generate_synthetic_maintenance_dataset()
        df.to_csv(data_path, index=False)

    X = df[ALL_FEATURES]
    y = df["maintenance_risk"]

    # 2. Train-Test Split (80/20 Stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )

    # 3. Fit Pipeline
    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    # 4. Evaluate
    y_pred = pipeline.predict(X_test)

    accuracy = float(accuracy_score(y_test, y_pred))
    precision_macro = float(precision_score(y_test, y_pred, average="macro", zero_division=0))
    recall_macro = float(recall_score(y_test, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_test, y_pred, average="macro", zero_division=0))
    cm = confusion_matrix(y_test, y_pred, labels=RISK_LEVELS).tolist()
    class_rep = classification_report(y_test, y_pred, labels=RISK_LEVELS, output_dict=True, zero_division=0)

    metrics = {
        "accuracy": accuracy,
        "precision_macro": precision_macro,
        "recall_macro": recall_macro,
        "f1_macro": f1_macro,
        "confusion_matrix": cm,
        "labels": RISK_LEVELS,
        "classification_report": class_rep,
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "trained_at": datetime.datetime.now().strftime("%d-%m-%Y %H:%M:%S"),
        "disclaimer": (
            "NOTICE: This model is trained on synthetic engineering data for demonstration "
            "and workflow validation. It does not replace certified professional inspections."
        ),
    }

    # 5. Save model and metadata bundle
    if save:
        model_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "pipeline": pipeline,
            "metrics": metrics,
            "features": ALL_FEATURES,
            "categories": PRODUCT_CATEGORIES,
            "labels": RISK_LEVELS,
        }
        joblib.dump(payload, model_path)

    return pipeline, metrics


if __name__ == "__main__":
    print("Training predictive maintenance model on synthetic demonstration data...")
    p, m = train_and_evaluate_model()
    print(f"Training completed successfully.")
    print(f"Accuracy:  {m['accuracy'] * 100:.2f}%")
    print(f"Macro F1:  {m['f1_macro']:.4f}")
    print(f"Model saved to: {MODEL_PATH}")
