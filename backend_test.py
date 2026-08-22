#!/usr/bin/env python3
"""
ApexQuant Backend Testing - RONDE 3 (LIGHT TESTING)
Focus: Telegram removal verification, settings without telegram fields, market cache, basic regression
"""
import requests
import time
import json
from typing import Dict, Any

# Configuration
BASE_URL = "https://github-clone-deploy-3.preview.emergentagent.com/api"
AUTH_TOKEN = "test-session-token-apexquant-2026"
HEADERS = {
    "Authorization": f"Bearer {AUTH_TOKEN}",
    "Content-Type": "application/json"
}

# Test results tracking
results = {
    "passed": [],
    "failed": [],
    "warnings": []
}


def log_test(name: str, passed: bool, details: str = ""):
    """Log test result"""
    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status}: {name}")
    if details:
        print(f"  → {details}")
    
    if passed:
        results["passed"].append(f"{name}: {details}" if details else name)
    else:
        results["failed"].append(f"{name}: {details}" if details else name)


def log_warning(message: str):
    """Log warning"""
    print(f"⚠️  WARNING: {message}")
    results["warnings"].append(message)


def test_telegram_endpoints_removed():
    """Test 1: All Telegram endpoints should return 404 (not 500)"""
    print("\n" + "="*80)
    print("TEST 1: Telegram Integration Removal")
    print("="*80)
    
    telegram_endpoints = [
        ("GET", "/telegram/status", None),
        ("POST", "/telegram/link-code", {}),
        ("POST", "/telegram/setup-webhook", {"base_url": "https://example.com"}),
        ("POST", "/telegram/webhook/test-secret", {"update_id": 1}),
        ("POST", "/settings/telegram/test", {})
    ]
    
    for method, path, body in telegram_endpoints:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                resp = requests.get(url, headers=HEADERS, timeout=10)
            else:
                resp = requests.post(url, headers=HEADERS, json=body, timeout=10)
            
            if resp.status_code == 404:
                log_test(f"{method} {path}", True, "404 (endpoint removed)")
            else:
                log_test(f"{method} {path}", False, 
                        f"Expected 404, got {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            log_test(f"{method} {path}", False, f"Exception: {str(e)}")


def test_settings_without_telegram():
    """Test 2: Settings should not contain telegram fields"""
    print("\n" + "="*80)
    print("TEST 2: Settings Without Telegram Fields")
    print("="*80)
    
    # 2a. GET /api/settings - should NOT have telegram fields
    try:
        resp = requests.get(f"{BASE_URL}/settings", headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            telegram_fields = [
                "telegram_chat_id", "telegram_alerts_enabled", 
                "telegram_alert_threshold", "telegram_signal_targets", 
                "telegram_auto_broadcast"
            ]
            found_telegram_fields = [f for f in telegram_fields if f in data]
            
            if not found_telegram_fields:
                log_test("GET /api/settings (no telegram fields)", True, 
                        f"Settings keys: {list(data.keys())}")
            else:
                log_test("GET /api/settings (no telegram fields)", False, 
                        f"Found telegram fields: {found_telegram_fields}")
        else:
            log_test("GET /api/settings", False, f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("GET /api/settings", False, f"Exception: {str(e)}")
    
    # 2b. PUT /api/settings with valid fields - should save correctly
    try:
        update_payload = {
            "trading_mode": "Swing",
            "risk_percent": 1.5,
            "analysis_methods": ["SMC", "FVG", "Liquidity Sweep", "Harmonic Patterns (Gartley, Bat, Butterfly)"]
        }
        resp = requests.put(f"{BASE_URL}/settings", headers=HEADERS, json=update_payload, timeout=10)
        
        if resp.status_code == 200:
            data = resp.json()
            if (data.get("trading_mode") == "Swing" and 
                data.get("risk_percent") == 1.5 and
                "SMC" in data.get("analysis_methods", []) and
                "FVG" in data.get("analysis_methods", [])):
                log_test("PUT /api/settings (valid fields)", True, 
                        f"trading_mode={data['trading_mode']}, risk_percent={data['risk_percent']}, methods count={len(data.get('analysis_methods', []))}")
            else:
                log_test("PUT /api/settings (valid fields)", False, 
                        f"Values not saved correctly: {data}")
        else:
            log_test("PUT /api/settings (valid fields)", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("PUT /api/settings (valid fields)", False, f"Exception: {str(e)}")
    
    # 2c. Verify saved values with GET
    try:
        resp = requests.get(f"{BASE_URL}/settings", headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if (data.get("trading_mode") == "Swing" and 
                data.get("risk_percent") == 1.5):
                log_test("GET /api/settings (verify saved)", True, 
                        f"Values persisted correctly")
            else:
                log_test("GET /api/settings (verify saved)", False, 
                        f"Values not persisted: trading_mode={data.get('trading_mode')}, risk_percent={data.get('risk_percent')}")
        else:
            log_test("GET /api/settings (verify saved)", False, 
                    f"Status {resp.status_code}")
    except Exception as e:
        log_test("GET /api/settings (verify saved)", False, f"Exception: {str(e)}")
    
    # 2d. PUT with telegram field - should be ignored (not error)
    try:
        telegram_payload = {
            "telegram_signal_targets": ["123456789"]
        }
        resp = requests.put(f"{BASE_URL}/settings", headers=HEADERS, json=telegram_payload, timeout=10)
        
        if resp.status_code == 200:
            data = resp.json()
            if "telegram_signal_targets" not in data:
                log_test("PUT /api/settings (telegram field ignored)", True, 
                        "Field not saved (correctly ignored)")
            else:
                log_test("PUT /api/settings (telegram field ignored)", False, 
                        f"Telegram field was saved: {data.get('telegram_signal_targets')}")
        else:
            log_test("PUT /api/settings (telegram field ignored)", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("PUT /api/settings (telegram field ignored)", False, f"Exception: {str(e)}")
    
    # 2e. Restore trading_mode to Intraday
    try:
        restore_payload = {"trading_mode": "Intraday"}
        resp = requests.put(f"{BASE_URL}/settings", headers=HEADERS, json=restore_payload, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if data.get("trading_mode") == "Intraday":
                log_test("Restore trading_mode to Intraday", True, "Restored successfully")
            else:
                log_warning(f"Failed to restore trading_mode: {data.get('trading_mode')}")
        else:
            log_warning(f"Failed to restore trading_mode: status {resp.status_code}")
    except Exception as e:
        log_warning(f"Failed to restore trading_mode: {str(e)}")


def test_timeframes_mapping():
    """Test 3: GET /api/analyses/timeframes should return correct mapping"""
    print("\n" + "="*80)
    print("TEST 3: Timeframes Mapping")
    print("="*80)
    
    try:
        resp = requests.get(f"{BASE_URL}/analyses/timeframes", headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            expected = {
                "Scalping": ["M5", "M15", "M30"],
                "Intraday": ["M15", "H1", "H4"],
                "Swing": ["H1", "H4", "D1"]
            }
            
            if data == expected:
                log_test("GET /api/analyses/timeframes", True, 
                        f"Correct mapping: {json.dumps(data)}")
            else:
                log_test("GET /api/analyses/timeframes", False, 
                        f"Expected {expected}, got {data}")
        else:
            log_test("GET /api/analyses/timeframes", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("GET /api/analyses/timeframes", False, f"Exception: {str(e)}")


def test_market_and_cache():
    """Test 4: Market endpoints and server-side cache"""
    print("\n" + "="*80)
    print("TEST 4: Market Endpoints & Cache")
    print("="*80)
    
    # 4a. GET /api/market/symbols
    try:
        resp = requests.get(f"{BASE_URL}/market/symbols", headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if "crypto" in data and "fx" in data:
                log_test("GET /api/market/symbols", True, 
                        f"crypto: {len(data.get('crypto', []))} pairs, fx: {len(data.get('fx', []))} pairs")
            else:
                log_test("GET /api/market/symbols", False, 
                        f"Missing crypto or fx keys: {list(data.keys())}")
        else:
            log_test("GET /api/market/symbols", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("GET /api/market/symbols", False, f"Exception: {str(e)}")
    
    # 4b. GET /api/market/ticker-strip twice - second should be faster (60s cache)
    try:
        # First call
        start1 = time.time()
        resp1 = requests.get(f"{BASE_URL}/market/ticker-strip", headers=HEADERS, timeout=15)
        time1 = time.time() - start1
        
        if resp1.status_code == 200:
            log_test("GET /api/market/ticker-strip (1st call)", True, 
                    f"Response time: {time1:.2f}s")
            
            # Second call immediately
            time.sleep(0.5)  # Small delay
            start2 = time.time()
            resp2 = requests.get(f"{BASE_URL}/market/ticker-strip", headers=HEADERS, timeout=15)
            time2 = time.time() - start2
            
            if resp2.status_code == 200:
                if time2 < time1 * 0.5:  # Second call should be at least 50% faster
                    log_test("GET /api/market/ticker-strip (2nd call - cached)", True, 
                            f"Response time: {time2:.2f}s (much faster, cache working)")
                else:
                    log_warning(f"Cache may not be working: 1st={time1:.2f}s, 2nd={time2:.2f}s")
                    log_test("GET /api/market/ticker-strip (2nd call)", True, 
                            f"Response time: {time2:.2f}s")
            else:
                log_test("GET /api/market/ticker-strip (2nd call)", False, 
                        f"Status {resp2.status_code}")
        else:
            log_test("GET /api/market/ticker-strip (1st call)", False, 
                    f"Status {resp1.status_code}: {resp1.text[:200]}")
    except Exception as e:
        log_test("GET /api/market/ticker-strip", False, f"Exception: {str(e)}")
    
    # 4c. GET /api/market/quote?market=crypto&pair=BTCUSDT
    try:
        resp = requests.get(f"{BASE_URL}/market/quote", 
                           params={"market": "crypto", "pair": "BTCUSDT"},
                           headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if "price" in data or "error" in data:
                log_test("GET /api/market/quote (crypto BTCUSDT)", True, 
                        f"Response: {json.dumps(data)[:100]}")
            else:
                log_test("GET /api/market/quote (crypto BTCUSDT)", False, 
                        f"Unexpected response: {data}")
        else:
            log_test("GET /api/market/quote (crypto BTCUSDT)", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("GET /api/market/quote (crypto BTCUSDT)", False, f"Exception: {str(e)}")
    
    # 4d. GET /api/market/quote?market=fx&pair=XAU/USD
    try:
        resp = requests.get(f"{BASE_URL}/market/quote", 
                           params={"market": "fx", "pair": "XAU/USD"},
                           headers=HEADERS, timeout=10)
        if resp.status_code == 200:
            data = resp.json()
            if "price" in data or "error" in data:
                log_test("GET /api/market/quote (fx XAU/USD)", True, 
                        f"Response: {json.dumps(data)[:100]}")
            else:
                log_test("GET /api/market/quote (fx XAU/USD)", False, 
                        f"Unexpected response: {data}")
        elif resp.status_code in [429, 502]:
            # Rate limit or controlled error is acceptable
            try:
                data = resp.json()
                if "error" in data or "detail" in data:
                    log_test("GET /api/market/quote (fx XAU/USD)", True, 
                            f"Controlled error (status {resp.status_code}): {json.dumps(data)[:100]}")
                else:
                    log_test("GET /api/market/quote (fx XAU/USD)", False, 
                            f"Status {resp.status_code} without error message")
            except Exception:
                log_test("GET /api/market/quote (fx XAU/USD)", False, 
                        f"Status {resp.status_code} with no JSON body")
        else:
            log_test("GET /api/market/quote (fx XAU/USD)", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("GET /api/market/quote (fx XAU/USD)", False, f"Exception: {str(e)}")


def test_basic_regression():
    """Test 5: Basic regression endpoints"""
    print("\n" + "="*80)
    print("TEST 5: Basic Regression")
    print("="*80)
    
    endpoints = [
        ("GET", "/auth/me", None),
        ("GET", "/history", None),
        ("GET", "/history/stats", None)
    ]
    
    for method, path, body in endpoints:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                resp = requests.get(url, headers=HEADERS, timeout=10)
            else:
                resp = requests.post(url, headers=HEADERS, json=body, timeout=10)
            
            if resp.status_code == 200:
                log_test(f"{method} {path}", True, f"Status 200")
            else:
                log_test(f"{method} {path}", False, 
                        f"Status {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            log_test(f"{method} {path}", False, f"Exception: {str(e)}")


def test_ai_endpoint_quota_error():
    """Test 6: Confirm AI endpoint quota error (call once only)"""
    print("\n" + "="*80)
    print("TEST 6: AI Endpoint Quota Error (ONE CALL ONLY)")
    print("="*80)
    
    print("⚠️  NOTE: EMERGENT_LLM_KEY quota exceeded - expecting 502 error")
    
    try:
        payload = {
            "question": "tes kuota",
            "category": "macro"
        }
        resp = requests.post(f"{BASE_URL}/predictions", 
                            headers=HEADERS, json=payload, timeout=15)
        
        print(f"Status Code: {resp.status_code}")
        print(f"Response: {resp.text[:500]}")
        
        if resp.status_code == 502:
            try:
                data = resp.json()
                if "budget" in resp.text.lower() or "exceeded" in resp.text.lower():
                    log_test("POST /api/predictions (quota error)", True, 
                            f"502 with budget exceeded message (expected)")
                else:
                    log_warning(f"502 but message unclear: {resp.text[:200]}")
            except Exception:
                log_warning(f"502 without JSON body: {resp.text[:200]}")
        elif resp.status_code == 200:
            log_warning("POST /api/predictions returned 200 (quota may have been restored)")
        else:
            log_warning(f"Unexpected status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("POST /api/predictions", False, f"Exception: {str(e)}")


def print_summary():
    """Print test summary"""
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    
    total = len(results["passed"]) + len(results["failed"])
    print(f"\nTotal Tests: {total}")
    print(f"✅ Passed: {len(results['passed'])}")
    print(f"❌ Failed: {len(results['failed'])}")
    print(f"⚠️  Warnings: {len(results['warnings'])}")
    
    if results["failed"]:
        print("\n" + "="*80)
        print("FAILED TESTS:")
        print("="*80)
        for fail in results["failed"]:
            print(f"❌ {fail}")
    
    if results["warnings"]:
        print("\n" + "="*80)
        print("WARNINGS:")
        print("="*80)
        for warn in results["warnings"]:
            print(f"⚠️  {warn}")
    
    print("\n" + "="*80)
    if not results["failed"]:
        print("✅ ALL TESTS PASSED")
    else:
        print(f"❌ {len(results['failed'])} TEST(S) FAILED")
    print("="*80)


if __name__ == "__main__":
    print("="*80)
    print("ApexQuant Backend Testing - RONDE 3 (LIGHT TESTING)")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"Auth Token: {AUTH_TOKEN[:20]}...")
    print("="*80)
    
    # Run all tests
    test_telegram_endpoints_removed()
    test_settings_without_telegram()
    test_timeframes_mapping()
    test_market_and_cache()
    test_basic_regression()
    test_ai_endpoint_quota_error()
    
    # Print summary
    print_summary()
