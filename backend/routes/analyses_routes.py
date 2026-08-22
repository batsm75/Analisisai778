"""Analysis routes - Upload chart & Live data setup generation."""
from fastapi import APIRouter, Depends, HTTPException
from typing import Optional
import json

from auth import get_current_user
from database import db
from models import (
    UploadRequest, LiveRequest, AnalysisRecord, TradingSetup, TakeProfit,
    TradeStatusUpdate, now_iso,
)
from providers.market_data import get_candles, get_quote, sosovalue_snapshot
from indicators import compute_all
from ai_service import (
    gemini_generate_setup, deepseek_verify,
    build_setup_prompt, build_loss_postmortem_prompt, gemini_generate_json,
)
from storage import upload_chart_b64

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _normalize_setup(raw: dict) -> TradingSetup:
    # Ensure take_profits are TakeProfit objects
    tps = []
    for i, tp in enumerate(raw.get("take_profits", []), 1):
        if isinstance(tp, dict):
            tps.append(TakeProfit(
                level=tp.get("level", i),
                price=float(tp.get("price", 0)),
                percent_close=tp.get("percent_close"),
            ))
        elif isinstance(tp, (int, float)):
            tps.append(TakeProfit(level=i, price=float(tp)))
    ez = raw.get("entry_zone") or [0, 0]
    if isinstance(ez, (int, float)):
        ez = [float(ez), float(ez)]
    return TradingSetup(
        bias=raw.get("bias", "NEUTRAL"),
        entry_zone=[float(ez[0]), float(ez[-1])],
        stop_loss=float(raw.get("stop_loss", 0)),
        take_profits=tps or [TakeProfit(level=1, price=0)],
        risk_reward=float(raw.get("risk_reward", 0)),
        confidence=int(raw.get("confidence", 50)),
        market_structure=str(raw.get("market_structure", "")),
        technical_reasoning=str(raw.get("technical_reasoning", "")),
        fundamental_context=str(raw.get("fundamental_context", "")),
        invalidation=str(raw.get("invalidation", "")),
        risk_warning=str(raw.get("risk_warning", "This is analysis, not financial advice. Trade responsibly.")),
    )


@router.post("/upload")
async def analyze_upload(payload: UploadRequest, user=Depends(get_current_user)):
    if not payload.images_b64 or len(payload.images_b64) > 3:
        raise HTTPException(400, "Provide 1-3 chart screenshots (base64)")

    prompt = build_setup_prompt(
        market=payload.market,
        pair=payload.pair,
        mode=payload.mode,
        persona=payload.ai_persona,
        methods=payload.analysis_methods,
        rr_ratio=payload.rr_ratio,
        tp_levels=payload.tp_levels,
        risk_percent=payload.risk_percent,
        leverage=payload.leverage,
        upload_note=True,
    )
    try:
        raw = await gemini_generate_setup(prompt, images_b64=payload.images_b64)
    except Exception as e:
        raise HTTPException(502, f"AI generation failed: {str(e)[:200]}")

    setup = _normalize_setup(raw)
    ctx = f"Market={payload.market} Pair={payload.pair} Mode={payload.mode} RR={payload.rr_ratio}"
    verify = await deepseek_verify(raw, ctx)
    setup.verification_notes = verify.get("notes")

    # Persist chart screenshots to Object Storage (best-effort)
    chart_paths: list[str] = []
    for b64 in payload.images_b64:
        p = upload_chart_b64(user["user_id"], b64, ext="png")
        if p:
            chart_paths.append(p)

    record = AnalysisRecord(
        user_id=user["user_id"],
        market=payload.market,
        pair=payload.pair,
        mode=payload.mode,
        source="upload",
        setup=setup,
        chart_paths=chart_paths,
        inputs={
            "timeframes": payload.timeframes,
            "risk_percent": payload.risk_percent,
            "leverage": payload.leverage,
            "rr_ratio": payload.rr_ratio,
            "ai_persona": payload.ai_persona,
            "analysis_methods": payload.analysis_methods,
        },
    )
    doc = record.model_dump()
    await db.analyses.insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.post("/live")
async def analyze_live(payload: LiveRequest, user=Depends(get_current_user)):
    try:
        candles = await get_candles(payload.market, payload.pair, payload.timeframe, 200)
        quote = await get_quote(payload.market, payload.pair)
    except Exception as e:
        raise HTTPException(502, f"Failed to fetch market data: {str(e)[:200]}")

    if not candles:
        raise HTTPException(502, "No candle data available")

    indicators = compute_all(candles)
    onchain = None
    if payload.market == "crypto" and payload.pair.upper().startswith(("BTC", "ETH")):
        onchain = await sosovalue_snapshot(payload.pair[:3].lower())

    prompt = build_setup_prompt(
        market=payload.market,
        pair=payload.pair,
        mode=payload.mode,
        persona=payload.ai_persona,
        methods=payload.analysis_methods,
        rr_ratio=payload.rr_ratio,
        tp_levels=payload.tp_levels,
        risk_percent=payload.risk_percent,
        leverage=payload.leverage,
        indicators=indicators,
        quote=quote,
        onchain=onchain,
    )
    try:
        raw = await gemini_generate_setup(prompt)
    except Exception as e:
        raise HTTPException(502, f"AI generation failed: {str(e)[:200]}")

    setup = _normalize_setup(raw)
    ctx = f"Live indicators={json.dumps(indicators)[:500]}"
    verify = await deepseek_verify(raw, ctx)
    setup.verification_notes = verify.get("notes")

    record = AnalysisRecord(
        user_id=user["user_id"],
        market=payload.market,
        pair=payload.pair,
        mode=payload.mode,
        source="live",
        setup=setup,
        inputs={
            "timeframe": payload.timeframe,
            "indicators": indicators,
            "quote": quote,
            "risk_percent": payload.risk_percent,
            "leverage": payload.leverage,
            "rr_ratio": payload.rr_ratio,
            "ai_persona": payload.ai_persona,
            "analysis_methods": payload.analysis_methods,
        },
    )
    doc = record.model_dump()
    await db.analyses.insert_one(doc)
    doc.pop("_id", None)
    return doc


@router.get("/{analysis_id}")
async def get_analysis(analysis_id: str, user=Depends(get_current_user)):
    doc = await db.analyses.find_one({"analysis_id": analysis_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Analysis not found")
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
        raise HTTPException(404, "Analysis not found")
    doc = await db.analyses.find_one({"analysis_id": analysis_id}, {"_id": 0})
    return doc


@router.post("/{analysis_id}/evaluate-loss")
async def evaluate_loss(analysis_id: str, user=Depends(get_current_user)):
    doc = await db.analyses.find_one({"analysis_id": analysis_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(404, "Analysis not found")
    prompt = build_loss_postmortem_prompt(doc.get("setup", {}), doc.get("notes", ""))
    try:
        pm = await gemini_generate_json(prompt, fast=True)
    except Exception as e:
        raise HTTPException(502, f"AI post-mortem failed: {str(e)[:200]}")
    pm_text = json.dumps(pm, indent=2)
    await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {"loss_postmortem": pm_text}})
    doc["loss_postmortem"] = pm_text
    return doc
