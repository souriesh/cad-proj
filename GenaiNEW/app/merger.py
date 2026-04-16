"""CAD script generation and merge layer for Blender and CadQuery."""

from __future__ import annotations

from typing import Any, Callable

from components import base, cylinder, gear, hole, mechanical
from components.utils import fnum

BlenderFn = Callable[[dict[str, Any]], str]
CadqueryFn = Callable[[dict[str, Any]], str]

BLENDER_GENERATORS: dict[str, BlenderFn] = {
    "base": base.generate_blender,
    "cylinder": cylinder.generate_blender,
    "gear": gear.generate_blender,
    "hole": hole.generate_blender,
    "box": mechanical.generate_blender,
    "plate": mechanical.generate_blender,
    "shaft": mechanical.generate_blender,
    "tube": mechanical.generate_blender,
    "flange": mechanical.generate_blender,
    "bushing": mechanical.generate_blender,
    "pulley": mechanical.generate_blender,
    "spacer": mechanical.generate_blender,
    "standoff": mechanical.generate_blender,
    "l_bracket": mechanical.generate_blender,
    "u_bracket": mechanical.generate_blender,
    "gusset": mechanical.generate_blender,
    "hex_nut": mechanical.generate_blender,
    "bolt": mechanical.generate_blender,
    "washer": mechanical.generate_blender,
    "bearing_block": mechanical.generate_blender,
    "coupling": mechanical.generate_blender,
    "key": mechanical.generate_blender,
    "pin": mechanical.generate_blender,
    "slot_plate": mechanical.generate_blender,
    "flywheel": mechanical.generate_blender,
}

CADQUERY_GENERATORS: dict[str, CadqueryFn] = {
    "base": base.generate_cadquery,
    "cylinder": cylinder.generate_cadquery,
    "gear": gear.generate_cadquery,
    "hole": hole.generate_cadquery,
    "box": mechanical.generate_cadquery,
    "plate": mechanical.generate_cadquery,
    "shaft": mechanical.generate_cadquery,
    "tube": mechanical.generate_cadquery,
    "flange": mechanical.generate_cadquery,
    "bushing": mechanical.generate_cadquery,
    "pulley": mechanical.generate_cadquery,
    "spacer": mechanical.generate_cadquery,
    "standoff": mechanical.generate_cadquery,
    "l_bracket": mechanical.generate_cadquery,
    "u_bracket": mechanical.generate_cadquery,
    "gusset": mechanical.generate_cadquery,
    "hex_nut": mechanical.generate_cadquery,
    "bolt": mechanical.generate_cadquery,
    "washer": mechanical.generate_cadquery,
    "bearing_block": mechanical.generate_cadquery,
    "coupling": mechanical.generate_cadquery,
    "key": mechanical.generate_cadquery,
    "pin": mechanical.generate_cadquery,
    "slot_plate": mechanical.generate_cadquery,
    "flywheel": mechanical.generate_cadquery,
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
        "objects_by_name = {}",
        "primary_obj = None",
        "",
    ]

    body: list[str] = []
    for idx, component in enumerate(components):
        ctype = component["type"]
        generator = BLENDER_GENERATORS[ctype]
        object_name = component.get("name") or f"{ctype}_{idx}"
        rx = float(component.get("rx", 0.0) or 0.0)
        ry = float(component.get("ry", 0.0) or 0.0)
        rz = float(component.get("rz", 0.0) or 0.0)
        body.append(f"# Component {idx}: {ctype}")
        body.append(generator(component))
        body.extend(
            [
                f'created_obj.name = "{object_name}"',
                f"created_obj.rotation_mode = 'XYZ'",
                f"created_obj.rotation_euler = (math.radians({rx}), math.radians({ry}), math.radians({rz}))",
                f'objects_by_name["{object_name}"] = created_obj',
            ]
        )

        if ctype == "hole":
            target_name = component.get("target")
            if isinstance(target_name, str) and target_name.strip():
                target_expr = f'objects_by_name.get("{target_name.strip()}")'
            else:
                target_expr = "primary_obj"

            body.extend(
                [
                    f"cut_target = {target_expr}",
                    "if cut_target is not None:",
                    "    cutter_obj = created_obj",
                    "    mod = cut_target.modifiers.new(name=f\"HoleCut_{len(cut_target.modifiers)}\", type=\"BOOLEAN\")",
                    "    mod.operation = \"DIFFERENCE\"",
                    "    mod.object = cutter_obj",
                    "    bpy.context.view_layer.objects.active = cut_target",
                    "    bpy.ops.object.modifier_apply(modifier=mod.name)",
                    "    bpy.data.objects.remove(cutter_obj, do_unlink=True)",
                ]
            )
        else:
            body.extend(
                [
                    "if primary_obj is None:",
                    "    primary_obj = created_obj",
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
        "named_solids = {}",
        "primary_name = None",
        "result = None",
        "",
    ]

    body: list[str] = []
    for idx, component in enumerate(components):
        ctype = component["type"]
        generator = CADQUERY_GENERATORS[ctype]
        object_name = component.get("name") or f"{ctype}_{idx}"
        rx = float(component.get("rx", 0.0) or 0.0)
        ry = float(component.get("ry", 0.0) or 0.0)
        rz = float(component.get("rz", 0.0) or 0.0)
        params = component.get("parameters", {})
        px = float(params.get("x", 0.0) or 0.0)
        py = float(params.get("y", 0.0) or 0.0)
        pz = float(params.get("z", 0.0) or 0.0)
        body.append(f"# Component {idx}: {ctype}")
        body.append(generator(component))
        if rx or ry or rz:
            body.extend(
                [
                    f"created_solid = created_solid.translate(({fnum(-px)}, {fnum(-py)}, {fnum(-pz)}))",
                    f"created_solid = created_solid.rotate((0, 0, 0), (1, 0, 0), {fnum(rx)})" if rx else "",
                    f"created_solid = created_solid.rotate((0, 0, 0), (0, 1, 0), {fnum(ry)})" if ry else "",
                    f"created_solid = created_solid.rotate((0, 0, 0), (0, 0, 1), {fnum(rz)})" if rz else "",
                    f"created_solid = created_solid.translate(({fnum(px)}, {fnum(py)}, {fnum(pz)}))",
                ]
            )
        body.extend(
            [
                f'named_solids["{object_name}"] = created_solid',
                f'primary_name = primary_name or "{object_name}"' if ctype != "hole" else "",
            ]
        )
        if ctype == "hole":
            target_name = component.get("target")
            if isinstance(target_name, str) and target_name.strip():
                target_expr = f'"{target_name.strip()}"'
            else:
                target_expr = "primary_name"

            body.extend(
                [
                    f"cut_target_name = {target_expr}",
                    "if cut_target_name and cut_target_name in named_solids:",
                    "    named_solids[cut_target_name] = named_solids[cut_target_name].cut(created_solid)",
                    "    result = named_solids[cut_target_name]",
                ]
            )
        body.append("")

    footer = [
        "result = cq.Compound.makeCompound([solid.val() for solid in named_solids.values()]) if named_solids else None",
        "show_object(result)  # In CQ-Editor; ignored in plain Python if unavailable.",
    ]

    return "\n".join(header + body + footer).strip() + "\n"
