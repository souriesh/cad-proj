"""Parser for Gemini structured CAD output."""

from __future__ import annotations

from typing import Any


class ParseError(ValueError):
    """Raised when Gemini output structure is invalid."""


def parse_components(payload: dict[str, Any]) -> list[dict[str, Any]]:
    """Extract and validate the top-level components list shape."""
    components = payload.get("components")

    if not isinstance(components, list):
        raise ParseError("Expected 'components' to be a list")

    normalized: list[dict[str, Any]] = []
    for index, item in enumerate(components):
        if not isinstance(item, dict):
            raise ParseError(f"Component at index {index} must be an object")

        ctype = item.get("type")
        params = item.get("parameters", {})

        if not isinstance(ctype, str) or not ctype.strip():
            raise ParseError(f"Component at index {index} missing valid 'type'")
        if not isinstance(params, dict):
            raise ParseError(f"Component at index {index} has invalid 'parameters'")

        component = {"type": ctype.strip().lower(), "parameters": params}
        for key in ("name", "group", "role", "target"):
            value = item.get(key)
            if isinstance(value, str) and value.strip():
                component[key] = value.strip()

        for key in ("rx", "ry", "rz"):
            value = item.get(key)
            if isinstance(value, (int, float)):
                component[key] = float(value)

        normalized.append(component)

    return normalized
