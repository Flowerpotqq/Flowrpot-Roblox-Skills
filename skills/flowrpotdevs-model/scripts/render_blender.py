"""Renders the check views of a posed model. Run by flowrpot_model.py render:

    blender --background --factory-startup --python render_blender.py -- scene.json OUT_DIR

scene.json holds each pose's parts as world-space triangles in Roblox axes (+Y up, +Z forward)
and the views to render (az, el, and optional lens, zoom, fill, floor, ortho + target, center + radius). Every triangle is flat shaded, as in Roblox (studs keep crisp sides).
Writes OUT_DIR/<view>.png and prints RENDER_OK.
"""
import json
import math
import sys

import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
scene_path, out = args[0], args[1]
S = json.loads(open(scene_path, encoding="utf8").read())
SIZE = int(S.get("size", 900))


def to_b(x, y, z):  # Roblox (x, y, z) -> Blender (x, -z, y): Blender -Y is the model's front
    return (x, -z, y)


def lin(h):
    h = h.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        out.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return out


for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
scene = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        pass
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.film_transparent = False
try:
    scene.view_settings.view_transform = "Standard"
except TypeError:
    pass
world = bpy.data.worlds.new("w")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.62, 0.66, 0.76, 1)
bg.inputs["Strength"].default_value = 0.9
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.2
sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(35))
scene.collection.objects.link(sun)
fl = bpy.data.meshes.new("floor")
fl.from_pydata([(-200, -200, 0), (200, -200, 0), (200, 200, 0), (-200, 200, 0)], [], [(0, 1, 2, 3)])
floor = bpy.data.objects.new("floor", fl)
fm = bpy.data.materials.new("floor")
fm.use_nodes = True
fm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.42, 0.45, 0.52, 1)
fm.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.95  # no sun glare on the floor
floor.data.materials.append(fm)
scene.collection.objects.link(floor)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
scene.camera = cam
cam.data.lens = 50
cam.data.clip_end = 2000

mats = {}


def material(p):
    key = (p["hex"], p["material"], round(p["emission"], 3), round(p["roughness"], 2), round(p["metalness"], 2), round(p["opacity"], 2))
    if key in mats:
        return mats[key]
    m = bpy.data.materials.new(f"m{len(mats)}")
    m.use_nodes = True
    n = m.node_tree.nodes["Principled BSDF"]
    c = lin(p["hex"]) + [1]
    n.inputs["Base Color"].default_value = c
    n.inputs["Roughness"].default_value = float(p["roughness"])
    n.inputs["Metallic"].default_value = float(p["metalness"])
    glow = 1.6 if p["material"] == "Neon" else 0.0
    glow = max(glow, 2.0 * float(p["emission"]))
    if glow:
        n.inputs["Emission Color"].default_value = c
        n.inputs["Emission Strength"].default_value = glow
    if p["opacity"] < 0.99:
        n.inputs["Alpha"].default_value = float(p["opacity"])
        for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    mats[key] = m
    return m


def build(parts):
    objs, pts = [], []
    for p in parts:
        v = p["v"]
        verts = [to_b(v[i], v[i + 1], v[i + 2]) for i in range(0, len(v), 3)]
        f = p["f"]
        faces = [(f[i], f[i + 1], f[i + 2]) for i in range(0, len(f), 3)]
        me = bpy.data.meshes.new(p["id"])
        me.from_pydata(verts, [], faces)
        me.update()
        for poly in me.polygons:
            poly.use_smooth = False
        ob = bpy.data.objects.new(p["id"], me)
        ob.data.materials.append(material(p))
        scene.collection.objects.link(ob)
        objs.append(ob)
        pts += verts
    return objs, pts


def look(target, distance, az, el):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))  # Roblox +Z front = Blender -Y
    cam.location = Vector(target) + d * distance
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "SUN"))
fill.data.energy = 0.0
fill.rotation_euler = (math.radians(60), math.radians(-15), math.radians(-140))
scene.collection.objects.link(fill)
for pose, parts in S["poses"].items():
    objs, pts = build(parts)
    P = [Vector(p) for p in pts]
    lo = Vector((min(p.x for p in P), min(p.y for p in P), min(p.z for p in P)))
    hi = Vector((max(p.x for p in P), max(p.y for p in P), max(p.z for p in P)))
    centre = (lo + hi) / 2
    radius = max((p - centre).length for p in P)
    for v in S["views"]:
        if v["pose"] != pose:
            continue
        cam.data.type = "ORTHO" if "ortho" in v else "PERSP"
        cam.data.lens = float(v.get("lens", 50))
        fill.data.energy = 1.2 if v.get("fill") else 0.0
        floor.hide_render = not v.get("floor", True)
        if "ortho" in v:  # exploded diagram: a fixed target and scale so labels can be placed
            cam.data.ortho_scale = float(v["ortho"])
            look(Vector(to_b(*v["target"])), 400.0, v["az"], v["el"])
        elif "center" in v:
            c = Vector(to_b(*v["center"]))
            look(c, v["radius"] / math.sin(math.atan(18.0 / cam.data.lens)), v["az"], v["el"])
        else:
            look(centre, radius / math.sin(math.atan(18.0 / cam.data.lens)) * 1.02 / float(v.get("zoom", 1.0)), v["az"], v["el"])
        scene.render.filepath = f"{out}/{v['name']}.png"
        bpy.ops.render.render(write_still=True)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
print("RENDER_OK", len(S["views"]))
