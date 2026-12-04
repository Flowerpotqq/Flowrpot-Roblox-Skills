"""Shared by words.py and make_action.py: a recipe step (from vocab.json, scaled by adjectives) turned into poses for one rig.

compile_step(rig, ranges, vocab, step) -> dict with
    phases   [{name, kind, t0, t1, ease, ease_ch, ov}]       seconds from the step's start, on a 1/60 s grid
    bones    [ {bone: offset_deg from rest} per boundary ]   boundary 0 = the start, i-th phase ends at boundary i+1
    body     [ {chan: value} per boundary ]                  rise, fwd in studs; pitch, roll, turn, yaw in degrees
    waves, bias, notes, missing, used_fallback

Offsets are degrees from the bone's rest angle. Amplitude = share x the clean limit on that side x 0.9 (rigdata.USE).
A pose lists the groups it moves; a group a phase does not list keeps its last pose; the settle returns everything to rest
unless the verb ends in a held pose ("end": "hold").
"""
import json
import re
from pathlib import Path

import rigdata as R

FRAME = 1.0 / 60.0                       # phase boundaries sit on a 1/60 s grid (a Light action may be 1.5 frames at 30 fps)
BODY_MAP = {"up": ("pitch", 1), "down": ("pitch", -1), "forward": ("pitch", -1), "back": ("pitch", 1), "left": ("yaw", 1),
            "right": ("yaw", -1), "open": ("pitch", 1), "close": ("pitch", -1), "outward": ("roll", 1), "inward": ("roll", -1)}
ANGLE_CHANS = ("pitch", "roll")          # scaled with the model's height; yaw, turn and the rest are not


def load_vocab(path=None):
    p = Path(path) if path else Path(__file__).with_name("vocab.json")
    v = json.loads(p.read_text(encoding="utf-8-sig"))
    for name, r in v.get("verbs", {}).items():       # an ease_ch key must name a body channel the verb moves, or it is ignored
        moved = {c for ph in r.get("body", {}).values() for c in ph}
        for ph in r.get("phases", []):
            bad = set(ph.get("ease_ch", {})) - moved
            if bad:
                raise ValueError(f"vocab: verb '{name}' phase '{ph['name']}': ease_ch {sorted(bad)} names no body channel it moves "
                                 f"({sorted(moved)}); a turn is 'turn', not 'yaw'")
    return v


def kind_of(name):
    return re.sub(r"\d+$", "", name)


def snap(t):
    return round(t / FRAME) * FRAME


def angle_scale(rig, vocab):
    ref = float(vocab.get("angle_ref_height", 8.0))
    return min(1.4, max(0.6, (ref / rig.height) ** 0.5))


# ---------------------------------------------------------------- one group, one direction
def _apply(rig, ranges, members, direction, share):
    """{bone: offset_deg} for the bones that can answer `direction` and have clean room; {} if none can."""
    out = {}
    for n in members:
        if rig.bones[n].role in R.SKIP:
            continue
        s = rig.sign(n, direction)
        if s == 0:
            continue
        v = s * share
        side = 1 if v >= 0 else -1
        r = R.room(rig, ranges, n, side)
        r_any = max(R.room(rig, ranges, n, 1) or 0.0, R.room(rig, ranges, n, -1) or 0.0)
        if r is None or r_any * R.USE < R.MIN_DEG:
            continue                                    # no ranges.md row, or no clean room at all: this bone cannot answer
        out[n] = side * abs(share) * r * R.USE if share else 0.0
    return out


def _need_for(needs, key):
    base = key.split("@")[0].split(".")[0]
    for nk, nv in needs.items():
        if key == nk or key.startswith(nk + ".") or base == nk:
            return nv
    return None


def resolve_entry(rig, ranges, vocab, needs, key, dirs, amp=1.0):
    """-> (bones {name: offset}, body {chan: value}, notes, missing) for one pose entry of one phase."""
    group = key.split("@")[0].split(".")[0]
    bones, body, notes, missing = {}, {}, [], []
    members = rig.pick(key)
    for d, share in dirs.items():
        share = share * amp
        got = _apply(rig, ranges, members, d, share) if members else {}
        if got:
            for n, v in got.items():
                bones[n] = bones.get(n, 0.0) + v
            continue
        need = _need_for(needs, key)
        if need is None:
            notes.append(f"skipped {key} {d}: " + ("the rig has no such group" if not members else "no bone answers it with clean room"))
            continue
        alts = need.get("fallback") or vocab["fallbacks"].get(group, [])
        for alt in alts:
            if "group" in alt:
                dd = alt.get("map", {}).get(d, d)
                g2 = _apply(rig, ranges, rig.pick(alt["group"]), dd, share * alt.get("scale", 1.0))
                if g2:
                    for n, v in g2.items():
                        bones[n] = bones.get(n, 0.0) + v
                    notes.append(f"fallback: {key} {d} -> {alt['group']} {dd} ({', '.join(sorted(g2))})")
                    break
            else:
                chan, sgn = BODY_MAP[d]
                body[chan] = body.get(chan, 0.0) + sgn * share * float(alt["body"])
                notes.append(f"fallback: {key} {d} -> body {chan} {sgn * share * float(alt['body']):+.1f} deg")
                break
        else:
            missing.append(f"{key} {d}: no bone, no fallback with room (a rig change)")
    return bones, body, notes, missing


def _split_target(t):
    key, d = t.rsplit(":", 1)
    return key, d


# ---------------------------------------------------------------- one step
def compile_step(rig, ranges, vocab, step, initial=None):
    amp = float(step.get("scales", {}).get("amp", 1.0))
    needs = step.get("needs", {})
    ov = float(step.get("overshoot", 0.0))
    notes, missing = [], []
    phases, t = [], 0.0
    for p in step["phases"]:
        sec = snap(max(float(p["seconds"]), 0.0))
        phases.append(dict(name=p["name"], kind=kind_of(p["name"]), t0=t, t1=t + sec, ease=p.get("ease", "sineInOut"),
                           ease_ch=p.get("ease_ch", {}), drift=float(p.get("drift", 0.0))))
        t += sec

    def entries(poses_by_key, scale):
        b, bd, nn, mm = {}, {}, [], []
        for key, dirs in poses_by_key.items():
            if key == "body":
                continue
            rb, rbody, n1, m1 = resolve_entry(rig, ranges, vocab, needs, key, dirs, amp * scale)
            for n, v in rb.items():
                b[n] = b.get(n, 0.0) + v
            for c, v in rbody.items():
                bd[c] = bd.get(c, 0.0) + v
            nn += n1
            mm += m1
        return b, bd, nn, mm

    def body_units(chans, scale=1.0):
        out = {}
        for c, v in chans.items():
            k = amp * scale if c != "turn" else 1.0
            if c in ("rise", "fwd"):
                out[c] = v * k * rig.height
            elif c in ANGLE_CHANS:
                out[c] = v * k * angle_scale(rig, vocab)
            else:
                out[c] = v * k
        return out

    cur_b, cur_body = (dict(initial[0]), dict(initial[1])) if initial else ({}, {})
    start = step.get("start")
    if start:
        sb, sbody, n1, m1 = entries(start.get("poses", {}), 1.0)
        cur_b, cur_body = dict(sb), {**sbody, **body_units(start.get("body", {}))}
        notes += n1
        missing += m1
    nom_b, nom_body, ovs = [dict(cur_b)], [dict(cur_body)], []
    seen = set()
    for ph in phases:
        pb, pbody, n1, m1 = entries(step["poses"].get(ph["name"], {}), 1.0)
        for n in n1 + m1:
            if n not in seen:
                (notes if n in n1 else missing).append(n)
                seen.add(n)
        for c, v in body_units(step.get("body", {}).get(ph["name"], {})).items():
            pbody[c] = pbody.get(c, 0.0) + v
        explicit_b, explicit_body = set(pb), set(pbody)
        if ph["kind"] == "settle" and step.get("end", "rest") == "rest":
            for n in list(cur_b):
                if n not in explicit_b:
                    pb[n] = 0.0
            for c in list(cur_body):
                if c not in explicit_body:
                    pbody[c] = 0.0
        elif ph["kind"] == "hold" and ph["drift"]:
            for n, v in cur_b.items():
                if n not in explicit_b:
                    pb[n] = v * (1 + ph["drift"])
            for c, v in cur_body.items():
                if c not in explicit_body and c not in ("turn", "yaw"):
                    pbody[c] = v * (1 + ph["drift"])
        ovs.append(dict(bones={n: v for n, v in pb.items() if abs(v - cur_b.get(n, 0.0)) > 1e-9},
                        body={c: v for c, v in pbody.items() if abs(v - cur_body.get(c, 0.0)) > 1e-9}) if ph["kind"] == "action" else None)
        cur_b = {**cur_b, **pb}
        cur_body = {**cur_body, **pbody}
        nom_b.append(dict(cur_b))
        nom_body.append(dict(cur_body))
    # overshoot: the action's end key passes its mark by `ov`, the next phase (follow-through) returns to the mark
    for i, o in enumerate(ovs):
        if o:
            o_b = {n: v for n, v in o["bones"].items() if rig.bones[n].role not in R.GROUPS["leg"]}      # a planted foot never overshoots: past the ground is a sink
            o_body = {c: v for c, v in o["body"].items() if c in ("pitch", "roll", "yaw")}
            phases[i]["ov"] = dict(bones={n: (v - nom_b[i].get(n, 0.0)) * ov for n, v in o_b.items()},
                                   body={c: (v - nom_body[i].get(c, 0.0)) * ov for c, v in o_body.items()})
    waves = []
    for w in step.get("waves", []):
        key, d = _split_target(w["target"])
        if key == "body":
            rb, body_u = {}, body_units({d: float(w["share"])})
        else:
            rb, body_u, n1, m1 = resolve_entry(rig, ranges, vocab, needs, key, {d: 1.0}, float(w["share"]) * amp)
            for n in n1 + m1:
                if n not in seen:
                    (notes if n in n1 else missing).append(n)
                    seen.add(n)
        if rb or body_u:
            waves.append(dict(w, bones=rb, body=body_u))
    bias = {"bones": {}, "body": {}}
    for key, dirs in (step.get("bias") or {}).items():
        if key == "body":                                # a constant body offset (pitch, roll in degrees; rise, fwd as a fraction of the height)
            for c, v in body_units(dirs).items():
                bias["body"][c] = bias["body"].get(c, 0.0) + v
            continue
        rb, rbody, n1, m1 = resolve_entry(rig, ranges, vocab, needs, key, dirs, amp)
        for n, v in rb.items():
            bias["bones"][n] = bias["bones"].get(n, 0.0) + v
        for c, v in rbody.items():
            bias["body"][c] = bias["body"].get(c, 0.0) + v
        notes += [x for x in n1 if x not in seen]
    return dict(phases=phases, bones=nom_b, body=nom_body, waves=waves, bias=bias, notes=notes, missing=missing, duration=t)
