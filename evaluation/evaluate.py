import os
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from unittest.mock import patch
from contextlib import contextmanager

# Ensure project root is in sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from assistant_core import assistant_instance
from services.gemini_router import gemini_router, GeminiIntent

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
    """Runs the deterministic regex/keyword router against all test cases."""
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
        "intent_accuracy": round((correct_intents / n) * 100, 2),
        "param_accuracy": round((correct_params / n) * 100, 2),
        "valid_schema_rate": 100.0,
        "clarification_accuracy": round((correct_clarifications / max(total_clarifications, 1)) * 100, 2),
        "unsupported_accuracy": round((correct_unsupported / max(total_unsupported, 1)) * 100, 2),
        "avg_latency_ms": round(sum(latencies) / n, 2),
        "results": results
    }


def evaluate_gemini_llm(test_cases: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Runs the Gemini LLM router against all test cases."""
    if not gemini_router.is_available():
        return {
            "router": "gemini_llm",
            "available": False,
            "message": "GEMINI_API_KEY is not configured in environment. Fallback router verified."
        }

    results = []
    correct_intents = 0
    correct_params = 0
    correct_clarifications = 0
    correct_unsupported = 0
    valid_schema_count = 0
    total_clarifications = 0
    total_unsupported = 0
    latencies = []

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
        intent_obj = gemini_router.route(query)
        elapsed_ms = (time.perf_counter() - start_t) * 1000
        latencies.append(elapsed_ms)

        if intent_obj is not None:
            valid_schema_count += 1
            detected_intent = intent_obj.intent
            detected_target = intent_obj.target
            detected_query = intent_obj.query
            detected_params = intent_obj.parameters
        else:
            detected_intent = "FALLBACK_NULL"
            detected_target = None
            detected_query = None
            detected_params = {}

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
        "router": "gemini_llm",
        "available": True,
        "total_cases": n,
        "intent_accuracy": round((correct_intents / n) * 100, 2),
        "param_accuracy": round((correct_params / n) * 100, 2),
        "valid_schema_rate": round((valid_schema_count / n) * 100, 2),
        "clarification_accuracy": round((correct_clarifications / max(total_clarifications, 1)) * 100, 2),
        "unsupported_accuracy": round((correct_unsupported / max(total_unsupported, 1)) * 100, 2),
        "avg_latency_ms": round(sum(latencies) / n, 2),
        "results": results
    }


def run_evaluation():
    print("=" * 70, flush=True)
    print("      DESK AI ASSISTANT -- ROUTER EVALUATION BENCHMARK", flush=True)
    print("=" * 70, flush=True)

    if not TEST_CASES_PATH.is_file():
        print(f"Error: test cases file not found at {TEST_CASES_PATH}", flush=True)
        return

    with open(TEST_CASES_PATH, "r", encoding="utf-8") as f:
        test_cases = json.load(f)

    print(f"Loaded {len(test_cases)} test cases from {TEST_CASES_PATH.name}\n", flush=True)

    # 1. Run Baseline
    print("--> Running Deterministic Baseline Evaluation...", flush=True)
    baseline_metrics = evaluate_deterministic_baseline(test_cases)
    print("    Baseline complete.", flush=True)

    # 2. Run Gemini LLM (if configured)
    print("--> Running Gemini LLM Router Evaluation...", flush=True)
    gemini_metrics = evaluate_gemini_llm(test_cases)
    if gemini_metrics.get("available"):
        print("    Gemini LLM complete.", flush=True)
    else:
        print(f"    Notice: {gemini_metrics.get('message')}", flush=True)

    # Print summary table
    print("\n" + "=" * 70, flush=True)
    print(f"{'METRIC':<30} | {'BASELINE (REGEX)':<18} | {'GEMINI LLM':<18}", flush=True)
    print("-" * 70, flush=True)
    print(f"{'Intent Accuracy':<30} | {baseline_metrics['intent_accuracy']:>16}% | {gemini_metrics.get('intent_accuracy', 'N/A (No API Key)'):>18}{'%' if gemini_metrics.get('available') else ''}", flush=True)
    print(f"{'Parameter Accuracy':<30} | {baseline_metrics['param_accuracy']:>16}% | {gemini_metrics.get('param_accuracy', 'N/A (No API Key)'):>18}{'%' if gemini_metrics.get('available') else ''}", flush=True)
    print(f"{'Valid Schema Rate':<30} | {baseline_metrics['valid_schema_rate']:>16}% | {gemini_metrics.get('valid_schema_rate', 'N/A (No API Key)'):>18}{'%' if gemini_metrics.get('available') else ''}", flush=True)
    print(f"{'Clarification Accuracy':<30} | {baseline_metrics['clarification_accuracy']:>16}% | {gemini_metrics.get('clarification_accuracy', 'N/A (No API Key)'):>18}{'%' if gemini_metrics.get('available') else ''}", flush=True)
    print(f"{'Unsupported Handling':<30} | {baseline_metrics['unsupported_accuracy']:>16}% | {gemini_metrics.get('unsupported_accuracy', 'N/A (No API Key)'):>18}{'%' if gemini_metrics.get('available') else ''}", flush=True)
    print(f"{'Average Latency':<30} | {baseline_metrics['avg_latency_ms']:>14}ms | {str(gemini_metrics.get('avg_latency_ms', 'N/A')) + 'ms' if gemini_metrics.get('available') else 'N/A':>18}", flush=True)
    print("=" * 70, flush=True)

    # Save output
    output_data = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "baseline": baseline_metrics,
        "gemini": gemini_metrics
    }
    with open(RESULTS_PATH, "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)

    print(f"\nDetailed evaluation results saved to: {RESULTS_PATH}\n", flush=True)


if __name__ == "__main__":
    run_evaluation()
