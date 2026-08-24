"""Anonymous device auth regression tests (Iteration 3).

Google OAuth removed. Identity is stored per browser via /api/auth/device.
"""
import os
import uuid
from datetime import datetime, timezone, timedelta

import pytest
import requests
from pymongo import MongoClient

BASE = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
if not BASE:
    with open("/app/frontend/.env") as fh:
        for line in fh:
            if line.startswith("REACT_APP_BACKEND_URL="):
                BASE = line.split("=", 1)[1].strip().rstrip("/")
                break

MONGO_URL = os.environ.get("MONGO_URL") or open("/app/backend/.env").read().split("MONGO_URL=")[1].splitlines()[0].strip()
DB_NAME = os.environ.get("DB_NAME") or open("/app/backend/.env").read().split("DB_NAME=")[1].splitlines()[0].strip()

_mongo = MongoClient(MONGO_URL)
_db = _mongo[DB_NAME]


# ---------- Anonymous device provisioning ----------
class TestAuthDevice:
    def test_google_endpoint_removed(self):
        r = requests.post(f"{BASE}/api/auth/google", json={"session_id": "x"}, timeout=15)
        assert r.status_code == 404

    def test_device_creates_anonymous_user(self):
        r = requests.post(f"{BASE}/api/auth/device", json={}, timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "user" in data and "session_token" in data
        assert data["user"]["name"] == "Trader"
        assert data["user"]["email"] is None
        assert data["session_token"].startswith("dev_")
        # cookie set with long max-age
        cookie = r.cookies.get("session_token")
        assert cookie == data["session_token"]

    def test_same_device_id_reuses_user(self):
        did = f"TEST_dev_{uuid.uuid4().hex[:12]}"
        r1 = requests.post(f"{BASE}/api/auth/device", json={"device_id": did}, timeout=15)
        r2 = requests.post(f"{BASE}/api/auth/device", json={"device_id": did}, timeout=15)
        assert r1.status_code == 200 and r2.status_code == 200
        assert r1.json()["user"]["user_id"] == r2.json()["user"]["user_id"]

    def test_different_device_id_new_user(self):
        d1 = f"TEST_dev_{uuid.uuid4().hex[:12]}"
        d2 = f"TEST_dev_{uuid.uuid4().hex[:12]}"
        r1 = requests.post(f"{BASE}/api/auth/device", json={"device_id": d1}, timeout=15)
        r2 = requests.post(f"{BASE}/api/auth/device", json={"device_id": d2}, timeout=15)
        assert r1.json()["user"]["user_id"] != r2.json()["user"]["user_id"]

    def test_me_with_new_token(self):
        r = requests.post(f"{BASE}/api/auth/device", json={"device_id": f"TEST_me_{uuid.uuid4().hex[:8]}"}, timeout=15)
        tok = r.json()["session_token"]
        uid = r.json()["user"]["user_id"]
        me = requests.get(f"{BASE}/api/auth/me", headers={"Authorization": f"Bearer {tok}"}, timeout=15)
        assert me.status_code == 200
        assert me.json()["user_id"] == uid

    def test_session_auto_renew(self):
        # Provision, then manually set expires_at to 100 days away, then hit /auth/me and confirm bump.
        r = requests.post(f"{BASE}/api/auth/device", json={"device_id": f"TEST_renew_{uuid.uuid4().hex[:8]}"}, timeout=15)
        tok = r.json()["session_token"]
        soon = datetime.now(timezone.utc) + timedelta(days=100)
        _db.user_sessions.update_one({"session_token": tok}, {"$set": {"expires_at": soon}})
        me = requests.get(f"{BASE}/api/auth/me", headers={"Authorization": f"Bearer {tok}"}, timeout=15)
        assert me.status_code == 200
        s = _db.user_sessions.find_one({"session_token": tok})
        exp = s["expires_at"]
        if exp.tzinfo is None:
            exp = exp.replace(tzinfo=timezone.utc)
        delta_days = (exp - datetime.now(timezone.utc)).days
        assert delta_days > 350, f"expires_at not renewed: {delta_days} days"


# ---------- Regression on core endpoints using new anon token ----------
@pytest.fixture(scope="module")
def anon_token():
    r = requests.post(f"{BASE}/api/auth/device", json={"device_id": f"TEST_regress_{uuid.uuid4().hex[:8]}"}, timeout=15)
    return r.json()["session_token"]


@pytest.fixture(scope="module")
def anon_auth(anon_token):
    return {"Authorization": f"Bearer {anon_token}"}


class TestRegression:
    def test_settings_get(self, anon_auth):
        r = requests.get(f"{BASE}/api/settings", headers=anon_auth, timeout=15)
        assert r.status_code == 200
        assert "aiPersona" in r.json()

    def test_settings_put_persists(self, anon_auth):
        payload = {
            "mode": "Intraday", "analysisType": "Balance", "rr": "1:2", "tpLevel": "TP3",
            "risk": "2%", "methods": ["Smart Money Concept (SMC)"], "leverage": 20,
            "lotSize": "0.01", "showPips": True, "aiPersona": "Timothy Ronald",
            "confidenceThreshold": 70, "requireDualVerification": True,
        }
        r = requests.put(f"{BASE}/api/settings", headers=anon_auth, json=payload, timeout=15)
        assert r.status_code == 200
        r2 = requests.get(f"{BASE}/api/settings", headers=anon_auth, timeout=15)
        assert r2.json()["aiPersona"] == "Timothy Ronald"

    def test_history_empty_for_new_user(self, anon_auth):
        r = requests.get(f"{BASE}/api/history", headers=anon_auth, timeout=15)
        assert r.status_code == 200
        assert r.json()["total"] == 0

    def test_history_stats(self, anon_auth):
        r = requests.get(f"{BASE}/api/history/stats", headers=anon_auth, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert "counts" in d and "win_rate" in d

    def test_market_sessions(self):
        r = requests.get(f"{BASE}/api/market/sessions", timeout=15)
        assert r.status_code == 200
        assert len(r.json()["sessions"]) == 3

    def test_market_ticker(self):
        r = requests.get(f"{BASE}/api/market/ticker", timeout=60)
        assert r.status_code == 200
        assert "items" in r.json()

    def test_legacy_token_still_valid(self):
        r = requests.get(f"{BASE}/api/auth/me",
                         headers={"Authorization": "Bearer test_session_apex_001"}, timeout=15)
        assert r.status_code == 200
        assert r.json()["user_id"] == "test-user-apex"
