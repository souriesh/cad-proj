"""CAD script generation and merge layer for Blender and CadQuery."""

from __future__ import annotations

from typing import Any, Callable

from components import base, cylinder, gear, hole

BlenderFn = Callable[[dict[str, Any]], str]
CadqueryFn = Callable[[dict[str, Any]], str]

BLENDER_GENERATORS: dict[str, BlenderFn] = {
    "base": base.generate_blender,
    "cylinder": cylinder.generate_blender,
    "gear": gear.generate_blender,
    "hole": hole.generate_blender,
}

CADQUERY_GENERATORS: dict[str, CadqueryFn] = {
    "base": base.generate_cadquery,
    "cylinder": cylinder.generate_cadquery,
    "gear": gear.generate_cadquery,
    "hole": hole.generate_cadquery,
}


def generate_scripts(components: list[dict[str, Any]]) -> tuple[str, str]:
    """Generate merged Blender and CadQuery scripts from normalized components."""
    blender_script = _merge_blender(components)
    cadquery_script = _merge_cadquery(components)
    return blender_script, cadquery_script


def _merge_blender(components: list[dict[str, Any]]) -> str:
    header = [
        "import bpy",
        "import bmesh",
        "import math",
        "import mathutils",
        "",
        "# Clear selected objects to avoid accidental operations.",
        "for obj in bpy.context.selected_objects:",
        "    obj.select_set(False)",
        "",
        "main_obj = None",
        "",
    ]

    body: list[str] = []
    for idx, component in enumerate(components):
        ctype = component["type"]
        generator = BLENDER_GENERATORS[ctype]
        body.append(f"# Component {idx}: {ctype}")
        body.append(generator(component))
        if ctype == "hole":
            body.extend(
                [
                    "if main_obj is not None:",
                    "    cutter_obj = created_obj",
                    "    mod = main_obj.modifiers.new(name=f\"HoleCut_{len(main_obj.modifiers)}\", type=\"BOOLEAN\")",
                    "    mod.operation = \"DIFFERENCE\"",
                    "    mod.object = cutter_obj",
                    "    bpy.context.view_layer.objects.active = main_obj",
                    "    bpy.ops.object.modifier_apply(modifier=mod.name)",
                    "    bpy.data.objects.remove(cutter_obj, do_unlink=True)",
                ]
            )
        else:
            body.extend(
                [
                    "if main_obj is None:",
                    "    main_obj = created_obj",
                    "else:",
                    "    bool_mod = main_obj.modifiers.new(name=f\"Union_{len(main_obj.modifiers)}\", type=\"BOOLEAN\")",
                    "    bool_mod.operation = \"UNION\"",
                    "    bool_mod.object = created_obj",
                    "    bpy.context.view_layer.objects.active = main_obj",
                    "    bpy.ops.object.modifier_apply(modifier=bool_mod.name)",
                    "    bpy.data.objects.remove(created_obj, do_unlink=True)",
                ]
            )
        body.append("")

    return "\n".join(header + body).strip() + "\n"


def _merge_cadquery(components: list[dict[str, Any]]) -> str:
    header = [
        "import cadquery as cq",
        "import math",
        "",
        "def build_gear_profile_points(teeth: int, outer_radius: float, root_radius: float):",
        "    pts = []",
        "    segments = max(teeth * 2, 12)",
        "    for i in range(segments):",
        "        a = (i / segments) * (2.0 * math.pi)",
        "        r = outer_radius if i % 2 == 0 else root_radius",
        "        pts.append((r * math.cos(a), r * math.sin(a)))",
        "    return pts",
        "",
        "result = None",
        "",
    ]

    body: list[str] = []
    for idx, component in enumerate(components):
        ctype = component["type"]
        generator = CADQUERY_GENERATORS[ctype]
        body.append(f"# Component {idx}: {ctype}")
        body.append(generator(component))
        if ctype == "hole":
            body.extend(
                [
                    "if result is not None:",
                    "    result = result.cut(created_solid)",
                ]
            )
        else:
            body.extend(
                [
                    "if result is None:",
                    "    result = created_solid",
                    "else:",
                    "    result = result.union(created_solid)",
                ]
            )
        body.append("")

    footer = ["show_object(result)  # In CQ-Editor; ignored in plain Python if unavailable."]

    return "\n".join(header + body + footer).strip() + "\n"
