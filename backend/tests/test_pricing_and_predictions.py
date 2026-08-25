"""Iteration 4 — Pricing rounding + prediction snapshot integration tests.

Budget-aware: does at most 2 live analyses (1 FX + 1 crypto) and 2 predictions.
"""
import os
import sys
import time

import pytest
import requests

sys.path.insert(0, "/app/backend")
from pricing import round_half_up, decimals_for, normalize_setup_prices  # noqa: E402

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    with open("/app/frontend/.env") as fh:
        for line in fh:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE = line.split("=", 1)[1].strip().rstrip("/")
                break

TOKEN = "test_session_apex_001"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
AI_TIMEOUT = 200


# =============== 1. UNIT: round_half_up + decimals_for ===============
class TestRoundHalfUp:
    @pytest.mark.parametrize("value,expected", [
        (4679.49, 4679),
        (4679.50, 4680),
        (4679.65, 4680),
        (77140.32, 77140),
        (7140.78, 7141),
        (2678.5, 2679),   # NOT banker's rounding (would give 2678)
        (2677.5, 2678),
    ])
    def test_half_up_zero_decimals(self, value, expected):
        assert round_half_up(value, 0) == expected

    def test_decimals_for_bands(self):
        assert decimals_for(4679) == 0
        assert decimals_for(77140) == 0
        assert decimals_for(150) == 1
        assert decimals_for(45) == 2
        assert decimals_for(1.2345) == 4
        assert decimals_for(0.4) == 5


# =============== 2. UNIT: normalize_setup_prices distinct+ordered ===============
class TestNormalizeSetupPrices:
    def test_buy_no_duplicate_tps(self):
        setup = {
            "bias": "BUY",
            "entry": 4679.10, "stop_loss": 4678.20,
            "take_profits": [
                {"price": 4679.60}, {"price": 4679.62}, {"price": 4680.40}
            ],
        }
        out = normalize_setup_prices(setup, "XAU/USD", "FX")
        e = int(out["entry"]); sl = int(out["stop_loss"])
        tps = [int(t["price"]) for t in out["take_profits"]]
        # all distinct
        vals = [sl, e, *tps]
        assert len(set(vals)) == len(vals), f"duplicates in {vals}"
        # BUY: sl < entry < tp1 < tp2 < tp3
        assert sl < e < tps[0] < tps[1] < tps[2], vals
        # no decimals in the string form
        for s in [out["entry"], out["stop_loss"], *[t["price"] for t in out["take_profits"]]]:
            assert "." not in s, s

    def test_sell_no_duplicate_tps(self):
        setup = {
            "bias": "SELL",
            "entry": 4679.90, "stop_loss": 4680.40,
            "take_profits": [
                {"price": 4679.40}, {"price": 4679.42}, {"price": 4678.10}
            ],
        }
        out = normalize_setup_prices(setup, "XAU/USD", "FX")
        e = int(out["entry"]); sl = int(out["stop_loss"])
        tps = [int(t["price"]) for t in out["take_profits"]]
        vals = [sl, e, *tps]
        assert len(set(vals)) == len(vals), f"duplicates in {vals}"
        # SELL: sl > entry > tp1 > tp2 > tp3
        assert sl > e > tps[0] > tps[1] > tps[2], vals


# =============== 3. LIVE FX analysis returns rounded prices ===============
@pytest.fixture(scope="module")
def fx_analysis():
    # Set to Scalping so setup is fast/deterministic
    requests.put(f"{BASE}/api/settings", headers=AUTH, json={
        "mode": "Scalping", "analysisType": "Balance", "rr": "1:2", "tpLevel": "TP3",
        "risk": "2%", "methods": ["Smart Money Concept (SMC)"], "leverage": 20,
        "lotSize": "0.01", "showPips": True, "aiPersona": "Standar (Elite Quant AI)",
        "confidenceThreshold": 70, "requireDualVerification": False,
    }, timeout=30)
    r = requests.post(f"{BASE}/api/analyses/live", headers=AUTH,
                      json={"market": "FX", "pair": "XAU/USD"}, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text[:500]
    return r.json()


class TestFxRounding:
    def test_entry_sl_tp_are_integers(self, fx_analysis):
        s = fx_analysis["setup"]
        e = s["entry"]; sl = s["stop_loss"]
        tp_prices = [t["price"] for t in s["take_profits"]]
        for v in [e, sl, *tp_prices]:
            assert "." not in v, f"unexpected decimal in {v}"

    def test_distinct_and_ordered(self, fx_analysis):
        s = fx_analysis["setup"]; bias = (s["bias"] or "").upper()
        e = int(s["entry"]); sl = int(s["stop_loss"])
        tps = [int(t["price"]) for t in s["take_profits"]]
        vals = [sl, e, *tps]
        assert len(set(vals)) == len(vals), f"duplicates in {vals}"
        if bias == "BUY":
            assert sl < e and all(tps[i] > (e if i == 0 else tps[i-1]) for i in range(len(tps))), vals
        else:
            assert sl > e and all(tps[i] < (e if i == 0 else tps[i-1]) for i in range(len(tps))), vals

    def test_pips_consistent_xau(self, fx_analysis):
        # XAU pip size = 0.1 => 10 price units = 100 pips
        s = fx_analysis["setup"]
        e = int(s["entry"]); sl = int(s["stop_loss"])
        sl_pips = int(s.get("sl_pips") or 0)
        assert sl_pips == int(round(abs(e - sl) / 0.1)), (e, sl, sl_pips)
        for t in s["take_profits"]:
            expect = int(round(abs(int(t["price"]) - e) / 0.1))
            assert int(t["pips"]) == expect


# =============== 4. LIVE crypto analysis returns rounded prices ===============
@pytest.fixture(scope="module")
def crypto_analysis():
    # Space vs. FX call to respect TwelveData rate limit; TD not used for crypto but be safe
    time.sleep(65)
    r = requests.post(f"{BASE}/api/analyses/live", headers=AUTH,
                      json={"market": "FUTURES", "pair": "BTCUSDT"}, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text[:500]
    return r.json()


class TestCryptoRounding:
    def test_integer_and_distinct_ordered(self, crypto_analysis):
        s = crypto_analysis["setup"]; bias = (s["bias"] or "").upper()
        e = s["entry"]; sl = s["stop_loss"]
        tp_prices = [t["price"] for t in s["take_profits"]]
        for v in [e, sl, *tp_prices]:
            assert "." not in v, f"unexpected decimal in {v}"
        ei = int(e); sli = int(sl); tps = [int(x) for x in tp_prices]
        vals = [sli, ei, *tps]
        assert len(set(vals)) == len(vals), f"duplicates in {vals}"
        if bias == "BUY":
            assert sli < ei < tps[0] < tps[1] < tps[2], vals
        else:
            assert sli > ei > tps[0] > tps[1] > tps[2], vals

    def test_pips_pip_size_1(self, crypto_analysis):
        s = crypto_analysis["setup"]
        e = int(s["entry"]); sl = int(s["stop_loss"])
        assert int(s["sl_pips"]) == abs(e - sl)
        for t in s["take_profits"]:
            assert int(t["pips"]) == abs(int(t["price"]) - e)


# =============== 5. Prediction is grounded in live data + cached ===============
@pytest.fixture(scope="module")
def prediction():
    r = requests.post(f"{BASE}/api/predictions", headers=AUTH, json={
        "question": "Bagaimana potensi arah XAU/USD dan BTC minggu ini?",
        "category": "Makroekonomi",
    }, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text[:500]
    return r.json()


class TestPredictionGrounding:
    def test_data_sources_present(self, prediction):
        ds = prediction.get("data_sources")
        assert ds and isinstance(ds, dict)
        instruments = set(ds.get("instruments") or [])
        # Instruments must include the 4 targeted symbols
        expected = {"XAU/USD", "EUR/USD", "BTCUSDT", "ETHUSDT"}
        missing = expected - instruments
        assert not missing, f"missing instruments: {missing}, got {instruments}"
        assert "sosovalue" in ds
        providers = (ds.get("providers") or "").lower()
        assert any(x in providers for x in ["twelvedata", "binance", "bitget", "sosovalue"]), providers

    def test_narrative_cites_concrete_numbers(self, prediction):
        result = prediction["result"]
        text = " ".join([
            result.get("summary", ""),
            (result.get("direction_forecast") or {}).get("narrative", ""),
        ])
        import re
        # Look for any decimal number (price/RSI/flow figure) rather than being pure prose
        nums = re.findall(r"\d[\d,\.]*", text)
        assert nums, f"no numeric citation in narrative: {text[:400]}"

    def test_second_call_not_rate_limited(self):
        # cache_ttl = 300s, so this second call must not 5xx or 429
        r = requests.post(f"{BASE}/api/predictions", headers=AUTH, json={
            "question": "Ringkas posisi likuiditas emas pekan ini.",
            "category": "Makroekonomi",
        }, timeout=AI_TIMEOUT)
        assert r.status_code == 200, f"second predict status={r.status_code} body={r.text[:400]}"


# =============== 6. Fast API regression ===============
class TestRegression:
    def test_settings_get(self):
        assert requests.get(f"{BASE}/api/settings", headers=AUTH, timeout=30).status_code == 200

    def test_settings_put(self):
        payload = {"mode": "Scalping", "analysisType": "Balance", "rr": "1:2", "tpLevel": "TP3",
                   "risk": "1%", "methods": ["Smart Money Concept (SMC)"], "leverage": 20,
                   "lotSize": "0.01", "showPips": True, "aiPersona": "Standar (Elite Quant AI)",
                   "confidenceThreshold": 70, "requireDualVerification": False}
        r = requests.put(f"{BASE}/api/settings", headers=AUTH, json=payload, timeout=30)
        assert r.status_code == 200

    def test_history(self):
        assert requests.get(f"{BASE}/api/history", headers=AUTH, timeout=30).status_code == 200

    def test_history_stats(self):
        assert requests.get(f"{BASE}/api/history/stats", headers=AUTH, timeout=30).status_code == 200

    def test_auth_device_returns_anon(self):
        r = requests.post(f"{BASE}/api/auth/device", json={}, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "user" in d and "session_token" in d
        assert "user_id" in d["user"]

    def test_market_ticker(self):
        r = requests.get(f"{BASE}/api/market/ticker", timeout=30)
        assert r.status_code == 200
