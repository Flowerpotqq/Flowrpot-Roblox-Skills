"""studkit: the flowrpotdevs molded-stud look as code.

A model is a part-based spec (JSON, "specVersion 3"): every part is a small mesh in its own
frame with a rest transform, a parent, a colour and a material; joints rotate parts about a
pivot. Roblox units (studs), +Y up, +Z forward. Rest transform = T(position) * Rz * Ry * Rx
(degrees, extrinsic X then Y then Z). A joint turns its part and everything under it about
`pivot` (rest space) and `axis`; a part's posed matrix is (parent delta * own joint) * rest.

What this module does, in the order a build uses it:
  strip_studs   removes studs an earlier pass baked into the meshes (so nothing is doubled)
  Style         the stud module, scaled to the creature (pitch from its height)
  add_studs     molded square studs on every flat face of every part that should carry them,
                minus the ones a neighbour hides, minus the ones a moving part would hit
  dust_block    fine motes and four-point sparkles around the feet and flanks, head clear
Helpers for per-model restyles (new_part, box, octagon_plate, reshape, mirror_x, recolour)
live here too. Only numpy is needed.
"""
from __future__ import annotations

import colorsys
import copy
import json
import math
import re
from dataclasses import dataclass, asdict
from pathlib import Path

import numpy as np

# --------------------------------------------------------------------------- spec io


def load(path) -> dict:
    spec = json.loads(Path(path).read_text(encoding="utf8"))
    for p in spec["parts"]:
        g = p["geometry"]
        p["_polygons"] = [list(f) for f in g["faces"]]  # strip_studs needs the original polygons
        g["faces"] = orient_outward(g["vertices"], triangulate(g["faces"]))
    order_parents(spec)
    return spec


def orient_outward(verts, faces):
    """Winds every triangle outward: neighbours agree across shared edges, then each connected
    piece is flipped if its signed volume is negative. Roblox culls back faces, so a part built
    from inward triangles shows its inside."""
    V = np.asarray(verts, float)
    F = [list(f) for f in faces]
    if not F:
        return F
    edge_tris = {}
    for t, f in enumerate(F):
        for i in range(3):
            a, b = f[i], f[(i + 1) % 3]
            edge_tris.setdefault((min(a, b), max(a, b)), []).append(t)
    seen = [False] * len(F)
    for start in range(len(F)):
        if seen[start]:
            continue
        seen[start] = True
        comp, stack = [start], [start]
        while stack:
            t = stack.pop()
            f = F[t]
            for i in range(3):
                a, b = f[i], f[(i + 1) % 3]
                for u in edge_tris[(min(a, b), max(a, b))]:
                    if seen[u]:
                        continue
                    g = F[u]
                    same = any(g[k] == a and g[(k + 1) % 3] == b for k in range(3))
                    if same:  # the neighbour runs the shared edge the same way: flip it
                        F[u] = [g[0], g[2], g[1]]
                    seen[u] = True
                    comp.append(u)
                    stack.append(u)
        vol = sum(float(np.dot(V[F[t][0]], np.cross(V[F[t][1]], V[F[t][2]]))) for t in comp)
        if vol < 0:
            for t in comp:
                F[t] = [F[t][0], F[t][2], F[t][1]]
    return F


def save(spec: dict, path) -> None:
    for p in spec["parts"]:
        p.pop("_polygons", None)
        p.pop("_strippedRelief", None)
    spec["partCount"] = len(spec["parts"])
    spec["triangleCount"] = sum(len(p["geometry"]["faces"]) for p in spec["parts"])
    spec["uniqueInstanceIds"] = [p["id"] for p in spec["parts"]]
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(spec, indent=1), encoding="utf8", newline="\n")


def triangulate(faces):
    """Fan-triangulates polygons (some specs store quads); triangles pass through."""
    out = []
    for f in faces:
        f = list(f)
        for k in range(1, len(f) - 1):
            out.append([f[0], f[k], f[k + 1]])
    return out


def order_parents(spec: dict) -> None:
    """Parents before children (the pose math walks the list once)."""
    by = {p["id"]: p for p in spec["parts"]}
    depth = {}

    def dep(pid):
        if pid not in depth:
            par = by[pid].get("parent")
            depth[pid] = 0 if par is None or par not in by else dep(par) + 1
        return depth[pid]

    spec["parts"].sort(key=lambda p: (dep(p["id"]), _num(p["id"])))


def _num(pid: str) -> float:
    digits = "".join(ch for ch in pid if ch.isdigit())
    return float(digits) if digits else 0.0


# --------------------------------------------------------------------------- pose math


def rest_rotation(rot_deg) -> np.ndarray:
    rx, ry, rz = (math.radians(v) for v in rot_deg)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    rxm = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    rym = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rzm = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return rzm @ rym @ rxm


def axis_angle(axis, deg) -> np.ndarray:
    a = np.asarray(axis, float)
    a = a / np.linalg.norm(a)
    t = math.radians(deg)
    k = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * k + (1 - math.cos(t)) * (k @ k)


def mat4(r=None, t=None) -> np.ndarray:
    m = np.eye(4)
    if r is not None:
        m[:3, :3] = r
    if t is not None:
        m[:3, 3] = t
    return m


class Rig:
    def __init__(self, spec: dict):
        self.spec = spec
        self.parts = spec["parts"]
        self.by_id = {p["id"]: p for p in self.parts}
        self.joints = {j["part"]: j for j in spec.get("joints", []) if j.get("part") in self.by_id}
        self.rest = {p["id"]: mat4(rest_rotation(p["rotationXYZ"]), p["position"]) for p in self.parts}
        self.verts = {p["id"]: np.asarray(p["geometry"]["vertices"], float) for p in self.parts}
        self.faces = {p["id"]: np.asarray(p["geometry"]["faces"], int).reshape(-1, 3) for p in self.parts}

    def deltas(self, angles: dict) -> dict:
        out = {}
        for p in self.parts:
            par = p.get("parent")
            d = out[par] if par in out else np.eye(4)
            j = self.joints.get(p["id"])
            deg = angles.get(p["id"], 0.0) if j else 0.0
            if deg:
                piv = np.asarray(j["pivot"], float)
                r = axis_angle(j["axis"], deg)
                d = d @ mat4(r, piv - r @ piv)
            out[p["id"]] = d
        return out

    def posed(self, angles: dict) -> dict:
        d = self.deltas(angles)
        return {k: d[k] @ self.rest[k] for k in d}

    def world(self, mats: dict, pid: str) -> np.ndarray:
        m = mats[pid]
        return self.verts[pid] @ m[:3, :3].T + m[:3, 3]

    def bounds(self, mats: dict, ids=None):
        pts = np.vstack([self.world(mats, k) for k in (ids or self.by_id)])
        return pts.min(0), pts.max(0)

    def driver(self, pid: str):
        """The nearest joint at or above a part (None: the part never moves against the root)."""
        p = self.by_id[pid]
        while p is not None:
            if p["id"] in self.joints:
                return p["id"]
            p = self.by_id.get(p.get("parent")) if p.get("parent") else None
        return None

    @staticmethod
    def smooth(u: float) -> float:
        u = min(1.0, max(0.0, u))
        return 3 * u * u - 2 * u * u * u

    def reveal_angles(self, t: float) -> dict:
        out = {}
        for k, j in self.joints.items():
            a0, a1 = j.get("restDegrees", 0.0), j.get("catchDegrees", 0.0)
            s, e = j.get("startSeconds", 0.0), j.get("durationSeconds", 0.0)
            h, r = j.get("holdSeconds", 0.0), j.get("returnSeconds", 0.0)
            if t < s + e:
                w = self.smooth((t - s) / e) if e > 0 else float(t >= s)
            elif t < s + e + h:
                w = 1.0
            else:
                w = 1.0 - (self.smooth((t - s - e - h) / r) if r > 0 else 1.0)
            out[k] = a0 + (a1 - a0) * w
        return out

    def catch_angles(self) -> dict:
        return {k: j.get("catchDegrees", 0.0) for k, j in self.joints.items()}

    def idle_angles(self, t: float) -> dict:
        out = {}
        for k, j in self.joints.items():
            amp, per = j.get("idleDegrees", 0.0), j.get("idlePeriodSeconds", 0.0)
            out[k] = j.get("restDegrees", 0.0)
            if amp and per:
                out[k] += amp * math.sin(2 * math.pi * t / per + math.radians(j.get("idlePhaseDegrees", 0.0)))
        return out

    def reveal_end(self) -> float:
        ends = [j.get("startSeconds", 0) + j.get("durationSeconds", 0) + j.get("holdSeconds", 0) + j.get("returnSeconds", 0)
                for j in self.joints.values()]
        return max(ends) if ends else 0.0

    def sweep_poses(self, step: float = 0.01) -> list:
        """Every pose a part can be seen in: rest, the open (catch) pose, the reveal at `step`,
        and one idle cycle. Moving parts must clear each other in all of them."""
        poses = [("as built", {}), ("open", self.catch_angles())]
        end = self.reveal_end()
        n = int(math.ceil(end / step)) if end > 0 else 0
        poses += [(f"reveal {end * k / n:.2f}s", self.reveal_angles(end * k / n)) for k in range(n + 1)] if n else []
        periods = [j.get("idlePeriodSeconds", 0) for j in self.joints.values() if j.get("idleDegrees")]
        if periods:
            cyc = max(periods)
            m = int(math.ceil(cyc / (step * 5)))
            poses += [(f"idle {cyc * k / m:.2f}s", self.idle_angles(cyc * k / m)) for k in range(m)]
        return poses


# --------------------------------------------------------------------------- the look


@dataclass
class Style:
    """The stud module. Anvilwing v4.3 (15 studs tall) used pitch 0.44, width 0.22, relief 0.06,
    top 0.62 and margin 0.1; for another creature every number scales with its pitch, and the
    pitch with its height (about 34 rows from the ground to the top), kept between 0.2 (smaller
    reads as noise in Roblox) and 0.5 (bigger reads as Lego bricks, not a molded finish)."""

    pitch: float = 0.44
    width_frac: float = 0.5  # stud width / pitch (brief: 45-55 %)
    relief_frac: float = 0.136  # relief / pitch (0.06 at 0.44: the top of the brief's 0.03-0.06)
    top: float = 0.62  # top square / foot square: a steep side catches light and shadow
    margin_frac: float = 0.227  # clear border to the face edge / pitch (0.1 at 0.44)
    fine: bool = False  # opt-in: a facet too small for a full stud gets a half-size row
    min_region: int = 2  # a face region gets studs only if at least this many fit (no stray singles)
    smooth_rims: bool = False  # opt-in: plate-like parts keep their edge faces smooth

    @classmethod
    def for_height(cls, height: float, pitch: float | None = None, **kw) -> "Style":
        p = pitch if pitch else round(min(0.5, max(0.2, height / 34.0)), 3)
        return cls(pitch=p, **kw)

    @property
    def width(self):
        return self.pitch * self.width_frac

    @property
    def relief(self):
        return self.pitch * self.relief_frac

    @property
    def margin(self):
        return self.pitch * self.margin_frac

    def half(self) -> "Style":
        return Style(self.pitch / 2, self.width_frac, self.relief_frac, self.top, self.margin_frac, False, self.min_region,
                     self.smooth_rims)


# Parts that never carry studs: glow, eyes and their sockets, the mouth, ivory tips, effect anchors.
NO_STUD_NAMES = ("eye", "glint", "lens", "pupil", "iris", "socket", "nostril", "mouth", "inner jaw", "tongue", "fang",
                 "tooth", "teeth", "beak", "claw", "toe", "nail", "talon", "terminal", "emitter", "glow", "vent pocket",
                 "gill vent")


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def studdable(p: dict) -> bool:
    opacity = p.get("opacity")
    if p.get("material") == "Neon" or (p.get("emission") or 0) > 0 or (opacity is not None and opacity < 0.99):
        return False
    if any(k in p["name"].lower() for k in NO_STUD_NAMES):
        return False
    _, _, v = colorsys.rgb_to_hsv(*hex_rgb(p.get("hex", "#808080")))
    return v > 0.16  # near-black parts are sockets, mouths and recesses


# --------------------------------------------------------------------------- strip old studs


def mr_seen(p) -> bool:
    return bool(p.get("_strippedRelief"))


def strip_studs(spec: dict) -> dict:
    """Removes studs from an earlier pass: baked relief (moldedRelief.baseVertexCount and
    basePolygonCount record the original mesh) and stand-alone stud parts. Returns counts."""
    baked = parts_removed = 0
    for p in spec["parts"]:
        mr = p.get("moldedRelief")
        if mr and mr.get("baseVertexCount"):
            g = p["geometry"]
            nv = int(mr["baseVertexCount"])
            polys = p.get("_polygons") or g["faces"]
            npoly = int(mr.get("basePolygonCount") or len(polys))
            base = [f for f in polys[:npoly] if max(f) < nv]
            g["vertices"] = g["vertices"][:nv]
            g["faces"] = orient_outward(g["vertices"], triangulate(base))
            p["_polygons"] = base
            p["_strippedRelief"] = True
            baked += int(mr.get("count", 0))
            p.pop("moldedRelief", None)
    # older outputs of this tool: studs appended last, 8 vertices and 12 triangles each
    per = (spec.get("studFinish") or {}).get("perPart") or {}
    for p in spec["parts"]:
        n = int(per.get(p["id"], 0))
        if n and not mr_seen(p):
            g = p["geometry"]
            g["vertices"] = g["vertices"][: len(g["vertices"]) - 8 * n]
            g["faces"] = [f for f in g["faces"][: len(g["faces"]) - 12 * n]]
            baked += n
    used = {j["part"] for j in spec.get("joints", [])}
    used |= {e.get("part") for e in spec.get("effects", [])}
    standalone = {p["id"] for p in spec["parts"]
                  if "stud" in p["name"].lower() and p["id"] not in used
                  and max(p.get("localDimensions", [1, 1, 1])) < 0.6}
    children = {p.get("parent") for p in spec["parts"]}
    standalone -= children
    if standalone:
        spec["parts"] = [p for p in spec["parts"] if p["id"] not in standalone]
        parts_removed = len(standalone)
    spec.pop("studFinish", None)
    return {"bakedStudsRemoved": baked, "studPartsRemoved": parts_removed}


# --------------------------------------------------------------------------- stud geometry


def stud_block(center, n, e1, e2, st: Style):
    """One molded stud: a square foot sunk 0.01 into the face, a narrower square top."""
    s, h, k = st.width / 2, st.relief, st.top
    verts = []
    for level, half in ((-0.01, s), (h, s * k)):
        for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(center + n * level + e1 * du * half + e2 * dv * half)
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    c = np.mean(verts, axis=0)
    faces = []
    for a, b, cc, d in quads:
        for tri in ((a, b, cc), (a, cc, d)):
            p0, p1, p2 = (verts[i] for i in tri)
            out = np.cross(p1 - p0, p2 - p0) @ ((p0 + p1 + p2) / 3 - c) > 0
            faces.append(list(tri) if out else [tri[0], tri[2], tri[1]])
    return verts, faces


def stud_tops(sites) -> np.ndarray:
    """Top centre and four top corners of each site's stud, (n, 5, 3)."""
    out = []
    for centre, nn, e1, e2, sty in sites:
        hw = sty.width / 2 * sty.top
        top = centre + nn * sty.relief
        out.append([top] + [top + e1 * du * hw + e2 * dv * hw for du, dv in ((-1, -1), (1, -1), (1, 1), (-1, 1))])
    return np.asarray(out, float).reshape(-1, 5, 3)


def _seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-12), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + ab * t)))


def _in_tris(p, tris2):
    for a, b, c in tris2:
        d = (b[1] - c[1]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[1] - c[1])
        if abs(d) < 1e-12:
            continue
        l1 = ((b[1] - c[1]) * (p[0] - c[0]) + (c[0] - b[0]) * (p[1] - c[1])) / d
        l2 = ((c[1] - a[1]) * (p[0] - c[0]) + (a[0] - c[0]) * (p[1] - c[1])) / d
        if l1 >= -1e-9 and l2 >= -1e-9 and l1 + l2 <= 1 + 1e-9:
            return True
    return False


def stud_sites(verts, faces, st: Style):
    """(centre, outward normal, e1, e2, style) of every stud that fits on a part's flat faces.

    Coplanar triangles form one face region. The grid runs along the region's longest border
    edge, centred, at one pitch; a stud stays only if its four corners lie inside the region and
    it keeps `margin` clear of every border edge (the part's outline stays crisp). A region too
    small for one full stud gets a half-size row instead (thin fittings, tips, leg facets)."""
    V, F = np.asarray(verts, float), np.asarray(faces, int).reshape(-1, 3)
    if len(F) == 0:
        return []
    groups = {}
    for f in F:  # triangles are wound outward (load / orient_outward), so the winding normal is outward
        p0, p1, p2 = V[f]
        nn = np.cross(p1 - p0, p2 - p0)
        a = np.linalg.norm(nn)
        if a < 1e-10:
            continue
        nn = nn / a
        key = (*np.round(nn, 2), round(float(nn @ p0), 2))
        groups.setdefault(key, []).append(f)
    # Opt-in (smooth_rims): a plate (thinnest side under 2.5 pitches and under 0.6 of the next)
    # keeps its rim faces smooth. Studs along a thin edge serrate the outline (critic r1 on the
    # Gryphon's stacked wing feathers: "a pile of separate bricks"), but the approved Anvilwing
    # keeps them: with this on it lost every stud on its feet and most on its muzzle sides.
    # The plate's thin direction is its principal axis of least spread (a tilted or tapered plate
    # is thin along no local axis).
    Vc = V - V.mean(0)
    _w, U = np.linalg.eigh(Vc.T @ Vc)
    ext = np.ptp(Vc @ U, axis=0)  # extents along the principal axes, least spread first
    thin_axis = U[:, 0]
    plate = st.smooth_rims and ext[0] <= 2.5 * st.pitch and ext[0] < 0.6 * float(ext[1])
    sites = []
    for tris in groups.values():
        tris = np.asarray(tris)
        q = V[tris[0]]
        nn = np.cross(q[1] - q[0], q[2] - q[0])
        nn = nn / np.linalg.norm(nn)
        if plate and abs(float(nn @ thin_axis)) < 0.3:
            continue
        edges = {}
        for t in tris:
            for i, j in ((0, 1), (1, 2), (2, 0)):
                e = (min(t[i], t[j]), max(t[i], t[j]))
                edges[e] = edges.get(e, 0) + 1
        border = [e for e, k in edges.items() if k == 1]
        if not border:
            continue
        a, b = max(border, key=lambda e: np.linalg.norm(V[e[1]] - V[e[0]]))
        e1 = V[b] - V[a]
        e1 = e1 - (e1 @ nn) * nn
        if np.linalg.norm(e1) < 1e-9:
            continue
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(nn, e1)
        origin = V[tris[0][0]]
        uv = {i: np.array([(V[i] - origin) @ e1, (V[i] - origin) @ e2]) for i in set(tris.reshape(-1))}
        tris2 = [(uv[t[0]], uv[t[1]], uv[t[2]]) for t in tris]
        segs = [(uv[i], uv[j]) for i, j in border]
        pts = np.array(list(uv.values()))
        lo, hi = pts.min(0), pts.max(0)

        def grid(sty, lo=lo, hi=hi, tris2=tris2, segs=segs, origin=origin, nn=nn, e1=e1, e2=e2):
            half, m = sty.width / 2, sty.margin
            axes = []
            for k in range(2):
                span = hi[k] - lo[k] - 2 * (m + half)
                n = int(math.floor(span / sty.pitch + 1e-6)) + 1 if span >= 0 else 0
                mid = (lo[k] + hi[k]) / 2
                axes.append([mid + (i - (n - 1) / 2) * sty.pitch for i in range(n)])
            found = []
            for cu in axes[0]:
                for cv in axes[1]:
                    p = np.array([cu, cv])
                    corners = [p + np.array([du, dv]) * half for du in (-1, 1) for dv in (-1, 1)]
                    if not all(_in_tris(c, tris2) for c in corners):
                        continue
                    if min(_seg_dist(p, s0, s1) for s0, s1 in segs) < m + half - 1e-6:
                        continue
                    found.append((origin + e1 * cu + e2 * cv, nn, e1, e2, sty))
            return found

        got = grid(st)
        if not got and st.fine:  # opt-in: a facet too small for the full stud gets the half-size row
            got = grid(st.half())
        if len(got) >= st.min_region:
            sites += got
    return sites


def winding(points: np.ndarray, v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Generalized winding number of each point against a closed triangle mesh (> 0.5: inside)."""
    a = v[f[:, 0]][None] - points[:, None]
    b = v[f[:, 1]][None] - points[:, None]
    c = v[f[:, 2]][None] - points[:, None]
    la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
    num = np.einsum("pij,pij->pi", a, np.cross(b, c))
    den = la * lb * lc + np.einsum("pij,pij->pi", a, b) * lc + np.einsum("pij,pij->pi", b, c) * la + np.einsum("pij,pij->pi", c, a) * lb
    return np.abs(np.arctan2(num, den).sum(1) / (2 * np.pi))


def surface_distance(points: np.ndarray, v: np.ndarray, f: np.ndarray) -> np.ndarray:
    """Exact distance from each point to a triangle mesh."""
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    ab, ac, bc = b - a, c - a, c - b
    n = np.cross(ab, ac)
    nn = np.maximum(np.einsum("ij,ij->i", n, n), 1e-18)
    d00, d01, d11 = np.einsum("ij,ij->i", ab, ab), np.einsum("ij,ij->i", ab, ac), np.einsum("ij,ij->i", ac, ac)
    den = np.maximum(d00 * d11 - d01 * d01, 1e-18)
    out = np.empty(len(points))
    for k, p in enumerate(points):
        t = np.einsum("ij,ij->i", p - a, n) / nn
        aq = p - n * t[:, None] - a
        d20, d21 = np.einsum("ij,ij->i", aq, ab), np.einsum("ij,ij->i", aq, ac)
        bv, cv = (d11 * d20 - d01 * d21) / den, (d00 * d21 - d01 * d20) / den
        inside = (bv >= 0) & (cv >= 0) & (bv + cv <= 1)
        dist = np.where(inside, np.abs(t) * np.sqrt(nn), np.inf)
        for s0, e in ((a, ab), (a, ac), (b, bc)):
            u = np.clip(np.einsum("ij,ij->i", p - s0, e) / np.maximum(np.einsum("ij,ij->i", e, e), 1e-18), 0, 1)
            dist = np.minimum(dist, np.linalg.norm(p - (s0 + e * u[:, None]), axis=1))
        out[k] = dist.min()
    return out


def _inside_fn(V, F):
    """Inside test for a part at rest: exact half-spaces when convex, else the winding number."""
    lo, hi = V.min(0), V.max(0)
    c = V.mean(0)
    planes = []
    for f in F:
        p0, p1, p2 = V[f]
        nn = np.cross(p1 - p0, p2 - p0)
        a = np.linalg.norm(nn)
        if a < 1e-10:
            continue
        nn /= a
        if nn @ (p0 - c) < 0:
            nn = -nn
        planes.append((nn, float(nn @ p0)))
    if not planes:
        return lambda q: False
    N = np.array([p[0] for p in planes])
    D = np.array([p[1] for p in planes])
    convex = bool(np.all(V @ N.T <= D[None] + 1e-4))

    def inside(q):
        if np.any(q < lo) or np.any(q > hi):
            return False
        if convex:
            return bool(np.all(N @ q <= D - 1e-4))
        return bool(winding(q[None], V, F)[0] > 0.5)

    return inside


# --------------------------------------------------------------------------- studs all over


def add_studs(spec: dict, st: Style, sweep_step: float = 0.01, log=print) -> dict:
    """Molded studs on every flat face of every studdable part (the creator: "The studs need to
    be all over the model, not just in some places"). Studs a neighbour hides at rest are left
    out, and so is any stud whose top comes within relief + 0.02 of a part that moves on another
    joint, in any pose of the rest / open / reveal / idle sweep, so nothing clips in motion."""
    rig = Rig(spec)
    mats = rig.posed({})
    world = {pid: rig.world(mats, pid) for pid in rig.by_id}
    ids = list(rig.by_id)
    tests = [_inside_fn(world[pid], rig.faces[pid]) for pid in ids]
    LO = np.array([world[k].min(0) for k in ids])
    HI = np.array([world[k].max(0) for k in ids])
    ground = LO[:, 1].min() + 0.08 * (HI[:, 1].max() - LO[:, 1].min())
    sites, hidden = {}, 0
    for p in spec["parts"]:
        if not studdable(p):
            continue
        pid, g = p["id"], p["geometry"]
        m = mats[pid]
        keep = []
        for site in stud_sites(g["vertices"], g["faces"], st):
            q = m[:3, :3] @ (site[0] + site[1] * min(0.03, site[4].relief / 2)) + m[:3, 3]
            if q[1] < site[4].relief or (q[1] < ground and (m[:3, :3] @ site[1])[1] < -0.7):
                hidden += 1
                continue
            near = np.nonzero(np.all((q >= LO) & (q <= HI), axis=1))[0]
            if any(ids[k] != pid and tests[k](q) for k in near):
                hidden += 1
                continue
            keep.append(site)
        sites[pid] = keep
    drop = motion_sweep(rig, sites, sweep_step)
    moved = int(sum(int(d.sum()) for d in drop.values()))
    counts, fine_parts = {}, {}
    for p in spec["parts"]:
        pid = p["id"]
        if pid not in sites:
            continue
        g = p["geometry"]
        nv0, nf0 = len(g["vertices"]), len(g["faces"])
        n_added = n_fine = 0
        for i, (centre, nn, e1, e2, sty) in enumerate(sites[pid]):
            if drop[pid][i]:
                continue
            sv, sf = stud_block(centre, nn, e1, e2, sty)
            base = len(g["vertices"])
            g["vertices"].extend([[round(float(x), 5) for x in v] for v in sv])
            g["faces"].extend([[base + k for k in f] for f in sf])
            n_added += 1
            n_fine += sty.pitch < st.pitch
        if n_added:
            counts[pid] = n_added
            if n_fine:
                fine_parts[pid] = n_fine
            # the same record the v6 libraries use, so a later pass can strip these studs again
            p["moldedRelief"] = {"count": n_added, "fineCount": n_fine, "baseVertexCount": nv0,
                                 "basePolygonCount": nf0, "pitchStuds": round(st.pitch, 4),
                                 "widthStuds": round(st.width, 4), "reliefStuds": round(st.relief, 4),
                                 "topFraction": st.top, "hostSurfaceHex": p.get("hex")}
    report = {
        "shape": "Molded square stud, same colour and material as its face",
        "count": sum(counts.values()), "studdedParts": len(counts),
        "partIds": sorted(counts, key=_num), "perPart": counts,
        "pitchStuds": st.pitch, "widthStuds": round(st.width, 4), "reliefStuds": round(st.relief, 4),
        "topFraction": st.top, "marginStuds": round(st.margin, 4),
        "fineStuds": int(sum(fine_parts.values())), "fineRowParts": fine_parts,
        "hiddenSitesLeftOut": hidden, "motionSitesLeftOut": moved,
        "motionClearanceStuds": round(st.relief + 0.02, 4), "sweepStepSeconds": sweep_step,
    }
    spec["studFinish"] = report
    log(f"studs: {report['count']} on {len(counts)} parts (pitch {st.pitch}, {report['fineStuds']} half-size on small facets); "
        f"left out {hidden} hidden and {moved} in a moving part's path")
    return report


def _boxes(rig: Rig, mats: dict, ids):
    """Per-part world vertices and their (n, 3) box corners for one pose."""
    world = {pid: rig.world(mats, pid) for pid in ids}
    lo = np.array([world[k].min(0) for k in ids])
    hi = np.array([world[k].max(0) for k in ids])
    return world, lo, hi


def motion_sweep(rig: Rig, sites: dict, step: float = 0.01) -> dict:
    """Per part, a mask of stud sites that a part moving relative to it comes within relief + 0.02
    of, in any pose of the sweep (a stud between two moving parts would scrape through the other)."""
    drop = {pid: np.zeros(len(s), bool) for pid, s in sites.items()}
    if not rig.joints:
        return drop
    ids = list(rig.by_id)
    pos = {k: i for i, k in enumerate(ids)}
    tops = {pid: stud_tops(s) for pid, s in sites.items() if s}
    clears = {pid: np.repeat(np.array([x[4].relief + 0.02 for x in s]), 5) for pid, s in sites.items() if s}
    for _label, ang in rig.sweep_poses(step):
        dl = rig.deltas(ang)
        D = np.array([dl[k] for k in ids])
        mats = {k: dl[k] @ rig.rest[k] for k in ids}
        world, lo, hi = _boxes(rig, mats, ids)
        for a, local in tops.items():
            alive = ~drop[a]
            if not alive.any():
                continue
            m = mats[a]
            pts = local @ m[:3, :3].T + m[:3, 3]
            clear = float(clears[a].max())
            plo, phi = pts.reshape(-1, 3).min(0), pts.reshape(-1, 3).max(0)
            # only parts that have moved relative to this one (as built, every delta is identity)
            other = np.any(np.abs(D - D[pos[a]]) > 1e-6, axis=(1, 2))
            near = other & np.all(lo - clear <= phi, axis=1) & np.all(hi + clear >= plo, axis=1)
            for bi in np.nonzero(near)[0]:
                b = ids[bi]
                alive = ~drop[a]
                lo_b, hi_b = lo[bi] - clear, hi[bi] + clear
                idx = np.nonzero(alive & np.any(np.all((pts > lo_b) & (pts < hi_b), axis=2), axis=1))[0]
                if len(idx) == 0:
                    continue
                q = pts[idx].reshape(-1, 3)
                cq = clears[a].reshape(-1, 5)[idx].reshape(-1)
                vb, fb = world[b], rig.faces[b]
                hit = winding(q, vb, fb) > 0.5
                rest = ~hit
                if rest.any():
                    hit[rest] = surface_distance(q[rest], vb, fb) < cq[rest]
                drop[a][idx[hit.reshape(-1, 5).any(1)]] = True
    return drop


def _overlap_depth(va, fa, vb, fb, chunk=1500):
    """How deep the vertices of each part go into the other (0 if they do not). Every vertex in
    the other's box is tested, in chunks (subsampling skipped base vertices once studs were added)."""
    deepest = 0.0
    for vx, fx, vy in ((va, fa, vb), (vb, fb, va)):
        lo, hi = vx.min(0), vx.max(0)
        pts = vy[np.all((vy > lo) & (vy < hi), axis=1)]
        for k in range(0, len(pts), chunk):
            q = pts[k:k + chunk]
            q = q[winding(q, vx, fx) > 0.5]
            if len(q):
                deepest = max(deepest, float(surface_distance(q, vx, fx).max()))
    return deepest


def contact_report(spec: dict, step: float = 0.03, tolerance: float = 0.02, log=print) -> list:
    """Clip check over the whole sweep: for every pair of parts on different joints, how much
    deeper it goes into each other than in the open pose (designed overlaps, such as a spar set
    into its membrane, are in the open pose too and are allowed). Studs are part of the meshes,
    so a stud that scrapes shows up here. Returns (part, part, extra depth, pose), worst first."""
    rig = Rig(spec)
    ids = list(rig.by_id)
    base_world, _blo, _bhi = _boxes(rig, rig.posed(rig.catch_angles()), ids)
    allowed, worst = {}, {}
    poses = rig.sweep_poses(step)
    for label, ang in poses:
        dl = rig.deltas(ang)
        D = np.array([dl[k] for k in ids])
        world, lo, hi = _boxes(rig, {k: dl[k] @ rig.rest[k] for k in ids}, ids)
        for i, a in enumerate(ids):
            moved = np.any(np.abs(D[i + 1:] - D[i]) > 1e-6, axis=(1, 2))
            cand = np.nonzero(moved & np.all(lo[i + 1:] <= hi[i], axis=1) & np.all(hi[i + 1:] >= lo[i], axis=1))[0] + i + 1
            for j in cand:
                b = ids[j]
                d = _overlap_depth(world[a], rig.faces[a], world[b], rig.faces[b])
                if d <= tolerance:
                    continue
                key = (a, b)
                if key not in allowed:
                    allowed[key] = _overlap_depth(base_world[a], rig.faces[a], base_world[b], rig.faces[b])
                extra = d - allowed[key]
                if extra > tolerance and extra > worst.get(key, (0.0, ""))[0]:
                    worst[key] = (round(extra, 3), label)
    out = [(rig.by_id[a]["name"], rig.by_id[b]["name"], d, lab)
           for (a, b), (d, lab) in sorted(worst.items(), key=lambda kv: -kv[1][0])]
    log(f"clip check: {len(poses)} poses, {len(out)} pairs go deeper than in the open pose")
    return out



# --------------------------------------------------------------------------- dust


def dust_block(spec: dict, colours=None, burst_at: float | None = None) -> dict:
    """Fine motes and a few four-point sparkles around the feet and flanks, the head clear.
    Rate from the Anvilwing brief: 6-10 motes/s in all, an 8-12 mote burst as the reveal opens.
    Size and lifetime were raised after Studio showed the brief's 0.16-stud, 0.45-0.85 s motes
    could not be seen at all (Anvilwing v4.3, daylight sky): 0.32 studs and 0.7-1.2 s on a
    15-stud model. Colours default to a light and a deep tone of the model's accent hue, so a
    mote reads against a pale sky and against a dark body."""
    rig = Rig(spec)
    mats = rig.posed({})
    lo, hi = rig.bounds(mats)
    height = hi[1] - lo[1]
    feet = []
    for pid in rig.by_id:
        w = rig.world(mats, pid)
        if w[:, 1].min() < lo[1] + 0.06 * height:
            feet.append((pid, w.mean(0)))
    feet.sort(key=lambda f: -abs(f[1][0]) - abs(f[1][2]) * 0.1)
    feet = feet[:4] or [(rig.parts[0]["id"], np.array([0, lo[1], 0]))]
    body = max(rig.by_id, key=lambda k: np.prod(np.ptp(rig.world(mats, k), axis=0)))
    bw = rig.world(mats, body)
    em = []

    def add(kind, part, pos, rate, burst):
        em.append({"id": f"D{len(em) + 1:02d}", "kind": kind, "part": part,
                   "restPosition": [round(float(x), 4) for x in pos], "rate": rate, "burst": burst})

    out_step = max(0.25 * height / 12, 0.3)
    for pid, c in feet:
        side = math.copysign(1.0, c[0]) if abs(c[0]) > 1e-3 else 1.0
        add("mote", pid, (c[0] + side * out_step, lo[1] + 0.02 * height, c[2]), 1.0, 2)
    for pid, c in feet:
        side = math.copysign(1.0, c[0]) if abs(c[0]) > 1e-3 else 1.0
        add("sparkle", pid, (c[0] + side * out_step * 0.8, lo[1] + 0.04 * height, c[2] + out_step), 0.3, 1 if c[2] >= 0 else 0)
    gap = 0.1 * height / 12
    for s in (-1, 1):  # below the flanks, just outside the body
        x = bw[:, 0].max() + gap if s > 0 else bw[:, 0].min() - gap
        add("mote", body, (x, bw[:, 1].min() + 0.1 * np.ptp(bw[:, 1]), bw[:, 2].mean()), 0.8, 0)
    total = sum(e["rate"] for e in em)
    k = 7.4 / total
    for e in em:
        e["rate"] = round(e["rate"] * k, 3)
    burst = sum(e["burst"] for e in em)
    while burst < 10:
        min(em, key=lambda e: e["burst"])["burst"] += 1
        burst += 1
    while burst > 12:
        max(em, key=lambda e: e["burst"])["burst"] -= 1
        burst -= 1
    scale = max(height / 15.0, 0.25)
    life, speed, lift = (0.7, 1.2), (0.6 * scale, 1.6 * scale), 0.6 * scale
    rise = speed[1] * life[1] + 0.5 * lift * life[1] ** 2
    if colours is None:
        colours = _accent_dust(spec)
    if burst_at is None:
        # only joints that open in the reveal: an idle-only joint (a swaying tail) has start 0
        starts = [j.get("startSeconds", 0) for j in spec.get("joints", [])
                  if j.get("catchDegrees", 0) != j.get("restDegrees", 0)]
        burst_at = min(starts) if starts else 0.0
    return {
        "motif": "Fine motes and four-point sparkles around the feet and flanks; the head stays clear",
        "moteColors": colours[0], "sparkleColors": colours[1],
        "lifetimeSeconds": list(life), "speedStudsPerSecond": [round(x, 3) for x in speed],
        "liftStudsPerSecondSquared": round(lift, 3), "drag": 1.5, "spreadDegrees": 55,
        "moteSizeStuds": round(0.32 * scale, 3), "sparkleSizeStuds": round(0.6 * scale, 3),
        "burstAtSeconds": burst_at, "burstCount": burst, "totalRatePerSecond": round(sum(e["rate"] for e in em), 3),
        "maxRiseStuds": round(rise, 3), "headClearStuds": round(float(hi[1] - (max(e["restPosition"][1] for e in em) + rise)), 3),
        "emitters": em,
    }


def _accent_dust(spec):
    best = None
    for p in spec["parts"]:
        r, g, b = hex_rgb(p.get("hex", "#808080"))
        h, s, v = colorsys.rgb_to_hsv(r, g, b)
        if s > 0.35 and v > 0.4 and (best is None or s * v > best[0]):
            best = (s * v, h)
    h = best[1] if best else 0.75

    def hx(h, s, v):
        return "#%02X%02X%02X" % tuple(round(x * 255) for x in colorsys.hsv_to_rgb(h, s, v))

    return [hx(h, 0.4, 0.96), hx(h, 0.75, 0.72)], [hx(h, 0.08, 1.0), hx(h, 0.5, 1.0)]


# --------------------------------------------------------------------------- restyle helpers


def box(dims, bevel=None):
    """A bevelled box centred on the origin: 24 vertices, 44 triangles (flat faces + chamfers)."""
    hx, hy, hz = (d / 2 for d in dims)
    b = bevel if bevel is not None else min(0.08, 0.12 * min(dims))
    b = min(b, 0.45 * min(dims))
    verts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                verts += [(sx * (hx - b), sy * (hy - b), sz * hz), (sx * (hx - b), sy * hy, sz * (hz - b)), (sx * hx, sy * (hy - b), sz * (hz - b))]
    return _hull(verts)


def prism(poly, depth, bevel=0.06):
    """A convex outline (list of (y, z)) extruded `depth` along x, with a chamfer on both caps."""
    poly = [np.asarray(p, float) for p in poly]
    c = np.mean(poly, axis=0)
    inset = [c + (p - c) * max(0.0, 1 - bevel / max(np.linalg.norm(p - c), 1e-9)) for p in poly]
    hx = depth / 2
    verts = [(-hx, *p) for p in inset] + [(-hx + bevel, *p) for p in poly] + [(hx - bevel, *p) for p in poly] + [(hx, *p) for p in inset]
    return _hull(verts)


def octagon_plate(depth, height, width, cut=None, bevel=0.06):
    """A shallow octagonal armour plate (depth along local x). Critic lesson: square shoulder
    and hip shields read as "loose cubes"; broad octagons that hug the body read as armour."""
    cut = cut if cut is not None else 0.22 * min(height, width)
    hy, hz = height / 2, width / 2
    poly = [(-hy, -hz + cut), (-hy, hz - cut), (-hy + cut, hz), (hy - cut, hz), (hy, hz - cut), (hy, -hz + cut), (hy - cut, -hz), (-hy + cut, -hz)]
    return prism(poly, depth, bevel)


def _hull(points):
    """Convex hull of a small point set as (vertices, outward triangles)."""
    P = np.unique(np.round(np.asarray(points, float), 6), axis=0)
    c = P.mean(0)
    faces = set()
    n = len(P)
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                nn = np.cross(P[j] - P[i], P[k] - P[i])
                a = np.linalg.norm(nn)
                if a < 1e-9:
                    continue
                nn /= a
                d = (P - P[i]) @ nn
                if np.all(d <= 1e-6):
                    tri = (i, j, k)
                elif np.all(d >= -1e-6):
                    tri = (i, k, j)
                else:
                    continue
                faces.add(tri)
    # merge coplanar duplicates: keep one triangulation per plane via a fan over its hull
    planes = {}
    for t in faces:
        p0, p1, p2 = P[list(t)]
        nn = np.cross(p1 - p0, p2 - p0)
        nn /= np.linalg.norm(nn)
        key = (*np.round(nn, 4), round(float(nn @ p0), 4))
        planes.setdefault(key, (nn, set()))[1].update(t)
    out = []
    for nn, idx in planes.values():
        idx = list(idx)
        q = P[idx]
        qc = q.mean(0)
        e1 = q[0] - qc
        if np.linalg.norm(e1) < 1e-9:
            e1 = q[1] - qc
        e1 /= np.linalg.norm(e1)
        e2 = np.cross(nn, e1)
        ang = np.arctan2((q - qc) @ e2, (q - qc) @ e1)
        ring = [idx[i] for i in np.argsort(ang)]
        for k in range(1, len(ring) - 1):
            out.append([ring[0], ring[k], ring[k + 1]])
    del c
    return [[round(float(x), 5) for x in p] for p in P], out


def new_part(pid, name, parent, hexcol, position, rotation, geometry, material="SmoothPlastic", emission=0.0):
    verts, faces = geometry
    v = np.asarray(verts, float)
    return {"id": pid, "name": name, "parent": parent, "position": [round(float(x), 5) for x in position],
            "rotationXYZ": [float(x) for x in rotation], "hex": hexcol, "emission": emission, "material": material,
            "geometry": {"vertices": [list(map(float, p)) for p in verts], "faces": [list(f) for f in faces]},
            "localDimensions": [round(float(x), 5) for x in np.ptp(v, axis=0)], "roughness": 0.5, "metalness": 0.0, "opacity": 1}


def reshape(part, geometry, position=None, rotation=None):
    verts, faces = geometry
    part["geometry"] = {"vertices": [list(map(float, p)) for p in verts], "faces": [list(f) for f in faces]}
    part["localDimensions"] = [round(float(x), 5) for x in np.ptp(np.asarray(verts, float), axis=0)]
    part.pop("moldedRelief", None)
    if position is not None:
        part["position"] = [float(x) for x in position]
    if rotation is not None:
        part["rotationXYZ"] = [float(x) for x in rotation]


def mirror_x(part, pid, name):
    """The left twin of a right part: position and rotation mirrored across x = 0."""
    m = copy.deepcopy(part)
    m["id"], m["name"] = pid, name
    m["position"][0] = -m["position"][0]
    rx, ry, rz = m["rotationXYZ"]
    m["rotationXYZ"] = [rx, -ry, -rz]
    # world twin = M (R v + t) = (M R M)(M v) + M t with M = flip x: flip the local x too and
    # reverse the winding, so asymmetric shapes (a leaning horn) mirror correctly
    g = m["geometry"]
    g["vertices"] = [[-v[0], v[1], v[2]] for v in g["vertices"]]
    g["faces"] = [[f[0]] + list(reversed(f[1:])) for f in g["faces"]]
    m.pop("moldedRelief", None)
    return m


def recolour(spec, mapping: dict) -> int:
    """mapping: old hex (any case) or part-name keyword -> new hex. Returns parts changed."""
    low = {k.lower(): v for k, v in mapping.items()}
    n = 0
    for p in spec["parts"]:
        new = low.get(p.get("hex", "").lower())
        if new is None:
            for k, v in low.items():
                if not k.startswith("#") and k in p["name"].lower():
                    new = v
                    break
        if new:
            p["hex"] = new
            n += 1
    return n


def style_dict(st: Style) -> dict:
    d = asdict(st)
    d.update(width=st.width, relief=st.relief, margin=st.margin)
    return d


# --------------------------------------------------------------------------- rig for animation
# Every model carries its rig as data (rig.json), so an animation tool can move any model
# without knowing it: find bones by role and side, turn each about its axis.

ROLE_WORDS = (  # first role whose word starts a word of the name wins; order matters
    ("eyelid", ("eyelid", "lid", "blink")),
    ("jaw", ("jaw", "mandible")),
    ("eye", ("eye", "pupil", "iris")),
    ("wing", ("wing",)),
    ("tail", ("tail",)),
    ("neck", ("neck",)),
    ("head", ("head", "skull", "snout", "muzzle", "crest", "horn")),
    ("leg", ("leg", "thigh", "shin", "knee", "hip", "foot", "feet", "paw", "hoof", "ankle", "toe")),
    ("arm", ("arm", "forearm", "shoulder", "elbow", "hand", "wrist", "finger")),
    ("ear", ("ear",)),
    ("fin", ("fin", "flipper")),
    ("antenna", ("antenna", "feeler")),
)
RIDE_ALONG = ("plate", "shield", "glow", "seam", "spike", "scale", "stud", "band", "trim")  # decor that rides on a limb
MOVABLE_ROLES = ("leg", "arm", "neck", "head", "jaw", "eyelid", "ear", "tail", "wing", "fin", "antenna")


def name_words(name: str) -> list:
    return [w for w in re.split(r"[^a-z0-9]+", name.lower()) if w]


def role_of(name: str) -> str:
    ws = name_words(name)
    for role, keys in ROLE_WORDS:
        if any(w.startswith(k) for w in ws for k in keys):
            return role
    return "body"


def side_of(name: str, x: float = 0.0) -> str:
    ws = name_words(name)
    if "l" in ws or "left" in ws:
        return "L"
    if "r" in ws or "right" in ws:
        return "R"
    return "L" if x > 0.05 else ("R" if x < -0.05 else "")


def rig_manifest(spec: dict, rig: "Rig | None" = None) -> dict:
    """The model's rig as plain data: one bone per joint plus Root, each with its role, side,
    parent, pivot, axis, angles and the parts it carries; the reveal and idle as clips; and the
    parts that look movable (legs, neck, head ...) but have no joint yet."""
    rig = rig or Rig(spec)
    by = rig.by_id
    mats = rig.posed({})
    lo, hi = rig.bounds(mats)
    group = {p["id"]: rig.driver(p["id"]) or "root" for p in spec["parts"]}

    def depth(pid):
        d, p = 0, by[pid]
        while p.get("parent"):
            p = by[p["parent"]]
            d += 1
        return d

    info = {}
    for jid, j in rig.joints.items():
        par = by[jid].get("parent")
        pgrp = group[par] if par else "root"
        members = [p for p in spec["parts"] if group[p["id"]] == jid]
        role = j.get("role")
        if not role:
            role = role_of(by[jid]["name"])
            if role == "body":
                votes = {}
                for p in members:
                    r = role_of(p["name"])
                    if r != "body":
                        votes[r] = votes.get(r, 0) + 1
                role = max(votes, key=votes.get) if votes else "body"
        info[jid] = {"role": role, "side": j.get("side") or side_of(by[jid]["name"], float(j["pivot"][0])),
                     "parentGroup": pgrp, "depth": depth(jid), "members": members}
    # chains: bones of one role and side linked parent to child (hip -> knee -> ankle, neck 1 -> 2 -> 3).
    # Names: Role[chain][.Side][.segment], chains numbered front to back, unless the joint names its bone
    # ("bone" in the plan). Each bone also carries "chain" and "segment" for code that walks a chain.
    def key_of(jid):
        return info[jid]["role"], info[jid]["side"]

    roots = {}
    for jid in info:
        par = info[jid]["parentGroup"]
        if par == "root" or key_of(par) != key_of(jid):
            roots.setdefault(key_of(jid), []).append(jid)
    kids = {}
    for jid in info:
        kids.setdefault(info[jid]["parentGroup"], []).append(jid)
    names = {"root": "Root"}
    for (role, side), rs in roots.items():
        rs.sort(key=lambda k: (-float(rig.joints[k]["pivot"][2]), -float(rig.joints[k]["pivot"][1]), _num(k)))
        chains = []
        for r0 in rs:
            seq, stack = [], [r0]
            while stack:
                cur = stack.pop(0)
                seq.append(cur)
                stack += sorted((c for c in kids.get(cur, []) if key_of(c) == (role, side)), key=_num)
            chains.append(seq)
        for c, seq in enumerate(chains, 1):
            for s, jid in enumerate(seq, 1):
                auto = (role.capitalize() + (str(c) if len(chains) > 1 else "") + (f".{side}" if side else "")
                        + (f".{s}" if len(seq) > 1 else ""))
                names[jid] = rig.joints[jid].get("bone") or auto
                info[jid]["chain"], info[jid]["segment"] = c, s
    seen = {}
    for k in list(names):
        seen[names[k]] = seen.get(names[k], 0) + 1
        if seen[names[k]] > 1:
            names[k] = f"{names[k]}~{seen[names[k]]}"

    def vec(a):
        return [round(float(x), 4) for x in a]

    bones = [{"name": "Root", "role": "root", "side": "", "chain": 0, "segment": 0, "joint": None, "parent": None,
              "pivot": vec([(lo[0] + hi[0]) / 2, lo[1], (lo[2] + hi[2]) / 2]), "axis": [0.0, 1.0, 0.0],
              "parts": [p["id"] for p in spec["parts"] if group[p["id"]] == "root"]}]
    order = sorted(info, key=lambda k: (info[k]["depth"], _num(k)))
    for jid in order:
        j, d = rig.joints[jid], info[jid]
        ax = np.asarray(j["axis"], float)
        ax = ax / (np.linalg.norm(ax) or 1.0)
        bones.append({"name": names[jid], "role": d["role"], "side": d["side"], "chain": d["chain"], "segment": d["segment"],
                      "joint": jid,
                      "jointPartName": by[jid]["name"], "parent": names[d["parentGroup"]],
                      "pivot": vec(j["pivot"]), "axis": vec(ax),
                      "restDegrees": float(j.get("restDegrees", 0.0)), "openDegrees": float(j.get("catchDegrees", 0.0)),
                      "parts": [p["id"] for p in d["members"]]})
    pairs = {}
    for b in bones[1:]:
        if b["side"] in ("L", "R"):
            other = "R" if b["side"] == "L" else "L"
            twin = next((c["name"] for c in bones if c["role"] == b["role"] and c["side"] == other
                         and c["chain"] == b["chain"] and c["segment"] == b["segment"]), None)
            if twin:
                pairs[b["name"]] = twin
    for b in bones:
        b["mirror"] = pairs.get(b["name"])
    # clips: the reveal as keys (smoothstep between keys), the idle as sines
    reveal, idle = {}, {}
    for jid in order:
        j = rig.joints[jid]
        a0, a1 = float(j.get("restDegrees", 0.0)), float(j.get("catchDegrees", 0.0))
        s, e, h, r = (float(j.get(k, 0.0)) for k in ("startSeconds", "durationSeconds", "holdSeconds", "returnSeconds"))
        if a0 != a1:
            reveal[names[jid]] = [[0.0, a0], [s, a0], [s + e, a1], [s + e + h, a1], [s + e + h + r, a0]]
        if j.get("idleDegrees") and j.get("idlePeriodSeconds"):
            idle[names[jid]] = {"base": a0, "amplitude": float(j["idleDegrees"]),
                                "periodSeconds": float(j["idlePeriodSeconds"]), "phaseDegrees": float(j.get("idlePhaseDegrees", 0.0))}
    not_jointed = {}
    for p in spec["parts"]:
        if group[p["id"]] != "root":
            continue
        r = role_of(p["name"])
        rides = any(w.startswith(k) for w in name_words(p["name"]) for k in RIDE_ALONG)
        if r in MOVABLE_ROLES and not rides and p.get("material") != "Neon":
            not_jointed.setdefault(r, []).append(p["name"])
    moving = ", ".join(b["name"] for b in bones[1:]) or "none"
    todo = "; ".join(f"{r} ({len(v)} parts)" for r, v in not_jointed.items())
    return {
        "format": "flowrpot-rig/1",
        "model": spec.get("species") or spec.get("name") or "model",
        "coordinates": "Roblox studs: +Y up, +Z the model's front, +X the model's left. Pivots and axes are in the as-built pose",
        "rotation": "A bone turns about its axis through its pivot, in degrees by the right-hand rule, measured from the "
                    "as-built pose (0). Children turn with their parent. restDegrees is the pose the game shows",
        "bones": bones,
        "clips": {"reveal": {"interpolation": "smoothstep between keys", "seconds": rig.reveal_end(), "tracks": reveal},
                  "idle": {"interpolation": "sine: base + amplitude * sin(2 pi t / period + phase)", "tracks": idle}},
        "notJointed": not_jointed,
        "summary": f"{len(bones) - 1} moving bones under Root: {moving}." + (f" Movable-looking parts with no joint yet: {todo}." if todo else ""),
    }


def write_rig(spec: dict, path, rig: "Rig | None" = None) -> dict:
    m = rig_manifest(spec, rig)
    Path(path).write_text(json.dumps(m, indent=1), encoding="utf-8", newline="\n")
    return m
