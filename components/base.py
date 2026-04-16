"""Base plate component script generators."""

from __future__ import annotations

from components.utils import as_float, as_str, fnum


def generate_blender(component: dict) -> str:
    """Generate Blender bpy code for a rectangular base plate."""
    params = component.get("parameters", {})
    name = as_str(component.get("name"), "base")
    width = as_float(params.get("width"), 40.0)
    depth = as_float(params.get("depth"), 30.0)
    height = as_float(params.get("height"), 8.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    return (
        f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
        "created_obj = bpy.context.active_object\n"
        f"created_obj.name = \"{name}\"\n"
        f"created_obj.scale = ({fnum(width / 2.0)}, {fnum(depth / 2.0)}, {fnum(height / 2.0)})\n"
        "bpy.context.view_layer.objects.active = created_obj\n"
        "bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)\n"
    )


def generate_cadquery(component: dict) -> str:
    """Generate CadQuery code for a rectangular base plate."""
    params = component.get("parameters", {})
    width = as_float(params.get("width"), 40.0)
    depth = as_float(params.get("depth"), 30.0)
    height = as_float(params.get("height"), 8.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".box({fnum(width)}, {fnum(depth)}, {fnum(height)}, centered=(True, True, True))"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))"
        ")\n"
    )
