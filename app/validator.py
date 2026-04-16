"""Validation and normalization for CAD components."""

from __future__ import annotations

from typing import Any


class ValidationError(ValueError):
    """Raised when component validation fails."""


PARAM_RULES: dict[str, dict[str, dict[str, Any]]] = {
    "gear": {
        "teeth": {"type": int, "required": True, "min": 6, "max": 300, "default": 20},
        "module": {"type": float, "required": False, "min": 0.2, "max": 50.0, "default": 2.0},
        "thickness": {"type": float, "required": False, "min": 0.5, "max": 200.0, "default": 8.0},
        "bore_radius": {"type": float, "required": False, "min": 0.0, "max": 200.0, "default": 0.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "cylinder": {
        "radius": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 5.0},
        "height": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 10.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "hole": {
        "radius": {"type": float, "required": True, "min": 0.05, "max": 3000.0, "default": 2.0},
        "depth": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 20.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "base": {
        "width": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 40.0},
        "depth": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 30.0},
        "height": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 8.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
}


def validate_components(components: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Validate component list and return normalized components."""
    validated: list[dict[str, Any]] = []

    for idx, component in enumerate(components):
        ctype = component.get("type")
        if ctype not in PARAM_RULES:
            supported = ", ".join(sorted(PARAM_RULES.keys()))
            raise ValidationError(f"Unsupported component type '{ctype}' at index {idx}. Supported: {supported}")

        rules = PARAM_RULES[ctype]
        raw_params = component.get("parameters", {})
        params: dict[str, Any] = {}

        for key, rule in rules.items():
            value = raw_params.get(key, rule["default"])
            if value is None and rule["required"]:
                raise ValidationError(f"Missing required parameter '{key}' for component '{ctype}' at index {idx}")

            converted = _convert_number(value, rule["type"], key, ctype, idx)
            min_v = rule["min"]
            max_v = rule["max"]
            if converted < min_v or converted > max_v:
                raise ValidationError(
                    f"Parameter '{key}' for component '{ctype}' at index {idx} out of range [{min_v}, {max_v}]"
                )
            params[key] = converted

        # Pass through optional naming metadata if provided.
        result = {"type": ctype, "parameters": params}
        if isinstance(component.get("name"), str) and component["name"].strip():
            result["name"] = component["name"].strip()

        validated.append(result)

    return validated


def _convert_number(value: Any, expected_type: type, key: str, ctype: str, idx: int) -> int | float:
    """Convert number to expected type and raise validation error on failure."""
    try:
        return int(value) if expected_type is int else float(value)
    except (TypeError, ValueError) as exc:
        raise ValidationError(
            f"Parameter '{key}' for component '{ctype}' at index {idx} must be numeric"
        ) from exc
