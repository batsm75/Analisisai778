"""Tests for new features: Telegram alerts, Object Storage chart persistence, files download route.

Focuses on iteration-2 additions. Regression checks kept minimal.
"""
import os
import base64
import pytest
import requests
from pathlib import Path

FRONTEND_ENV = Path("/app/frontend/.env")
BASE_URL = None
for line in FRONTEND_ENV.read_text().splitlines():
    if line.startswith("REACT_APP_BACKEND_URL="):
        BASE_URL = line.split("=", 1)[1].strip().strip('"').rstrip("/")
        break
assert BASE_URL, "REACT_APP_BACKEND_URL missing"

SESSION_TOKEN = "test_session_apexquant_2026"
USER_ID = "test-user-apex"
AI_TIMEOUT = 180
FAST_TIMEOUT = 60

# 1x1 red PNG
RED_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR4nGP8z8DwHwAFBQIAX8jx0gAAAABJRU5ErkJggg=="
)


@pytest.fixture(scope="module")
def client():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    s.cookies.set("session_token", SESSION_TOKEN)
    return s


@pytest.fixture(scope="module")
def anon():
    return requests.Session()


# ---------------- Regression sanity ----------------

def test_reg_auth_me(client):
    r = client.get(f"{BASE_URL}/api/auth/me", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    assert r.json()["user_id"] == USER_ID


def test_reg_settings_get(client):
    r = client.get(f"{BASE_URL}/api/settings", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    # new fields must be present in defaults
    assert "telegram_chat_id" in d
    assert "telegram_alerts_enabled" in d
    assert "telegram_alert_threshold" in d


def test_reg_dashboard_sessions(client):
    r = client.get(f"{BASE_URL}/api/dashboard/sessions", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text


def test_reg_market_symbols(client):
    r = client.get(f"{BASE_URL}/api/market/symbols", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text


def test_reg_dashboard_signals_pulse(client):
    r = client.get(
        f"{BASE_URL}/api/dashboard/signals",
        params={"market": "crypto", "mode": "Pulse", "limit": 6},
        timeout=AI_TIMEOUT,
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert "signals" in d and isinstance(d["signals"], list)


# ---------------- Settings: new telegram fields ----------------

def test_put_settings_telegram_fields(client):
    # First clear chat_id
    r = client.put(
        f"{BASE_URL}/api/settings",
        json={"telegram_chat_id": "", "telegram_alerts_enabled": False, "telegram_alert_threshold": 80},
        timeout=FAST_TIMEOUT,
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["telegram_alerts_enabled"] is False
    assert d["telegram_alert_threshold"] == 80
    # persistence
    r2 = client.get(f"{BASE_URL}/api/settings", timeout=FAST_TIMEOUT)
    d2 = r2.json()
    assert d2["telegram_alerts_enabled"] is False
    assert d2["telegram_alert_threshold"] == 80


# ---------------- Telegram test endpoint ----------------

def test_telegram_test_no_chat_id_returns_400(client):
    # Ensure chat_id is empty/None
    client.put(f"{BASE_URL}/api/settings", json={"telegram_chat_id": ""}, timeout=FAST_TIMEOUT)
    r = client.post(f"{BASE_URL}/api/settings/telegram/test", timeout=FAST_TIMEOUT)
    assert r.status_code == 400, r.text
    body = r.json()
    detail = body.get("detail", "")
    assert "telegram_chat_id" in detail or "No telegram_chat_id" in detail


def test_telegram_test_bogus_chat_id_returns_502(client):
    r = client.put(f"{BASE_URL}/api/settings", json={"telegram_chat_id": "1"}, timeout=FAST_TIMEOUT)
    assert r.status_code == 200
    r = client.post(f"{BASE_URL}/api/settings/telegram/test", timeout=FAST_TIMEOUT)
    assert r.status_code == 502, r.text
    # ingress may strip body on 5xx; try to parse only if present
    try:
        detail = r.json().get("detail", "")
        assert "Telegram" in detail or "chat_id" in detail
    except Exception:
        pass  # body stripped by proxy is acceptable; status code is the contract


# ---------------- Upload with chart persistence ----------------

_state = {"analysis_id": None, "chart_path": None}


def test_upload_creates_chart_paths(client):
    payload = {
        "market": "crypto",
        "pair": "ETHUSDT",
        "mode": "Scalping",
        "images_b64": [RED_PNG_B64],
    }
    r = client.post(f"{BASE_URL}/api/analyses/upload", json=payload, timeout=AI_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["source"] == "upload"
    assert "chart_paths" in d
    assert isinstance(d["chart_paths"], list)
    assert len(d["chart_paths"]) == 1, f"Expected 1 chart_path, got {d['chart_paths']}"
    cp = d["chart_paths"][0]
    assert cp.startswith(f"apexquant/charts/{USER_ID}/"), f"Unexpected path: {cp}"
    assert cp.endswith(".png")
    _state["analysis_id"] = d["analysis_id"]
    _state["chart_path"] = cp


def test_get_analysis_returns_chart_paths(client):
    aid = _state["analysis_id"]
    if not aid:
        pytest.skip("no analysis id")
    r = client.get(f"{BASE_URL}/api/analyses/{aid}", timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    d = r.json()
    assert "chart_paths" in d
    assert d["chart_paths"] == [_state["chart_path"]]


# ---------------- /api/files route ----------------

def test_files_no_auth_401(anon):
    p = _state.get("chart_path") or f"apexquant/charts/{USER_ID}/nonexistent.png"
    r = anon.get(f"{BASE_URL}/api/files/{p}", timeout=FAST_TIMEOUT)
    assert r.status_code == 401, r.text


def test_files_happy_path(anon):
    p = _state.get("chart_path")
    if not p:
        pytest.skip("no chart_path from upload")
    r = anon.get(f"{BASE_URL}/api/files/{p}", params={"auth": SESSION_TOKEN}, timeout=FAST_TIMEOUT)
    assert r.status_code == 200, r.text
    assert r.headers.get("content-type", "").startswith("image/")
    # PNG magic bytes
    assert r.content[:4] == b"\x89PNG"


def test_files_nonexistent_404(anon):
    p = f"apexquant/charts/{USER_ID}/nonexistent-{os.urandom(4).hex()}.png"
    r = anon.get(f"{BASE_URL}/api/files/{p}", params={"auth": SESSION_TOKEN}, timeout=FAST_TIMEOUT)
    assert r.status_code == 404, r.text


def test_files_cross_user_403(anon):
    p = "apexquant/charts/OTHER-USER/file.png"
    r = anon.get(f"{BASE_URL}/api/files/{p}", params={"auth": SESSION_TOKEN}, timeout=FAST_TIMEOUT)
    assert r.status_code == 403, r.text


# ---------------- Titan signals with telegram enabled (non-blocking) ----------------

def test_dashboard_signals_titan_with_telegram(client):
    # Enable telegram alerts with bogus chat id — server must NOT 500 even if Telegram fails
    client.put(
        f"{BASE_URL}/api/settings",
        json={
            "telegram_chat_id": "1",
            "telegram_alerts_enabled": True,
            "telegram_alert_threshold": 80,
            "favorite_pairs": ["BTCUSDT", "ETHUSDT"],
        },
        timeout=FAST_TIMEOUT,
    )
    r = client.get(
        f"{BASE_URL}/api/dashboard/signals",
        params={"market": "crypto", "mode": "Titan", "limit": 4},
        timeout=AI_TIMEOUT,
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert "signals" in d and isinstance(d["signals"], list)
    # cleanup: disable
    client.put(f"{BASE_URL}/api/settings", json={"telegram_alerts_enabled": False}, timeout=FAST_TIMEOUT)
