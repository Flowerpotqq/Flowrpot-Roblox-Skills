"""Puts two voxel builds side by side in one .blend, for the person to open and compare.

    blender --background --python voxel_compare.py -- BASE.blend OTHER.blend OUT.blend ["LABEL A"] ["LABEL B"]

BASE is opened. OTHER's rig and meshes (the objects voxel_blend.py tagged "voxel_rig" and
"voxel_group") are appended and moved to the right, with their actions. Each model gets a label on
the floor, and an orthographic camera frames both: a perspective camera made the nearer model look
bigger. Press Space in Blender to play the reveal.
"""
import math
import re
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
base, other, out = argv[:3]
label_a = argv[3] if len(argv) > 3 else "A"
label_b = argv[4] if len(argv) > 4 else "B"
bpy.ops.wm.open_mainfile(filepath=base)
scene = bpy.context.scene


def tagged(objs):
    return [ob for ob in objs if ob is not None and ("voxel_group" in ob or "voxel_rig" in ob)]


rig_a = next(ob for ob in scene.objects if "voxel_rig" in ob)
EXT, H = float(rig_a["voxel_ext"]), float(rig_a["voxel_height"])
aim0 = tuple(rig_a["voxel_aim"])
for ob in tagged(scene.objects):
    ob.name = ob.name + " (A)"

with bpy.data.libraries.load(other, link=False) as (src, dst):
    dst.objects = list(src.objects)
new = []
for ob in dst.objects:
    if ob is None:
        continue
    if "voxel_group" in ob or "voxel_rig" in ob:
        scene.collection.objects.link(ob)
        ob.name = re.sub(r"\.\d{3}$", "", ob.name) + " (B)"   # drop Blender's .001, keep bone names like Wing.L
        new.append(ob)
    else:
        bpy.data.objects.remove(ob, do_unlink=True)
rig_b = next(ob for ob in new if "voxel_rig" in ob)

A = math.radians(28)
OFFSET = 1.14 * EXT
BX, BY = OFFSET * math.cos(A), OFFSET * math.sin(A)
rig_b.location.x += BX
rig_b.location.y += BY


def label(text, x, y=0.0):
    cu = bpy.data.curves.new(text, "FONT")
    cu.body = text
    cu.size = 0.084 * EXT
    cu.align_x = "CENTER"
    ob = bpy.data.objects.new("Label " + text, cu)
    z = (scene.objects["Floor"].location.z + 0.02) if "Floor" in scene.objects else 0.02
    ob.location = (x + 0.5 * EXT * math.sin(A), y - 0.5 * EXT * math.cos(A), z)
    ob.rotation_euler = (0, 0, A)
    m = bpy.data.materials.new("Label")
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.95, 0.93, 1.0, 1)
    cu.materials.append(m)
    scene.collection.objects.link(ob)


label(label_a, aim0[0])
label(label_b, aim0[0] + BX, BY)

aim = bpy.data.objects["Aim"]
aim.location = (aim0[0] + BX / 2, aim0[1] - 0.01 * EXT + BY / 2, aim0[2] - 0.09 * H)
cam = bpy.data.objects["Camera"]
e, dist = math.radians(16), 3.65 * EXT
cam.data.type = "ORTHO"
cam.data.ortho_scale = 2.2 * EXT
cam.location = (aim.location.x + dist * math.sin(A) * math.cos(e), aim.location.y - dist * math.cos(A) * math.cos(e),
                aim.location.z + dist * math.sin(e))
scene.render.resolution_x, scene.render.resolution_y = 1800, 1000
for scr in bpy.data.screens:
    for area in scr.areas:
        if area.type == "VIEW_3D":
            for sp in area.spaces:
                if sp.type == "VIEW_3D":
                    sp.shading.type = "MATERIAL"
                    try:
                        sp.region_3d.view_perspective = "CAMERA"
                    except Exception:
                        pass
bpy.ops.wm.save_as_mainfile(filepath=out)
print("SAVED", out)
