#!/usr/bin/env python3
"""A yes-approved brief (from words.py) to an animation for any model with a rig.json and a ranges.md.

    python scripts/make_action.py brief.json --rig rig.json --ranges ranges.md --out DIR
           [--clip clip_adapter.py] [--setup ModelSetup.luau] [--fps 30] [--repeat N] [--name NAME] [--pose-names part|bone]

Refuses a brief that `motion_brief.py check` does not pass (and is run only after the person's explicit yes). Builds keys per phase (eased, with the recipe's overshoot), overlap (a child bone lags its parent by 2 frames at 30 fps; tail,
ear and wing-tip chains get a damped spring, zeta 0.6, model F of references/alive.md), markers, and closes a loop on its first pose.
Every angle is clamped to the clean range of ranges.md (and counted). Writes to DIR:
    action.json       rig.json `clips` format: tracks {bone: [[t, absolute deg], ...]} at 30 keys a second, body track, markers
    frames.json       a per-frame timeline for any renderer (fps, frames[{t, body, angles, lids, label, markers}], cameras, sheet)
    Clip.rbxmx        a KeyframeSequence (Linear, 30 keys a second, poses = rotation about the joint's X, KeyframeMarkers)
    body_track.json   the root's rise / fwd / pitch / roll / yaw per frame: moved by code, not in the KeyframeSequence
    report.md         what was measured and what was not
With --clip (a python file defining get_clip(): an object with pokes_of(angles) and, for ground contact, contacts(angles, body)
and rest_contact) every frame is clip-checked and a phase that fails the gates (GATE: 12 visible pokes a bone, 0.1 studs of slide
or sink; checks.md 41) is scaled down by 0.45 to 0.85 and the clip rebuilt, at most 4 times; the scale used is reported. A poke is
a cube on a voxel build and a surface sample on a stud block build: whatever the build's own clip measure counts.
"""
import argparse
import copy
import importlib.util
import json
import math
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import motionplan as MP  # noqa: E402
import rigdata as R  # noqa: E402

SR, FPS = 120, 30                      # internal samples a second; key rate
K = SR // FPS
LAG_FRAMES, LAG_CAP, ZETA = 2, 6, 0.6
GATE = dict(cubes=12, slide=0.1, sink=0.1, float=0.05, pop_deg=10.0)   # float: a contact that should stay down lifts
BODY = ("rise", "fwd", "pitch", "roll", "yaw", "turn")
TWIN = ("leg", "arm", "ear")           # left and right land a frame apart (timing.md); wings and brows move together


# ---------------------------------------------------------------- easing
def ease(name, u):
    u = np.clip(u, 0.0, 1.0)
    f = {"linear": lambda: u, "quadIn": lambda: u * u, "quadOut": lambda: 1 - (1 - u) ** 2,
         "quadInOut": lambda: np.where(u < .5, 2 * u * u, 1 - 2 * (1 - u) ** 2), "cubicIn": lambda: u ** 3,
         "cubicOut": lambda: 1 - (1 - u) ** 3, "quartIn": lambda: u ** 4, "sineIn": lambda: 1 - np.cos(u * np.pi / 2),
         "sineOut": lambda: np.sin(u * np.pi / 2), "sineInOut": lambda: (1 - np.cos(np.pi * u)) / 2,
         "backOut": lambda: 1 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2, "smooth": lambda: u * u * (3 - 2 * u)}
    return f[name]()


def wave_shape(kind, ang):
    """sine (-1 to 1), pos (0 to 1), catch (0 to 1: a slow droop for 85 percent of the cycle, then a quick recovery: nodding off and catching itself), nodoff (-0.85 to 1: the same nod read big, a snap past rest, a settle, a slow droop)."""
    if kind == "pos":
        return (1 - np.cos(ang)) / 2
    if kind == "catch":
        x = (ang / (2 * np.pi)) % 1.0
        tri = np.where(x < 0.85, x / 0.85, (1 - x) / 0.15)
        return tri * tri * (3 - 2 * tri)
    if kind == "nodoff":
        # starts at the bottom of a nod, so it shows in the first second: a snap back past rest in the first 8.3 percent of
        # the cycle (0.3 s of a 3.6 s cycle) to -0.85, a settle to 0 by 25 percent, then a slow droop to 1 for the rest
        x = (ang / (2 * np.pi)) % 1.0
        ss = lambda u: np.clip(u, 0, 1) ** 2 * (3 - 2 * np.clip(u, 0, 1))  # noqa: E731
        A, B, O = 0.083, 0.25, 0.85
        return np.where(x < A, 1 - (1 + O) * ss(x / A), np.where(x < B, -O + O * ss((x - A) / (B - A)), ss((x - B) / (1 - B))))
    return np.sin(ang)


def fill(a, t0, t1, v0, v1, name):
    i0, i1 = int(round(t0 * SR)), int(round(t1 * SR))
    if i1 <= i0:
        a[i0:] = a[i0:] if i0 >= len(a) else a[i0:]
        a[min(i0, len(a) - 1)] = v1
        return
    idx = np.arange(i0, min(i1, len(a) - 1) + 1)
    a[idx] = v0 + (v1 - v0) * ease(name, (idx - i0) / (i1 - i0))


def trapezoid(u, edge):
    f = np.clip(np.minimum(u / edge, (1 - u) / edge), 0, 1)
    return f * f * (3 - 2 * f)


# ---------------------------------------------------------------- the timeline from the brief's recipe
def make_items(ctx):
    steps = ctx["brief"]["recipe"]["steps"]
    single_loop = len(steps) == 1 and steps[0]["loop"]
    items, t, carry, seen = [], 0.0, None, {}
    for i, st in enumerate(steps):
        reps = int(st.get("preview_repeats", 3)) if (st["loop"] and not single_loop) else (1 if single_loop else int(st.get("repeat", 1)))
        for r in range(reps):
            st2 = copy.deepcopy(st)
            if r < reps - 1 and not st["loop"]:                # another go follows at once: the settle is cut to 30 percent
                for p in st2["phases"]:
                    if MP.kind_of(p["name"]) == "settle":
                        p["seconds"] = p["seconds"] * 0.3
            if single_loop:                                    # a loop is a whole number of frames
                tot = sum(MP.snap(p["seconds"]) for p in st2["phases"])
                st2["phases"][-1]["seconds"] += math.ceil(tot * FPS - 1e-6) / FPS - tot
            cp = MP.compile_step(ctx["rig"], ctx["ranges"], ctx["vocab"], st2, carry)
            if single_loop:                                    # start where it ends: the first pose is the last
                cp = MP.compile_step(ctx["rig"], ctx["ranges"], ctx["vocab"], st2, (cp["bones"][-1], cp["body"][-1]))
            carry = (cp["bones"][-1], cp["body"][-1])
            marks = []
            for m in st2["markers"]:
                ph = next((p for p in cp["phases"] if p["name"] == m["phase"]), None)
                if ph is None:
                    continue
                n = seen[m["name"]] = seen.get(m["name"], 0) + 1
                marks.append(dict(name=m["name"] + ("" if n == 1 else f"_{n}"), t=t + ph["t0"] + m["at"] * (ph["t1"] - ph["t0"])))
            items.append(dict(i=i, rep=r, st=st2, cp=cp, t0=t, markers=marks, loop=single_loop))
            t += cp["duration"]
    return items, t, single_loop


def blame(items, t):
    """(item index, phase index) of the phase playing at time t."""
    for ii in range(len(items) - 1, -1, -1):
        it = items[ii]
        if t >= it["t0"] - 1e-9:
            for k, p in enumerate(it["cp"]["phases"]):
                if t < it["t0"] + p["t1"] + 1e-9:
                    return ii, k
            return ii, len(it["cp"]["phases"]) - 1
    return 0, 0


# ---------------------------------------------------------------- authored curves
def group_of(rig, b):
    role = rig.bones[b].role
    return next((g for g in R.GROUPS if role in R.GROUPS[g]), role)


def chan_scale(ctx, scale, idx, k, ch, v):
    """What a retry did to one channel of one phase. A bone takes its group's factor (the group that poked); the body only a
    crouch (rise below 0), fwd, pitch and roll take the body factor; a rise above 0 takes only the float factor, which only a
    grounded verb (leaves_ground false) is ever given, so a hop's rise and a spin's turn and yaw are never scaled."""
    if ch[0] == "b":
        return scale.get((idx, k, "g", group_of(ctx["rig"], ch[1])), 1.0)
    if ch[1] in ("fwd", "pitch", "roll") or (ch[1] == "rise" and v < 0):
        return scale.get((idx, k, "b"), 1.0)
    if ch[1] == "rise":
        return scale.get((idx, k, "bf"), 1.0)
    return 1.0


def step_scale(ctx, scale, idx, nph, ch):
    """One factor for a step's waves and bias: the smallest any of its phases was given."""
    return min(chan_scale(ctx, scale, idx, k, ch, 0.0) for k in range(nph))


def assemble(ctx, items, T, scale):
    n = int(round(T * SR)) + 1
    A, last = {}, {}
    for idx, it in enumerate(items):
        cp, t0 = it["cp"], it["t0"]
        ph = cp["phases"]
        chans = set()
        for d in cp["bones"]:
            chans |= {("b", x) for x in d}
        for d in cp["body"]:
            chans |= {("p", x) for x in d}
        for w in cp["waves"]:
            chans |= {("b", x) for x in w["bones"]} | {("p", x) for x in w["body"]}
        chans |= {("b", x) for x in cp["bias"]["bones"]} | {("p", x) for x in cp["bias"]["body"]}
        for ch in chans:
            a = A.setdefault(ch, np.zeros(n))
            src = cp["bones"] if ch[0] == "b" else cp["body"]
            v0 = last.get(ch, 0.0)
            if it["st"].get("start") and ch[1] in src[0]:
                v0 = src[0][ch[1]]
            cur = v0
            a[int(round(t0 * SR))] = cur
            for k, p in enumerate(ph):
                nominal = src[k + 1].get(ch[1], src[0].get(ch[1], 0.0) if ch[1] not in src[k + 1] else 0.0)
                ov = (p.get("ov") or {}).get("bones" if ch[0] == "b" else "body", {}).get(ch[1], 0.0)
                target = (nominal + ov) * chan_scale(ctx, scale, idx, k, ch, nominal + ov)
                name = p["ease_ch"].get(ch[1]) or p["ease"]
                fill(a, t0 + p["t0"], t0 + p["t1"], cur, target, name)
                cur = target
            last[ch] = cur
            i_end = int(round((t0 + cp["duration"]) * SR))
            a[i_end:] = cur
        for ch, a in A.items():                                # a channel this step does not touch holds its last value
            if ch not in chans:
                a[int(round(t0 * SR)):] = last.get(ch, 0.0)
        # waves and bias ride on top
        i_a, i_b = int(round(t0 * SR)), int(round((t0 + cp["duration"]) * SR))
        for w in cp["waves"]:
            during = w.get("during", ["all"])
            sel = [(k, p) for k, p in enumerate(ph) if "all" in during or p["kind"] in during or p["name"] in during]
            if not sel:
                continue
            ws, we = t0 + min(p["t0"] for _, p in sel), t0 + max(p["t1"] for _, p in sel)
            i0, i1 = int(round(ws * SR)), int(round(we * SR))
            if i1 <= i0:
                continue
            ii = np.arange(i0, min(i1, n - 1) + 1)
            u = (ii - i0) / (i1 - i0)
            dur = we - ws
            if it["loop"]:
                f = (w.get("cycles") or max(1, round(w.get("hz", 1.0) * dur))) / dur
                env = 1.0
            else:
                f = w["hz"] if w.get("hz") else w["cycles"] / dur
                env = trapezoid(u, 0.15 if "all" not in during else 0.1)
            ang = 2 * np.pi * (f * (ii - i0) / SR + w.get("phase", 0.0))
            shape = wave_shape(w.get("shape"), ang)
            for b, v in w["bones"].items():                   # a retry scales a step's waves and bias with its poses
                A.setdefault(("b", b), np.zeros(n))[ii] += v * step_scale(ctx, scale, idx, len(ph), ("b", b)) * env * shape
            for c, v in w["body"].items():
                A.setdefault(("p", c), np.zeros(n))[ii] += v * step_scale(ctx, scale, idx, len(ph), ("p", c)) * env * shape
        env = 1.0 if it["loop"] else trapezoid((np.arange(i_a, min(i_b, n - 1) + 1) - i_a) / max(1, i_b - i_a), 0.2)
        for b, v in cp["bias"]["bones"].items():
            A.setdefault(("b", b), np.zeros(n))[i_a:min(i_b, n - 1) + 1] += v * env * step_scale(ctx, scale, idx, len(ph), ("b", b))
        for c, v in cp["bias"]["body"].items():
            A.setdefault(("p", c), np.zeros(n))[i_a:min(i_b, n - 1) + 1] += v * env * step_scale(ctx, scale, idx, len(ph), ("p", c))
    return A


def spring_chain(targets, hz, dt):
    """Model F (references/alive.md): each link's WORLD angle springs toward its parent's world angle plus its own offset.
    targets: list of arrays (local offsets, root first). Exact step for a constant target over dt."""
    w = 2 * math.pi * hz
    wd = w * math.sqrt(1 - ZETA ** 2)
    dec, c, s = math.exp(-ZETA * w * dt), math.cos(wd * dt), math.sin(wd * dt)
    n = len(targets[0])
    parent = np.zeros(n)
    out = []
    for tg in targets:
        goal = parent + tg
        x, v, world = 0.0, 0.0, np.empty(n)
        x = goal[0]
        for i in range(n):
            e = x - goal[i]
            x = goal[i] + dec * (e * c + ((v + ZETA * w * e) / wd) * s)
            v = dec * (v * c - ((ZETA * w * v + w * w * e) / wd) * s)
            world[i] = x
        out.append(world - parent)
        parent = world
    return out


def finish(ctx, A, T, loop, items):
    """Overlap, springs, loop closure, clamp. -> dict(frames, B{bone: abs deg per frame}, body{chan: per frame}, notes)"""
    rig, ranges = ctx["rig"], ctx["ranges"]
    n_loop = int(round(T * SR))
    off = {ch[1]: a for ch, a in A.items() if ch[0] == "b"}
    body = {ch[1]: a for ch, a in A.items() if ch[0] == "p"}
    sec = {}
    for it in items:
        for s in it["st"]["secondary"]:
            sec.setdefault(s["group"], s)
    for g, s in sec.items():                                   # chains that spring: all their links join in
        if "spring_hz" in s:
            for root, bs in rig.chains(g).items():
                if any(b in off for b in bs):
                    for b in bs:
                        off.setdefault(b, np.zeros(n_loop + 1))
    anim = {b for b, a in off.items() if np.ptp(a) > 0.01}
    for g, s in sec.items():                                   # gain: a link beyond the first swings wider (or less)
        if s.get("gain", 1.0) != 1.0:
            for b in rig.bones:
                if rig.bones[b].role in sum((R.GROUPS[g],), []) and rig.bones[b].depth > 1 and b in off:
                    off[b] = off[b] * s["gain"] ** (rig.bones[b].depth - 1)
    reps = 4 if loop else 1
    ext = 0 if loop else int((LAG_CAP / FPS + 1.2) * SR)
    def prep(a):
        return np.tile(a[:-1], reps) if loop else np.concatenate([a, np.full(ext, a[-1])])
    P = {b: prep(a) for b, a in off.items()}
    BP = {c: prep(a) for c, a in body.items()}
    spring_groups = {g for g, s in sec.items() if "spring_hz" in s}
    lags = {}
    for b in list(P):
        bone = rig.bones[b]
        if b not in anim and not (bone.role and any(bone.role in R.GROUPS[g] for g in spring_groups)):
            continue
        n_anc = sum(1 for x in rig.ancestors(b) if x in anim and np.ptp(off[x]) > 1.0)      # a parent that really moves
        fr = min(LAG_CAP, LAG_FRAMES * n_anc)
        g = next((g for g in R.GROUPS if bone.role in R.GROUPS[g]), None)
        if g in sec and "lag" in sec[g]:
            fr = int(sec[g]["lag"]) * n_anc
        if g in spring_groups or g == "jaw":
            fr = 0                                             # the spring is the lag; a jaw is its own beat (a bite or roar) and is never held back
        if bone.role in TWIN and bone.side == "R":
            fr += 1
        lags[b] = fr
        if fr:
            sh = fr * K
            P[b] = np.concatenate([np.full(sh, P[b][0]), P[b][:-sh]]) if not loop else np.roll(P[b], sh)
    for g in spring_groups:
        for root, bs in rig.chains(g).items():
            bs = [b for b in bs if b in P]
            if bs:
                for b, res in zip(bs, spring_chain([P[b] for b in bs], sec[g]["spring_hz"], 1.0 / SR)):
                    P[b] = res
    if loop:
        per = n_loop
        P = {b: a[-per:] for b, a in P.items()}
        BP = {c: a[-per:] for c, a in BP.items()}
        T_out = T
    else:                                                      # run on until the springs and lags have settled
        T_out = T
        for a in P.values():
            act = np.nonzero(np.abs(a - a[-1]) > 0.05)[0]
            if len(act):
                T_out = max(T_out, (act[-1] + 1) / SR)
        T_out = max(T_out, T + max(lags.values(), default=0) / FPS)
        T_out = math.ceil(T_out * FPS - 1e-6) / FPS
        need = int(round(T_out * SR)) + 1
        P = {b: a[:need] if len(a) >= need else np.concatenate([a, np.full(need - len(a), a[-1])]) for b, a in P.items()}
        BP = {c: a[:need] if len(a) >= need else np.concatenate([a, np.full(need - len(a), a[-1])]) for c, a in BP.items()}
    nf = int(round(T_out * FPS)) + 1
    idx = np.arange(nf) * K
    B, clamp = {}, {}
    for b, a in P.items():
        a = a if len(a) > idx[-1] else np.concatenate([a, np.full(idx[-1] + 1 - len(a), a[-1])])
        v = a[idx] + rig.bones[b].rest
        if loop:
            v[-1] = v[0]
        lo, hi = R.clean_limits(rig, ranges, b)
        over = np.maximum(v - hi, lo - v)
        if (over > 0.01).any():
            clamp[b] = dict(frames=int((over > 0.01).sum()), max_deg=round(float(over.max()), 2), lo=lo, hi=hi)
        B[b] = np.clip(v, lo, hi)
    BD = {}
    for c in BODY:
        a = BP.get(c)
        if a is None:
            BD[c] = np.zeros(nf)
        else:
            a = a if len(a) > idx[-1] else np.concatenate([a, np.full(idx[-1] + 1 - len(a), a[-1])])
            BD[c] = a[idx].copy()
            if loop:
                BD[c][-1] = BD[c][0]
    return dict(nf=nf, T=T_out, B=B, BD=BD, clamp=clamp, lags=lags, anim={b for b in B if np.ptp(B[b]) > 0.01})


# ---------------------------------------------------------------- body matrices
def Rx(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[1, 0, 0], [0, c, -s], [0, s, c]])


def Ry(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def Rz(d):
    c, s = math.cos(math.radians(d)), math.sin(math.radians(d))
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])


def body_matrix(bd, k, pivot):
    """Rise and fwd move the whole body; yaw (+ turn), pitch (nose up positive) and roll (left side up) turn it about the feet."""
    Rm = Ry(bd["yaw"][k] + bd["turn"][k]) @ Rx(-bd["pitch"][k]) @ Rz(bd["roll"][k])
    M = np.eye(4)
    M[:3, :3] = Rm
    M[:3, 3] = pivot - Rm @ pivot + np.array([0.0, bd["rise"][k], bd["fwd"][k]])
    return M


# ---------------------------------------------------------------- measuring
def abs_angles(ctx, res, k):
    return {b: float(res["B"][b][k]) if b in res["B"] else ctx["rig"].bones[b].rest for b in ctx["rig"].order if b != ctx["rig"].root}


def measure_clip(ctx, res, pivot, items=None):
    clip = ctx["clip"]
    verbs = ctx["vocab"].get("verbs", {})
    def grounded(k):                                   # does the verb playing at frame k keep every contact down?
        if not items:
            return False
        i, _ = blame(items, k / FPS)
        return not verbs.get(items[i]["st"]["verb"], {}).get("leaves_ground", False)
    rest_c = getattr(clip, "rest_contact", {}) if hasattr(clip, "contacts") else {}
    per, contact = [], {}
    for k in range(res["nf"]):
        ang = abs_angles(ctx, res, k)
        p = clip.pokes_of(ang)
        hid = dict(getattr(clip, "last_hidden", None) or {})
        w = max([c for n, c in p.items() if n != "Root"], default=0)
        sink_k = slide_k = float_k = 0.0
        cb = set()
        down = grounded(k)
        if rest_c:
            M = body_matrix(res["BD"], k, pivot)
            for n, (y, xz) in clip.contacts(ang, M).items():
                c = contact.setdefault(n, dict(lift=0.0, sink=0.0, slide=0.0, slide_at=0.0, sink_at=0.0))
                dy = y - rest_c[n][0]
                if dy > c["lift"]:
                    c["lift"] = dy
                if dy < c["sink"]:
                    c["sink"], c["sink_at"] = dy, k / FPS
                sink_k = min(sink_k, dy)
                if down and dy > GATE["float"]:                 # a foot or fist hovering in a grounded move
                    float_k = max(float_k, dy)
                    cb.add(n)
                if dy < -GATE["sink"]:
                    cb.add(n)
                if dy < 0.02:
                    s = float(np.linalg.norm(np.asarray(xz) - np.asarray(rest_c[n][1])))
                    slide_k = max(slide_k, s)
                    if s > GATE["slide"]:
                        cb.add(n)
                    if s > c["slide"]:
                        c["slide"], c["slide_at"] = s, k / FPS
        per.append(dict(cubes=w, hidden=max(hid.values(), default=0), over=p, sink=sink_k, slide=slide_k, float=float_k, cbones=cb))
    return per, contact


def pops(res):
    """Largest step per joint per frame at 60 fps of what plays: linear between the 30 fps keys."""
    out = {}
    for b, a in res["B"].items():
        if np.ptp(a) > 0.01:
            out[b] = float(np.abs(np.diff(a)).max() / 2.0)
    return dict(sorted(out.items(), key=lambda x: -x[1]))


# ---------------------------------------------------------------- the build, with the retry loop
PUSH_CLEAR = 0.03  # studs a pushed-up foot is kept above the ground, so a foot that sweeps while it folds does not drag


def push_up(ctx, res, items):
    """A leg that gets longer pushes the body up instead of putting its foot into the ground. A knee that folds at a
    crease (the pivot at the back of the shin) swings the ankle down before it comes up, so part-way through a fold
    the foot is below where it stands at rest. In a verb that may leave the ground (leaves_ground), the body rises at
    that frame by how far the legs alone (the body as authored left out) would put the deepest contact under its rest
    height, plus up to PUSH_CLEAR (eased in over the first PUSH_CLEAR of depth) so that foot clears the ground while it
    sweeps; the other feet leave the ground with the body. An authored crouch (the body's own rise or tilt) is not
    pushed: the sink gate still judges it. Grounded verbs keep the gates and the retry loop. Writes res["push"]."""
    clip = ctx["clip"]
    res["push"] = np.zeros(res["nf"])
    if clip is None or not hasattr(clip, "contacts") or not items:
        return res
    rest_c = getattr(clip, "rest_contact", {})
    verbs = ctx["vocab"].get("verbs", {})
    for k in range(res["nf"]):
        i, _ = blame(items, k / FPS)
        if not rest_c or not verbs.get(items[i]["st"]["verb"], {}).get("leaves_ground", False):
            continue
        cs = clip.contacts(abs_angles(ctx, res, k), np.eye(4))
        s = max(0.0, max(rest_c[n][0] - y for n, (y, _) in cs.items()))
        if s > 0:
            res["push"][k] = s + PUSH_CLEAR * min(1.0, s / PUSH_CLEAR)
            res["BD"]["rise"][k] += res["push"][k]
    return res


def build(ctx, items, T, loop, scale):
    A = assemble(ctx, items, T, scale)
    return push_up(ctx, finish(ctx, A, T, loop, items), items)


def run(ctx):
    items, T, loop = make_items(ctx)
    pivot = ctx["rig"].contact_pivot()
    scale, tries, hist = {}, 0, []
    res = build(ctx, items, T, loop, scale)
    meas = None
    if ctx["clip"] is not None:
        while True:
            per, contact = measure_clip(ctx, res, pivot, items)
            meas = dict(per=per, contact=contact)
            bad, worst, grp, wsl, wsk, cgrp, wfl = {}, {}, {}, {}, {}, {}, {}
            for k, m in enumerate(per):
                why = [w for w, c in (("clip", m["cubes"] > GATE["cubes"]), ("slide", m["slide"] > GATE["slide"]), ("sink", m["sink"] < -GATE["sink"]), ("float", m["float"] > GATE["float"])) if c]
                if why:
                    key = blame(items, max(0.0, k / FPS - LAG_FRAMES / FPS))
                    ph = items[key[0]]["cp"]["phases"]
                    if ph[key[1]]["kind"] == "settle" and key[1] > 0:      # a settle only returns to rest: what rings is the phase before
                        key = (key[0], key[1] - 1)
                    bad.setdefault(key, set()).update(why)
                    cgrp.setdefault(key, set()).update(group_of(ctx["rig"], c) for c in m["cbones"] if c in ctx["rig"].bones)
                    wsl[key] = max(wsl.get(key, 0.0), m["slide"] / GATE["slide"])      # how many times over the slide gate
                    wsk[key] = max(wsk.get(key, 0.0), -m["sink"] / GATE["sink"])        # and over the sink gate
                    wfl[key] = max(wfl.get(key, 0.0), m["float"] / GATE["float"])      # and over the float gate
                    if "clip" in why:
                        worst[key] = max(worst.get(key, 0), m["cubes"])
                        grp.setdefault(key, set()).update(group_of(ctx["rig"], b) for b, c in m["over"].items() if c > GATE["cubes"] and b in ctx["rig"].bones)
            hist.append(dict(try_=tries, worst=max(m["cubes"] for m in per), over=sum(m["cubes"] > GATE["cubes"] for m in per),
                             slide=max((c["slide"] for c in contact.values()), default=0.0), sink=min((c["sink"] for c in contact.values()), default=0.0),
                             phases={f"{items[i]['st']['verb']}#{items[i]['i'] + 1}.{items[i]['cp']['phases'][k]['name']}": sorted(w) for (i, k), w in bad.items()}))
            if not bad or tries >= 4:
                break
            for (i, k), why in bad.items():                    # a poke of w cubes asks for about GATE/w of the amplitude; the contact gates in proportion to the excess
                if "clip" in why:
                    f = min(0.85, max(0.45, 0.9 * GATE["cubes"] / worst[(i, k)]))
                    for kk in {k, max(0, k - 1)}:                  # the pose carries over from the phase before
                        for g in grp.get((i, k), ()):              # only the groups that poke: an arm that clears stays at full size
                            scale[(i, kk, "g", g)] = scale.get((i, kk, "g", g), 1.0) * f
                if why & {"slide", "sink"}:                        # the body (crouch, pitch, roll) and the legs of that phase, in proportion to the excess
                    f = min(0.85, max(0.3, 0.9 / max(wsl[(i, k)], 1e-9)))
                    if "sink" in why:                              # a sink is the body; a slide is the limb that moves a planted foot
                        fb = min(0.85, max(0.3, 0.9 / wsk[(i, k)]))
                        scale[(i, k, "b")] = scale.get((i, k, "b"), 1.0) * fb
                    if "slide" in why:                             # the foot lands where the limb was left: the phase before counts too
                        for kk in {k, max(0, k - 1)}:
                            for g in {"leg"} | cgrp.get((i, k), set()):
                                scale[(i, kk, "g", g)] = scale.get((i, kk, "g", g), 1.0) * f
                if "float" in why:                             # a hovering contact: the body rise or tilt, and the limb that lifts it
                    ff = min(0.85, max(0.3, 0.9 / max(wfl[(i, k)], 1e-9)))
                    for kk in {k, max(0, k - 1)}:              # a held pose carries over from the phase before
                        for key2 in ("b", "bf"):
                            scale[(i, kk, key2)] = scale.get((i, kk, key2), 1.0) * ff
                        for g in cgrp.get((i, k), set()):
                            scale[(i, kk, "g", g)] = scale.get((i, kk, "g", g), 1.0) * ff
            tries += 1
            res = build(ctx, items, T, loop, scale)
    if meas is not None and scale:                             # what the gates took off the body: authored against kept
        auth = build(ctx, items, T, loop, {})
        meas["authored_body"] = {c: (float(auth["BD"][c].min()), float(auth["BD"][c].max())) for c in ("rise", "pitch", "roll")}
    return items, loop, res, meas, scale, hist, pivot


# ---------------------------------------------------------------- outputs
def names_from_setup(path):
    txt = Path(path).read_text(encoding="utf-8-sig")
    # either quote style: the voxel builds wrote 'single', the stud builds (2026-12-02) write "double" (lesson 2026-12-03)
    q = r"""(['"])(.*?)\{0}"""
    joints = {m.group(2): m.group(4) for m in re.finditer(r"\{\s*name\s*=\s*" + q.format(1) + r",\s*part\s*=\s*" + q.format(3), txt)}
    body = re.search(r"body\s*=\s*" + q.format(1), txt)
    return joints, (body.group(2) if body else None)


def pose_names(rig, setup, mode):
    src, joints, root = "bone names", {}, None
    if mode == "part":
        if setup:
            joints, root = names_from_setup(setup)
            src = f"Setup file {Path(setup).name}"
        elif rig.data.get("voxel", {}).get("meshes"):
            joints = {b: m for b, m in rig.data["voxel"]["meshes"].items()}
            root = joints.pop("Root", None)
            src = "rig.json voxel.meshes"
        else:
            joints = {b: rig.bones[b].joint_part for b in rig.order}
            src = "rig.json jointPartName (the Studio part names may differ: pass --setup)"
    names = {b: joints.get(b, b) for b in rig.order if b != rig.root}
    if len(set(names.values())) < len(names):
        names, src = {b: b for b in names}, src + " (not unique: bone names used)"
    return names, root or (rig.data.get("voxel", {}).get("meshes", {}).get("Root") or f"{rig.model} body"), src


def fmt(v):
    s = ("%.6f" % v).rstrip("0").rstrip(".")
    return "0" if s in ("-0", "", "-") else s


def write_rbxmx(path, name, loop, priority, rig, res, names, root_name, marks, delta, fps=FPS):
    keyed = set(res["anim"])
    path_only = set()
    for b in keyed:
        path_only |= {x for x in rig.ancestors(b)}
    inc = keyed | path_only
    ref = [0]

    def nref():
        ref[0] += 1
        return "RBX%d" % ref[0]
    out = ['<roblox xmlns:xmime="http://www.w3.org/2005/05/xmlmime" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
           'xsi:noNamespaceSchemaLocation="http://www.roblox.com/roblox.xsd" version="4">', "\t<External>null</External>",
           "\t<External>nil</External>", '\t<Item class="KeyframeSequence" referent="%s">' % nref(), "\t\t<Properties>",
           '\t\t\t<bool name="Loop">%s</bool>' % ("true" if loop else "false"),
           '\t\t\t<string name="Name">%s</string>' % escape(name), '\t\t\t<token name="Priority">%d</token>' % priority,
           "\t\t</Properties>"]

    def pose(bone, k, ind):
        t = "\t" * ind
        if bone is None:
            pname, deg, w = root_name, 0.0, 0
        else:
            pname, deg, w = names[bone], (res["B"][bone][k] - rig.bones[bone].rest) if bone in keyed else 0.0, 1 if bone in keyed else 0
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        vals = [0, 0, 0, 1, 0, 0, 0, c, -s, 0, s, c]
        tags = ["X", "Y", "Z", "R00", "R01", "R02", "R10", "R11", "R12", "R20", "R21", "R22"]
        out.append('%s<Item class="Pose" referent="%s">' % (t, nref()))
        out.append("%s\t<Properties>" % t)
        out.append('%s\t\t<CoordinateFrame name="CFrame">%s</CoordinateFrame>' % (t, "".join("<%s>%s</%s>" % (g, fmt(v), g) for g, v in zip(tags, vals))))
        out.append('%s\t\t<token name="EasingDirection">0</token>' % t)
        out.append('%s\t\t<token name="EasingStyle">0</token>' % t)
        out.append('%s\t\t<string name="Name">%s</string>' % (t, escape(pname)))
        out.append('%s\t\t<float name="Weight">%d</float>' % (t, w))
        out.append("%s\t</Properties>" % t)
        parent = bone if bone is not None else rig.root
        for ch in rig.order:
            if rig.bones[ch].parent == parent and ch in inc:
                pose(ch, k, ind + 1)
        out.append("%s</Item>" % t)

    by_key = {}
    for m in marks:
        by_key.setdefault(int(round(m["t"] * fps)), []).append(m["name"])
    for k in range(res["nf"]):
        out += ['\t\t<Item class="Keyframe" referent="%s">' % nref(), "\t\t\t<Properties>", '\t\t\t\t<string name="Name">Keyframe</string>',
                '\t\t\t\t<float name="Time">%s</float>' % fmt(k / fps), "\t\t\t</Properties>"]
        for mn in by_key.get(k, []):
            out += ['\t\t\t<Item class="KeyframeMarker" referent="%s">' % nref(),
                    '\t\t\t\t<Properties><string name="Name">%s</string><string name="Value"></string></Properties>' % escape(mn), "\t\t\t</Item>"]
        pose(None, k, 3)
        out.append("\t\t</Item>")
    out += ["\t</Item>", "</roblox>", ""]
    Path(path).write_text("\n".join(out), encoding="utf-8", newline="\n")
    return sorted(keyed), sorted(path_only - keyed)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief")
    ap.add_argument("--rig", required=True)
    ap.add_argument("--ranges")
    ap.add_argument("--handoff", help="validated animation handoff whose measured sweeps cap the selected bones")
    ap.add_argument("--out", required=True)
    ap.add_argument("--clip")
    ap.add_argument("--setup")
    ap.add_argument("--vocab")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--repeat", type=int)
    ap.add_argument("--name")
    ap.add_argument("--height", type=float)
    ap.add_argument("--pose-names", choices=["part", "bone"], default="part")
    a = ap.parse_args()
    if a.fps != FPS:
        sys.exit("only 30 fps keys are built (roblox.md: Linear, 30 keys a second)")
    chk = subprocess.run([sys.executable, str(HERE / "motion_brief.py"), "check", str(a.brief)], capture_output=True, text=True)
    if chk.returncode:                                         # the brief gate: an incomplete brief is never animated
        print(chk.stdout.strip())
        print(f"motion_brief.py check exit {chk.returncode}: fill the missing fields in {a.brief}, get the person's yes, then run this again")
        sys.exit(chk.returncode)
    brief = json.loads(Path(a.brief).read_bytes().decode("utf-8-sig"))
    if "recipe" not in brief:
        sys.exit("the brief has no `recipe` block: make it with scripts/words.py")
    rig = R.Rig(a.rig, a.height)
    rp = Path(a.ranges) if a.ranges else Path(a.rig).with_name("ranges.md")
    if not rp.exists():
        sys.exit(f"no ranges.md at {rp}: measure the clean ranges first (references/built-model.md)")
    ranges, rpose = R.read_ranges(rp)
    hinges = [n for n in rig.order if n != rig.root and rig.bones[n].role != "scale"]
    unread = [n for n in hinges if n not in ranges]
    if hinges and len(unread) == len(hinges):   # lesson 2026-12-03: a stud build's free-form ranges.md parsed to nothing
        sys.exit(f"{rp} gave no bone rows: write a bone table (| Bone | Clean | Pose |, one row per bone name in rig.json, "
                 "the clean range as 'lo to hi') in your own folder from the build's ranges.md, and pass it with --ranges")
    if unread:
        print(f"ranges: no row for {', '.join(unread)}: held at rest unless widened by role (the report lists it)")
    ranges, widened = R.widen(rig, ranges)
    capped = {}
    if a.handoff:
        from rig_handoff import check_plan, read_json

        try:
            handoff = read_json(a.handoff)
            issues = check_plan(read_json(a.rig), handoff)
        except (ValueError, KeyError, TypeError, OSError) as e:
            sys.exit(f"Invalid animation handoff: {e}")
        if issues:
            sys.exit("Animation handoff failed: " + "; ".join(issues))
        verbs = {step.get("verb") for step in brief["recipe"]["steps"]}
        if handoff.get("motion") not in verbs:
            issues.append("handoff motion must match an action verb in the brief")
        for joint in handoff.get("joints", []):
            bone = joint["bone"]
            sweep = joint.get("sweep")
            if bone in rig.bones and (not sweep or not sweep[0] <= rig.bones[bone].rest <= sweep[1]):
                issues.append(f"{bone}: the handoff needs a measured sweep containing its rest angle")
        if issues:
            sys.exit("Animation handoff failed: " + "; ".join(issues))
        for joint in handoff["joints"]:
            bone = joint["bone"]
            ranges[bone] = tuple(joint["sweep"])
            widened.pop(bone, None)
            capped[bone] = ranges[bone]
    clip = None
    if a.clip:
        spec = importlib.util.spec_from_file_location("clip_adapter", a.clip)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        clip = mod.get_clip()
    ctx = dict(brief=brief, rig=rig, ranges=ranges, vocab=MP.load_vocab(a.vocab), clip=clip, widened=widened, capped=capped)
    items, loop, res, meas, scale, hist, pivot = run(ctx)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    name = a.name or brief.get("name") or "clip"
    nf, T = res["nf"], res["T"]
    marks = [m for it in items for m in it["markers"]]
    if loop:
        marks = [m for m in marks if m["t"] <= T + 1e-6]
    prim = brief["recipe"]["steps"][brief["recipe"].get("primary_step", 0)]

    # action.json (rig.json `clips` format)
    tracks = {b: [[round(k / FPS, 4), round(float(res["B"][b][k]), 3)] for k in range(nf)] for b in rig.order if b in res["anim"]}
    body = {c: [[round(k / FPS, 4), round(float(res["BD"][c][k]), 4)] for k in range(nf)] for c in BODY if np.ptp(res["BD"][c]) > 1e-6}
    clip_entry = {"interpolation": "linear between 30 fps keys", "seconds": round(T, 4), "loop": loop, "tracks": tracks, "body": body,
                  "bodyUnits": "rise and fwd in studs, pitch (nose up), roll (left side up), yaw and turn in degrees; about the feet's middle",
                  "bodyPivot": [round(float(x), 4) for x in pivot],
                  "rest": {b: rig.bones[b].rest for b in rig.order if b != rig.root and rig.bones[b].rest and b not in tracks},
                  "restNote": "bones the clip does not key, at their rest angle when it is not 0 (so a copy of the model can be put in the same pose)",
                  "markers": [{"name": m["name"], "t": round(round(m["t"] * FPS) / FPS, 4)} for m in marks]}
    (out / "action.json").write_text(json.dumps({"clips": {name: clip_entry}, "meta": {"model": rig.model, "brief": Path(a.brief).name,
                                      "sentence": brief["recipe"].get("sentence"), "angles": "absolute degrees from the as-built pose, rest included"}}, indent=1), encoding="utf-8")
    # body_track.json
    (out / "body_track.json").write_text(json.dumps({
        "note": "The root is moved by code, not by the KeyframeSequence (the rigs have no root Motor6D). Per frame: root = base * T(0, rise, fwd) * about(pivot, Ry(yaw+turn) * Rx(-pitch) * Rz(roll)).",
        "fps": FPS, "pivot": [round(float(x), 4) for x in pivot], "loop": loop,
        "frames": [dict(t=round(k / FPS, 4), **{c: round(float(res["BD"][c][k]), 4) for c in ("rise", "fwd", "pitch", "roll")},
                        yaw=round(float(res["BD"]["yaw"][k] + res["BD"]["turn"][k]), 3)) for k in range(nf)]}), encoding="utf-8")
    # frames.json: a per-frame timeline for a renderer (no renderer is included)
    rep = a.repeat or (max(1, round(4.0 / T)) if loop else 1)
    rep = max(1, rep)
    lids = {b: False for b in rig.order if rig.bones[b].hide_at_rest}
    labs = []
    for k in range(nf):
        ii, pk = blame(items, k / FPS)
        it = items[ii]
        labs.append(f"{it['st']['verb']}: {it['cp']['phases'][pk]['kind']}" if k / FPS <= it["t0"] + it["cp"]["duration"] + 1e-6 else f"{it['st']['verb']}: settle")
    frames = []
    nk = nf - 1 if loop else nf
    for r in range(rep):
        for k in range(nk):
            kk = k
            M = body_matrix(res["BD"], kk, pivot)
            fm = [m["name"] for m in marks if int(round(m["t"] * FPS)) == k]
            if loop and k == 0 and r == 0:
                fm = [m["name"] for m in marks if int(round(m["t"] * FPS)) in (0, nf - 1)] if False else fm
            frames.append(dict(t=round((r * nk + k) / FPS, 4), body=np.round(M, 6).reshape(16).tolist(),
                               angles={b: round(float(res["B"][b][kk]) if b in res["B"] else rig.bones[b].rest, 4) for b in rig.order if b != rig.root},
                               lids=lids, label=labs[kk], markers=fm))
    size = rig.height
    cams = {"game": dict(az=35.0, el=14.0, dist=round(3.0 * size, 1), aim=[0.0, round(0.45 * size, 2), 0.0], lens=40),
            "close": dict(az=12.0, el=6.0, dist=round(1.9 * size, 1), aim=[0.0, round(0.5 * size, 2), 0.0], lens=40)}
    sheet = sorted({min(len(frames) - 1, int(round(it["t0"] * FPS + p["t1"] * FPS))) for it in items for p in it["cp"]["phases"]})[:8]
    (out / "frames.json").write_text(json.dumps(dict(fps=FPS, frames=frames, cameras=cams, sheet=sheet)), encoding="utf-8")
    # Clip.rbxmx
    names, root_name, nsrc = pose_names(rig, a.setup, a.pose_names)
    keyed, path_only = write_rbxmx(out / "Clip.rbxmx", name, loop, int(prim.get("priority", 2)), rig, res, names, root_name, marks, None)
    report(a, ctx, items, loop, res, meas, scale, hist, pivot, name, keyed, path_only, nsrc, root_name, rep, out, rpose)
    print(f"{name}: {T:.2f} s, {nf} keys, loop={loop}; wrote action.json frames.json Clip.rbxmx body_track.json report.md to {out}")
    if meas:
        h = hist[-1]
        print(f"clip worst {h['worst']} visible pokes, frames over {GATE['cubes']}: {h['over']}, slide {h['slide']:.3f}, sink {h['sink']:.3f}, retries {h['try_']}, scales {scale or 'none'}")


def past_clean(ranges_path, bones):
    """The 'just past clean' cell (last column) of the first ranges.md row of each bone, as text."""
    out = []
    try:
        for ln in Path(ranges_path).read_text(encoding="utf-8-sig").splitlines():
            cells = [c.strip() for c in ln.strip().strip("|").split("|")]
            if len(cells) > 8 and any(cells[0].split(" (")[0] == b for b in bones) and "rest" in cells[-2:-1] + [cells[-2]]:
                out.append(f"{cells[0]}: {cells[-1]}")
    except OSError:
        pass
    return "; ".join(out[:3]) or "not in the ranges file"


def report(a, ctx, items, loop, res, meas, scale, hist, pivot, name, keyed, path_only, nsrc, root_name, rep, out, rpose):
    rig, ranges = ctx["rig"], ctx["ranges"]
    L = [f"# {name}: report", "", "Brief gate: `motion_brief.py check` exit 0 (run by make_action.py before anything was built).", "", f"Model `{rig.model}`. Sentence: {ctx['brief']['recipe'].get('sentence')!r}. Brief `{Path(a.brief).name}`. "
         f"{res['T']:.3f} s, {res['nf']} keys at 30 fps, loop {loop}. Everything below was measured on this clip's keys; what was not measured is at the end.", ""]
    L += ["## Beats (the 2-frame rule)", "", "| step | phase | seconds | frames at 30 | rule |", "|---|---|---|---|---|"]
    worst_f = 99
    for it in items:
        cp, st = it["cp"], it["st"]
        ph = cp["phases"]
        for p in ph:
            d = p["t1"] - p["t0"]
            fr = d * FPS
            light_act = st["weight"] == "light" and p["kind"] == "action"
            ok = fr >= (1.5 if light_act else 2) - 1e-6
            worst_f = min(worst_f, fr if not light_act else fr + 0.5)
            L.append(f"| {st['verb']} #{it['i'] + 1}{'.' + str(it['rep'] + 1) if it['rep'] else ''} | {p['name']} | {d:.3f} | {fr:.1f} | {'ok' if ok else 'UNDER the floor'} |")
    lagtxt = ", ".join(f"{b} {v}" for b, v in sorted(res["lags"].items()) if v)
    L += ["", "Phase lengths are the recipe's (words.py kept motion_brief.py's own beat rules satisfied in the brief); a Light action may be 1.5 frames.",
          "", f"Overlap: a child bone lags its parent 2 frames at 30 fps (capped at {LAG_CAP}); spring chains (zeta {ZETA}) take their lag from the spring. Frames of lag used: {lagtxt or 'none'}.", ""]
    if ctx.get("capped"):
        L += ["Measured handoff limits used for " + ", ".join(ctx["capped"]) + ".", ""]
    L += ["## Inside the clean ranges", "", "Every angle is clamped to the clean range of the rest row of ranges.md (degrees from the as-built pose), widened to the reach of its role (rigdata.REACH: hips and shoulders 25, tail, neck and head links 20 each way; the clip check, which counts only overlap that shows, decides); a clamp is counted, not hidden.", "", "Widened: " + (", ".join(f"{b} {o[0]:g}..{o[1]:g} -> {n[0]:g}..{n[1]:g}" for b, (o, n) in ctx.get("widened", {}).items()) or "none") + ".", "",
          "| bone | clean | used min..max | clamped frames | worst excess |", "|---|---|---|---|---|"]
    for b in rig.order:
        if b in res["anim"]:
            lo, hi = R.clean_limits(rig, ranges, b)
            c = res["clamp"].get(b)
            L.append(f"| {b} | {lo:g} to {hi:g} | {res['B'][b].min():.1f} .. {res['B'][b].max():.1f} | {c['frames'] if c else 0} | {c['max_deg'] if c else 0} |")
    ms = [b for b in rig.order if b != rig.root and b not in ranges and rig.bones[b].role not in R.SKIP]
    if ms:
        L.append(f"\nNo ranges.md row for {', '.join(ms)}: not moved (a guessed range is never used).")
    pp = pops(res)
    L += ["", "## Pops (largest step per joint per frame at 60 fps, linear between the 30 fps keys)", "",
          "| joint | deg per 60 fps frame | flag (over 10) |", "|---|---|---|"]
    for b, v in list(pp.items())[:12]:
        L.append(f"| {b} | {v:.2f} | {'FLAG' if v > GATE['pop_deg'] else 'ok'} |")
    if not pp:
        L.append("| none | | |")
    L += ["", f"Body (code-moved root, `body_track.json`): rise {res['BD']['rise'].min():.2f} to {res['BD']['rise'].max():.2f} studs, fwd {res['BD']['fwd'].min():.2f} to {res['BD']['fwd'].max():.2f}, "
          f"pitch {res['BD']['pitch'].min():.1f} to {res['BD']['pitch'].max():.1f}, roll {res['BD']['roll'].min():.1f} to {res['BD']['roll'].max():.1f}, "
          f"yaw+turn {(res['BD']['yaw'] + res['BD']['turn']).min():.0f} to {(res['BD']['yaw'] + res['BD']['turn']).max():.0f} deg; rotation pivot (the feet's middle) {np.round(pivot, 2).tolist()}. "
          "These are NOT in the KeyframeSequence (the rig has no root Motor6D): the game moves the root by code from `body_track.json`.", ""]
    pu = res.get("push")
    if pu is not None and pu.max() > 0:
        on = np.nonzero(pu > 0)[0]
        L += [f"Push (a planted foot on a lengthening leg lifts the body instead of sinking; verbs that may leave the ground): "
              f"up to {pu.max():.2f} studs, on {len(on)} frames between {on[0] / FPS:.2f} and {on[-1] / FPS:.2f} s; the other feet "
              "leave the ground by as much on those frames. Included in the rise above and in `body_track.json`.", ""]
    L += ["## Clip check and ground contact", ""]
    if meas is None:
        L.append("Not run: no `--clip` adapter was given.")
    else:
        per, contact = meas["per"], meas["contact"]
        L += [f"Every one of the {res['nf']} key frames was posed on the build's own solids (all bones together, absolute degrees): worst {max(m['cubes'] for m in per)} visible pokes (hidden inside the model, not counted: worst {max(m.get('hidden', 0) for m in per)}), "
              f"frames over {GATE['cubes']}: {sum(m['cubes'] > GATE['cubes'] for m in per)}. Gates: {GATE['cubes']} visible pokes a bone, {GATE['slide']} studs of slide, {GATE['sink']} studs of sink.", ""]
        if contact:
            L += ["| contact bone | lift | sink | slide (on the ground, against rest) |", "|---|---|---|---|"]
            for n, c in contact.items():
                L.append(f"| {n} | {c['lift']:.3f} | {c['sink']:.3f} | {c['slide']:.3f} |")
        L += ["", "Retry loop (the groups that poke, in the failing phase and the one before, are scaled down, by 0.45 to 0.85 in proportion to the excess, and the clip rebuilt, at most 4 times):", "", f"| try | worst visible pokes | frames over {GATE['cubes']} | slide | sink | failing phases |", "|---|---|---|---|---|---|"]
        for h in hist:
            L.append(f"| {h['try_']} | {h['worst']} | {h['over']} | {h['slide']:.3f} | {h['sink']:.3f} | {h['phases'] or 'none'} |")
        sc = {f"{items[key[0]]['st']['verb']}#{items[key[0]]['i'] + 1}.{items[key[0]]['cp']['phases'][key[1]]['name']}{(' ' + key[3]) if len(key) > 3 else (' body rise' if key[2] == 'bf' else ' body')}": round(v, 3) for key, v in scale.items()}
        L += ["", f"Scale used per phase (1.0 = as authored): {sc or 'none: every phase passed as authored'}."]
        h = hist[-1]
        ok = h["worst"] <= GATE["cubes"] and h["slide"] <= GATE["slide"] + 1e-9 and h["sink"] >= -GATE["sink"] - 1e-9
        L.append(f"**Gates: {'PASS' if ok else 'FAIL (after the retries; the numbers above are what is left)'}.**")
    L += ["", "## What the rig could not do", ""]
    notes = []
    for it in items:
        for n in it["cp"]["notes"] + ["RIG CHANGE " + m for m in it["cp"]["missing"]]:
            x = f"{it['st']['verb']}: {n}"
            if x not in notes:
                notes.append(x)
    L += [f"- {n}" for n in notes] or ["- nothing: every group the recipe needs had clean room"]
    wants = {}
    for it in items:
        wants.update(it["st"].get("wants", {}))
    cut = {}                                                   # only the steps whose verb wants that group count
    for key, v in scale.items():
        if len(key) > 3 and key[3] in items[key[0]]["st"].get("wants", {}):
            cut[key[3]] = min(cut.get(key[3], 1.0), v)
    def failed(g, n):          # the group that could not move (before "->", or skipped), in a direction the want is about
        if "RIG CHANGE" in n:
            return g in n
        m = re.search(r"(?:fallback|skipped):? (\w+) (\w+)", n)
        return bool(m) and m.group(1) == g and ("no such group" in n or m.group(2) in wants[g].lower())
    asked = [g for g in wants if any(failed(g, n) for n in notes) or cut.get(g, 1.0) < 0.5]
    if asked:
        L += ["", "## Rig change wanted", ""]
        for g in asked:
            bs = [b for b in rig.order if b != rig.root and group_of(rig, b) == g]
            have = ", ".join(f"{b} clean {R.clean_limits(rig, ranges, b)[0]:g} to {R.clean_limits(rig, ranges, b)[1]:g}" for b in bs if b in ranges) or "no bone with a ranges row"
            why = f"the clip cut it to {cut[g]:.2f} of the authored pose" if cut.get(g, 1.0) < 0.5 else "it fell back or was skipped"
            L.append(f"- **{g}**: {wants[g]}. This rig: {have}; {why}." + (f" Just past clean on this rig: {past_clean(a.ranges or Path(a.rig).with_name('ranges.md'), bs)}" if bs else ""))
    if meas is not None and meas.get("authored_body"):
        ab = meas["authored_body"]
        L += ["", "## How far the gates let the body go", "", "| channel | authored min..max | kept min..max |", "|---|---|---|"]
        for c, (lo, hi) in ab.items():
            L.append(f"| {c} | {lo:.2f} .. {hi:.2f} | {res['BD'][c].min():.2f} .. {res['BD'][c].max():.2f} |")
        L += ["", "The body turns about the middle of the feet, so a pitch or roll lowers one side of the feet (the sink gate) and a bigger crouch sinks all of them; the kept values are what " + f"{GATE['cubes']} visible pokes, {GATE['slide']} studs of slide and {GATE['sink']} studs of sink allow."]
    L += ["", "## Roblox output", "", f"- `Clip.rbxmx`: KeyframeSequence, Linear, 30 keys a second, Loop {loop}, priority {items[0]['st']['priority']}. Pose names: {nsrc}; root pose `{root_name}` (Weight 0).",
          f"- Keyed poses (Weight 1): {', '.join(keyed)}.", f"- Path-only poses (Weight 0, identity): {', '.join(path_only) or 'none'}.",
          f"- Pose CFrame = rotation about the joint's X by (angle - rest) degrees, the AliveKit convention `Transform = CFrame.Angles(rad(angle - rest), 0, 0)`.",
          f"- KeyframeMarkers (for `GetMarkerReachedSignal`): {', '.join(m['name'] + ' @ ' + format(round(m['t'] * FPS) / FPS, '.3f') + ' s' for m in [x for it in items for x in it['markers']]) or 'none'}.",
          "- Body motion is in `body_track.json`, to be applied by code to the anchored root." + ("" if keyed else " NO JOINT MOVES in this clip (the rig had no bone that could answer): the KeyframeSequence is identity poses and the motion is body_track.json alone."), "",
          f"`frames.json`: {len(json.loads((out / 'frames.json').read_text())['frames'])} frames at 30 fps ({rep} repeat{'s' if rep > 1 else ''} of the loop), fields fps, frames[{{t, body, angles, lids, label, markers}}], cameras, sheet; angles are absolute degrees. Cameras are generic (3.0 and 1.9 model heights out).", "",
          "## Not tested", "",
          "- The Luau and the `.rbxmx` have never been loaded in Roblox or Studio (no pose name, weight, marker or priority has been seen working there).",
          "- Poses between the 30 fps keys (Roblox interpolates them) were not clip-checked.",
          "- No render was watched; no true-speed look, no phone.",
          "- Springs and lags are authored values, not measured on a rig in motion beyond the pops above."]
    (out / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
