"""AI service ApexQuant.

Primer  : Gemini REST API (API key milik user) - text + vision, JSON mode.
Fallback: Gemini model kedua, lalu DeepSeek (text-only) bila Gemini gagal/kuota.
Semua narasi keluaran Bahasa Indonesia; istilah teknis trading tetap Inggris.
"""
import os
import json
import re
import base64
import logging
import asyncio
from typing import List, Optional, Dict, Any, Tuple

import httpx
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent / ".env")

logger = logging.getLogger("apexquant.ai")

GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.6-flash")
GEMINI_FALLBACK_MODEL = os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-3.1-flash-lite")
DEEPSEEK_API_KEY = os.environ.get("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.environ.get("DEEPSEEK_MODEL", "deepseek-v4-flash")

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
DEEPSEEK_URL = "https://api.deepseek.com/chat/completions"

MAX_OUTPUT_TOKENS = 8192

LANG_RULE = """ATURAN BAHASA (WAJIB DIPATUHI):
- Tulis SEMUA narasi, penjelasan, dan alasan dalam Bahasa Indonesia yang profesional dan lugas.
- Pertahankan istilah teknis trading dalam bahasa Inggris: BUY, SELL, NEUTRAL, entry, stop loss, take profit, break of structure, CHoCH, order block, FVG, liquidity, imbalance, SMC, ICT, Wyckoff, Elliott, EMA, RSI, MACD, ATR, support, resistance, bullish, bearish, breakout, pullback, volume profile.
- Nilai enum di JSON (bias, sentiment, dll) tetap huruf besar bahasa Inggris."""

SETUP_JSON_SCHEMA = """{
  "bias": "BUY|SELL|NEUTRAL",
  "entry_zone": [low_price_float, high_price_float],
  "stop_loss": float,
  "take_profits": [{"level": 1, "price": float, "percent_close": 40}, {"level": 2, "price": float, "percent_close": 30}, {"level": 3, "price": float, "percent_close": 30}],
  "risk_reward": float,
  "confidence": int_0_to_100,
  "market_structure": "deskripsi ringkas struktur (HH/HL/LH/LL, BOS/CHoCH) dalam Bahasa Indonesia",
  "technical_reasoning": "alasan teknis multi-timeframe yang detail (EMA/RSI/MACD/ATR + price action) dalam Bahasa Indonesia",
  "fundamental_context": "konteks makro/on-chain/ETF/berita dalam Bahasa Indonesia",
  "invalidation": "kriteria invalidasi eksplisit dalam Bahasa Indonesia",
  "risk_warning": "disclaimer risiko dalam Bahasa Indonesia"
}"""

SETUP_SYSTEM = (
    "Anda adalah ApexQuant, analis trading institusional elite untuk crypto futures dan forex. "
    "Balas HANYA dengan JSON valid (JSON only). " + LANG_RULE
)

JSON_SYSTEM = "Anda adalah ApexQuant. Balas HANYA dengan JSON valid (JSON only), tanpa prosa. " + LANG_RULE


class AIRetryable(Exception):
    """Error sementara (429/5xx/timeout/truncated) -> boleh fallback ke model lain."""


class AIFatal(Exception):
    """Error permanen (key salah, request invalid) -> jangan fallback diam-diam."""


def _clean_b64(value: str) -> str:
    return value.split(",", 1)[1] if value.startswith("data:") else value


def _extract_json(text: str) -> Dict[str, Any]:
    text = (text or "").strip()
    if not text:
        raise AIRetryable("Respons AI kosong")
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        text = m.group(1)
    try:
        obj = json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}", text)
        if not m:
            raise AIRetryable("Respons AI bukan JSON")
        try:
            obj = json.loads(m.group(0))
        except json.JSONDecodeError as e:
            raise AIRetryable(f"JSON AI tidak valid: {str(e)[:80]}")
    if not isinstance(obj, dict):
        raise AIRetryable("JSON AI harus berupa objek")
    return obj


# --------------------------- Gemini ---------------------------
async def _gemini_generate(model: str, prompt: str, system: str,
                           images_b64: Optional[List[str]] = None) -> str:
    if not GOOGLE_API_KEY:
        raise AIFatal("GOOGLE_API_KEY belum dikonfigurasi")

    parts: List[Dict[str, Any]] = []
    for b64 in (images_b64 or []):
        raw_b64 = _clean_b64(b64)
        try:
            raw = base64.b64decode(raw_b64, validate=True)
        except Exception:
            raise AIFatal("Gambar base64 tidak valid")
        if len(raw) > 15 * 1024 * 1024:
            raise AIFatal("Ukuran gambar terlalu besar (maks 15MB)")
        parts.append({"inline_data": {"mime_type": "image/png", "data": raw_b64}})
    parts.append({"text": f"{system}\n\n{prompt}"})

    body = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.2,
            "maxOutputTokens": MAX_OUTPUT_TOKENS,
        },
    }
    try:
        async with httpx.AsyncClient(timeout=180) as c:
            r = await c.post(
                GEMINI_URL.format(model=model),
                headers={"x-goog-api-key": GOOGLE_API_KEY, "content-type": "application/json"},
                json=body,
            )
    except (httpx.TimeoutException, httpx.TransportError) as e:
        raise AIRetryable(f"Koneksi Gemini gagal: {type(e).__name__}")

    if r.status_code in (429, 500, 502, 503, 504):
        msg = ""
        try:
            msg = str((r.json().get("error") or {}).get("message", ""))[:160]
        except Exception:
            pass
        raise AIRetryable(f"Gemini {r.status_code}: {msg or 'layanan sibuk/kuota'}")
    if r.status_code == 404:
        raise AIRetryable(f"Model {model} tidak tersedia")
    if r.status_code >= 400:
        detail = ""
        try:
            detail = str((r.json().get("error") or {}).get("message", ""))[:200]
        except Exception:
            detail = r.text[:200]
        raise AIFatal(f"Gemini {r.status_code}: {detail}")

    data = r.json()
    cands = data.get("candidates") or []
    if not cands:
        raise AIRetryable("Gemini tidak mengembalikan kandidat (kemungkinan diblokir filter)")
    cand = cands[0]
    text = "".join(p.get("text", "") for p in (cand.get("content", {}).get("parts") or []))
    if not text:
        raise AIRetryable(f"Gemini balasan kosong (finish={cand.get('finishReason')})")
    if cand.get("finishReason") == "MAX_TOKENS":
        raise AIRetryable("Gemini terpotong (MAX_TOKENS)")
    return text


# --------------------------- DeepSeek ---------------------------
async def _deepseek_generate(prompt: str, system: str, has_images: bool = False) -> str:
    if not DEEPSEEK_API_KEY:
        raise AIRetryable("DEEPSEEK_API_KEY belum dikonfigurasi")
    user_content = prompt
    if has_images:
        user_content += (
            "\n\nCATATAN: analisis gambar tidak tersedia pada mesin cadangan ini. "
            "Buat analisis berbasis konteks yang diberikan dan sebutkan keterbatasan ini pada technical_reasoning."
        )
    body = {
        "model": DEEPSEEK_MODEL,
        "messages": [
            {"role": "system", "content": system + " Balas dalam format JSON."},
            {"role": "user", "content": user_content},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.2,
        "max_tokens": 4096,
    }
    try:
        async with httpx.AsyncClient(timeout=180) as c:
            r = await c.post(
                DEEPSEEK_URL,
                headers={"Authorization": f"Bearer {DEEPSEEK_API_KEY}", "content-type": "application/json"},
                json=body,
            )
    except (httpx.TimeoutException, httpx.TransportError) as e:
        raise AIRetryable(f"Koneksi DeepSeek gagal: {type(e).__name__}")

    if r.status_code >= 400:
        detail = ""
        try:
            detail = str((r.json().get("error") or {}).get("message", ""))[:160]
        except Exception:
            detail = r.text[:160]
        raise AIRetryable(f"DeepSeek {r.status_code}: {detail}")
    try:
        return r.json()["choices"][0]["message"]["content"]
    except Exception:
        raise AIRetryable("Format respons DeepSeek tidak dikenali")


# --------------------------- Orkestrasi ---------------------------
async def generate_json_with_fallback(
    prompt: str,
    system: Optional[str] = None,
    images_b64: Optional[List[str]] = None,
) -> Tuple[Dict[str, Any], Dict[str, str]]:
    """Coba Gemini (2 model) lalu DeepSeek. Mengembalikan (data, meta)."""
    system = system or JSON_SYSTEM
    errors: List[str] = []

    for idx, model in enumerate([GEMINI_MODEL, GEMINI_FALLBACK_MODEL]):
        if not model:
            continue
        try:
            text = await _gemini_generate(model, prompt, system, images_b64)
            return _extract_json(text), {"provider": "gemini", "model": model}
        except AIFatal as e:
            logger.error(f"Gemini fatal ({model}): {e}")
            errors.append(str(e))
            break
        except AIRetryable as e:
            logger.warning(f"Gemini retryable ({model}): {e}")
            errors.append(str(e))
            if idx == 0:
                await asyncio.sleep(1.5)
            continue

    try:
        text = await _deepseek_generate(prompt, system, has_images=bool(images_b64))
        return _extract_json(text), {"provider": "deepseek", "model": DEEPSEEK_MODEL}
    except (AIRetryable, AIFatal) as e:
        errors.append(str(e))

    raise RuntimeError("Semua mesin AI gagal. " + " | ".join(errors[-3:]))


async def gemini_generate_setup(prompt: str, images_b64: Optional[List[str]] = None):
    return await generate_json_with_fallback(prompt, system=SETUP_SYSTEM, images_b64=images_b64)


async def gemini_generate_json(prompt: str, system: Optional[str] = None, fast: bool = True):
    return await generate_json_with_fallback(prompt, system=system or JSON_SYSTEM)


async def ai_health() -> Dict[str, Any]:
    """Cek cepat ketersediaan mesin AI (dipakai endpoint diagnostik)."""
    out: Dict[str, Any] = {"gemini_model": GEMINI_MODEL, "gemini_fallback": GEMINI_FALLBACK_MODEL,
                           "deepseek_model": DEEPSEEK_MODEL}
    try:
        await _gemini_generate(GEMINI_MODEL, 'Balas {"ok":true}', JSON_SYSTEM)
        out["gemini"] = "ok"
    except Exception as e:
        out["gemini"] = f"error: {str(e)[:160]}"
    try:
        await _deepseek_generate('Balas {"ok":true}', JSON_SYSTEM)
        out["deepseek"] = "ok"
    except Exception as e:
        out["deepseek"] = f"error: {str(e)[:160]}"
    return out


# --------------------------- Prompt builders ---------------------------
def build_setup_prompt(
    market: str,
    pair: str,
    mode: str,
    persona: str,
    methods: List[str],
    rr_ratio: float,
    tp_levels: int,
    risk_percent: float,
    leverage: int,
    timeframe_labels: Optional[List[str]] = None,
    indicators_by_tf: Optional[Dict[str, Any]] = None,
    quote: Optional[Dict[str, Any]] = None,
    onchain: Optional[Dict[str, Any]] = None,
    upload_note: bool = False,
) -> str:
    tf_text = ", ".join(timeframe_labels or []) or "-"

    ind_block = ""
    if indicators_by_tf:
        parts = []
        for label, ind in indicators_by_tf.items():
            parts.append(f"[{label}]\n{json.dumps(ind, indent=2)}")
        ind_block = f"\n\nDATA INDIKATOR LIVE MULTI-TIMEFRAME ({pair}):\n" + "\n\n".join(parts)

    q_block = f"\n\nQUOTE TERKINI: {json.dumps(quote, indent=2)}" if quote else ""
    on_block = f"\n\nDATA ON-CHAIN / ETF (Sosovalue):\n{json.dumps(onchain, indent=2)[:2000]}" if onchain else ""

    img_block = ""
    if upload_note:
        img_block = (
            f"\n\nUser mengunggah 1-3 screenshot chart (timeframe relevan untuk mode {mode}: {tf_text}). "
            "Baca chart dengan teliti - identifikasi struktur (HH/HL/LH/LL, BOS/CHoCH), liquidity, order block, FVG, "
            "dan konfluensi price action."
        )

    return f"""PERMINTAAN ANALISIS - ApexQuant Elite Terminal

Market: {market.upper()}
Pair: {pair}
Mode Trading: {mode}
Timeframe wajib dianalisis: {tf_text}
Persona AI: {persona}
Metode Analisis (fokus): {", ".join(methods)}
Target R:R: {rr_ratio}
Jumlah TP: {tp_levels}
Risk %: {risk_percent}
Leverage: {leverage}x{ind_block}{q_block}{on_block}{img_block}

TUGAS:
Hasilkan SATU trading setup berkualitas tinggi dan actionable dengan pendekatan top-down multi-timeframe
(timeframe terbesar untuk bias/struktur, timeframe terkecil untuk timing entry).
Jelaskan secara eksplisit kondisi tiap timeframe ({tf_text}) di dalam technical_reasoning.
Terapkan metode analisis yang dipilih user di atas.
Bersikap tegas namun jujur - jika struktur tidak jelas, keluarkan NEUTRAL dan jelaskan alasannya.
Gunakan data yang diberikan; jangan mengarang angka.
Entry, stop loss, dan take profit harus konsisten satu sama lain serta mencerminkan target R:R (toleransi +-20%).

Balas dengan JSON KETAT sesuai skema:
{SETUP_JSON_SCHEMA}

ATURAN KRITIS:
- Keluarkan HANYA objek JSON, tanpa prosa tambahan.
- bias HARUS salah satu dari: BUY, SELL, NEUTRAL (huruf besar).
- entry_zone WAJIB [lower, upper] dengan lower <= upper.
- Untuk BUY: stop_loss < entry_zone[0] DAN take_profits naik di atas entry_zone[1].
- Untuk SELL: stop_loss > entry_zone[1] DAN take_profits menurun di bawah entry_zone[0].
- confidence: jujur 0-100 sesuai kekuatan konfluensi.
- risk_warning: sertakan disclaimer bahwa ini analisis, bukan saran keuangan.
{LANG_RULE}"""


def build_prediction_prompt(question: str, category: str) -> str:
    return f"""ApexQuant - Prediksi & Analisis Berita

KATEGORI: {category}
PERTANYAAN USER: {question}

Berikan analisis yang tajam dan berorientasi pasar. Balas dengan JSON KETAT:
{{
  "summary": "ringkasan eksekutif 3-5 kalimat (Bahasa Indonesia)",
  "market_impact": "dampak konkret ke pasar/aset (Bahasa Indonesia)",
  "sentiment": "BULLISH|BEARISH|NEUTRAL",
  "relevant_assets": ["ticker1", "ticker2"],
  "confidence": int_0_to_100,
  "scenarios": [
    {{"name": "Base Case", "probability": 50, "description": "... (Bahasa Indonesia)"}},
    {{"name": "Bull Case", "probability": 25, "description": "..."}},
    {{"name": "Bear Case", "probability": 25, "description": "..."}}
  ],
  "risk_disclaimer": "Ini opini analitis, bukan saran keuangan."
}}

Keluarkan HANYA JSON. Tanpa prosa, tanpa code fence.
{LANG_RULE}"""


def build_loss_postmortem_prompt(setup: Dict[str, Any], user_notes: str) -> str:
    return f"""ApexQuant - Post-Mortem Kerugian

Setup awal:
{json.dumps(setup, indent=2, ensure_ascii=False)[:4000]}

Catatan user tentang jalannya trade:
{user_notes or "(tidak ada)"}

Berikan post-mortem dalam JSON ketat:
{{
  "root_cause": "1-2 kalimat (Bahasa Indonesia)",
  "structural_lessons": ["pelajaran 1", "pelajaran 2", "pelajaran 3"],
  "risk_management_notes": "catatan manajemen risiko",
  "next_time_playbook": "penyesuaian konkret untuk trade berikutnya"
}}
Keluarkan HANYA JSON.
{LANG_RULE}"""
