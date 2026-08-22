"""Market data providers: Binance, Bitget, TwelveData, Sosovalue."""
import os
import time
import asyncio
import httpx
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent.parent
load_dotenv(ROOT_DIR / '.env')

TWELVEDATA_KEY = os.environ.get("TWELVEDATA_API_KEY")
SOSOVALUE_KEY = os.environ.get("SOSOVALUE_API_KEY")

# --- Rate limit & cache untuk TwelveData (free tier ~8 request/menit) ---
TD_MAX_PER_MIN = 7
_td_lock = asyncio.Lock()
_td_calls: List[float] = []
_cache: Dict[str, Any] = {}


def _cache_get(key: str):
    v = _cache.get(key)
    if v and v[0] > time.time():
        return v[1]
    return None


def _cache_set(key: str, value: Any, ttl: int) -> None:
    _cache[key] = (time.time() + ttl, value)


async def _td_slot() -> None:
    """Tahan permintaan agar tidak melewati kuota TwelveData per menit."""
    global _td_calls
    async with _td_lock:
        now = time.time()
        _td_calls = [t for t in _td_calls if now - t < 60]
        if len(_td_calls) >= TD_MAX_PER_MIN:
            wait = 60 - (now - _td_calls[0]) + 0.5
            await asyncio.sleep(max(0.0, min(wait, 15.0)))
            now = time.time()
            _td_calls = [t for t in _td_calls if now - t < 60]
        _td_calls.append(time.time())


async def _td_get(url: str) -> Dict[str, Any]:
    """GET ke TwelveData dengan rate limiting + 1x retry saat 429."""
    for attempt in (1, 2):
        await _td_slot()
        async with httpx.AsyncClient(timeout=25) as c:
            r = await c.get(url)
        if r.status_code == 429:
            if attempt == 1:
                await asyncio.sleep(20)
                continue
            raise RuntimeError("Batas permintaan data FX (TwelveData) tercapai, coba lagi sekitar 1 menit")
        r.raise_for_status()
        d = r.json()
        if isinstance(d, dict) and d.get("status") == "error":
            msg = str(d.get("message", "TwelveData error"))
            if "limit" in msg.lower() and attempt == 1:
                await asyncio.sleep(20)
                continue
            raise RuntimeError(msg)
        return d
    raise RuntimeError("Data FX tidak tersedia saat ini")

# Crypto pair defaults for scans
DEFAULT_CRYPTO_PAIRS = [
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
    "DOGEUSDT", "ADAUSDT", "AVAXUSDT", "LINKUSDT", "MATICUSDT",
    "SUIUSDT", "TIAUSDT",
]

DEFAULT_FX_PAIRS = [
    "EUR/USD", "GBP/USD", "USD/JPY", "AUD/USD", "USD/CAD",
    "NZD/USD", "XAU/USD", "USD/CHF",
]


def timeframe_to_binance(tf: str) -> str:
    m = {"1m": "1m", "5m": "5m", "15m": "15m", "M15": "15m", "30m": "30m",
         "1h": "1h", "H1": "1h", "4h": "4h", "H4": "4h", "1d": "1d", "D1": "1d"}
    return m.get(tf, "1h")


def timeframe_to_td(tf: str) -> str:
    m = {"1m": "1min", "5m": "5min", "15m": "15min", "M15": "15min",
         "30m": "30min", "1h": "1h", "H1": "1h", "4h": "4h", "H4": "4h",
         "1d": "1day", "D1": "1day"}
    return m.get(tf, "1h")


async def binance_klines(pair: str, timeframe: str = "1h", limit: int = 200) -> List[Dict[str, float]]:
    interval = timeframe_to_binance(timeframe)
    symbol = pair.replace("/", "").upper()
    url = f"https://fapi.binance.com/fapi/v1/klines?symbol={symbol}&interval={interval}&limit={limit}"
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(url)
    r.raise_for_status()
    data = r.json()
    return [{
        "time": int(row[0]),
        "open": float(row[1]),
        "high": float(row[2]),
        "low": float(row[3]),
        "close": float(row[4]),
        "volume": float(row[5]),
    } for row in data]


async def binance_ticker_24h(pair: str) -> Dict[str, Any]:
    symbol = pair.replace("/", "").upper()
    url = f"https://fapi.binance.com/fapi/v1/ticker/24hr?symbol={symbol}"
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(url)
    r.raise_for_status()
    d = r.json()
    return {
        "price": float(d["lastPrice"]),
        "change_pct": float(d["priceChangePercent"]),
        "volume": float(d["quoteVolume"]),
        "high_24h": float(d["highPrice"]),
        "low_24h": float(d["lowPrice"]),
    }


async def bitget_klines(pair: str, timeframe: str = "1h", limit: int = 200) -> List[Dict[str, float]]:
    """Bitget V2 fallback (V1 was decommissioned)."""
    interval_map = {"1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m", "1h": "1H", "4h": "4H", "1d": "1D"}
    interval = interval_map.get(timeframe_to_binance(timeframe), "1H")
    symbol = pair.replace("/", "").upper()
    url = (
        f"https://api.bitget.com/api/v2/mix/market/candles?symbol={symbol}"
        f"&granularity={interval}&productType=USDT-FUTURES&limit={limit}"
    )
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.get(url)
    r.raise_for_status()
    payload = r.json()
    data = payload.get("data", []) if isinstance(payload, dict) else payload
    out = []
    for row in data:
        # V2 returns: [ts, open, high, low, close, base_vol, quote_vol]
        out.append({
            "time": int(row[0]),
            "open": float(row[1]),
            "high": float(row[2]),
            "low": float(row[3]),
            "close": float(row[4]),
            "volume": float(row[5]),
        })
    return out


async def bitget_ticker(pair: str) -> Dict[str, Any]:
    symbol = pair.replace("/", "").upper()
    url = f"https://api.bitget.com/api/v2/mix/market/ticker?symbol={symbol}&productType=USDT-FUTURES"
    async with httpx.AsyncClient(timeout=10) as c:
        r = await c.get(url)
    r.raise_for_status()
    payload = r.json()
    data = payload.get("data") or []
    if not data:
        raise RuntimeError("Bitget ticker empty")
    d = data[0] if isinstance(data, list) else data
    last = float(d.get("lastPr") or d.get("last") or 0)
    return {
        "price": last,
        "change_pct": float(d.get("change24h", 0) or 0) * 100 if d.get("change24h") else float(d.get("chgUtc", 0) or 0) * 100,
        "volume": float(d.get("quoteVolume", 0) or 0),
        "high_24h": float(d.get("high24h", 0) or 0),
        "low_24h": float(d.get("low24h", 0) or 0),
    }


async def twelvedata_series(pair: str, timeframe: str = "1h", limit: int = 200) -> List[Dict[str, float]]:
    interval = timeframe_to_td(timeframe)
    symbol = pair if "/" in pair else pair.replace("USD", "/USD") if pair.startswith("XAU") else pair
    ck = f"td:series:{symbol}:{interval}:{limit}"
    cached = _cache_get(ck)
    if cached is not None:
        return cached
    url = f"https://api.twelvedata.com/time_series?symbol={symbol}&interval={interval}&outputsize={limit}&apikey={TWELVEDATA_KEY}"
    d = await _td_get(url)
    values = d.get("values", [])
    values.reverse()
    out = [{
        "time": v["datetime"],
        "open": float(v["open"]),
        "high": float(v["high"]),
        "low": float(v["low"]),
        "close": float(v["close"]),
        "volume": float(v.get("volume", 0) or 0),
    } for v in values]
    ttl = 45 if interval in ("1min", "5min", "15min") else 120
    _cache_set(ck, out, ttl)
    return out


async def twelvedata_quote(pair: str) -> Dict[str, Any]:
    ck = f"td:quote:{pair}"
    cached = _cache_get(ck)
    if cached is not None:
        return cached
    url = f"https://api.twelvedata.com/quote?symbol={pair}&apikey={TWELVEDATA_KEY}"
    d = await _td_get(url)
    out = {
        "price": float(d.get("close", 0)),
        "change_pct": float(d.get("percent_change", 0) or 0),
        "high_24h": float(d.get("high", 0) or 0),
        "low_24h": float(d.get("low", 0) or 0),
    }
    _cache_set(ck, out, 60)
    return out


async def get_candles(market: str, pair: str, timeframe: str = "1h", limit: int = 200) -> List[Dict[str, float]]:
    """Route to correct provider with fallback."""
    if market == "crypto":
        try:
            return await binance_klines(pair, timeframe, limit)
        except Exception:
            return await bitget_klines(pair, timeframe, limit)
    else:
        return await twelvedata_series(pair, timeframe, limit)


async def get_quote(market: str, pair: str) -> Dict[str, Any]:
    if market == "crypto":
        try:
            return await binance_ticker_24h(pair)
        except Exception:
            pass
        try:
            return await bitget_ticker(pair)
        except Exception:
            pass
    return await twelvedata_quote(pair)


async def sosovalue_snapshot(asset: str = "btc") -> Optional[Dict[str, Any]]:
    """Optional on-chain / ETF snapshot; returns None on failure."""
    if not SOSOVALUE_KEY:
        return None
    try:
        url = "https://api-open.sosovalue.com/openapi/v2/etf/currentEtfDataMetrics"
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(url, headers={"x-soso-api-key": SOSOVALUE_KEY}, json={"type": asset})
        if r.status_code == 200:
            return r.json().get("data", {})
    except Exception:
        return None
    return None
