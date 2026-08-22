"""Konstanta bersama ApexQuant."""
from typing import List, Tuple

# Label tampilan -> timeframe provider
MODE_TIMEFRAMES = {
    "Scalping": [("M5", "5m"), ("M15", "15m"), ("M30", "30m")],
    "Intraday": [("M15", "15m"), ("H1", "1h"), ("H4", "4h")],
    "Swing": [("H1", "1h"), ("H4", "4h"), ("D1", "1d")],
}

CHART_INTERVAL_BY_MODE = {"Scalping": "15", "Intraday": "60", "Swing": "240"}


def timeframes_for_mode(mode: str) -> List[Tuple[str, str]]:
    return MODE_TIMEFRAMES.get(mode, MODE_TIMEFRAMES["Intraday"])


def tf_labels_for_mode(mode: str) -> List[str]:
    return [lbl for lbl, _ in timeframes_for_mode(mode)]
