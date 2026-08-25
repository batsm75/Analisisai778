import os
import time
import logging
import httpx

logger = logging.getLogger("providers")

TWELVEDATA_API_KEY = os.environ.get("TWELVEDATA_API_KEY")
SOSOVALUE_API_KEY = os.environ.get("SOSOVALUE_API_KEY")

TF_MAP = {
    "Binance": {"M1": "1m", "M5": "5m", "M15": "15m", "M30": "30m", "H1": "1h", "H4": "4h", "D1": "1d"},
    "Bitget": {"M1": "1min", "M5": "5min", "M15": "15min", "M30": "30min", "H1": "1H", "H4": "4H", "D1": "1D"},
    "TwelveData": {"M1": "1min", "M5": "5min", "M15": "15min", "M30": "30min", "H1": "1h", "H4": "4h", "D1": "1day"},
}

MODE_TFS = {
    "Scalping": ["M5", "M15", "M30"],
    "Intraday": ["M15", "H1", "H4"],
    "Swing": ["H1", "H4", "D1"],
}

PIPS_RANGE = {"Scalping": "40-100 pips", "Intraday": "100-400 pips", "Swing": "400-1000 pips"}

_cache = {}
CACHE_TTL = 20


def _cache_get(key, ttl=CACHE_TTL):
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    return None


def _cache_set(key, val):
    _cache[key] = (time.time(), val)


async def _get_json(client, url, params=None, headers=None):
    last = None
    for attempt in range(3):
        try:
            r = await client.get(url, params=params, headers=headers, timeout=20)
            r.raise_for_status()
            return r.json()
        except Exception as e:  # retry with backoff
            last = e
            await_time = 0.4 * (2 ** attempt)
            import asyncio
            await asyncio.sleep(await_time)
    raise last


def normalize_symbol(symbol, market):
    s = (symbol or "").upper().replace(" ", "")
    if market == "FUTURES":
        s = s.replace("/", "").replace("-", "")
        if not s.endswith("USDT") and not s.endswith("USD") and len(s) <= 5:
            s = s + "USDT"
        return s
    s = s.replace("-", "/")
    if "/" not in s and len(s) == 6:
        s = s[:3] + "/" + s[3:]
    return s


async def fetch_binance(symbol, tf):
    interval = TF_MAP["Binance"][tf]
    async with httpx.AsyncClient() as client:
        klines = await _get_json(client, "https://api.binance.com/api/v3/klines",
                                 {"symbol": symbol, "interval": interval, "limit": 300})
        ticker = await _get_json(client, "https://api.binance.com/api/v3/ticker/24hr", {"symbol": symbol})
    if not isinstance(klines, list) or not klines:
        raise ValueError("BINANCE_EMPTY")
    return {
        "source": "Binance",
        "current_price": float(ticker["lastPrice"]),
        "high24h": float(ticker["highPrice"]),
        "low24h": float(ticker["lowPrice"]),
        "change24h": float(ticker["priceChangePercent"]),
        "candles": [{"time": k[0], "open": float(k[1]), "high": float(k[2]),
                     "low": float(k[3]), "close": float(k[4]), "volume": float(k[5])} for k in klines],
    }


async def fetch_bitget(symbol, tf):
    interval = TF_MAP["Bitget"][tf]
    async with httpx.AsyncClient() as client:
        js = await _get_json(client, "https://api.bitget.com/api/v2/spot/market/candles",
                             {"symbol": symbol, "granularity": interval, "limit": 300})
    data = js.get("data") or []
    if not data:
        raise ValueError("Pair tidak ditemukan di Binance & Bitget.")
    candles = [{"time": int(c[0]), "open": float(c[1]), "high": float(c[2]),
                "low": float(c[3]), "close": float(c[4]), "volume": float(c[5])} for c in data]
    return {"source": "Bitget", "current_price": candles[-1]["close"], "candles": candles}


async def fetch_twelvedata(symbol, tf):
    interval = TF_MAP["TwelveData"][tf]
    async with httpx.AsyncClient() as client:
        series = await _get_json(client, "https://api.twelvedata.com/time_series",
                                 {"symbol": symbol, "interval": interval, "outputsize": 300,
                                  "apikey": TWELVEDATA_API_KEY})
        if series.get("status") == "error" or not series.get("values"):
            raise ValueError(series.get("message") or "TwelveData gagal mengambil candle.")
        price = await _get_json(client, "https://api.twelvedata.com/price",
                                {"symbol": symbol, "apikey": TWELVEDATA_API_KEY})
    values = list(reversed(series["values"]))
    candles = [{"time": v["datetime"], "open": float(v["open"]), "high": float(v["high"]),
                "low": float(v["low"]), "close": float(v["close"]),
                "volume": float(v.get("volume") or 0)} for v in values]
    current = float(price.get("price") or candles[-1]["close"])
    return {"source": "TwelveData", "current_price": current, "candles": candles}


async def fetch_market_data(symbol, market, tf):
    key = f"{market}:{symbol}:{tf}"
    cached = _cache_get(key)
    if cached:
        return cached
    if market == "FUTURES":
        try:
            data = await fetch_binance(symbol, tf)
        except Exception as e:
            logger.warning("Binance gagal (%s), fallback Bitget", e)
            data = await fetch_bitget(symbol, tf)
    else:
        data = await fetch_twelvedata(symbol, tf)
    _cache_set(key, data)
    return data


SOSO_ENDPOINTS = [
    "https://api.sosovalue.xyz/openapi/v2/etf/currentEtfDataMetrics",
    "https://api.sosovalue.com/openapi/v2/etf/currentEtfDataMetrics",
]


async def fetch_sosovalue(symbol, market):
    """On-chain / ETF flow context. Digunakan untuk crypto DAN forex (risk-on/risk-off proxy)."""
    key = f"soso:{symbol}:{market}"
    cached = _cache_get(key)
    if cached:
        return cached
    base = "us-btc-spot"
    up = (symbol or "").upper()
    if "ETH" in up:
        base = "us-eth-spot"
    headers = {"x-soso-api-key": SOSOVALUE_API_KEY, "Content-Type": "application/json"}
    payload = {"type": base}
    for url in SOSO_ENDPOINTS:
        try:
            async with httpx.AsyncClient() as client:
                r = await client.post(url, json=payload, headers=headers, timeout=15)
                r.raise_for_status()
                js = r.json()
            data = js.get("data") or js
            out = {
                "available": True,
                "source": "Sosovalue",
                "etf_type": base,
                "raw": str(data)[:1800],
                "note": ("Aliran ETF spot dipakai sebagai proxy risk-on/risk-off global; "
                         "relevan untuk crypto maupun korelasi FX (DXY, XAU, JPY)."),
            }
            _cache_set(key, out)
            return out
        except Exception as e:
            logger.warning("Sosovalue gagal di %s: %s", url, e)
    out = {"available": False, "note": "Data Sosovalue tidak tersedia saat ini (limit/akses). "
                                        "Analisis fundamental mengandalkan konteks makro internal AI."}
    _cache_set(key, out)
    return out


CRYPTO_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT", "DOGEUSDT",
                  "ADAUSDT", "AVAXUSDT", "LINKUSDT", "TONUSDT", "SUIUSDT", "PEPEUSDT"]
FX_SYMBOLS = ["XAU/USD", "EUR/USD", "GBP/USD", "USD/JPY", "GBP/JPY", "AUD/USD",
              "USD/CAD", "USD/CHF", "NZD/USD", "EUR/JPY", "XAG/USD", "EUR/GBP"]

SNAPSHOT_TTL = 300
SNAPSHOT_FX = ["XAU/USD", "EUR/USD"]
SNAPSHOT_CRYPTO = ["BTCUSDT", "ETHUSDT"]


async def fetch_prediction_context():
    """Snapshot pasar lintas aset (TwelveData + Binance/Bitget) plus aliran ETF Sosovalue,
    dipakai sebagai grounding data untuk analisis prediksi/news."""
    from indicators import compute_indicators

    cached = _cache_get("prediction_ctx", SNAPSHOT_TTL)
    if cached:
        return cached

    async def one(symbol, market):
        try:
            data = await fetch_market_data(symbol, market, "H4")
            ind = compute_indicators(data["candles"]) or {}
            closes = [c["close"] for c in data["candles"]]
            ref = closes[-30] if len(closes) >= 30 else closes[0]
            change = (data["current_price"] - ref) / ref * 100 if ref else 0
            return {
                "symbol": symbol, "source": data["source"],
                "price": round(data["current_price"], 5),
                "change_120h_pct": round(change, 2),
                "rsi_h4": ind.get("rsi"), "ema20": ind.get("ema20"), "ema50": ind.get("ema50"),
                "condition": ind.get("condition") or ind.get("market_condition"),
                "swing_high": ind.get("swing_high"), "swing_low": ind.get("swing_low"),
            }
        except Exception as e:
            logger.warning("Snapshot %s gagal: %s", symbol, e)
            return {"symbol": symbol, "error": str(e)[:120]}

    tasks = [one(s, "FX") for s in SNAPSHOT_FX] + [one(s, "FUTURES") for s in SNAPSHOT_CRYPTO]
    tasks.append(fetch_sosovalue("BTCUSDT", "FUTURES"))
    tasks.append(fetch_sosovalue("ETHUSDT", "FUTURES"))
    import asyncio
    results = await asyncio.gather(*tasks, return_exceptions=True)

    instruments = [r for r in results[:-2] if not isinstance(r, Exception)]
    etf = []
    for r in results[-2:]:
        if not isinstance(r, Exception) and r.get("available"):
            etf.append({"type": r.get("etf_type"), "data": r.get("raw")})

    out = {"instruments": instruments, "etf_flows": etf,
           "sosovalue_available": bool(etf),
           "providers": "TwelveData (FX/XAU), Binance/Bitget (crypto), Sosovalue (ETF & on-chain)"}
    _cache_set("prediction_ctx", out)
    return out
