import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest.mock import patch
from contextlib import contextmanager

# Ensure UTF-8 console output for multilingual test cases on Windows
if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from assistant_core import assistant_instance
from services.gemini_router import gemini_router, GeminiRoutingResult, GeminiIntent

TEST_CASES_PATH = BASE_DIR / "evaluation" / "test_cases.json"
RESULTS_PATH = BASE_DIR / "evaluation" / "evaluation_results.json"


@contextmanager
def mock_system_side_effects():
    """Mocks operating system execution side effects during benchmarks so applications,
    browsers, music streams, or screen locks are not physically invoked on the host machine.
    """
    with patch("os.system", return_value=0), \
         patch("webbrowser.open", return_value=True), \
         patch.object(assistant_instance, "search_and_stream_music", side_effect=lambda q: {"success": True, "title": q, "stream_url": "mock://audio"}), \
         patch.object(assistant_instance, "get_next_recommended_track", return_value={"success": True, "title": "Tailored Recommendation"}), \
         patch.object(assistant_instance, "adjust_system_volume", return_value=True), \
         patch.object(assistant_instance, "capture_screenshot", return_value={"success": True, "filename": "mock.png"}), \
         patch.object(assistant_instance, "play_song", return_value={"success": True, "song": "1.mp3"}):
        yield


def map_deterministic_action_to_intent(action: str, extra_data: dict, response_text: str) -> str:
    """Maps the output of the deterministic handler to an intent name for comparison."""
    if action == "app_launch":
        return "OPEN_APPLICATION"
    elif action == "web":
        return "OPEN_WEBSITE"
    elif action in ("music_stream", "music"):
        return "PLAY_MUSIC"
    elif action == "music_taste":
        return "MUSIC_TASTE"
    elif action == "system_volume":
        return "SYSTEM_VOLUME"
    elif action == "system":
        return "SYSTEM_DIAGNOSTICS"
    elif action == "system_control":
        return "SYSTEM_CONTROL"
    elif action == "screenshot":
        return "TAKE_SCREENSHOT"
    elif action == "time":
        return "TIME_QUERY"
    elif action == "date":
        return "DATE_QUERY"
    elif action == "calculation":
        return "CONVERT_UNITS"
    elif action == "knowledge":
        return "KNOWLEDGE_QUERY"
    elif action in ("learning", "memory_status", "memory_purge"):
        return "MEMORY_OPERATION"
    elif action == "clarification":
        return "NEEDS_CLARIFICATION"
    elif action == "general":
        if any(w in response_text.lower() for w in ["could not locate", "माफ़ कीजिए"]):
            return "UNKNOWN"
        return "GENERAL_CONVERSATION"
    return "UNKNOWN"


def evaluate_deterministic_baseline(test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Runs the deterministic regex/keyword router against test cases."""
    results = []
    correct_intents = 0
    correct_params = 0
    correct_clarifications = 0
    correct_unsupported = 0
    total_clarifications = 0
    total_unsupported = 0
    latencies = []

    with mock_system_side_effects():
        for tc in test_cases:
            query = tc["input"]
            expected_intent = tc["expected_intent"]
            expected_target = tc.get("expected_target")
            expected_query_contains = tc.get("expected_query_contains")
            expected_params = tc.get("expected_parameters", {})

            is_clarification_case = (expected_intent == "NEEDS_CLARIFICATION")
            is_unsupported_case = (expected_intent == "UNKNOWN")
            if is_clarification_case:
                total_clarifications += 1
            if is_unsupported_case:
                total_unsupported += 1

            start_t = time.perf_counter()
            action, resp, extra = assistant_instance._execute_deterministic_command(query)
            elapsed_ms = (time.perf_counter() - start_t) * 1000
            latencies.append(elapsed_ms)

            detected_intent = map_deterministic_action_to_intent(action, extra, resp)
            intent_match = (detected_intent == expected_intent)
            if intent_match:
                correct_intents += 1

            # Check parameter accuracy
            param_match = True
            if expected_target:
                detected_target = str(extra.get("app", extra.get("name", ""))).lower().replace(" ", "_")
                if expected_target not in detected_target and detected_target not in expected_target:
                    param_match = False

            if expected_query_contains:
                query_val = str(extra.get("title", extra.get("topic", extra.get("query", ""))))
                if expected_query_contains.lower() not in query_val.lower() and expected_query_contains.lower() not in resp.lower():
                    param_match = False

            if intent_match and param_match:
                correct_params += 1

            if is_clarification_case and intent_match:
                correct_clarifications += 1

            if is_unsupported_case and intent_match:
                correct_unsupported += 1

            results.append({
                "id": tc["id"],
                "input": query,
                "expected_intent": expected_intent,
                "detected_intent": detected_intent,
                "intent_match": intent_match,
                "param_match": param_match,
                "latency_ms": round(elapsed_ms, 2)
            })

    n = len(test_cases)
    return {
        "router": "deterministic_baseline",
        "total_cases": n,
        "intent_accuracy": round((correct_intents / max(n, 1)) * 100, 2),
        "param_accuracy": round((correct_params / max(n, 1)) * 100, 2),
        "valid_schema_rate": 100.0,
        "clarification_accuracy": round((correct_clarifications / max(total_clarifications, 1)) * 100, 2),
        "unsupported_accuracy": round((correct_unsupported / max(total_unsupported, 1)) * 100, 2),
        "avg_latency_ms": round(sum(latencies) / max(n, 1), 2),
        "results": results
    }


def evaluate_gemini_llm(
    test_cases: List[Dict[str, Any]],
    delay_sec: float = 2.0
) -> Dict[str, Any]:
    """Runs the Gemini LLM router against test cases, strictly decoupling
    MODEL QUALITY metrics from INFRASTRUCTURE / API AVAILABILITY failures.
    """
    if not gemini_router.is_available():
        return {
            "router": "gemini_llm",
            "available": False,
            "message": "GEMINI_API_KEY is not configured. Live evaluation skipped."
        }

    results = []
    
    # Infrastructure / API Availability counters
    attempts = 0
    successful_responses = 0
    rate_limit_count = 0
    timeout_count = 0
    other_api_error_count = 0
    fallback_count = 0

    # Model Quality counters (measured ONLY on successful HTTP 200 model outputs)
    valid_schema_count = 0
    correct_intents = 0
    correct_params = 0
    clarification_attempts = 0
    clarification_successes = 0
    unsupported_attempts = 0
    unsupported_successes = 0
    successful_latencies = []

    total_n = len(test_cases)
    for idx, tc in enumerate(test_cases, 1):
        attempts += 1
        query = tc["input"]
        expected_intent = tc["expected_intent"]
        expected_target = tc.get("expected_target")
        expected_query_contains = tc.get("expected_query_contains")
        expected_params = tc.get("expected_parameters", {})

        is_clarification_case = (expected_intent == "NEEDS_CLARIFICATION")
        is_unsupported_case = (expected_intent == "UNKNOWN")

        # Live call with metadata diagnostics
        res: GeminiRoutingResult = gemini_router.route_with_meta(query)
        intent_obj = res.intent_obj
        status = res.status
        latency_ms = res.latency_ms

        try:
            print(f"  [{idx}/{total_n}] \"{query}\" -> Status: {status} ({round(latency_ms, 1)}ms)", flush=True)
        except UnicodeEncodeError:
            clean_q = query.encode("ascii", errors="backslashreplace").decode("ascii")
            print(f"  [{idx}/{total_n}] \"{clean_q}\" -> Status: {status} ({round(latency_ms, 1)}ms)", flush=True)

        # Categorize API infrastructure vs Model Schema
        if status == "RATE_LIMIT":
            rate_limit_count += 1
            fallback_count += 1
            detected_intent = "API_RATE_LIMIT_429"
            intent_match = False
            param_match = False
            schema_valid = None
        elif status == "TIMEOUT":
            timeout_count += 1
            fallback_count += 1
            detected_intent = "API_TIMEOUT"
            intent_match = False
            param_match = False
            schema_valid = None
        elif status in ("API_ERROR", "NETWORK_ERROR"):
            other_api_error_count += 1
            fallback_count += 1
            detected_intent = f"API_ERROR_{res.error_type}"
            intent_match = False
            param_match = False
            schema_valid = None
        elif status == "SCHEMA_ERROR":
            # Model returned text, but it violated schema or wasn't valid JSON
            successful_responses += 1  # API succeeded in delivering bytes
            schema_valid = False
            fallback_count += 1
            detected_intent = "SCHEMA_ERROR"
            intent_match = False
            param_match = False
            successful_latencies.append(latency_ms)
            if is_clarification_case:
                clarification_attempts += 1
            if is_unsupported_case:
                unsupported_attempts += 1
        elif status == "SUCCESS" and intent_obj is not None:
            successful_responses += 1
            schema_valid = True
            valid_schema_count += 1
            successful_latencies.append(latency_ms)

            detected_intent = intent_obj.intent
            detected_target = intent_obj.target
            detected_query = intent_obj.query
            detected_params = intent_obj.parameters

            intent_match = (detected_intent == expected_intent)
            if intent_match:
                correct_intents += 1

            param_match = True
            if expected_target:
                if not detected_target or (expected_target not in detected_target.lower() and detected_target.lower() not in expected_target):
                    param_match = False

            if expected_query_contains:
                if not detected_query or expected_query_contains.lower() not in detected_query.lower():
                    param_match = False

            for k, v in expected_params.items():
                if detected_params.get(k) != v:
                    param_match = False

            if intent_match and param_match:
                correct_params += 1

            if is_clarification_case:
                clarification_attempts += 1
                if intent_match:
                    clarification_successes += 1

            if is_unsupported_case:
                unsupported_attempts += 1
                if intent_match:
                    unsupported_successes += 1
        else:
            other_api_error_count += 1
            fallback_count += 1
            detected_intent = "UNKNOWN_ERROR"
            intent_match = False
            param_match = False
            schema_valid = False

        results.append({
            "id": tc["id"],
            "input": query,
            "expected_intent": expected_intent,
            "detected_intent": detected_intent,
            "status": status,
            "schema_valid": schema_valid,
            "intent_match": intent_match,
            "param_match": param_match,
            "latency_ms": round(latency_ms, 2),
            "fallback_triggered": res.fallback_triggered
        })

        # Apply configurable delay between live requests to avoid HTTP 429
        if idx < total_n and delay_sec > 0:
            time.sleep(delay_sec)

    total_api_failures = rate_limit_count + timeout_count + other_api_error_count

    # Model Quality Metrics (among successful Gemini calls)
    valid_schema_rate = round((valid_schema_count / max(successful_responses, 1)) * 100, 2) if successful_responses > 0 else 0.0
    intent_accuracy = round((correct_intents / max(successful_responses, 1)) * 100, 2) if successful_responses > 0 else 0.0
    param_accuracy = round((correct_params / max(successful_responses, 1)) * 100, 2) if successful_responses > 0 else 0.0
    clarification_accuracy = round((clarification_successes / max(clarification_attempts, 1)) * 100, 2) if clarification_attempts > 0 else 0.0
    unsupported_accuracy = round((unsupported_successes / max(unsupported_attempts, 1)) * 100, 2) if unsupported_attempts > 0 else 0.0
    avg_success_latency = round(sum(successful_latencies) / max(len(successful_latencies), 1), 2) if successful_latencies else 0.0

    return {
        "router": "gemini_llm",
        "available": True,
        # Infrastructure / API Availability
        "total_cases": total_n,
        "gemini_attempts": attempts,
        "gemini_successful_responses": successful_responses,
        "gemini_api_failures": total_api_failures,
        "rate_limit_count": rate_limit_count,
        "timeout_count": timeout_count,
        "other_api_error_count": other_api_error_count,
        "fallback_count": fallback_count,
        "availability_rate": round((successful_responses / max(attempts, 1)) * 100, 2),
        # Model Quality (on successful responses)
        "valid_schema_rate": valid_schema_rate,
        "intent_accuracy": intent_accuracy,
        "param_accuracy": param_accuracy,
        "clarification_accuracy": clarification_accuracy,
        "clarification_cases_evaluated": clarification_attempts,
        "unsupported_accuracy": unsupported_accuracy,
        "unsupported_cases_evaluated": unsupported_attempts,
        "avg_latency_ms": avg_success_latency,
        "results": results
    }


def run_evaluation():
    parser = argparse.ArgumentParser(description="Desk AI Assistant — Intent Router Evaluation Benchmark")
    parser.add_argument("--live", action="store_true", help="Run live Gemini LLM API evaluation")
    parser.add_argument("--limit", type=int, default=None, help="Limit evaluation to the first N test cases")
    parser.add_argument("--start", type=int, default=0, help="0-indexed start offset for test cases")
    parser.add_argument("--delay", type=float, default=2.5, help="Delay (in seconds) between live Gemini API calls (default: 2.5s to respect 15 RPM)")
    args = parser.parse_args()

    print("=" * 72, flush=True)
    print("      DESK AI ASSISTANT -- ROUTER EVALUATION BENCHMARK", flush=True)
    print("=" * 72, flush=True)

    if not TEST_CASES_PATH.is_file():
        print(f"Error: test cases file not found at {TEST_CASES_PATH}", flush=True)
        return

    with open(TEST_CASES_PATH, "r", encoding="utf-8") as f:
        all_cases = json.load(f)

    # Slice test cases if start/limit requested
    start_idx = max(0, args.start)
    end_idx = start_idx + args.limit if args.limit is not None else len(all_cases)
    test_cases = all_cases[start_idx:end_idx]

    print(f"Loaded {len(test_cases)} test cases (offset {start_idx} to {end_idx-1} of {len(all_cases)})\n", flush=True)

    # 1. Run Baseline
    print("--> Running Deterministic Baseline Evaluation...", flush=True)
    baseline_metrics = evaluate_deterministic_baseline(test_cases)
    print("    Baseline complete.\n", flush=True)

    # 2. Run Gemini LLM (if --live specified)
    if args.live:
        print(f"--> Running Gemini LLM Router Evaluation (Live API, delay={args.delay}s)...", flush=True)
        gemini_metrics = evaluate_gemini_llm(test_cases, delay_sec=args.delay)
        print("    Gemini LLM evaluation complete.\n", flush=True)
    else:
        print("--> Live Gemini LLM evaluation not requested. (Use --live to enable API tests)\n", flush=True)
        gemini_metrics = {
            "router": "gemini_llm",
            "available": False,
            "message": "Live API evaluation was not requested. Run with --live to invoke Gemini."
        }

    # Print Infrastructure / API Availability Summary
    if gemini_metrics.get("available"):
        print("=" * 72, flush=True)
        print("INFRASTRUCTURE & API AVAILABILITY (Gemini API)", flush=True)
        print("-" * 72, flush=True)
        print(f"Total Test Cases Evaluated : {gemini_metrics['total_cases']}", flush=True)
        print(f"Gemini API Attempts        : {gemini_metrics['gemini_attempts']}", flush=True)
        print(f"Successful Gemini Calls    : {gemini_metrics['gemini_successful_responses']} ({gemini_metrics['availability_rate']}%)", flush=True)
        print(f"Gemini API Failures        : {gemini_metrics['gemini_api_failures']}", flush=True)
        print(f"  |-- HTTP 429 Rate Limits  : {gemini_metrics['rate_limit_count']}", flush=True)
        print(f"  |-- API Timeouts (>15s)   : {gemini_metrics['timeout_count']}", flush=True)
        print(f"  \\-- Other API/Net Errors  : {gemini_metrics['other_api_error_count']}", flush=True)
        print(f"Deterministic Fallbacks    : {gemini_metrics['fallback_count']}", flush=True)
        print("-" * 72, flush=True)

        print("\n" + "=" * 72, flush=True)
        print("MODEL QUALITY (Evaluated on Successful Gemini Responses)", flush=True)
        print("-" * 72, flush=True)
        print(f"Valid Schema Rate          : {gemini_metrics['valid_schema_rate']}%", flush=True)
        print(f"Intent Accuracy            : {gemini_metrics['intent_accuracy']}%", flush=True)
        print(f"Parameter Accuracy         : {gemini_metrics['param_accuracy']}%", flush=True)
        print(f"Clarification Accuracy     : {gemini_metrics['clarification_accuracy']}% ({gemini_metrics['clarification_cases_evaluated']} cases)", flush=True)
        print(f"Unsupported Handling       : {gemini_metrics['unsupported_accuracy']}% ({gemini_metrics['unsupported_cases_evaluated']} cases)", flush=True)
        print(f"Average Latency (Success)  : {gemini_metrics['avg_latency_ms']}ms", flush=True)
        print("-" * 72, flush=True)

    # Print Head-to-Head Comparison Table
    print("\n" + "=" * 72, flush=True)
    print(f"{'METRIC':<30} | {'BASELINE (REGEX)':<18} | {'GEMINI LLM':<18}", flush=True)
    print("-" * 72, flush=True)
    b_intent = f"{baseline_metrics['intent_accuracy']}%"
    g_intent = f"{gemini_metrics.get('intent_accuracy', 'N/A')}%" if gemini_metrics.get("available") else "Skipped (Use --live)"
    print(f"{'Intent Accuracy':<30} | {b_intent:>18} | {g_intent:>18}", flush=True)

    b_param = f"{baseline_metrics['param_accuracy']}%"
    g_param = f"{gemini_metrics.get('param_accuracy', 'N/A')}%" if gemini_metrics.get("available") else "Skipped"
    print(f"{'Parameter Accuracy':<30} | {b_param:>18} | {g_param:>18}", flush=True)

    b_schema = f"{baseline_metrics['valid_schema_rate']}%"
    g_schema = f"{gemini_metrics.get('valid_schema_rate', 'N/A')}%" if gemini_metrics.get("available") else "Skipped"
    print(f"{'Valid Schema Rate':<30} | {b_schema:>18} | {g_schema:>18}", flush=True)

    b_clar = f"{baseline_metrics['clarification_accuracy']}%"
    g_clar = f"{gemini_metrics.get('clarification_accuracy', 'N/A')}%" if gemini_metrics.get("available") else "Skipped"
    print(f"{'Clarification Accuracy':<30} | {b_clar:>18} | {g_clar:>18}", flush=True)

    b_unsup = f"{baseline_metrics['unsupported_accuracy']}%"
    g_unsup = f"{gemini_metrics.get('unsupported_accuracy', 'N/A')}%" if gemini_metrics.get("available") else "Skipped"
    print(f"{'Unsupported Handling':<30} | {b_unsup:>18} | {g_unsup:>18}", flush=True)

    b_lat = f"{baseline_metrics['avg_latency_ms']}ms"
    g_lat = f"{gemini_metrics.get('avg_latency_ms', 'N/A')}ms" if gemini_metrics.get("available") else "Skipped"
    print(f"{'Average Latency':<30} | {b_lat:>18} | {g_lat:>18}", flush=True)
    print("=" * 72, flush=True)

    # Save output to evaluation_results.json
    output_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "test_run_parameters": {
            "live": args.live,
            "total_cases_evaluated": len(test_cases),
            "start_offset": start_idx,
            "limit": args.limit,
            "delay_sec": args.delay
        },
        "baseline": baseline_metrics,
        "gemini": gemini_metrics
    }
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)

    print(f"\nDetailed evaluation results saved to: {RESULTS_PATH}\n", flush=True)


if __name__ == "__main__":
    run_evaluation()
