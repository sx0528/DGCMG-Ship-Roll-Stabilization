# -*- coding: utf-8 -*-
r"""
Build a Blender 3D demo of the dual-frame CMG assembly.

Run:
    "D:\Blender\blender.exe" --background --factory-startup --python build_cmg_demo.py
    "D:\Blender\blender.exe" --background --factory-startup --python build_cmg_demo.py -- --video

The geometry follows CMG-ME-001 (bench configuration, mm to m):
base 480x480x20, outer frame 440x320x368, flywheel phi300x40,
inner frame 350x190x230 (5 mm flywheel clearance), overall height 400.
"""
import bpy
import math
import os
import sys
from mathutils import Vector, Quaternion

ROOT = os.path.dirname(os.path.abspath(__file__))
RENDERS = os.path.join(ROOT, "renders")
os.makedirs(RENDERS, exist_ok=True)
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DO_VIDEO = "--video" in ARGV
DO_GLB = "--glb" in ARGV

# -----------------------------------------------------------------------------
# scene reset
# -----------------------------------------------------------------------------
bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for datablocks in (bpy.data.meshes, bpy.data.curves, bpy.data.materials,
                   bpy.data.lights, bpy.data.cameras):
    for block in list(datablocks):
        if block.users == 0:
            datablocks.remove(block)

scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.length_unit = "METERS"
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start = 1
scene.frame_end = 192  # 8 s demo
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.media_type = "IMAGE"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"
try:
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    pass
try:
    scene.eevee.taa_render_samples = 96
    scene.eevee.shadow_ray_count = 4
    scene.eevee.shadow_step_count = 8
    scene.eevee.fast_gi_quality = 0.75
    scene.eevee.fast_gi_ray_count = 4
    scene.eevee.fast_gi_step_count = 16
    scene.eevee.use_fast_gi = False
except Exception:
    pass

# -----------------------------------------------------------------------------
# materials
# -----------------------------------------------------------------------------
def make_mat(name, color, metallic=0.0, roughness=0.4, emission=None, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
    if out is None:
        out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Base Color"].default_value = (*color, alpha)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    if emission:
        bsdf.inputs["Emission Color"].default_value = (*emission[0], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission[1]
    if alpha < 1.0:
        mat.diffuse_color = (*color, alpha)
        mat.surface_render_method = "DITHERED"
    return mat


MAT_ALU = make_mat("Aluminium", (0.38, 0.43, 0.51), metallic=0.88, roughness=0.30)
MAT_FRAME = make_mat("Frame_Satin", (0.27, 0.32, 0.40), metallic=0.82, roughness=0.34)
MAT_DARK = make_mat("Base_Graphite", (0.022, 0.030, 0.043), metallic=0.30, roughness=0.34)
MAT_STEEL = make_mat("Bearing_Steel", (0.66, 0.70, 0.76), metallic=1.0, roughness=0.20)
MAT_BLACK = make_mat("Rubber_Black", (0.008, 0.009, 0.012), metallic=0.0, roughness=0.55)
MAT_ORANGE = make_mat("Flywheel_Bronze", (0.60, 0.18, 0.020), metallic=0.72, roughness=0.34)
MAT_ORANGE_DARK = make_mat("Flywheel_Rim", (0.35, 0.10, 0.015), metallic=0.88, roughness=0.28)
MAT_CYAN = make_mat("Accent_Cyan", (0.015, 0.24, 0.36), metallic=0.55, roughness=0.28)
MAT_WHITE = make_mat("Marker_White", (0.85, 0.87, 0.9), metallic=0.0, roughness=0.45)

# -----------------------------------------------------------------------------
# helpers
# -----------------------------------------------------------------------------
def assign(obj, mat):
    obj.data.materials.append(mat)


def bevel(obj, width=0.002, segments=2):
    mod = obj.modifiers.new("Soft edge", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(35)


def add_box(name, size, loc, mat, rot=(0, 0, 0), bevel_w=0.002, bevel_s=2):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    assign(obj, mat)
    if bevel_w:
        bevel(obj, bevel_w, bevel_s)
    return obj


def add_cyl(name, radius, depth, loc, axis, mat, vertices=64, bevel_w=0.0012, smooth=True):
    if axis == "X":
        rot = (0, math.radians(90), 0)
    elif axis == "Y":
        rot = (math.radians(90), 0, 0)
    else:
        rot = (0, 0, 0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices, radius=radius, depth=depth,
                                        location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    if smooth:
        # smooth side faces, keep flat end caps
        for p in obj.data.polygons:
            p.use_smooth = len(p.vertices) <= 4
    if bevel_w:
        bevel(obj, bevel_w, 2)
    return obj


def add_torus(name, major, minor, loc, axis, mat):
    if axis == "X":
        rot = (0, math.radians(90), 0)
    elif axis == "Y":
        rot = (math.radians(90), 0, 0)
    else:
        rot = (0, 0, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor,
                                     major_segments=64, minor_segments=12,
                                     location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    assign(obj, mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def parent_keep(obj, parent):
    mw = obj.matrix_world.copy()
    obj.parent = parent
    obj.matrix_parent_inverse = parent.matrix_world.inverted()
    obj.matrix_world = mw


def add_empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(e)
    e.empty_display_type = "ARROWS"
    e.empty_display_size = 0.04
    e.location = loc
    bpy.context.view_layer.update()
    if parent:
        parent_keep(e, parent)
    return e


# -----------------------------------------------------------------------------
# pivots / hierarchy
# -----------------------------------------------------------------------------
outer_pivot = add_empty("CTRL_OuterYaw_Z", (0, 0, 0))
inner_pivot = add_empty("CTRL_InnerRoll_X", (0, 0, 0.22), outer_pivot)
fly_pivot = add_empty("CTRL_FlywheelSpin_Y", (0, 0, 0.22), inner_pivot)

outer_objs, inner_objs, fly_objs = [], [], []


def reg(obj, group):
    if group == "outer":
        outer_objs.append(obj)
    elif group == "inner":
        inner_objs.append(obj)
    elif group == "fly":
        fly_objs.append(obj)
    return obj


# -----------------------------------------------------------------------------
# base + turntable
# -----------------------------------------------------------------------------
base = add_box("Base_480x480x20", (0.48, 0.48, 0.02), (0, 0, 0.01), MAT_DARK, bevel_w=0.004)
# four mounting bolts
for sx in (-1, 1):
    for sy in (-1, 1):
        b = add_cyl(f"BaseBolt_{sx}_{sy}", 0.010, 0.006, (sx * 0.2, sy * 0.2, 0.023), "Z", MAT_STEEL, vertices=24)
        add_torus(f"BaseBoltWasher_{sx}_{sy}", 0.0115, 0.002, (sx * 0.2, sy * 0.2, 0.0215), "Z", MAT_BLACK)

# turntable bearing: outer race static, inner race/flange rotates
bearing_outer = add_cyl("TurntableBearing_Outer", 0.09, 0.02, (0, 0, 0.03), "Z", MAT_STEEL)
add_torus("TurntableBearing_Groove", 0.082, 0.0035, (0, 0, 0.0405), "Z", MAT_BLACK)
# flange rotates with outer frame
flange = add_cyl("TurntableFlange", 0.08, 0.012, (0, 0, 0.046), "Z", MAT_ALU)
reg(flange, "outer")
for k in range(8):
    a = 2 * math.pi * k / 8
    b = add_cyl(f"FlangeBolt_{k}", 0.006, 0.007, (0.068 * math.cos(a), 0.068 * math.sin(a), 0.050), "Z", MAT_DARK, vertices=20)
    reg(b, "outer")

# -----------------------------------------------------------------------------
# outer frame: bottom beam, top beam, two side posts
# -----------------------------------------------------------------------------
reg(add_box("Outer_BottomBeam", (0.44, 0.32, 0.02), (0, 0, 0.062), MAT_FRAME), "outer")
reg(add_box("Outer_TopBeam", (0.44, 0.32, 0.02), (0, 0, 0.39), MAT_FRAME), "outer")
for sx in (-1, 1):
    reg(add_box(f"Outer_Post_{sx}", (0.02, 0.32, 0.348), (sx * 0.21, 0, 0.226), MAT_FRAME), "outer")
    # vertical lightening slot / decorative inset
    reg(add_box(f"Outer_PostInset_{sx}", (0.003, 0.18, 0.26), (sx * 0.2205, 0, 0.226), MAT_ALU, bevel_w=0.001), "outer")
# small corner gusset accents on top beam
for sx in (-1, 1):
    reg(add_box(f"TopCorner_{sx}", (0.026, 0.12, 0.012), (sx * 0.198, 0, 0.378), MAT_CYAN, bevel_w=0.001), "outer")

# -----------------------------------------------------------------------------
# inner frame: side plates, crossbars, ear shafts, drive motor/cap
# -----------------------------------------------------------------------------
for sx in (-1, 1):
    reg(add_box(f"Inner_SidePlate_{sx}", (0.02, 0.19, 0.23), (sx * 0.165, 0, 0.22), MAT_ALU, bevel_w=0.002), "inner")
    # thin orange accent stripe on the outer face
    reg(add_box(f"Inner_SideStripe_{sx}", (0.002, 0.12, 0.018), (sx * 0.1758, 0, 0.12), MAT_ORANGE, bevel_w=0.0006), "inner")
for sy in (-1, 1):
    reg(add_box(f"Inner_Crossbar_{sy}", (0.31, 0.02, 0.08), (0, sy * 0.075, 0.22), MAT_FRAME, bevel_w=0.002), "inner")
    # bearing block / bearing race around flywheel shaft
    reg(add_cyl(f"FlywheelBearing_{sy}", 0.034, 0.016, (0, sy * 0.075, 0.22), "Y", MAT_STEEL, vertices=48), "inner")
    reg(add_torus(f"FlywheelBearingSeal_{sy}", 0.030, 0.004, (0, sy * 0.084, 0.22), "Y", MAT_BLACK), "inner")

# ear shaft (inner gimbal axis, along X)
reg(add_cyl("Inner_EarShaft", 0.02, 0.42, (0, 0, 0.22), "X", MAT_STEEL), "inner")
# left bearing cap (phi90) and right inner drive motor (phi120 x 32)
reg(add_cyl("Inner_LeftCap", 0.045, 0.012, (-0.226, 0, 0.22), "X", MAT_ALU, vertices=48), "inner")
for k in range(4):
    a = math.radians(45 + 90 * k)
    reg(add_cyl(f"Inner_LeftCapBolt_{k}", 0.005, 0.006,
                (-0.2335, 0.032 * math.cos(a), 0.22 + 0.032 * math.sin(a)), "X", MAT_DARK, vertices=16), "inner")
reg(add_cyl("Inner_RightMotor", 0.06, 0.032, (0.236, 0, 0.22), "X", MAT_CYAN, vertices=64), "inner")
reg(add_cyl("Inner_RightMotorCap", 0.050, 0.006, (0.255, 0, 0.22), "X", MAT_DARK, vertices=48), "inner")

# -----------------------------------------------------------------------------
# flywheel: disc with lightening holes, hub, shaft, spin motor, encoder
# -----------------------------------------------------------------------------
wheel = add_cyl("Flywheel_Disc_phi300x40", 0.15, 0.04, (0, 0, 0.22), "Y", MAT_ORANGE, vertices=96, bevel_w=0.0025)
reg(wheel, "fly")
# 6 recessed lightening holes / bolt marks - visible rotation cue
# rim bands
for sy in (-1, 1):
    reg(add_torus(f"Flywheel_RimBand_{sy}", 0.143, 0.0045, (0, sy * 0.017, 0.22), "Y", MAT_ORANGE_DARK), "fly")
# hub + key
reg(add_cyl("Flywheel_Hub", 0.04, 0.056, (0, 0, 0.22), "Y", MAT_STEEL, vertices=64), "fly")
reg(add_box("Flywheel_Key", (0.012, 0.05, 0.008), (0.02, 0, 0.24), MAT_DARK, bevel_w=0.0006), "fly")
# shaft runs through hub; only spinning portion
reg(add_cyl("Flywheel_Shaft", 0.02, 0.275, (0, 0.0075, 0.22), "Y", MAT_STEEL), "fly")
# flywheel spin motor (phi80 x 60) and encoder (phi50 x 20): mounted on inner frame
reg(add_cyl("FlywheelMotor", 0.04, 0.06, (0, 0.06, 0.22), "Y", MAT_CYAN, vertices=64), "inner")
reg(add_cyl("FlywheelMotorEnd", 0.042, 0.008, (0, 0.092, 0.22), "Y", MAT_DARK, vertices=48), "inner")
reg(add_cyl("Encoder", 0.025, 0.02, (0, 0.132, 0.22), "Y", MAT_BLACK, vertices=48), "inner")
for sy, name in ((0.11, "FrontCap"), (-0.11, "RearCap")):
    reg(add_cyl(f"Flywheel_ShaftCap_{name}", 0.045, 0.012, (0, sy, 0.22), "Y", MAT_ALU, vertices=48), "inner")
    for k in range(4):
        a = math.radians(45 + 90 * k)
        reg(add_cyl(f"Flywheel_CapBolt_{name}_{k}", 0.005, 0.006,
                    (0.032 * math.cos(a), sy + (0.007 if sy > 0 else -0.007), 0.22 + 0.032 * math.sin(a)), "Y", MAT_DARK, vertices=16), "inner")

# -----------------------------------------------------------------------------
# parent everything to controls (keep world transforms)
# -----------------------------------------------------------------------------
bpy.context.view_layer.update()
for group, pivot in ((outer_objs, outer_pivot), (inner_objs, inner_pivot), (fly_objs, fly_pivot)):
    for obj in group:
        parent_keep(obj, pivot)

# -----------------------------------------------------------------------------
# animation
# -----------------------------------------------------------------------------
DURATION = 8.0
for f in range(1, scene.frame_end + 2):
    t = (f - 1) / scene.render.fps
    outer_pivot.rotation_euler = (0, 0, math.radians(35) * math.sin(2 * math.pi * t / DURATION))
    inner_pivot.rotation_euler = (math.radians(15) * math.sin(2 * math.pi * t / (DURATION / 2)), 0, 0)
    fly_pivot.rotation_euler = (0, 2 * math.pi * 2.0 * t, 0)
    outer_pivot.keyframe_insert("rotation_euler", frame=f)
    inner_pivot.keyframe_insert("rotation_euler", frame=f)
    fly_pivot.keyframe_insert("rotation_euler", frame=f)

# -----------------------------------------------------------------------------
# studio: floor, backdrop, lights, camera
# -----------------------------------------------------------------------------
bpy.ops.mesh.primitive_plane_add(size=8, location=(0, 0, -0.001))
floor = bpy.context.object
floor.name = "Studio_Floor"
floor_mat = make_mat("Studio_FloorMat", (0.010, 0.014, 0.022), metallic=0.10, roughness=0.44)
assign(floor, floor_mat)

world = bpy.data.worlds.new("Studio_World") if not bpy.data.worlds else bpy.data.worlds[0]
scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.006, 0.010, 0.020, 1.0)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.22

def add_area(name, loc, energy, size, color):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    data.color = color
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    direction = Vector((0, 0, 0.18)) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj

add_area("Key_Light", (1.05, -1.25, 1.55), 150, 1.0, (1.0, 0.92, 0.82))
add_area("Fill_Light", (-1.35, -0.70, 0.95), 65, 1.4, (0.70, 0.82, 1.0))
add_area("Rim_Light", (0.35, 1.35, 1.25), 240, 0.9, (0.80, 0.90, 1.0))
add_area("Low_Fill", (-0.2, -1.5, 0.25), 22, 1.1, (1.0, 0.55, 0.30))

cam_data = bpy.data.cameras.new("Camera")
cam = bpy.data.objects.new("Camera", cam_data)
bpy.context.collection.objects.link(cam)
scene.camera = cam
cam.location = (0.55, -1.62, 0.80)
target = Vector((0, 0, 0.190))
cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
cam_data.lens = 54
cam_data.sensor_width = 36
cam_data.dof.use_dof = False

# -----------------------------------------------------------------------------
# save + export
# -----------------------------------------------------------------------------
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "CMG_dual_frame_demo.blend"))
print("SAVED", os.path.join(ROOT, "CMG_dual_frame_demo.blend"))

if DO_GLB:
    bpy.ops.export_scene.gltf(filepath=os.path.join(ROOT, "CMG_dual_frame_demo.glb"),
                              export_format="GLB", export_animations=True,
                              export_frame_range=True, export_apply=True,
                              export_cameras=False, export_lights=False)
    print("GLB", os.path.join(ROOT, "CMG_dual_frame_demo.glb"))

# still frames
still_frames = [(1, "CMG_pose_01_neutral"), (61, "CMG_pose_02_yaw_inner"),
                (157, "CMG_pose_03_opposite")]
for frame, name in still_frames:
    scene.frame_set(frame)
    scene.render.filepath = os.path.join(RENDERS, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("STILL", scene.render.filepath)

# optional video
if DO_VIDEO:
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.eevee.taa_render_samples = 32
    scene.render.image_settings.media_type = "VIDEO"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
    scene.render.filepath = os.path.join(RENDERS, "CMG_dual_frame_demo.mp4")
    bpy.ops.render.render(animation=True)
    print("VIDEO", scene.render.filepath)
