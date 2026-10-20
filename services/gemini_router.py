import os
import re
import json
import time
import logging
from dataclasses import dataclass, field
from typing import Optional, Dict, Any, Tuple, List
from pathlib import Path

import requests

from config.settings import (
    BASE_DIR,
    GEMINI_API_KEY,
    GEMINI_MODEL,
    GEMINI_TIMEOUT,
    ALLOWED_INTENTS,
    SUPPORTED_APPLICATIONS,
    APPLICATION_ALIASES,
    SUPPORTED_WEBSITES,
    WEBSITE_ALIASES,
    SUPPORTED_VOLUME_ACTIONS,
)

logger = logging.getLogger("desk_ai.gemini_router")
if not logger.handlers:
    handler = logging.StreamHandler()
    formatter = logging.Formatter("[%(asctime)s] [%(name)s] [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)


@dataclass
class GeminiIntent:
    """Strictly typed representation of an intent parsed and validated from Gemini."""
    intent: str
    target: Optional[str] = None
    query: Optional[str] = None
    parameters: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0
    latency_ms: float = 0.0
    raw_response: Optional[str] = None
    is_valid: bool = True
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "intent": self.intent,
            "target": self.target,
            "query": self.query,
            "parameters": self.parameters,
            "confidence": self.confidence,
            "latency_ms": self.latency_ms,
            "is_valid": self.is_valid,
        }


class GeminiRouter:
    """Natural Language Intent Router powered by Gemini Flash models.
    
    This service is solely responsible for intent understanding and structured extraction.
    IT DOES NOT EXECUTE ANY ACTIONS OR OPERATING SYSTEM COMMANDS.
    """

    SUPPORTED_MODELS = [
        {"id": "gemini-3.5-flash-lite", "name": "Gemini 3.5 Flash Lite (Fast & Efficient)", "desc": "Default ultra-fast model for rapid command parsing"},
        {"id": "gemini-3.8-flash", "name": "Gemini 3.8 Flash (High Intelligence)", "desc": "Flagship model with deep reasoning and natural human conversational speech"},
        {"id": "gemini-3.7-flash", "name": "Gemini 3.7 Flash", "desc": "Balanced speed and natural language generation"},
        {"id": "gemini-3.6-flash", "name": "Gemini 3.6 Flash", "desc": "Stable conversational Flash model"},
        {"id": "gemini-flash-latest", "name": "Gemini Flash Latest", "desc": "Always pointed to Google's latest Flash build"},
    ]

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
        prompt_path: Optional[Path] = None,
    ):
        self.api_key = (api_key or GEMINI_API_KEY or "").strip()
        self.model = (model or GEMINI_MODEL or "gemini-3.5-flash-lite").strip()
        self.timeout = float(timeout if timeout is not None else GEMINI_TIMEOUT)
        self.prompt_path = prompt_path or (BASE_DIR / "prompts" / "current_prompt.txt")
        self.system_prompt = self._load_prompt()

    def get_model(self) -> str:
        """Returns the currently active Gemini model name."""
        return self.model

    def set_model(self, model_name: str) -> bool:
        """Dynamically switches the active Gemini language model."""
        if not model_name or not isinstance(model_name, str):
            return False
        clean_name = model_name.strip()
        if clean_name.startswith("models/"):
            clean_name = clean_name[len("models/"):]
        self.model = clean_name
        logger.info("Gemini active language model updated to: %s", self.model)
        return True

    def list_available_models(self) -> List[Dict[str, str]]:
        """Returns list of curated, active Gemini Flash models."""
        return self.SUPPORTED_MODELS

    def _load_prompt(self) -> str:
        """Loads the current system prompt from file with an embedded fallback."""
        if self.prompt_path.is_file():
            try:
                with open(self.prompt_path, "r", encoding="utf-8") as f:
                    content = f.read().strip()
                if content:
                    return content
            except Exception as e:
                logger.warning("Failed to read prompt file %s: %s", self.prompt_path, e)

        # Minimal embedded fallback if prompt file is missing
        return (
            "You are an intent router for a desktop assistant. Classify user requests into structured JSON. "
            "Output JSON with keys: intent, target, query, parameters. Do not generate executable code."
        )

    def is_available(self) -> bool:
        """Returns True if an API key is configured."""
        return bool(self.api_key)

    @staticmethod
    def _strip_markdown_json(text: str) -> str:
        """Strips markdown code blocks ```json ... ``` from model response if present."""
        clean = text.strip()
        if clean.startswith("```"):
            clean = re.sub(r"^```(?:json)?\s*", "", clean, flags=re.IGNORECASE)
            clean = re.sub(r"\s*```$", "", clean)
        return clean.strip()

    def _validate_and_normalize(self, raw_data: Any) -> Tuple[bool, Optional[GeminiIntent], Optional[str]]:
        """Strict validation of the parsed JSON payload against the security schema.
        
        Ensures:
        - Output is a dictionary
        - Disallowed executable keys (command, shell, python, exec) are strictly rejected
        - Intent is in ALLOWED_INTENTS
        - Target is validated against application/website allowlists
        - Parameters are checked and sanitized
        """
        if not isinstance(raw_data, dict):
            return False, None, "Response is not a valid JSON object"

        # Security check: reject any payload attempting to pass executable code
        forbidden_keys = {"command", "shell", "python", "exec", "eval", "code", "script", "os"}
        found_forbidden = forbidden_keys.intersection(k.lower() for k in raw_data.keys())
        if found_forbidden:
            return False, None, f"Security violation: payload contains forbidden executable keys {found_forbidden}"

        intent_name = raw_data.get("intent")
        if not intent_name or not isinstance(intent_name, str):
            return False, None, "Missing or invalid 'intent' field"

        intent_name = intent_name.strip().upper()
        if intent_name not in ALLOWED_INTENTS:
            return False, None, f"Intent '{intent_name}' is not in ALLOWED_INTENTS allowlist"

        target = raw_data.get("target")
        if target is not None:
            if not isinstance(target, str):
                target = None
            else:
                target = target.strip()
                if not target or target.lower() in ("null", "none"):
                    target = None

        query = raw_data.get("query")
        if query is not None:
            if not isinstance(query, str):
                query = None
            else:
                query = query.strip()
                if not query or query.lower() in ("null", "none"):
                    query = None

        params = raw_data.get("parameters")
        if not isinstance(params, dict):
            params = {}

        # ----------------------------------------------------------------------
        # Domain-specific validation & normalization
        # ----------------------------------------------------------------------
        if intent_name == "OPEN_APPLICATION":
            if not target:
                # Missing application name -> NEEDS_CLARIFICATION
                return True, GeminiIntent(
                    intent="NEEDS_CLARIFICATION",
                    target=None,
                    query=None,
                    parameters={"missing_field": "target", "reason": "No application specified"},
                ), None

            canonical_target = APPLICATION_ALIASES.get(target.lower())
            if not canonical_target or canonical_target not in SUPPORTED_APPLICATIONS:
                # Unsupported app -> UNKNOWN
                return True, GeminiIntent(
                    intent="UNKNOWN",
                    target=target,
                    query=None,
                    parameters={"unsupported_application": target},
                ), None
            target = canonical_target

        elif intent_name == "OPEN_WEBSITE":
            if not target:
                return True, GeminiIntent(
                    intent="NEEDS_CLARIFICATION",
                    target=None,
                    query=None,
                    parameters={"missing_field": "target", "reason": "No website specified"},
                ), None

            canonical_web = WEBSITE_ALIASES.get(target.lower())
            if not canonical_web or canonical_web not in SUPPORTED_WEBSITES:
                return True, GeminiIntent(
                    intent="UNKNOWN",
                    target=target,
                    query=None,
                    parameters={"unsupported_website": target},
                ), None
            target = canonical_web

        elif intent_name == "SYSTEM_VOLUME":
            action = str(params.get("action", "")).lower().strip()
            if action not in SUPPORTED_VOLUME_ACTIONS:
                # Ambiguous volume command -> NEEDS_CLARIFICATION
                return True, GeminiIntent(
                    intent="NEEDS_CLARIFICATION",
                    target=None,
                    query=None,
                    parameters={"missing_field": "action", "reason": "No volume direction (up/down/mute) specified"},
                ), None
            params["action"] = action

        elif intent_name == "PLAY_MUSIC":
            action = params.get("action", "play")
            if action not in ("play", "next", "recommendation"):
                action = "play"
            params["action"] = action

            # If action is 'play' but query is empty or missing, ask for clarification
            if action == "play" and not query:
                return True, GeminiIntent(
                    intent="NEEDS_CLARIFICATION",
                    target=None,
                    query=None,
                    parameters={"missing_field": "query", "reason": "Song or music query not specified"},
                ), None

        validated_intent = GeminiIntent(
            intent=intent_name,
            target=target,
            query=query,
            parameters=params,
            is_valid=True,
        )
        return True, validated_intent, None

    def route(self, query: str) -> Optional[GeminiIntent]:
        """Routes a natural-language query to a structured, validated intent.
        
        Returns a validated GeminiIntent on success, or None on any failure
        (triggering deterministic fallback in the caller).
        """
        if not query or not isinstance(query, str) or not query.strip():
            return None

        clean_query = query.strip()

        # Check API key availability
        if not self.is_available():
            logger.debug("Gemini API key not configured. Triggering deterministic fallback.")
            return None

        start_time = time.perf_counter()
        query_snippet = clean_query if len(clean_query) <= 60 else clean_query[:57] + "..."
        logger.info("Gemini request started for query: '%s'", query_snippet)

        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = {
            "system_instruction": {
                "parts": [{"text": self.system_prompt}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": clean_query}]
                }
            ],
            "generationConfig": {
                "temperature": 0.1,
                "response_mime_type": "application/json",
            }
        }

        try:
            resp = requests.post(
                endpoint,
                headers=headers,
                json=payload,
                timeout=self.timeout
            )
            latency_ms = (time.perf_counter() - start_time) * 1000

            if resp.status_code == 429:
                logger.warning(
                    "Gemini API rate limit exceeded (HTTP 429) in %.1fms. Triggering deterministic fallback.",
                    latency_ms
                )
                return None

            if resp.status_code != 200:
                logger.warning(
                    "Gemini API returned HTTP %s in %.1fms: %s. Triggering deterministic fallback.",
                    resp.status_code,
                    latency_ms,
                    resp.text[:120]
                )
                return None

            data = resp.json()
            candidates = data.get("candidates", [])
            if not candidates:
                logger.warning("Gemini returned empty candidates. Triggering deterministic fallback.")
                return None

            raw_text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "")
            if not raw_text:
                logger.warning("Gemini returned empty text content. Triggering deterministic fallback.")
                return None

            # Parse JSON
            cleaned_json_str = self._strip_markdown_json(raw_text)
            parsed_data = json.loads(cleaned_json_str)

            # Schema validation & security normalization
            is_valid, intent_obj, error_reason = self._validate_and_normalize(parsed_data)
            if not is_valid or intent_obj is None:
                logger.warning(
                    "Gemini output schema validation failed: %s. Triggering deterministic fallback.",
                    error_reason
                )
                return None

            intent_obj.latency_ms = round(latency_ms, 2)
            intent_obj.raw_response = cleaned_json_str

            logger.info(
                "Gemini response validated in %.1fms: intent=%s, target=%s, query=%s",
                latency_ms,
                intent_obj.intent,
                intent_obj.target,
                intent_obj.query
            )
            return intent_obj

        except requests.exceptions.Timeout:
            latency_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                "Gemini request timed out after %.1fs (%.1fms). Triggering deterministic fallback.",
                self.timeout,
                latency_ms
            )
            return None

        except requests.exceptions.ConnectionError as ce:
            latency_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                "Gemini connection error (%.1fms): %s. Triggering deterministic fallback.",
                latency_ms,
                ce
            )
            return None

        except json.JSONDecodeError as je:
            latency_ms = (time.perf_counter() - start_time) * 1000
            logger.warning(
                "Gemini response could not be parsed as JSON (%.1fms): %s. Triggering deterministic fallback.",
                latency_ms,
                je
            )
            return None

        except Exception as exc:
            latency_ms = (time.perf_counter() - start_time) * 1000
            logger.error(
                "Unexpected Gemini error (%.1fms): %s. Triggering deterministic fallback.",
                latency_ms,
                exc
            )
            return None

    def generate_natural_response(self, query: str, persona: str = "male", lang: str = "en") -> Optional[str]:
        """Generates a warm, natural, human-like, articulate conversational response as Jarvis or Friday."""
        if not query or not self.is_available():
            return None

        is_female = (persona == "female")
        bot_name = "Friday" if is_female else "Jarvis"
        gender_desc = "female AI companion" if is_female else "male AI companion"

        system_instruction = (
            f"You are {bot_name}, an articulate, charismatic, and genuinely helpful {gender_desc} for desktop. "
            f"Personality: warm, polite, natural, intelligent, and subtly witty—speak like a real human assistant, NOT a stiff or robotic system. "
            f"Provide a natural, concise spoken reply in 1 to 2 sentences max (under 40 words), perfectly suited for text-to-speech. "
            f"Never output markdown symbols (no asterisks, bold, hashes, or bullet points). "
            f"Language: If the user query is in Hindi or lang='hi', respond in warm, polite, natural conversational Hindi. Otherwise, respond in natural English."
        )

        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = {
            "system_instruction": {
                "parts": [{"text": system_instruction}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": query}]
                }
            ],
            "generationConfig": {
                "temperature": 0.7,
                "maxOutputTokens": 100,
            }
        }

        try:
            resp = requests.post(endpoint, headers=headers, json=payload, timeout=min(self.timeout, 8.0))
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    if text:
                        text = re.sub(r'[*_~`#]', '', text).strip()
                        return text
            else:
                logger.warning("Gemini conversational generation returned HTTP %s", resp.status_code)
        except Exception as e:
            logger.warning("Gemini conversational generation error: %s", e)

        return None

    def generate_knowledge_response(self, topic_or_question: str, persona: str = "male", lang: str = "en") -> Optional[str]:
        """Provides a crisp, accurate, human-like explanation to any factual or knowledge question."""
        if not topic_or_question or not self.is_available():
            return None

        is_female = (persona == "female")
        bot_name = "Friday" if is_female else "Jarvis"

        system_instruction = (
            f"You are {bot_name}, a knowledgeable and articulate desktop AI companion. "
            f"Explain the requested topic or question accurately, engagingly, and naturally in 1 to 3 spoken sentences. "
            f"Avoid encyclopedic jargon. Keep it conversational, interesting, and clear for voice synthesis. "
            f"No markdown formatting (no asterisks, hashes, lists). "
            f"If query is in Hindi or lang='hi', respond in natural conversational Hindi."
        )

        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": self.api_key,
        }
        payload = {
            "system_instruction": {
                "parts": [{"text": system_instruction}]
            },
            "contents": [
                {
                    "role": "user",
                    "parts": [{"text": topic_or_question}]
                }
            ],
            "generationConfig": {
                "temperature": 0.5,
                "maxOutputTokens": 150,
            }
        }

        try:
            resp = requests.post(endpoint, headers=headers, json=payload, timeout=min(self.timeout, 10.0))
            if resp.status_code == 200:
                data = resp.json()
                candidates = data.get("candidates", [])
                if candidates:
                    text = candidates[0].get("content", {}).get("parts", [{}])[0].get("text", "").strip()
                    if text:
                        text = re.sub(r'[*_~`#]', '', text).strip()
                        return text
        except Exception as e:
            logger.warning("Gemini knowledge generation error: %s", e)

        return None


# Global singleton router instance
gemini_router = GeminiRouter()

