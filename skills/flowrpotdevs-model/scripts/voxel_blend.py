"""Builds the Blender scene for a voxel model (voxel.py): an armature, one mesh per bone, renders.

    blender --background --factory-startup --python voxel_blend.py -- OUT_DIR [--no-render] [--views=a,b]

Reads OUT_DIR/voxels.npz. Animation-ready by construction:
- one armature "<Name> rig" with a bone per joint in rig.json (plus Root), each bone's head on its
  joint pivot and its Y axis along the joint axis, parented as the joints are;
- one mesh per bone, every vertex weighted 1.0 to that bone (vertex group = bone name) through an
  Armature modifier, so turning a bone about its local Y turns its part of the model;
- the reveal keyframed on the pose bones as the action "reveal", and the idle sway as the action
  "idle" (kept with a fake user).
Colour is a face-corner colour attribute "col" and glow a face attribute "glow" that drives
emission; bloom runs in the compositor. The camera and lights are framed from the model's size.
Saves OUT_DIR/<Name>-voxel.blend and renders OUT_DIR/renders/<view>.png.
Views: hero_open, hero_rest, side_open, back_open, and face, face_closed when the model has eyes.
"""
import json
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
OUT = Path(args[0]).resolve()
RENDER = "--no-render" not in args
ONLY = next((a.split("=", 1)[1].split(",") for a in args if a.startswith("--views=")), None)
D = np.load(OUT / "voxels.npz", allow_pickle=False)
v = float(D["vox"])
lo = D["lo"]
groups = [str(g) for g in D["groups"]]
joints = json.loads(str(D["joints"]))
meta = json.loads(str(D["meta"]))
NAME = meta["name"]
BONES = meta["bones"]                              # parents first
BONE_OF = {b["group"]: b["name"] for b in BONES}
FPS = 30

QUAD = {0: [(1, 0, 0), (1, 1, 0), (1, 1, 1), (1, 0, 1)], 1: [(0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)],
        2: [(0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)], 3: [(0, 0, 0), (1, 0, 0), (1, 0, 1), (0, 0, 1)],
        4: [(0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)], 5: [(0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)]}


def rb(p):  # Roblox (x, y, z) -> Blender (x, -z, y)
    p = np.asarray(p, float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], -1)


def lin(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


# framing: the reference scene was tuned on a model 26.3 studs across and 16 tall
blo, bhi = np.asarray(meta["bounds"][0]), np.asarray(meta["bounds"][1])
EXT = float((bhi - blo).max())
H = float(bhi[1] - blo[1])
k = EXT / 26.3
cen = (blo + bhi) / 2
AIM = (float(cen[0]), float(-cen[2]), float(blo[1] + 0.47 * H))

for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
scene.render.fps = FPS

# ---------------------------------------------------------------- material
mat = bpy.data.materials.new("VoxelPaint")
mat.use_nodes = True
nt = mat.node_tree
for nd in list(nt.nodes):
    nt.nodes.remove(nd)
o_n = nt.nodes.new("ShaderNodeOutputMaterial")
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
ca = nt.nodes.new("ShaderNodeAttribute")
ca.attribute_name = "col"
ga = nt.nodes.new("ShaderNodeAttribute")
ga.attribute_name = "glow"
mul = nt.nodes.new("ShaderNodeMath")
mul.operation = "MULTIPLY"
mul.inputs[1].default_value = 6.0
nt.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(ca.outputs["Color"], bsdf.inputs["Emission Color"])
nt.links.new(ga.outputs["Fac"], mul.inputs[0])
nt.links.new(mul.outputs[0], bsdf.inputs["Emission Strength"])
bsdf.inputs["Roughness"].default_value = 0.62
bsdf.inputs["Specular IOR Level"].default_value = 0.35
nt.links.new(bsdf.outputs["BSDF"], o_n.inputs["Surface"])

# ---------------------------------------------------------------- armature: one bone per joint
arm_d = bpy.data.armatures.new(f"{NAME} rig")
arm = bpy.data.objects.new(f"{NAME} rig", arm_d)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
BL = 0.12 * EXT
for b in BONES:
    eb = arm_d.edit_bones.new(b["name"])
    head = rb(b["pivot"])
    ax = rb(b["axis"])
    ax = ax / (np.linalg.norm(ax) or 1.0)
    eb.head = tuple(head)
    eb.tail = tuple(head + ax * BL)             # the bone's Y axis is the joint axis
    if b["parent"]:
        eb.parent = arm_d.edit_bones[b["parent"]]
        eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
arm_d.display_type = "STICK"
arm.show_in_front = True
arm["voxel_rig"] = True
arm["voxel_ext"] = EXT
arm["voxel_height"] = H
arm["voxel_aim"] = AIM
arm["rig_note"] = "Turn a bone about its local Y (rotation_mode AXIS_ANGLE, axis 0,1,0) to turn its joint; see rig.json"
for b in BONES:
    pb = arm.pose.bones[b["name"]]
    pb.rotation_mode = "AXIS_ANGLE"
    pb["role"] = b["role"]
    pb["side"] = b["side"]

# ---------------------------------------------------------------- meshes, one per bone
cells, dirs, cols, glow, grp = D["cells"], D["dirs"], D["colors"], D["glow"], D["group"]
for g in ["root"] + [g for g in groups if g != "root"]:
    if g not in groups:
        continue
    m = grp == groups.index(g)
    if not m.any():
        continue
    C, Dd = cells[m], dirs[m]
    corners = np.zeros((len(C), 4, 3))
    for d in range(6):
        kk = Dd == d
        corners[kk] = C[kk][:, None, :] + np.asarray(QUAD[d], float)[None]
    verts = rb(lo + corners * v).reshape(-1, 3)    # as built, world space
    me = bpy.data.meshes.new(f"{NAME}_{g}")
    nf = len(C)
    me.vertices.add(nf * 4)
    me.vertices.foreach_set("co", verts.astype(np.float32).ravel())
    me.loops.add(nf * 4)
    me.loops.foreach_set("vertex_index", np.arange(nf * 4, dtype=np.int32))
    me.polygons.add(nf)
    me.polygons.foreach_set("loop_start", np.arange(0, nf * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    bm = bmesh.new()                               # one surface per bone
    bm.from_mesh(me)
    bm.to_mesh(me)
    bm.free()
    ca_attr = me.color_attributes.new("col", "BYTE_COLOR", "CORNER")
    rgba = np.concatenate([lin(cols[m]), np.ones((nf, 1))], 1)
    ca_attr.data.foreach_set("color", np.repeat(rgba, 4, axis=0).astype(np.float32).ravel())
    ga_attr = me.attributes.new("glow", "FLOAT", "FACE")
    ga_attr.data.foreach_set("value", glow[m].astype(np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new(meta["groupNames"].get(g, g), me)
    scene.collection.objects.link(ob)
    ob.parent = arm
    bone = BONE_OF[g]
    vg = ob.vertex_groups.new(name=bone)
    vg.add(list(range(len(me.vertices))), 1.0, "REPLACE")
    mod = ob.modifiers.new("Rig", "ARMATURE")
    mod.object = arm
    ob["voxel_group"] = g
    ob["voxel_bone"] = bone


# ---------------------------------------------------------------- reveal and idle as bone actions
def set_angle(bone, deg):
    arm.pose.bones[bone].rotation_axis_angle = (math.radians(deg), 0.0, 1.0, 0.0)


def key(bone, frame):
    arm.pose.bones[bone].keyframe_insert("rotation_axis_angle", frame=frame)


end = 0
t_open, t_close = 0.0, None
for g, j in joints.items():
    bone = BONE_OF.get(g)
    if bone is None:
        continue
    a0, a1 = j.get("restDegrees", 0.0), j.get("catchDegrees", 0.0)
    s, e, h, r = (j.get(x, 0.0) for x in ("startSeconds", "durationSeconds", "holdSeconds", "returnSeconds"))
    for t, ang in [(0.0, a0), (s, a0), (s + e, a1), (s + e + h, a1), (s + e + h + r, a0), (s + e + h + r + 0.8, a0)]:
        set_angle(bone, ang)
        key(bone, 1 + round(t * FPS))
    end = max(end, 1 + round((s + e + h + r + 0.8) * FPS))
    if a0 != a1:                                    # joints that move in the reveal set the hold window
        t_open = max(t_open, s + e)
        t_close = s + e + h if t_close is None else min(t_close, s + e + h)
scene.frame_start, scene.frame_end = 1, max(end, 2)
t_hold = t_open if t_close is None or t_close < t_open else (t_open + t_close) / 2
HOLD = 1 + round(t_hold * FPS)                     # every moving joint open
reveal = arm.animation_data.action if arm.animation_data else None
if reveal is not None:
    reveal.name = "reveal"
    reveal.use_fake_user = True
    try:                                            # the idle sway as a second action, for the animation tool to see
        idle = bpy.data.actions.new("idle")
        idle.use_fake_user = True
        arm.animation_data.action = idle
        sway = {g: j for g, j in joints.items() if j.get("idleDegrees") and j.get("idlePeriodSeconds") and g in BONE_OF}
        cyc = max([j["idlePeriodSeconds"] for j in sway.values()] or [0])
        if cyc:
            n = 24
            for i in range(n + 1):
                t = cyc * i / n
                for g, j in sway.items():
                    set_angle(BONE_OF[g], j.get("restDegrees", 0.0) + j["idleDegrees"] * math.sin(
                        2 * math.pi * t / j["idlePeriodSeconds"] + math.radians(j.get("idlePhaseDegrees", 0.0))))
                    key(BONE_OF[g], 1 + round(t * FPS))
        print("IDLE", "keyed" if cyc else "none", len(sway), "bones")
    except Exception as ex:
        print("IDLE skipped:", ex)
    arm.animation_data.action = reveal

# ---------------------------------------------------------------- stage
world = bpy.data.worlds.new("Stage")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.36, 0.34, 0.48, 1)
bg.inputs["Strength"].default_value = 1.0

floor_me = bpy.data.meshes.new("Floor")
S_ = 60 * max(k, 0.3)
floor_me.from_pydata([(-S_, -S_, 0), (S_, -S_, 0), (S_, S_, 0), (-S_, S_, 0)], [], [(0, 1, 2, 3)])
floor = bpy.data.objects.new("Floor", floor_me)
floor.location.z = float(blo[1])
scene.collection.objects.link(floor)
fm = bpy.data.materials.new("Floor")
fm.use_nodes = True
fb = fm.node_tree.nodes["Principled BSDF"]
fb.inputs["Base Color"].default_value = (0.20, 0.19, 0.27, 1)
fb.inputs["Roughness"].default_value = 0.85
floor_me.materials.append(fm)


def light(name, kind, loc, rot, energy, color, size=None):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy
    ld.color = color
    if size is not None and hasattr(ld, "size"):
        ld.size = size
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = [math.radians(x) for x in rot]
    scene.collection.objects.link(ob)
    return ob


light("Key", "SUN", (0, 0, 30 * k), (46, 0, 30), 4.6, (1.0, 0.96, 0.93))
light("Fill", "AREA", (-20 * k, -18 * k, 10 * k), (70, 0, -48), 2600 * k * k, (0.65, 0.7, 1.0), size=14 * k)
light("Rim", "AREA", (8 * k, 26 * k, 16 * k), (-62, 0, 160), 4200 * k * k, (0.72, 0.45, 1.0), size=10 * k)

target = bpy.data.objects.new("Aim", None)
target.location = AIM
scene.collection.objects.link(target)
cam_d = bpy.data.cameras.new("Camera")
cam_d.lens = 50
cam_d.clip_end = max(1000.0, 20 * EXT)
cam = bpy.data.objects.new("Camera", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
tc = cam.constraints.new("TRACK_TO")
tc.target = target
tc.track_axis = "TRACK_NEGATIVE_Z"
tc.up_axis = "UP_Y"


def place(az, el, dist, aim=AIM):
    target.location = aim
    a, e = math.radians(az), math.radians(el)
    cam.location = (aim[0] + dist * math.sin(a) * math.cos(e), aim[1] - dist * math.cos(a) * math.cos(e), aim[2] + dist * math.sin(e))


for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        pass
try:
    scene.view_settings.view_transform = "Standard"
except TypeError:
    pass
scene.render.resolution_x, scene.render.resolution_y = 1400, 1100
try:
    scene.eevee.taa_render_samples = 48
except AttributeError:
    pass

# bloom through the compositor (the API differs between Blender versions)
bloom = "none"
try:
    tree = bpy.data.node_groups.new("Bloom", "CompositorNodeTree")
    scene.compositing_node_group = tree
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = tree.nodes.new("CompositorNodeRLayers")
    gl = tree.nodes.new("CompositorNodeGlare")
    out_n = tree.nodes.new("NodeGroupOutput")
    for prop, val in (("glare_type", "BLOOM"), ("quality", "HIGH")):
        try:
            setattr(gl, prop, val)
        except Exception:
            pass
    for sock, val in (("Type", "Bloom"), ("Threshold", 1.0), ("Strength", 0.6), ("Size", 0.55)):
        try:
            gl.inputs[sock].default_value = val
        except Exception:
            pass
    tree.links.new(rl.outputs["Image"], gl.inputs["Image"])
    tree.links.new(gl.outputs["Image"], out_n.inputs[0])
    bloom = "node group"
except Exception as ex1:
    try:
        scene.use_nodes = True
        t = scene.node_tree
        rl = t.nodes.get("Render Layers") or t.nodes.new("CompositorNodeRLayers")
        comp = t.nodes.get("Composite") or t.nodes.new("CompositorNodeComposite")
        gl = t.nodes.new("CompositorNodeGlare")
        gl.glare_type = "BLOOM" if "BLOOM" in [i.identifier for i in gl.bl_rna.properties["glare_type"].enum_items] else "FOG_GLOW"
        gl.threshold = 1.0
        t.links.new(rl.outputs["Image"], gl.inputs["Image"])
        t.links.new(gl.outputs["Image"], comp.inputs["Image"])
        bloom = "scene tree"
    except Exception as ex2:
        bloom = f"failed: {ex1} / {ex2}"
print("BLOOM", bloom)

# ---------------------------------------------------------------- viewport: Material Preview
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"

# ---------------------------------------------------------------- renders
views = [("hero_open", HOLD, 35, 14, 1.75 * EXT, AIM),
         ("hero_rest", 1, 35, 14, 1.52 * EXT, AIM),
         ("side_open", HOLD, 90, 6, 1.67 * EXT, AIM),
         ("back_open", HOLD, 200, 22, 1.75 * EXT, AIM)]
if meta.get("eyeCentre"):
    ec = np.asarray(meta["eyeCentre"], float)      # aim a little below and behind the eyes
    FA = (float(ec[0]), float(-(ec[2] - 0.07 * H)), float(ec[1] - 0.08 * H))
    views += [("face", HOLD, 20, 8, 0.88 * H, FA), ("face_closed", 1, 20, 8, 0.88 * H, FA)]
if ONLY:
    views = [vw for vw in views if vw[0] in ONLY]
arm.hide_render = True
if RENDER:
    rdir = OUT / "renders"
    rdir.mkdir(exist_ok=True)
    for name, frame, az, el, dist, aim in views:
        scene.frame_set(frame)
        place(az, el, dist, aim)
        scene.render.filepath = str(rdir / f"{name}.png")
        bpy.ops.render.render(write_still=True)
        print("RENDERED", name)

scene.frame_set(HOLD)
place(35, 14, 1.75 * EXT)
blend = OUT / f"{NAME}-voxel.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
print("BONES", ", ".join(b["name"] for b in BONES))
print("SAVED", blend)
