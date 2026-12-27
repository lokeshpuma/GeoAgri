"""
Karnataka Official Data Ingestion Harness (PRD v4.0 §4).

Maintains strict folder separation:
  backend/ml/data/karnataka/raw/       (unchanged downloads)
  backend/ml/data/karnataka/clean/     (validated, canonical units & keys)
  backend/ml/data/karnataka/features/  (model/engine features built from clean)

Every dataset gets a provenance manifest recording:
  source_url, licence, retrieved_at, checksum, row_count

Never fabricates or fills missing government records.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .validate_data import KARNATAKA_DIR, sha256_file

RAW_DIR = KARNATAKA_DIR / "raw"
CLEAN_DIR = KARNATAKA_DIR / "clean"
FEATURES_DIR = KARNATAKA_DIR / "features"


def ensure_dirs() -> None:
    for d in (RAW_DIR, CLEAN_DIR, FEATURES_DIR):
        d.mkdir(parents=True, exist_ok=True)


def write_provenance_manifest(
    dataset_name: str,
    file_path: Path,
    source_url: str,
    licence: str,
    notes: str = "",
) -> dict[str, Any]:
    """Computes SHA-256 + row count and writes `<dataset_name>.manifest.json`."""
    row_count = 0
    if file_path.suffix.lower() == ".csv":
        with open(file_path, "r", encoding="utf-8", newline="") as f:
            row_count = max(0, sum(1 for _ in csv.reader(f)) - 1)
    elif file_path.suffix.lower() == ".json":
        obj = json.loads(file_path.read_text(encoding="utf-8"))
        row_count = len(obj) if isinstance(obj, list) else len(obj.get("crops", []))

    manifest = {
        "dataset": dataset_name,
        "file": file_path.name,
        "source_url": source_url,
        "licence": licence,
        "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "checksum": sha256_file(file_path),
        "row_count": row_count,
        "notes": notes,
    }
    manifest_path = file_path.with_suffix(file_path.suffix + ".manifest.json")
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


def get_pipeline_status() -> dict[str, Any]:
    """Reports honestly which official Karnataka datasets are present vs pending download."""
    ensure_dirs()
    expected = {
        "district_yields": CLEAN_DIR / "district_yields.csv",
        "mandi_prices": CLEAN_DIR / "mandi_prices.csv",
        "msp_notifications": CLEAN_DIR / "msp_notifications.csv",
        "cost_of_cultivation": CLEAN_DIR / "cost_of_cultivation.csv",
        "package_of_practices": CLEAN_DIR / "package_of_practices.json",
    }
    return {
        name: {
            "present": path.exists(),
            "path": str(path.relative_to(KARNATAKA_DIR.parent.parent.parent)),
            "status": "ready" if path.exists() else "pending_external_download",
        }
        for name, path in expected.items()
    }


if __name__ == "__main__":
    ensure_dirs()
    print(json.dumps(get_pipeline_status(), indent=2))
