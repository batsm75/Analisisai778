"""Dashboard / Market Insider routes"""
import asyncio
import time
from fastapi import APIRouter, Depends, Query
from typing import Optional, List, Dict, Any

from auth import get_current_user
from database import db
from models import MarketSignal, now_iso
from providers.market_data import (
    get_candles, get_quote, DEFAULT_CRYPTO_PAIRS, DEFAULT_FX_PAIRS,
)
from indicators import compute_all
from ai_service import gemini_generate_json, build_scan_prompt
from telegram_service import maybe_dispatch_alerts

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])

# Simple in-memory cache to reduce provider hits
_signal_cache: Dict[str, Dict[str, Any]] = {}
CACHE_TTL = 90  # seconds


async def _fetch_pair_snapshot(market: str, pair: str) -> Optional[Dict[str, Any]]:
    try:
        candles = await get_candles(market, pair, "1h", 100)
        if not candles:
            return None
        ind = compute_all(candles)
        return {"pair": pair, "price": ind["price"], "change_pct": ind["change_pct"],
                "rsi14": ind["rsi14"], "ema20": ind["ema20"], "ema50": ind["ema50"],
                "atr14": ind["atr14"], "macd_hist": ind["macd"]["hist"]}
    except Exception:
        return None


@router.get("/signals")
async def get_signals(
    user=Depends(get_current_user),
    market: str = Query("crypto"),
    mode: str = Query("Pulse"),
    limit: int = Query(12),
    pairs: Optional[str] = Query(None),
    min_confidence: int = Query(0),
    signal_type: Optional[str] = Query(None),
    force_refresh: bool = Query(False),
):
    cache_key = f"{market}:{mode}:{pairs or 'default'}"
    now = time.time()
    if not force_refresh and cache_key in _signal_cache:
        entry = _signal_cache[cache_key]
        if now - entry["t"] < CACHE_TTL:
            signals = entry["signals"]
            return _filter_signals(signals, min_confidence, signal_type, limit)

    if pairs:
        pair_list = [p.strip() for p in pairs.split(",") if p.strip()]
    else:
        pair_list = DEFAULT_CRYPTO_PAIRS[:limit] if market == "crypto" else DEFAULT_FX_PAIRS[:limit]

    snapshots = await asyncio.gather(*[_fetch_pair_snapshot(market, p) for p in pair_list])
    snapshots = [s for s in snapshots if s]

    if not snapshots:
        return {"signals": [], "generated_at": now_iso()}

    prompt = build_scan_prompt(market, mode, snapshots)
    try:
        raw = await gemini_generate_json(prompt, fast=True)
        ai_signals = raw.get("signals", [])
    except Exception as e:
        # Fallback: rule-based signals from indicators
        ai_signals = _fallback_signals(snapshots)

    # Merge AI signal with price data
    price_map = {s["pair"]: s for s in snapshots}
    merged = []
    for s in ai_signals:
        p = s.get("pair")
        snap = price_map.get(p)
        if not snap:
            continue
        sig = MarketSignal(
            pair=p,
            market=market,
            signal=s.get("signal", "NEUTRAL"),
            confidence=int(s.get("confidence", 50)),
            price=float(snap["price"]),
            change_24h=float(snap.get("change_pct", 0) or 0),
            reason=s.get("reason", ""),
            momentum=s.get("momentum", "NEUTRAL"),
            institutional_activity=s.get("institutional_activity", "NEUTRAL"),
            mode=mode,
        )
        merged.append(sig.model_dump())

    _signal_cache[cache_key] = {"t": now, "signals": merged}

    # persist a snapshot (background but let's just await, small write)
    if merged:
        await db.market_signals.insert_many([dict(m, cache_key=cache_key) for m in merged])

    # Dispatch Telegram alerts for Titan-mode high-conviction signals
    try:
        settings_doc = await db.user_settings.find_one({"user_id": user["user_id"]}, {"_id": 0})
        if settings_doc and settings_doc.get("telegram_alerts_enabled") and settings_doc.get("telegram_chat_id"):
            await maybe_dispatch_alerts(
                user_id=user["user_id"],
                chat_id=settings_doc.get("telegram_chat_id"),
                enabled=True,
                threshold=int(settings_doc.get("telegram_alert_threshold", 80)),
                favorite_pairs=settings_doc.get("favorite_pairs", []) or [],
                signals=merged,
                mode=mode,
            )
    except Exception:
        pass

    return _filter_signals(merged, min_confidence, signal_type, limit)


def _filter_signals(signals, min_confidence, signal_type, limit):
    out = signals
    if min_confidence:
        out = [s for s in out if s["confidence"] >= min_confidence]
    if signal_type:
        out = [s for s in out if s["signal"] == signal_type]
    out = sorted(out, key=lambda x: x["confidence"], reverse=True)[:limit]
    return {"signals": out, "generated_at": now_iso()}


def _fallback_signals(snapshots):
    out = []
    for s in snapshots:
        rsi = s.get("rsi14") or 50
        macd_h = s.get("macd_hist") or 0
        ema20 = s.get("ema20") or s["price"]
        ema50 = s.get("ema50") or s["price"]
        signal = "NEUTRAL"
        conf = 50
        reason = "Mixed signals"
        if ema20 > ema50 and macd_h > 0 and rsi < 70:
            signal = "BUY"; conf = 65; reason = "EMA20>EMA50, MACD positive, RSI healthy"
        elif ema20 < ema50 and macd_h < 0 and rsi > 30:
            signal = "SELL"; conf = 65; reason = "EMA20<EMA50, MACD negative"
        out.append({
            "pair": s["pair"], "signal": signal, "confidence": conf,
            "reason": reason, "momentum": "BUILDING", "institutional_activity": "NEUTRAL",
        })
    return out


@router.get("/sessions")
async def market_sessions():
    """Return current market session status. Times UTC."""
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    hour = now.hour + now.minute / 60
    sessions = {
        "Sydney": (22, 7),
        "Tokyo": (0, 9),
        "London": (7, 16),
        "New York": (12, 21),
    }
    killzones = {
        "Asia KZ": (0, 4),
        "London KZ": (7, 10),
        "NY AM KZ": (12, 15),
        "NY PM KZ": (18, 20),
    }
    def active(rng):
        start, end = rng
        if start < end:
            return start <= hour < end
        return hour >= start or hour < end
    return {
        "utc_time": now.isoformat(),
        "sessions": [{"name": n, "active": active(r), "range_utc": f"{r[0]:02d}:00-{r[1]:02d}:00"} for n, r in sessions.items()],
        "killzones": [{"name": n, "active": active(r), "range_utc": f"{r[0]:02d}:00-{r[1]:02d}:00"} for n, r in killzones.items()],
    }
