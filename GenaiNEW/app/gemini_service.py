"""Gemini API integration for natural language to structured CAD JSON."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import google.generativeai as genai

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


class GeminiError(RuntimeError):
    """Raised when Gemini generation fails."""


class GeminiService:
    """Service wrapper for Google Gemini text generation."""

    def __init__(self, api_key: str | None = None, model_name: str | None = None) -> None:
        self.api_key = api_key or os.getenv("GEMINI_API_KEY", "")
        self.model_name = model_name or os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
        fallback_raw = os.getenv("GEMINI_FALLBACK_MODELS", "gemini-1.5-flash,gemini-1.5-flash-8b")
        self.fallback_models = [m.strip() for m in fallback_raw.split(",") if m.strip()]
        self.single_request_mode = os.getenv("GEMINI_SINGLE_REQUEST", "true").strip().lower() in {
            "1",
            "true",
            "yes",
            "on",
        }

        if not self.api_key:
            raise GeminiError("Missing GEMINI_API_KEY environment variable")

        genai.configure(api_key=self.api_key)

    def configured_model(self) -> str:
        """Return the currently configured Gemini model name."""
        return self.model_name

    def candidate_models(self) -> list[str]:
        """Return ordered model candidates: configured first, then fallbacks."""
        models: list[str] = []
        for model_name in [self.model_name, *self.fallback_models]:
            if model_name and model_name not in models:
                models.append(model_name)
        return models

    @staticmethod
    def _model_short_name(model_name: str) -> str:
        """Convert models/<name> to <name> for comparison and display."""
        return model_name.split("models/", 1)[1] if model_name.startswith("models/") else model_name

    def resolved_model_candidates(self) -> list[str]:
        """Resolve configured aliases to actual model IDs returned by list_models."""
        available = self.list_generate_content_models()
        if not available:
            return self.candidate_models()

        alias_to_full: dict[str, str] = {}
        for full in available:
            short = self._model_short_name(full)
            alias_to_full[full.lower()] = full
            alias_to_full[short.lower()] = full

        resolved: list[str] = []
        for candidate in self.candidate_models():
            match = alias_to_full.get(candidate.lower())
            if match and match not in resolved:
                resolved.append(match)

        # If configured aliases are unavailable, prefer common fast models from what the key can actually use.
        if not resolved:
            preferred_keywords = [
                "gemini-2.0-flash",
                "gemini-2.0-flash-lite",
                "gemini-1.5-flash",
                "gemini-1.5-pro",
            ]
            lower_available = [m.lower() for m in available]

            for keyword in preferred_keywords:
                for idx, model_name in enumerate(lower_available):
                    if keyword in model_name and available[idx] not in resolved:
                        resolved.append(available[idx])

        # Fall back to whatever is available if no preference matched.
        if not resolved:
            resolved.extend(available)

        return resolved

    def list_generate_content_models(self) -> list[str]:
        """Return model names that support generateContent for this API key/project."""
        try:
            models = genai.list_models()
        except Exception as exc:
            LOGGER.exception("Unable to list Gemini models")
            raise GeminiError(f"Failed to list Gemini models: {exc}") from exc

        available: list[str] = []
        for model in models:
            methods = getattr(model, "supported_generation_methods", []) or []
            if "generateContent" in methods:
                name = getattr(model, "name", "")
                if name:
                    available.append(name)

        return sorted(set(available))

    def parse_prompt_to_json(self, prompt: str) -> dict[str, Any]:
        """Call Gemini and parse strict JSON output into Python dict."""
        generation_prompt = self._build_generation_prompt(prompt)

        response = None
        last_error: Exception | None = None

        if self.single_request_mode:
            # Strict mode: exactly one model attempt, no discovery pre-call.
            selected_candidates = [self.model_name]
        else:
            resolved_candidates = self.resolved_model_candidates()
            selected_candidates = resolved_candidates or self.candidate_models()

        LOGGER.info("Gemini model attempt order: %s", ", ".join(selected_candidates))

        for candidate in selected_candidates:
            try:
                model = genai.GenerativeModel(candidate)
                request_payload = {
                    "model": candidate,
                    "contents": generation_prompt,
                    "generation_config": {
                        "temperature": 0.1,
                        "top_p": 0.95,
                        "max_output_tokens": 2048,
                    },
                }
                LOGGER.info("Gemini request payload: %s", json.dumps(request_payload, ensure_ascii=True))
                response = model.generate_content(
                    generation_prompt,
                    generation_config={"temperature": 0.1, "top_p": 0.95, "max_output_tokens": 2048},
                )
                configured_aliases = {self.model_name.lower(), f"models/{self.model_name}".lower()}
                if candidate.lower() not in configured_aliases:
                    LOGGER.warning("Used fallback Gemini model: %s", candidate)
                break
            except Exception as exc:
                last_error = exc
                LOGGER.warning("Gemini call failed for model %s: %s", candidate, exc)

                # Try next fallback model for quota/not-found/rate errors.
                lowered = str(exc).lower()
                if "429" in lowered or "quota" in lowered or "not found" in lowered or "404" in lowered:
                    continue
                raise GeminiError(f"Gemini API failure: {exc}") from exc

        if response is None:
            detail = str(last_error) if last_error else "Unknown error"
            raise GeminiError(
                "Gemini API failure after trying all configured models. "
                f"Configured model: {self.model_name}. "
                f"Fallbacks: {', '.join(self.fallback_models) or 'none'}. "
                f"Resolved candidates: {', '.join(selected_candidates) or 'none'}. "
                f"Last error: {detail}"
            )

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise GeminiError("Gemini returned empty response")

        normalized = self._strip_json_fences(text)

        try:
            payload = json.loads(normalized)
        except json.JSONDecodeError as exc:
            LOGGER.error("Invalid JSON from Gemini: %s", normalized)
            raise GeminiError(f"Invalid JSON from Gemini: {exc}") from exc

        if not isinstance(payload, dict):
            raise GeminiError("Gemini JSON root must be an object")

        return payload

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
    def _build_generation_prompt(prompt: str) -> str:
        """Build one enhanced prompt template for a single Gemini request."""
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

    def refine_components_to_json(self, prompt: str, draft_payload: dict[str, Any]) -> dict[str, Any]:
        """Refine an existing draft component payload using Gemini."""
        generation_prompt = self._build_refinement_prompt(prompt, draft_payload)

        response = None
        last_error: Exception | None = None

        if self.single_request_mode:
            selected_candidates = [self.model_name]
        else:
            resolved_candidates = self.resolved_model_candidates()
            selected_candidates = resolved_candidates or self.candidate_models()

        LOGGER.info("Gemini refinement attempt order: %s", ", ".join(selected_candidates))

        for candidate in selected_candidates:
            try:
                model = genai.GenerativeModel(candidate)
                request_payload = {
                    "model": candidate,
                    "contents": generation_prompt,
                    "generation_config": {
                        "temperature": 0.05,
                        "top_p": 0.95,
                        "max_output_tokens": 2048,
                    },
                }
                LOGGER.info("Gemini refinement payload: %s", json.dumps(request_payload, ensure_ascii=True))
                response = model.generate_content(
                    generation_prompt,
                    generation_config={"temperature": 0.05, "top_p": 0.95, "max_output_tokens": 2048},
                )
                break
            except Exception as exc:
                last_error = exc
                LOGGER.warning("Gemini refinement failed for model %s: %s", candidate, exc)

                lowered = str(exc).lower()
                if "429" in lowered or "quota" in lowered or "not found" in lowered or "404" in lowered:
                    continue
                raise GeminiError(f"Gemini refinement failure: {exc}") from exc

        if response is None:
            detail = str(last_error) if last_error else "Unknown error"
            raise GeminiError(
                "Gemini refinement failed after trying all configured models. "
                f"Configured model: {self.model_name}. "
                f"Fallbacks: {', '.join(self.fallback_models) or 'none'}. "
                f"Resolved candidates: {', '.join(selected_candidates) or 'none'}. "
                f"Last error: {detail}"
            )

        text = (getattr(response, "text", None) or "").strip()
        if not text:
            raise GeminiError("Gemini returned empty refinement response")

        normalized = self._strip_json_fences(text)

        try:
            payload = json.loads(normalized)
        except json.JSONDecodeError as exc:
            LOGGER.error("Invalid JSON from Gemini refinement: %s", normalized)
            raise GeminiError(f"Invalid JSON from Gemini refinement: {exc}") from exc

        if not isinstance(payload, dict):
            raise GeminiError("Gemini refinement JSON root must be an object")

        return payload

    @staticmethod
    def _build_refinement_prompt(prompt: str, draft_payload: dict[str, Any]) -> str:
        """Build a refinement prompt from an existing draft payload."""
        draft_json = json.dumps(draft_payload, indent=2, ensure_ascii=True)
        return (
            f"{SYSTEM_PROMPT}\n\n"
            "Task:\n"
            "Refine the draft JSON into a better CAD assembly plan.\n"
            "Preserve the user's intent but improve part naming, placement, orientation, and target/cut relationships.\n"
            "Convert obvious generic cylinders into specific mechanical parts when the prompt supports it.\n"
            "Keep parts separate unless the prompt explicitly requests a fused solid.\n"
            "If a component should cut or bore another component, set target on that component.\n\n"
            "Original user request:\n"
            f"{prompt}\n\n"
            "Draft JSON to refine:\n"
            f"{draft_json}\n\n"
            "Output rules:\n"
            "- Return JSON only\n"
            "- No markdown, no prose, no comments\n"
            "- Include top-level key 'components' only\n"
            "- Preserve valid existing dimensions, improve structure and metadata\n"
        )
