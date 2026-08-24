"""Auth bug fix regression tests (iteration 2).

Covers:
- BUG FIX 1: Descriptive error responses from POST /api/auth/google
- BUG FIX 4: Session upsert idempotency + unique index on session_token
- BUG FIX 5 helpers: Bearer auth on /auth/me and other endpoints
- REGRESSION: logout via Bearer + core endpoints still authorized
"""
import os
import time
import requests
import pytest

BASE = os.environ["REACT_APP_BACKEND_URL"].rstrip("/")
QA_TOKEN = "test_session_apex_001"
QA_USER_ID = "test-user-apex"
QA_EMAIL = "qa.apex@example.com"


def _bearer(token=QA_TOKEN):
    return {"Authorization": f"Bearer {token}"}


# ------------------------------ BUG FIX 1 ------------------------------
class TestAuthGoogleErrors:
    def test_empty_session_id_returns_400(self):
        r = requests.post(f"{BASE}/api/auth/google", json={"session_id": ""}, timeout=15)
        assert r.status_code == 400, r.text
        body = r.json()
        assert "session_id" in (body.get("detail") or "").lower()

    def test_whitespace_session_id_returns_400(self):
        r = requests.post(f"{BASE}/api/auth/google", json={"session_id": "   "}, timeout=15)
        assert r.status_code == 400, r.text

    def test_invalid_session_id_returns_401_with_upstream_status(self):
        r = requests.post(f"{BASE}/api/auth/google", json={"session_id": "bogus_invalid_" + str(time.time())}, timeout=30)
        # Must not be 500 - must give descriptive error
        assert r.status_code != 500, f"Endpoint returned 500 (silent bounce bug): {r.text}"
        assert r.status_code in (401, 502), r.text
        detail = (r.json().get("detail") or "")
        # Message should mention upstream status or google
        assert "status" in detail.lower() or "google" in detail.lower(), detail


# ------------------------------ BUG FIX 4 ------------------------------
class TestSessionUpsertIdempotency:
    def test_auth_me_twice_returns_200(self):
        r1 = requests.get(f"{BASE}/api/auth/me", headers=_bearer(), timeout=15)
        assert r1.status_code == 200, r1.text
        assert r1.json()["user_id"] == QA_USER_ID
        r2 = requests.get(f"{BASE}/api/auth/me", headers=_bearer(), timeout=15)
        assert r2.status_code == 200, r2.text
        assert r2.json()["email"] == QA_EMAIL


# ------------------------------ BUG FIX 5 / REGRESSION ------------------------------
class TestBearerAuth:
    def test_settings_with_bearer(self):
        r = requests.get(f"{BASE}/api/settings", headers=_bearer(), timeout=15)
        assert r.status_code == 200, r.text
        assert "mode" in r.json()

    def test_history_with_bearer(self):
        r = requests.get(f"{BASE}/api/history", headers=_bearer(), timeout=15)
        assert r.status_code == 200, r.text
        body = r.json()
        assert "items" in body and "total" in body

    def test_market_sessions_with_bearer(self):
        r = requests.get(f"{BASE}/api/market/sessions", headers=_bearer(), timeout=15)
        assert r.status_code == 200, r.text
        assert "sessions" in r.json()

    def test_unauthenticated_401(self):
        r = requests.get(f"{BASE}/api/auth/me", timeout=15)
        assert r.status_code == 401


# ------------------------------ REGRESSION: logout via Bearer + reseed ------------------------------
class TestLogoutBearerReseed:
    def test_logout_via_bearer_then_reseed(self):
        # Create a throwaway session so we don't lose the QA one
        import pymongo
        from datetime import datetime, timezone, timedelta
        mc = pymongo.MongoClient(os.environ["MONGO_URL"])
        sdb = mc[os.environ["DB_NAME"]]
        throwaway = "test_session_throwaway_" + str(int(time.time()))
        sdb.user_sessions.insert_one({
            "user_id": QA_USER_ID,
            "session_token": throwaway,
            "expires_at": datetime.now(timezone.utc) + timedelta(days=1),
            "created_at": datetime.now(timezone.utc),
        })
        try:
            # Verify session works
            r = requests.get(f"{BASE}/api/auth/me", headers=_bearer(throwaway), timeout=15)
            assert r.status_code == 200

            # Logout via Bearer
            r = requests.post(f"{BASE}/api/auth/logout", headers=_bearer(throwaway), timeout=15)
            assert r.status_code == 200, r.text
            assert r.json().get("ok") is True

            # Confirm session invalidated
            r = requests.get(f"{BASE}/api/auth/me", headers=_bearer(throwaway), timeout=15)
            assert r.status_code == 401
        finally:
            # cleanup any residue
            sdb.user_sessions.delete_many({"session_token": throwaway})
            # ensure QA session still intact
            qa = sdb.user_sessions.find_one({"session_token": QA_TOKEN})
            assert qa is not None, "QA seeded session missing!"
            mc.close()


# ------------------------------ BUG FIX 4: unique index check ------------------------------
class TestUniqueIndex:
    def test_session_token_unique_index_exists(self):
        import pymongo
        mc = pymongo.MongoClient(os.environ["MONGO_URL"])
        sdb = mc[os.environ["DB_NAME"]]
        idx = sdb.user_sessions.index_information()
        # find any index on session_token with unique=True
        found = False
        for name, info in idx.items():
            keys = [k[0] for k in info.get("key", [])]
            if "session_token" in keys and info.get("unique"):
                found = True
                break
        mc.close()
        assert found, f"No unique index on session_token: {idx}"
