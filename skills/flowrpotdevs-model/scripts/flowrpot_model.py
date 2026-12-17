"""flowrpot_model: molded-stud models, from a part spec to renders and a Roblox place.

    python flowrpot_model.py stud   MODEL.json --out OUT     re-stud: strip old studs, studs all over, dust
    python flowrpot_model.py check  OUT/model.json           clip check over every pose (exit 1 on contacts)
    python flowrpot_model.py render OUT/model.json           Blender sheet + phone-size checks (OUT/renders)
    python flowrpot_model.py roblox OUT/model.json           Rojo project + .rbxl viewer place (OUT/roblox)
    python flowrpot_model.py all    MODEL.json --out OUT     the four in order

Before a build (references first):
    python flowrpot_model.py palette REF.png [REF2.jpg ...]   dominant colours of the references
    python flowrpot_model.py grid REF.png --height H          stud grid over a reference, to read sizes
    python flowrpot_model.py plan PLAN.json --out OUT         blockout + plan.md + hero + exploded + board
    python flowrpot_model.py explode MODEL.json               exploded diagram of any part spec

The voxel detail look (high-resolution voxel art, painted cube by cube; needs scipy):
    python flowrpot_model.py voxel MODEL.json --out OUT       voxels + Blender scene + renders
    python flowrpot_model.py voxel MODEL.json --out OUT --ab  A (no studs) and B (voxel studs) side by side

plan, stud and voxel also write rig.json: the model's bones for animation (references/rig.md).

Options for stud/all: --pitch P (default: height / 34, kept in 0.2..0.5), --fine (half-size studs
on facets too small for a full one; off by default), --smooth-rims (thin plates keep their edge
faces smooth; off by default), --step S (motion sweep step, 0.01 s), --keep-studs (do not strip first),
--no-studs (smooth finish), --no-dust, --name NAME. Tools (Blender, rojo, stylua) come from --blender/--rojo, the env vars
BLENDER/ROJO/STYLUA, LOCAL.md beside this skill (copy LOCAL.template.md), then PATH.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SKILL = HERE.parent
sys.path.insert(0, str(HERE))
import studkit as sk  # noqa: E402


# --------------------------------------------------------------------------- tools


def local_paths() -> dict:
    out = {}
    f = SKILL / "LOCAL.md"
    if f.exists():
        for line in f.read_text(encoding="utf8").splitlines():
            m = re.match(r"^\s*[-*]?\s*(blender|rojo|stylua)\s*:\s*(.+?)\s*$", line, re.I)
            if m and m.group(2) and not m.group(2).startswith("<"):
                out[m.group(1).lower()] = m.group(2).strip("`\"' ")
    return out


def find_tool(name: str, given: str | None) -> str | None:
    for c in (given, os.environ.get(name.upper()), local_paths().get(name), shutil.which(name)):
        if c and Path(c).exists():
            return str(c)
    if name == "blender":
        roots = [Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Blender Foundation", Path("/Applications"),
                 Path("/usr/bin"), Path("/snap/bin")]
        for r in roots:
            if r.exists():
                hits = sorted(r.glob("Blender*/blender.exe")) + sorted(r.glob("Blender.app/Contents/MacOS/Blender"))
                if hits:
                    return str(hits[-1])
    return None


# --------------------------------------------------------------------------- stud


def cmd_stud(a) -> Path:
    t0 = time.time()
    spec = sk.load(a.model)
    stripped = {"bakedStudsRemoved": 0, "studPartsRemoved": 0} if a.keep_studs else sk.strip_studs(spec)
    rig = sk.Rig(spec)
    lo, hi = rig.bounds(rig.posed({}))
    height = float(hi[1] - lo[1])
    st = sk.Style.for_height(height, a.pitch, fine=a.fine, smooth_rims=a.smooth_rims)
    name = a.name or spec.get("species") or Path(a.model).parent.name
    print(f"{name}: {len(spec['parts'])} parts, {len(rig.joints)} joints, {height:.2f} studs tall; "
          f"removed {stripped['bakedStudsRemoved']} old studs and {stripped['studPartsRemoved']} stud parts")
    if a.no_studs:
        report = {"count": 0, "perPart": {}}
    else:
        print(f"stud module: pitch {st.pitch}, width {st.width:.3f}, relief {st.relief:.3f}")
        report = sk.add_studs(spec, st, sweep_step=a.step)
    if a.no_dust:
        spec.pop("dust", None)
    else:
        spec["dust"] = sk.dust_block(spec)
        d = spec["dust"]
        print(f"dust: {len(d['emitters'])} emitters, {d['totalRatePerSecond']}/s, burst {d['burstCount']} at "
              f"{d['burstAtSeconds']} s, head clear by {d['headClearStuds']} studs")
        if d["headClearStuds"] < 0:
            print("WARNING: dust can rise past the top of the head; lower dust_block's speed or lift")
    spec["species"] = spec.get("species") or name
    spec["flowrpotModel"] = {"name": name, "heightStuds": round(height, 3), "style": {} if a.no_studs else sk.style_dict(st),
                             "finish": "smooth" if a.no_studs else "studded",
                             "stripped": stripped, "seconds": round(time.time() - t0, 1)}
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    sk.save(spec, out / "model.json")
    rep = {"name": name, "heightStuds": round(height, 3), "stripped": stripped,
           **{k: v for k, v in report.items() if k not in ("perPart",)},
           "partsWithoutStuds": [f"{p['id']} {p['name']}" for p in spec["parts"] if p["id"] not in report["perPart"]],
           "triangles": spec["triangleCount"]}
    (out / "stud_report.json").write_text(json.dumps(rep, indent=1), encoding="utf8")
    man = sk.write_rig(spec, out / "rig.json")
    print("rig.json: " + man["summary"])
    print(f"wrote {out / 'model.json'} ({spec['triangleCount']} triangles) in {time.time() - t0:.0f} s")
    return out / "model.json"


# --------------------------------------------------------------------------- check


def cmd_check(a) -> int:
    spec = sk.load(a.model)
    t0 = time.time()
    rows = sk.contact_report(spec, step=a.step)
    out = Path(a.model).parent / "clip_report.json"
    out.write_text(json.dumps([{"a": r[0], "b": r[1], "extraDepthStuds": r[2], "pose": r[3]} for r in rows], indent=1),
                   encoding="utf8")
    for r in rows[:30]:
        print(f"  CONTACT {r[0]} | {r[1]}: {r[2]} studs deeper than in the open pose, at {r[3]}")
    print(("PASS" if not rows else "FAIL") + f": clip check in {time.time() - t0:.0f} s, report {out}")
    return 0 if not rows else 1


# --------------------------------------------------------------------------- render


EYE_WORDS = ("eye", "lens", "pupil", "socket", "iris", "optic")


def pose_scene(spec, rig, angles):
    mats = rig.posed(angles)
    parts = []
    for p in spec["parts"]:
        w = rig.world(mats, p["id"])
        parts.append({"id": p["id"], "name": p["name"], "hex": p.get("hex", "#808080"), "material": p.get("material", "SmoothPlastic"),
                      "emission": p.get("emission", 0) or 0, "roughness": p.get("roughness", 0.5), "metalness": p.get("metalness", 0),
                      "opacity": p.get("opacity", 1) if p.get("opacity") is not None else 1,
                      "v": [round(float(x), 5) for x in w.reshape(-1)],
                      "f": [int(i) for f in rig.faces[p["id"]] for i in f]})
    return parts


def cmd_render(a) -> Path:
    spec = sk.load(a.model)
    rig = sk.Rig(spec)
    out = Path(a.out or Path(a.model).parent / "renders")
    out.mkdir(parents=True, exist_ok=True)
    rest = {k: j.get("restDegrees", 0.0) for k, j in rig.joints.items()}
    opened = rig.catch_angles()
    mats = rig.posed(rest)
    eyes = [p["id"] for p in spec["parts"] if any(w in p["name"].lower() for w in EYE_WORDS)]
    face = None
    if eyes:
        pts = np.vstack([rig.world(mats, k) for k in eyes])
        c = (pts.min(0) + pts.max(0)) / 2
        face = {"center": [float(x) for x in c], "radius": float(max(np.ptp(pts[:, 0]), np.ptp(pts[:, 1])) * 0.9 + 0.4)}
    scene = {
        "name": spec.get("species", "model"),
        "poses": {"rest": pose_scene(spec, rig, rest)} | ({"open": pose_scene(spec, rig, opened)} if rig.joints else {}),
        "views": [
            {"name": "game", "pose": "rest", "az": 35, "el": 15, "label": "Game camera (3/4, 15 degrees up)"},
            {"name": "front", "pose": "rest", "az": 0, "el": 4, "label": "Front"},
            {"name": "side", "pose": "rest", "az": 90, "el": 4, "label": "Side"},
            {"name": "back", "pose": "rest", "az": 180, "el": 8, "label": "Back"},
        ] + ([{"name": "open_game", "pose": "open", "az": 35, "el": 15, "label": "Open pose, game camera"},
              {"name": "open_front", "pose": "open", "az": 0, "el": 4, "label": "Open pose, front"}] if rig.joints else [])
        + ([{"name": "face", "pose": "rest", "az": 0, "el": 3, "label": "Face", "center": face["center"], "radius": face["radius"]}] if face else []),
        "size": a.size,
    }
    sj = out / "scene.json"
    sj.write_text(json.dumps(scene), encoding="utf8")
    blender = find_tool("blender", a.blender)
    if not blender:
        sys.exit("Blender not found: pass --blender, set BLENDER, or write its path in LOCAL.md (see LOCAL.template.md)")
    t0 = time.time()
    r = subprocess.run([blender, "--background", "--factory-startup", "--python", str(HERE / "render_blender.py"), "--", str(sj), str(out)],
                       capture_output=True, text=True)
    log = (r.stdout or "") + (r.stderr or "")
    (out / "blender.log").write_text(log, encoding="utf8")
    if "RENDER_OK" not in log:
        print(log[-3000:])
        sys.exit("Blender render failed; see " + str(out / "blender.log"))
    print(f"Blender {time.time() - t0:.0f} s ({Path(blender).parent.name})")
    sheet(scene, out)
    sj.unlink()
    return out


def _crop(im, pad=10):
    from PIL import ImageChops, Image
    bg = Image.new(im.mode, im.size, im.getpixel((3, 3)))
    box = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 12 else 0).getbbox()
    if not box:
        return im
    x0, y0, x1, y1 = box
    return im.crop((max(0, x0 - pad), max(0, y0 - pad), min(im.width, x1 + pad), min(im.height, y1 + pad)))


def sheet(scene, out: Path):
    from PIL import Image, ImageDraw
    tiles = []
    for v in scene["views"]:
        if v["name"] == "face":
            continue
        im = Image.open(out / f"{v['name']}.png").convert("RGB")
        tiles.append((im, v["label"]))
    T = 600
    cols = 3
    rows = math.ceil(len(tiles) / cols)
    sh = Image.new("RGB", (cols * T, rows * (T + 30)), (236, 238, 244))
    d = ImageDraw.Draw(sh)
    for i, (im, label) in enumerate(tiles):
        x, y = (i % cols) * T, (i // cols) * (T + 30)
        sh.paste(im.resize((T, T), Image.LANCZOS), (x, y + 30))
        d.text((x + 8, y + 9), label, fill=(20, 20, 30))
    sh.save(out / "sheet.png")
    # phone size: the creature 64 px tall, the face 100 px tall, shown 4x without smoothing
    small = []
    for name, h, label in (("game", 64, "game camera, 64 px tall"), ("open_game", 64, "open, 64 px tall"), ("face", 100, "face, 100 px tall")):
        f = out / f"{name}.png"
        if not f.exists():
            continue
        im = _crop(Image.open(f).convert("RGB")) if name != "face" else Image.open(f).convert("RGB")
        im = im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)
        small.append((im.resize((im.width * 4, im.height * 4), Image.NEAREST), label))
    W = sum(s[0].width for s in small) + 40 * (len(small) + 1)
    H = max(s[0].height for s in small) + 70
    ph = Image.new("RGB", (W, H), (236, 238, 244))
    d = ImageDraw.Draw(ph)
    x = 40
    for im, label in small:
        ph.paste(im, (x, 50))
        d.text((x, 20), label, fill=(20, 20, 30))
        x += im.width + 40
    ph.save(out / "phone.png")
    print(f"wrote {out / 'sheet.png'} and {out / 'phone.png'}")


# --------------------------------------------------------------------------- roblox


def _num(x, nd=5):
    s = f"{x:.{nd}f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "", "-") else s


def lua(v, ind=0):
    pad = "\t" * ind
    if isinstance(v, dict):
        if not v:
            return "{}"
        items = []
        for k, x in v.items():
            key = k if re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", k) else f'["{k}"]'
            items.append(f"{pad}\t{key} = {lua(x, ind + 1)},")
        return "{\n" + "\n".join(items) + f"\n{pad}}}"
    if isinstance(v, (list, tuple)):
        if not v:
            return "{}"
        if all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v):
            return "{ " + ", ".join(_num(float(x)) for x in v) + " }"
        return "{\n" + "\n".join(f"{pad}\t{lua(x, ind + 1)}," for x in v) + f"\n{pad}}}"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return _num(float(v))
    if isinstance(v, str):
        return json.dumps(v, ensure_ascii=False)
    if v is None:
        return "nil"
    raise TypeError(type(v))


def _m12(m):
    return [float(x) for x in m[:3, :3].reshape(-1)] + [float(x) for x in m[:3, 3]]


def cmd_roblox(a) -> Path:
    spec = sk.load(a.model)
    rig = sk.Rig(spec)
    name = re.sub(r"[^A-Za-z0-9]", "", (spec.get("flowrpotModel") or {}).get("name") or spec.get("species") or "Model") or "Model"
    out = Path(a.out or Path(a.model).parent / "roblox")
    tpl = SKILL / "assets" / "roblox"
    (out / "src" / "shared").mkdir(parents=True, exist_ok=True)
    (out / "src" / "client").mkdir(parents=True, exist_ok=True)
    index = {p["id"]: i + 1 for i, p in enumerate(spec["parts"])}
    parts, meshes = [], []
    for p in spec["parts"]:
        v = np.asarray(p["geometry"]["vertices"], float)
        lo, hi = v.min(0), v.max(0)
        c = (lo + hi) / 2
        parts.append({"id": p["id"], "name": p["name"], "parent": index.get(p.get("parent"), 0),
                      "rest": _m12(rig.rest[p["id"]]), "center": [float(x) for x in c], "size": [float(x) for x in hi - lo],
                      "hex": p.get("hex", "#808080"), "material": p.get("material", "SmoothPlastic"),
                      "emission": p.get("emission", 0) or 0,
                      "opacity": p.get("opacity", 1) if p.get("opacity") is not None else 1})
        meshes.append((p["id"], (v - c).reshape(-1), [i + 1 for f in rig.faces[p["id"]] for i in f]))
    joints = []
    for pid, j in rig.joints.items():
        ax = np.asarray(j["axis"], float)
        joints.append({"index": index[pid], "pivot": [float(x) for x in j["pivot"]], "axis": [float(x) for x in ax / np.linalg.norm(ax)],
                       "rest": j.get("restDegrees", 0), "catch": j.get("catchDegrees", 0), "start": j.get("startSeconds", 0),
                       "ease": j.get("durationSeconds", 0), "hold": j.get("holdSeconds", 0), "ret": j.get("returnSeconds", 0),
                       "idle": j.get("idleDegrees", 0), "idlePeriod": j.get("idlePeriodSeconds", 0),
                       "idlePhase": j.get("idlePhaseDegrees", 0)})
    data = {"name": name, "triangles": int(sum(len(rig.faces[k]) for k in rig.by_id)),
            "studs": (spec.get("studFinish") or {}).get("count", 0), "revealEnd": rig.reveal_end(),
            "parts": parts, "joints": joints}
    if spec.get("dust"):
        D = spec["dust"]
        em = []
        for e in D["emitters"]:
            r = rig.rest[e["part"]]
            ctr = np.asarray(parts[index[e["part"]] - 1]["center"])
            off = r[:3, :3].T @ (np.asarray(e["restPosition"], float) - r[:3, 3]) - ctr
            em.append({"id": e["id"], "kind": e["kind"], "index": index[e["part"]], "offset": [float(x) for x in off],
                       "rate": e["rate"], "burst": e["burst"]})
        data["dust"] = {"moteColors": D["moteColors"], "sparkleColors": D["sparkleColors"], "lifetime": D["lifetimeSeconds"],
                        "speed": D["speedStudsPerSecond"], "lift": D["liftStudsPerSecondSquared"], "drag": D["drag"],
                        "spread": D["spreadDegrees"], "moteSize": D["moteSizeStuds"], "sparkleSize": D["sparkleSizeStuds"],
                        "burstAt": D["burstAtSeconds"], "emitters": em}
    head = ("-- Generated by flowrpotdevs-model (flowrpot_model.py roblox). Do not edit by hand.\n"
            "-- Roblox studs, +Y up, +Z forward. rest = {r00..r22, x, y, z}: T * Rz * Ry * Rx.\n")
    (out / "src" / "shared" / "Data.luau").write_text(head + "return " + lua(data) + "\n", encoding="utf8", newline="\n")
    lines = [head, "-- v = part-local vertices minus the part's box centre; f = 1-based outward triangles.\n", "return {\n"]
    for pid, v, f in meshes:
        lines.append(f"\t{pid} = {{\n\t\tv = {{ {', '.join(_num(x) for x in v)} }},\n\t\tf = {{ {', '.join(map(str, f))} }},\n\t}},\n")
    lines.append("}\n")
    (out / "src" / "shared" / "Mesh.luau").write_text("".join(lines), encoding="utf8", newline="\n")
    shutil.copyfile(tpl / "Viewer.client.luau", out / "src" / "client" / "Viewer.client.luau")
    for f in ("selene.toml", "stylua.toml"):
        shutil.copyfile(tpl / f, out / f)
    lo, hi = rig.bounds(rig.posed({}))
    reach = float(max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]))
    proj = json.loads((tpl / "default.project.json").read_text(encoding="utf8"))
    proj["name"] = f"{name}Viewer"
    proj["tree"]["Workspace"]["SpawnLocation"]["$properties"]["CFrame"]["CFrame"]["position"] = [0, 0.5, round(hi[2] + max(8.0, 1.6 * reach), 2)]
    (out / "default.project.json").write_text(json.dumps(proj, indent=2), encoding="utf8", newline="\n")
    stylua = find_tool("stylua", None)
    if stylua:
        subprocess.run([stylua, "src"], cwd=out, capture_output=True)
    rojo = find_tool("rojo", a.rojo)
    if rojo:
        place = out / f"{name}-Viewer.rbxl"
        r = subprocess.run([rojo, "build", "default.project.json", "-o", place.name], cwd=out, capture_output=True, text=True)
        print(("built " + str(place)) if r.returncode == 0 else ("rojo build failed: " + (r.stderr or r.stdout)[-800:]))
    else:
        print("rojo not found: open the folder with `rojo build default.project.json -o Viewer.rbxl` later")
    print(f"wrote {out} ({data['triangles']} triangles, {len(parts)} parts, {data['studs']} studs); in Studio the"
          f" Output says '[{name}] N exact meshes'")
    return out


# --------------------------------------------------------------------------- plan stage


def run_blender(scene: dict, out: Path, blender_arg=None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    sj = out / "scene.json"
    sj.write_text(json.dumps(scene), encoding="utf8")
    blender = find_tool("blender", blender_arg)
    if not blender:
        sys.exit("Blender not found: pass --blender, set BLENDER, or write its path in LOCAL.md (see LOCAL.template.md)")
    r = subprocess.run([blender, "--background", "--factory-startup", "--python", str(HERE / "render_blender.py"), "--", str(sj), str(out)],
                       capture_output=True, text=True)
    log = (r.stdout or "") + (r.stderr or "")
    (out / "blender.log").write_text(log, encoding="utf8")
    if "RENDER_OK" not in log:
        print(log[-3000:])
        sys.exit("Blender render failed; see " + str(out / "blender.log"))
    sj.unlink()


def explode_views(spec, out: Path, blender_arg=None, size=1200, spread=0.75, extra=None, extra_poses=None):
    """Renders the exploded diagram (ortho, numbered) plus any extra views; returns the png path."""
    import planner as pl
    parts, centres = pl.exploded_parts(spec, spread)
    pts = np.array([c for c in centres.values()])
    allv = np.vstack([np.asarray(q["v"]).reshape(-1, 3) for q in parts])
    lo, hi = allv.min(0), allv.max(0)
    target = (lo + hi) / 2
    az, el = 30, 18
    _d, right, up = pl.camera_basis(az, el)
    q = allv - target
    scale = 2.1 * max(np.abs(q @ right).max(), np.abs(q @ up).max())
    views = [{"name": "exploded_raw", "pose": "exploded", "az": az, "el": el, "ortho": float(scale),
              "target": [float(x) for x in target], "floor": False, "fill": True}] + (extra or [])
    run_blender({"name": spec.get("species", "model"), "poses": {"exploded": parts, **(extra_poses or {})}, "views": views, "size": size},
                out, blender_arg)

    def dims(p):
        size = p.get("plan", {}).get("size")
        if not size or min(size) <= 0:  # prisms and auto-sized shapes: the measured box
            size = p["localDimensions"]
        return "x".join(f"{v:.2g}" for v in size)

    def natural(pid):
        return [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", pid)]

    legend = sorted(((p["id"], p["name"], p.get("hex", "#808080"), dims(p)) for p in spec["parts"]), key=lambda r: natural(r[0]))
    pl.label_exploded(out / "exploded_raw.png", legend, centres, target, scale, az, el, out / "exploded.png")
    (out / "exploded_raw.png").unlink()
    del pts
    return out / "exploded.png"


def rig_markdown(man: dict) -> str:
    rows = ["\n## Rig for animation\n",
            "Every joint is a bone in `rig.json`. An animation turns a bone about its axis through its pivot, in degrees "
            "from the as-built pose; children turn with their parent.\n",
            "| Bone | Role | Side | Parent | Pivot | Axis | Rest | Open | Mirror | Parts |", "|---|---|---|---|---|---|---|---|---|---|"]
    for b in man["bones"]:
        rows.append(f"| {b['name']} | {b['role']} | {b['side'] or '-'} | {b['parent'] or '-'} | {b['pivot']} | {b['axis']} | "
                    f"{b.get('restDegrees', 0):g} | {b.get('openDegrees', 0):g} | {b.get('mirror') or '-'} | {len(b['parts'])} |")
    if man["notJointed"]:
        rows.append("\nMovable-looking parts with no joint (an animation cannot move them):\n")
        rows += [f"- {r}: {', '.join(v)}" for r, v in man["notJointed"].items()]
    return "\n".join(rows) + "\n"


def cmd_palette(a):
    import planner as pl
    out = Path(a.out or "palette.png")
    res = pl.palette(a.images, k=a.k, out=out)
    for hx, sh in res:
        print(f"{hx}  {sh * 100:5.1f} %")
    print(f"wrote {out}")


def cmd_grid(a):
    import planner as pl
    out = Path(a.out or Path(a.image).with_name(Path(a.image).stem + "-grid.png"))
    ppu = pl.grid(a.image, a.height, out, a.bottom, a.top)
    print(f"{ppu:.1f} pixels per stud; wrote {out}")


def cmd_plan(a):
    """plan.json -> blockout model.json, plan.md, hero / front / side / back, exploded diagram,
    palette and a reference comparison, all BEFORE any studs or restyle code."""
    import planner as pl
    from PIL import Image, ImageDraw
    plan_path = Path(a.plan)
    plan = json.loads(plan_path.read_text(encoding="utf8"))
    out = Path(a.out or plan_path.parent / "plan-out")
    spec = pl.build(plan)
    sk.save(spec, out / "model.json")
    rig = sk.Rig(spec)
    rest = {k: j.get("restDegrees", 0.0) for k, j in rig.joints.items()}
    checks = []
    for label, ang in (("as built", {}), ("rest", rest), ("open", rig.catch_angles())):
        fl = pl.floating(spec, ang)
        checks.append(f"- Floating parts ({label}): " + (", ".join(f"{i} {n} ({g:.2f} studs off)" for i, n, g in fl) if fl else "none"))
    lo, hi = rig.bounds(rig.posed(rest))
    checks.append(f"- Rest pose measures {hi[0] - lo[0]:.2f} wide x {hi[1] - lo[1]:.2f} tall x {hi[2] - lo[2]:.2f} long.")
    if not a.no_studs:
        # Stud preview: a part meant to carry studs that is too thin for two of them stays smooth and
        # breaks the "studs all over" look (the Anvilwing v5 plan's 0.38-0.55 wing bones, horns and
        # spikes got none, seen only after approval). A box needs about 0.6 studs across at pitch 0.44.
        st = sk.Style.for_height(float(rig.bounds(rig.posed({}))[1][1] - rig.bounds(rig.posed({}))[0][1]))
        bare = [f"{p['id']} {p['name']}" for p in spec["parts"]
                if sk.studdable(p) and len(sk.stud_sites(p["geometry"]["vertices"], p["geometry"]["faces"], st)) < st.min_region]
        checks.append(f"- Stud preview at pitch {st.pitch}: " + (
            f"{len(bare)} parts that should carry studs are too thin for two and will stay smooth "
            f"(thicken them, or accept them smooth): {', '.join(bare)}" if bare else "every part that should carry studs fits them"))
    # Rig for animation: every joint becomes a bone in rig.json; parts that look movable but have no
    # joint are listed, because an animation cannot move them without a rebuild.
    man = sk.write_rig(spec, out / "rig.json", rig)
    checks.append("- Rig for animation (`rig.json`): " + man["summary"] + (
        " Give each a joint in the plan (rest = open = 0 if the reveal should not move it) before the build."
        if man["notJointed"] else ""))
    (out / "plan.md").write_text(pl.plan_markdown(plan, spec) + "\n## Checks\n\n" + "\n".join(checks) + "\n"
                                 + rig_markdown(man), encoding="utf8")
    print("\n".join(checks))
    poses = {"rest": pose_scene(spec, rig, rest)}
    views = [{"name": "hero", "pose": "rest", "az": 32, "el": 12, "lens": 60, "fill": True, "zoom": 1.3},
             {"name": "front", "pose": "rest", "az": 0, "el": 4}, {"name": "side", "pose": "rest", "az": 90, "el": 4},
             {"name": "back", "pose": "rest", "az": 180, "el": 8}]
    if rig.joints:
        poses["open"] = pose_scene(spec, rig, rig.catch_angles())
        views.append({"name": "hero_open", "pose": "open", "az": 32, "el": 12, "lens": 60, "fill": True, "zoom": 1.3})
    renders = out / "renders"
    explode_views(spec, renders, a.blender, 1200, a.spread, views, poses)
    # palette strip of the plan's own colours
    pal = plan.get("palette", {})
    sw = Image.new("RGB", (max(1, len(pal)) * 150, 120), (236, 238, 244))
    d = ImageDraw.Draw(sw)
    for i, name in enumerate(pal):
        hx, glow = pl.colour_of(plan, name)
        d.rectangle((i * 150 + 8, 8, i * 150 + 142, 78), fill=hx)
        d.text((i * 150 + 8, 84), f"{name}{' (glow)' if glow else ''}", fill=(20, 20, 30), font=pl._font(13))
        d.text((i * 150 + 8, 100), hx, fill=(20, 20, 30), font=pl._font(13))
    sw.save(renders / "palette.png")
    # the board: references (if on disk) above, hero, open hero and the three views below
    refs = [Path(r["path"]) if Path(r["path"]).is_absolute() else plan_path.parent / r["path"]
            for r in plan.get("references", []) if r.get("path")]
    refs = [r for r in refs if r.exists()]
    H = 420
    rows = []
    if refs:
        rows.append([Image.open(r).convert("RGB") for r in refs])
    rows.append([Image.open(renders / n).convert("RGB") for n in ("hero.png", "hero_open.png") if (renders / n).exists()])
    rows.append([_crop(Image.open(renders / f"{n}.png").convert("RGB"), 20) for n in ("front", "side", "back")])
    rows = [[im.resize((max(1, int(im.width * H / im.height)), H), Image.LANCZOS) for im in r] for r in rows]
    W = max(sum(im.width for im in r) + 20 * (len(r) + 1) for r in rows)
    board = Image.new("RGB", (W, len(rows) * (H + 40) + 20), (236, 238, 244))
    d = ImageDraw.Draw(board)
    labels = (["References"] if refs else []) + ["Plan: hero shot (rest, then open)", "Plan: front, side, back"]
    for k, (r, lab) in enumerate(zip(rows, labels)):
        y = 20 + k * (H + 40)
        d.text((20, y), lab, fill=(20, 20, 30), font=pl._font(16))
        x = 20
        for im in r:
            board.paste(im, (x, y + 24))
            x += im.width + 20
    board.save(renders / "board.png")
    lo, hi = rig.bounds(rig.posed({}))
    print(f"{plan['name']}: {len(spec['parts'])} parts, {len(spec['joints'])} joints, blockout "
          f"{hi[0] - lo[0]:.2f} x {hi[1] - lo[1]:.2f} x {hi[2] - lo[2]:.2f} studs (target height {plan.get('heightStuds')})")
    print(f"wrote {out / 'plan.md'}, {out / 'model.json'} and {renders} (board, hero, exploded, palette, views)")


def cmd_explode(a):
    spec = sk.load(a.model)
    out = Path(a.out or Path(a.model).parent / "renders")
    print("wrote", explode_views(spec, out, a.blender, a.size if a.size != 900 else 1200, a.spread))


# --------------------------------------------------------------------------- main


# --------------------------------------------------------------------------- voxel look


def blender_script(script: str, script_args: list, log_path: Path, blender_arg=None, factory=True) -> str:
    blender = find_tool("blender", blender_arg)
    if not blender:
        sys.exit("Blender not found: pass --blender, set BLENDER, or write its path in LOCAL.md (see LOCAL.template.md)")
    cmd = [blender, "--background"] + (["--factory-startup"] if factory else []) + ["--python", str(HERE / script), "--"]
    r = subprocess.run(cmd + [str(x) for x in script_args], capture_output=True, text=True)
    log = (r.stdout or "") + (r.stderr or "")
    log_path.write_text(log, encoding="utf8")
    m = re.search(r"^SAVED (.+)$", log, re.M)
    if not m:
        print(log[-3000:])
        sys.exit(f"Blender ({script}) failed; see {log_path}")
    return m.group(1).strip()


def cmd_voxel(a):
    """Voxel detail look: voxel.py (cubes, paint, clip check), then voxel_blend.py (scene, renders)."""
    import voxel as vx
    out = Path(a.out)
    if a.ab:
        variants = [(out / "A-plain", False, "A: no studs"), (out / "B-studs", True, "B: voxel studs")]
    else:
        variants = [(out, a.studs, "")]
    blends, stats = [], None
    for od, studs, lab in variants:
        print(f"== voxel{' ' + lab if lab else ''} -> {od}")
        stats = vx.build(a.model, od, a.vox, a.round, a.seed, studs, a.teeth, a.veins, a.glow_hex)
        if a.no_blend:
            continue
        extra = (["--no-render"] if a.no_render else []) + ([f"--views={a.views}"] if a.views else [])
        blend = blender_script("voxel_blend.py", [od] + extra, od / "blender.log", a.blender)
        print("blend", blend)
        blends.append((blend, lab))
    if a.ab and len(blends) == 2:
        ab = out / f"{stats['model']}-voxel-AB.blend"
        saved = blender_script("voxel_compare.py", [blends[0][0], blends[1][0], ab, blends[0][1], blends[1][1]],
                               out / "compare.log", a.blender)
        print("compare", saved)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv and argv[0] == "handoff":
        from rig_handoff import main as handoff
        return handoff(argv[1:])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("handoff", help="prove the model rig can perform an animation")
    for c in ("stud", "check", "render", "roblox", "all"):
        s = sub.add_parser(c)
        s.add_argument("model")
        s.add_argument("--out")
        s.add_argument("--blender")
        s.add_argument("--rojo")
        s.add_argument("--size", type=int, default=900, help="render size in pixels")
        if c in ("stud", "all"):
            s.add_argument("--pitch", type=float)
            s.add_argument("--fine", action="store_true", help="half-size studs on facets too small for a full one")
            s.add_argument("--smooth-rims", action="store_true", help="plate-like parts keep their edge faces smooth")
            finish = s.add_mutually_exclusive_group()
            finish.add_argument("--keep-studs", action="store_true")
            finish.add_argument("--no-studs", action="store_true", help="strip recognized studs and skip relief")
            s.add_argument("--no-dust", action="store_true")
            s.add_argument("--name")
        s.add_argument("--step", type=float, default=0.01 if c in ("stud", "all") else 0.03)
    s = sub.add_parser("palette", help="dominant colours of reference images")
    s.add_argument("images", nargs="+")
    s.add_argument("--k", type=int, default=8)
    s.add_argument("--out")
    s = sub.add_parser("grid", help="stud grid over a reference image")
    s.add_argument("image")
    s.add_argument("--height", type=float, required=True, help="the subject's height in studs")
    s.add_argument("--top", type=int)
    s.add_argument("--bottom", type=int)
    s.add_argument("--out")
    s = sub.add_parser("plan", help="plan.json -> blockout, plan.md, hero shot, exploded diagram, board")
    s.add_argument("plan")
    s.add_argument("--no-studs", action="store_true", help="skip stud coverage advice")
    s.add_argument("--out")
    s.add_argument("--blender")
    s.add_argument("--spread", type=float, default=0.75)
    s = sub.add_parser("explode", help="exploded diagram of any model.json")
    s.add_argument("model")
    s.add_argument("--out")
    s.add_argument("--blender")
    s.add_argument("--size", type=int, default=1200)
    s.add_argument("--spread", type=float, default=0.75)
    s = sub.add_parser("voxel", help="the voxel detail look: cubes painted in layers, Blender scene and renders")
    s.add_argument("model")
    s.add_argument("--out", required=True)
    s.add_argument("--blender")
    s.add_argument("--vox", type=float, help="cube size in studs (default 0.2: about 80 cubes on a 16-stud model)")
    s.add_argument("--round", type=float, help="rounding of body masses, in cubes (default 1.4; 0 = boxy)")
    s.add_argument("--seed", type=int, help="speckle seed (default 7)")
    s.add_argument("--studs", action="store_true", default=None, help="raise 2x2-cube studs on the hide and plates")
    s.add_argument("--ab", action="store_true", help="build A (no studs) and B (voxel studs) and one .blend with both")
    s.add_argument("--veins", action="store_true", default=None, help="dark veins on wing membranes, from the knuckle")
    s.add_argument("--no-teeth", action="store_false", dest="teeth", default=None, help="skip the tooth blocks and gum")
    s.add_argument("--glow-hex", help="glow spill colour (default: the glow colour with the most cubes)")
    s.add_argument("--no-blend", action="store_true", help="voxels, stats and clip check only")
    s.add_argument("--no-render", action="store_true", help="save the .blend without rendering")
    s.add_argument("--views", help="comma list of views to render: hero_open,hero_rest,side_open,back_open,face,face_closed")
    a = ap.parse_args(argv)
    # Blender runs in its own working folder, so a relative path would land its renders there
    # (a relative plan.json once wrote them to C:\plan-out). Make every path absolute first.
    for key in ("model", "out", "plan", "image"):
        if getattr(a, key, None):
            setattr(a, key, str(Path(getattr(a, key)).resolve()))
    if getattr(a, "images", None):
        a.images = [str(Path(p).resolve()) for p in a.images]
    if a.cmd in ("palette", "grid", "plan", "explode", "voxel"):
        {"palette": cmd_palette, "grid": cmd_grid, "plan": cmd_plan, "explode": cmd_explode, "voxel": cmd_voxel}[a.cmd](a)
        return
    if a.cmd == "stud":
        if not a.out:
            sys.exit("--out is required")
        cmd_stud(a)
    elif a.cmd == "check":
        sys.exit(cmd_check(a))
    elif a.cmd == "render":
        cmd_render(a)
    elif a.cmd == "roblox":
        cmd_roblox(a)
    else:
        if not a.out:
            sys.exit("--out is required")
        model = cmd_stud(a)
        a.model, a.out, a.step = str(model), None, 0.03
        code = cmd_check(a)
        cmd_render(a)
        cmd_roblox(a)
        sys.exit(code)


if __name__ == "__main__":
    raise SystemExit(main())
