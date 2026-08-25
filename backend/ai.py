import os
import json
import uuid
import logging
from emergentintegrations.llm.chat import LlmChat, UserMessage, FileContentWithMimeType

logger = logging.getLogger("ai")

EMERGENT_LLM_KEY = os.environ.get("EMERGENT_LLM_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.1-pro-preview")

PERSONA_BIAS = {
    "Standar (Elite Quant AI)": "Netral kuantitatif, tanpa bias emosional, murni statistik & struktur.",
    "Sulianto Indria Putra": "Disiplin ketat, jujur soal risiko, hindari over-leverage, tekankan pelajaran dari kegagalan.",
    "Timothy Ronald": "Agresif, berani ambil momentum, sangat memperhatikan narasi makro & sentimen kripto.",
    "Kalimasada": "Fokus rotasi likuiditas, data on-chain, dan price action teknikal mendalam.",
    "Rizky Aditama": "Momentum candle & price action forex, entry presisi pada konfirmasi candle.",
    "Goldwin": "Spesialis emas/XAU, sangat memperhatikan level psikologis dan reaksi harga terhadap news.",
    "Andy Senjaya": "Sistematis dan sabar, hanya entry saat struktur pasar terkonfirmasi berlapis.",
    "Andre Rizky": "Scalper presisi, sangat mengandalkan killzone sesi dan eksekusi cepat.",
    "Gabriel Rey": "Perspektif siklus market jangka panjang, on-chain dan makroekonomi.",
    "Andry Hakim": "Teknikal murni + probabilitas statistik, manajemen risiko sangat ketat.",
    "Yayin": "Sangat agresif, peka sentimen instan, momentum altcoin dan pergerakan whale.",
    "Felicia Putri Tjiasaka": "Edukatif dan fundamental-driven, jelaskan dengan bahasa sederhana serta tekankan risiko.",
    "Gema Goeyardi": "Chart pattern klasik, disiplin teknikal, dan psikologi trading.",
    "Sigit Purnomo": "Sistematis, backtest-driven, filter sinyal ketat, tolak setup low quality.",
}

SETUP_SCHEMA = """{
  "bias": "BUY | SELL | NEUTRAL",
  "pair": "string",
  "mode": "string",
  "target_pips": "string (harus sesuai rentang mode)",
  "entry": "number as string",
  "entry_zone": {"low": "string", "high": "string"},
  "stop_loss": "string",
  "take_profits": [{"label": "TP1", "price": "string", "pips": "string"}],
  "sl_pips": "string",
  "rr": "string contoh 1:2",
  "confidence": 0,
  "market_structure": "string",
  "market_condition": "Uptrend | Sideways | Downtrend",
  "area_buyer": "string (rentang harga zona demand)",
  "area_seller": "string (rentang harga zona supply)",
  "spike_detection": {"detected": true, "type": "News Spike | Liquidity Sweep | None", "detail": "string"},
  "technical_reasoning": "string, 3-6 kalimat",
  "fundamental_context": "string, 2-5 kalimat termasuk konteks news/ETF/on-chain",
  "session_impact": "string",
  "intermarket": "string",
  "invalidation": "string",
  "execution_note": "string",
  "risk_warning": "string"
}"""

PREDICT_SCHEMA = """{
  "summary": "string 3-6 kalimat",
  "market_impact": "string",
  "sentiment": "BULLISH | BEARISH | NEUTRAL",
  "relevant_assets": [{"symbol": "string", "impact": "string", "direction": "BULLISH|BEARISH|NEUTRAL"}],
  "confidence": 0,
  "scenarios": [{"name": "string", "probability": "string %", "description": "string"}],
  "direction_forecast": {
    "direction": "NAIK | TURUN | SIDEWAYS",
    "horizon": "string contoh: 1-3 hari ke depan",
    "narrative": "string, prediksi arah pergerakan berdasarkan data makro global, sentimen, dan news terkait sebelumnya",
    "key_levels": "string",
    "warning": "string peringatan pergerakan/volatilitas yang akan terbentuk beberapa waktu ke depan"
  },
  "risk_disclaimer": "string"
}"""


def _chat(system_message, session_id=None):
    return LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=session_id or f"apex-{uuid.uuid4().hex[:10]}",
        system_message=system_message,
    ).with_model("gemini", GEMINI_MODEL)


def _parse_json(text):
    if not text:
        raise ValueError("Respons AI kosong")
    t = text.strip()
    if t.startswith("```"):
        t = t.split("```")[1]
        if t.lstrip().lower().startswith("json"):
            t = t.lstrip()[4:]
    start, end = t.find("{"), t.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("Output AI bukan JSON valid")
    return json.loads(t[start:end + 1])


def build_system_message(settings, market):
    persona = settings.get("aiPersona") or "Standar (Elite Quant AI)"
    bias = PERSONA_BIAS.get(persona, "Netral kuantitatif.")
    methods = ", ".join(settings.get("methods") or [])
    return f"""Anda adalah ApexQuant Elite, mesin analisis trading institusional untuk {market}.

PERSONA AKTIF: {persona}
GAYA BERPIKIR PERSONA: {bias}
Persona di atas WAJIB mewarnai cara Anda membaca pasar, agresivitas setup, pemilihan entry, dan bahasa penjelasan.

METODE ANALISIS WAJIB DIPAKAI: {methods}
Metode-metode ini harus saling terintegrasi dengan persona. Sebutkan secara eksplisit metode mana yang memicu setup.

GAYA ANALISIS: {settings.get('analysisType')}
ATURAN:
- Jawab HANYA dengan JSON valid, tanpa teks lain, tanpa markdown fence.
- Bahasa Indonesia profesional namun mudah dipahami trader pemula.
- Level harga harus realistis relatif harga saat ini.
- Jangan pernah menyuruh user mengeksekusi order; ini analisis informasional.
- Wajib mengisi area_buyer, area_seller, market_condition, dan spike_detection.
"""


def build_setup_prompt(ctx):
    s = ctx["settings"]
    return f"""Buat satu setup trading terstruktur.

[PARAMETER]
Market: {ctx['market']}
Pair: {ctx['pair']}
Mode: {s.get('mode')} -> TARGET PIPS WAJIB dalam rentang {ctx['pips_range']}
Timeframe set: {', '.join(ctx['tfs'])}
Risk per trade: {s.get('risk')}
{'Leverage: ' + str(s.get('leverage')) + 'x' if ctx['market'] == 'FUTURES' else 'Lot size: ' + str(s.get('lotSize'))}
Target R:R: {s.get('rr')}
Jumlah TP: sampai {s.get('tpLevel')}

[DATA LIVE / KONTEKS]
{ctx['data_context']}

[DATA FUNDAMENTAL SOSOVALUE]
{ctx['soso_context']}

[TUGAS]
1. Tentukan bias BUY/SELL/NEUTRAL.
2. Tentukan entry, entry_zone, stop_loss, dan take_profits ({s.get('tpLevel')}), hitung pips setiap level.
3. Jarak TP terjauh harus konsisten dengan rentang target {ctx['pips_range']}.
4. Isi market_condition (Uptrend/Sideways/Downtrend), area_buyer, area_seller.
5. Isi spike_detection: apakah lonjakan terakhir adalah News Spike (ada rilis berita relevan) atau hanya Liquidity Sweep.
6. Jelaskan technical_reasoning, fundamental_context, session_impact, intermarket, invalidation, risk_warning.
7. confidence = integer 0-100.

Balas HANYA JSON dengan struktur:
{SETUP_SCHEMA}"""


async def generate_setup(ctx, image_paths=None):
    chat = _chat(build_system_message(ctx["settings"], ctx["market"]))
    files = []
    for p, mime in (image_paths or []):
        files.append(FileContentWithMimeType(file_path=p, mime_type=mime))
    text = build_setup_prompt(ctx)
    if files:
        text += ("\n\n[CHART SCREENSHOT]\nTerlampir 3 screenshot chart berurutan untuk timeframe "
                 f"{', '.join(ctx['tfs'])}. Baca struktur, likuiditas, dan level harga dari gambar tersebut.")
    msg = UserMessage(text=text, file_contents=files or None)
    raw = await chat.send_message(msg)
    return _parse_json(raw)


async def verify_setup(setup, indicators, pair):
    chat = _chat("Anda adalah Verifikator AI independen. Balas hanya JSON.")
    prompt = f"""Verifikasi konsistensi logis setup trading berikut untuk {pair}.

[INDIKATOR MATEMATIS AKTUAL]
{json.dumps(indicators or {}, ensure_ascii=False)}

[SETUP YANG DIUJI]
bias: {setup.get('bias')}
entry: {setup.get('entry')}
stop_loss: {setup.get('stop_loss')}
take_profits: {json.dumps(setup.get('take_profits'), ensure_ascii=False)}
market_condition: {setup.get('market_condition')}

Periksa: apakah arah, posisi SL/TP, dan kondisi pasar konsisten dengan indikator nyata?
Balas HANYA JSON: {{"verified": true/false, "score": 0-100, "reason": "maksimal 2 kalimat"}}"""
    try:
        raw = await chat.send_message(UserMessage(text=prompt))
        out = _parse_json(raw)
        return {"verified": bool(out.get("verified")), "score": out.get("score"),
                "reason": out.get("reason", ""), "verifier": f"Gemini ({GEMINI_MODEL})"}
    except Exception as e:
        logger.warning("Verifikasi gagal: %s", e)
        return {"verified": None, "reason": "Verifikasi sekunder tidak tersedia.", "verifier": "n/a"}


async def generate_prediction(question, category, settings, market_ctx=None):
    persona = settings.get("aiPersona") or "Standar (Elite Quant AI)"
    methods = ", ".join(settings.get("methods") or [])
    system = f"""Anda adalah ApexQuant Macro Desk. Persona aktif: {persona} ({PERSONA_BIAS.get(persona, '')}).
Metode analisis yang mewarnai sudut pandang: {methods}.
Jawab HANYA JSON valid tanpa markdown, dalam Bahasa Indonesia."""

    ctx = market_ctx or {}
    instruments = json.dumps(ctx.get("instruments", []), ensure_ascii=False)
    etf = json.dumps(ctx.get("etf_flows", []), ensure_ascii=False)[:2500]
    prompt = f"""Kategori analisis: {category}
Pertanyaan pengguna: {question}

[DATA PASAR LIVE — {ctx.get('providers', 'TwelveData, Binance/Bitget, Sosovalue')}]
Snapshot H4 lintas aset (harga, perubahan, RSI, EMA20/50, kondisi, swing):
{instruments}

[ALIRAN ETF & ON-CHAIN — SOSOVALUE]
tersedia: {ctx.get('sosovalue_available')}
{etf}

Gunakan angka pada data live di atas sebagai dasar kuantitatif; sebutkan level dan angka konkret
(harga, RSI, aliran dana ETF) di dalam summary, market_impact, dan direction_forecast.
Lakukan analisis berbasis data makro global, sentimen pasar, dan berita historis relevan yang masih berkaitan.
Wajib mengisi direction_forecast: prediksi arah pergerakan yang kemungkinan besar terjadi,
horizon waktu, level kunci, dan peringatan pergerakan/volatilitas beberapa waktu ke depan.

Balas HANYA JSON dengan struktur:
{PREDICT_SCHEMA}"""
    chat = _chat(system)
    raw = await chat.send_message(UserMessage(text=prompt))
    return _parse_json(raw)


async def evaluate_loss(analysis, note):
    chat = _chat("Anda adalah mentor trading yang melakukan post-mortem jujur. Balas hanya JSON.")
    prompt = f"""Trade berikut berakhir LOSS. Lakukan post-mortem.

[SETUP AWAL]
{json.dumps(analysis.get('setup', {}), ensure_ascii=False)[:4000]}

[CATATAN PENGGUNA]
{note or '-'}

Balas HANYA JSON:
{{"root_cause": "string", "structural_error": "string", "execution_error": "string",
  "market_context": "string", "lessons": ["string"], "improvement_plan": ["string"],
  "avoidable": true/false, "verdict": "string singkat"}}"""
    raw = await chat.send_message(UserMessage(text=prompt))
    return _parse_json(raw)
