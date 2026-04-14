"""Gear component script generators."""

from __future__ import annotations

from components.utils import as_float, as_int, as_str, fnum


def generate_blender(component: dict) -> str:
    """Generate Blender bpy+bmesh code for a simple involute-like gear body."""
    params = component.get("parameters", {})
    name = as_str(component.get("name"), "gear")
    teeth = as_int(params.get("teeth"), 20)
    module = as_float(params.get("module"), 2.0)
    thickness = as_float(params.get("thickness"), 8.0)
    bore_radius = as_float(params.get("bore_radius"), 0.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    pitch_radius = (teeth * module) / 2.0
    outer_radius = pitch_radius + module
    root_radius = max(pitch_radius - (1.25 * module), module)

    return (
        f"mesh = bpy.data.meshes.new(\"{name}_mesh\")\n"
        f"created_obj = bpy.data.objects.new(\"{name}\", mesh)\n"
        "bpy.context.collection.objects.link(created_obj)\n"
        f"created_obj.location = ({fnum(x)}, {fnum(y)}, {fnum(z)})\n"
        "bm = bmesh.new()\n"
        "verts = []\n"
        f"segments = {teeth * 2}\n"
        "for i in range(segments):\n"
        "    angle = (i / segments) * (2.0 * math.pi)\n"
        f"    r = {fnum(outer_radius)} if i % 2 == 0 else {fnum(root_radius)}\n"
        "    verts.append(bm.verts.new((r * math.cos(angle), r * math.sin(angle), 0.0)))\n"
        "bm.faces.new(verts)\n"
        "bm.normal_update()\n"
        "face = bm.faces[0]\n"
        "extruded = bmesh.ops.extrude_face_region(bm, geom=[face])\n"
        f"translate_vec = mathutils.Vector((0.0, 0.0, {fnum(thickness)}))\n"
        "extruded_verts = [g for g in extruded[\"geom\"] if isinstance(g, bmesh.types.BMVert)]\n"
        "bmesh.ops.translate(bm, verts=extruded_verts, vec=translate_vec)\n"
        "bm.to_mesh(mesh)\n"
        "bm.free()\n"
        "bpy.context.view_layer.objects.active = created_obj\n"
        "created_obj.select_set(True)\n"
        f"if {fnum(bore_radius)} > 0:\n"
        "    bpy.ops.mesh.primitive_cylinder_add(\n"
        f"        radius={fnum(bore_radius)},\n"
        f"        depth={fnum(thickness * 1.2)},\n"
        "        location=created_obj.location\n"
        "    )\n"
        "    bore_cutter = bpy.context.active_object\n"
        "    bore_mod = created_obj.modifiers.new(name=\"BoreCut\", type=\"BOOLEAN\")\n"
        "    bore_mod.operation = \"DIFFERENCE\"\n"
        "    bore_mod.object = bore_cutter\n"
        "    bpy.context.view_layer.objects.active = created_obj\n"
        "    bpy.ops.object.modifier_apply(modifier=bore_mod.name)\n"
        "    bpy.data.objects.remove(bore_cutter, do_unlink=True)\n"
    )


def generate_cadquery(component: dict) -> str:
    """Generate CadQuery code for a simple gear profile extrusion."""
    params = component.get("parameters", {})
    teeth = as_int(params.get("teeth"), 20)
    module = as_float(params.get("module"), 2.0)
    thickness = as_float(params.get("thickness"), 8.0)
    bore_radius = as_float(params.get("bore_radius"), 0.0)
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    pitch_radius = (teeth * module) / 2.0
    outer_radius = pitch_radius + module
    root_radius = max(pitch_radius - (1.25 * module), module)

    cut_expr = ""
    if bore_radius > 0:
        cut_expr = (
            f".cut(cq.Workplane(\"XY\").circle({fnum(bore_radius)}).extrude({fnum(thickness * 1.2)}))"
        )

    return (
        "gear_pts = build_gear_profile_points("
        f"teeth={teeth}, outer_radius={fnum(outer_radius)}, root_radius={fnum(root_radius)}"
        ")\n"
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        ".polyline(gear_pts)"
        ".close()"
        f".extrude({fnum(thickness)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (thickness / 2.0))}))"
        f"{cut_expr}"
        ")\n"
    )
