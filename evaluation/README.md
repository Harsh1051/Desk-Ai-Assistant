# Desk AI Assistant — Intent Understanding Evaluation & Failure Analysis

This evaluation framework benchmarks natural-language intent understanding for Desk AI Assistant across:
1. **Deterministic Baseline**: The legacy regex/keyword matching engine.
2. **Gemini LLM Router**: The natural-language intent understanding layer using Gemini Flash structured output.

---

## 1. Evaluation Architecture & Metrics Decoupling

In real-world deployment on cloud AI endpoints, external API availability is distinct from model understanding quality. Treating an HTTP 429 rate limit or a 15-second network timeout as a "schema error" distorts evaluation metrics. 

Our evaluation framework explicitly distinguishes:
1. **Successful Gemini response**: Valid JSON matching schema on HTTP 200.
2. **Invalid Gemini response/schema**: Model output that violates JSON or contains disallowed keys.
3. **API timeout**: Request exceeding configured deadline (`GEMINI_TIMEOUT=15.0s`).
4. **HTTP 429 rate limit**: Free-tier concurrency / RPM limit exceeded.
5. **Other API/network error**: Non-200 responses or connection drops.
6. **Deterministic fallback**: The architectural safety net that executes the command safely even when the cloud API fails.

### Metrics Tracked

#### Infrastructure & API Availability
- **Gemini Attempts**: Total live API calls initiated.
- **Gemini Successful Responses**: Number of calls returning HTTP 200 and parsed candidates.
- **Gemini API Failures**: Combined count of rate limits, timeouts, and network drops.
  - Rate limit count (HTTP 429)
  - Timeout count (>15s)
  - Other API/network errors
- **Deterministic Fallbacks**: Number of times the deterministic engine protected the user session.
- **Availability Rate (%)**: Successful responses / total attempts.

#### Model Quality (Computed ONLY on Successful Responses)
- **Valid Schema Rate (%)**: Percentage of successful responses adhering strictly to the structured schema without forbidden executable keys.
- **Intent Accuracy (%)**: Percentage of successful responses correctly identifying the intended action.
- **Parameter Extraction Accuracy (%)**: Percentage of successful responses correctly identifying all required arguments (e.g. app name, volume direction, song query).
- **Clarification Accuracy (%)**: Correctly flagging missing or ambiguous inputs as `NEEDS_CLARIFICATION`.
- **Unsupported-Request Accuracy (%)**: Correctly routing out-of-scope requests to `UNKNOWN`.
- **Average Latency (ms)**: End-to-end routing latency for successful calls.

---

## 2. Benchmark Findings & Failure Analysis

### Finding 1: The deterministic baseline has lower intent and parameter performance
The regex baseline scored ~64.29% intent accuracy and ~57.14% parameter accuracy. It performs reliably on exact matches (`open notepad`, `volume up`), but fails on natural conversational framing (`turn down the sound a bit`, `can you lock my workstation screen?`), routing them inappropriately to encyclopedic search.

### Finding 2: Gemini improved parameter extraction and natural variation handling
When the LLM response is received, Gemini achieves significantly higher intent and parameter extraction accuracy on natural variations, polite phrasing, and multi-lingual inputs.

### Finding 3: Gemini introduces external network latency
- **Deterministic Baseline**: ~0.5ms – 4.0ms execution time (local regex evaluation).
- **Gemini LLM**: ~1,200ms – 2,500ms execution latency per query (cloud roundtrip).
Latency is the primary trade-off for natural language flexibility.

### Finding 4: Gemini experiences API timeouts and HTTP 429 rate limits
Under rapid consecutive testing, Google AI Studio free-tier quotas (15 RPM) trigger HTTP 429 rate limits after ~15–18 consecutive requests. Furthermore, cloud endpoints occasionally drop connections or exceed 15-second deadlines.

### Finding 5: Deterministic fallback prevents API failures from becoming system failures
Desk AI implements a two-tier architecture:
```
User Query ──> Gemini Router ──> [Success] ──> Deterministic Dispatch
                    │
           [Timeout / 429 / Error]
                    ▼
           Deterministic Fallback Engine (Regex / Keyword) ──> Execution
```
Because the deterministic fallback is retained 100%, an HTTP 429 or timeout does NOT cause a user-facing crash. The assistant falls back to local regex matching and executes the user's intent. In regression testing, 13/13 test suites pass (100%) even during live API timeouts.

### Finding 6: Ambiguous requests require explicit anti-guessing rules
In initial prompt versions, vague inputs like `"Open that thing"`, `"Play that"`, `"Adjust volume"`, or `"Remember that"` led models to hallucinate plausible apps, songs, or actions. 
`prompts/current_prompt.txt` and `services/gemini_router.py` enforce strict anti-guessing rules:
- Any missing or ambiguous pronoun reference (`"that"`, `"it"`, `"thing"`, `"app"`) must route to `NEEDS_CLARIFICATION`.
- The assistant asks the user for the missing parameter rather than guessing.

---

## 3. How to Run the Benchmark

### 1. Deterministic Baseline Only (No API calls, instant)
```bash
python evaluation/evaluate.py
```

### 2. Live Controlled Testing (Rate-limit safe)
Run with a limited subset and configurable inter-request delay:
```bash
# Run first 10 test cases with 2.5s delay between requests
python evaluation/evaluate.py --live --limit 10 --delay 2.5
```

### 3. Full Live Evaluation
```bash
# Run all test cases with a 2.5-second pacing delay to respect the 15 RPM quota
python evaluation/evaluate.py --live --delay 2.5
```

### 4. Batched Live Evaluation
```bash
# Batch 1: Cases 0 to 9
python evaluation/evaluate.py --live --start 0 --limit 10 --delay 2.5

# Batch 2: Cases 10 to 19
python evaluation/evaluate.py --live --start 10 --limit 10 --delay 2.5

# Batch 3: Cases 20 to 28
python evaluation/evaluate.py --live --start 20 --limit 9 --delay 2.5
```

All results are logged to `evaluation/evaluation_results.json`.
