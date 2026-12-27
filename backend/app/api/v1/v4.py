"""
PRD v4.0 §9 API Endpoints:
- CRUD /api/v1/plots
- POST /api/v1/reports
- GET  /api/v1/reports/{report_id}/explain
- POST /api/v1/what-if
- POST /api/v1/feedback
- DELETE /api/v1/me/data
"""
from __future__ import annotations

from typing import Any, Literal, Optional
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.core.security import verify_supabase_user
from app.services.db.supabase_client import get_supabase_client
from app.services.explain.explainer import build_crop_explanation
from app.services.fusion.engine import load_fusion_weights, run_decision_fusion
from app.services.crops.registry import get_crop_registry
from app.models.model_b_recommendation.model import ModelBRecommendation

router = APIRouter()


class PlotCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    polygon: list[list[float]]
    area_ha: Optional[float] = None
    district: Optional[str] = None


class ReportCreateRequest(BaseModel):
    plot_id: Optional[str] = None
    inputs: dict[str, Any]
    result: dict[str, Any]
    sources: list[dict[str, Any]] = Field(default_factory=list)
    engine_version: str = "4.0.0"


class WhatIfRequest(BaseModel):
    environment: dict[str, Any] = Field(default_factory=dict)
    season: Literal["kharif", "rabi", "zaid", "annual", "perennial"] = "kharif"
    irrigation_preference: Optional[Literal["rainfed", "supplemental", "full"]] = None
    goal: Optional[Literal["balanced", "highest_profit", "lowest_risk", "least_water", "soil_health"]] = "balanced"
    limit: int = Field(default=5, ge=1, le=20)


class FeedbackRequest(BaseModel):
    report_id: Optional[str] = None
    kind: Literal["wrong_result", "bad_answer", "missing_data", "bug", "other"] = "wrong_result"
    message: str = Field(..., min_length=3, max_length=2000)
    context: dict[str, Any] = Field(default_factory=dict)


def _require_user(user: Optional[dict]) -> str:
    if not user or not user.get("id"):
        raise HTTPException(status_code=401, detail="Authentication required.")
    return str(user["id"])


@router.get("/plots")
async def list_plots(user: Optional[dict] = Depends(verify_supabase_user)):
    uid = _require_user(user)
    sb = get_supabase_client()
    if not sb.configured:
        raise HTTPException(status_code=503, detail="Database persistence is not configured.")
    return {"plots": await sb.list_for_user("plots", uid)}


@router.post("/plots", status_code=201)
async def create_plot(req: PlotCreateRequest, user: Optional[dict] = Depends(verify_supabase_user)):
    from app.services.geo.geometry_validator import validate_polygon_geometry
    ok, err = validate_polygon_geometry(req.polygon)
    if not ok:
        raise HTTPException(status_code=422, detail=err)
    uid = _require_user(user)
    sb = get_supabase_client()
    if not sb.configured:
        raise HTTPException(status_code=503, detail="Database persistence is not configured.")
    ring = req.polygon if req.polygon[0] == req.polygon[-1] else req.polygon + [req.polygon[0]]
    wkt = "POLYGON((" + ", ".join(f"{pt[0]} {pt[1]}" for pt in ring) + "))"
    row = await sb.insert("plots", {
        "user_id": uid,
        "name": req.name,
        "geom": wkt,
        "area_ha": req.area_ha,
        "district": req.district,
    })
    return row


@router.delete("/plots/{plot_id}")
async def delete_plot(plot_id: str, user: Optional[dict] = Depends(verify_supabase_user)):
    uid = _require_user(user)
    sb = get_supabase_client()
    if not sb.configured:
        raise HTTPException(status_code=503, detail="Database persistence is not configured.")
    deleted = await sb.delete_for_user("plots", uid, row_id=plot_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Plot not found.")
    return {"deleted": True, "id": plot_id}


@router.post("/reports", status_code=201)
async def save_report(req: ReportCreateRequest, user: Optional[dict] = Depends(verify_supabase_user)):
    uid = _require_user(user)
    sb = get_supabase_client()
    if not sb.configured:
        raise HTTPException(status_code=503, detail="Database persistence is not configured.")
    row = await sb.insert("reports", {
        "user_id": uid,
        "plot_id": req.plot_id,
        "inputs": req.inputs,
        "result": req.result,
        "sources": req.sources,
        "engine_version": req.engine_version,
    })
    return row


@router.get("/reports/{report_id}/explain")
async def explain_report(report_id: str, user: Optional[dict] = Depends(verify_supabase_user)):
    uid = _require_user(user)
    sb = get_supabase_client()
    if not sb.configured:
        raise HTTPException(status_code=503, detail="Database persistence is not configured.")
    reports = await sb.list_for_user("reports", uid, limit=100)
    match = next((r for r in reports if str(r.get("id")) == report_id), None)
    if not match:
        raise HTTPException(status_code=404, detail="Report not found.")
    result = match.get("result") or {}
    env = result.get("environment") or {}
    reg = get_crop_registry()
    explanations = [
        build_crop_explanation(crop, rank=i + 1, environment=env, crop_profile=reg.get_crop(crop.get("crop_id", "")))
        for i, crop in enumerate((result.get("recommended_crops") or [])[:5])
    ]
    return {"report_id": report_id, "explanations": explanations}


@router.post("/what-if")
async def run_what_if(req: WhatIfRequest):
    """Re-ranks crops deterministically for a changed water/season/goal scenario."""
    mod_b = ModelBRecommendation().predict(req.environment, season=req.season)
    weights = load_fusion_weights(goal=req.goal)
    recs = run_decision_fusion(
        {"model_a": {"score": 0.75, "grade": "Moderate"}, "model_b": mod_b, "model_c": {}, "model_d": {}, "model_e": {}},
        irrigation_preference=req.irrigation_preference,
        limit=req.limit,
        goal=req.goal,
    )
    reg = get_crop_registry()
    explanations = [
        build_crop_explanation(c, rank=i + 1, environment=req.environment, crop_profile=reg.get_crop(c["crop_id"]))
        for i, c in enumerate(recs)
    ]
    return {
        "season": req.season,
        "goal": req.goal,
        "weights_used": weights,
        "recommendations": recs,
        "explanations": explanations,
    }


@router.post("/feedback", status_code=201)
async def submit_feedback(req: FeedbackRequest, user: Optional[dict] = Depends(verify_supabase_user)):
    """Logs 'This is wrong' reports and chat ratings (uses Supabase when configured)."""
    sb = get_supabase_client()
    uid = user.get("id") if user else None
    if not sb.configured:
        return {
            "status": "queued_local",
            "persisted": False,
            "reason": "SUPABASE_UNCONFIGURED",
            "kind": req.kind,
        }
    row = await sb.insert("issue_log", {
        "user_id": uid,
        "report_id": req.report_id,
        "kind": req.kind,
        "message": req.message,
        "context": req.context,
    })
    return {"status": "saved", "persisted": True, "id": row.get("id")}


@router.delete("/me/data")
async def delete_my_data(user: Optional[dict] = Depends(verify_supabase_user)):
    """PRD v4.0 §8 'Delete my data' endpoint."""
    uid = _require_user(user)
    sb = get_supabase_client()
    if not sb.configured:
        raise HTTPException(status_code=503, detail="Database persistence is not configured.")
    deleted = {}
    for table in ("chat_messages", "reports", "plots", "issue_log"):
        deleted[table] = await sb.delete_for_user(table, uid)
    return {"status": "deleted", "counts": deleted}
