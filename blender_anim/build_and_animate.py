"""Build and animate a 3x3 Rubik's Cube in Blender 5.x from a solver JSON run.

Usage (headless):
    blender --background --python blender_anim/build_and_animate.py -- \
        --input runs/sample_solve_simplified.json \
        --output-blend blender_anim/rubik_cube.blend \
        --preview-dir blender_anim/previews

To render the full MP4 wallpaper loop directly:
    blender --background --python blender_anim/build_and_animate.py -- \
        --input runs/sample_solve_simplified.json \
        --output-blend blender_anim/rubik_cube.blend \
        --render-video runs/rubik_wallpaper.mp4
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Quaternion, Vector

# ---------------------------------------------------------------------------
# Visual & animation defaults (1080p @ 30fps, fast scramble + calm solve)
# ---------------------------------------------------------------------------

STEP = 1.0
CUBIE_SIZE = 0.945
CUBIE_BEVEL = 0.065
TILE_SIZE = 0.775
TILE_THICKNESS = 0.036
TILE_BEVEL = 0.022
# Slightly recessed feel: tile outer face sits barely proud of a dark pocket bezel
TILE_OFFSET = CUBIE_SIZE * 0.5 + 0.004

# Color palette (sRGB hex converted to linear for Blender shaders)
COLORS_HEX = {
    "W": 0xEDEFF4,  # Soft crisp white (avoids harsh clipping)
    "Y": 0xFFCE26,  # Rich golden yellow
    "G": 0x13B85D,  # Vibrant emerald green
    "B": 0x1E6BFF,  # Deep sapphire blue
    "R": 0xE22A37,  # Classic Rubik's crimson red
    "O": 0xFF7718,  # Warm vivid orange
    "BODY": 0x15171F,  # Lifted dark graphite (keeps bevel highlights readable)
    "GROOVE": 0x0A0B0F,  # Darker recessed tile surround
    "FLOOR": 0x0D1018,  # Matte-satin studio floor for subtle bounce reflections
}

# Initial solved face -> outward normal & color (matches cube_solver.cube indexing)
# Blender axes: +X right, -Y front, +Y back, +Z up, -Z down
FACE_NORMALS: Tuple[Tuple[int, int, int, str], ...] = (
    (0, 0, 1, "W"),   # TOP    (+Z)
    (-1, 0, 0, "R"),  # LEFT   (-X)
    (0, -1, 0, "G"),  # FRONT  (-Y)
    (1, 0, 0, "O"),   # RIGHT  (+X)
    (0, 1, 0, "B"),   # BACK   (+Y)
    (0, 0, -1, "Y"),  # BOTTOM (-Z)
)

# Move token base -> (axis_vec, layer_predicate_fn)
# Outward face normal axis: a -90 deg right-hand rotation is clockwise facing that face.
MOVE_DEFS: Dict[str, Tuple[Tuple[int, int, int], object]] = {
    "U": ((0, 0, 1), lambda ix, iy, iz: iz == 1),
    "D": ((0, 0, -1), lambda ix, iy, iz: iz == -1),
    "R": ((1, 0, 0), lambda ix, iy, iz: ix == 1),
    "L": ((-1, 0, 0), lambda ix, iy, iz: ix == -1),
    "F": ((0, -1, 0), lambda ix, iy, iz: iy == -1),
    "B": ((0, 1, 0), lambda ix, iy, iz: iy == 1),
    "x": ((1, 0, 0), lambda ix, iy, iz: True),
    "y": ((0, 0, 1), lambda ix, iy, iz: True),
    "z": ((0, -1, 0), lambda ix, iy, iz: True),
    "M": ((-1, 0, 0), lambda ix, iy, iz: ix == 0),
    "E": ((0, 0, -1), lambda ix, iy, iz: iz == 0),
    "S": ((0, -1, 0), lambda ix, iy, iz: iy == 0),
}


# ---------------------------------------------------------------------------
# Color & math helpers
# ---------------------------------------------------------------------------

def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_to_rgba(value: int, alpha: float = 1.0) -> Tuple[float, float, float, float]:
    r = srgb_to_linear(((value >> 16) & 0xFF) / 255.0)
    g = srgb_to_linear(((value >> 8) & 0xFF) / 255.0)
    b = srgb_to_linear((value & 0xFF) / 255.0)
    return (r, g, b, alpha)


def parse_move(move: str) -> Tuple[str, int]:
    """Return (base_move, signed_quarter_turns_cw in {-1, 1, 2})."""
    if not move:
        raise ValueError(f"Invalid move: {move!r}")
    base = move[0]
    suffix = move[1:]
    if base not in MOVE_DEFS:
        raise ValueError(f"Unsupported move base in {move!r}")
    if suffix == "":
        return base, 1
    if suffix == "'":
        return base, -1
    if suffix in ("2", "'2", "2'"):
        return base, 2
    raise ValueError(f"Unsupported move suffix in {move!r}")


def ease_in_out_cubic(t: float) -> float:
    if t < 0.5:
        return 4.0 * t * t * t
    p = -2.0 * t + 2.0
    return 1.0 - (p * p * p) / 2.0


def rotate_grid_point(grid: Tuple[int, int, int], axis: Tuple[int, int, int], angle: float) -> Tuple[int, int, int]:
    q = Quaternion(Vector(axis), angle)
    v = q @ Vector(grid)
    return (int(round(v.x)), int(round(v.y)), int(round(v.z)))


def set_bsdf_input(bsdf, name: str, value) -> None:
    if name in bsdf.inputs:
        bsdf.inputs[name].default_value = value


# ---------------------------------------------------------------------------
# Scene & material builders
# ---------------------------------------------------------------------------

def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def get_or_create_collection(name: str) -> bpy.types.Collection:
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def make_plastic_material(
    name: str,
    hex_color: int,
    roughness: float,
    coat_weight: float = 0.0,
    coat_roughness: float = 0.06,
    specular: float = 0.55,
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name=name)
    if not mat.node_tree:
        mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    set_bsdf_input(bsdf, "Base Color", hex_to_rgba(hex_color))
    set_bsdf_input(bsdf, "Roughness", roughness)
    set_bsdf_input(bsdf, "Specular IOR Level", specular)
    set_bsdf_input(bsdf, "Coat Weight", coat_weight)
    set_bsdf_input(bsdf, "Coat Roughness", coat_roughness)
    return mat


def make_materials() -> Dict[str, bpy.types.Material]:
    mats: Dict[str, bpy.types.Material] = {
        "BODY": make_plastic_material(
            "CubeBody_Graphite",
            0x1E222E,
            roughness=0.30,
            coat_weight=0.45,
            coat_roughness=0.16,
            specular=0.65,
        ),
        "GROOVE": make_plastic_material(
            "TileBezel_Dark",
            COLORS_HEX["GROOVE"],
            roughness=0.48,
            coat_weight=0.08,
            coat_roughness=0.28,
            specular=0.35,
        ),
    }
    for code in ("W", "Y", "G", "B", "R", "O"):
        mats[code] = make_plastic_material(
            f"Tile_{code}",
            COLORS_HEX[code],
            roughness=0.23,
            coat_weight=0.75,
            coat_roughness=0.14,
            specular=0.58,
        )
    return mats


def _append_beveled_box(
    bm: bmesh.types.BMesh,
    size: Tuple[float, float, float],
    center: Tuple[float, float, float],
    bevel_width: float,
    bevel_segments: int,
    mat_index: int,
) -> None:
    """Append a beveled box with assigned material index into an existing BMesh."""
    temp = bmesh.new()
    bmesh.ops.create_cube(temp, size=1.0)
    scale_m = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    trans_m = Matrix.Translation(center)
    bmesh.ops.transform(temp, matrix=scale_m, verts=temp.verts)
    bmesh.ops.bevel(
        temp,
        geom=list(temp.edges),
        offset=bevel_width,
        offset_type="OFFSET",
        segments=bevel_segments,
        profile=0.5,
        affect="EDGES",
        clamp_overlap=True,
    )
    bmesh.ops.transform(temp, matrix=trans_m, verts=temp.verts)
    for f in temp.faces:
        f.material_index = mat_index
        f.smooth = True

    vert_map = {}
    for v in temp.verts:
        vert_map[v.index] = bm.verts.new(v.co)
    for f in temp.faces:
        new_f = bm.faces.new([vert_map[v.index] for v in f.verts])
        new_f.material_index = f.material_index
        new_f.smooth = f.smooth
    temp.free()


def build_cubie_object(
    grid: Tuple[int, int, int],
    mats: Dict[str, bpy.types.Material],
    collection: bpy.types.Collection,
) -> bpy.types.Object:
    """Create a single beveled cubie with subtle recessed glossy colored tiles."""
    ix, iy, iz = grid
    mesh = bpy.data.meshes.new(f"CubieMesh_{ix}_{iy}_{iz}")
    obj = bpy.data.objects.new(f"Cubie_{ix}_{iy}_{iz}", mesh)
    collection.objects.link(obj)

    obj.data.materials.append(mats["BODY"])    # slot 0
    obj.data.materials.append(mats["GROOVE"])  # slot 1
    mat_slots: Dict[str, int] = {"BODY": 0, "GROOVE": 1}

    bm = bmesh.new()
    # Core rounded dark graphite cubie body
    _append_beveled_box(
        bm,
        size=(CUBIE_SIZE, CUBIE_SIZE, CUBIE_SIZE),
        center=(0.0, 0.0, 0.0),
        bevel_width=CUBIE_BEVEL,
        bevel_segments=4,
        mat_index=0,
    )

    # Add glossy tile + subtle recessed dark frame on every exterior face
    for nx, ny, nz, color_code in FACE_NORMALS:
        if (nx != 0 and ix != nx) or (ny != 0 and iy != ny) or (nz != 0 and iz != nz):
            continue

        if color_code not in mat_slots:
            mat_slots[color_code] = len(obj.data.materials)
            obj.data.materials.append(mats[color_code])

        # Determine thin axis size vs face width/height
        frame_size = (
            0.018 if nx else TILE_SIZE + 0.042,
            0.018 if ny else TILE_SIZE + 0.042,
            0.018 if nz else TILE_SIZE + 0.042,
        )
        frame_center = (
            nx * (CUBIE_SIZE * 0.5 - 0.002),
            ny * (CUBIE_SIZE * 0.5 - 0.002),
            nz * (CUBIE_SIZE * 0.5 - 0.002),
        )
        _append_beveled_box(
            bm,
            size=frame_size,
            center=frame_center,
            bevel_width=0.007,
            bevel_segments=2,
            mat_index=1,
        )

        tile_size = (
            TILE_THICKNESS if nx else TILE_SIZE,
            TILE_THICKNESS if ny else TILE_SIZE,
            TILE_THICKNESS if nz else TILE_SIZE,
        )
        tile_center = (
            nx * (TILE_OFFSET - TILE_THICKNESS * 0.35),
            ny * (TILE_OFFSET - TILE_THICKNESS * 0.35),
            nz * (TILE_OFFSET - TILE_THICKNESS * 0.35),
        )
        _append_beveled_box(
            bm,
            size=tile_size,
            center=tile_center,
            bevel_width=TILE_BEVEL,
            bevel_segments=3,
            mat_index=mat_slots[color_code],
        )

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()

    obj.rotation_mode = "QUATERNION"
    obj.rotation_quaternion = Quaternion((1.0, 0.0, 0.0, 0.0))
    obj.location = Vector((ix * STEP, iy * STEP, iz * STEP))
    return obj


def build_cube(collection: bpy.types.Collection) -> Tuple[bpy.types.Object, List[dict]]:
    """Build CubeRoot empty + 26 cubies and return tracking records."""
    mats = make_materials()
    root = bpy.data.objects.new("CubeRoot", None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.5
    root.location = Vector((0.0, 0.0, 2.95))
    collection.objects.link(root)

    cubies: List[dict] = []
    for ix in (-1, 0, 1):
        for iy in (-1, 0, 1):
            for iz in (-1, 0, 1):
                if ix == 0 and iy == 0 and iz == 0:
                    continue
                obj = build_cubie_object((ix, iy, iz), mats, collection)
                obj.parent = root
                cubies.append(
                    {
                        "obj": obj,
                        "grid": (ix, iy, iz),
                        "quat": Quaternion((1.0, 0.0, 0.0, 0.0)),
                    }
                )
    return root, cubies


def setup_studio(cube_root: bpy.types.Object) -> None:
    """Create sleek dark minimalist backdrop, floor reflections, lighting, and camera."""
    studio = get_or_create_collection("Studio")
    scene = bpy.context.scene

    # World: subtle dark slate-blue vertical gradient (not flat dead black)
    world = bpy.data.worlds.new("DarkMinimalWorld")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()

    tex_coord = nt.nodes.new("ShaderNodeTexCoord")
    sep_xyz = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    bg = nt.nodes.new("ShaderNodeBackground")
    out = nt.nodes.new("ShaderNodeOutputWorld")

    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = hex_to_rgba(0x0B0F18)
    mid = ramp.color_ramp.elements.new(0.45)
    mid.color = hex_to_rgba(0x1D253A)
    ramp.color_ramp.elements[1].position = 0.95
    ramp.color_ramp.elements[1].color = hex_to_rgba(0x0C101A)

    bg.inputs["Strength"].default_value = 0.72

    nt.links.new(tex_coord.outputs["Generated"], sep_xyz.inputs["Vector"])
    nt.links.new(sep_xyz.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    # Matte-satin studio floor to catch soft colored bounce reflections from the cube
    bpy.ops.mesh.primitive_plane_add(size=80.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.name = "StudioFloor"
    floor.parent = None
    for c in list(floor.users_collection):
        c.objects.unlink(floor)
    studio.objects.link(floor)

    floor_mat = bpy.data.materials.new("StudioFloor_Mat")
    if not floor_mat.node_tree:
        floor_mat.use_nodes = True
    fnt = floor_mat.node_tree
    bsdf = fnt.nodes.get("Principled BSDF")
    set_bsdf_input(bsdf, "Base Color", hex_to_rgba(0x121622))
    set_bsdf_input(bsdf, "Roughness", 0.30)
    set_bsdf_input(bsdf, "Specular IOR Level", 0.55)
    set_bsdf_input(bsdf, "Coat Weight", 0.35)
    set_bsdf_input(bsdf, "Coat Roughness", 0.24)
    floor.data.materials.append(floor_mat)

    def add_area_light(
        name: str,
        location: Tuple[float, float, float],
        target: Vector,
        energy: float,
        color_hex: int,
        size: float,
        size_y: Optional[float] = None,
    ) -> bpy.types.Object:
        ldata = bpy.data.lights.new(name=name, type="AREA")
        ldata.energy = energy
        ldata.color = hex_to_rgba(color_hex)[:3]
        if size_y is not None:
            ldata.shape = "RECTANGLE"
            ldata.size = size
            ldata.size_y = size_y
        else:
            ldata.shape = "DISK"
            ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        lobj.location = Vector(location)
        direction = target - lobj.location
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        studio.objects.link(lobj)
        return lobj

    cube_center = cube_root.location.copy()

    # Large softbox lighting (smooth satin gradients across tiles instead of sharp glare disks)
    add_area_light("KeyLight", (-7.8, -7.6, 9.5), cube_center, energy=560.0, color_hex=0xFFF6EA, size=10.5, size_y=8.0)
    # Cool blue-violet rim softbox — carves out the dark graphite silhouette
    add_area_light("RimLight_Left", (-7.0, 7.6, 6.7), cube_center, energy=480.0, color_hex=0x8FC0FF, size=9.5, size_y=7.0)
    # Warm gentle fill softbox (front-right)
    add_area_light("FillLight_Right", (8.8, -5.8, 5.3), cube_center, energy=260.0, color_hex=0xFFE9D8, size=11.0, size_y=8.0)
    # Wide overhead diffuser strip for top bevel sheen
    add_area_light("TopStrip", (0.8, 0.5, 11.1), cube_center, energy=210.0, color_hex=0xDDE9FF, size=12.0, size_y=4.5)
    # Soft back kicker for right-rear bevel & subtle slate backdrop falloff
    add_area_light("BackKicker", (7.4, 6.8, 3.7), cube_center, energy=260.0, color_hex=0x9BD0FF, size=8.0, size_y=5.5)

    # Camera: roomy 50mm wallpaper framing (~55-60% vertical height + visible floor reflections)
    cam_data = bpy.data.cameras.new("HeroCamera")
    cam_data.lens = 50.0
    cam_data.dof.use_dof = False
    cam_obj = bpy.data.objects.new("HeroCamera", cam_data)
    cam_obj.location = Vector((10.6, -11.4, 8.7))
    direction = (cube_center + Vector((0.0, 0.0, -0.45))) - cam_obj.location
    cam_obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    studio.objects.link(cam_obj)
    scene.camera = cam_obj


# ---------------------------------------------------------------------------
# Animation engine (zero-drift exact-arc quaternion keyframing)
# ---------------------------------------------------------------------------

def insert_rest_keyframe(cubies: Sequence[dict], frame: int) -> None:
    for c in cubies:
        obj = c["obj"]
        obj.keyframe_insert(data_path="location", frame=frame)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=frame)


def animate_move(
    cubies: Sequence[dict],
    move: str,
    start_frame: int,
    duration_frames: int,
) -> int:
    """Animate a single move across [start_frame, start_frame + duration_frames]."""
    base, qturns = parse_move(move)
    axis_tuple, predicate = MOVE_DEFS[base]
    axis_vec = Vector(axis_tuple)
    # Outward normal axis: -90 deg per clockwise quarter turn
    total_angle = -qturns * (math.pi * 0.5)

    affected = [c for c in cubies if predicate(*c["grid"])]
    end_frame = start_frame + duration_frames

    # Anchor start state for every affected cubie
    start_data = [
        (c, Vector((c["grid"][0] * STEP, c["grid"][1] * STEP, c["grid"][2] * STEP)), c["quat"].copy())
        for c in affected
    ]

    # Sample every frame so cubies follow a true circular arc with zero clipping
    for f in range(start_frame, end_frame + 1):
        t = (f - start_frame) / float(duration_frames)
        angle = total_angle * ease_in_out_cubic(t)
        dq = Quaternion(axis_vec, angle)
        for c, start_loc, start_quat in start_data:
            obj = c["obj"]
            obj.location = dq @ start_loc
            obj.rotation_quaternion = (dq @ start_quat).normalized()
            obj.keyframe_insert(data_path="location", frame=f)
            obj.keyframe_insert(data_path="rotation_quaternion", frame=f)

    # Commit exact integer grid position and normalized quaternion
    final_dq = Quaternion(axis_vec, total_angle)
    for c, _, start_quat in start_data:
        c["grid"] = rotate_grid_point(c["grid"], axis_tuple, total_angle)
        c["quat"] = (final_dq @ start_quat).normalized()

    # Keep unaffected cubies pinned at start & end so Blender doesn't interpolate across prior gaps
    for c in cubies:
        if predicate(*c["grid"]):
            continue
        obj = c["obj"]
        obj.keyframe_insert(data_path="location", frame=start_frame)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=start_frame)
        obj.keyframe_insert(data_path="location", frame=end_frame)
        obj.keyframe_insert(data_path="rotation_quaternion", frame=end_frame)

    return end_frame


def animate_subtle_float(cube_root: bpy.types.Object, total_frames: int, fps: int) -> None:
    """Add a gentle seamless looping hover so the cube feels alive even during pauses."""
    base_z = cube_root.location.z
    amp_z = 0.085
    amp_rot = math.radians(2.2)

    step = max(1, fps // 3)
    frames = list(range(1, total_frames, step)) + [total_frames]
    for f in frames:
        phase = 2.0 * math.pi * ((f - 1) / max(1, total_frames - 1))
        cube_root.location.z = base_z + math.sin(phase * 4.0) * amp_z
        cube_root.rotation_euler = Euler(
            (
                math.sin(phase * 2.0) * amp_rot,
                math.cos(phase * 2.0) * amp_rot * 0.65,
                math.sin(phase) * math.radians(6.0),
            ),
            "XYZ",
        )
        cube_root.keyframe_insert(data_path="location", frame=f)
        cube_root.keyframe_insert(data_path="rotation_euler", frame=f)


def build_animation(
    cube_root: bpy.types.Object,
    cubies: Sequence[dict],
    payload: dict,
    fps: int = 30,
    scramble_frames_per_turn: int = 6,   # ~0.20s snappy scramble
    solve_frames_per_turn: int = 13,     # ~0.43s calm solve
    double_turn_scale: float = 1.35,
    pause_after_start: int = 45,         # 1.5s solved intro hold
    pause_before_solve: int = 36,        # 1.2s pause after scramble
    pause_between_stages: int = 12,      # 0.4s subtle breath between stages
    pause_at_end: int = 75,              # 2.5s solved hold (loops seamlessly)
) -> Dict[str, int]:
    """Keyframe the entire scramble -> pause -> stage-by-stage solve -> hold loop."""
    markers: Dict[str, int] = {}
    scene = bpy.context.scene

    # Record references to White (+Z) and Green (-Y) center cubies BEFORE any moves
    # so we can smoothly re-orient back to the exact starting view for a seamless loop.
    white_center = next(c for c in cubies if c["grid"] == (0, 0, 1))
    green_center = next(c for c in cubies if c["grid"] == (0, -1, 0))

    frame = 1
    markers["solved_start"] = frame
    insert_rest_keyframe(cubies, frame)

    frame += pause_after_start
    insert_rest_keyframe(cubies, frame)

    # Scramble phase (fast & snappy)
    scramble_moves: List[str] = payload["scramble"]["moves"]
    markers["scramble_start"] = frame
    for m in scramble_moves:
        _, qturns = parse_move(m)
        dur = max(3, int(round(scramble_frames_per_turn * (double_turn_scale if abs(qturns) == 2 else 1.0))))
        frame = animate_move(cubies, m, frame, dur) + 1
    markers["scrambled"] = frame
    insert_rest_keyframe(cubies, frame)

    frame += pause_before_solve
    insert_rest_keyframe(cubies, frame)

    # Solve phase (calm, human-readable Beginner's Method stages)
    markers["solve_start"] = frame
    stages = payload["solution"]["stages"]
    for idx, stage in enumerate(stages):
        stage_name = stage["stage"]
        if idx == len(stages) // 2:
            markers["mid_solve"] = frame
        for m in stage["moves"]:
            base, qturns = parse_move(m)
            base_dur = solve_frames_per_turn
            if base in ("x", "y", "z"):
                base_dur = int(round(solve_frames_per_turn * 1.15))
            dur = max(5, int(round(base_dur * (double_turn_scale if abs(qturns) == 2 else 1.0))))
            frame = animate_move(cubies, m, frame, dur) + 1
        if idx < len(stages) - 1:
            insert_rest_keyframe(cubies, frame)
            frame += pause_between_stages
            insert_rest_keyframe(cubies, frame)
        # Keep safe key for first stage inspection
        if stage_name == "White Cross":
            markers["after_white_cross"] = frame

    reorient_moves: List[str] = []
    # 1) Bring White center back to TOP (0, 0, 1)
    wg = white_center["grid"]
    if wg == (0, 0, -1):
        reorient_moves.append("x2")
    elif wg == (0, -1, 0):
        reorient_moves.append("x")
    elif wg == (0, 1, 0):
        reorient_moves.append("x'")
    elif wg == (-1, 0, 0):
        reorient_moves.append("z")
    elif wg == (1, 0, 0):
        reorient_moves.append("z'")

    # Apply those tentatively on virtual coordinates to check Green center next
    virt_green = green_center["grid"]
    for m in reorient_moves:
        b, qt = parse_move(m)
        ax, _ = MOVE_DEFS[b]
        virt_green = rotate_grid_point(virt_green, ax, -qt * math.pi * 0.5)

    # 2) Bring Green center back to FRONT (0, -1, 0) via y rotation
    if virt_green == (1, 0, 0):
        reorient_moves.append("y")
    elif virt_green == (0, 1, 0):
        reorient_moves.append("y2")
    elif virt_green == (-1, 0, 0):
        reorient_moves.append("y'")

    if reorient_moves:
        insert_rest_keyframe(cubies, frame)
        frame += int(round(fps * 0.7))
        insert_rest_keyframe(cubies, frame)
        for m in reorient_moves:
            _, qturns = parse_move(m)
            dur = int(round(solve_frames_per_turn * (1.8 if abs(qturns) == 2 else 1.25)))
            frame = animate_move(cubies, m, frame, dur) + 1

    markers["solved_end"] = frame
    insert_rest_keyframe(cubies, frame)
    frame += pause_at_end
    insert_rest_keyframe(cubies, frame)

    scene.frame_start = 1
    scene.frame_end = frame
    scene.render.fps = fps

    animate_subtle_float(cube_root, frame, fps)
    return markers


# ---------------------------------------------------------------------------
# Render configuration
# ---------------------------------------------------------------------------

def configure_render(width: int, height: int, fps: int) -> None:
    scene = bpy.context.scene

    # Use EEVEE (fast on RTX 3050; supports Blender 5.x identifier safely)
    engine_items = {item.identifier for item in scene.render.bl_rna.properties["engine"].enum_items}
    if "BLENDER_EEVEE" in engine_items:
        scene.render.engine = "BLENDER_EEVEE"
    elif "BLENDER_EEVEE_NEXT" in engine_items:
        scene.render.engine = "BLENDER_EEVEE_NEXT"

    scene.render.resolution_x = width
    scene.render.resolution_y = height
    scene.render.resolution_percentage = 100
    scene.render.fps = fps

    # EEVEE quality settings (guarded with hasattr for forward compatibility)
    eevee = scene.eevee
    if hasattr(eevee, "taa_render_samples"):
        eevee.taa_render_samples = 64
    if hasattr(eevee, "use_raytracing"):
        eevee.use_raytracing = True

    # AgX color management for crisp contrast & rich tile colors
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.0


def configure_viewport_defaults() -> None:
    """Open saved .blend files straight into Camera View + Rendered shading."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type != "VIEW_3D":
                continue
            for space in area.spaces:
                if space.type == "VIEW_3D":
                    space.shading.type = "RENDERED"
                    space.overlay.show_overlays = False
                    if space.region_3d is not None:
                        space.region_3d.view_perspective = "CAMERA"


def render_previews(preview_dir: Path, markers: Dict[str, int]) -> None:
    scene = bpy.context.scene
    preview_dir.mkdir(parents=True, exist_ok=True)
    scene.render.image_settings.file_format = "PNG"

    shots = [
        ("01_solved.png", markers.get("solved_start", 1)),
        ("02_scrambled.png", markers.get("scrambled", 1)),
        ("03_after_white_cross.png", markers.get("after_white_cross", markers.get("mid_solve", 1))),
        ("04_mid_solve.png", markers.get("mid_solve", 1)),
        ("05_solved_end.png", markers.get("solved_end", scene.frame_end)),
    ]
    for filename, frame in shots:
        scene.frame_set(int(frame))
        scene.render.filepath = str(preview_dir / filename)
        bpy.ops.render.render(write_still=True)


def render_video(output_video: Path) -> None:
    scene = bpy.context.scene
    output_video.parent.mkdir(parents=True, exist_ok=True)

    img = scene.render.image_settings
    if hasattr(img, "media_type"):
        img.media_type = "VIDEO"
    else:
        img.file_format = "FFMPEG"

    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.filepath = str(output_video)
    bpy.ops.render.render(animation=True)


def parse_args() -> argparse.Namespace:
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []

    parser = argparse.ArgumentParser(description="Build & animate Rubik's Cube in Blender.")
    parser.add_argument("--input", required=True, help="Path to solver JSON file.")
    parser.add_argument("--output-blend", default=None, help="Optional path to save .blend file.")
    parser.add_argument("--preview-dir", default=None, help="Optional folder to render preview PNGs.")
    parser.add_argument("--render-video", default=None, help="Optional output path for full MP4 render.")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--scramble-frames", type=int, default=6)
    parser.add_argument("--solve-frames", type=int, default=13)
    return parser.parse_args(argv)


def main() -> None:
    args = parse_args()
    payload = json.loads(Path(args.input).read_text(encoding="utf-8"))

    clear_scene()
    cube_col = get_or_create_collection("RubiksCube")
    cube_root, cubies = build_cube(cube_col)
    setup_studio(cube_root)
    configure_render(args.width, args.height, args.fps)
    configure_viewport_defaults()

    markers = build_animation(
        cube_root,
        cubies,
        payload,
        fps=args.fps,
        scramble_frames_per_turn=args.scramble_frames,
        solve_frames_per_turn=args.solve_frames,
    )

    scene = bpy.context.scene
    duration_sec = scene.frame_end / float(args.fps)
    print(f"[rubik_anim] Total frames: {scene.frame_end} ({duration_sec:.1f}s @ {args.fps} fps)")
    print(f"[rubik_anim] Markers: {markers}")

    if args.output_blend:
        blend_path = Path(args.output_blend).resolve()
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))
        print(f"[rubik_anim] Saved blend: {blend_path}")

    if args.preview_dir:
        render_previews(Path(args.preview_dir).resolve(), markers)
        print(f"[rubik_anim] Rendered previews to: {Path(args.preview_dir).resolve()}")

    if args.render_video:
        render_video(Path(args.render_video).resolve())
        print(f"[rubik_anim] Rendered video to: {Path(args.render_video).resolve()}")


if __name__ == "__main__":
    main()
