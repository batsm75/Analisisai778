#!/usr/bin/env python3
"""
Retry test for XAU/USD Scalping after rate limit reset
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

def poll_job(job_id: str, max_wait_seconds: int = 360, poll_interval: int = 4):
    """Poll job status until done/error or timeout"""
    start_time = time.time()
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > max_wait_seconds:
            print(f"❌ Job {job_id} polling timeout after {elapsed:.1f}s")
            return None
        
        try:
            resp = requests.get(f"{BASE_URL}/analyses/job/{job_id}", headers=HEADERS, timeout=10)
            if resp.status_code != 200:
                print(f"❌ Job polling failed: status {resp.status_code}")
                return None
            
            job_data = resp.json()
            status = job_data.get("status")
            
            print(f"  ⏱️  Job {job_id} status: {status} (elapsed: {elapsed:.1f}s)")
            
            if status == "done":
                print(f"  ✅ Job completed in {elapsed:.1f}s")
                return job_data
            elif status == "error":
                error_msg = job_data.get("error", "Unknown error")
                print(f"  ❌ Job failed: {error_msg}")
                return job_data
            
            # Still queued or running, wait and retry
            time.sleep(poll_interval)
            
        except Exception as e:
            print(f"❌ Job polling exception: {str(e)}")
            return None


print("="*80)
print("RETRY TEST: XAU/USD Scalping (after rate limit reset)")
print("="*80)

# POST /api/analyses/live
payload = {
    "market": "fx",
    "pair": "XAU/USD",
    "mode": "Scalping"
}

try:
    start_time = time.time()
    resp = requests.post(f"{BASE_URL}/analyses/live", headers=HEADERS, json=payload, timeout=10)
    response_time = time.time() - start_time
    
    print(f"Response time: {response_time:.2f}s")
    
    if resp.status_code == 200:
        data = resp.json()
        print(f"Response: {json.dumps(data, indent=2)}")
        
        job_id = data.get("job_id")
        status = data.get("status")
        timeframes = data.get("timeframes")
        
        if job_id and status == "queued" and timeframes == ["M5", "M15", "M30"]:
            print(f"✅ POST /api/analyses/live: job_id={job_id}, status=queued, timeframes={timeframes}")
            
            # Poll job
            print(f"\nPolling job {job_id}...")
            job_result = poll_job(job_id, max_wait_seconds=360, poll_interval=4)
            
            if job_result and job_result.get("status") == "done":
                analysis_id = job_result.get("analysis_id")
                print(f"\n✅ Job completed successfully, analysis_id={analysis_id}")
                
                # Fetch and verify analysis
                resp_analysis = requests.get(f"{BASE_URL}/analyses/{analysis_id}", headers=HEADERS, timeout=10)
                if resp_analysis.status_code == 200:
                    analysis = resp_analysis.json()
                    
                    print(f"\n✅ Analysis retrieved successfully")
                    print(f"  - source: {analysis.get('source')}")
                    print(f"  - market: {analysis.get('market')}")
                    print(f"  - pair: {analysis.get('pair')}")
                    print(f"  - mode: {analysis.get('mode')}")
                    
                    inputs = analysis.get("inputs", {})
                    print(f"  - timeframes: {inputs.get('timeframes')}")
                    print(f"  - ai_provider: {inputs.get('ai_provider')}")
                    print(f"  - ai_model: {inputs.get('ai_model')}")
                    
                    indicators_by_tf = inputs.get("indicators_by_tf", {})
                    print(f"  - indicators_by_tf keys: {list(indicators_by_tf.keys())}")
                    
                    setup = analysis.get("setup", {})
                    print(f"  - setup.bias: {setup.get('bias')}")
                    print(f"  - setup.confidence: {setup.get('confidence')}")
                    print(f"  - setup.risk_reward: {setup.get('risk_reward')}")
                    
                    # Check Indonesian narration
                    technical_reasoning = setup.get("technical_reasoning", "")
                    market_structure = setup.get("market_structure", "")
                    print(f"  - technical_reasoning length: {len(technical_reasoning)} chars")
                    print(f"  - market_structure length: {len(market_structure)} chars")
                    
                    # Sample of narration
                    if technical_reasoning:
                        print(f"\n  Sample technical_reasoning (first 200 chars):")
                        print(f"  {technical_reasoning[:200]}...")
                    
                    # Verify all requirements
                    checks = []
                    checks.append(("source=='live'", analysis.get('source') == 'live'))
                    checks.append(("timeframes==['M5','M15','M30']", inputs.get('timeframes') == ['M5','M15','M30']))
                    checks.append(("has M5 indicators", 'M5' in indicators_by_tf))
                    checks.append(("has M15 indicators", 'M15' in indicators_by_tf))
                    checks.append(("has M30 indicators", 'M30' in indicators_by_tf))
                    checks.append(("ai_provider=='gemini'", inputs.get('ai_provider') == 'gemini'))
                    checks.append(("ai_model filled", bool(inputs.get('ai_model'))))
                    checks.append(("setup.bias exists", bool(setup.get('bias'))))
                    checks.append(("setup.entry_zone exists", bool(setup.get('entry_zone'))))
                    checks.append(("setup.stop_loss exists", 'stop_loss' in setup))
                    checks.append(("setup.take_profits exists", bool(setup.get('take_profits'))))
                    checks.append(("setup.risk_reward exists", 'risk_reward' in setup))
                    checks.append(("setup.confidence exists", 'confidence' in setup))
                    
                    # Check Indonesian
                    indonesian_words = ["dan", "yang", "dengan", "pada", "untuk", "dari"]
                    has_indonesian = any(word in technical_reasoning.lower() or word in market_structure.lower() 
                                        for word in indonesian_words)
                    checks.append(("Indonesian narration", has_indonesian))
                    
                    print(f"\n{'='*80}")
                    print("VERIFICATION RESULTS:")
                    print(f"{'='*80}")
                    all_passed = True
                    for check_name, passed in checks:
                        status_icon = "✅" if passed else "❌"
                        print(f"{status_icon} {check_name}")
                        if not passed:
                            all_passed = False
                    
                    print(f"\n{'='*80}")
                    if all_passed:
                        print("✅✅✅ ALL VERIFICATIONS PASSED - XAU/USD SCALPING WORKING PERFECTLY ✅✅✅")
                    else:
                        print("❌ SOME VERIFICATIONS FAILED")
                    print(f"{'='*80}")
                else:
                    print(f"❌ Failed to fetch analysis: status {resp_analysis.status_code}")
            elif job_result and job_result.get("status") == "error":
                print(f"\n❌ Job failed with error: {job_result.get('error')}")
            else:
                print(f"\n❌ Job polling failed or timeout")
        else:
            print(f"❌ Invalid response structure")
    else:
        print(f"❌ POST failed: status {resp.status_code}: {resp.text[:200]}")

except Exception as e:
    print(f"❌ Exception: {str(e)}")
