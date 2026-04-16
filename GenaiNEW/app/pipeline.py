"""LLM generation pipeline helpers for CAD JSON drafts and refinement."""

from __future__ import annotations

import os
from typing import Any

from app.gemini_service import GeminiError, GeminiService
from app.groq_service import GroqError, GroqService


def pipeline_mode() -> str:
    """Return normalized pipeline mode from environment."""
    return os.getenv("LLM_PIPELINE", "groq_then_gemini").strip().lower()


def two_stage_enabled() -> bool:
    """Return whether Groq draft + Gemini refinement should be used."""
    return pipeline_mode() in {"groq_then_gemini", "two_stage", "dual", "groq+gemini"}


def has_groq_and_gemini_keys() -> bool:
    """Return whether both API keys are configured."""
    return bool(os.getenv("GROQ_API_KEY", "").strip()) and bool(os.getenv("GEMINI_API_KEY", "").strip())


def generate_payload(prompt: str, provider_override: str | None = None) -> dict[str, Any]:
    """Generate CAD JSON using a single provider or a Groq-then-Gemini pipeline."""
    provider = (provider_override or os.getenv("LLM_PROVIDER", "gemini")).strip().lower()

    if provider_override is None and two_stage_enabled() and has_groq_and_gemini_keys():
        groq_service = GroqService()
        draft_payload = groq_service.parse_prompt_to_json(prompt)
        gemini_service = GeminiService()
        return gemini_service.refine_components_to_json(prompt, draft_payload)

    if provider == "groq":
        return GroqService().parse_prompt_to_json(prompt)
    if provider == "gemini":
        return GeminiService().parse_prompt_to_json(prompt)

    raise ValueError(f"Unsupported LLM_PROVIDER '{provider}'. Use 'gemini' or 'groq'.")


def safe_generate_payload(prompt: str, provider_override: str | None = None) -> dict[str, Any]:
    """Generate JSON with two-stage fallback to the selected single provider."""
    try:
        return generate_payload(prompt, provider_override)
    except (GroqError, GeminiError):
        if provider_override is None and two_stage_enabled() and has_groq_and_gemini_keys():
            fallback_provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
            if fallback_provider == "groq":
                return GroqService().parse_prompt_to_json(prompt)
            if fallback_provider == "gemini":
                return GeminiService().parse_prompt_to_json(prompt)
        raise
