"""Technical indicators - EMA, RSI, ATR, MACD - no external deps beyond pandas/numpy."""
from typing import List, Dict, Any
import numpy as np


def ema(values: List[float], period: int) -> List[float]:
    if not values:
        return []
    k = 2 / (period + 1)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1 - k))
    return out


def rsi(closes: List[float], period: int = 14) -> List[float]:
    if len(closes) < period + 1:
        return [50.0] * len(closes)
    gains, losses = [], []
    for i in range(1, len(closes)):
        d = closes[i] - closes[i - 1]
        gains.append(max(d, 0))
        losses.append(max(-d, 0))
    out = [50.0]  # placeholder for first
    avg_gain = sum(gains[:period]) / period
    avg_loss = sum(losses[:period]) / period
    for i in range(period, len(closes) - 1):
        avg_gain = (avg_gain * (period - 1) + gains[i]) / period
        avg_loss = (avg_loss * (period - 1) + losses[i]) / period
        rs = avg_gain / avg_loss if avg_loss > 0 else 100
        out.append(100 - (100 / (1 + rs)))
    # pad to same length
    while len(out) < len(closes):
        out.insert(0, 50.0)
    return out[-len(closes):]


def atr(highs: List[float], lows: List[float], closes: List[float], period: int = 14) -> float:
    if len(closes) < 2:
        return 0.0
    trs = []
    for i in range(1, len(closes)):
        tr = max(
            highs[i] - lows[i],
            abs(highs[i] - closes[i - 1]),
            abs(lows[i] - closes[i - 1]),
        )
        trs.append(tr)
    if len(trs) < period:
        return float(np.mean(trs)) if trs else 0.0
    return float(np.mean(trs[-period:]))


def macd(closes: List[float], fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, float]:
    if len(closes) < slow + signal:
        return {"macd": 0.0, "signal": 0.0, "hist": 0.0}
    ema_fast = ema(closes, fast)
    ema_slow = ema(closes, slow)
    macd_line = [f - s for f, s in zip(ema_fast, ema_slow)]
    signal_line = ema(macd_line, signal)
    hist = macd_line[-1] - signal_line[-1]
    return {"macd": macd_line[-1], "signal": signal_line[-1], "hist": hist}


def compute_all(candles: List[Dict[str, float]]) -> Dict[str, Any]:
    """candles: list of {open, high, low, close, volume}"""
    closes = [c["close"] for c in candles]
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]

    return {
        "price": closes[-1] if closes else 0,
        "ema20": ema(closes, 20)[-1] if len(closes) >= 20 else None,
        "ema50": ema(closes, 50)[-1] if len(closes) >= 50 else None,
        "ema200": ema(closes, 200)[-1] if len(closes) >= 200 else None,
        "rsi14": rsi(closes, 14)[-1] if len(closes) >= 15 else None,
        "atr14": atr(highs, lows, closes, 14),
        "macd": macd(closes),
        "high_20": max(highs[-20:]) if len(highs) >= 20 else max(highs) if highs else 0,
        "low_20": min(lows[-20:]) if len(lows) >= 20 else min(lows) if lows else 0,
        "change_pct": ((closes[-1] - closes[0]) / closes[0] * 100) if len(closes) > 1 and closes[0] else 0,
    }
