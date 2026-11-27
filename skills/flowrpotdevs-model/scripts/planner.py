"""planner: reference images -> a precise plan -> a blockout model, an exploded diagram, a hero shot.

The plan comes BEFORE the build. A plan (plan.json, format in references/plan.md) lists every part
with its shape, size in studs, position, rotation, colour and material, plus the joints; this
module turns it into a part spec (the blockout), a parts table (plan.md), and the data for the
exploded diagram and the hero shot. It also reads reference images: the dominant colours
(palette) and a stud grid laid over the subject (grid) to read sizes from.
"""
from __future__ import annotations

import colorsys
import json
import re
import math
from pathlib import Path

import numpy as np

import studkit as sk

# --------------------------------------------------------------------------- reading references


def _font(size):
    from PIL import ImageFont
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def palette(images, k=8, out=None) -> list:
    """Dominant colours of the reference images by k-means (deterministic). Returns
    [(hex, share), ...] largest first and writes a swatch sheet if `out` is given."""
    from PIL import Image, ImageDraw
    px = []
    for path in images:
        im = Image.open(path).convert("RGB")
        im.thumbnail((220, 220))
        px.append(np.asarray(im, float).reshape(-1, 3))
    X = np.vstack(px)
    rng = np.random.default_rng(7)
    C = [X[rng.integers(len(X))]]
    for _ in range(1, k):  # k-means++ seeding
        d = np.min(((X[:, None] - np.array(C)[None]) ** 2).sum(2), axis=1)
        C.append(X[rng.choice(len(X), p=d / d.sum())])
    C = np.array(C)
    for _ in range(20):
        lab = np.argmin(((X[:, None] - C[None]) ** 2).sum(2), axis=1)
        C = np.array([X[lab == j].mean(0) if np.any(lab == j) else C[j] for j in range(k)])
    share = np.bincount(lab, minlength=k) / len(X)
    order = np.argsort(-share)
    res = [("#%02X%02X%02X" % tuple(int(round(v)) for v in C[j]), round(float(share[j]), 3)) for j in order]
    if out:
        W, row = 560, 54
        sheet = Image.new("RGB", (W, row * len(res) + 40), (236, 238, 244))
        d = ImageDraw.Draw(sheet)
        d.text((10, 10), "Dominant colours of: " + ", ".join(Path(p).name for p in images)[:80], fill=(20, 20, 30), font=_font(14))
        for i, (hx, sh) in enumerate(res):
            y = 40 + i * row
            d.rectangle((10, y, 110, y + row - 8), fill=hx)
            h, s, v = colorsys.rgb_to_hsv(*sk.hex_rgb(hx))
            d.text((124, y + 12), f"{hx}   {sh * 100:4.1f} %   hue {h * 360:3.0f}  sat {s:.2f}  value {v:.2f}", fill=(20, 20, 30), font=_font(16))
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        sheet.save(out)
    return res


def grid(image, height_studs, out, bottom=None, top=None):
    """Lays a stud grid over the subject of a reference image so sizes can be read off it: thin
    lines every stud, thick every 5, numbered. The subject spans `top`..`bottom` pixel rows
    (default: the rows that differ from the corner colour, i.e. a plain background)."""
    from PIL import Image, ImageChops, ImageDraw
    im = Image.open(image).convert("RGB")
    if top is None or bottom is None:
        bg = Image.new("RGB", im.size, im.getpixel((2, 2)))
        box = ImageChops.difference(im, bg).convert("L").point(lambda v: 255 if v > 24 else 0).getbbox() or (0, 0, im.width, im.height)
        top = box[1] if top is None else top
        bottom = box[3] if bottom is None else bottom
    ppu = (bottom - top) / float(height_studs)  # pixels per stud
    d = ImageDraw.Draw(im, "RGBA")
    f = _font(max(10, int(ppu * 0.45)))
    n = int(math.ceil(im.height / ppu)) + 1
    for i in range(-n, n):
        y = bottom - i * ppu
        if 0 <= y <= im.height:
            d.line((0, y, im.width, y), fill=(255, 255, 255, 170 if i % 5 == 0 else 70), width=2 if i % 5 == 0 else 1)
            if i % 5 == 0:
                d.text((4, y - ppu * 0.5), f"{i}", fill=(255, 255, 0, 255), font=f)
    cx = im.width / 2
    for i in range(-n, n):
        x = cx + i * ppu
        if 0 <= x <= im.width:
            d.line((x, 0, x, im.height), fill=(255, 255, 255, 170 if i % 5 == 0 else 70), width=2 if i % 5 == 0 else 1)
    im.save(out)
    return ppu


# --------------------------------------------------------------------------- plan -> part spec


def _regular(n, rx, rz, y0, y1, scale_top=1.0, lean=(0.0, 0.0)):
    pts = []
    for y, sc, off in ((y0, 1.0, (0, 0)), (y1, scale_top, lean)):
        for i in range(n):
            a = 2 * math.pi * (i + 0.5) / n
            pts.append((rx * sc * math.cos(a) + off[0], y, rz * sc * math.sin(a) + off[1]))
    return pts


def shape_geometry(p: dict):
    """(vertices, faces) of a plan part, centred on its own origin. Shapes:
    box [x, y, z] (bevel) | wedge [x, y, z] ramp rising to the back (-z) | octagon [depth x, height y, width z]
    | prism poly [[y, z], ...] extruded size[0] along x | cylinder [x, y, z] n sides along y
    | taper [x, y, z] a box narrowing to `top` (0..1) at +y with `lean` [x, z] | spike [x, y, z] a pyramid
    pointing +y with `lean` [x, z]."""
    shape = p.get("shape", "box")
    x, y, z = (float(v) for v in p["size"])
    bevel = p.get("bevel")
    if shape == "box":
        return sk.box([x, y, z], bevel)
    if shape == "wedge":
        hy, hz = y / 2, z / 2
        return sk.prism([(-hy, -hz), (-hy, hz), (hy, -hz)], x, 0.0 if bevel is None else bevel)
    if shape == "octagon":
        return sk.octagon_plate(x, y, z, p.get("cut"), 0.06 if bevel is None else bevel)
    if shape == "prism":
        return sk.prism([tuple(q) for q in p["poly"]], x, 0.06 if bevel is None else bevel)
    if shape == "cylinder":
        return sk._hull(_regular(int(p.get("sides", 8)), x / 2, z / 2, -y / 2, y / 2))
    if shape == "taper":
        lx, lz = p.get("lean", [0, 0])
        return sk._hull(_regular(4, x / 2 * math.sqrt(2), z / 2 * math.sqrt(2), -y / 2, y / 2, float(p.get("top", 0.5)), (lx, lz)))
    if shape == "spike":
        lx, lz = p.get("lean", [0, 0])
        base = [(sx * x / 2, -y / 2, sz * z / 2) for sx in (-1, 1) for sz in (-1, 1)]
        return sk._hull(base + [(lx, y / 2, lz)])
    raise ValueError(f"{p.get('id')}: unknown shape {shape!r}")


def colour_of(plan, key):
    pal = plan.get("palette", {})
    entry = pal.get(key, key)
    if isinstance(entry, dict):
        return entry["hex"], entry.get("glow", False)
    return entry, False


def build(plan: dict) -> dict:
    """The blockout part spec of a plan: every part at its planned size, place and colour."""
    parts, twin_of, twins = [], {}, []
    for p in plan["parts"]:
        hx, glow = colour_of(plan, p["color"])
        material = p.get("material", "Neon" if glow else "SmoothPlastic")
        emission = p.get("emission", 0.6 if material == "Neon" else 0.0)
        part = sk.new_part(p["id"], p["name"], p.get("parent"), hx, p["at"], p.get("rot", [0, 0, 0]),
                           shape_geometry(p), material, emission)
        if "opacity" in p:
            part["opacity"] = p["opacity"]
        part["plan"] = {k: p[k] for k in ("shape", "size", "color", "note") if k in p}
        parts.append(part)
        m = p.get("mirror")
        if m:
            mid, mname = (m, p["name"] + " (mirror)") if isinstance(m, str) else (m["id"], m["name"])
            twin = sk.mirror_x(part, mid, mname)
            twin_of[p["id"]] = mid
            twins.append(twin)
            parts.append(twin)
    for t in twins:  # the twin of a child hangs from the twin of its parent
        if t["parent"] in twin_of:
            t["parent"] = twin_of[t["parent"]]
    by = {q["id"]: q for q in parts}
    for q in parts:  # a mirrored child follows the mirrored parent when the plan names twins
        if q["parent"] and q["parent"] not in by:
            raise ValueError(f"{q['id']}: parent {q['parent']} is not in the plan")
    joints = []
    for j in plan.get("joints", []):
        joints.append({"part": j["part"], "pivot": j["pivot"], "axis": j["axis"], "restDegrees": j.get("rest", 0),
                       "catchDegrees": j.get("open", 0), "startSeconds": j.get("start", 0), "durationSeconds": j.get("ease", 0),
                       "holdSeconds": j.get("hold", 0), "returnSeconds": j.get("ret", 0), "idleDegrees": j.get("idle", 0),
                       "idlePeriodSeconds": j.get("idlePeriod", 3.1), "idlePhaseDegrees": j.get("idlePhase", 0)})
        for key in ("role", "side", "bone"):  # optional rig names for animation (rig.json); else read from part names
            if j.get(key):
                joints[-1][key] = j[key]
        mj = j.get("mirror") or twin_of.get(j["part"])
        if mj:
            pv = list(j["pivot"])
            ax = list(j["axis"])
            twin = {**joints[-1], "part": mj, "pivot": [-pv[0], pv[1], pv[2]], "axis": [ax[0], -ax[1], -ax[2]],
                    "restDegrees": joints[-1]["restDegrees"], "catchDegrees": joints[-1]["catchDegrees"]}
            flip = {"L": "R", "R": "L"}
            if twin.get("side") in flip:
                twin["side"] = flip[twin["side"]]
            if twin.get("bone"):
                twin["bone"] = re.sub(r"\.(L|R)\b", lambda m_: "." + flip[m_.group(1)], twin["bone"])
            joints.append(twin)
    spec = {"specVersion": 3, "species": plan["name"], "designStatus": "plan blockout (no studs yet)",
            "parts": parts, "joints": joints, "effects": [], "plannedHeightStuds": plan.get("heightStuds")}
    sk.order_parents(spec)
    return spec


def plan_markdown(plan: dict, spec: dict) -> str:
    rig = sk.Rig(spec)
    lo, hi = rig.bounds(rig.posed({}))
    size = hi - lo
    jby = {j["part"]: j for j in spec["joints"]}
    pal = plan.get("palette", {})
    use = {}
    for p in spec["parts"]:
        key = p.get("plan", {}).get("color", p["hex"])
        use[key] = use.get(key, 0) + 1
    L = [f"# Plan: {plan['name']}", ""]
    if plan.get("brief"):
        L += [plan["brief"], ""]
    L += [f"- Target height: {plan.get('heightStuds', '?')} studs. Blockout measures "
          f"{size[0]:.2f} wide x {size[1]:.2f} tall x {size[2]:.2f} long (studs).",
          f"- Parts: {len(spec['parts'])}; joints: {len(spec['joints'])}; blockout triangles: "
          f"{sum(len(p['geometry']['faces']) for p in spec['parts'])} (studs come later).",
          f"- Stud pitch it will get: {sk.Style.for_height(float(size[1])).pitch} studs.", ""]
    if plan.get("references"):
        L += ["## References", "", "| Image | What it shows | What the plan takes from it |", "|---|---|---|"]
        for r in plan["references"]:
            L.append(f"| {r.get('path', r.get('name', ''))} | {r.get('shows', '')} | {r.get('takes', '')} |")
        L.append("")
    L += ["## Palette", "", "| Name | Hex | Glow | Parts | Role |", "|---|---|---|---|---|"]
    for name, e in pal.items():
        hx, glow = colour_of(plan, name)
        role = e.get("role", "") if isinstance(e, dict) else ""
        L.append(f"| {name} | `{hx}` | {'yes' if glow else ''} | {use.get(name, 0)} | {role} |")
    L += ["", "## Parts", "",
          "| Id | Name | Parent | Shape | Size x, y, z | Position | Rotation | Colour | Material | Studs | Joint |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for p in spec["parts"]:
        pl = p.get("plan", {})
        sz = ", ".join(f"{v:.2f}" for v in pl.get("size", p["localDimensions"]))
        pos = ", ".join(f"{v:.2f}" for v in p["position"])
        rot = ", ".join(f"{v:g}" for v in p["rotationXYZ"])
        j = jby.get(p["id"])
        jt = f"{j['restDegrees']:g} -> {j['catchDegrees']:g} deg" if j else ""
        L.append(f"| {p['id']} | {p['name']} | {p.get('parent') or ''} | {pl.get('shape', '')} | {sz} | {pos} | {rot} | "
                 f"{pl.get('color', '')} `{p['hex']}` | {p['material']} | {'yes' if sk.studdable(p) else 'smooth'} | {jt} |")
    if plan.get("notes"):
        L += ["", "## Notes", ""] + [f"- {n}" for n in plan["notes"]]
    return "\n".join(L) + "\n"


def _planes(w, faces):
    a, b, c = w[faces[:, 0]], w[faces[:, 1]], w[faces[:, 2]]
    n = np.cross(b - a, c - a)
    ln = np.linalg.norm(n, axis=1)
    keep = ln > 1e-9
    n = n[keep] / ln[keep, None]
    return n, np.einsum("ij,ij->i", n, a[keep])


def _samples(w, faces):
    tri = w[faces]
    return np.vstack([w, tri.mean(1), ((tri + tri[:, [1, 2, 0]]) / 2).reshape(-1, 3)])


def floating(spec: dict, angles=None, tol: float = 0.06) -> list:
    """Parts that touch no other part in a pose: a blockout part left hanging in the air (a glow
    seam placed off the surface, a spike above its link). Uses each part's face planes, so it is
    exact for the convex shapes the planner makes and a lower bound near corners. Returns
    [(id, name, gap in studs)], largest gap first."""
    rig = sk.Rig(spec)
    mats = rig.posed(angles or {})
    W = {k: rig.world(mats, k) for k in rig.by_id}
    P = {k: _planes(W[k], rig.faces[k]) for k in W}
    S = {k: _samples(W[k], rig.faces[k]) for k in W}
    lo = {k: W[k].min(0) for k in W}
    hi = {k: W[k].max(0) for k in W}
    out = []
    for a in W:
        best = np.inf
        for b in W:
            if a == b or (np.isfinite(best) and (np.any(lo[a] - hi[b] > best) or np.any(lo[b] - hi[a] > best))):
                continue
            for x, y in ((a, b), (b, a)):
                n, d = P[y]
                best = min(best, float((S[x] @ n.T - d).max(1).min()))
            if best <= tol:
                break
        if best > tol:
            out.append((a, rig.by_id[a]["name"], best))
    return sorted(out, key=lambda t: -t[2])


# --------------------------------------------------------------------------- exploded view


def exploded_parts(spec: dict, spread: float = 0.75):
    """World-space parts pushed out from the model's centre (a part moves by `spread` times its
    centre's offset), so every part stands apart in the diagram. Returns (parts, centres)."""
    rig = sk.Rig(spec)
    mats = rig.posed({})
    lo, hi = rig.bounds(mats)
    c = (lo + hi) / 2
    c[1] = lo[1] + 0.45 * (hi[1] - lo[1])
    out, centres = [], {}
    for p in spec["parts"]:
        w = rig.world(mats, p["id"])
        pc = (w.min(0) + w.max(0)) / 2
        off = (pc - c) * spread
        w2 = w + off
        centres[p["id"]] = pc + off
        out.append({"id": p["id"], "name": p["name"], "hex": p.get("hex", "#808080"), "material": p.get("material", "SmoothPlastic"),
                    "emission": p.get("emission", 0) or 0, "roughness": p.get("roughness", 0.5), "metalness": p.get("metalness", 0),
                    "opacity": p.get("opacity", 1) if p.get("opacity") is not None else 1,
                    "v": [round(float(x), 5) for x in w2.reshape(-1)], "f": [int(i) for f in rig.faces[p["id"]] for i in f]})
    return out, centres


def camera_basis(az, el):
    a, e = math.radians(az), math.radians(el)
    d = np.array([math.sin(a) * math.cos(e), math.sin(e), math.cos(a) * math.cos(e)])  # target -> camera
    fwd = -d
    right = np.cross(fwd, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    return d, right, up


def label_exploded(png, legend_rows, centres, target, scale, az, el, out):
    """Numbered callouts on the exploded render (ortho camera) and the parts list beside it."""
    from PIL import Image, ImageDraw
    im = Image.open(png).convert("RGB")
    W, H = im.size
    _d, right, up = camera_basis(az, el)
    d = ImageDraw.Draw(im)
    f = _font(13)
    placed = []  # label boxes already drawn: a label that would overlap one moves down, then up
    for pid, c in centres.items():
        q = np.asarray(c) - np.asarray(target)
        x = (float(q @ right) / scale + 0.5) * W
        y = (0.5 - float(q @ up) / scale) * H
        d.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(255, 255, 255), outline=(20, 20, 30))
        w = d.textlength(pid, font=f)
        for dy in (0, 14, -14, 28, -28, 42, -42, 56, -56):
            box = (x + 5, y - 7 + dy, x + 5 + w, y + 7 + dy)
            if not any(box[0] < b[2] and b[0] < box[2] and box[1] < b[3] and b[1] < box[3] for b in placed):
                break
        placed.append(box)
        if box[1] != y - 7:
            d.line((x, y, box[0], (box[1] + box[3]) / 2), fill=(20, 20, 30), width=1)
        d.text((box[0], box[1]), pid, fill=(10, 10, 20), font=f, stroke_width=2, stroke_fill=(255, 255, 255))
    per_col = max(1, (H - 40) // 17)
    cols = int(math.ceil(len(legend_rows) / per_col))
    colw = 400
    sheet = Image.new("RGB", (W + cols * colw + 20, H), (236, 238, 244))
    sheet.paste(im, (0, 0))
    d = ImageDraw.Draw(sheet)
    d.text((W + 10, 10), "Parts (id, name, size x/y/z studs, colour hex)", fill=(20, 20, 30), font=_font(14))
    for i, (pid, name, hx, size) in enumerate(legend_rows):
        cx, cy = W + 10 + (i // per_col) * colw, 34 + (i % per_col) * 17
        d.rectangle((cx, cy + 2, cx + 12, cy + 14), fill=hx, outline=(40, 40, 50))
        d.text((cx + 18, cy), f"{pid} {name[:24]}  {size}  {hx.upper()}", fill=(20, 20, 30), font=_font(12))
    sheet.save(out)
