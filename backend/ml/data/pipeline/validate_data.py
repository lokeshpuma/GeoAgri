"""
Strict Karnataka dataset validator (PRD v4.0 §4.2).

Fails loudly (non-zero exit / raises ValueError) on:
- Missing required provenance fields (source_url, licence, retrieved_at, checksum, row_count)
- Unknown crop_id not in crop_master.json
- Unknown Karnataka district
- Yield outside crop agronomic bounds (yield_bounds_t_ha)
- Wrong unit strings (must be t/ha, mm/period, INR/quintal, INR/ha)
- Duplicate composite keys
"""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

KARNATAKA_DIR = Path(__file__).resolve().parents[1] / "karnataka"
CROP_MASTER_PATH = KARNATAKA_DIR / "crop_master.json"
REQUIRED_PROVENANCE_KEYS = ("source_url", "licence", "retrieved_at", "checksum", "row_count")
ALLOWED_UNITS = {
    "yield": "t/ha",
    "rainfall": "mm/period",
    "price": "INR/quintal",
    "cost": "INR/ha",
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def load_crop_master(path: Path = CROP_MASTER_PATH) -> dict[str, Any]:
    data = json.loads(path.read_text(encoding="utf-8"))
    errors = validate_crop_master(data)
    if errors:
        raise ValueError("Invalid crop_master.json: " + "; ".join(errors))
    return data


def validate_crop_master(data: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    units = data.get("units", {})
    for k, expected in ALLOWED_UNITS.items():
        if units.get(k) != expected:
            errors.append(f"Unit mismatch for '{k}': got {units.get(k)!r}, expected {expected!r}")

    crops = data.get("crops", [])
    if len(crops) < 25:
        errors.append(f"Expected at least 25 Karnataka crops, found {len(crops)}")

    seen_ids: set[str] = set()
    for c in crops:
        cid = c.get("crop_id")
        if not cid:
            errors.append("Crop entry missing crop_id")
            continue
        if cid in seen_ids:
            errors.append(f"Duplicate crop_id: {cid}")
        seen_ids.add(cid)
        if not c.get("kannada_name"):
            errors.append(f"Crop {cid} missing kannada_name")
        if not c.get("scientific_name"):
            errors.append(f"Crop {cid} missing scientific_name")
        bounds = c.get("yield_bounds_t_ha")
        if not (isinstance(bounds, list) and len(bounds) == 2 and 0 < bounds[0] < bounds[1]):
            errors.append(f"Crop {cid} has invalid yield_bounds_t_ha: {bounds!r}")

    districts = data.get("karnataka_districts", [])
    if len(districts) != len(set(districts)):
        errors.append("Duplicate entries in karnataka_districts")
    if len(districts) < 30:
        errors.append(f"Expected Karnataka districts list (>=30), found {len(districts)}")

    return errors


def validate_provenance(manifest: dict[str, Any], file_path: Path | None = None) -> list[str]:
    errors: list[str] = []
    for key in REQUIRED_PROVENANCE_KEYS:
        if key not in manifest or manifest[key] in (None, ""):
            errors.append(f"Missing provenance field: {key}")
    if file_path is not None and file_path.exists() and manifest.get("checksum"):
        actual = sha256_file(file_path)
        if manifest["checksum"] != actual:
            errors.append(f"Checksum mismatch for {file_path.name}: expected {manifest['checksum']}, got {actual}")
    return errors


def validate_yield_csv(csv_path: Path, master: dict[str, Any]) -> list[str]:
    """Validates clean district yield CSV: columns district,crop_id,season,year,yield_t_ha,unit."""
    errors: list[str] = []
    crop_map = {c["crop_id"]: c for c in master["crops"]}
    districts = set(master["karnataka_districts"])
    seen_keys: set[tuple[str, str, str, str]] = set()

    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        required_cols = {"district", "crop_id", "season", "year", "yield_t_ha", "unit"}
        missing = required_cols - set(reader.fieldnames or [])
        if missing:
            return [f"Missing required columns: {sorted(missing)}"]

        for idx, row in enumerate(reader, start=2):
            dist = (row["district"] or "").strip()
            cid = (row["crop_id"] or "").strip()
            season = (row["season"] or "").strip().lower()
            year = (row["year"] or "").strip()
            unit = (row["unit"] or "").strip()

            if dist not in districts:
                errors.append(f"Row {idx}: unknown Karnataka district '{dist}'")
            if cid not in crop_map:
                errors.append(f"Row {idx}: unknown crop_id '{cid}'")
                continue
            if unit != "t/ha":
                errors.append(f"Row {idx}: invalid unit '{unit}', expected 't/ha'")

            key = (dist, cid, season, year)
            if key in seen_keys:
                errors.append(f"Row {idx}: duplicate key {key}")
            seen_keys.add(key)

            try:
                y = float(row["yield_t_ha"])
            except (TypeError, ValueError):
                errors.append(f"Row {idx}: non-numeric yield_t_ha '{row['yield_t_ha']}'")
                continue
            lo, hi = crop_map[cid]["yield_bounds_t_ha"]
            if not (lo <= y <= hi):
                errors.append(f"Row {idx}: yield {y} t/ha for {cid} outside bounds [{lo}, {hi}]")

    return errors


def validate_price_csv(csv_path: Path, master: dict[str, Any]) -> list[str]:
    """Validates clean mandi price CSV: columns district,crop_id,date,modal_price,unit."""
    errors: list[str] = []
    crop_ids = {c["crop_id"] for c in master["crops"]}
    districts = set(master["karnataka_districts"])
    seen_keys: set[tuple[str, str, str]] = set()

    with open(csv_path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        required_cols = {"district", "crop_id", "date", "modal_price", "unit"}
        missing = required_cols - set(reader.fieldnames or [])
        if missing:
            return [f"Missing required columns: {sorted(missing)}"]

        for idx, row in enumerate(reader, start=2):
            dist = (row["district"] or "").strip()
            cid = (row["crop_id"] or "").strip()
            dt = (row["date"] or "").strip()
            unit = (row["unit"] or "").strip()
            if dist not in districts:
                errors.append(f"Row {idx}: unknown Karnataka district '{dist}'")
            if cid not in crop_ids:
                errors.append(f"Row {idx}: unknown crop_id '{cid}'")
            if unit != "INR/quintal":
                errors.append(f"Row {idx}: invalid unit '{unit}', expected 'INR/quintal'")
            key = (dist, cid, dt)
            if key in seen_keys:
                errors.append(f"Row {idx}: duplicate key {key}")
            seen_keys.add(key)
            try:
                p = float(row["modal_price"])
                if p <= 0:
                    errors.append(f"Row {idx}: non-positive modal_price {p}")
            except (TypeError, ValueError):
                errors.append(f"Row {idx}: non-numeric modal_price '{row['modal_price']}'")
    return errors


def main() -> int:
    master = load_crop_master()
    all_errors: list[str] = []

    clean_dir = KARNATAKA_DIR / "clean"
    if clean_dir.exists():
        yields_csv = clean_dir / "district_yields.csv"
        if yields_csv.exists():
            all_errors.extend(validate_yield_csv(yields_csv, master))
        prices_csv = clean_dir / "mandi_prices.csv"
        if prices_csv.exists():
            all_errors.extend(validate_price_csv(prices_csv, master))

    if all_errors:
        print("VALIDATION FAILED:", file=sys.stderr)
        for err in all_errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"VALIDATION PASSED: crop_master ({len(master['crops'])} crops, "
        f"{len(master['karnataka_districts'])} Karnataka districts)."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
