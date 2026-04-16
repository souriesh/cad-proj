"""Mechanical component script generators for CadQuery and Blender."""

from __future__ import annotations

from components.utils import as_float, as_int, as_str, fnum


def generate_blender(component: dict) -> str:
    """Generate Blender bpy code for common mechanical components."""
    ctype = as_str(component.get("type"), "").lower()
    params = component.get("parameters", {})
    name = as_str(component.get("name"), ctype or "component")
    x = as_float(params.get("x"), 0.0)
    y = as_float(params.get("y"), 0.0)
    z = as_float(params.get("z"), 0.0)

    if ctype == "l_bracket":
        width = as_float(params.get("width"), 50.0)
        height = as_float(params.get("height"), 40.0)
        depth = as_float(params.get("depth"), 30.0)
        thickness = as_float(params.get("thickness"), 6.0)
        leg_b_x = (width - thickness) / 2.0
        leg_b_z = (height - thickness) / 2.0
        return (
            f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
            "leg_a = bpy.context.active_object\n"
            f"leg_a.scale = ({fnum(width / 2.0)}, {fnum(depth / 2.0)}, {fnum(thickness / 2.0)})\n"
            "bpy.context.view_layer.objects.active = leg_a\n"
            "bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)\n"
            f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=({fnum(x + leg_b_x)}, {fnum(y)}, {fnum(z + leg_b_z)}))\n"
            "leg_b = bpy.context.active_object\n"
            f"leg_b.scale = ({fnum(thickness / 2.0)}, {fnum(depth / 2.0)}, {fnum(height / 2.0)})\n"
            "bpy.context.view_layer.objects.active = leg_b\n"
            "bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)\n"
            "leg_a.select_set(True)\n"
            "leg_b.select_set(True)\n"
            "bpy.context.view_layer.objects.active = leg_a\n"
            "bpy.ops.object.join()\n"
            "created_obj = bpy.context.active_object\n"
            f"created_obj.name = \"{name}\"\n"
        )

    if ctype in {"box", "plate", "slot_plate", "u_bracket", "gusset", "bearing_block"}:
        width = as_float(params.get("width"), 40.0)
        depth = as_float(params.get("depth"), 30.0)
        height = as_float(params.get("height"), 10.0)
        return (
            f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
            "created_obj = bpy.context.active_object\n"
            f"created_obj.name = \"{name}\"\n"
            f"created_obj.scale = ({fnum(width / 2.0)}, {fnum(depth / 2.0)}, {fnum(height / 2.0)})\n"
            "bpy.context.view_layer.objects.active = created_obj\n"
            "bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)\n"
        )

    if ctype in {"shaft", "pin", "spacer", "standoff", "washer", "bolt", "tube", "bushing", "pulley", "flywheel", "coupling", "flange"}:
        radius = as_float(params.get("radius"), as_float(params.get("outer_radius"), 5.0))
        length = as_float(params.get("length"), as_float(params.get("height"), 20.0))
        return (
            f"bpy.ops.mesh.primitive_cylinder_add(radius={fnum(radius)}, depth={fnum(length)}, "
            f"location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
            "created_obj = bpy.context.active_object\n"
            f"created_obj.name = \"{name}\"\n"
        )

    if ctype in {"hex_nut", "key"}:
        radius = as_float(params.get("radius"), as_float(params.get("flat_distance"), 8.0) / 2.0)
        height = as_float(params.get("height"), as_float(params.get("thickness"), 6.0))
        return (
            f"bpy.ops.mesh.primitive_cylinder_add(vertices=6, radius={fnum(radius)}, depth={fnum(height)}, "
            f"location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
            "created_obj = bpy.context.active_object\n"
            f"created_obj.name = \"{name}\"\n"
        )

    return (
        f"bpy.ops.mesh.primitive_cube_add(size=1.0, location=({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
        "created_obj = bpy.context.active_object\n"
        f"created_obj.name = \"{name}\"\n"
    )


def generate_cadquery(component: dict) -> str:
    """Generate CadQuery code for common mechanical components."""
    ctype = as_str(component.get("type"), "").lower()
    params = component.get("parameters", {})

    dispatch = {
        "box": _cq_box,
        "plate": _cq_box,
        "shaft": _cq_shaft,
        "tube": _cq_tube,
        "flange": _cq_flange,
        "bushing": _cq_bushing,
        "pulley": _cq_pulley,
        "spacer": _cq_spacer,
        "standoff": _cq_standoff,
        "l_bracket": _cq_l_bracket,
        "u_bracket": _cq_u_bracket,
        "gusset": _cq_gusset,
        "hex_nut": _cq_hex_nut,
        "bolt": _cq_bolt,
        "washer": _cq_washer,
        "bearing_block": _cq_bearing_block,
        "coupling": _cq_coupling,
        "key": _cq_key,
        "pin": _cq_pin,
        "slot_plate": _cq_slot_plate,
        "flywheel": _cq_flywheel,
    }
    builder = dispatch.get(ctype, _cq_box)
    return builder(params)


def _xyz(params: dict) -> tuple[float, float, float]:
    return (
        as_float(params.get("x"), 0.0),
        as_float(params.get("y"), 0.0),
        as_float(params.get("z"), 0.0),
    )


def _cq_box(params: dict) -> str:
    width = as_float(params.get("width"), 40.0)
    depth = as_float(params.get("depth"), 30.0)
    height = as_float(params.get("height"), 10.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".box({fnum(width)}, {fnum(depth)}, {fnum(height)}, centered=(True, True, True))"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))"
        ")\n"
    )


def _cq_shaft(params: dict) -> str:
    radius = as_float(params.get("radius"), 6.0)
    length = as_float(params.get("length"), 40.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".circle({fnum(radius)})"
        f".extrude({fnum(length)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))"
        ")\n"
    )


def _cq_tube(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 10.0)
    inner_radius = as_float(params.get("inner_radius"), 7.5)
    length = as_float(params.get("length"), 40.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".circle({fnum(outer_radius)})"
        f".circle({fnum(inner_radius)})"
        f".extrude({fnum(length)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))"
        ")\n"
    )


def _cq_flange(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 20.0)
    inner_radius = as_float(params.get("inner_radius"), 8.0)
    thickness = as_float(params.get("thickness"), 8.0)
    bolt_hole_radius = as_float(params.get("bolt_hole_radius"), 2.5)
    bolt_circle_radius = as_float(params.get("bolt_circle_radius"), 14.0)
    bolt_count = as_int(params.get("bolt_count"), 4)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".circle({fnum(outer_radius)})"
        f".circle({fnum(inner_radius)})"
        f".extrude({fnum(thickness)})"
        f".faces(\">Z\").workplane()"
        f".polarArray({fnum(bolt_circle_radius)}, 0, 360, {bolt_count})"
        f".hole({fnum(bolt_hole_radius * 2.0)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (thickness / 2.0))}))"
        ")\n"
    )


def _cq_bushing(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 10.0)
    inner_radius = as_float(params.get("inner_radius"), 6.0)
    length = as_float(params.get("length"), 20.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".circle({fnum(outer_radius)})"
        f".circle({fnum(inner_radius)})"
        f".extrude({fnum(length)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))"
        ")\n"
    )


def _cq_pulley(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 16.0)
    bore_radius = as_float(params.get("bore_radius"), 4.0)
    width = as_float(params.get("width"), 12.0)
    groove_depth = as_float(params.get("groove_depth"), 2.0)
    x, y, z = _xyz(params)
    groove_radius = max(outer_radius - groove_depth, bore_radius + 0.5)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".circle({fnum(outer_radius)})"
        f".extrude({fnum(width)})"
        f".faces(\">Z\").workplane(offset={fnum(-width / 2.0)})"
        f".circle({fnum(groove_radius)})"
        f".cutBlind({fnum(width * 0.5)})"
        f".cut(cq.Workplane(\"XY\").circle({fnum(bore_radius)}).extrude({fnum(width * 1.2)}))"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (width / 2.0))}))"
        ")\n"
    )


def _cq_spacer(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 6.0)
    inner_radius = as_float(params.get("inner_radius"), 3.0)
    length = as_float(params.get("length"), 10.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".circle({fnum(outer_radius)})"
        f".circle({fnum(inner_radius)})"
        f".extrude({fnum(length)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))"
        ")\n"
    )


def _cq_standoff(params: dict) -> str:
    flat_distance = as_float(params.get("flat_distance"), 10.0)
    hole_radius = as_float(params.get("hole_radius"), 2.5)
    length = as_float(params.get("length"), 15.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = ("
        "cq.Workplane(\"XY\")"
        f".polygon(6, {fnum(flat_distance)})"
        f".extrude({fnum(length)})"
        f".faces(\">Z\").workplane().hole({fnum(hole_radius * 2.0)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))"
        ")\n"
    )


def _cq_l_bracket(params: dict) -> str:
    width = as_float(params.get("width"), 50.0)
    height = as_float(params.get("height"), 40.0)
    thickness = as_float(params.get("thickness"), 6.0)
    depth = as_float(params.get("depth"), 30.0)
    x, y, z = _xyz(params)
    return (
        "leg_a = cq.Workplane(\"XY\").box("
        f"{fnum(width)}, {fnum(depth)}, {fnum(thickness)}, centered=(True, True, True))\n"
        "leg_b = cq.Workplane(\"XY\").box("
        f"{fnum(thickness)}, {fnum(depth)}, {fnum(height)}, centered=(True, True, True))"
        f".translate(({fnum((width - thickness) / 2.0)}, 0, {fnum((height - thickness) / 2.0)}))\n"
        "created_solid = leg_a.union(leg_b)"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
    )


def _cq_u_bracket(params: dict) -> str:
    width = as_float(params.get("width"), 40.0)
    depth = as_float(params.get("depth"), 40.0)
    height = as_float(params.get("height"), 30.0)
    wall = as_float(params.get("wall"), 5.0)
    x, y, z = _xyz(params)
    return (
        "outer = cq.Workplane(\"XY\").box("
        f"{fnum(width)}, {fnum(depth)}, {fnum(height)}, centered=(True, True, True))\n"
        "inner = cq.Workplane(\"XY\").box("
        f"{fnum(max(width - 2.0 * wall, wall))}, {fnum(depth)}, {fnum(max(height - wall, wall))}, centered=(True, True, True))"
        f".translate((0, 0, {fnum(wall / 2.0)}))\n"
        "created_solid = outer.cut(inner)"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))\n"
    )


def _cq_gusset(params: dict) -> str:
    length = as_float(params.get("length"), 40.0)
    height = as_float(params.get("height"), 30.0)
    thickness = as_float(params.get("thickness"), 6.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XZ\")"
        ".polyline(["
        f"(0, 0), ({fnum(length)}, 0), (0, {fnum(height)})"
        "]).close()"
        f".extrude({fnum(thickness)})"
        f".translate(({fnum(x - (length / 3.0))}, {fnum(y)}, {fnum(z - (height / 3.0))}))"
        ")\n"
    )


def _cq_hex_nut(params: dict) -> str:
    flat_distance = as_float(params.get("flat_distance"), 12.0)
    thickness = as_float(params.get("thickness"), 6.0)
    bore_radius = as_float(params.get("bore_radius"), 4.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XY\")"
        f".polygon(6, {fnum(flat_distance)})"
        f".extrude({fnum(thickness)})"
        f".cut(cq.Workplane(\"XY\").circle({fnum(bore_radius)}).extrude({fnum(thickness * 1.2)}))"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (thickness / 2.0))}))"
        ")\n"
    )


def _cq_bolt(params: dict) -> str:
    shank_radius = as_float(params.get("shank_radius"), 4.0)
    shank_length = as_float(params.get("shank_length"), 30.0)
    head_radius = as_float(params.get("head_radius"), 7.0)
    head_height = as_float(params.get("head_height"), 5.0)
    x, y, z = _xyz(params)
    return (
        "shank = cq.Workplane(\"XY\").circle("
        f"{fnum(shank_radius)}).extrude({fnum(shank_length)})\n"
        "head = cq.Workplane(\"XY\").polygon(6, "
        f"{fnum(head_radius * 2.0)}).extrude({fnum(head_height)})"
        f".translate((0, 0, {fnum(shank_length)}))\n"
        "created_solid = shank.union(head)"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - ((shank_length + head_height) / 2.0))}))\n"
    )


def _cq_washer(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 8.0)
    inner_radius = as_float(params.get("inner_radius"), 4.0)
    thickness = as_float(params.get("thickness"), 2.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XY\")"
        f".circle({fnum(outer_radius)}).circle({fnum(inner_radius)})"
        f".extrude({fnum(thickness)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (thickness / 2.0))}))"
        ")\n"
    )


def _cq_bearing_block(params: dict) -> str:
    width = as_float(params.get("width"), 50.0)
    depth = as_float(params.get("depth"), 30.0)
    height = as_float(params.get("height"), 20.0)
    bore_radius = as_float(params.get("bore_radius"), 6.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XY\")"
        f".box({fnum(width)}, {fnum(depth)}, {fnum(height)}, centered=(True, True, True))"
        f".faces(\">Y\").workplane().hole({fnum(bore_radius * 2.0)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))"
        ")\n"
    )


def _cq_coupling(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 12.0)
    length = as_float(params.get("length"), 30.0)
    bore_a_radius = as_float(params.get("bore_a_radius"), 4.0)
    bore_b_radius = as_float(params.get("bore_b_radius"), 5.0)
    x, y, z = _xyz(params)
    return (
        "body = cq.Workplane(\"XY\").circle("
        f"{fnum(outer_radius)}).extrude({fnum(length)})\n"
        "bore_a = cq.Workplane(\"XY\").circle("
        f"{fnum(bore_a_radius)}).extrude({fnum(length * 0.52)})\n"
        "bore_b = cq.Workplane(\"XY\").circle("
        f"{fnum(bore_b_radius)}).extrude({fnum(length * 0.52)})"
        f".translate((0, 0, {fnum(length * 0.48)}))\n"
        "created_solid = body.cut(bore_a).cut(bore_b)"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))\n"
    )


def _cq_key(params: dict) -> str:
    width = as_float(params.get("width"), 6.0)
    height = as_float(params.get("height"), 6.0)
    length = as_float(params.get("length"), 20.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XY\")"
        f".box({fnum(length)}, {fnum(width)}, {fnum(height)}, centered=(True, True, True))"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))"
        ")\n"
    )


def _cq_pin(params: dict) -> str:
    radius = as_float(params.get("radius"), 3.0)
    length = as_float(params.get("length"), 20.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XY\")"
        f".circle({fnum(radius)}).extrude({fnum(length)})"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (length / 2.0))}))"
        ")\n"
    )


def _cq_slot_plate(params: dict) -> str:
    width = as_float(params.get("width"), 80.0)
    depth = as_float(params.get("depth"), 50.0)
    thickness = as_float(params.get("thickness"), 6.0)
    slot_length = as_float(params.get("slot_length"), 20.0)
    slot_width = as_float(params.get("slot_width"), 8.0)
    slot_count = as_int(params.get("slot_count"), 2)
    pitch = as_float(params.get("slot_pitch"), 25.0)
    x, y, z = _xyz(params)
    return (
        "created_solid = (cq.Workplane(\"XY\")"
        f".box({fnum(width)}, {fnum(depth)}, {fnum(thickness)}, centered=(True, True, True))"
        f".faces(\">Z\").workplane()"
        f".rarray({fnum(pitch)}, 1, {slot_count}, 1)"
        f".slot2D({fnum(slot_length)}, {fnum(slot_width)}, 0).cutThruAll()"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z)}))"
        ")\n"
    )


def _cq_flywheel(params: dict) -> str:
    outer_radius = as_float(params.get("outer_radius"), 25.0)
    inner_radius = as_float(params.get("inner_radius"), 8.0)
    thickness = as_float(params.get("thickness"), 12.0)
    x, y, z = _xyz(params)
    spoke_count = as_int(params.get("spoke_count"), 6)
    spoke_width = as_float(params.get("spoke_width"), 4.0)
    return (
        "rim = cq.Workplane(\"XY\").circle("
        f"{fnum(outer_radius)}).circle({fnum(outer_radius - spoke_width)}).extrude({fnum(thickness)})\n"
        "hub = cq.Workplane(\"XY\").circle("
        f"{fnum(inner_radius * 1.7)}).extrude({fnum(thickness)})\n"
        "spokes = cq.Workplane(\"XY\").polarArray("
        f"{fnum((outer_radius + inner_radius) / 2.0)}, 0, 360, {spoke_count})"
        f".rect({fnum(spoke_width)}, {fnum(outer_radius - inner_radius)})"
        f".extrude({fnum(thickness)})\n"
        "created_solid = rim.union(hub).union(spokes)"
        f".cut(cq.Workplane(\"XY\").circle({fnum(inner_radius)}).extrude({fnum(thickness * 1.2)}))"
        f".translate(({fnum(x)}, {fnum(y)}, {fnum(z - (thickness / 2.0))}))\n"
    )