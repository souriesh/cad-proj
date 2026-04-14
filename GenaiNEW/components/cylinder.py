"""Cylinder component script generators."""

from __future__ import annotations

from components.utils import as_float, as_str, fnum


def generate_blender(component: dict) -> str:
    """Generate Blender bpy code for a cylinder object."""
    params = component.get("parameters", {})
    name = as_str(component.get("name"), "cylinder")
    radius = as_float(params.get("radius"), 5.0)
    height = as_float(params.get("height"), 10.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    return (
        f"bpy.ops.mesh.primitive_cylinder_add(radius={fnum(radius)}, depth={fnum(height)}, "
        f"location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
        f"created_obj = bpy.context.active_object\n"
        f"created_obj.name = \"{name}\"\n"
    )


def generate_cadquery(component: dict) -> str:
    """Generate CadQuery code for a cylinder solid."""
    params = component.get("parameters", {})
    radius = as_float(params.get("radius"), 5.0)
    height = as_float(params.get("height"), 10.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".center({fnum(x)}, {fnum(y)})"
        f".circle({fnum(radius)})"
        f".extrude({fnum(height)})"
        f".translate((0, 0, {fnum(z - (height / 2.0))}))"
        ")\n"
    )
