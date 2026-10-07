# Desk AI Assistant — Intent Router Evaluation Benchmark

This evaluation framework benchmarks natural-language intent understanding for Desk AI Assistant across both:
1. **Deterministic Baseline**: The legacy regex/keyword matching engine.
2. **Gemini LLM Router**: The new natural-language understanding layer using Gemini Flash structured output.

---

## Evaluation Dataset (`test_cases.json`)

The test suite consists of 28 representative test cases based strictly on REAL capabilities of Desk AI Assistant across 9 distinct categories:

1. **Simple Commands**: Exact-match application, volume, and date requests (e.g., `open notepad`, `volume up`).
2. **Natural Variations**: Polite phrasing, conversational framing, and indirect commands (e.g., `Could you open Chrome for me?`, `turn down the sound a bit`).
3. **Music Requests**: Specific track queries, recommendations, and listening taste inquiries (e.g., `Play Believer by Imagine Dragons`, `recommend a song for me`).
4. **Knowledge Queries**: Factual, encyclopedic, and science questions (e.g., `Who is Albert Einstein?`, `Why is the sky blue?`).
5. **Web Destinations**: Explicit browser site requests (e.g., `open youtube`, `open github`).
6. **Ambiguous Requests**: Commands with missing targets or parameters (e.g., `Open that thing`, `Adjust volume`).
7. **Missing Parameters**: Incomplete actions requiring clarification before execution (e.g., `launch application`, `remember that`).
8. **Unsupported Requests**: User requests beyond the assistant's scope (e.g., `order a large pepperoni pizza`, `book a flight to New York`).
9. **Edge Cases & Bilingual**: Hindi and mixed Hinglish inputs (e.g., `कैलकुलेटर खोलो`, `गाना बजाओ`).

---

## Evaluation Metrics

- **Intent Accuracy (%)**: Percentage of inputs mapped to the correct intent enumeration.
- **Parameter Extraction Accuracy (%)**: Percentage of cases where both intent and required parameters (e.g., `target`, `action`, `query`) are extracted correctly.
- **Valid Schema Rate (%)**: Percentage of router outputs adhering to the strict JSON schema with zero disallowed keys.
- **Clarification Accuracy (%)**: Ability to correctly flag incomplete or ambiguous inputs with `NEEDS_CLARIFICATION` rather than hallucinating or executing unsafe commands.
- **Unsupported Handling (%)**: Ability to classify out-of-scope commands as `UNKNOWN` rather than misinterpreting them.
- **Average Latency (ms)**: End-to-end routing latency per query.

---

## How to Run the Benchmark

### 1. Run Baseline Benchmark (No API Key Required)
```bash
python evaluation/evaluate.py
```

### 2. Run with Gemini LLM
Provide your Gemini API key in `.env` or set it in the shell environment:
```bash
# Windows PowerShell
$env:GEMINI_API_KEY="your_api_key_here"
python evaluation/evaluate.py
```

The script will automatically detect the key, run both the deterministic baseline and the Gemini LLM router, print a comparison table, and save full output logs to `evaluation/evaluation_results.json`.

---

## Baseline Findings

- **Deterministic Baseline**:
  - Intent Accuracy: ~64.29%
  - Parameter Accuracy: ~57.14%
  - Clarification Handling: 0.0% (Regex cannot recognize when an essential parameter is missing, often misrouting to search or crashing)
  - Unsupported Handling: 0.0% (Unrecognized requests like "order a pizza" erroneously fall through to Wikipedia / DuckDuckGo searches)
- **Gemini Router Advantage**:
  - Successfully resolves natural phrasings and polite commands.
  - Distinguishes missing parameters (`NEEDS_CLARIFICATION`) to prevent unintended actions.
  - Recognizes out-of-scope intents (`UNKNOWN`) to avoid hallucinated queries.
