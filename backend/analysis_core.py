"""Layanan inti analisis & prediksi."""
import asyncio
import logging
from typing import Any, Dict, List, Optional

from database import db
from models import (
    AnalysisRecord, TradingSetup, TakeProfit,
    PredictionRecord, PredictionResult, PredictionScenario, UserSettings,
)
from constants import timeframes_for_mode, tf_labels_for_mode
from providers.market_data import get_candles, get_quote, sosovalue_snapshot
from indicators import compute_all
from ai_service import (
    gemini_generate_setup, gemini_generate_json,
    build_setup_prompt, build_prediction_prompt,
)

logger = logging.getLogger("apexquant.core")


def normalize_setup(raw: dict) -> TradingSetup:
    tps: List[TakeProfit] = []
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
        risk_warning=str(raw.get("risk_warning", "Ini analisis, bukan saran keuangan. Kelola risiko Anda.")),
    )


async def get_user_settings(user_id: str) -> dict:
    doc = await db.user_settings.find_one({"user_id": user_id}, {"_id": 0})
    if not doc:
        s = UserSettings(user_id=user_id).model_dump()
        await db.user_settings.insert_one(dict(s))
        return s
    return doc


async def collect_multi_tf_indicators(market: str, pair: str, mode: str) -> Dict[str, Any]:
    """Ambil candle untuk 3 timeframe sesuai mode lalu hitung indikator masing-masing."""
    pairs = timeframes_for_mode(mode)
    errors: List[str] = []

    async def one(label: str, provider_tf: str):
        try:
            candles = await get_candles(market, pair, provider_tf, 200)
            if not candles:
                errors.append(f"{label}: data kosong")
                return label, None
            return label, compute_all(candles)
        except Exception as e:
            msg = str(e)[:160]
            errors.append(f"{label}: {msg}")
            logger.warning(f"Gagal ambil candle {pair} {provider_tf}: {msg}")
            return label, None

    results = await asyncio.gather(*[one(lbl, tf) for lbl, tf in pairs])
    out = {lbl: ind for lbl, ind in results if ind}
    if not out and errors:
        out["__errors__"] = errors
    return out


async def run_live_analysis(
    user_id: str,
    market: str,
    pair: str,
    mode: str,
    overrides: Optional[Dict[str, Any]] = None,
) -> dict:
    settings = await get_user_settings(user_id)
    o = overrides or {}

    risk_percent = float(o.get("risk_percent") or settings.get("risk_percent", 1.0))
    leverage = int(o.get("leverage") or settings.get("leverage", 10))
    rr_ratio = float(o.get("rr_ratio") or settings.get("rr_ratio", 2.0))
    tp_levels = int(o.get("tp_levels") or settings.get("tp_levels", 3))
    persona = o.get("ai_persona") or settings.get("ai_persona", "Institutional")
    methods = o.get("analysis_methods") or settings.get("analysis_methods") or ["SMC", "PriceAction"]

    indicators_by_tf = await collect_multi_tf_indicators(market, pair, mode)
    if "__errors__" in indicators_by_tf or not indicators_by_tf:
        detail = "; ".join(indicators_by_tf.get("__errors__", [])) if indicators_by_tf else ""
        raise RuntimeError(f"Data market untuk {pair} tidak tersedia saat ini. {detail}".strip())

    try:
        quote = await get_quote(market, pair)
    except Exception as e:
        logger.warning(f"Quote gagal {pair}: {str(e)[:120]}")
        quote = None

    onchain = None
    if market == "crypto" and pair.upper().startswith(("BTC", "ETH")):
        onchain = await sosovalue_snapshot(pair[:3].lower())

    labels = tf_labels_for_mode(mode)
    prompt = build_setup_prompt(
        market=market, pair=pair, mode=mode, persona=persona, methods=methods,
        rr_ratio=rr_ratio, tp_levels=tp_levels, risk_percent=risk_percent, leverage=leverage,
        timeframe_labels=[l for l in labels if l in indicators_by_tf] or labels,
        indicators_by_tf=indicators_by_tf, quote=quote, onchain=onchain,
    )
    raw, meta = await gemini_generate_setup(prompt)
    setup = normalize_setup(raw)

    record = AnalysisRecord(
        user_id=user_id, market=market, pair=pair, mode=mode, source="live", setup=setup,
        inputs={
            "timeframes": labels,
            "ai_provider": meta.get("provider"),
            "ai_model": meta.get("model"),
            "indicators_by_tf": indicators_by_tf,
            "quote": quote,
            "risk_percent": risk_percent,
            "leverage": leverage,
            "rr_ratio": rr_ratio,
            "ai_persona": persona,
            "analysis_methods": methods,
        },
    )
    doc = record.model_dump()
    await db.analyses.insert_one(dict(doc))
    doc.pop("_id", None)

    return doc


async def run_upload_analysis(
    user_id: str,
    market: str,
    pair: str,
    mode: str,
    images_b64: List[str],
    timeframes: Optional[List[str]] = None,
    overrides: Optional[Dict[str, Any]] = None,
) -> dict:
    """Analisis dari screenshot chart yang diunggah user."""
    from storage import upload_chart_b64

    settings = await get_user_settings(user_id)
    o = overrides or {}
    risk_percent = float(o.get("risk_percent") or settings.get("risk_percent", 1.0))
    leverage = int(o.get("leverage") or settings.get("leverage", 10))
    rr_ratio = float(o.get("rr_ratio") or settings.get("rr_ratio", 2.0))
    tp_levels = int(o.get("tp_levels") or settings.get("tp_levels", 3))
    persona = o.get("ai_persona") or settings.get("ai_persona", "Institutional")
    methods = o.get("analysis_methods") or settings.get("analysis_methods") or ["SMC", "PriceAction"]
    labels = timeframes or tf_labels_for_mode(mode)

    prompt = build_setup_prompt(
        market=market, pair=pair, mode=mode, persona=persona, methods=methods,
        rr_ratio=rr_ratio, tp_levels=tp_levels, risk_percent=risk_percent, leverage=leverage,
        timeframe_labels=labels, upload_note=True,
    )
    raw, meta = await gemini_generate_setup(prompt, images_b64=images_b64)
    setup = normalize_setup(raw)

    chart_paths: List[str] = []
    for b64 in images_b64:
        try:
            p = await asyncio.to_thread(upload_chart_b64, user_id, b64, "png")
            if p:
                chart_paths.append(p)
        except Exception as e:
            logger.warning(f"Simpan chart gagal: {str(e)[:120]}")

    record = AnalysisRecord(
        user_id=user_id, market=market, pair=pair, mode=mode, source="upload",
        setup=setup, chart_paths=chart_paths,
        inputs={
            "timeframes": labels,
            "ai_provider": meta.get("provider"),
            "ai_model": meta.get("model"),
            "risk_percent": risk_percent,
            "leverage": leverage,
            "rr_ratio": rr_ratio,
            "ai_persona": persona,
            "analysis_methods": methods,
        },
    )
    doc = record.model_dump()
    await db.analyses.insert_one(dict(doc))
    doc.pop("_id", None)

    return doc


async def run_prediction(user_id: str, question: str, category: str = "macro") -> dict:
    prompt = build_prediction_prompt(question, category)
    raw, _meta = await gemini_generate_json(prompt)
    scenarios = []
    for s in raw.get("scenarios", []):
        scenarios.append(PredictionScenario(
            name=s.get("name", "Skenario"),
            probability=int(s.get("probability", 33)),
            description=s.get("description", ""),
        ))
    result = PredictionResult(
        summary=raw.get("summary", ""),
        market_impact=raw.get("market_impact", ""),
        sentiment=raw.get("sentiment", "NEUTRAL"),
        relevant_assets=raw.get("relevant_assets", []),
        confidence=int(raw.get("confidence", 50)),
        scenarios=scenarios,
        risk_disclaimer=raw.get("risk_disclaimer", "Opini analitis, bukan saran keuangan."),
    )
    record = PredictionRecord(user_id=user_id, question=question, category=category, result=result)
    doc = record.model_dump()
    await db.predictions.insert_one(dict(doc))
    doc.pop("_id", None)
    return doc
