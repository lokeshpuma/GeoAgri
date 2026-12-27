"""PRD v4.0 Phase 3 tests: fusion weights, geometry validator, explainability, and evaluation."""
import sys
from pathlib import Path
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app
from app.services.fusion.engine import load_fusion_weights
from app.services.geo.geometry_validator import validate_polygon_geometry
from app.services.explain.explainer import build_crop_explanation
from app.services.crops.registry import get_crop_registry
from ml.evaluation.evaluate_v4 import (
    ndcg_at_k,
    evaluate_yield_coverage,
    land_class_confusion_matrix,
    compare_recommender_to_baseline,
)

client = TestClient(app)


def test_p1_7_fusion_weights_loaded_from_yaml_and_goals():
    default_w = load_fusion_weights()
    profit_w = load_fusion_weights(goal="highest_profit")
    water_w = load_fusion_weights(goal="least_water")
    risk_w = load_fusion_weights(goal="lowest_risk")
    assert round(sum(default_w.values()), 2) == 1.0
    assert profit_w["yield"] > default_w["yield"]
    assert water_w["irrigation_cost"] > default_w["irrigation_cost"]
    assert risk_w["climate_risk"] > default_w["climate_risk"]


def test_p1_12_shared_geometry_validator_rejects_bowtie():
    bowtie = [[76.0, 12.0], [76.01, 12.01], [76.01, 12.0], [76.0, 12.01], [76.0, 12.0]]
    valid, err = validate_polygon_geometry(bowtie)
    assert valid is False
    assert "self-intersecting" in err.lower()

    resp = client.post("/api/v1/predict/full-report", json={"polygon": bowtie, "season": "kharif"})
    assert resp.status_code == 422


def test_explainability_payload_shape():
    crop = get_crop_registry().get_crop("finger_millet")
    exp = build_crop_explanation(
        crop_rec={"crop_id": "finger_millet", "crop_name": "Finger Millet (Ragi)", "expected_yield_t_ha": None},
        rank=1,
        environment={"rainfall_mm": 620.0, "temp_mean_c": 25.0, "ph": 6.4},
        crop_profile=crop,
    )
    assert exp["crop_id"] == "finger_millet"
    assert exp["rank"] == 1
    assert isinstance(exp["factors"], list) and len(exp["factors"]) >= 2
    assert "phosphorus" in exp["missing_data"]
    assert "verified_district_yield" in exp["missing_data"]


def test_evaluation_metrics_ndcg_coverage_confusion():
    assert ndcg_at_k(["a", "b", "c"], ["a", "b"], k=3) == 1.0
    cov = evaluate_yield_coverage([1.0, 2.0, 3.0, 4.0, 5.0], [0.5, 1.5, 2.5, 3.5, 6.0], [1.5, 2.5, 3.5, 4.5, 7.0])
    assert cov["coverage_p10_p90_pct"] == 80.0
    assert cov["passes_target_75_85"] is True

    cm = land_class_confusion_matrix(["AG", "AG", "FOR", "URB"], ["AG", "FOR", "FOR", "URB"])
    assert cm["accuracy"] == 0.75
    assert cm["per_class_recall"]["FOR"] == 1.0
    assert cm["per_class_recall"]["AG"] == 0.5

    cmp_res = compare_recommender_to_baseline(
        [{"predicted": ["a", "b", "c", "d", "e"], "actual_top": ["a", "b"]}],
        most_grown_top5=["x", "y", "z", "w", "a"],
    )
    assert cmp_res["beats_baseline"] is True
