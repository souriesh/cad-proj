"""Groq API integration for natural language to structured CAD JSON."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import requests

LOGGER = logging.getLogger(__name__)

SYSTEM_PROMPT = """
You are a CAD intent parser.
Convert the user's natural language CAD request into strict JSON only.
Do not include markdown.
Do not include any explanation.
Do not include comments.
Return exactly one JSON object in this schema:
{
  "components": [
    {
      "type": "object_type",
      "parameters": {
        "param1": 1,
        "param2": 2
      }
    }
  ]
}
Supported component types:
- base, cylinder, gear, hole
- box, plate, shaft, tube, flange, bushing, pulley, spacer, standoff
- l_bracket, u_bracket, gusset, hex_nut, bolt, washer, bearing_block
- coupling, key, pin, slot_plate, flywheel

Type selection rules:
- Prefer the most specific mechanical type over generic types.
- Do NOT model shafts/spacers/pins/bolts/washers/standoffs as generic cylinder unless explicitly requested as cylinder.
- Use cylinder only when user explicitly asks for a cylinder.
- Use hole only for subtractive cuts.
- Never place all components at the same coordinates unless user explicitly requests overlap.
- Use realistic non-zero offsets for assemblies and repeated features.
- Add stable part names when there are multiple parts.
- Use target for hole-like or cut-like components when a part should modify another part.
- Use group or role to describe assembly membership when it helps keep parts separate.
- Include rx, ry, rz when orientation matters.
Use numeric values for dimensions.
If user mentions a center hole in a gear, represent it with gear parameter bore_radius.
""".strip()


class GroqError(RuntimeError):
    """Raised when Groq generation fails."""


class GroqService:
    """Service wrapper for Groq chat completion API."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None) -> None:
        self.api_key = api_key or os.getenv("GROQ_API_KEY", "")
        self.model_name = model_name or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
        fallback_raw = os.getenv("GROQ_FALLBACK_MODELS", "llama-3.1-8b-instant,groq/llama-3.3-70b-versatile")
        self.fallback_models = [m.strip() for m in fallback_raw.split(",") if m.strip()]
        self.chat_url = os.getenv("GROQ_CHAT_URL", "https://api.groq.com/openai/v1/chat/completions")
        self.models_url = os.getenv("GROQ_MODELS_URL", "https://api.groq.com/openai/v1/models")

        if not self.api_key:
            raise GroqError("Missing GROQ_API_KEY environment variable")

    def configured_model(self) -> str:
        """Return currently configured Groq model name."""
        return self.model_name

    def list_models(self) -> list[str]:
        """Return available model IDs for the configured Groq API key."""
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        try:
            response = requests.get(self.models_url, headers=headers, timeout=20)
            if response.status_code >= 400:
                self._log_full_http_error("Groq models API error", response)
                message = self._extract_error_message(response)
                raise GroqError(f"Groq models API failure ({response.status_code}): {message}")
            payload = response.json()
        except requests.RequestException as exc:
            raise GroqError(f"Groq network error: {exc}") from exc
        except Exception as exc:
            raise GroqError(f"Unexpected Groq models API failure: {exc}") from exc

        data = payload.get("data", []) if isinstance(payload, dict) else []
        model_ids = [item.get("id", "") for item in data if isinstance(item, dict)]
        return sorted([model_id for model_id in model_ids if model_id])

    def parse_prompt_to_json(self, prompt: str) -> dict[str, Any]:
        """Call Groq and parse strict JSON output into Python dict."""
        generation_prompt = self._build_generation_prompt(prompt)
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        model_candidates = self._model_candidates()
        result: dict[str, Any] | None = None
        last_error: str = "Unknown Groq error"

        for candidate in model_candidates:
            request_payload = {
                "model": candidate,
                "temperature": 0.1,
                "messages": [
                    {"role": "user", "content": generation_prompt},
                ],
            }
            LOGGER.info("Groq request payload: %s", json.dumps(request_payload, ensure_ascii=True))

            try:
                response = requests.post(self.chat_url, headers=headers, json=request_payload, timeout=60)
            except requests.RequestException as exc:
                last_error = f"Groq network error: {exc}"
                raise GroqError(last_error) from exc

            if response.status_code == 403:
                self._log_full_http_error(f"Groq API 403 for model {candidate}", response)
                last_error = self._extract_error_message(response)
                # Automatic fallback on 403 to next configured model.
                continue

            if response.status_code >= 400:
                self._log_full_http_error(f"Groq API error for model {candidate}", response)
                message = self._extract_error_message(response)
                raise GroqError(f"Groq API failure ({response.status_code}): {message}")

            result = response.json()
            break

        if result is None:
            raise GroqError(
                "Groq API failure (403): "
                f"{last_error}. Checked models: {', '.join(model_candidates)}. "
                "Check GROQ_API_KEY validity, account permissions, and model access."
            )

        text = self._extract_text(result)
        if not text:
            raise GroqError("Groq returned empty response")

        normalized = self._strip_json_fences(text)
        try:
            payload = json.loads(normalized)
        except json.JSONDecodeError as exc:
            LOGGER.error("Invalid JSON from Groq: %s", normalized)
            raise GroqError(f"Invalid JSON from Groq: {exc}") from exc

        if not isinstance(payload, dict):
            raise GroqError("Groq JSON root must be an object")

        return payload

    @staticmethod
    def _extract_text(result: dict[str, Any]) -> str:
        """Extract assistant text content from Groq chat completion response."""
        choices = result.get("choices", []) if isinstance(result, dict) else []
        if not choices:
            return ""
        message = choices[0].get("message", {}) if isinstance(choices[0], dict) else {}
        content = message.get("content", "") if isinstance(message, dict) else ""
        return str(content).strip()

    @staticmethod
    def _strip_json_fences(text: str) -> str:
        """Handle accidental markdown wrappers while still enforcing JSON parsing."""
        if text.startswith("```"):
            lines = text.splitlines()
            if lines and lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].startswith("```"):
                lines = lines[:-1]
            return "\n".join(lines).strip()
        return text

    @staticmethod
    def _extract_error_message(response: requests.Response) -> str:
        """Extract API error details from a requests response."""
        try:
            payload = response.json()
            if isinstance(payload, dict):
                error = payload.get("error", {})
                if isinstance(error, dict) and error.get("message"):
                    return str(error["message"])
            return response.text
        except Exception:
            return response.text

    @staticmethod
    def _log_full_http_error(prefix: str, response: requests.Response) -> None:
        """Log full HTTP error body for debugging."""
        LOGGER.error(
            "%s | status=%s | body=%s",
            prefix,
            response.status_code,
            response.text,
        )

    def _model_candidates(self) -> list[str]:
        """Return ordered model candidates for Groq calls."""
        candidates: list[str] = []
        for model_name in [self.model_name, *self.fallback_models]:
            if model_name and model_name not in candidates:
                candidates.append(model_name)
        return candidates

    @staticmethod
    def _build_generation_prompt(prompt: str) -> str:
        """Build one enhanced prompt template for a single Groq request."""
        return (
            f"{SYSTEM_PROMPT}\n\n"
            "User request:\n"
            f"{prompt}\n\n"
            "Output rules:\n"
            "- Return JSON only\n"
            "- No markdown, no prose, no comments\n"
            "- Include top-level key 'components' only\n"
            "- Use specific mechanical component types when possible\n"
            "- Give each repeated feature its own coordinates\n"
            "- Add name, target, group, role, rx, ry, rz when useful\n"
        )