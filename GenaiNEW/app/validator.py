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
    "box": {
        "width": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 40.0},
        "depth": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 30.0},
        "height": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 10.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "plate": {
        "width": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 80.0},
        "depth": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 50.0},
        "height": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 6.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "shaft": {
        "radius": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 6.0},
        "length": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 40.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "tube": {
        "outer_radius": {"type": float, "required": True, "min": 0.2, "max": 2000.0, "default": 10.0},
        "inner_radius": {"type": float, "required": True, "min": 0.1, "max": 1900.0, "default": 7.5},
        "length": {"type": float, "required": True, "min": 0.1, "max": 10000.0, "default": 40.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "flange": {
        "outer_radius": {"type": float, "required": True, "min": 0.5, "max": 3000.0, "default": 20.0},
        "inner_radius": {"type": float, "required": True, "min": 0.1, "max": 2900.0, "default": 8.0},
        "thickness": {"type": float, "required": True, "min": 0.1, "max": 500.0, "default": 8.0},
        "bolt_hole_radius": {"type": float, "required": False, "min": 0.1, "max": 200.0, "default": 2.5},
        "bolt_circle_radius": {"type": float, "required": False, "min": 0.5, "max": 3000.0, "default": 14.0},
        "bolt_count": {"type": int, "required": False, "min": 2, "max": 64, "default": 4},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "bushing": {
        "outer_radius": {"type": float, "required": True, "min": 0.2, "max": 2000.0, "default": 10.0},
        "inner_radius": {"type": float, "required": True, "min": 0.1, "max": 1900.0, "default": 6.0},
        "length": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 20.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "pulley": {
        "outer_radius": {"type": float, "required": True, "min": 0.5, "max": 2000.0, "default": 16.0},
        "bore_radius": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 4.0},
        "width": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 12.0},
        "groove_depth": {"type": float, "required": False, "min": 0.1, "max": 200.0, "default": 2.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "spacer": {
        "outer_radius": {"type": float, "required": True, "min": 0.2, "max": 1000.0, "default": 6.0},
        "inner_radius": {"type": float, "required": True, "min": 0.1, "max": 900.0, "default": 3.0},
        "length": {"type": float, "required": True, "min": 0.1, "max": 2000.0, "default": 10.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "standoff": {
        "flat_distance": {"type": float, "required": True, "min": 1.0, "max": 1000.0, "default": 10.0},
        "hole_radius": {"type": float, "required": True, "min": 0.1, "max": 300.0, "default": 2.5},
        "length": {"type": float, "required": True, "min": 0.1, "max": 500.0, "default": 15.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "l_bracket": {
        "width": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 50.0},
        "height": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 40.0},
        "depth": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 30.0},
        "thickness": {"type": float, "required": True, "min": 0.5, "max": 500.0, "default": 6.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "u_bracket": {
        "width": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 40.0},
        "height": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 30.0},
        "depth": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 40.0},
        "wall": {"type": float, "required": True, "min": 0.5, "max": 500.0, "default": 5.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "gusset": {
        "length": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 40.0},
        "height": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 30.0},
        "thickness": {"type": float, "required": True, "min": 0.5, "max": 500.0, "default": 6.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "hex_nut": {
        "flat_distance": {"type": float, "required": True, "min": 1.0, "max": 1000.0, "default": 12.0},
        "thickness": {"type": float, "required": True, "min": 0.1, "max": 500.0, "default": 6.0},
        "bore_radius": {"type": float, "required": True, "min": 0.1, "max": 400.0, "default": 4.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "bolt": {
        "shank_radius": {"type": float, "required": True, "min": 0.1, "max": 400.0, "default": 4.0},
        "shank_length": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 30.0},
        "head_radius": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 7.0},
        "head_height": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 5.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "washer": {
        "outer_radius": {"type": float, "required": True, "min": 0.2, "max": 1000.0, "default": 8.0},
        "inner_radius": {"type": float, "required": True, "min": 0.1, "max": 900.0, "default": 4.0},
        "thickness": {"type": float, "required": True, "min": 0.1, "max": 200.0, "default": 2.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "bearing_block": {
        "width": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 50.0},
        "depth": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 30.0},
        "height": {"type": float, "required": True, "min": 1.0, "max": 5000.0, "default": 20.0},
        "bore_radius": {"type": float, "required": True, "min": 0.1, "max": 500.0, "default": 6.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "rx": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "ry": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
        "rz": {"type": float, "required": False, "min": -360.0, "max": 360.0, "default": 0.0},
    },
    "coupling": {
        "outer_radius": {"type": float, "required": True, "min": 0.2, "max": 1000.0, "default": 12.0},
        "length": {"type": float, "required": True, "min": 0.1, "max": 2000.0, "default": 30.0},
        "bore_a_radius": {"type": float, "required": True, "min": 0.1, "max": 900.0, "default": 4.0},
        "bore_b_radius": {"type": float, "required": True, "min": 0.1, "max": 900.0, "default": 5.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "key": {
        "width": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 6.0},
        "height": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 6.0},
        "length": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 20.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "pin": {
        "radius": {"type": float, "required": True, "min": 0.1, "max": 500.0, "default": 3.0},
        "length": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 20.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "slot_plate": {
        "width": {"type": float, "required": True, "min": 1.0, "max": 10000.0, "default": 80.0},
        "depth": {"type": float, "required": True, "min": 1.0, "max": 10000.0, "default": 50.0},
        "thickness": {"type": float, "required": True, "min": 0.1, "max": 500.0, "default": 6.0},
        "slot_length": {"type": float, "required": True, "min": 0.1, "max": 5000.0, "default": 20.0},
        "slot_width": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 8.0},
        "slot_count": {"type": int, "required": False, "min": 1, "max": 100, "default": 2},
        "slot_pitch": {"type": float, "required": False, "min": 0.1, "max": 5000.0, "default": 25.0},
        "x": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "y": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
        "z": {"type": float, "required": False, "min": -10000.0, "max": 10000.0, "default": 0.0},
    },
    "flywheel": {
        "outer_radius": {"type": float, "required": True, "min": 0.5, "max": 3000.0, "default": 25.0},
        "inner_radius": {"type": float, "required": True, "min": 0.1, "max": 2900.0, "default": 8.0},
        "thickness": {"type": float, "required": True, "min": 0.1, "max": 1000.0, "default": 12.0},
        "spoke_count": {"type": int, "required": False, "min": 3, "max": 24, "default": 6},
        "spoke_width": {"type": float, "required": False, "min": 0.1, "max": 500.0, "default": 4.0},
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
        for key in ("name", "group", "role", "target"):
            value = component.get(key)
            if isinstance(value, str) and value.strip():
                result[key] = value.strip()

        for key in ("rx", "ry", "rz"):
            value = component.get(key)
            if isinstance(value, (int, float)):
                result[key] = float(value)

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
