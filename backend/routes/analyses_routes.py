"""Route analisis - Upload chart & Live data (multi-timeframe sesuai mode)."""
from fastapi import APIRouter, Depends, HTTPException
import json

from auth import get_current_user
from database import db
from models import UploadRequest, LiveRequest, TradeStatusUpdate
from constants import tf_labels_for_mode
from analysis_core import run_live_analysis, run_upload_analysis
from ai_service import build_loss_postmortem_prompt, gemini_generate_json

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


@router.get("/timeframes")
async def mode_timeframes(user=Depends(get_current_user)):
    """Mapping mode -> timeframe yang dipakai analisis."""
    return {m: tf_labels_for_mode(m) for m in ("Scalping", "Intraday", "Swing")}


@router.post("/upload")
async def analyze_upload(payload: UploadRequest, user=Depends(get_current_user)):
    if not payload.images_b64 or len(payload.images_b64) > 3:
        raise HTTPException(400, "Unggah 1-3 screenshot chart (base64)")

    labels = payload.timeframes or tf_labels_for_mode(payload.mode)
    try:
        doc = await run_upload_analysis(
            user_id=user["user_id"],
            market=payload.market,
            pair=payload.pair,
            mode=payload.mode,
            images_b64=payload.images_b64,
            timeframes=labels,
            overrides={
                "risk_percent": payload.risk_percent,
                "leverage": payload.leverage,
                "rr_ratio": payload.rr_ratio,
                "tp_levels": payload.tp_levels,
                "ai_persona": payload.ai_persona,
                "analysis_methods": payload.analysis_methods,
            },
        )
    except Exception as e:
        raise HTTPException(502, f"Analisis AI gagal: {str(e)[:200]}")
    return doc


@router.post("/live")
async def analyze_live(payload: LiveRequest, user=Depends(get_current_user)):
    overrides = {
        "risk_percent": payload.risk_percent,
        "leverage": payload.leverage,
        "rr_ratio": payload.rr_ratio,
        "tp_levels": payload.tp_levels,
        "ai_persona": payload.ai_persona,
        "analysis_methods": payload.analysis_methods,
    }
    try:
        doc = await run_live_analysis(
            user_id=user["user_id"],
            market=payload.market,
            pair=payload.pair,
            mode=payload.mode,
            overrides={k: v for k, v in overrides.items() if v is not None},
        )
    except RuntimeError as e:
        raise HTTPException(502, str(e)[:200])
    except Exception as e:
        raise HTTPException(502, f"Analisis gagal: {str(e)[:200]}")
    return doc


@router.get("/{analysis_id}")
async def get_analysis(analysis_id: str, user=Depends(get_current_user)):
    doc = await db.analyses.find_one({"analysis_id": analysis_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Analisis tidak ditemukan")
    return doc


@router.patch("/{analysis_id}/status")
async def update_status(analysis_id: str, payload: TradeStatusUpdate, user=Depends(get_current_user)):
    updates = {"trade_status": payload.status}
    if payload.notes is not None:
        updates["notes"] = payload.notes
    r = await db.analyses.update_one(
        {"analysis_id": analysis_id, "user_id": user["user_id"]},
        {"$set": updates},
    )
    if r.matched_count == 0:
        raise HTTPException(404, "Analisis tidak ditemukan")
    doc = await db.analyses.find_one({"analysis_id": analysis_id}, {"_id": 0})
    return doc


@router.post("/{analysis_id}/evaluate-loss")
async def evaluate_loss(analysis_id: str, user=Depends(get_current_user)):
    doc = await db.analyses.find_one({"analysis_id": analysis_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Analisis tidak ditemukan")
    prompt = build_loss_postmortem_prompt(doc.get("setup", {}), doc.get("notes", ""))
    try:
        pm = await gemini_generate_json(prompt, fast=True)
    except Exception as e:
        raise HTTPException(502, f"Post-mortem AI gagal: {str(e)[:200]}")
    pm_text = json.dumps(pm, indent=2, ensure_ascii=False)
    await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {"loss_postmortem": pm_text}})
    doc["loss_postmortem"] = pm_text
    return doc
