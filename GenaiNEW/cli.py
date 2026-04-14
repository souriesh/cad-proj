"""Basic CLI to test prompt-to-script generation pipeline."""

from __future__ import annotations

import argparse
import json
import logging
import os

from dotenv import load_dotenv

from app.gemini_service import GeminiError, GeminiService
from app.groq_service import GroqError, GroqService
from app.merger import generate_scripts
from app.parser import ParseError, parse_components
from app.validator import ValidationError, validate_components


def build_parser() -> argparse.ArgumentParser:
    """Create command-line argument parser."""
    parser = argparse.ArgumentParser(description="Generate Blender and CadQuery scripts from natural language")
    parser.add_argument("prompt", type=str, help="Natural language CAD prompt")
    parser.add_argument("--json", action="store_true", help="Print normalized components JSON")
    return parser


def main() -> int:
    """CLI entry point."""
    load_dotenv()
    logging.basicConfig(
        level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )

    args = build_parser().parse_args()

    try:
        provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower()
        if provider == "groq":
            service = GroqService()
        elif provider == "gemini":
            service = GeminiService()
        else:
            raise ValueError(f"Unsupported LLM_PROVIDER '{provider}'. Use 'gemini' or 'groq'.")

        payload = service.parse_prompt_to_json(args.prompt)
        components = parse_components(payload)
        validated = validate_components(components)
        blender_script, cadquery_script = generate_scripts(validated)

        if args.json:
            print(json.dumps({"components": validated}, indent=2))

        print("\n=== Blender Script ===\n")
        print(blender_script)
        print("\n=== CadQuery Script ===\n")
        print(cadquery_script)
        return 0
    except (GeminiError, GroqError, ParseError, ValidationError, ValueError) as exc:
        print(f"Error: {exc}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
