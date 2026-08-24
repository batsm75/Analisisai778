"""ApexQuant Elite Terminal - Backend regression tests.

Uses the seeded QA session (Authorization: Bearer test_session_apex_001).
AI-heavy endpoints get long timeouts (Gemini 40-90s per call).
"""
import base64
import io
import os
import time

import pytest
import requests

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")

# Fallback for tests running inside the pod where REACT_APP_BACKEND_URL is not set in env
if not BASE:
    with open("/app/frontend/.env") as fh:
        for line in fh:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE = line.split("=", 1)[1].strip().rstrip("/")
                break

TOKEN = "test_session_apex_001"
AUTH = {"Authorization": f"Bearer {TOKEN}"}
AI_TIMEOUT = 200


# ----- 1x1 PNG (base64) -----
_PNG_1x1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII="
)


# =============== AUTH ===============
class TestAuth:
    def test_me_with_bearer(self):
        r = requests.get(f"{BASE}/api/auth/me", headers=AUTH, timeout=30)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["user_id"] == "test-user-apex"
        assert data["email"] == "qa.apex@example.com"

    def test_me_without_token(self):
        r = requests.get(f"{BASE}/api/auth/me", timeout=30)
        assert r.status_code == 401


# =============== SETTINGS ===============
class TestSettings:
    def test_get_defaults(self):
        r = requests.get(f"{BASE}/api/settings", headers=AUTH, timeout=30)
        assert r.status_code == 200
        s = r.json()
        assert "mode" in s and "methods" in s and "aiPersona" in s

    def test_put_and_persist(self):
        payload = {
            "mode": "Intraday",
            "analysisType": "Balance",
            "rr": "1:2",
            "tpLevel": "TP3",
            "risk": "2%",
            "methods": ["Smart Money Concept (SMC)", "Liquidity Sweep"],
            "leverage": 25,
            "lotSize": "0.02",
            "showPips": True,
            "aiPersona": "Timothy Ronald",
            "confidenceThreshold": 75,
            "requireDualVerification": True,
        }
        r = requests.put(f"{BASE}/api/settings", headers=AUTH, json=payload, timeout=30)
        assert r.status_code == 200, r.text
        # GET reflects
        r2 = requests.get(f"{BASE}/api/settings", headers=AUTH, timeout=30)
        s = r2.json()
        assert s["aiPersona"] == "Timothy Ronald"
        assert s["mode"] == "Intraday"
        assert "Liquidity Sweep" in s["methods"]


# =============== MARKET ===============
class TestMarket:
    def test_symbols(self):
        r = requests.get(f"{BASE}/api/market/symbols", timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "FUTURES" in d and "FX" in d and "modes" in d and "pips" in d

    def test_sessions(self):
        r = requests.get(f"{BASE}/api/market/sessions", timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "sessions" in d and len(d["sessions"]) == 3

    def test_ticker(self):
        r = requests.get(f"{BASE}/api/market/ticker", timeout=60)
        assert r.status_code == 200
        d = r.json()
        assert "items" in d
        assert len(d["items"]) >= 1


# =============== ANALYSES LIVE ===============
class TestAnalysesLive:
    @pytest.fixture(scope="class")
    def crypto_analysis(self):
        # Set mode Scalping so this is fast/deterministic
        requests.put(
            f"{BASE}/api/settings", headers=AUTH,
            json={
                "mode": "Scalping", "analysisType": "Balance", "rr": "1:2", "tpLevel": "TP3",
                "risk": "2%", "methods": ["Smart Money Concept (SMC)"], "leverage": 20,
                "lotSize": "0.01", "showPips": True, "aiPersona": "Standar (Elite Quant AI)",
                "confidenceThreshold": 70, "requireDualVerification": True,
            }, timeout=30,
        )
        r = requests.post(
            f"{BASE}/api/analyses/live", headers=AUTH,
            json={"market": "FUTURES", "pair": "BTCUSDT"}, timeout=AI_TIMEOUT,
        )
        assert r.status_code == 200, f"Live analysis failed: {r.status_code} {r.text[:500]}"
        return r.json()

    def test_futures_btc_setup_shape(self, crypto_analysis):
        d = crypto_analysis
        assert "analysis_id" in d
        setup = d.get("setup", {})
        for key in ["bias", "entry", "stop_loss", "take_profits", "confidence",
                    "market_condition", "area_buyer", "area_seller", "spike_detection"]:
            assert key in setup, f"missing key {key} in setup: {list(setup)}"
        # verification present when requireDualVerification=True
        assert d.get("verification") is not None

    def test_futures_persistence(self, crypto_analysis):
        aid = crypto_analysis["analysis_id"]
        r = requests.get(f"{BASE}/api/analyses/{aid}", headers=AUTH, timeout=30)
        assert r.status_code == 200
        assert r.json()["analysis_id"] == aid

    def test_fx_intraday_pips(self):
        r = requests.post(
            f"{BASE}/api/analyses/live", headers=AUTH,
            json={"market": "FX", "pair": "XAU/USD", "overrides": {"mode": "Intraday"}},
            timeout=AI_TIMEOUT,
        )
        assert r.status_code == 200, f"FX analysis failed: {r.status_code} {r.text[:500]}"
        d = r.json()
        assert d["mode"] == "Intraday"
        # pips range for intraday is 100-400
        assert d["setup"].get("bias") is not None


# =============== ANALYSES UPLOAD ===============
class TestAnalysesUpload:
    def test_reject_when_not_three_files(self):
        files = [
            ("files", ("a.png", _PNG_1x1, "image/png")),
            ("files", ("b.png", _PNG_1x1, "image/png")),
        ]
        data = {"market": "FUTURES", "pair": "BTCUSDT"}
        r = requests.post(f"{BASE}/api/analyses/upload", headers=AUTH,
                          data=data, files=files, timeout=60)
        assert r.status_code == 400

    def test_reject_unsupported_mime(self):
        files = [
            ("files", ("a.png", _PNG_1x1, "image/png")),
            ("files", ("b.png", _PNG_1x1, "image/png")),
            ("files", ("c.txt", b"hello world", "text/plain")),
        ]
        data = {"market": "FUTURES", "pair": "BTCUSDT"}
        r = requests.post(f"{BASE}/api/analyses/upload", headers=AUTH,
                          data=data, files=files, timeout=60)
        assert r.status_code == 400

    def test_upload_three_pngs(self):
        files = [
            ("files", (f"tf{i}.png", _PNG_1x1, "image/png")) for i in range(3)
        ]
        data = {"market": "FUTURES", "pair": "BTCUSDT"}
        r = requests.post(f"{BASE}/api/analyses/upload", headers=AUTH,
                          data=data, files=files, timeout=AI_TIMEOUT)
        assert r.status_code == 200, f"Upload failed: {r.status_code} {r.text[:500]}"
        d = r.json()
        assert "setup" in d and "bias" in d["setup"]


# =============== PREDICTIONS ===============
class TestPredictions:
    @pytest.fixture(scope="class")
    def prediction(self):
        r = requests.post(
            f"{BASE}/api/predictions", headers=AUTH,
            json={"question": "Bagaimana dampak keputusan Fed pekan depan terhadap DXY dan BTC?",
                  "category": "Makroekonomi"}, timeout=AI_TIMEOUT,
        )
        assert r.status_code == 200, f"Prediction failed: {r.status_code} {r.text[:500]}"
        return r.json()

    def test_prediction_shape(self, prediction):
        result = prediction["result"]
        for k in ["summary", "market_impact", "sentiment", "relevant_assets", "scenarios",
                  "confidence", "direction_forecast"]:
            assert k in result, f"missing {k}: {list(result)}"
        df = result["direction_forecast"]
        for k in ["direction", "horizon", "narrative", "warning"]:
            assert k in df, f"missing df.{k}"

    def test_list_and_delete(self, prediction):
        pid = prediction["prediction_id"]
        r = requests.get(f"{BASE}/api/predictions", headers=AUTH, timeout=30)
        assert r.status_code == 200
        ids = [p["prediction_id"] for p in r.json()["items"]]
        assert pid in ids
        rd = requests.delete(f"{BASE}/api/predictions/{pid}", headers=AUTH, timeout=30)
        assert rd.status_code == 200


# =============== HISTORY / RESULT / NOTES / EVAL LOSS ===============
class TestHistoryAndTradeMgmt:
    @pytest.fixture(scope="class")
    def analysis_id(self):
        # Use an existing analysis if any (avoid another AI call)
        r = requests.get(f"{BASE}/api/history?limit=1", headers=AUTH, timeout=30)
        items = r.json().get("items", [])
        if items:
            return items[0]["analysis_id"]
        # Otherwise generate one
        rr = requests.post(f"{BASE}/api/analyses/live", headers=AUTH,
                           json={"market": "FUTURES", "pair": "BTCUSDT"}, timeout=AI_TIMEOUT)
        assert rr.status_code == 200
        return rr.json()["analysis_id"]

    def test_history_filters(self):
        r = requests.get(f"{BASE}/api/history?market=FUTURES", headers=AUTH, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "items" in d and "total" in d
        for it in d["items"]:
            assert it["market"] == "FUTURES"

    def test_history_stats(self):
        r = requests.get(f"{BASE}/api/history/stats", headers=AUTH, timeout=30)
        assert r.status_code == 200
        d = r.json()
        assert "counts" in d and "win_rate" in d and "by_mode" in d

    def test_mark_result_and_note(self, analysis_id):
        r = requests.patch(f"{BASE}/api/analyses/{analysis_id}/result", headers=AUTH,
                           json={"trade_result": "loss"}, timeout=30)
        assert r.status_code == 200
        assert r.json()["trade_result"] == "loss"

        rn = requests.put(f"{BASE}/api/history/{analysis_id}/note", headers=AUTH,
                          json={"user_note": "TEST_note from pytest"}, timeout=30)
        assert rn.status_code == 200
        assert rn.json()["user_note"] == "TEST_note from pytest"

    def test_evaluate_loss(self, analysis_id):
        # Ensure marked loss
        requests.patch(f"{BASE}/api/analyses/{analysis_id}/result", headers=AUTH,
                       json={"trade_result": "loss"}, timeout=30)
        r = requests.post(f"{BASE}/api/history/{analysis_id}/evaluate-loss",
                          headers=AUTH, timeout=AI_TIMEOUT)
        assert r.status_code == 200, r.text[:500]
        assert "evaluation" in r.json()
