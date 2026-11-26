"""Unit tests for Scikit-Learn Predictive Maintenance Pipeline and inference."""

import os
import sys
import tempfile
from pathlib import Path
import pytest

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from models.predict import compute_features_for_product, predict_maintenance_risk
from models.train_model import (
    ALL_FEATURES,
    generate_synthetic_maintenance_dataset,
    train_and_evaluate_model,
)


@pytest.fixture(scope="module")
def trained_test_model():
    """Train and cache a test model pipeline in a temporary location."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_path = Path(tmp_dir)
        m_path = tmp_path / "test_model.joblib"
        d_path = tmp_path / "test_data.csv"
        pipeline, metrics = train_and_evaluate_model(
            save=True,
            data_path=d_path,
            model_path=m_path,
        )
        yield m_path, metrics


def test_synthetic_dataset_generation():
    """Verify synthetic dataset generator produces realistic features and valid target column."""
    df = generate_synthetic_maintenance_dataset(n_samples=200)
    assert len(df) == 200
    for feat in ALL_FEATURES:
        assert feat in df.columns
    assert "maintenance_risk" in df.columns
    assert set(df["maintenance_risk"].unique()).issubset({"Low", "Medium", "High"})


def test_pipeline_metrics(trained_test_model):
    """Verify model evaluation metrics satisfy realistic ranges."""
    _, metrics = trained_test_model
    assert "accuracy" in metrics
    assert "f1_macro" in metrics
    assert "confusion_matrix" in metrics
    # Random forest on this dataset typically yields ~75-90% accuracy
    assert 0.65 <= metrics["accuracy"] <= 1.0
    assert 0.60 <= metrics["f1_macro"] <= 1.0


def test_risk_inference(trained_test_model):
    """Verify inference produces valid predictions, probabilities, and factors."""
    m_path, _ = trained_test_model

    # Case 1: Brand new machine with low hours
    pred_low = predict_maintenance_risk(
        product_age_days=60,
        usage_hours_per_day=4.0,
        total_usage_hours=240.0,
        previous_service_count=1,
        days_since_last_service=20,
        product_category="Electric Motors & Drives",
        model_path=m_path,
    )
    assert pred_low["risk_level"] in ["Low", "Medium", "High"]
    assert "probabilities" in pred_low
    assert len(pred_low["factors"]) > 0

    # Case 2: Heavily utilized machine with long service neglect
    pred_high = predict_maintenance_risk(
        product_age_days=1200,
        usage_hours_per_day=20.0,
        total_usage_hours=24000.0,
        previous_service_count=0,
        days_since_last_service=350,
        product_category="Air Compressors & Pneumatics",
        model_path=m_path,
    )
    assert pred_high["risk_level"] in ["Medium", "High"]
    assert any("interval" in f.lower() or "duty" in f.lower() or "wear" in f.lower() or "operational" in f.lower() for f in pred_high["factors"])


def test_feature_computation():
    """Verify dynamic feature extraction from product and service records."""
    product = {
        "product_id": "TEST-123",
        "category": "Industrial Pumps & Fluid Systems",
        "purchase_date": "01-01-2024",
        "manufacturing_date": "01-01-2024",
        "usage_hours_per_day": 10.0,
    }
    services = [
        {"service_date": "01-02-2024"},
        {"service_date": "01-03-2024"},
    ]

    features = compute_features_for_product(product, services)
    assert features["product_category"] == "Industrial Pumps & Fluid Systems"
    assert features["usage_hours_per_day"] == 10.0
    assert features["previous_service_count"] == 2
    assert features["days_since_last_service"] >= 0
