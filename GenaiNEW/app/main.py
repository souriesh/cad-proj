"""FastAPI app exposing CAD script generation endpoint."""

from __future__ import annotations

import logging
import os
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.gemini_service import GeminiError, GeminiService
from app.groq_service import GroqError, GroqService
from app.merger import generate_scripts
from app.pipeline import safe_generate_payload
from app.parser import ParseError, parse_components
from app.validator import ValidationError, validate_components

load_dotenv()

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
LOGGER = logging.getLogger(__name__)

app = FastAPI(title="Natural Language CAD Script Generator", version="1.0.0")


def get_llm_provider() -> str:
    """Return normalized LLM provider name from environment."""
    return os.getenv("LLM_PROVIDER", "gemini").strip().lower()


def create_llm_service(provider_override: str | None = None) -> GeminiService | GroqService:
    """Create the configured LLM service instance."""
    provider = (provider_override or get_llm_provider()).strip().lower()
    if provider == "groq":
        return GroqService()
    if provider == "gemini":
        return GeminiService()
    raise ValueError(f"Unsupported LLM_PROVIDER '{provider}'. Use 'gemini' or 'groq'.")

frontend_origins = os.getenv(
    "FRONTEND_ORIGINS",
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001",
)
allow_origins = [origin.strip() for origin in frontend_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

LOGGER.info("Configured LLM provider: %s", get_llm_provider())
LOGGER.info("Configured Gemini model: %s", os.getenv("GEMINI_MODEL", "gemini-1.5-flash"))
LOGGER.info("Configured Groq model: %s", os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"))


def classify_llm_error_status(detail: str) -> int:
    """Map provider errors into appropriate HTTP status codes."""
    lowered = detail.lower()
    if "quota" in lowered or "429" in lowered or "rate limit" in lowered:
        return 429
    if "401" in lowered or "unauthorized" in lowered or "invalid api key" in lowered:
        return 401
    if "403" in lowered or "forbidden" in lowered or "permission" in lowered:
        return 403
    return 502


class GenerateRequest(BaseModel):
    """Request payload for CAD script generation."""

    prompt: str = Field(..., min_length=3, description="Natural language CAD instruction")
    provider: Literal["gemini", "groq"] | None = Field(
        default=None,
        description="Optional provider override for this request",
    )


class GenerateResponse(BaseModel):
    """Response payload with normalized components and generated scripts."""

    components: list[dict[str, Any]]
    blender_script: str
    cadquery_script: str


@app.get("/health")
def health() -> dict[str, str]:
    """Simple health-check endpoint."""
    return {"status": "ok"}


@app.get("/model-info")
def model_info() -> dict[str, Any]:
    """Return configured model metadata for the active provider."""
    try:
        provider = get_llm_provider()
        service = create_llm_service()

        if provider == "groq" and isinstance(service, GroqService):
            available = service.list_models()
            return {
                "provider": provider,
                "configured_model": service.configured_model(),
                "available_models": available,
                "configured_model_available": service.configured_model() in available,
            }

        if provider == "gemini" and isinstance(service, GeminiService):
            available = service.list_generate_content_models()
            configured_name = service.configured_model()
            configured_full_name = (
                configured_name if configured_name.startswith("models/") else f"models/{configured_name}"
            )
            resolved = service.resolved_model_candidates()
            return {
                "provider": provider,
                "configured_model": configured_name,
                "candidate_models": service.candidate_models(),
                "resolved_candidate_models": resolved,
                "available_models": available,
                "configured_model_available": configured_full_name in available,
            }

        raise ValueError(f"Invalid LLM provider wiring for '{provider}'")
    except (GeminiError, GroqError, ValueError) as exc:
        detail = str(exc)
        raise HTTPException(status_code=classify_llm_error_status(detail), detail=detail) from exc


@app.post("/generate", response_model=GenerateResponse)
def generate(payload: GenerateRequest) -> GenerateResponse:
    """Generate Blender and CadQuery code from natural language prompt."""
    LOGGER.info("Received generation request")

    try:
        raw_json = safe_generate_payload(payload.prompt, payload.provider)
        components = parse_components(raw_json)
        validated = validate_components(components)
        blender_script, cadquery_script = generate_scripts(validated)

        return GenerateResponse(
            components=validated,
            blender_script=blender_script,
            cadquery_script=cadquery_script,
        )
    except (GeminiError, GroqError, ValueError) as exc:
        LOGGER.error("LLM error: %s", exc)
        detail = str(exc)
        raise HTTPException(status_code=classify_llm_error_status(detail), detail=detail) from exc
    except ParseError as exc:
        LOGGER.error("Parse error: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ValidationError as exc:
        LOGGER.error("Validation error: %s", exc)
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except Exception as exc:
        LOGGER.exception("Unexpected server error")
        raise HTTPException(status_code=500, detail=f"Internal server error: {exc}") from exc


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
