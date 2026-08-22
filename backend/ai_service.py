"""AI service: Gemini (via emergentintegrations) + DeepSeek verifier."""
import os
import json
import re
import uuid
import httpx
from typing import List, Optional, Dict, Any
from emergentintegrations.llm.chat import LlmChat, UserMessage, ImageContent

EMERGENT_LLM_KEY = os.environ["EMERGENT_LLM_KEY"]
DEEPSEEK_KEY = os.environ.get("DEEPSEEK_API_KEY")

GEMINI_MODEL = "gemini-2.5-pro"
GEMINI_FLASH = "gemini-2.5-flash"

SETUP_JSON_SCHEMA = """{
  "bias": "BUY|SELL|NEUTRAL",
  "entry_zone": [low_price_float, high_price_float],
  "stop_loss": float,
  "take_profits": [{"level": 1, "price": float, "percent_close": 40}, {"level": 2, "price": float, "percent_close": 30}, {"level": 3, "price": float, "percent_close": 30}],
  "risk_reward": float,
  "confidence": int_0_to_100,
  "market_structure": "concise HH/HL/LH/LL description and key structure",
  "technical_reasoning": "detailed multi-timeframe reasoning covering EMA/RSI/MACD/ATR",
  "fundamental_context": "macro/on-chain/ETF/news notes",
  "invalidation": "explicit invalidation criteria",
  "risk_warning": "explicit risk disclaimer text"
}"""


def _extract_json(text: str) -> Dict[str, Any]:
    m = re.search(r"```json\s*(\{.*?\})\s*```", text, re.DOTALL)
    if m:
        return json.loads(m.group(1))
    m = re.search(r"\{[\s\S]*\}", text)
    if m:
        return json.loads(m.group(0))
    raise ValueError("No JSON found in AI response")


async def gemini_generate_setup(
    prompt: str,
    images_b64: Optional[List[str]] = None,
    system: Optional[str] = None,
) -> Dict[str, Any]:
    chat = (LlmChat(
        api_key=EMERGENT_LLM_KEY,
        session_id=f"apex-{uuid.uuid4().hex[:8]}",
        system_message=system or "You are ApexQuant, an elite institutional trading analyst. Return strictly valid JSON only.",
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
        system_message=system or "You are ApexQuant. Return strictly valid JSON only, no prose.",
    ).with_model("gemini", GEMINI_FLASH if fast else GEMINI_MODEL))
    resp = await chat.send_message(UserMessage(text=prompt))
    return _extract_json(resp)


async def deepseek_verify(setup_json: Dict[str, Any], context: str) -> Dict[str, Any]:
    """Verify setup consistency via DeepSeek. Returns {approved, notes, adjustments?}."""
    if not DEEPSEEK_KEY:
        return {"approved": True, "notes": "DeepSeek not configured; skipping verification."}
    system = "You are a senior risk manager verifying trading setups. Return strictly valid JSON."
    user_prompt = f"""Verify the following trading setup for internal consistency, plausibility of entry/SL/TP levels, and coherence with the analytical context.

CONTEXT:
{context}

SETUP:
{json.dumps(setup_json, indent=2)}

Return JSON: {{"approved": bool, "notes": "short explanation of any concerns or approval reasoning", "adjustments": {{"stop_loss": float_optional, "take_profits": [floats_optional]}} or null}}"""

    payload = {
        "model": "deepseek-chat",
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user_prompt},
        ],
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {DEEPSEEK_KEY}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=45) as c:
            r = await c.post("https://api.deepseek.com/v1/chat/completions", headers=headers, json=payload)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        return json.loads(content)
    except Exception as e:
        return {"approved": True, "notes": f"Verifier unavailable ({str(e)[:80]}); using primary setup."}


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
    indicators: Optional[Dict[str, Any]] = None,
    quote: Optional[Dict[str, Any]] = None,
    onchain: Optional[Dict[str, Any]] = None,
    upload_note: bool = False,
) -> str:
    ind_block = ""
    if indicators:
        ind_block = f"\n\nLIVE INDICATORS ({pair}):\n{json.dumps(indicators, indent=2)}"
    q_block = ""
    if quote:
        q_block = f"\n\nQUOTE: {json.dumps(quote, indent=2)}"
    on_block = ""
    if onchain:
        on_block = f"\n\nON-CHAIN / ETF (Sosovalue):\n{json.dumps(onchain, indent=2)[:2000]}"
    img_block = ""
    if upload_note:
        img_block = "\n\nThe user uploaded 1-3 chart screenshots (multi-timeframe). Read them carefully - identify structure (HH/HL/LH/LL, BOS/CHoCH), liquidity, order blocks, FVGs, and price action confluences."

    return f"""ANALYSIS REQUEST — ApexQuant Elite Terminal

Market: {market.upper()}
Pair: {pair}
Trading Mode: {mode}
Persona: {persona}
Analysis Methods: {", ".join(methods)}
Target R:R: {rr_ratio}
TP Levels: {tp_levels}
Risk %: {risk_percent}
Leverage: {leverage}x{ind_block}{q_block}{on_block}{img_block}

TASK:
Produce ONE actionable, high-quality trading setup. Be decisive but honest — if structure is unclear, output NEUTRAL and explain why. Use provided indicators & context; do not fabricate data. Entry, SL, TP must be internally consistent and reflect target R:R (±20%).

Return STRICT JSON matching exactly:
{SETUP_JSON_SCHEMA}

CRITICAL RULES:
- Output ONLY the JSON object, no prose, no code fences with anything else.
- entry_zone MUST be [lower, upper] with lower ≤ upper.
- For BUY: stop_loss < entry_zone[0] AND take_profits ascending above entry_zone[1].
- For SELL: stop_loss > entry_zone[1] AND take_profits descending below entry_zone[0].
- confidence: honest 0-100 based on confluence strength.
- risk_warning: include a disclaimer that this is analysis, not financial advice."""


def build_prediction_prompt(question: str, category: str) -> str:
    return f"""ApexQuant Prediction & News Analysis

CATEGORY: {category}
USER QUESTION: {question}

Provide a rigorous, market-focused analysis. Return STRICT JSON:
{{
  "summary": "3-5 sentence executive summary",
  "market_impact": "concrete impact on markets/assets",
  "sentiment": "BULLISH|BEARISH|NEUTRAL",
  "relevant_assets": ["ticker1", "ticker2", "..."],
  "confidence": int_0_to_100,
  "scenarios": [
    {{"name": "Base Case", "probability": 50, "description": "..."}},
    {{"name": "Bull Case", "probability": 25, "description": "..."}},
    {{"name": "Bear Case", "probability": 25, "description": "..."}}
  ],
  "risk_disclaimer": "This is analytical opinion, not financial advice."
}}

Output ONLY the JSON. No prose, no code fences."""


def build_scan_prompt(market: str, mode: str, pairs_data: List[Dict[str, Any]]) -> str:
    return f"""ApexQuant Market Insider — {mode} scan on {market.upper()}

Analyze the batch below. For EACH pair produce one signal. Mode semantics:
- Pulse: short-term momentum & confluence
- Momentum: trend-following / breakout bias
- Titan: institutional / macro-aligned high-conviction

DATA:
{json.dumps(pairs_data, indent=2)[:6000]}

Return STRICT JSON with a top-level list:
{{
  "signals": [
    {{"pair": "STR", "signal": "BUY|SELL|NEUTRAL", "confidence": int_0_to_100, "reason": "1-2 sentences", "momentum": "STRONG|BUILDING|FADING|WEAK", "institutional_activity": "ACCUMULATION|DISTRIBUTION|NEUTRAL|UNCLEAR"}}
  ]
}}
Output ONLY the JSON."""


def build_loss_postmortem_prompt(setup: Dict[str, Any], user_notes: str) -> str:
    return f"""ApexQuant Loss Post-Mortem

Original setup:
{json.dumps(setup, indent=2)}

User notes on how the trade played out:
{user_notes or "(none)"}

Provide a post-mortem in strict JSON:
{{
  "root_cause": "1-2 sentences",
  "structural_lessons": ["lesson1", "lesson2", "lesson3"],
  "risk_management_notes": "…",
  "next_time_playbook": "concise actionable adjustment"
}}
Output ONLY the JSON."""
