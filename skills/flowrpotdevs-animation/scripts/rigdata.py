"""Shared by words.py and make_action.py: a rig.json (flowrpot-rig/1) and its ranges.md read as data.

No model is named here. Everything comes from the rig: a bone's role, side, chain and segment; its pivot and axis;
its tip (where it points); the clean range from ranges.md. Directions are resolved per bone from the maths:

    tip velocity of a positive turn = axis x (tip - pivot)       (right-hand rule; +Y up, +Z front, +X the creature's left)
    sign of a direction d for the bone = sign(dot(axis x (tip - pivot), d))

A bone answers a direction only if the angle between that velocity and the direction is under about 70 degrees.
"""
import json
import math
import re
from pathlib import Path

import numpy as np

SKIP = {"root", "eyelid", "eye", "prop"}          # never animated by a word: eyes painted in or hidden lids, held props
GROUPS = {"head": ["head"], "neck": ["neck"], "jaw": ["jaw"], "arm": ["arm"], "leg": ["leg"], "wing": ["wing", "fin"],
          "ear": ["ear", "antenna"], "tail": ["tail"], "brow": ["brow"]}
# a bone NAME word that fixes a role the rig's own `role` got wrong (a biped's "Upper arm" tagged leg, "Ear base" tagged wing)
NAME_ROLE = {"ear": "ear", "fist": "arm", "hand": "arm", "arm": "arm", "shoulder": "arm", "stone": "prop", "orb": "prop",
             "brow": "brow", "jaw": "jaw", "tail": "tail", "neck": "neck"}
# where a bone points when it has no child pivot to point at (offset from its pivot; x is multiplied by the side: +1 L, -1 R)
DEFAULT_TIP = {"head": (0, .3, 1), "neck": (0, .8, .6), "jaw": (0, -.3, 1), "brow": (0, .2, 1), "arm": (0, -1, .3),
               "leg": (0, -.2, 1), "wing": (1, .3, 0), "fin": (1, .3, 0), "ear": (.3, 1, 0), "antenna": (.3, 1, 0),
               "tail": (0, 0, -1)}
OPEN_DIR = {"jaw": "down", "wing": "outward", "fin": "outward", "ear": "outward", "arm": "outward", "leg": "outward",
            "brow": "up", "head": "up", "neck": "up", "tail": "outward"}
COS_MIN = 0.34            # a bone answers a direction if cos(angle between its tip velocity and the direction) >= this
MIN_DEG = 1.5             # a response smaller than this (at share 1) is "no room"
USE = 0.9                 # amplitude = share x clean limit x 0.9
# Reach by role (degrees each way from rest): the generator may use at least this much. Clean ranges in ranges.md are
# measured with "any cube inside another bone" and come out a few degrees wide, so a clip built inside them barely
# moves. The clip check now counts only overlap that shows (at most GATE cubes visible per bone), so the generator
# may reach this far and the check, not the table, decides. Knees and elbows keep their measured range.
REACH = {"hip": 25.0, "shoulder": 25.0, "tail": 20.0, "neck": 20.0, "head": 20.0}


def widen(rig, ranges):
    """{bone: (lo, hi)} widened to REACH by role: a leg or arm bone next to the root is a hip or shoulder; tail, neck and
    head links by their role. Returns (ranges, {bone: (old, new)})."""
    out, changed = dict(ranges), {}
    for n, b in rig.bones.items():
        role = b.role
        key = ("hip" if role == "leg" else "shoulder" if role == "arm" else None) if b.depth == 1 else None
        key = key or (role if role in ("tail", "neck", "head") else None)
        if key is None:
            continue
        lo, hi = ranges.get(n, (b.rest, b.rest))
        new = (min(lo, b.rest - REACH[key]), max(hi, b.rest + REACH[key]))
        if new != (lo, hi):
            out[n], changed[n] = new, ((lo, hi), new)
    return out, changed


class Bone:
    def __init__(self, d):
        self.name = d["name"]
        self.raw_role = d.get("role", "body")
        self.role = self.raw_role
        self.side = d.get("side", "") or ""
        self.parent = d.get("parent")
        self.pivot = np.array(d["pivot"], float)
        a = np.array(d.get("axis", [1, 0, 0]), float)
        self.axis = a / (np.linalg.norm(a) or 1)
        self.rest = float(d.get("restDegrees", 0.0) or 0.0)
        self.joint_part = d.get("jointPartName") or self.name
        self.hide_at_rest = bool(d.get("hideAtRest"))
        lim = d.get("planLimits") or {}
        self.scale_range = lim.get("scaleRange") if lim.get("control") == "scale" else None   # no hinge: a code layer
        self.children = []
        self.depth = 1            # position in its own role chain (1 = chain root)
        self.chain = self.name    # name of the chain's root bone
        self.tree_depth = 0       # number of ancestors under Root

    @property
    def side_sign(self):
        if self.side == "L":
            return 1.0
        if self.side == "R":
            return -1.0
        return 1.0 if self.pivot[0] > 0.05 else (-1.0 if self.pivot[0] < -0.05 else 0.0)


class Rig:
    def __init__(self, path_or_data, height=None):
        data = path_or_data if isinstance(path_or_data, dict) else json.loads(Path(path_or_data).read_text(encoding="utf-8-sig"))
        if data.get("format") != "flowrpot-rig/1":
            raise ValueError("not a flowrpot-rig/1 file")
        self.data, self.model = data, data.get("model", "model")
        self.bones, self.order = {}, []
        for d in data["bones"]:
            b = Bone(d)
            self.bones[b.name] = b
            self.order.append(b.name)
        self.root = next(n for n in self.order if self.bones[n].parent is None)
        for b in self.bones.values():
            if b.parent in self.bones:
                self.bones[b.parent].children.append(b.name)
        self._refine_roles()
        for n in [self.root] + self.descendants(self.root):   # parents before children
            self._depths(self.bones[n])
        self._rest_fk()
        ys = [b.pivot[1] for b in self.bones.values()]
        self.height = float(height) if height else 1.12 * max(ys)

    # ---- roles, chains, depths
    def _refine_roles(self):
        for n in self.order:
            b = self.bones[n]
            if b.parent is None:
                b.role = "root"
                continue
            if b.scale_range is not None:                     # a scaled part (a cheek puff) is never turned (1.3)
                b.role = "scale"
                continue
            hit = next((NAME_ROLE[w] for w in re.findall(r"[a-z]+", n.lower()) if w in NAME_ROLE), None)
            if hit:
                b.role = hit
        for n in self.order:                                  # a child with its parent's raw role takes the parent's refined role
            b, p = self.bones[n], self.bones.get(self.bones[n].parent)
            if p and p.parent is not None and b.raw_role == p.raw_role and b.role == b.raw_role and p.role != p.raw_role:
                b.role = p.role

    def _depths(self, b):
        p = self.bones.get(b.parent)
        b.tree_depth = sum(1 for _ in self.ancestors(b.name))
        if p and p.parent is not None and p.role == b.role and p.side == b.side:
            b.depth, b.chain = p.depth + 1, p.chain
        else:
            b.depth, b.chain = 1, b.name

    def _rest_fk(self):
        """Every bone's pivot and axis in the REST pose (restDegrees applied), so directions are judged where the creature
        stands: a wing's as-built pose may be open while its rest is folded 76 degrees."""
        M = {}
        for n in [self.root] + self.descendants(self.root):
            b = self.bones[n]
            Mp = M[b.parent] if b.parent in M else np.eye(4)
            b.pw = Mp[:3, :3] @ b.pivot + Mp[:3, 3]
            b.aw = Mp[:3, :3] @ b.axis
            b.Rp = Mp[:3, :3]
            D = np.eye(4)
            if b.rest and b.parent is not None:
                R = rot3(b.axis, b.rest)
                D[:3, :3], D[:3, 3] = R, b.pivot - R @ b.pivot
            M[n] = Mp @ D
            b.Rown = M[n][:3, :3]

    def ancestors(self, name):
        p = self.bones[name].parent
        while p and self.bones[p].parent is not None:
            yield p
            p = self.bones[p].parent

    def descendants(self, name):
        out, stack = [], list(self.bones[name].children)
        while stack:
            c = stack.pop(0)
            out.append(c)
            stack += self.bones[c].children
        return out

    # ---- groups
    def chains(self, group):
        roles = GROUPS[group]
        roots = [n for n in self.order if self.bones[n].role in roles and self.bones[n].depth == 1]
        return {r: [n for n in self.order if self.bones[n].chain == r and self.bones[n].role in roles] for r in roots}

    def pick(self, key):
        """`group[@selector][.segment]`: all bones of the group; selector lead | others | L | R | fore | hind;
        segment a number (depth in the chain) or `last`."""
        m = re.fullmatch(r"(\w+?)(?:@(\w+))?(?:\.(\w+))?", key)
        group, sel, seg = m.group(1), m.group(2), m.group(3)
        if group not in GROUPS:
            return []
        ch = self.chains(group)
        roots = sorted(ch, key=lambda r: (-self.bones[r].pivot[2], -self.bones[r].pivot[0], r))      # front first, then left
        if sel == "lead":
            roots = roots[:1]
        elif sel == "others":
            roots = roots[1:]
        elif sel in ("L", "R"):
            roots = [r for r in roots if self.bones[r].side_sign == (1.0 if sel == "L" else -1.0)]
        elif sel in ("fore", "hind") and roots:
            zs = sorted(self.bones[r].pivot[2] for r in roots)
            mid = (zs[0] + zs[-1]) / 2
            roots = [r for r in roots if (self.bones[r].pivot[2] > mid + 1e-6) == (sel == "fore")] if zs[0] != zs[-1] else roots
        out = [n for r in roots for n in ch[r]]
        if seg == "last":
            out = [n for n in out if not any(c in out for c in self.bones[n].children)]
        elif seg:
            out = [n for n in out if self.bones[n].depth == int(seg)]
        return out

    # ---- tips, directions, signs
    def tip(self, name, built=False):
        """Offset from the pivot to where the bone points: child pivots, else any descendant, else a default by role.
        In the rest pose (restDegrees applied), or `built` (every angle 0)."""
        b = self.bones[name]
        for names in (b.children, self.descendants(name)):
            v = [(self.bones[c].pivot - b.pivot) if built else (self.bones[c].pw - b.pw)
                 for c in names if self.bones[c].role not in SKIP]          # props and lids do not point it
            v = [x for x in v if np.linalg.norm(x) > 0.05]
            if v:
                return np.mean(v, axis=0), "children"
        d = np.array(DEFAULT_TIP.get(b.role, (0, 1, 0)), float)
        if b.role in ("wing", "fin", "ear", "antenna"):
            d[0] *= b.side_sign
        return (d if built else b.Rown @ d), "default"

    def dirvec(self, name, direction):
        b = self.bones[name]
        sgn = 1.0
        if direction in ("close", "inward"):
            direction, sgn = ("open" if direction == "close" else "outward"), -1.0
        if direction == "open":
            direction = OPEN_DIR.get(b.role, "up")
        base = {"up": (0, 1, 0), "down": (0, -1, 0), "forward": (0, 0, 1), "back": (0, 0, -1), "left": (1, 0, 0),
                "right": (-1, 0, 0), "outward": (b.side_sign, 0, 0)}
        if direction not in base:
            raise KeyError(f"unknown direction {direction!r}")
        return sgn * np.array(base[direction], float)

    def sign(self, name, direction):
        """+1 if a positive turn moves the bone's tip along `direction`, -1 if it moves it against, 0 if the bone cannot.
        Judged in the rest pose; a bone that cannot answer there (a folded wing's flap hinge lies along its own tip) is
        judged as built."""
        b = self.bones[name]
        d = self.dirvec(name, direction)
        for built in (False, True):
            t, _ = self.tip(name, built)
            v = np.cross(b.axis if built else b.aw, t)
            nv, nd = np.linalg.norm(v), np.linalg.norm(d)
            if nv < 1e-9 or nd < 1e-9:
                continue
            c = float(np.dot(v, d) / (nv * nd))
            if abs(c) >= COS_MIN:
                return 1 if c > 0 else -1
        return 0

    # ---- the body's rotation pivot: the middle of the feet on the ground
    def contact_pivot(self):
        feet = [b for b in self.bones.values() if b.role in ("leg", "arm") and not [c for c in b.children if self.bones[c].role == b.role]
                and b.pivot[1] <= 0.45 * self.height]
        if not feet:
            return np.array([self.bones[self.root].pivot[0], 0.0, self.bones[self.root].pivot[2]])
        return np.array([np.mean([b.pivot[0] for b in feet]), 0.0, np.mean([b.pivot[2] for b in feet])])


def rot3(axis, deg):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = math.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + math.sin(t) * K + (1 - math.cos(t)) * (K @ K)


# ---------------------------------------------------------------- ranges.md
def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _expand(name):
    name = re.sub(r"\s*\(.*$", "", name).strip().replace("`", "")
    m = re.search(r"\.([LR])/([LR])(?=\.|$)", name)
    if m:
        return [name[:m.start(1)] + m.group(1) + name[m.end(2):], name[:m.start(1)] + m.group(2) + name[m.end(2):]]
    return [name]


def _clean(cell):
    c = re.sub(r"\(.*\)", "", cell.replace("*", "")).strip().lower()  # "0 to 90 (was 0 to 15; L ...)" -> "0 to 90"
    c = c.replace("−", "-").replace("+", "")                       # "-30 to +20" and a typeset minus
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*to\s*(-?\d+(?:\.\d+)?)", c)
    if m:
        return float(m.group(1)), float(m.group(2))
    m = re.fullmatch(r"±\s*(\d+(?:\.\d+)?)", c)                  # "±45"
    if m:
        return -float(m.group(1)), float(m.group(1))
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*only", c)
    return (float(m.group(1)), float(m.group(1))) if m else None


def read_ranges(path):
    """{bone: (lo, hi)} in degrees from the as-built pose, the clean range of each bone's REST row (the first row for a
    bone measured only from a hold). Bold or plain cells; `L/R` rows give both sides. Also returns {bone: pose_note}."""
    lines = Path(path).read_text(encoding="utf-8-sig").splitlines()
    out, pose, head = {}, {}, None
    for ln in lines:
        if not ln.lstrip().startswith("|"):
            head = None if not ln.strip() else head
            continue
        cells = _cells(ln)
        low = [c.lower() for c in cells]
        if any(c.startswith("bone") for c in low) and any("clean" in c for c in low):
            cl = [i for i, c in enumerate(low) if "clean" in c]   # several (an old build and a new): the bold one is current
            head = {"clean": next((i for i in cl if cells[i].startswith("**")), cl[0]),
                    "pose": next((i for i, c in enumerate(low) if c.startswith("pose")), None)}
            continue
        if head is None or set(cells[0]) <= set("-: "):
            continue
        rng = _clean(cells[head["clean"]]) if head["clean"] < len(cells) else None
        if rng is None:
            continue
        p = cells[head["pose"]].lower() if head["pose"] is not None and head["pose"] < len(cells) else "rest"
        for n in _expand(cells[0].replace("*", "").strip()):  # a bold bone cell is the same bone
            if n not in out or (p.startswith("rest") and not pose[n].startswith("rest")):
                out[n], pose[n] = rng, p
    return out, pose


def room(rig, ranges, name, side):
    """Degrees available from the rest pose in direction `side` (+1 or -1) inside the clean range; None if no range."""
    if name not in ranges:
        return None
    lo, hi = ranges[name]
    r = rig.bones[name].rest
    return max(0.0, (hi - r) if side > 0 else (r - lo))


def clean_limits(rig, ranges, name):
    if name in ranges:
        return ranges[name]
    r = rig.bones[name].rest
    return (r, r)
