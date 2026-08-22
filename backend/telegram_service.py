"""Telegram notification service for Titan-mode high-conviction signals."""
import os
import logging
import asyncio
import httpx
from typing import Optional, Dict, Any, List

logger = logging.getLogger("apexquant.telegram")

TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
BASE_URL = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}" if TELEGRAM_BOT_TOKEN else None

# In-memory dedup: user_id -> {pair -> last_sent_ts}
_last_sent: Dict[str, Dict[str, float]] = {}
DEDUP_WINDOW_SEC = 30 * 60  # don't re-alert same pair for 30 min


async def send_message(chat_id: str, text: str, parse_mode: str = "MarkdownV2") -> bool:
    if not BASE_URL or not chat_id:
        return False
    payload = {"chat_id": chat_id, "text": text, "parse_mode": parse_mode, "disable_web_page_preview": True}
    try:
        async with httpx.AsyncClient(timeout=15) as c:
            r = await c.post(f"{BASE_URL}/sendMessage", json=payload)
        if r.status_code != 200:
            logger.warning(f"Telegram send failed {r.status_code}: {r.text[:200]}")
            return False
        return True
    except Exception as e:
        logger.warning(f"Telegram error: {e}")
        return False


def _md_escape(s: str) -> str:
    if s is None:
        return ""
    # Escape backslash FIRST, then reserved MarkdownV2 chars (order matters!)
    s = s.replace("\\", "\\\\")
    for ch in r"_*[]()~`>#+-=|{}.!":
        s = s.replace(ch, f"\\{ch}")
    return s


def format_signal_alert(signal: Dict[str, Any]) -> str:
    arrow = "🟢" if signal["signal"] == "BUY" else ("🔴" if signal["signal"] == "SELL" else "⚪️")
    price = _md_escape(f"{signal['price']:,.4f}")
    chg = _md_escape(f"{signal['change_24h']:+.2f}%")
    conf = signal["confidence"]
    reason = _md_escape((signal.get("reason") or "")[:220])
    momentum = _md_escape(signal.get("momentum", ""))
    flow = _md_escape(signal.get("institutional_activity", ""))
    pair = _md_escape(signal["pair"])
    mode = _md_escape(signal.get("mode", "Titan"))
    return (
        f"{arrow} *APEXQUANT TITAN ALERT*\n"
        f"`{pair}` \\| *{signal['signal']}* \\| conf `{conf}%`\n"
        f"Price: `{price}`  \\({chg}\\)\n"
        f"Momentum: _{momentum}_  Flow: _{flow}_\n"
        f"\n{reason}\n"
        f"\n_Analysis only \\— not financial advice_"
    )


async def maybe_dispatch_alerts(
    user_id: str,
    chat_id: Optional[str],
    enabled: bool,
    threshold: int,
    favorite_pairs: List[str],
    signals: List[Dict[str, Any]],
    mode: str,
) -> int:
    """Send alerts for Titan-mode high-confidence BUY/SELL signals on favourite pairs."""
    if not enabled or not chat_id or mode != "Titan" or not signals:
        return 0
    import time
    now = time.time()
    user_last = _last_sent.setdefault(user_id, {})
    sent = 0
    fav_set = {p.upper() for p in (favorite_pairs or [])}
    tasks = []
    for s in signals:
        if s.get("signal") not in ("BUY", "SELL"):
            continue
        if s.get("confidence", 0) < threshold:
            continue
        pair = s.get("pair", "").upper()
        if fav_set and pair not in fav_set:
            continue
        last = user_last.get(pair, 0)
        if now - last < DEDUP_WINDOW_SEC:
            continue
        user_last[pair] = now
        tasks.append(send_message(chat_id, format_signal_alert(s)))
        sent += 1
    if tasks:
        await asyncio.gather(*tasks, return_exceptions=True)
    return sent


async def send_test_message(chat_id: str) -> bool:
    text = (
        "✅ *ApexQuant Terminal connected*\n"
        "You will receive Titan\\-mode alerts on your favourite pairs when confidence is ≥ threshold\\."
    )
    return await send_message(chat_id, text)
