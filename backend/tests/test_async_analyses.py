"""Iteration 5: verify upload/live endpoints respond instantly (no Cloudflare timeout)
and complete in background. Uses Bearer test_session_apex_001.
"""
import io
import os
import time
import struct
import zlib
import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL", "https://elite-trader-ai-5.preview.emergentagent.com").rstrip("/")
TOKEN = "test_session_apex_001"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}


def _png_bytes(w=32, h=32, color=(20, 40, 80)):
    """Minimal valid PNG."""
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    sig = b"\x89PNG\r\n\x1a\n"
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)
    raw = b""
    for _ in range(h):
        raw += b"\x00" + bytes(color) * w
    idat = zlib.compress(raw)
    return sig + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")


PNG = _png_bytes()


# ---------- Regression: fast endpoints ----------
class TestRegressionFast:
    def test_settings(self):
        r = requests.get(f"{BASE_URL}/api/settings", headers=HEADERS, timeout=15)
        assert r.status_code == 200
        assert "mode" in r.json()

    def test_history(self):
        r = requests.get(f"{BASE_URL}/api/history", headers=HEADERS, timeout=15)
        assert r.status_code == 200
        assert "items" in r.json()

    def test_history_stats(self):
        r = requests.get(f"{BASE_URL}/api/history/stats", headers=HEADERS, timeout=15)
        assert r.status_code == 200
        assert "counts" in r.json()

    def test_auth_device(self):
        r = requests.post(f"{BASE_URL}/api/auth/device", json={}, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "session_token" in data and "user" in data

    def test_market_ticker(self):
        r = requests.get(f"{BASE_URL}/api/market/ticker", timeout=20)
        assert r.status_code == 200
        assert "items" in r.json()


# ---------- Validation still fast (400s not 500s) ----------
class TestValidationFast:
    def test_upload_wrong_count(self):
        files = [("files", ("a.png", PNG, "image/png")), ("files", ("b.png", PNG, "image/png"))]
        t0 = time.time()
        r = requests.post(f"{BASE_URL}/api/analyses/upload", headers=HEADERS,
                          data={"market": "FUTURES", "pair": "BTCUSDT"},
                          files=files, timeout=15)
        assert time.time() - t0 < 10
        assert r.status_code == 400
        assert "3 screenshot" in r.json().get("detail", "")

    def test_upload_bad_mime(self):
        files = [("files", (f"f{i}.txt", b"hello world", "text/plain")) for i in range(3)]
        r = requests.post(f"{BASE_URL}/api/analyses/upload", headers=HEADERS,
                          data={"market": "FUTURES", "pair": "BTCUSDT"},
                          files=files, timeout=15)
        assert r.status_code == 400
        assert "tidak didukung" in r.json().get("detail", "")

    def test_live_empty_pair(self):
        r = requests.post(f"{BASE_URL}/api/analyses/live", headers=HEADERS,
                          json={"market": "FUTURES", "pair": ""}, timeout=15)
        assert r.status_code == 400


# ---------- The core fix: fast processing response ----------
@pytest.fixture(scope="module")
def upload_analysis_id():
    files = [("files", (f"tf{i}.png", PNG, "image/png")) for i in range(3)]
    t0 = time.time()
    r = requests.post(f"{BASE_URL}/api/analyses/upload", headers=HEADERS,
                      data={"market": "FUTURES", "pair": "BTCUSDT"},
                      files=files, timeout=15)
    elapsed = time.time() - t0
    assert r.status_code == 200, r.text
    assert elapsed < 10, f"upload took {elapsed:.1f}s (must be <10s to avoid Cloudflare timeout)"
    data = r.json()
    assert data["status"] == "processing"
    assert "analysis_id" in data
    print(f"UPLOAD returned in {elapsed:.2f}s, id={data['analysis_id']}")
    return data["analysis_id"]


def _poll_until_terminal(analysis_id, timeout=180, interval=5):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        r = requests.get(f"{BASE_URL}/api/analyses/{analysis_id}", headers=HEADERS, timeout=15)
        assert r.status_code == 200
        last = r.json()
        if last["status"] in ("ready", "error"):
            return last
        time.sleep(interval)
    return last


class TestUploadFlow:
    def test_upload_completes(self, upload_analysis_id):
        result = _poll_until_terminal(upload_analysis_id)
        assert result is not None
        if result["status"] == "error":
            pytest.fail(f"upload analysis errored: {result.get('error')}")
        assert result["status"] == "ready"
        s = result["setup"]
        for k in ("bias", "entry", "stop_loss", "take_profits", "market_condition",
                  "area_buyer", "area_seller", "spike_detection"):
            assert k in s, f"missing setup field {k}"
        # distinct integer/rounded prices
        prices = [s["entry"], s["stop_loss"]] + [tp["price"] for tp in s["take_profits"]]
        assert len(set(prices)) == len(prices), f"duplicate prices: {prices}"
        for p in prices:
            # rounded means no decimals for >=1000 BTC OR a small number of decimals
            float(p)  # parseable
        print(f"UPLOAD ready: entry={s['entry']} sl={s['stop_loss']} tps={[tp['price'] for tp in s['take_profits']]}")


class TestLiveFlow:
    def test_live_fast_and_completes(self):
        t0 = time.time()
        r = requests.post(f"{BASE_URL}/api/analyses/live", headers=HEADERS,
                          json={"market": "FUTURES", "pair": "BTCUSDT"}, timeout=15)
        elapsed = time.time() - t0
        assert r.status_code == 200, r.text
        assert elapsed < 10, f"live took {elapsed:.1f}s"
        data = r.json()
        assert data["status"] == "processing"
        aid = data["analysis_id"]
        print(f"LIVE returned in {elapsed:.2f}s, id={aid}")
        result = _poll_until_terminal(aid)
        if result["status"] == "error":
            pytest.fail(f"live errored: {result.get('error')}")
        assert result["status"] == "ready"
        assert result["setup"]["entry"]


class TestNonsensePair:
    def test_live_nonsense_becomes_error(self):
        t0 = time.time()
        r = requests.post(f"{BASE_URL}/api/analyses/live", headers=HEADERS,
                          json={"market": "FUTURES", "pair": "ZZZZUSDT"}, timeout=15)
        assert r.status_code == 200
        assert time.time() - t0 < 10
        data = r.json()
        assert data["status"] == "processing"
        result = _poll_until_terminal(data["analysis_id"], timeout=120, interval=5)
        assert result["status"] == "error", f"expected error, got {result['status']}"
        assert result.get("error"), "error field must be populated"
        print(f"NONSENSE err={result['error']}")
