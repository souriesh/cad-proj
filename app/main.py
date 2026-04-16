"""FastAPI app exposing CAD script generation and history endpoints."""

from __future__ import annotations

import json
import logging
import os
import uuid
from datetime import datetime
from typing import Any, Literal

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from app.gemini_service import GeminiError, GeminiService
from app.groq_service import GroqError, GroqService
from app.merger import generate_scripts
from app.parser import ParseError, parse_components
from app.validator import ValidationError, validate_components

load_dotenv()

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
LOGGER = logging.getLogger(__name__)

app = FastAPI(title="Natural Language CAD Script Generator", version="1.0.0")

# Use absolute path for history file
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HISTORY_FILE = os.path.join(BASE_DIR, "history.json")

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
    "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001,http://127.0.0.1:3001,http://localhost:8000",
)
allow_origins = [origin.strip() for origin in frontend_origins.split(",") if origin.strip()]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- History Persistence ---

def load_history() -> list[dict[str, Any]]:
    if not os.path.exists(HISTORY_FILE):
        return []
    try:
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    except Exception as e:
        LOGGER.error(f"Error loading history: {e}")
        return []

def save_history(history: list[dict[str, Any]]):
    try:
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f, indent=2)
    except Exception as e:
        LOGGER.error(f"Error saving history: {e}")

# --- Schemas ---

class GenerateRequest(BaseModel):
    """Request payload for CAD script generation."""
    prompt: str = Field(..., min_length=3, description="Natural language CAD instruction")
    sketch_data: str | None = None
    uploaded_image: str | None = None
    provider: Literal["gemini", "groq"] | None = Field(
        default=None,
        description="Optional provider override for this request",
    )
    llm_config: dict[str, Any] | None = Field(default=None, alias="model_config")

class GenerateResponse(BaseModel):
    """Response payload matched to frontend expectations."""
    id: str | None = None
    status: str = "completed"
    prompt: str
    json_spec: str | None = None
    debug_log: str | None = None
    cadquery_code: str | None = None
    stl_path: str | None = None
    step_path: str | None = None
    created_at: str | None = None
    # Original fields for backward compatibility if needed
    components: list[dict[str, Any]] | None = None
    blender_script: str | None = None

class RagStatusResponse(BaseModel):
    collection_count: int = 0
    running: bool = False
    error: str | None = None

class RagSearchRequest(BaseModel):
    query: str
    top_k: int = 3

# --- Endpoints ---

@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.get("/history")
def get_history() -> list[dict[str, Any]]:
    return load_history()

@app.get("/history/{item_id}")
def get_history_item(item_id: str) -> dict[str, Any]:
    history = load_history()
    for item in history:
        if item.get("id") == item_id:
            return item
    raise HTTPException(status_code=404, detail="Item not found")

@app.delete("/history/{item_id}")
def delete_history_item(item_id: str) -> dict[str, str]:
    history = load_history()
    new_history = [item for item in history if item.get("id") != item_id]
    if len(new_history) == len(history):
        raise HTTPException(status_code=404, detail="Item not found")
    save_history(new_history)
    return {"status": "deleted"}

@app.get("/rag/status", response_model=RagStatusResponse)
def get_rag_status():
    return RagStatusResponse()

@app.post("/rag/ingest")
def rag_ingest(payload: dict[str, Any]):
    return {"status": "mock_ingest_started"}

@app.post("/rag/search")
def rag_search(payload: RagSearchRequest):
    return {"results": [], "query": payload.query}

def classify_llm_error_status(detail: str) -> int:
    lowered = detail.lower()
    if "quota" in lowered or "429" in lowered or "rate limit" in lowered:
        return 429
    if "401" in lowered or "unauthorized" in lowered or "invalid api key" in lowered:
        return 401
    if "403" in lowered or "forbidden" in lowered or "permission" in lowered:
        return 403
    return 502

@app.post("/generate", response_model=GenerateResponse)
def generate(payload: GenerateRequest) -> GenerateResponse:
    LOGGER.info("Received generation request")

    item_id = str(uuid.uuid4())
    created_at = datetime.utcnow().isoformat() + "Z"

    try:
        service = create_llm_service(payload.provider)
        raw_json_dict = service.parse_prompt_to_json(payload.prompt)
        components = parse_components(raw_json_dict)
        validated = validate_components(components)
        blender_script, cadquery_script = generate_scripts(validated)

        # Prepare success response
        response = GenerateResponse(
            id=item_id,
            status="completed",
            prompt=payload.prompt,
            json_spec=json.dumps({"components": validated}, indent=2),
            debug_log=json.dumps([{"attempt": 1, "success": True, "code_generated": blender_script}]),
            cadquery_code=blender_script,
            created_at=created_at,
            components=validated,
            blender_script=blender_script
        )

        # Save to history
        history = load_history()
        history.insert(0, response.model_dump())
        save_history(history)

        return response

    except Exception as exc:
        LOGGER.error("Generation failed: %s", exc)
        detail = str(exc)
        status_code = 500
        
        if isinstance(exc, (GeminiError, GroqError, ValueError)):
            status_code = classify_llm_error_status(detail)
        elif isinstance(exc, (ParseError, ValidationError)):
            status_code = 422

        # Save failure to history
        failure_item = {
            "id": item_id,
            "status": "failed",
            "prompt": payload.prompt,
            "error_message": detail,
            "created_at": created_at
        }
        history = load_history()
        history.insert(0, failure_item)
        save_history(history)

        raise HTTPException(status_code=status_code, detail=detail) from exc

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
