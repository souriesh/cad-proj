"""Hole component script generators (subtractive geometry)."""

from __future__ import annotations

from components.utils import as_float, as_str, fnum


def generate_blender(component: dict) -> str:
    """Generate Blender bpy code for a cylindrical hole cutter."""
    params = component.get("parameters", {})
    name = as_str(component.get("name"), "hole")
    radius = as_float(params.get("radius"), 2.0)
    depth = as_float(params.get("depth"), 20.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    return (
        f"bpy.ops.mesh.primitive_cylinder_add(radius={fnum(radius)}, depth={fnum(depth)}, "
        f"location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
        "created_obj = bpy.context.active_object\n"
        f"created_obj.name = \"{name}_cutter\"\n"
    )


def generate_cadquery(component: dict) -> str:
    """Generate CadQuery code for a cylindrical hole cutter."""
    params = component.get("parameters", {})
    radius = as_float(params.get("radius"), 2.0)
    depth = as_float(params.get("depth"), 20.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".center({fnum(x)}, {fnum(y)})"
        f".circle({fnum(radius)})"
        f".extrude({fnum(depth)})"
        f".translate((0, 0, {fnum(z - (depth / 2.0))}))"
        ")\n"
    )
