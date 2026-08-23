#!/usr/bin/env python3
"""
ApexQuant Backend Testing - RONDE 4
Focus: New AI engine (Gemini REST with user API key) + async job-based analysis
Testing the fix for Cloudflare 502 timeout errors
"""
import requests
import time
import json
import base64
from io import BytesIO
from typing import Dict, Any, Optional
from PIL import Image, ImageDraw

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


def create_simple_chart_b64() -> str:
    """Create a simple PNG chart image and return base64 string (without prefix)"""
    img = Image.new('RGB', (800, 500), color='white')
    draw = ImageDraw.Draw(img)
    
    # Draw simple candlestick-like rectangles
    for i in range(10):
        x = 50 + i * 70
        y_high = 100 + (i % 3) * 50
        y_low = y_high + 100
        draw.rectangle([x, y_high, x + 40, y_low], fill='green', outline='black')
    
    # Save to bytes
    buffer = BytesIO()
    img.save(buffer, format='PNG')
    buffer.seek(0)
    
    # Return base64 without prefix
    return base64.b64encode(buffer.read()).decode('utf-8')


def poll_job(job_id: str, max_wait_seconds: int = 360, poll_interval: int = 4) -> Optional[Dict[str, Any]]:
    """Poll job status until done/error or timeout"""
    start_time = time.time()
    
    while True:
        elapsed = time.time() - start_time
        if elapsed > max_wait_seconds:
            log_warning(f"Job {job_id} polling timeout after {elapsed:.1f}s")
            return None
        
        try:
            resp = requests.get(f"{BASE_URL}/analyses/job/{job_id}", headers=HEADERS, timeout=10)
            if resp.status_code != 200:
                log_warning(f"Job polling failed: status {resp.status_code}")
                return None
            
            job_data = resp.json()
            status = job_data.get("status")
            
            print(f"  ⏱️  Job {job_id} status: {status} (elapsed: {elapsed:.1f}s)")
            
            if status == "done":
                print(f"  ✅ Job completed in {elapsed:.1f}s")
                return job_data
            elif status == "error":
                error_msg = job_data.get("error", "Unknown error")
                log_warning(f"Job failed: {error_msg}")
                return job_data
            
            # Still queued or running, wait and retry
            time.sleep(poll_interval)
            
        except Exception as e:
            log_warning(f"Job polling exception: {str(e)}")
            return None


def test_ai_health():
    """Test 1: GET /api/analyses/ai-health"""
    print("\n" + "="*80)
    print("TEST 1: AI Health Check")
    print("="*80)
    
    try:
        resp = requests.get(f"{BASE_URL}/analyses/ai-health", headers=HEADERS, timeout=15)
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"AI Health Response: {json.dumps(data, indent=2)}")
            
            # Check Gemini status
            gemini_status = data.get("gemini", "")
            if gemini_status == "ok":
                log_test("AI Health - Gemini", True, "Gemini is OK")
            else:
                log_test("AI Health - Gemini", False, f"Gemini status: {gemini_status}")
            
            # Check DeepSeek status (402 Insufficient Balance is expected)
            deepseek_status = data.get("deepseek", "")
            if "402" in str(deepseek_status) and "Insufficient Balance" in str(deepseek_status):
                log_test("AI Health - DeepSeek", True, f"DeepSeek 402 Insufficient Balance (expected): {deepseek_status}")
            elif deepseek_status == "ok":
                log_test("AI Health - DeepSeek", True, "DeepSeek is OK")
            else:
                log_warning(f"DeepSeek unexpected status: {deepseek_status}")
        else:
            log_test("GET /api/analyses/ai-health", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    except Exception as e:
        log_test("GET /api/analyses/ai-health", False, f"Exception: {str(e)}")


def test_live_forex_job():
    """Test 2: CORE - Live FOREX job flow (XAU/USD Scalping)"""
    print("\n" + "="*80)
    print("TEST 2: LIVE FOREX Job Flow (XAU/USD Scalping) - CORE TEST")
    print("="*80)
    
    # Step 1: POST /api/analyses/live - should respond in <5s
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
        
        if response_time > 5:
            log_warning(f"Response time {response_time:.2f}s > 5s (should be fast)")
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"Response: {json.dumps(data, indent=2)}")
            
            job_id = data.get("job_id")
            status = data.get("status")
            timeframes = data.get("timeframes")
            
            # Verify response structure
            if not job_id:
                log_test("POST /api/analyses/live - job_id", False, "No job_id in response")
                return
            
            if status != "queued":
                log_test("POST /api/analyses/live - status", False, f"Expected 'queued', got '{status}'")
                return
            
            if timeframes != ["M5", "M15", "M30"]:
                log_test("POST /api/analyses/live - timeframes", False, 
                        f"Expected ['M5','M15','M30'], got {timeframes}")
                return
            
            log_test("POST /api/analyses/live (XAU/USD Scalping)", True, 
                    f"job_id={job_id}, status=queued, timeframes={timeframes}, response_time={response_time:.2f}s")
            
            # Step 2: Poll job status
            print(f"\n  Polling job {job_id}...")
            job_result = poll_job(job_id, max_wait_seconds=360, poll_interval=4)
            
            if not job_result:
                log_test("Job polling (XAU/USD)", False, "Job polling failed or timeout")
                return
            
            if job_result.get("status") == "error":
                error_msg = job_result.get("error", "Unknown error")
                log_test("Job execution (XAU/USD)", False, f"Job failed: {error_msg}")
                return
            
            analysis_id = job_result.get("analysis_id")
            if not analysis_id:
                log_test("Job result - analysis_id", False, "No analysis_id in job result")
                return
            
            log_test("Job polling (XAU/USD)", True, f"Job completed, analysis_id={analysis_id}")
            
            # Step 3: GET /api/analyses/{analysis_id} and verify
            print(f"\n  Fetching analysis {analysis_id}...")
            resp_analysis = requests.get(f"{BASE_URL}/analyses/{analysis_id}", headers=HEADERS, timeout=10)
            
            if resp_analysis.status_code != 200:
                log_test("GET /api/analyses/{analysis_id}", False, 
                        f"Status {resp_analysis.status_code}: {resp_analysis.text[:200]}")
                return
            
            analysis = resp_analysis.json()
            print(f"Analysis keys: {list(analysis.keys())}")
            
            # Verify analysis structure
            checks = []
            
            # Check source
            if analysis.get("source") == "live":
                checks.append(("source=='live'", True, ""))
            else:
                checks.append(("source=='live'", False, f"source={analysis.get('source')}"))
            
            # Check inputs
            inputs = analysis.get("inputs", {})
            
            # Check timeframes
            if inputs.get("timeframes") == ["M5", "M15", "M30"]:
                checks.append(("inputs.timeframes", True, "['M5','M15','M30']"))
            else:
                checks.append(("inputs.timeframes", False, f"{inputs.get('timeframes')}"))
            
            # Check indicators_by_tf
            indicators_by_tf = inputs.get("indicators_by_tf", {})
            has_m5 = "M5" in indicators_by_tf
            has_m15 = "M15" in indicators_by_tf
            has_m30 = "M30" in indicators_by_tf
            if has_m5 and has_m15 and has_m30:
                checks.append(("inputs.indicators_by_tf", True, "Has M5, M15, M30"))
            else:
                checks.append(("inputs.indicators_by_tf", False, 
                             f"Missing TFs: M5={has_m5}, M15={has_m15}, M30={has_m30}"))
            
            # Check AI provider
            if inputs.get("ai_provider") == "gemini":
                checks.append(("inputs.ai_provider", True, "gemini"))
            else:
                checks.append(("inputs.ai_provider", False, f"{inputs.get('ai_provider')}"))
            
            # Check AI model
            ai_model = inputs.get("ai_model", "")
            if ai_model:
                checks.append(("inputs.ai_model", True, ai_model))
            else:
                checks.append(("inputs.ai_model", False, "Empty"))
            
            # Check setup
            setup = analysis.get("setup", {})
            required_setup_fields = ["bias", "entry_zone", "stop_loss", "take_profits", 
                                    "risk_reward", "confidence"]
            missing_fields = [f for f in required_setup_fields if f not in setup]
            if not missing_fields:
                checks.append(("setup fields", True, "All required fields present"))
            else:
                checks.append(("setup fields", False, f"Missing: {missing_fields}"))
            
            # Check Indonesian narration
            technical_reasoning = setup.get("technical_reasoning", "")
            market_structure = setup.get("market_structure", "")
            
            # Check for Indonesian words (dan, yang, dengan, pada, untuk, dari, ini, adalah)
            indonesian_words = ["dan", "yang", "dengan", "pada", "untuk", "dari", "ini", "adalah"]
            has_indonesian = any(word in technical_reasoning.lower() or word in market_structure.lower() 
                                for word in indonesian_words)
            
            if has_indonesian:
                checks.append(("Indonesian narration", True, "Contains Indonesian words"))
            else:
                checks.append(("Indonesian narration", False, "No Indonesian words detected"))
            
            # Log all checks
            all_passed = all(passed for _, passed, _ in checks)
            for check_name, passed, detail in checks:
                log_test(f"Analysis verification - {check_name}", passed, detail)
            
            if all_passed:
                log_test("LIVE FOREX Analysis (XAU/USD Scalping) - COMPLETE", True, 
                        "All verifications passed")
            else:
                log_test("LIVE FOREX Analysis (XAU/USD Scalping) - COMPLETE", False, 
                        "Some verifications failed")
            
        else:
            log_test("POST /api/analyses/live (XAU/USD)", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    
    except Exception as e:
        log_test("POST /api/analyses/live (XAU/USD)", False, f"Exception: {str(e)}")


def test_live_crypto_job():
    """Test 3: Live CRYPTO job flow (BTCUSDT Swing)"""
    print("\n" + "="*80)
    print("TEST 3: LIVE CRYPTO Job Flow (BTCUSDT Swing)")
    print("="*80)
    
    payload = {
        "market": "crypto",
        "pair": "BTCUSDT",
        "mode": "Swing"
    }
    
    try:
        start_time = time.time()
        resp = requests.post(f"{BASE_URL}/analyses/live", headers=HEADERS, json=payload, timeout=10)
        response_time = time.time() - start_time
        
        print(f"Response time: {response_time:.2f}s")
        
        if resp.status_code == 200:
            data = resp.json()
            job_id = data.get("job_id")
            status = data.get("status")
            
            if not job_id or status != "queued":
                log_test("POST /api/analyses/live (BTCUSDT Swing)", False, 
                        f"Invalid response: {data}")
                return
            
            log_test("POST /api/analyses/live (BTCUSDT Swing)", True, 
                    f"job_id={job_id}, status=queued, response_time={response_time:.2f}s")
            
            # Poll job
            print(f"\n  Polling job {job_id}...")
            job_result = poll_job(job_id, max_wait_seconds=360, poll_interval=4)
            
            if not job_result or job_result.get("status") != "done":
                log_test("Job execution (BTCUSDT Swing)", False, 
                        f"Job failed or timeout: {job_result}")
                return
            
            analysis_id = job_result.get("analysis_id")
            log_test("Job polling (BTCUSDT Swing)", True, f"Job completed, analysis_id={analysis_id}")
            
            # Verify analysis
            resp_analysis = requests.get(f"{BASE_URL}/analyses/{analysis_id}", headers=HEADERS, timeout=10)
            if resp_analysis.status_code == 200:
                analysis = resp_analysis.json()
                inputs = analysis.get("inputs", {})
                timeframes = inputs.get("timeframes")
                
                if timeframes == ["H1", "H4", "D1"]:
                    log_test("Analysis verification - timeframes (Swing)", True, "['H1','H4','D1']")
                else:
                    log_test("Analysis verification - timeframes (Swing)", False, 
                            f"Expected ['H1','H4','D1'], got {timeframes}")
                
                # Check indicators_by_tf
                indicators_by_tf = inputs.get("indicators_by_tf", {})
                has_h1 = "H1" in indicators_by_tf
                has_h4 = "H4" in indicators_by_tf
                has_d1 = "D1" in indicators_by_tf
                if has_h1 and has_h4 and has_d1:
                    log_test("Analysis verification - indicators_by_tf (Swing)", True, 
                            "Has H1, H4, D1")
                else:
                    log_test("Analysis verification - indicators_by_tf (Swing)", False, 
                            f"Missing TFs: H1={has_h1}, H4={has_h4}, D1={has_d1}")
            else:
                log_test("GET /api/analyses/{analysis_id} (BTCUSDT)", False, 
                        f"Status {resp_analysis.status_code}")
        else:
            log_test("POST /api/analyses/live (BTCUSDT Swing)", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    
    except Exception as e:
        log_test("POST /api/analyses/live (BTCUSDT Swing)", False, f"Exception: {str(e)}")


def test_upload_job():
    """Test 4: UPLOAD job flow"""
    print("\n" + "="*80)
    print("TEST 4: UPLOAD Job Flow (BTCUSDT Intraday)")
    print("="*80)
    
    # Create simple chart image
    print("Creating simple chart image...")
    chart_b64 = create_simple_chart_b64()
    print(f"Chart image created: {len(chart_b64)} bytes (base64)")
    
    payload = {
        "market": "crypto",
        "pair": "BTCUSDT",
        "mode": "Intraday",
        "images_b64": [chart_b64]
    }
    
    try:
        start_time = time.time()
        resp = requests.post(f"{BASE_URL}/analyses/upload", headers=HEADERS, json=payload, timeout=10)
        response_time = time.time() - start_time
        
        print(f"Response time: {response_time:.2f}s")
        
        if resp.status_code == 200:
            data = resp.json()
            job_id = data.get("job_id")
            status = data.get("status")
            
            if not job_id or status != "queued":
                log_test("POST /api/analyses/upload", False, f"Invalid response: {data}")
                return
            
            log_test("POST /api/analyses/upload (BTCUSDT Intraday)", True, 
                    f"job_id={job_id}, status=queued, response_time={response_time:.2f}s")
            
            # Poll job
            print(f"\n  Polling job {job_id}...")
            job_result = poll_job(job_id, max_wait_seconds=360, poll_interval=4)
            
            if not job_result or job_result.get("status") != "done":
                log_test("Job execution (Upload)", False, f"Job failed or timeout: {job_result}")
                return
            
            analysis_id = job_result.get("analysis_id")
            log_test("Job polling (Upload)", True, f"Job completed, analysis_id={analysis_id}")
            
            # Verify analysis
            resp_analysis = requests.get(f"{BASE_URL}/analyses/{analysis_id}", headers=HEADERS, timeout=10)
            if resp_analysis.status_code == 200:
                analysis = resp_analysis.json()
                
                # Check source
                if analysis.get("source") == "upload":
                    log_test("Analysis verification - source=='upload'", True, "")
                else:
                    log_test("Analysis verification - source=='upload'", False, 
                            f"source={analysis.get('source')}")
                
                # Check timeframes
                inputs = analysis.get("inputs", {})
                timeframes = inputs.get("timeframes")
                if timeframes == ["M15", "H1", "H4"]:
                    log_test("Analysis verification - timeframes (Intraday)", True, "['M15','H1','H4']")
                else:
                    log_test("Analysis verification - timeframes (Intraday)", False, 
                            f"Expected ['M15','H1','H4'], got {timeframes}")
                
                # Check setup
                setup = analysis.get("setup", {})
                if setup and "bias" in setup:
                    log_test("Analysis verification - setup complete", True, 
                            f"bias={setup.get('bias')}, confidence={setup.get('confidence')}")
                else:
                    log_test("Analysis verification - setup complete", False, "Setup incomplete")
            else:
                log_test("GET /api/analyses/{analysis_id} (Upload)", False, 
                        f"Status {resp_analysis.status_code}")
        else:
            log_test("POST /api/analyses/upload", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    
    except Exception as e:
        log_test("POST /api/analyses/upload", False, f"Exception: {str(e)}")


def test_negative_cases():
    """Test 5: Negative test cases"""
    print("\n" + "="*80)
    print("TEST 5: Negative Test Cases")
    print("="*80)
    
    # 5a. GET /api/analyses/job/{nonexistent} -> 404
    try:
        resp = requests.get(f"{BASE_URL}/analyses/job/job_tidakada", headers=HEADERS, timeout=10)
        if resp.status_code == 404:
            log_test("GET /api/analyses/job/nonexistent", True, "404 (expected)")
        else:
            log_test("GET /api/analyses/job/nonexistent", False, 
                    f"Expected 404, got {resp.status_code}")
    except Exception as e:
        log_test("GET /api/analyses/job/nonexistent", False, f"Exception: {str(e)}")
    
    # 5b. POST /api/analyses/upload with empty images_b64 -> 400
    try:
        payload = {
            "market": "crypto",
            "pair": "BTCUSDT",
            "mode": "Intraday",
            "images_b64": []
        }
        resp = requests.post(f"{BASE_URL}/analyses/upload", headers=HEADERS, json=payload, timeout=10)
        if resp.status_code == 400:
            log_test("POST /api/analyses/upload (empty images)", True, "400 (expected)")
        else:
            log_test("POST /api/analyses/upload (empty images)", False, 
                    f"Expected 400, got {resp.status_code}")
    except Exception as e:
        log_test("POST /api/analyses/upload (empty images)", False, f"Exception: {str(e)}")
    
    # 5c. POST /api/analyses/upload with 4 images -> 400
    try:
        chart_b64 = create_simple_chart_b64()
        payload = {
            "market": "crypto",
            "pair": "BTCUSDT",
            "mode": "Intraday",
            "images_b64": [chart_b64, chart_b64, chart_b64, chart_b64]
        }
        resp = requests.post(f"{BASE_URL}/analyses/upload", headers=HEADERS, json=payload, timeout=10)
        if resp.status_code == 400:
            log_test("POST /api/analyses/upload (4 images)", True, "400 (expected)")
        else:
            log_test("POST /api/analyses/upload (4 images)", False, 
                    f"Expected 400, got {resp.status_code}")
    except Exception as e:
        log_test("POST /api/analyses/upload (4 images)", False, f"Exception: {str(e)}")


def test_predictions():
    """Test 6: POST /api/predictions (synchronous)"""
    print("\n" + "="*80)
    print("TEST 6: Predictions (Synchronous)")
    print("="*80)
    
    payload = {
        "question": "Bagaimana dampak rilis CPI AS terhadap XAU/USD?",
        "category": "macro"
    }
    
    try:
        print("⚠️  NOTE: This is a synchronous call, may take 15-60s")
        start_time = time.time()
        resp = requests.post(f"{BASE_URL}/predictions", headers=HEADERS, json=payload, timeout=90)
        response_time = time.time() - start_time
        
        print(f"Response time: {response_time:.2f}s")
        
        if resp.status_code == 200:
            data = resp.json()
            print(f"Prediction keys: {list(data.keys())}")
            
            # Check for Indonesian output
            result = data.get("result", {})
            summary = result.get("summary", "")
            sentiment = result.get("sentiment", "")
            scenarios = result.get("scenarios", [])
            
            # Check for Indonesian words
            indonesian_words = ["dan", "yang", "dengan", "pada", "untuk", "dari", "ini", "adalah", "akan"]
            has_indonesian = any(word in summary.lower() for word in indonesian_words)
            
            if has_indonesian:
                log_test("POST /api/predictions - Indonesian output", True, 
                        f"Summary contains Indonesian words")
            else:
                log_test("POST /api/predictions - Indonesian output", False, 
                        "No Indonesian words detected in summary")
            
            # Check sentiment
            if sentiment in ["BULLISH", "BEARISH", "NEUTRAL"]:
                log_test("POST /api/predictions - sentiment", True, f"sentiment={sentiment}")
            else:
                log_test("POST /api/predictions - sentiment", False, f"Invalid sentiment: {sentiment}")
            
            # Check scenarios
            if scenarios and len(scenarios) > 0:
                log_test("POST /api/predictions - scenarios", True, f"{len(scenarios)} scenarios")
            else:
                log_test("POST /api/predictions - scenarios", False, "No scenarios")
            
            log_test("POST /api/predictions", True, 
                    f"Response time: {response_time:.2f}s, sentiment={sentiment}")
        else:
            log_test("POST /api/predictions", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    
    except Exception as e:
        log_test("POST /api/predictions", False, f"Exception: {str(e)}")


def test_evaluate_loss(analysis_id: Optional[str] = None):
    """Test 7: POST /api/analyses/{analysis_id}/evaluate-loss"""
    print("\n" + "="*80)
    print("TEST 7: Evaluate Loss (Post-mortem)")
    print("="*80)
    
    if not analysis_id:
        # Try to get the latest analysis
        try:
            resp = requests.get(f"{BASE_URL}/history", headers=HEADERS, timeout=10)
            if resp.status_code == 200:
                history = resp.json()
                if history and len(history) > 0:
                    analysis_id = history[0].get("analysis_id")
                    print(f"Using latest analysis_id: {analysis_id}")
        except Exception:
            pass
    
    if not analysis_id:
        log_warning("No analysis_id available for evaluate-loss test, skipping")
        return
    
    try:
        print("⚠️  NOTE: This is a synchronous AI call, may take 15-60s")
        start_time = time.time()
        resp = requests.post(f"{BASE_URL}/analyses/{analysis_id}/evaluate-loss", 
                            headers=HEADERS, timeout=90)
        response_time = time.time() - start_time
        
        print(f"Response time: {response_time:.2f}s")
        
        if resp.status_code == 200:
            data = resp.json()
            loss_postmortem = data.get("loss_postmortem", "")
            
            if loss_postmortem:
                # Try to parse as JSON
                try:
                    pm_data = json.loads(loss_postmortem)
                    print(f"Post-mortem keys: {list(pm_data.keys())}")
                    
                    # Check for Indonesian content
                    pm_text = json.dumps(pm_data, ensure_ascii=False)
                    indonesian_words = ["dan", "yang", "dengan", "pada", "untuk", "dari"]
                    has_indonesian = any(word in pm_text.lower() for word in indonesian_words)
                    
                    if has_indonesian:
                        log_test("POST /api/analyses/{id}/evaluate-loss - Indonesian", True, 
                                "Post-mortem in Indonesian")
                    else:
                        log_test("POST /api/analyses/{id}/evaluate-loss - Indonesian", False, 
                                "No Indonesian detected")
                    
                    log_test("POST /api/analyses/{id}/evaluate-loss", True, 
                            f"Response time: {response_time:.2f}s")
                except json.JSONDecodeError:
                    log_test("POST /api/analyses/{id}/evaluate-loss", False, 
                            "loss_postmortem is not valid JSON")
            else:
                log_test("POST /api/analyses/{id}/evaluate-loss", False, 
                        "No loss_postmortem in response")
        else:
            log_test("POST /api/analyses/{id}/evaluate-loss", False, 
                    f"Status {resp.status_code}: {resp.text[:200]}")
    
    except Exception as e:
        log_test("POST /api/analyses/{id}/evaluate-loss", False, f"Exception: {str(e)}")


def test_regression():
    """Test 8: Quick regression tests"""
    print("\n" + "="*80)
    print("TEST 8: Quick Regression")
    print("="*80)
    
    endpoints = [
        ("GET", "/analyses/timeframes", None),
        ("GET", "/settings", None),
        ("GET", "/history", None),
        ("GET", "/history/stats", None),
        ("GET", "/market/ticker-strip", None)
    ]
    
    for method, path, body in endpoints:
        url = f"{BASE_URL}{path}"
        try:
            if method == "GET":
                resp = requests.get(url, headers=HEADERS, timeout=15)
            else:
                resp = requests.post(url, headers=HEADERS, json=body, timeout=15)
            
            if resp.status_code == 200:
                log_test(f"{method} {path}", True, "200 OK")
            else:
                log_test(f"{method} {path}", False, 
                        f"Status {resp.status_code}: {resp.text[:200]}")
        except Exception as e:
            log_test(f"{method} {path}", False, f"Exception: {str(e)}")


def check_backend_logs():
    """Test 9: Check backend logs for tracebacks"""
    print("\n" + "="*80)
    print("TEST 9: Backend Logs Check")
    print("="*80)
    
    import subprocess
    
    try:
        # Check backend error logs
        result = subprocess.run(
            ["tail", "-n", "100", "/var/log/supervisor/backend.err.log"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        log_content = result.stdout
        
        # Look for tracebacks
        if "Traceback" in log_content:
            log_test("Backend logs - no tracebacks", False, 
                    "Found tracebacks in backend.err.log")
            print("\n⚠️  TRACEBACK FOUND:")
            print("="*80)
            # Print last 50 lines if traceback found
            lines = log_content.split('\n')
            for line in lines[-50:]:
                print(line)
            print("="*80)
        else:
            log_test("Backend logs - no tracebacks", True, "No tracebacks found")
        
        # Check for recent errors (last 20 lines)
        recent_lines = log_content.split('\n')[-20:]
        error_keywords = ["ERROR", "CRITICAL", "Exception", "Error"]
        recent_errors = [line for line in recent_lines 
                        if any(keyword in line for keyword in error_keywords)]
        
        if recent_errors:
            log_warning(f"Found {len(recent_errors)} recent error lines in logs")
            for err in recent_errors[:5]:  # Show first 5
                print(f"  {err}")
        else:
            log_test("Backend logs - no recent errors", True, "Clean logs")
    
    except Exception as e:
        log_warning(f"Could not check backend logs: {str(e)}")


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
        print("✅ ALL CRITICAL TESTS PASSED")
    else:
        print(f"❌ {len(results['failed'])} TEST(S) FAILED")
    print("="*80)


if __name__ == "__main__":
    print("="*80)
    print("ApexQuant Backend Testing - RONDE 4")
    print("Focus: Gemini REST API + Async Job-based Analysis")
    print("="*80)
    print(f"Base URL: {BASE_URL}")
    print(f"Auth Token: {AUTH_TOKEN[:20]}...")
    print("="*80)
    
    # Store analysis_id from live test for evaluate-loss test
    global_analysis_id = None
    
    # Run all tests
    test_ai_health()
    test_live_forex_job()  # CORE TEST - this is the bug user reported
    test_live_crypto_job()
    test_upload_job()
    test_negative_cases()
    test_predictions()
    test_evaluate_loss()  # Will use latest analysis from history
    test_regression()
    check_backend_logs()
    
    # Print summary
    print_summary()
