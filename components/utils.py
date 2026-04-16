"""Shared helpers for CAD component code generation."""

from __future__ import annotations

from typing import Any


def as_float(value: Any, default: float) -> float:
    """Convert a value to float, or return default if conversion fails."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return float(default)


def as_int(value: Any, default: int) -> int:
    """Convert a value to int, or return default if conversion fails."""
    try:
        return int(value)
    except (TypeError, ValueError):
        return int(default)


def as_str(value: Any, default: str) -> str:
    """Convert a value to string, or return default if value is empty."""
    if value is None:
        return default
    text = str(value).strip()
    return text if text else default


def fnum(value: float) -> str:
    """Format a float as a compact Python numeric literal."""
    return f"{float(value):.6f}".rstrip("0").rstrip(".")