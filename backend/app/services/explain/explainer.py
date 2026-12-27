"""
Explainability Payload Builder (PRD v4.0 §7.2).

Produces structured, deterministic factor-by-factor explanations directly from
the decision engine inputs and outputs. The LLM only narrates this payload —
it never invents its own yields, prices, doses, or scores.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def build_crop_explanation(
    crop_rec: dict[str, Any],
    rank: int,
    environment: dict[str, Any] | None = None,
    crop_profile: Any | None = None,
    source_date: str | None = None,
) -> dict[str, Any]:
    """Builds a PRD §7.2 explainability JSON payload for one recommended crop."""
    env = environment or {}
    dt = source_date or datetime.now(timezone.utc).date().isoformat()
    factors: list[dict[str, Any]] = []
    limits: list[str] = []
    what_would_change_it: list[str] = []
    missing_data: list[str] = []

    rain = env.get("rainfall_mm")
    temp = env.get("temp_mean_c")
    ph = env.get("ph")

    if rain is not None and crop_profile is not None:
        lo, hi = crop_profile.ideal_rainfall_min, crop_profile.ideal_rainfall_max
        effect = "positive" if lo <= rain <= hi else "negative"
        contrib = 0.25 if effect == "positive" else -0.15
        factors.append({
            "name": "rainfall_fit",
            "value": rain,
            "unit": "mm/season",
            "need": f"{lo}-{hi}",
            "effect": effect,
            "contribution": contrib,
            "source": "NASA_POWER",
            "date": dt,
        })
        if rain < lo:
            limits.append(f"Seasonal rainfall ({rain} mm) is below optimal range ({lo}-{hi} mm).")
            what_would_change_it.append("Adding supplemental or full irrigation improves suitability for this crop.")
    elif rain is None:
        missing_data.append("rainfall_mm")

    if temp is not None and crop_profile is not None:
        lo, hi = crop_profile.ideal_temp_min, crop_profile.ideal_temp_max
        effect = "positive" if lo <= temp <= hi else "negative"
        contrib = 0.20 if effect == "positive" else -0.12
        factors.append({
            "name": "temperature_fit",
            "value": temp,
            "unit": "C",
            "need": f"{lo}-{hi}",
            "effect": effect,
            "contribution": contrib,
            "source": "NASA_POWER",
            "date": dt,
        })
        if effect == "negative":
            limits.append(f"Mean temperature ({temp}°C) is outside ideal range ({lo}-{hi}°C).")
    elif temp is None:
        missing_data.append("temp_mean_c")

    if ph is not None and crop_profile is not None:
        lo, hi = crop_profile.ideal_ph_min, crop_profile.ideal_ph_max
        effect = "positive" if lo <= ph <= hi else "negative"
        contrib = 0.15 if effect == "positive" else -0.10
        factors.append({
            "name": "soil_ph_fit",
            "value": ph,
            "unit": "pH",
            "need": f"{lo}-{hi}",
            "effect": effect,
            "contribution": contrib,
            "source": "SOIL_OBSERVED_OR_ESTIMATED",
            "date": dt,
        })
        if effect == "negative":
            limits.append(f"Soil pH ({ph}) is outside preferred range ({lo}-{hi}).")
            what_would_change_it.append("Soil amendment (lime or gypsum after lab test) can bring pH into range.")
    elif ph is None:
        missing_data.append("ph")

    for nutrient_key, label in [
        ("phosphorus_ppm", "phosphorus"),
        ("potassium_ppm", "potassium"),
        ("nitrogen_g_kg", "nitrogen"),
        ("organic_carbon_g_kg", "organic_carbon"),
    ]:
        if env.get(nutrient_key) is None:
            missing_data.append(label)

    if crop_rec.get("expected_yield_t_ha") is None:
        missing_data.append("verified_district_yield")

    observed_core = 3 - sum(1 for k in ("rainfall_mm", "temp_mean_c", "ph") if k in missing_data)
    confidence = "high" if observed_core == 3 and not crop_rec.get("yield_note") else ("medium" if observed_core >= 2 else "low")

    return {
        "crop_id": crop_rec.get("crop_id"),
        "crop_name": crop_rec.get("crop_name"),
        "rank": rank,
        "factors": factors,
        "limits": limits,
        "what_would_change_it": what_would_change_it,
        "confidence": confidence,
        "missing_data": sorted(set(missing_data)),
    }
