"""Route analisis - Upload chart & Live data (multi-timeframe, eksekusi asinkron via job)."""
import uuid
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from auth import get_current_user
from database import db
from models import UploadRequest, LiveRequest, TradeStatusUpdate, now_iso
from constants import tf_labels_for_mode
from analysis_core import run_live_analysis, run_upload_analysis
from ai_service import build_loss_postmortem_prompt, gemini_generate_json, ai_health

logger = logging.getLogger("apexquant.analyses")
router = APIRouter(prefix="/api/analyses", tags=["analyses"])

JOB_TTL_MINUTES = 30


@router.get("/timeframes")
async def mode_timeframes(user=Depends(get_current_user)):
    """Mapping mode -> timeframe yang dipakai analisis."""
    return {m: tf_labels_for_mode(m) for m in ("Scalping", "Intraday", "Swing")}


@router.get("/ai-health")
async def ai_health_check(user=Depends(get_current_user)):
    """Diagnostik mesin AI (Gemini utama + DeepSeek cadangan)."""
    return await ai_health()


async def _create_job(user_id: str, kind: str, meta: dict) -> str:
    job_id = f"job_{uuid.uuid4().hex[:16]}"
    await db.analysis_jobs.insert_one({
        "job_id": job_id,
        "user_id": user_id,
        "kind": kind,
        "status": "queued",
        "meta": meta,
        "analysis_id": None,
        "error": None,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    return job_id


async def _finish_job(job_id: str, **fields) -> None:
    fields["updated_at"] = now_iso()
    await db.analysis_jobs.update_one({"job_id": job_id}, {"$set": fields})


async def _job_live(job_id: str, user_id: str, payload: LiveRequest) -> None:
    await _finish_job(job_id, status="running")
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
            user_id=user_id,
            market=payload.market,
            pair=payload.pair,
            mode=payload.mode,
            overrides={k: v for k, v in overrides.items() if v is not None},
        )
        await _finish_job(job_id, status="done", analysis_id=doc["analysis_id"])
    except Exception as e:
        logger.warning(f"Job live gagal {job_id}: {e}")
        await _finish_job(job_id, status="error", error=str(e)[:400])


async def _job_upload(job_id: str, user_id: str, payload: UploadRequest) -> None:
    await _finish_job(job_id, status="running")
    labels = payload.timeframes or tf_labels_for_mode(payload.mode)
    try:
        doc = await run_upload_analysis(
            user_id=user_id,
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
        await _finish_job(job_id, status="done", analysis_id=doc["analysis_id"])
    except Exception as e:
        logger.warning(f"Job upload gagal {job_id}: {e}")
        await _finish_job(job_id, status="error", error=str(e)[:400])


@router.post("/live")
async def analyze_live(payload: LiveRequest, background: BackgroundTasks, user=Depends(get_current_user)):
    """Mulai analisis data live. Balas job_id agar tidak kena timeout proxy."""
    job_id = await _create_job(user["user_id"], "live", {
        "market": payload.market, "pair": payload.pair, "mode": payload.mode,
        "timeframes": tf_labels_for_mode(payload.mode),
    })
    background.add_task(_job_live, job_id, user["user_id"], payload)
    return {"job_id": job_id, "status": "queued", "timeframes": tf_labels_for_mode(payload.mode)}


@router.post("/upload")
async def analyze_upload(payload: UploadRequest, background: BackgroundTasks, user=Depends(get_current_user)):
    """Mulai analisis screenshot chart. Balas job_id."""
    if not payload.images_b64 or len(payload.images_b64) > 3:
        raise HTTPException(400, "Unggah 1-3 screenshot chart (base64)")
    job_id = await _create_job(user["user_id"], "upload", {
        "market": payload.market, "pair": payload.pair, "mode": payload.mode,
        "images": len(payload.images_b64),
        "timeframes": payload.timeframes or tf_labels_for_mode(payload.mode),
    })
    background.add_task(_job_upload, job_id, user["user_id"], payload)
    return {"job_id": job_id, "status": "queued"}


@router.get("/job/{job_id}")
async def get_job(job_id: str, user=Depends(get_current_user)):
    doc = await db.analysis_jobs.find_one({"job_id": job_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Job tidak ditemukan")
    # jaga-jaga job menggantung (proses backend restart di tengah jalan)
    if doc["status"] in ("queued", "running"):
        try:
            age = (datetime.now(timezone.utc) - datetime.fromisoformat(doc["updated_at"])).total_seconds()
        except Exception:
            age = 0
        if age > JOB_TTL_MINUTES * 60:
            await _finish_job(job_id, status="error", error="Job kadaluarsa, silakan coba lagi")
            doc["status"] = "error"
            doc["error"] = "Job kadaluarsa, silakan coba lagi"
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
    prompt = build_loss_postmortem_prompt(doc.get("setup", {}), doc.get("notes", "") or "")
    try:
        pm, _meta = await gemini_generate_json(prompt)
    except Exception as e:
        raise HTTPException(502, f"Post-mortem AI gagal: {str(e)[:200]}")
    pm_text = json.dumps(pm, indent=2, ensure_ascii=False)
    await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {"loss_postmortem": pm_text}})
    doc["loss_postmortem"] = pm_text
    return doc
