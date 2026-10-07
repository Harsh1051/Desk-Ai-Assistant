import os
import sys
from pathlib import Path
from unittest.mock import patch

BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from assistant_core import assistant_instance
from services.gemini_router import gemini_router, GeminiIntent
from app import app


def run_regression_tests():
    print("=" * 70)
    print("      DESK AI ASSISTANT — REGRESSION TEST SUITE")
    print("=" * 70)
    passed = 0
    total = 0

    def assert_test(name, condition, extra_msg=""):
        nonlocal passed, total
        total += 1
        if condition:
            print(f" [PASS] Test {total}: {name}")
            passed += 1
        else:
            print(f" [FAIL] Test {total}: {name} - {extra_msg}")

    # Mock OS side effects so test run does not pop up windows or lock workstation
    with patch("os.system", return_value=0), \
         patch("webbrowser.open", return_value=True), \
         patch.object(assistant_instance, "search_and_stream_music", return_value={"success": True, "title": "Believer", "stream_url": "mock://audio"}), \
         patch.object(assistant_instance, "get_next_recommended_track", return_value={"success": True, "title": "Recommended Track"}), \
         patch.object(assistant_instance, "adjust_system_volume", return_value=True), \
         patch.object(assistant_instance, "capture_screenshot", return_value={"success": True, "filename": "mock.png"}), \
         patch.object(assistant_instance, "speak", return_value=None):

        # Test 1: Open Chrome (Deterministic Baseline & Gemini Dispatch)
        r = assistant_instance.execute_command("open chrome", skip_tts=True)
        assert_test("Open Chrome", r["success"] and r["action"] == "app_launch" and r["data"].get("app") == "Google Chrome")

        # Test 2: Open Calculator
        r = assistant_instance.execute_command("open calculator", skip_tts=True)
        assert_test("Open Calculator", r["success"] and r["action"] == "app_launch" and r["data"].get("app") == "Calculator")

        # Test 3: Play Music
        r = assistant_instance.execute_command("play Believer by Imagine Dragons", skip_tts=True)
        assert_test("Play Music", r["success"] and r["action"] == "music_stream")

        # Test 4: Knowledge Question
        r = assistant_instance.execute_command("what is the capital of france", skip_tts=True)
        assert_test("Knowledge Question", r["success"] and r["action"] == "knowledge" and "Paris" in r["response"])

        # Test 5: Web Destination
        r = assistant_instance.execute_command("open youtube", skip_tts=True)
        assert_test("Web Destination", r["success"] and r["action"] == "web" and "youtube.com" in r["data"].get("url", ""))

        # Test 6: Volume Command
        r = assistant_instance.execute_command("volume up", skip_tts=True)
        assert_test("Volume Command", r["success"] and r["action"] == "system_volume")

        # Test 7: Unknown Request (Fallback gracefully handles unknown/out of scope)
        r = assistant_instance.execute_command("order a large pepperoni pizza", skip_tts=True)
        assert_test("Unknown Request", r["success"] and r["action"] in ("knowledge", "general"))

        # Test 8: Ambiguous Request (Gemini Dispatch Clarification)
        intent_clar = GeminiIntent(intent="NEEDS_CLARIFICATION", parameters={"missing_field": "target", "reason": "No app specified"})
        act, resp, extra = assistant_instance._dispatch_intent(intent_clar, "open that app")
        assert_test("Ambiguous Request (Clarification)", act == "clarification" and "Which application" in resp)

        # Test 9: Gemini API Unavailable (Graceful Fallback)
        with patch.object(gemini_router, "is_available", return_value=False):
            r = assistant_instance.execute_command("what time is it", skip_tts=True)
            assert_test("Gemini API Unavailable -> Deterministic Fallback", r["success"] and r["action"] == "time" and r["data"].get("router") == "deterministic")

        # Test 10: Invalid Gemini Response (Schema violation / Forbidden keys -> Fallback)
        with patch.object(gemini_router, "is_available", return_value=True), \
             patch.object(gemini_router, "route", return_value=None):
            r = assistant_instance.execute_command("volume down", skip_tts=True)
            assert_test("Invalid Gemini Output -> Safe Fallback", r["success"] and r["action"] == "system_volume" and r["data"].get("router") == "deterministic_fallback")

        # Test 11: Flask HTTP Endpoints (/api/command)
        client = app.test_client()
        res = client.post("/api/command", json={"query": "date", "persona": "male", "lang": "en"})
        assert_test("Flask /api/command HTTP 200", res.status_code == 200 and res.json.get("success") is True)

        # Test 12: Flask Service Worker (/sw.js)
        res_sw = client.get("/sw.js")
        assert_test("Service Worker /sw.js Available", res_sw.status_code == 200 and "application/javascript" in res_sw.content_type)

        # Test 13: Network Status Route (/api/network-status)
        res_net = client.get("/api/network-status")
        assert_test("Network Status Route", res_net.status_code == 200 and "online" in res_net.json)

    print("=" * 70)
    print(f"Results: {passed}/{total} tests passed ({round((passed/total)*100, 1)}%)")
    print("=" * 70)
    return passed == total


if __name__ == "__main__":
    success = run_regression_tests()
    sys.exit(0 if success else 1)
