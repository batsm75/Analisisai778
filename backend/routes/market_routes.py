"""Market metadata routes"""
from fastapi import APIRouter, Depends
from auth import get_current_user
from providers.market_data import DEFAULT_CRYPTO_PAIRS, DEFAULT_FX_PAIRS, get_quote

router = APIRouter(prefix="/api/market", tags=["market"])


@router.get("/symbols")
async def get_symbols(user=Depends(get_current_user)):
    return {
        "crypto": DEFAULT_CRYPTO_PAIRS + ["OPUSDT", "ARBUSDT", "APTUSDT", "INJUSDT", "SEIUSDT"],
        "fx": DEFAULT_FX_PAIRS + ["EUR/JPY", "GBP/JPY", "AUD/JPY"],
    }


@router.get("/quote")
async def quote(market: str, pair: str, user=Depends(get_current_user)):
    try:
        q = await get_quote(market, pair)
        return {"pair": pair, "market": market, **q}
    except Exception as e:
        return {"pair": pair, "market": market, "error": str(e)[:120]}


@router.get("/ticker-strip")
async def ticker_strip(user=Depends(get_current_user)):
    """Return top-of-app ticker strip (major pairs, no auth on client)."""
    import asyncio
    pairs = [("crypto", "BTCUSDT"), ("crypto", "ETHUSDT"), ("crypto", "SOLUSDT"),
             ("fx", "EUR/USD"), ("fx", "GBP/USD"), ("fx", "XAU/USD"), ("fx", "USD/JPY")]
    async def one(m, p):
        try:
            q = await get_quote(m, p)
            return {"pair": p, "market": m, "price": q["price"], "change_pct": q.get("change_pct", 0)}
        except Exception:
            return None
    out = await asyncio.gather(*[one(m, p) for m, p in pairs])
    return {"items": [o for o in out if o]}
