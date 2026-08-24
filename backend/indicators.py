def _ema_series(data, period):
    k = 2 / (period + 1)
    out = [data[0]]
    for i in range(1, len(data)):
        out.append(data[i] * k + out[i - 1] * (1 - k))
    return out


def _rsi(data, period=14):
    if len(data) <= period:
        return None
    gains = losses = 0.0
    for i in range(1, period + 1):
        d = data[i] - data[i - 1]
        if d >= 0:
            gains += d
        else:
            losses -= d
    avg_gain, avg_loss = gains / period, losses / period
    rsi = None
    for i in range(period + 1, len(data)):
        d = data[i] - data[i - 1]
        gain = d if d > 0 else 0.0
        loss = -d if d < 0 else 0.0
        avg_gain = (avg_gain * (period - 1) + gain) / period
        avg_loss = (avg_loss * (period - 1) + loss) / period
    rs = 100.0 if avg_loss == 0 else avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    return rsi


def _atr(highs, lows, closes, period=14):
    trs = [highs[0] - lows[0]]
    for i in range(1, len(highs)):
        trs.append(max(highs[i] - lows[i], abs(highs[i] - closes[i - 1]), abs(lows[i] - closes[i - 1])))
    if len(trs) < period:
        return None
    atr = sum(trs[:period]) / period
    for i in range(period, len(trs)):
        atr = (atr * (period - 1) + trs[i]) / period
    return atr


def compute_indicators(candles):
    """candles: list of dicts with open/high/low/close."""
    if not candles or len(candles) < 50:
        return None
    closes = [c["close"] for c in candles]
    highs = [c["high"] for c in candles]
    lows = [c["low"] for c in candles]

    ema20 = _ema_series(closes, 20)[-1]
    ema50 = _ema_series(closes, 50)[-1]
    ema200 = _ema_series(closes, 200)[-1] if len(closes) >= 200 else None
    ema12 = _ema_series(closes, 12)
    ema26 = _ema_series(closes, 26)
    macd_line = [a - b for a, b in zip(ema12, ema26)]
    signal_line = _ema_series(macd_line[25:], 9) if len(macd_line) > 26 else [0]
    macd = macd_line[-1]
    signal = signal_line[-1]
    rsi = _rsi(closes, 14)
    atr = _atr(highs, lows, closes, 14)

    recent = candles[-30:]
    swing_high = max(c["high"] for c in recent)
    swing_low = min(c["low"] for c in recent)
    last = closes[-1]

    if ema20 > ema50 and last > ema20:
        condition = "Uptrend"
    elif ema20 < ema50 and last < ema20:
        condition = "Downtrend"
    else:
        condition = "Sideways"

    body_sizes = [abs(c["close"] - c["open"]) for c in candles[-20:]]
    avg_body = sum(body_sizes) / len(body_sizes) if body_sizes else 0
    last_range = candles[-1]["high"] - candles[-1]["low"]
    spike = bool(atr and last_range > 2.2 * atr)

    def r(v, n=6):
        return None if v is None else round(v, n)

    return {
        "rsi": r(rsi, 2),
        "ema20": r(ema20),
        "ema50": r(ema50),
        "ema200": r(ema200),
        "macd": {"macd": r(macd), "signal": r(signal), "histogram": r(macd - signal)},
        "atr": r(atr),
        "swing_high": r(swing_high),
        "swing_low": r(swing_low),
        "avg_body": r(avg_body),
        "last_candle_range": r(last_range),
        "volatility_spike": spike,
        "market_condition": condition,
        "last_close": r(last),
    }
