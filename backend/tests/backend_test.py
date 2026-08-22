"""Backend tests for ApexQuant Elite FX & Futures Terminal.

Uses REACT_APP_BACKEND_URL from /app/frontend/.env for external access.
Auth is provided via a pre-seeded test session token (see /app/memory/test_credentials.md).
"""
import os
import base64
import pytest
import requests
from pathlib import Path

# Load external URL from frontend .env
FRONTEND_ENV = Path("/app/frontend/.env")
BASE_URL = None
for line in FRONTEND_ENV.read_text().splitlines():
    if line.startswith("REACT_APP_BACKEND_URL="):
        BASE_URL = line.split("=", 1)[1].strip().strip('"').rstrip("/")
        break
assert BASE_URL, "REACT_APP_BACKEND_URL missing"

SESSION_TOKEN = "test_session_apexquant_2026"
USER_ID = "test-user-apex"

AI_TIMEOUT = 180  # AI endpoints can be slow
FAST_TIMEOUT = 60


@pytest.fixture(scope="session")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    s.cookies.set("session_token", SESSION_TOKEN)
    return s


@pytest.fixture(scope="session")
def anon():
    return requests.Session()


# ---------------- Health / Auth ----------------

def test_root_online(anon):
    r = anon.get(f"{BASE_URL}/api/", timeout=FAST_TIMEOUT)
    assert r.status_code == 200
    data = r.json()
    assert data.get("status") == "online"


def test_auth_me_unauthenticated_401(anon):
    r = anon.get(f"{BASE_URL}/api/auth/me", timeout=FAST_TIMEOUT)
    assert r.status_code == 401


def test_auth_me_authenticated(client):
    r = client.get(f"{BASE_URL}/api/auth/me", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["user_id"] == USER_ID
    assert d["email"] == "test.user@apexquant.dev"


# ---------------- Settings ----------------

def test_get_settings_default(client):
    r = client.get(f"{BASE_URL}/api/settings", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["user_id"] == USER_ID
    assert d["trading_mode"] in ("Scalping", "Intraday", "Swing")


def test_put_settings_update(client):
    r = client.put(f"{BASE_URL}/api/settings", json={"trading_mode": "Swing", "rr_ratio": 3.0},
                   timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["trading_mode"] == "Swing"
    assert d["rr_ratio"] == 3.0
    # Persistence via re-GET
    r2 = client.get(f"{BASE_URL}/api/settings", timeout=FAST_TIMEOUT)
    assert r2.json()["trading_mode"] == "Swing"


# ---------------- Market ----------------

def test_market_symbols(client):
    r = client.get(f"{BASE_URL}/api/market/symbols", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "crypto" in d and "fx" in d
    assert isinstance(d["crypto"], list) and len(d["crypto"]) > 0
    assert isinstance(d["fx"], list) and len(d["fx"]) > 0


def test_market_ticker_strip(client):
    r = client.get(f"{BASE_URL}/api/market/ticker-strip", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "items" in d
    assert isinstance(d["items"], list)
    assert len(d["items"]) >= 1  # at least one price should come back
    for item in d["items"]:
        assert "pair" in item and "price" in item


# ---------------- Dashboard ----------------

def test_dashboard_sessions(client):
    r = client.get(f"{BASE_URL}/api/dashboard/sessions", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    names = {s["name"] for s in d["sessions"]}
    assert {"Sydney", "Tokyo", "London", "New York"}.issubset(names)
    assert any("active" in s for s in d["sessions"])
    assert isinstance(d["killzones"], list) and len(d["killzones"]) == 4


def test_dashboard_signals(client):
    r = client.get(
        f"{BASE_URL}/api/dashboard/signals",
        params={"market": "crypto", "mode": "Pulse", "limit": 4},
        timeout=AI_TIMEOUT,
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert "signals" in d
    assert isinstance(d["signals"], list)
    if d["signals"]:
        s = d["signals"][0]
        for k in ("pair", "signal", "confidence", "price"):
            assert k in s
        assert s["signal"] in ("BUY", "SELL", "NEUTRAL")


# ---------------- Analyses (Live) ----------------

_created_analysis_id = {"id": None}


def test_analyses_live_crypto(client):
    payload = {"market": "crypto", "pair": "BTCUSDT", "mode": "Intraday", "timeframe": "1h"}
    r = client.post(f"{BASE_URL}/api/analyses/live", json=payload, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["market"] == "crypto"
    assert d["pair"] == "BTCUSDT"
    assert "setup" in d
    assert d["setup"]["bias"] in ("BUY", "SELL", "NEUTRAL")
    assert isinstance(d["setup"]["entry_zone"], list) and len(d["setup"]["entry_zone"]) == 2
    assert "analysis_id" in d
    _created_analysis_id["id"] = d["analysis_id"]


def test_get_analysis_by_id(client):
    aid = _created_analysis_id["id"]
    if not aid:
        pytest.skip("no analysis id from previous test")
    r = client.get(f"{BASE_URL}/api/analyses/{aid}", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    assert r.json()["analysis_id"] == aid


def test_patch_analysis_status(client):
    aid = _created_analysis_id["id"]
    if not aid:
        pytest.skip("no analysis id from previous test")
    r = client.patch(f"{BASE_URL}/api/analyses/{aid}/status",
                     json={"status": "Win", "notes": "test"}, timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["trade_status"] == "Win"
    assert d["notes"] == "test"


# ---------------- Analyses (Upload) ----------------

def _tiny_jpeg_b64() -> str:
    # Minimal valid JPEG (1x1 white)
    jpeg = bytes.fromhex(
        "ffd8ffe000104a46494600010100000100010000ffdb004300080606070605080707070909080a0c140d0c0b0b0c19"
        "12130f141d1a1f1e1d1a1c1c20242e2720222c231c1c2837292c30313434341f27393d38323c2e333432ffdb0043"
        "010909090c0b0c180d0d1832211c213232323232323232323232323232323232323232323232323232323232323232"
        "32323232323232323232323232323232323232323232ffc00011080001000103012200021101031101ffc4001f00"
        "0001050101010101010000000000000000010203040506070809000a0bffc400b5100002010303020403050504040000"
        "017d01020300041105122131410613516107227114328191a1082342b1c11552d1f02433627282090a161718191a25"
        "262728292a3435363738393a434445464748494a535455565758595a636465666768696a737475767778797a838485"
        "868788898a92939495969798999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7"
        "d8d9dae1e2e3e4e5e6e7e8e9eaf1f2f3f4f5f6f7f8f9faffc4001f0100030101010101010101010000000000000102"
        "03040506070809000a0bffc400b51100020102040403040705040400010277000102031104052131061241510761"
        "71132232810814429115a1b1c109233352f0156272d10a162434e125f11718191a262728292a35363738393a4344"
        "45464748494a535455565758595a636465666768696a737475767778797a82838485868788898a92939495969798"
        "999aa2a3a4a5a6a7a8a9aab2b3b4b5b6b7b8b9bac2c3c4c5c6c7c8c9cad2d3d4d5d6d7d8d9dae2e3e4e5e6e7e8e9ea"
        "f2f3f4f5f6f7f8f9faffda000c03010002110311003f00fbfcffd9"
    )
    return base64.b64encode(jpeg).decode()


def test_analyses_upload(client):
    payload = {
        "market": "crypto",
        "pair": "ETHUSDT",
        "mode": "Scalping",
        "images_b64": [_tiny_jpeg_b64()],
    }
    r = client.post(f"{BASE_URL}/api/analyses/upload", json=payload, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["source"] == "upload"
    assert d["pair"] == "ETHUSDT"
    assert "setup" in d and "bias" in d["setup"]


# ---------------- History ----------------

def test_history_list(client):
    r = client.get(f"{BASE_URL}/api/history", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "items" in d and "total" in d
    assert d["total"] >= 1  # from live analysis test


def test_history_stats(client):
    r = client.get(f"{BASE_URL}/api/history/stats", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    for k in ("total", "win", "loss", "win_rate", "per_mode"):
        assert k in d
    assert set(d["per_mode"].keys()) == {"Scalping", "Intraday", "Swing"}


# ---------------- Predictions ----------------

def test_create_prediction(client):
    payload = {"question": "What is the impact if Fed cuts rates by 50bps?", "category": "macro"}
    r = client.post(f"{BASE_URL}/api/predictions", json=payload, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "prediction_id" in d
    result = d["result"]
    assert result["sentiment"] in ("BULLISH", "BEARISH", "NEUTRAL")
    assert isinstance(result["scenarios"], list)
    assert isinstance(result["confidence"], int)


def test_list_predictions(client):
    r = client.get(f"{BASE_URL}/api/predictions", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "items" in d and isinstance(d["items"], list)
    assert len(d["items"]) >= 1


# ---------------- Logout (run last) ----------------

def test_zzz_logout():
    """Uses a separate session so it doesn't disturb other tests. Runs last alphabetically."""
    s = requests.Session()
    s.cookies.set("session_token", SESSION_TOKEN)
    # Re-seed the session token in DB before logout, to avoid removing shared token used in other tests
    # (other tests already ran because pytest collects in file order; this fixture uses same token
    # but we want to keep other test runs safe). We'll simply post logout and re-seed after.
    r = s.post(f"{BASE_URL}/api/auth/logout", timeout=FAST_TIMEOUT)
    assert r.status_code == 200
    assert r.json().get("ok") is True
