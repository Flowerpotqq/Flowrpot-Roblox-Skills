"""Blender (headless): key a make_action.py result onto a COPY of a model's .blend and save the copy beside the proof.

    blender -b <copy>.blend -P blender_action.py -- <proof dir> <out.blend> [clip name]

Reads <proof dir>/action.json (tracks in absolute degrees, markers) and body_track.json (the code-moved root). Never saves over
the file it opened (give it a copy; the out path must differ). Every pose bone turns about its local Y, as the bone axes of
rig.json are baked (the convention of a voxel build's armature, references/blender.md); with no armature in the file the objects named like the bones
are keyed the same way (their origin must be the joint; untested). Linear interpolation, 30 fps, frame = 1 + round(t * 30).
The root is keyed from body_track.json (rise, fwd, pitch, roll, yaw about the pivot); Roblox (x, y, z) is Blender (x, -z, y).
Writes timeline markers and pose markers for the action's markers.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
proof, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
if out == os.path.abspath(bpy.data.filepath):
    raise SystemExit("refusing to save over the file that was opened: give blender a COPY")
act = json.load(open(os.path.join(proof, "action.json"), encoding="utf8"))
name = argv[2] if len(argv) > 2 else next(iter(act["clips"]))
clip = act["clips"][name]
body = json.load(open(os.path.join(proof, "body_track.json"), encoding="utf8"))
sc = bpy.context.scene
sc.render.fps = 30
F = lambda t: 1 + int(round(t * 30))
C = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))


def rot(axis, d):
    return Matrix.Rotation(math.radians(d), 4, axis)


arm = next((o for o in sc.objects if o.type == "ARMATURE"), None)
targets = {}
if arm:
    targets = {pb.name: pb for pb in arm.pose.bones}
    if arm.animation_data:
        arm.animation_data.action = None
else:
    targets = {o.name: o for o in sc.objects}
for n, t in targets.items():                           # a copy may carry a leftover pose: every bone starts at its rest angle
    t.rotation_mode = "AXIS_ANGLE"
    t.rotation_axis_angle = (math.radians(clip.get("rest", {}).get(n, 0.0)), 0.0, 1.0, 0.0)
keyed, missing = 0, []
for bone, keys in clip["tracks"].items():
    t = targets.get(bone)
    if t is None:
        missing.append(bone)
        continue
    t.rotation_mode = "AXIS_ANGLE"
    for time, deg in keys:
        t.rotation_axis_angle = (math.radians(deg), 0.0, 1.0, 0.0)
        t.keyframe_insert("rotation_axis_angle", frame=F(time))
    keyed += 1
root = arm or next((o for o in sc.objects if o.parent is None), None)
if root is not None and body["frames"]:
    REST = root.matrix_world.copy()
    piv = Vector(body["pivot"])
    root.rotation_mode = "QUATERNION"
    for f in body["frames"]:
        Rm = (rot("Y", f["yaw"]) @ rot("X", -f["pitch"]) @ rot("Z", f["roll"]))
        M = Rm.copy()
        M.translation = piv - Rm.to_3x3() @ piv + Vector((0.0, f["rise"], f["fwd"]))
        root.matrix_world = C @ M @ C.transposed() @ REST
        root.keyframe_insert("location", frame=F(f["t"]))
        root.keyframe_insert("rotation_quaternion", frame=F(f["t"]))
a = (root.animation_data.action if root is not None and root.animation_data else None) or \
    (arm.animation_data.action if arm and arm.animation_data else None)
for m in clip["markers"]:
    sc.timeline_markers.new(m["name"], frame=F(m["t"]))
if a is not None:
    a.name = name
    for m in clip["markers"]:
        pm = a.pose_markers.new(m["name"])
        pm.frame = F(m["t"])
sc.frame_start, sc.frame_end = 1, F(clip["seconds"])
for fc in (a.fcurves if hasattr(a, "fcurves") else [f for l in a.layers for st in l.strips for cb in st.channelbags for f in cb.fcurves]) if a else []:
    for kp in fc.keyframe_points:                      # Blender 5 layered actions keep their curves in channelbags
        kp.interpolation = "LINEAR"
bpy.ops.wm.save_as_mainfile(filepath=out, copy=True)
print("BLENDER_ACTION keyed", keyed, "bones; not in the file:", missing, "; markers", len(clip["markers"]), "; saved", out)
