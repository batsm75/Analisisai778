"""AI service: Gemini via emergentintegrations (output narasi Bahasa Indonesia)."""
import os
import json
import re
import uuid
from typing import List, Optional, Dict, Any
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

EMERGENT_LLM_KEY = os.environ["EMERGENT_LLM_KEY"]

GEMINI_MODEL = "gemini-2.5-pro"
GEMINI_FLASH = "gemini-2.5-flash"

LANG_RULE = """ATURAN BAHASA (WAJIB DIPATUHI):
- Tulis SEMUA narasi, penjelasan, dan alasan dalam Bahasa Indonesia yang profesional dan lugas.
- Pertahankan istilah teknis trading dalam bahasa Inggris: BUY, SELL, NEUTRAL, entry, stop loss, take profit, break of structure, CHoCH, order block, FVG, liquidity, imbalance, SMC, ICT, Wyckoff, Elliott, EMA, RSI, MACD, ATR, support, resistance, bullish, bearish, breakout, pullback, volume profile.
- Nilai enum di JSON (bias, sentiment, momentum, dll) tetap huruf besar bahasa Inggris."""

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
    "Balas HANYA dengan JSON valid. " + LANG_RULE
)

def _extract_json(text: str) -> Dict[str, Any]:
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        return json.loads(m.group(1))
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        return json.loads(m.group(0))
    raise ValueError("Tidak ada JSON pada respons AI")


async def gemini_generate_setup(
    prompt: str,
    images_b64: Optional[List[str]] = None,
    system: Optional[str] = None,
) -> Dict[str, Any]:
    chat = (LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"apex-{uuid.uuid4().hex[:8]}",
        system_message=system or SETUP_SYSTEM,
    ).with_model("gemini", GEMINI_MODEL))

    file_contents = []
    if images_b64:
        for b64 in images_b64:
            if b64.startswith("data:"):
                b64 = b64.split(",", 1)[1]
            file_contents.append(ImageContent(image_base64=b64))

    msg = UserMessage(text=prompt, file_contents=file_contents if file_contents else None)
    resp = await chat.send_message(msg)
    return _extract_json(resp)


async def gemini_generate_json(prompt: str, system: Optional[str] = None, fast: bool = False) -> Dict[str, Any]:
    chat = (LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"apex-{uuid.uuid4().hex[:8]}",
        system_message=system or ("Anda adalah ApexQuant. Balas HANYA JSON valid tanpa prosa. " + LANG_RULE),
    ).with_model("gemini", GEMINI_FLASH if fast else GEMINI_MODEL))
    resp = await chat.send_message(UserMessage(text=prompt))
    return _extract_json(resp)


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

    q_block = ""
    if quote:
        q_block = f"\n\nQUOTE TERKINI: {json.dumps(quote, indent=2)}"

    on_block = ""
    if onchain:
        on_block = f"\n\nDATA ON-CHAIN / ETF (Sosovalue):\n{json.dumps(onchain, indent=2)[:2000]}"

    img_block = ""
    if upload_note:
        img_block = (
            f"\n\nUser mengunggah 1-3 screenshot chart (timeframe yang relevan untuk mode {mode}: {tf_text}). "
            "Baca chart dengan teliti - identifikasi struktur (HH/HL/LH/LL, BOS/CHoCH), liquidity, order block, FVG, "
            "dan konfluensi price action."
        )

    return f"""PERMINTAAN ANALISIS - ApexQuant Elite Terminal

Market: {market.upper()}
Pair: {pair}
Mode Trading: {mode}
Timeframe wajib dianalisis: {tf_text}
Persona AI: {persona}
Metode Analisis: {", ".join(methods)}
Target R:R: {rr_ratio}
Jumlah TP: {tp_levels}
Risk %: {risk_percent}
Leverage: {leverage}x{ind_block}{q_block}{on_block}{img_block}

TUGAS:
Hasilkan SATU trading setup berkualitas tinggi dan actionable dengan pendekatan top-down multi-timeframe
(timeframe terbesar untuk bias/struktur, timeframe terkecil untuk timing entry).
Jelaskan secara eksplisit kondisi tiap timeframe ({tf_text}) di dalam technical_reasoning.
Bersikap tegas namun jujur - jika struktur tidak jelas, keluarkan NEUTRAL dan jelaskan alasannya.
Gunakan data yang diberikan; jangan mengarang angka.
Entry, stop loss, dan take profit harus konsisten satu sama lain serta mencerminkan target R:R (toleransi +-20%).

Balas dengan JSON KETAT sesuai skema:
{SETUP_JSON_SCHEMA}

ATURAN KRITIS:
- Keluarkan HANYA objek JSON, tanpa prosa tambahan.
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
{json.dumps(setup, indent=2)}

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
