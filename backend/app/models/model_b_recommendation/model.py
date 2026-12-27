"""
Model B: Multi-Crop Recommendation Rule Engine (PRD v4.0 P0-1, P0-3).

The legacy Kaggle RandomForest artifact (`crop_recommendation_model.joblib`) and
hand-typed regional multiplier boxes (`compute_bioclimatic_affinity`) have been
removed because:
- Training rainfall (20-299 mm) did not match seasonal app totals (>1000 mm).
- Missing N/P/K nutrients were fabricated (`N = nitrogen_g_kg * 10`, `P = 40`, `K = 40`).
- Hand-typed regional multipliers overlapped (e.g. Rajasthan/Punjab) and were not data-driven.

Until district-level historical crop statistics are ingested (PRD v4.0 Phase 2),
this engine scores crops strictly from observed physical parameters (rainfall,
temperature, pH, season) with a neutral regional prior of 1.0.
"""
from __future__ import annotations

import numpy as np
from app.services.crops.registry import get_crop_registry


def compute_bioclimatic_affinity(
    crop_id: str,
    lat: float,
    lon: float,
    rainfall: float,
    temp: float,
) -> float:
    """Neutral prior (1.0). Hand-typed regional multipliers removed per PRD v4.0 P0-3."""
    return 1.0


# Alias retained for API/caller compatibility until Phase 2 district crop-history feature
compute_regional_agronomic_prior = compute_bioclimatic_affinity


def _valid_float(value) -> float | None:
    if value is None:
        return None
    try:
        f = float(value)
        return None if np.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _range_score(value: float, lo: float, hi: float) -> float:
    if lo <= value <= hi:
        return 1.0
    span = max(1.0, hi - lo)
    dist = (lo - value) if value < lo else (value - hi)
    return float(np.clip(1.0 - (dist / (span * 2.0)), 0.05, 0.85))


class ModelBRecommendation:
    def __init__(self, model_path: str | None = None):
        # PRD v4.0 P0-1: Mismatched legacy RF artifact is intentionally not loaded or served.
        self.model_artifact = None

    def predict(self, feature_vector: dict, season: str = "kharif", force_fallback: bool = False) -> dict:
        """
        Scores registered crops strictly from observed environmental parameters
        (rainfall, temperature, pH, season) with no fabricated NPK values and no
        hand-typed regional multipliers.
        """
        biome_type = feature_vector.get("biome_type")
        is_arable = feature_vector.get("is_arable", 1.0)
        is_water = feature_vector.get("is_water", 0.0)

        registry = get_crop_registry()
        crops = registry.list_crops()

        # Hard guardrail: zero crops for water bodies, polar ice, or alpine rock
        if biome_type in ["OPEN_WATER", "POLAR_ICE_SHEET", "HIGH_ALPINE_GLACIER"] or is_arable == 0.0 or is_water == 1.0:
            return {
                crop.crop_id: {
                    "score": 0.0,
                    "suitability_score": 0.0,
                    "regional_agronomic_prior": 1.0,
                    "confidence": 0.99,
                    "is_fallback": False,
                }
                for crop in crops
            }

        if force_fallback:
            return self._fallback_predict(feature_vector, season)

        try:
            rainfall = _valid_float(feature_vector.get("rainfall_mm"))
            temp = _valid_float(feature_vector.get("temp_mean_c"))
            ph = _valid_float(feature_vector.get("ph"))
            ndvi = _valid_float(feature_vector.get("ndvi_mean"))
            if ndvi is None:
                ndvi = _valid_float(feature_vector.get("ndvi"))

            results = {}
            for crop in crops:
                weighted_sum = 0.0
                weight_total = 0.0
                agronomic_penalty = 1.0

                if rainfall is not None:
                    weighted_sum += 0.40 * _range_score(rainfall, crop.ideal_rainfall_min, crop.ideal_rainfall_max)
                    weight_total += 0.40
                    if rainfall < crop.ideal_rainfall_min * 0.4:
                        agronomic_penalty *= 0.50

                if temp is not None:
                    weighted_sum += 0.30 * _range_score(temp, crop.ideal_temp_min, crop.ideal_temp_max)
                    weight_total += 0.30
                    if temp < (crop.ideal_temp_min - 8.0) or temp > (crop.ideal_temp_max + 12.0):
                        agronomic_penalty = 0.0
                    elif temp < crop.ideal_temp_min or temp > crop.ideal_temp_max:
                        agronomic_penalty *= 0.60

                if ph is not None:
                    weighted_sum += 0.30 * _range_score(ph, crop.ideal_ph_min, crop.ideal_ph_max)
                    weight_total += 0.30
                    if ph < crop.ideal_ph_min or ph > crop.ideal_ph_max:
                        agronomic_penalty *= 0.80

                if crop.season not in ["annual", "perennial", season]:
                    agronomic_penalty *= 0.55

                base_score = (weighted_sum / weight_total) if weight_total > 0 else 0.0
                blended_score = round(float(np.clip(base_score * agronomic_penalty, 0.0, 1.0)), 3)

                if ndvi is not None:
                    suitability_score = round(float(np.clip(blended_score * (0.8 + 0.2 * ndvi), 0.0, 1.0)), 3)
                else:
                    suitability_score = blended_score

                # Honest confidence reflects how many core environmental signals were observed
                # and whether the crop envelope has higher confidence data.
                obs_share = weight_total
                base_conf = 0.65 if crop.data_confidence == "high" else (0.50 if crop.data_confidence == "medium" else 0.30)
                conf = round(float(np.clip(base_conf * max(0.35, obs_share), 0.15, 0.75)), 2)

                results[crop.crop_id] = {
                    "score": blended_score,
                    "suitability_score": suitability_score,
                    "regional_agronomic_prior": 1.0,
                    "confidence": conf,
                    "is_fallback": False,
                }
            return results
        except Exception:
            return self._fallback_predict(feature_vector, season)

    def _fallback_predict(self, feature_vector: dict, season: str) -> dict:
        """Minimal agronomic rule fallback with neutral regional prior (1.0)."""
        registry = get_crop_registry()
        crops = registry.list_crops()
        rainfall = _valid_float(feature_vector.get("rainfall_mm"))

        results = {}
        for crop in crops:
            score = 0.5
            if crop.season in [season, "annual", "perennial"]:
                score += 0.3
            if rainfall is not None and crop.ideal_rainfall_min <= rainfall <= crop.ideal_rainfall_max:
                score += 0.2
            final_score = round(float(np.clip(score, 0.0, 1.0)), 3)
            results[crop.crop_id] = {
                "score": final_score,
                "suitability_score": round(final_score * 0.9, 3),
                "regional_agronomic_prior": 1.0,
                "confidence": 0.30,
                "is_fallback": True,
            }
        return results
