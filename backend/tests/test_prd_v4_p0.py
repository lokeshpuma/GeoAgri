"""
PRD v4.0 Phase 1 — Failing-first tests for P0-1 through P0-8 (Truth Fixes).
Every test asserts honest data, removal of fabricated constants/multipliers,
and proper upload/session/unit handling.
"""
import io
import json
import sys
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.models.model_b_recommendation.model import (
    ModelBRecommendation,
    compute_bioclimatic_affinity,
)
from app.services.landrecords.user_document import (
    UserDocumentProvider,
    parse_extent_to_ha,
    _SESSION_DOCUMENT_STORE,
)

BACKEND_DIR = Path(__file__).resolve().parents[1]
client = TestClient(app)


# P0-1: Recommender does not load mismatched RF model or fake N*10 / P=40 / K=40
def test_p0_1_model_b_does_not_load_mismatched_rf_or_fake_npk():
    model_b = ModelBRecommendation()
    assert model_b.model_artifact is None, (
        "P0-1: Mismatched RF crop_recommendation_model.joblib must not be served."
    )
    # Scores must not depend on fabricated N*10 / P=40 / K=40 defaults
    res_no_npk = model_b.predict({
        "latitude": 14.46,
        "longitude": 75.92,
        "rainfall_mm": 680.0,
        "temp_mean_c": 27.2,
        "ph": 6.8,
        "humidity_pct": 65.0,
    }, season="kharif")
    res_with_npk = model_b.predict({
        "latitude": 14.46,
        "longitude": 75.92,
        "rainfall_mm": 680.0,
        "temp_mean_c": 27.2,
        "ph": 6.8,
        "humidity_pct": 65.0,
        "nitrogen_g_kg": 0.5,
        "phosphorus_ppm": 25.0,
        "potassium_ppm": 110.0,
    }, season="kharif")
    assert res_no_npk["rice"]["score"] == res_with_npk["rice"]["score"]


# P0-2: Legacy Kaggle CSVs moved out of raw/ into legacy/
def test_p0_2_legacy_kaggle_csvs_quarantined():
    raw_dir = BACKEND_DIR / "ml" / "data" / "raw"
    legacy_dir = BACKEND_DIR / "ml" / "data" / "legacy"
    for fname in [
        "Crop_recommendation.csv",
        "Crop_recommendation_with_intercrops.csv",
        "Crop_yield.csv",
    ]:
        assert not (raw_dir / fname).exists(), f"P0-2: {fname} must be moved out of data/raw/"
        assert (legacy_dir / fname).exists(), f"P0-2: {fname} must exist in data/legacy/"


# P0-3: No hand-typed regional multipliers or overlapping lat/lon boxes
def test_p0_3_no_hand_typed_regional_multipliers():
    assert compute_bioclimatic_affinity("finger_millet", 14.46, 75.92, 680.0, 27.2) == 1.0
    assert compute_bioclimatic_affinity("apple", 14.46, 75.92, 680.0, 27.2) == 1.0
    assert compute_bioclimatic_affinity("pearl_millet", 29.5, 75.0, 400.0, 28.0) == 1.0
    assert compute_bioclimatic_affinity("wheat", 29.5, 75.0, 400.0, 28.0) == 1.0
    assert compute_bioclimatic_affinity("almond", 37.0, -120.0, 300.0, 20.0) == 1.0


# P0-4: Model card matches served recommender and records release gate status
def test_p0_4_model_card_matches_served_recommender_and_gate():
    card_path = BACKEND_DIR / "ml" / "models" / "model_card.json"
    card = json.loads(card_path.read_text(encoding="utf-8"))
    model_b = card["model_b_recommender"]
    assert model_b.get("served_model") == "rule-based envelope ranking"
    assert model_b.get("beats_baseline") is False
    assert model_b.get("release_gate") == "blocked_below_baseline"


# P0-5: Missing GEE bands and unqueried S1/indices return None (no fake constants)
def test_p0_5_gee_returns_none_for_missing_bands_and_unqueried_s1():
    from app.services.geo.gee_client import fetch_satellite_features

    mock_ee = MagicMock()
    mock_ee.data.is_initialized.return_value = True
    # Return empty dicts to simulate missing SRTM and Sentinel-2 bands
    mock_ee.Image.return_value.addBands.return_value.reduceRegion.return_value.getInfo.return_value = {}
    mock_ee.Image.return_value.select.return_value.addBands.return_value.reduceRegion.return_value.getInfo.return_value = {}
    mock_ee.Image.return_value.divide.return_value.select.return_value.addBands.return_value.reduceRegion.return_value.getInfo.return_value = {}
    mock_ee.ImageCollection.return_value.filterBounds.return_value.filterDate.return_value.map.return_value.size.return_value.gt.return_value = 0

    fake_settings = MagicMock()
    fake_settings.GEE_MOCK_FALLBACK = False
    fake_settings.is_synthetic_allowed.return_value = False

    with patch.dict(sys.modules, {"ee": mock_ee}), \
         patch("app.core.config.get_settings", return_value=fake_settings):
        feats = fetch_satellite_features(None, (76.0, 14.5), season="kharif")

    for k in [
        "elevation", "slope", "aspect", "hillshade", "twi",
        "ndvi", "ndwi", "evi", "savi", "ndmi",
        "nbr", "gndvi", "ndsi",
        "b1", "b2", "b3", "b4", "b5", "b6", "b7", "b8", "b8a", "b9", "b10", "b11", "b12",
        "b8_std", "b4_std",
        "vv", "vh", "vv_vh_ratio", "rvi",
    ]:
        assert feats.get(k) is None, f"P0-5: Expected None for missing/unqueried '{k}', got {feats.get(k)!r}"


# P0-6: Correct unit conversion for '2 acres 20 guntas' => 2.5 * 0.40468564224 = 1.0117 ha
def test_p0_6_two_acres_twenty_guntas_is_exact():
    val = parse_extent_to_ha("Survey No 52, total extent 2 acres 20 guntas in cultivation.")
    assert val == pytest.approx(1.0117, abs=0.0002), (
        f"P0-6: Expected 1.0117 ha for 2 acres 20 guntas, got {val}"
    )


# P0-7: Upload endpoint passes raw PDF bytes, enforces size & type allow-list, Dockerfile has tesseract-ocr
def test_p0_7_upload_preserves_pdf_bytes_and_validates_type_and_size():
    raw_pdf_content = (
        b"%PDF-1.4\n"
        b"1 0 obj <</Type /Catalog /Pages 2 0 R>> endobj\n"
        b"2 0 obj <</Type /Pages /Kids [3 0 R] /Count 1>> endobj\n"
        b"3 0 obj <</Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources <</Font <</F1 5 0 R>>>>>> endobj\n"
        b"4 0 obj <</Length 120>> stream\n"
        b"BT\n"
        b"/F1 12 Tf\n"
        b"100 700 Td\n"
        b"(Survey No: 182 Hissa: 4 Extent: 3.2 ha Bagayat Canal) Tj\n"
        b"ET\n"
        b"endstream\n"
        b"endobj\n"
        b"5 0 obj <</Type /Font /Subtype /Type1 /BaseFont /Helvetica>> endobj\n"
        b"xref\n"
        b"0 6\n"
        b"0000000000 65535 f \n"
        b"0000000009 00000 n \n"
        b"0000000058 00000 n \n"
        b"0000000115 00000 n \n"
        b"0000000244 00000 n \n"
        b"0000000416 00000 n \n"
        b"trailer <</Size 6 /Root 1 0 R>>\n"
        b"startxref\n"
        b"485\n"
        b"%%EOF\n"
    )
    resp = client.post(
        "/api/v1/land/records/upload",
        files={"file": ("sample.pdf", io.BytesIO(raw_pdf_content), "application/pdf")},
    )
    assert resp.status_code == 200
    summary = resp.json()["summary"]
    assert summary["survey_number"] == "182"
    assert summary["recorded_extent_ha"] == 3.2
    assert summary["class_geoagri"] == "AGRICULTURAL"

    # Disallowed extension/type rejected
    bad_type = client.post(
        "/api/v1/land/records/upload",
        files={"file": ("malware.exe", io.BytesIO(b"MZ"), "application/octet-stream")},
    )
    assert bad_type.status_code in (400, 415)

    # Oversized (> 15 MB) rejected
    big_bytes = b"a" * (15 * 1024 * 1024 + 1)
    too_big = client.post(
        "/api/v1/land/records/upload",
        files={"file": ("big.txt", io.BytesIO(big_bytes), "text/plain")},
    )
    assert too_big.status_code == 413

    # Dockerfile installs tesseract-ocr
    dockerfile = (BACKEND_DIR / "Dockerfile").read_text(encoding="utf-8")
    assert "tesseract-ocr" in dockerfile


# P0-8: No shared default_session bucket and no hard-coded 'Karnataka' state
def test_p0_8_no_shared_default_session_or_hardcoded_state():
    _SESSION_DOCUMENT_STORE.clear()
    _, rec = UserDocumentProvider.parse_document_content(
        "Survey No: 77, Extent: 1.0 ha, Bagayat.",
        filename="test.txt",
        session_id=None,
    )
    assert rec.admin["state"] is None, f"P0-8: State must not be hardcoded, got {rec.admin['state']!r}"
    assert "default_session" not in _SESSION_DOCUMENT_STORE, (
        "P0-8: Uploads must never fall back to a shared 'default_session' bucket."
    )
