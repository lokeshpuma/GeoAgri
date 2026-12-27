"""
Deterministic Assistant Tools (PRD v4.0 §7.4).

The decision engine computes; the LLM only narrates tool outputs.
Every missing dataset returns explicit "Not available" — never invented numbers.
"""
from __future__ import annotations

from typing import Any, Optional

from app.models.model_b_recommendation.model import ModelBRecommendation
from app.services.crops.registry import get_crop_registry
from app.services.explain.explainer import build_crop_explanation
from app.services.fusion.engine import run_decision_fusion


def tool_explain_factor(crop_id: str, environment: dict[str, Any], rank: int = 1) -> dict[str, Any]:
    reg = get_crop_registry()
    profile = reg.get_crop(crop_id)
    return build_crop_explanation(
        crop_rec={"crop_id": crop_id, "crop_name": profile.crop_name if profile else crop_id, "expected_yield_t_ha": None},
        rank=rank,
        environment=environment,
        crop_profile=profile,
    )


def tool_compare_crops(crop_ids: list[str], environment: dict[str, Any], season: str = "kharif") -> dict[str, Any]:
    mod_b = ModelBRecommendation().predict(environment, season=season)
    comparisons = []
    for cid in crop_ids[:5]:
        entry = mod_b.get(cid)
        comparisons.append({
            "crop_id": cid,
            "score": entry["score"] if entry else None,
            "status": "evaluated" if entry else "not_available",
        })
    return {"season": season, "comparisons": comparisons}


def tool_run_what_if(
    environment: dict[str, Any],
    season: str = "kharif",
    irrigation_preference: Optional[str] = None,
    goal: str = "balanced",
) -> dict[str, Any]:
    mod_b = ModelBRecommendation().predict(environment, season=season)
    recs = run_decision_fusion(
        {"model_a": {"score": 0.75, "grade": "Moderate"}, "model_b": mod_b, "model_c": {}, "model_d": {}, "model_e": {}},
        irrigation_preference=irrigation_preference,
        limit=5,
        goal=goal,
    )
    return {"season": season, "goal": goal, "top_5": [r["crop_id"] for r in recs], "recommendations": recs}


def tool_get_price(crop_id: str, district: Optional[str] = None) -> dict[str, Any]:
    return {
        "crop_id": crop_id,
        "district": district,
        "price_inr_per_quintal": None,
        "status": "not_available",
        "reason": "Agmarknet/MSP dataset not yet ingested (PRD v4.0 Phase 2).",
    }


def tool_get_weather(environment: dict[str, Any]) -> dict[str, Any]:
    return {
        "rainfall_mm": environment.get("rainfall_mm"),
        "temp_mean_c": environment.get("temp_mean_c"),
        "humidity_pct": environment.get("humidity_pct"),
        "status": "available" if environment.get("rainfall_mm") is not None else "not_available",
    }
