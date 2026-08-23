#!/usr/bin/env python3
"""
Test evaluate-loss and ticker-strip endpoints
"""
import requests
import time
import json

BASE_URL = "https://github-clone-deploy-3.preview.emergentagent.com/api"
AUTH_TOKEN = "test-session-token-apexquant-2026"
HEADERS = {
    "Authorization": f"Bearer {AUTH_TOKEN}",
    "Content-Type": "application/json"
}

print("="*80)
print("ADDITIONAL TESTS: evaluate-loss and ticker-strip")
print("="*80)

# Test 1: Get latest analysis from history
print("\n1. Getting latest analysis from history...")
try:
    resp = requests.get(f"{BASE_URL}/history", headers=HEADERS, timeout=10)
    if resp.status_code == 200:
        history = resp.json()
        if history and len(history) > 0:
            analysis_id = history[0].get("analysis_id")
            print(f"✅ Found latest analysis: {analysis_id}")
            print(f"   - pair: {history[0].get('pair')}")
            print(f"   - mode: {history[0].get('mode')}")
            print(f"   - source: {history[0].get('source')}")
            
            # Test 2: POST /api/analyses/{analysis_id}/evaluate-loss
            print(f"\n2. Testing POST /api/analyses/{analysis_id}/evaluate-loss...")
            print("   ⚠️  NOTE: This is a synchronous AI call, may take 15-60s")
            
            try:
                start_time = time.time()
                resp_loss = requests.post(
                    f"{BASE_URL}/analyses/{analysis_id}/evaluate-loss",
                    headers=HEADERS,
                    timeout=90
                )
                response_time = time.time() - start_time
                
                print(f"   Response time: {response_time:.2f}s")
                
                if resp_loss.status_code == 200:
                    data = resp_loss.json()
                    loss_postmortem = data.get("loss_postmortem", "")
                    
                    if loss_postmortem:
                        try:
                            pm_data = json.loads(loss_postmortem)
                            print(f"   ✅ Post-mortem generated successfully")
                            print(f"   - Keys: {list(pm_data.keys())}")
                            
                            # Check for Indonesian
                            pm_text = json.dumps(pm_data, ensure_ascii=False)
                            indonesian_words = ["dan", "yang", "dengan", "pada", "untuk", "dari"]
                            has_indonesian = any(word in pm_text.lower() for word in indonesian_words)
                            
                            if has_indonesian:
                                print(f"   ✅ Post-mortem in Indonesian (Bahasa Indonesia)")
                            else:
                                print(f"   ⚠️  No Indonesian words detected")
                            
                            # Show sample
                            if "root_cause" in pm_data:
                                print(f"\n   Sample root_cause:")
                                print(f"   {pm_data['root_cause'][:200]}...")
                            
                            print(f"\n   ✅✅✅ POST /api/analyses/{{id}}/evaluate-loss WORKING ✅✅✅")
                        except json.JSONDecodeError:
                            print(f"   ❌ loss_postmortem is not valid JSON")
                    else:
                        print(f"   ❌ No loss_postmortem in response")
                else:
                    print(f"   ❌ Status {resp_loss.status_code}: {resp_loss.text[:200]}")
            except Exception as e:
                print(f"   ❌ Exception: {str(e)}")
        else:
            print("❌ No analyses in history")
    else:
        print(f"❌ Failed to get history: status {resp.status_code}")
except Exception as e:
    print(f"❌ Exception: {str(e)}")

# Test 3: GET /api/market/ticker-strip
print(f"\n3. Testing GET /api/market/ticker-strip...")
try:
    start_time = time.time()
    resp = requests.get(f"{BASE_URL}/market/ticker-strip", headers=HEADERS, timeout=20)
    response_time = time.time() - start_time
    
    print(f"   Response time: {response_time:.2f}s")
    
    if resp.status_code == 200:
        data = resp.json()
        print(f"   ✅ Ticker strip retrieved successfully")
        print(f"   - Number of tickers: {len(data)}")
        if data:
            print(f"   - Sample ticker: {data[0]}")
        print(f"\n   ✅✅✅ GET /api/market/ticker-strip WORKING ✅✅✅")
    else:
        print(f"   ❌ Status {resp.status_code}: {resp.text[:200]}")
except Exception as e:
    print(f"   ❌ Exception: {str(e)}")

print(f"\n{'='*80}")
print("ADDITIONAL TESTS COMPLETE")
print(f"{'='*80}")
