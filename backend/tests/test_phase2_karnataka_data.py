"""PRD v4.0 Phase 2 tests: Karnataka crop_master, strict validator, and provenance manifests."""
import csv
import json
from pathlib import Path
import pytest

import sys
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ml.data.pipeline.validate_data import (
    load_crop_master,
    validate_yield_csv,
    validate_price_csv,
    validate_provenance,
    sha256_file,
)
from ml.data.pipeline.ingest_karnataka import write_provenance_manifest, get_pipeline_status


def test_crop_master_valid_and_complete():
    master = load_crop_master()
    assert len(master["crops"]) == 25
    assert len(master["karnataka_districts"]) == 31
    assert master["units"]["yield"] == "t/ha"
    assert master["units"]["price"] == "INR/quintal"
    for crop in master["crops"]:
        assert crop["kannada_name"]
        assert crop["scientific_name"]
        assert crop["data_status"] == "climate_match_only"


def test_validator_rejects_bad_yield_district_unit_and_duplicates(tmp_path: Path):
    master = load_crop_master()
    bad_csv = tmp_path / "bad_yields.csv"
    with open(bad_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["district", "crop_id", "season", "year", "yield_t_ha", "unit"])
        w.writerow(["FakeDistrict", "finger_millet", "kharif", "2024", "1.8", "t/ha"])
        w.writerow(["Hassan", "chickpea", "rabi", "2024", "12.8", "t/ha"])  # implausible!
        w.writerow(["Hassan", "rice", "kharif", "2024", "3.2", "kg/ha"])  # wrong unit!
        w.writerow(["Mysuru", "maize", "kharif", "2024", "4.0", "t/ha"])
        w.writerow(["Mysuru", "maize", "kharif", "2024", "4.1", "t/ha"])  # duplicate key!
    errors = validate_yield_csv(bad_csv, master)
    assert any("unknown Karnataka district" in e for e in errors)
    assert any("outside bounds" in e for e in errors)
    assert any("invalid unit" in e for e in errors)
    assert any("duplicate key" in e for e in errors)


def test_validator_accepts_valid_price_and_checks_provenance(tmp_path: Path):
    master = load_crop_master()
    p_csv = tmp_path / "prices.csv"
    with open(p_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["district", "crop_id", "date", "modal_price", "unit"])
        w.writerow(["Hassan", "finger_millet", "2025-11-01", "3850", "INR/quintal"])
    assert validate_price_csv(p_csv, master) == []

    manifest = write_provenance_manifest(
        "test_prices", p_csv, "https://data.gov.in/example", "GODL-India"
    )
    assert validate_provenance(manifest, p_csv) == []
    assert manifest["row_count"] == 1
    assert manifest["checksum"] == sha256_file(p_csv)

    # Tampering invalidates checksum
    p_csv.write_text(p_csv.read_text() + "tampered\n", encoding="utf-8")
    assert any("Checksum mismatch" in e for e in validate_provenance(manifest, p_csv))


def test_pipeline_status_reports_honest_pending_state():
    status = get_pipeline_status()
    assert "district_yields" in status
    assert "mandi_prices" in status
    assert status["district_yields"]["status"] in ("ready", "pending_external_download")
