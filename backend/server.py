import os
import io
import time
import uuid
import base64
import asyncio
import logging
import tempfile
from datetime import datetime, timezone, timedelta
from typing import Optional, List, Any, Dict

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, APIRouter, HTTPException, Request, Response, UploadFile, File, Form, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from motor.motor_asyncio import AsyncIOMotorClient

load_dotenv()

import providers
import ai
from indicators import compute_indicators
from pricing import normalize_setup_prices

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("apexquant")

client = AsyncIOMotorClient(os.environ["MONGO_URL"])
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="ApexQuant Elite Terminal API")
api = APIRouter(prefix="/api")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

SESSION_DAYS = 7
MAX_IMAGE_BYTES = 6 * 1024 * 1024
ALLOWED_MIME = {"image/png", "image/jpeg", "image/jpg", "image/webp"}

DEFAULT_SETTINGS = {
    "mode": "Scalping",
    "analysisType": "Balance",
    "rr": "1:2",
    "tpLevel": "TP3",
    "risk": "2%",
    "methods": ["Smart Money Concept (SMC)", "Order Flow Analysis", "Market Structure Shift (MSS)", "Liquidity Sweep"],
    "leverage": 20,
    "lotSize": "0.01",
    "showPips": True,
    "aiPersona": "Standar (Elite Quant AI)",
    "dashboardMode": "Momentum",
    "confidenceThreshold": 70,
    "requireDualVerification": True,
}

_rate = {}


def rate_limit(key: str, limit: int, window: int = 60):
    now = time.time()
    bucket = [t for t in _rate.get(key, []) if now - t < window]
    if len(bucket) >= limit:
        raise HTTPException(status_code=429, detail="Terlalu banyak permintaan. Coba lagi sebentar.")
    bucket.append(now)
    _rate[key] = bucket


async def log_provider(user_id: str, provider: str, ok: bool, detail: str = ""):
    await db.provider_logs.insert_one({
        "log_id": str(uuid.uuid4()), "user_id": user_id, "provider": provider,
        "ok": ok, "detail": detail[:500], "created_at": datetime.now(timezone.utc),
    })


# ------------------------------ AUTH (ANONYMOUS DEVICE) ------------------------------
SESSION_DAYS_LONG = 365


class DeviceIn(BaseModel):
    device_id: Optional[str] = None


async def get_current_user(request: Request):
    token = request.cookies.get("session_token")
    if not token:
        auth_header = request.headers.get("Authorization") or ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        raise HTTPException(status_code=401, detail="Tidak terautentikasi")
    session = await db.user_sessions.find_one({"session_token": token}, {"_id": 0})
    if not session:
        raise HTTPException(status_code=401, detail="Sesi tidak valid")
    expires_at = session["expires_at"]
    if isinstance(expires_at, str):
        expires_at = datetime.fromisoformat(expires_at)
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if expires_at < now:
        raise HTTPException(status_code=401, detail="Sesi kedaluwarsa")
    # Auto-renew: selalu jaga sesi minimal 1 tahun ke depan supaya user tak pernah kehilangan data.
    if expires_at - now < timedelta(days=300):
        await db.user_sessions.update_one(
            {"session_token": token},
            {"$set": {"expires_at": now + timedelta(days=SESSION_DAYS_LONG)}})
    user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=401, detail="User tidak ditemukan")
    return user


def _set_session_cookie(response: Response, token: str):
    response.set_cookie("session_token", token, httponly=True, secure=True,
                        samesite="none", path="/", max_age=SESSION_DAYS_LONG * 24 * 3600)


@api.post("/auth/device")
async def auth_device(payload: DeviceIn, request: Request, response: Response):
    """Identitas anonim berbasis browser. Tidak ada login, tidak ada password.
    Token disimpan di cookie + localStorage sehingga histori tetap milik browser tersebut."""
    now = datetime.now(timezone.utc)
    device_id = (payload.device_id or "").strip()

    existing_token = request.cookies.get("session_token")
    if existing_token:
        session = await db.user_sessions.find_one({"session_token": existing_token}, {"_id": 0})
        if session:
            user = await db.users.find_one({"user_id": session["user_id"]}, {"_id": 0})
            if user:
                await db.user_sessions.update_one(
                    {"session_token": existing_token},
                    {"$set": {"expires_at": now + timedelta(days=SESSION_DAYS_LONG)}})
                _set_session_cookie(response, existing_token)
                return {"user": user, "session_token": existing_token}

    if device_id:
        user = await db.users.find_one({"device_id": device_id}, {"_id": 0})
        if user:
            token = f"dev_{uuid.uuid4().hex}"
            await db.user_sessions.update_one(
                {"session_token": token},
                {"$set": {"user_id": user["user_id"], "session_token": token,
                          "expires_at": now + timedelta(days=SESSION_DAYS_LONG), "created_at": now}},
                upsert=True)
            await db.users.update_one({"user_id": user["user_id"]}, {"$set": {"last_seen": now}})
            _set_session_cookie(response, token)
            return {"user": user, "session_token": token}

    user_id = f"user_{uuid.uuid4().hex[:12]}"
    device_id = device_id or f"dev_{uuid.uuid4().hex[:16]}"
    await db.users.insert_one({
        "user_id": user_id, "device_id": device_id,
        "email": None, "name": "Trader", "picture": None,
        "created_at": now, "last_seen": now})
    await db.user_settings.update_one(
        {"user_id": user_id},
        {"$setOnInsert": {"user_id": user_id, **DEFAULT_SETTINGS, "updated_at": now}},
        upsert=True)
    token = f"dev_{uuid.uuid4().hex}"
    await db.user_sessions.insert_one({
        "user_id": user_id, "session_token": token,
        "expires_at": now + timedelta(days=SESSION_DAYS_LONG), "created_at": now})
    _set_session_cookie(response, token)
    user = await db.users.find_one({"user_id": user_id}, {"_id": 0})
    return {"user": user, "session_token": token}


@api.get("/auth/me")
async def auth_me(user=Depends(get_current_user)):
    return user


@api.post("/auth/logout")
async def logout(request: Request, response: Response):
    token = request.cookies.get("session_token")
    if not token:
        auth_header = request.headers.get("Authorization") or ""
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if token:
        await db.user_sessions.delete_many({"session_token": token})
    response.delete_cookie("session_token", path="/", samesite="none", secure=True)
    return {"ok": True}


# ---------------------------- SETTINGS ----------------------------
class SettingsIn(BaseModel):
    mode: str = "Scalping"
    analysisType: str = "Balance"
    rr: str = "1:2"
    tpLevel: str = "TP3"
    risk: str = "2%"
    methods: List[str] = []
    leverage: int = 20
    lotSize: str = "0.01"
    showPips: bool = True
    aiPersona: str = "Standar (Elite Quant AI)"
    dashboardMode: str = "Momentum"
    confidenceThreshold: int = 70
    requireDualVerification: bool = True


async def load_settings(user_id: str) -> Dict[str, Any]:
    doc = await db.user_settings.find_one({"user_id": user_id}, {"_id": 0})
    if not doc:
        doc = {"user_id": user_id, **DEFAULT_SETTINGS}
        await db.user_settings.insert_one({**doc, "updated_at": datetime.now(timezone.utc)})
    merged = {**DEFAULT_SETTINGS, **doc}
    if not merged.get("methods"):
        merged["methods"] = DEFAULT_SETTINGS["methods"]
    return merged


@api.get("/settings")
async def get_settings(user=Depends(get_current_user)):
    s = await load_settings(user["user_id"])
    s.pop("updated_at", None)
    return s


@api.put("/settings")
async def put_settings(payload: SettingsIn, user=Depends(get_current_user)):
    data = payload.model_dump()
    if not data["methods"]:
        data["methods"] = DEFAULT_SETTINGS["methods"]
    await db.user_settings.update_one(
        {"user_id": user["user_id"]},
        {"$set": {**data, "updated_at": datetime.now(timezone.utc)}}, upsert=True)
    return await get_settings(user)


# ----------------------------- MARKET -----------------------------
@api.get("/market/symbols")
async def market_symbols():
    return {"FUTURES": providers.CRYPTO_SYMBOLS, "FX": providers.FX_SYMBOLS,
            "modes": providers.MODE_TFS, "pips": providers.PIPS_RANGE}


@api.get("/market/sessions")
async def market_sessions():
    now = datetime.now(timezone.utc)
    t = now.hour + now.minute / 60
    return {
        "utc": now.isoformat(),
        "sessions": [
            {"name": "ASIA", "sub": "Tokyo / Sydney", "active": t >= 23 or t < 8},
            {"name": "LONDON", "sub": "Euro / London", "active": 7 <= t < 16},
            {"name": "NEW YORK", "sub": "US / Wall Street", "active": 12 <= t < 21},
        ],
        "killzone": ("NEW YORK KILLZONE" if 12 <= t < 16 else
                     "LONDON KILLZONE" if 7 <= t < 10 else None),
    }


@api.get("/market/quote")
async def market_quote(symbol: str, market: str, user=Depends(get_current_user)):
    sym = providers.normalize_symbol(symbol, market)
    tf = "M15"
    try:
        data = await providers.fetch_market_data(sym, market, tf)
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Gagal ambil data: {e}")
    return {"symbol": sym, "source": data["source"], "price": data["current_price"],
            "change24h": data.get("change24h")}


@api.get("/market/ticker")
async def market_ticker():
    out = []
    for sym in ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT"]:
        try:
            d = await providers.fetch_market_data(sym, "FUTURES", "M15")
            change = d.get("change24h")
            if change is None:
                candles = d["candles"]
                first = candles[max(0, len(candles) - 96)]["open"]
                change = (d["current_price"] - first) / first * 100 if first else 0
            out.append({"symbol": sym, "price": d["current_price"], "change": round(change, 2)})
        except Exception:
            continue
    return {"items": out, "updated_at": datetime.now(timezone.utc).isoformat()}


# ---------------------------- ANALYSES ----------------------------
async def _create_pending(user, market, pair, mode, source, tfs, files_meta=None):
    doc = {
        "analysis_id": str(uuid.uuid4()),
        "user_id": user["user_id"],
        "market": market,
        "pair": pair,
        "mode": mode,
        "source": source,
        "timeframes": tfs,
        "status": "processing",
        "error": None,
        "setup": None,
        "verification": None,
        "indicators": None,
        "trade_result": "pending",
        "user_note": "",
        "loss_evaluation": None,
        "files": files_meta or [],
        "created_at": datetime.now(timezone.utc),
    }
    await db.analyses.insert_one(dict(doc))
    doc.pop("_id", None)
    return doc


async def _fail_analysis(analysis_id, message):
    logger.warning("Analisis %s gagal: %s", analysis_id, message)
    await db.analyses.update_one({"analysis_id": analysis_id},
                                 {"$set": {"status": "error", "error": str(message)[:400]}})


def _clean(doc):
    doc.pop("_id", None)
    if isinstance(doc.get("created_at"), datetime):
        doc["created_at"] = doc["created_at"].isoformat()
    return doc


async def _run_verification(analysis_id, setup, indicators, pair):
    """Verifikasi sekunder dijalankan di background agar respons utama tetap cepat."""
    try:
        result = await ai.verify_setup(setup, indicators, pair)
    except Exception as e:
        logger.warning("Verifikasi background gagal: %s", e)
        result = {"verified": None, "reason": "Verifikasi sekunder gagal dijalankan.", "verifier": "n/a"}
    result["status"] = "done"
    await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {"verification": result}})


async def _run_live_analysis(analysis_id, user_id, market, sym, mode, tfs, settings):
    """Seluruh pipeline data + AI dijalankan di background agar HTTP request tidak pernah timeout."""
    try:
        blocks, indicators_main, source = [], None, None
        fetch_tasks = [providers.fetch_market_data(sym, market, tf) for tf in tfs]
        fetch_tasks.append(providers.fetch_sosovalue(sym, market))
        results = await asyncio.gather(*fetch_tasks, return_exceptions=True)
        soso = results[-1] if not isinstance(results[-1], Exception) else {
            "available": False, "note": "Sosovalue tidak tersedia."}
        for i, (tf, data) in enumerate(zip(tfs, results[:-1])):
            if isinstance(data, Exception):
                await log_provider(user_id, "market", False, str(data))
                await _fail_analysis(analysis_id, f"Gagal ambil data {sym} {tf}: {data}")
                return
            await log_provider(user_id, data["source"], True, f"{sym} {tf}")
            ind = compute_indicators(data["candles"])
            source = data["source"]
            if i == 0:
                indicators_main = ind
            last = data["candles"][-8:]
            blocks.append(
                f"TF {tf} | source {data['source']} | price {data['current_price']}\n"
                f"indikator: {ind}\n"
                f"8 candle terakhir: {[[c['open'], c['high'], c['low'], c['close']] for c in last]}"
            )
        await log_provider(user_id, "Sosovalue", soso.get("available", False), soso.get("note", ""))

        ctx = {
            "market": market, "pair": sym, "settings": settings, "tfs": tfs,
            "pips_range": providers.PIPS_RANGE.get(mode, ""),
            "data_context": "\n\n".join(blocks),
            "soso_context": f"available={soso.get('available')} | {soso.get('note')}\n{soso.get('raw', '')}",
        }
        setup = await ai.generate_setup(ctx)
        setup = normalize_setup_prices(setup, sym, market)
        setup["sosovalue"] = {"available": soso.get("available"), "note": soso.get("note")}
        verification = {"status": "pending"} if settings.get("requireDualVerification") else None
        await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {
            "status": "ready", "setup": setup, "indicators": indicators_main,
            "verification": verification, "source": f"Live Data ({source})"}})
        if verification:
            await _run_verification(analysis_id, setup, indicators_main, sym)
    except Exception as e:
        logger.exception("Pipeline live gagal")
        await _fail_analysis(analysis_id, f"AI gagal menghasilkan setup: {e}")


async def _run_upload_analysis(analysis_id, market, sym, mode, tfs, settings, tmp_paths):
    try:
        soso = await providers.fetch_sosovalue(sym, market)
        live_ctx = "Tidak ada data live (mode upload chart)."
        indicators_main = None
        try:
            data = await providers.fetch_market_data(sym, market, tfs[0])
            indicators_main = compute_indicators(data["candles"])
            live_ctx = (f"Harga referensi terkini {data['current_price']} ({data['source']}); "
                        f"indikator: {indicators_main}")
        except Exception as e:
            logger.info("Referensi harga tidak tersedia: %s", e)

        ctx = {
            "market": market, "pair": sym, "settings": settings, "tfs": tfs,
            "pips_range": providers.PIPS_RANGE.get(mode, ""),
            "data_context": live_ctx,
            "soso_context": f"available={soso.get('available')} | {soso.get('note')}\n{soso.get('raw', '')}",
        }
        setup = await ai.generate_setup(ctx, image_paths=tmp_paths)
        setup = normalize_setup_prices(setup, sym, market)
        setup["sosovalue"] = {"available": soso.get("available"), "note": soso.get("note")}
        verification = {"status": "pending"} if settings.get("requireDualVerification") else None
        await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {
            "status": "ready", "setup": setup, "indicators": indicators_main,
            "verification": verification}})
        if verification:
            await _run_verification(analysis_id, setup, indicators_main, sym)
    except Exception as e:
        logger.exception("Pipeline upload gagal")
        await _fail_analysis(analysis_id, f"AI gagal membaca chart: {e}")
    finally:
        for p, _ in tmp_paths:
            try:
                os.remove(p)
            except OSError:
                pass


@api.post("/analyses/live")
async def analyses_live(payload: dict, user=Depends(get_current_user)):
    rate_limit(f"live:{user['user_id']}", 12)
    market = payload.get("market", "FUTURES")
    pair_raw = (payload.get("pair") or "").strip()
    if not pair_raw:
        raise HTTPException(status_code=400, detail="Pair wajib diisi")
    settings = await load_settings(user["user_id"])
    settings.update({k: v for k, v in (payload.get("overrides") or {}).items() if v is not None})
    mode = settings.get("mode", "Scalping")
    tfs = providers.MODE_TFS.get(mode, ["M5", "M15", "M30"])
    sym = providers.normalize_symbol(pair_raw, market)

    doc = await _create_pending(user, market, sym, mode, "Live Data", tfs)
    asyncio.create_task(_run_live_analysis(doc["analysis_id"], user["user_id"], market, sym,
                                           mode, tfs, settings))
    return _clean(doc)


@api.post("/analyses/upload")
async def analyses_upload(
    market: str = Form(...),
    pair: str = Form(...),
    mode: Optional[str] = Form(None),
    risk: Optional[str] = Form(None),
    rr: Optional[str] = Form(None),
    tpLevel: Optional[str] = Form(None),
    leverage: Optional[int] = Form(None),
    lotSize: Optional[str] = Form(None),
    files: List[UploadFile] = File(...),
    user=Depends(get_current_user),
):
    rate_limit(f"upload:{user['user_id']}", 10)
    if len(files) != 3:
        raise HTTPException(status_code=400, detail="Wajib mengunggah tepat 3 screenshot timeframe")
    settings = await load_settings(user["user_id"])
    for k, v in {"mode": mode, "risk": risk, "rr": rr, "tpLevel": tpLevel,
                 "leverage": leverage, "lotSize": lotSize}.items():
        if v not in (None, ""):
            settings[k] = v
    cur_mode = settings.get("mode", "Scalping")
    tfs = providers.MODE_TFS.get(cur_mode, ["M5", "M15", "M30"])
    sym = providers.normalize_symbol(pair, market)

    tmp_paths, meta = [], []
    for idx, f in enumerate(files):
        raw = await f.read()
        if len(raw) > MAX_IMAGE_BYTES:
            raise HTTPException(status_code=400, detail=f"File {f.filename} melebihi 6MB")
        mime = (f.content_type or "").lower()
        if mime not in ALLOWED_MIME:
            raise HTTPException(status_code=400, detail=f"Format {mime} tidak didukung (PNG/JPEG/WEBP)")
        suffix = ".png" if "png" in mime else ".webp" if "webp" in mime else ".jpg"
        path = os.path.join(tempfile.gettempdir(), f"apex_{uuid.uuid4().hex}{suffix}")
        with open(path, "wb") as fh:
            fh.write(raw)
        tmp_paths.append((path, "image/jpeg" if suffix == ".jpg" else f"image/{suffix[1:]}"))
        meta.append({"filename": f.filename, "mime": mime, "size": len(raw), "timeframe": tfs[idx]})

    doc = await _create_pending(user, market, sym, cur_mode, "Upload Chart", tfs, meta)
    asyncio.create_task(_run_upload_analysis(doc["analysis_id"], market, sym, cur_mode,
                                             tfs, settings, tmp_paths))
    return _clean(doc)


@api.get("/analyses/{analysis_id}")
async def get_analysis(analysis_id: str, user=Depends(get_current_user)):
    doc = await db.analyses.find_one({"analysis_id": analysis_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Analisis tidak ditemukan")
    return _clean(doc)


@api.delete("/analyses/{analysis_id}")
async def delete_analysis(analysis_id: str, user=Depends(get_current_user)):
    res = await db.analyses.delete_one({"analysis_id": analysis_id, "user_id": user["user_id"]})
    if not res.deleted_count:
        raise HTTPException(status_code=404, detail="Analisis tidak ditemukan")
    return {"ok": True}


class ResultIn(BaseModel):
    trade_result: str
    user_note: Optional[str] = None


@api.patch("/analyses/{analysis_id}/result")
async def set_result(analysis_id: str, payload: ResultIn, user=Depends(get_current_user)):
    if payload.trade_result not in {"win", "loss", "bep", "pending"}:
        raise HTTPException(status_code=400, detail="Status tidak valid")
    update = {"trade_result": payload.trade_result}
    if payload.user_note is not None:
        update["user_note"] = payload.user_note
    res = await db.analyses.update_one(
        {"analysis_id": analysis_id, "user_id": user["user_id"]}, {"$set": update})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Analisis tidak ditemukan")
    return await get_analysis(analysis_id, user)


# ----------------------------- HISTORY -----------------------------
@api.get("/history")
async def history(market: Optional[str] = None, pair: Optional[str] = None,
                  mode: Optional[str] = None, result: Optional[str] = None,
                  date_from: Optional[str] = None, date_to: Optional[str] = None,
                  page: int = 1, limit: int = 20, user=Depends(get_current_user)):
    q: Dict[str, Any] = {"user_id": user["user_id"]}
    if market:
        q["market"] = market
    if pair:
        q["pair"] = {"$regex": pair.upper(), "$options": "i"}
    if mode:
        q["mode"] = mode
    if result:
        q["trade_result"] = result
    if date_from or date_to:
        rng = {}
        if date_from:
            rng["$gte"] = datetime.fromisoformat(date_from).replace(tzinfo=timezone.utc)
        if date_to:
            rng["$lte"] = datetime.fromisoformat(date_to).replace(tzinfo=timezone.utc) + timedelta(days=1)
        q["created_at"] = rng
    total = await db.analyses.count_documents(q)
    cur = db.analyses.find(q, {"_id": 0}).sort("created_at", -1).skip((page - 1) * limit).limit(limit)
    items = [_clean(d) for d in await cur.to_list(length=limit)]
    return {"items": items, "total": total, "page": page, "limit": limit}


@api.get("/history/stats")
async def history_stats(market: Optional[str] = None, user=Depends(get_current_user)):
    q: Dict[str, Any] = {"user_id": user["user_id"]}
    if market:
        q["market"] = market
    docs = await db.analyses.find(q, {"_id": 0, "trade_result": 1, "mode": 1, "pair": 1}).to_list(length=5000)
    counts = {"win": 0, "loss": 0, "bep": 0, "pending": 0}
    by_mode, by_pair = {}, {}
    for d in docs:
        r = d.get("trade_result", "pending")
        counts[r] = counts.get(r, 0) + 1
        for bucket, key in ((by_mode, d.get("mode", "-")), (by_pair, d.get("pair", "-"))):
            b = bucket.setdefault(key, {"win": 0, "loss": 0, "bep": 0, "pending": 0, "total": 0})
            b[r] = b.get(r, 0) + 1
            b["total"] += 1
    closed = counts["win"] + counts["loss"] + counts["bep"]
    return {
        "counts": counts, "total": len(docs), "closed": closed,
        "win_rate": round(counts["win"] / closed * 100, 1) if closed else 0,
        "loss_rate": round(counts["loss"] / closed * 100, 1) if closed else 0,
        "bep_rate": round(counts["bep"] / closed * 100, 1) if closed else 0,
        "by_mode": by_mode, "by_pair": by_pair,
    }


class NoteIn(BaseModel):
    user_note: str


@api.put("/history/{analysis_id}/note")
async def save_note(analysis_id: str, payload: NoteIn, user=Depends(get_current_user)):
    res = await db.analyses.update_one({"analysis_id": analysis_id, "user_id": user["user_id"]},
                                       {"$set": {"user_note": payload.user_note}})
    if not res.matched_count:
        raise HTTPException(status_code=404, detail="Analisis tidak ditemukan")
    return await get_analysis(analysis_id, user)


@api.post("/history/{analysis_id}/evaluate-loss")
async def evaluate_loss_endpoint(analysis_id: str, user=Depends(get_current_user)):
    rate_limit(f"eval:{user['user_id']}", 10)
    doc = await db.analyses.find_one({"analysis_id": analysis_id, "user_id": user["user_id"]}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Analisis tidak ditemukan")
    try:
        evaluation = await ai.evaluate_loss(doc, doc.get("user_note"))
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Evaluasi AI gagal: {e}")
    await db.trade_evaluations.insert_one({
        "evaluation_id": str(uuid.uuid4()), "analysis_id": analysis_id,
        "user_id": user["user_id"], "evaluation": evaluation,
        "created_at": datetime.now(timezone.utc)})
    await db.analyses.update_one({"analysis_id": analysis_id}, {"$set": {"loss_evaluation": evaluation}})
    return {"evaluation": evaluation}


# --------------------------- PREDICTIONS ---------------------------
class PredictIn(BaseModel):
    question: str
    category: str = "Makroekonomi"


@api.post("/predictions")
async def create_prediction(payload: PredictIn, user=Depends(get_current_user)):
    rate_limit(f"predict:{user['user_id']}", 15)
    if not payload.question.strip():
        raise HTTPException(status_code=400, detail="Pertanyaan wajib diisi")
    settings = await load_settings(user["user_id"])
    try:
        market_ctx = await providers.fetch_prediction_context()
    except Exception as e:
        logger.warning("Snapshot prediksi gagal: %s", e)
        market_ctx = {"instruments": [], "etf_flows": [], "sosovalue_available": False}
    try:
        result = await ai.generate_prediction(payload.question.strip()[:2000], payload.category,
                                             settings, market_ctx)
    except Exception as e:
        logger.exception("Prediksi gagal")
        raise HTTPException(status_code=502, detail=f"AI gagal menghasilkan prediksi: {e}")
    doc = {"prediction_id": str(uuid.uuid4()), "user_id": user["user_id"],
           "question": payload.question.strip(), "category": payload.category,
           "result": result,
           "data_sources": {
               "instruments": [i.get("symbol") for i in market_ctx.get("instruments", [])],
               "sosovalue": market_ctx.get("sosovalue_available", False),
               "providers": market_ctx.get("providers"),
           },
           "created_at": datetime.now(timezone.utc)}
    await db.predictions.insert_one(dict(doc))
    return _clean(doc)


@api.get("/predictions")
async def list_predictions(limit: int = 30, user=Depends(get_current_user)):
    cur = db.predictions.find({"user_id": user["user_id"]}, {"_id": 0}).sort("created_at", -1).limit(limit)
    return {"items": [_clean(d) for d in await cur.to_list(length=limit)]}


@api.delete("/predictions/{prediction_id}")
async def delete_prediction(prediction_id: str, user=Depends(get_current_user)):
    await db.predictions.delete_one({"prediction_id": prediction_id, "user_id": user["user_id"]})
    return {"ok": True}


@api.get("/health")
async def health():
    return {"status": "ok", "time": datetime.now(timezone.utc).isoformat()}


app.include_router(api)


@app.on_event("startup")
async def startup():
    await db.users.create_index("user_id", unique=True)
    try:
        await db.users.drop_index("email_1")
    except Exception:
        pass
    await db.users.create_index("device_id", sparse=True)
    await db.user_sessions.create_index("session_token", unique=True)
    await db.user_settings.create_index("user_id", unique=True)
    await db.analyses.create_index("analysis_id", unique=True)
    await db.analyses.create_index([("user_id", 1), ("created_at", -1)])
    await db.analyses.create_index([("user_id", 1), ("market", 1), ("trade_result", 1)])
    await db.analyses.create_index([("user_id", 1), ("pair", 1)])
    await db.predictions.create_index([("user_id", 1), ("created_at", -1)])
    await db.trade_evaluations.create_index([("user_id", 1), ("created_at", -1)])
    await db.provider_logs.create_index([("user_id", 1), ("created_at", -1)])
    logger.info("ApexQuant backend siap.")
