"""Check an animation handoff against the planned sockets, Blender bind pose and a sampled take."""

import argparse
import hashlib
import json
import math
import sys
from pathlib import Path

FORMAT = "flowrpot-animation-handoff/1"
BINDINGS_FORMAT = "flowrpot-blender-bindings/1"
SOCKET_TOLERANCE = 0.05
AXIS_DEGREES = 2.0


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def number(x):
    return type(x) in (int, float) and math.isfinite(x)


def vector(x, size):
    return isinstance(x, list) and len(x) == size and all(number(v) for v in x)


def axis_matches(a, b):
    if not (vector(a, 3) and vector(b, 3) and math.hypot(*a) and math.hypot(*b)):
        return False
    cosine = sum(x*y for x, y in zip(a, b)) / (math.hypot(*a) * math.hypot(*b))
    return cosine >= math.cos(math.radians(AXIS_DEGREES))


def check_connection(actual, expected, label):
    issues = []
    if actual.get("parent") != expected["parent"]:
        issues.append(f"{label}: parent should be {expected['parent']}, got {actual.get('parent')}")
    socket = actual.get("socket", actual.get("pivot"))
    if not vector(socket, 3) or math.dist(socket, expected["socket"]) > SOCKET_TOLERANCE:
        issues.append(f"{label}: socket differs from the planned point {expected['socket']} by more than {SOCKET_TOLERANCE} studs")
    if not axis_matches(actual.get("axis"), expected["axis"]):
        issues.append(f"{label}: signed hinge axis should match {expected['axis']} within {AXIS_DEGREES} degrees")
    return issues


def check_plan(rig, spec):
    errors = []
    if rig.get("format") != "flowrpot-rig/1" or spec.get("format") != FORMAT:
        return ["expected flowrpot-rig/1 and flowrpot-animation-handoff/1"]
    if not isinstance(spec.get("motion"), str) or not spec["motion"].strip():
        errors.append("name the requested motion")
    bones = {b["name"]: b for b in rig["bones"]}
    if len(bones) != len(rig["bones"]) or sum(b.get("parent") is None for b in bones.values()) != 1:
        errors.append("rig needs unique bone names and one root")
    for name, b in bones.items():
        if not vector(b.get("pivot"), 3) or not axis_matches(b.get("axis"), b.get("axis")):
            errors.append(f"{name}: rig bone needs a finite pivot and nonzero axis")
        if not number(b.get("restDegrees", 0.)):
            errors.append(f"{name}: restDegrees must be finite")
        chain = {name}
        parent = b.get("parent")
        while parent is not None:
            if parent not in bones or parent in chain:
                errors.append(f"{name}: parent chain is missing a bone or loops")
                break
            chain.add(parent)
            parent = bones[parent].get("parent")

    if errors:
        return errors
    joints = spec.get("joints", [])
    if not joints:
        return errors + ["list the joints needed for the requested motion"]
    names = set()
    for j in joints:
        n = j["bone"]
        if n in names:
            errors.append(f"{n}: duplicate required joint")
        names.add(n)
        if n not in bones:
            errors.append(f"{n}: required bone missing")
            continue
        if not vector(j.get("socket"), 3) or not axis_matches(j.get("axis"), j.get("axis")):
            errors.append(f"{n}: specify the planned socket and a nonzero signed axis")
            continue
        if bones[n].get("role") != j["role"]:
            errors.append(f"{n}: role should be {j['role']}")
        if not all(isinstance(j.get(key), str) and j[key].strip() for key in ("positive", "negative")):
            errors.append(f"{n}: describe what positive and negative angles do")
        minimum = j.get("minimumDegrees", 0)
        if not number(minimum) or minimum < 0:
            errors.append(f"{n}: minimumDegrees must be nonnegative")
        if "sweep" in j and (not vector(j["sweep"], 2) or j["sweep"][0] > j["sweep"][1]):
            errors.append(f"{n}: sweep must be an ordered pair of absolute degrees")
        errors.extend(check_connection(bones[n], j, n))

    walk = spec.get("walk")
    motion = spec.get("motion", "").strip().lower()
    if not walk and not any(number(j.get("minimumDegrees")) and j["minimumDegrees"] > 0 for j in joints):
        errors.append("a non-walk probe needs a minimumDegrees target on a moving joint")
    if motion in {"walk", "walking", "waddle", "stride"} and not walk:
        errors.append("a walk needs a limb and sole contact plan")
    if walk:
        mode = walk.get("mode")
        length = {"articulated": 3, "rigid": 2}.get(mode)
        if length is None:
            errors.append("walk mode must be articulated or rigid")
        contacts = walk.get("contacts", [])
        if (type(walk.get("contactCount")) is not int or walk["contactCount"] < 2
                or len(contacts) != walk["contactCount"] or len({c["name"] for c in contacts}) != len(contacts)):
            errors.append("include the walker's complete list of uniquely named contacts from the motion brief")
        feet, walking_bones = set(), set()
        for c in contacts:
            chain = c.get("chain", [])
            label = c["name"]
            if not length or len(chain) != length or len(set(chain)) != length or set(chain) - names or set(chain) - bones.keys():
                errors.append(f"{label}: list the measured limb chain from hip to levelling ankle")
                continue
            if chain[-1] in feet:
                errors.append(f"{label}: each contact must use a distinct foot bone")
            feet.add(chain[-1])
            walking_bones.update(chain)
            if any(bones[b].get("role") != "leg" for b in chain):
                errors.append(f"{label}: every walking hinge needs the leg role")
            if any(bones[b]["parent"] != a for a, b in zip(chain, chain[1:])):
                errors.append(f"{label}: chain must connect hip to knee and ankle in order")
            if any(not axis_matches(bones[b]["axis"], [1, 0, 0])
                   and not axis_matches(bones[b]["axis"], [-1, 0, 0]) for b in chain):
                errors.append(f"{label}: the sagittal walk solver needs pitch hinges along the X axis")
            if any(bones[a]["pivot"][1] <= bones[b]["pivot"][1] for a, b in zip(chain, chain[1:])):
                errors.append(f"{label}: the hip, knee, and ankle sockets must descend toward the sole")
            if not vector(c.get("pin"), 3):
                errors.append(f"{label}: include a pin point in Roblox bind coordinates")
            sole = c.get("sole", [])
            if len(sole) < 3 or not all(vector(p, 3) for p in sole) or len({tuple(p) for p in sole}) < 3:
                errors.append(f"{label}: sample at least three different baked sole corners")
            elif vector(c.get("pin"), 3) and c["pin"][1] > bones[chain[-1]]["pivot"][1] + SOCKET_TOLERANCE:
                errors.append(f"{label}: ground pin sits above the ankle")
        missing = sorted({j["bone"] for j in joints if j["role"] == "leg"} - walking_bones)
        if missing:
            errors.append("required walking bones are missing from the contact chains: " + ", ".join(missing))
    return errors


def contact_metrics(centres, bottoms, stance, floor):
    """Measure a model-relative bind sample reconstructed into world space at each key."""
    slide = back = stance_lift = 0.
    swings = []
    max_floor_sink = max(0., floor - min(bottoms))
    support = count = touchdowns = 0
    anchor = start = peak = None
    heights = []
    for i, (point, height, down) in enumerate(zip(centres, bottoms, stance)):
        x, _, z = point
        if down:
            support += 1
            if i and not stance[i-1]:
                touchdowns += 1
            stance_lift = max(stance_lift, height - floor)
            if anchor is None:
                anchor = (x, z)
            slide = max(slide, math.dist(anchor, (x, z)))
            if start is not None:
                back = max(back, peak - z)
                swings.append((z - start, max(heights, default=floor) - floor))
                count += 1
            start = peak = None
            heights.clear()
        else:
            anchor = None
            if i and stance[i-1]:
                start = peak = centres[i-1][2]
            if start is not None:
                peak = max(peak, z)
                back = max(back, peak - z)
                heights.append(height)
    return dict(slide=slide, backtrack=back, sink=max_floor_sink, stanceLift=stance_lift,
                swingLift=min((lift for _, lift in swings), default=0.),
                forward=min((forward for forward, _ in swings), default=0.),
                supportFrames=support, completedSwings=count, touchdowns=touchdowns)


def matrices(bones, angles):
    """Pose the bind-space coordinates. Body motion is applied by the caller."""
    import numpy as np

    result = {}
    reference = {b["name"]: b for b in bones}

    def pose(name):
        if name in result:
            return result[name]
        b = reference[name]
        parent = b.get("parent")
        a = math.radians(angles.get(name, b.get("restDegrees", 0.)))
        M = np.eye(4)
        if a:
            ux, uy, uz = u = np.array(b["axis"], dtype=float) / math.hypot(*b["axis"])
            K = np.array(((0., -uz, uy), (uz, 0., -ux), (-uy, ux, 0.)))
            R = math.cos(a)*np.eye(3) + math.sin(a)*K + (1-math.cos(a))*np.outer(u, u)
            pivot = np.array(b["pivot"])
            M[:3, :3], M[:3, 3] = R, pivot - R @ pivot
        result[name] = pose(parent) @ M if parent else M
        return result[name]

    for name in reference:
        pose(name)
    return result


def verify_walk(rig, walk, frames):
    import numpy as np

    track = {c["name"]: ([], [], []) for c in walk["contacts"]}
    errors = []
    floor = walk.get("floorY", 0.)
    limit = {"slide": .08, "backtrack": .08, "sink": .05, "stanceLift": .05, "forward": .10, "swingLift": .05}
    limit.update(walk.get("limits", {}))
    if not number(floor) or any(not number(v) or v < 0 for v in limit.values()):
        return ["floor and walk limits must be finite, with nonnegative limits"], {}
    for f in frames:
        if not vector(f.get("body"), 16) or not isinstance(f.get("stance"), dict):
            return ["each walk sample needs the body matrix and explicit per-foot stance"], {}
        body = np.asarray(f["body"]).reshape(4, 4)
        R = body[:3, :3]
        if (not np.allclose(body[3], (0, 0, 0, 1), atol=1e-5)
                or not np.allclose(R.T @ R, np.eye(3), atol=.001) or np.linalg.det(R) < 0):
            return ["walk sample body must be a rigid transform"], {}
        if not any(f["stance"].get(name) is True for name in track):
            errors.append(f"no supporting foot at t={f['t']} during a walk")
        pose = matrices(rig["bones"], f["angles"])
        for c in walk["contacts"]:
            label = c["name"]
            down = f["stance"].get(label)
            if type(down) is not bool:
                return [f"{label}: missing or invalid stance at t={f['t']}"], {}
            M = body @ pose[c["chain"][-1]]
            centres, bottoms, stance = track[label]
            centres.append((M @ np.array([*c["pin"], 1.]))[:3])
            bottoms.append(float((np.asarray(c["sole"]) @ M[1,:3] + M[1,3]).min()))
            stance.append(down)
    measures = {}
    for label, (centres, bottoms, stance) in track.items():
        m = contact_metrics(centres, bottoms, stance, floor)
        for key in ("slide", "backtrack", "sink", "stanceLift"):
            if m[key] > limit[key]:
                errors.append(f"{label}: {key} {m[key]:.4f} studs exceeds {limit[key]:.4f}")
        for key in ("forward", "swingLift"):
            if m[key] < limit[key]:
                errors.append(f"{label}: {key} {m[key]:.4f} studs is below {limit[key]:.4f}")
        if m["supportFrames"] < 2 or m["completedSwings"] < 1 or m["touchdowns"] < 2:
            errors.append(f"{label}: sample a full swing and at least two touchdowns and support frames")
        measures[label] = {k: int(v) if k in {"supportFrames", "completedSwings", "touchdowns"} else round(float(v), 4)
                           for k, v in m.items()}
    return errors, measures


def check_bake(rig, spec, bindings, pose_data, clearance):
    errors = check_plan(rig, spec)
    report = {"motion": spec.get("motion"), "errors": errors,
              "verifiedScope": "baked joints, overlap and straight walk" if spec.get("walk") else "baked joints, angular sweep and overlap"}
    if errors:
        return {**report, "passed": False}
    if bindings.get("format") != BINDINGS_FORMAT:
        errors.append("missing Blender bind evidence")
    bound = bindings.get("joints", {})
    frames = pose_data.get("frames", [])
    ok_frames = (len(frames) >= 2 and all(number(f.get("t")) and isinstance(f.get("angles"), dict)
                 and all(number(v) for v in f["angles"].values()) for f in frames)
                 and all(a["t"] < b["t"] for a, b in zip(frames, frames[1:])))
    if not ok_frames:
        errors.append("need at least two finite pose samples with increasing times")
    if clearance.get("checkedFrames") != len(frames):
        errors.append("need combined-geometry overlap measurements for every submitted frame")
    worst = clearance.get("worstVisiblePokes")
    maximum = spec.get("maxVisiblePokes", 2)
    if type(worst) is not int or type(maximum) is not int or not 0 <= worst <= maximum <= 12:
        errors.append(f"combined visible pokes {worst} outside the declared 0 to {maximum} limit")
    report["checkedFrames"], report["worstVisiblePokes"] = len(frames), worst
    bones = {b["name"]: b for b in rig["bones"]}
    for j in spec["joints"]:
        name = j["bone"]
        if name not in bound:
            errors.append(f"{name}: missing from the Blender binding")
        else:
            errors.extend(check_connection(bound[name], j, f"{name} Blender binding"))
        sweep = j.get("sweep")
        if not sweep:
            errors.append(f"{name}: provide measured sweep endpoints for the bake")
        if ok_frames and sweep:
            s = [f["angles"].get(name, bones[name].get("restDegrees", 0.)) for f in frames]
            low, high = min(s), max(s)
            if low < sweep[0] - 0.001 or high > sweep[1] + 0.001:
                errors.append(f"{name}: probe reaches {low:.3f} to {high:.3f} outside the measured sweep")
            if high-low < j.get("minimumDegrees", 0):
                errors.append(f"{name}: probe moves {high-low:.3f} degrees, below the requested {j['minimumDegrees']}")
    if ok_frames and spec.get("walk"):
        e, report["contacts"] = verify_walk(rig, spec["walk"], frames)
        errors.extend(e)
    report["passed"] = not errors
    return report


def blender_bindings(armature):
    import bpy

    choices = [o for o in bpy.context.scene.objects if o.type == "ARMATURE" and (armature is None or o.name == armature)]
    if len(choices) != 1:
        raise ValueError("select the intended Blender armature by --armature")
    arm, = choices

    def rb(v):
        return [float(v[0]), float(v[2]), -float(v[1])]

    out = {}
    for b in arm.data.bones:
        axis = arm.matrix_world.to_3x3() @ b.matrix_local.to_3x3().col[1]
        out[b.name] = dict(parent=b.parent.name if b.parent else None,
                           socket=rb(arm.matrix_world @ b.head_local), axis=rb(axis.normalized()))
    return {"format": BINDINGS_FORMAT, "joints": out}


def main(argv=None):
    args = sys.argv[1:] if argv is None else argv
    if "--" in args:
        args = args[args.index("--")+1:]
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    plan = sub.add_parser("plan", help="check the requested connections against rig.json")
    bake = sub.add_parser("bake", help="check the baked connections and motion evidence")
    binds = sub.add_parser("blender-binds", help="record the active Blender file's rest sockets")
    for p in (plan, bake):
        p.add_argument("rig")
        p.add_argument("handoff")
        p.add_argument("--out")
    for arg in ("bindings", "frames", "clearance"):
        bake.add_argument("--"+arg, required=True)
    binds.add_argument("--armature")
    binds.add_argument("--out", required=True)
    a = parser.parse_args(args)
    try:
        if a.command == "blender-binds":
            save_json(a.out, blender_bindings(a.armature))
            return 0
        rig, spec = read_json(a.rig), read_json(a.handoff)
        if a.command == "plan":
            errors = check_plan(rig, spec)
            report = {"motion": spec.get("motion"), "errors": errors, "passed": not errors}
        else:
            evidence = read_json(a.clearance)
            if (str(evidence.get("rigSha256", "")).lower() != digest(a.rig)
                    or str(evidence.get("framesSha256", "")).lower() != digest(a.frames)):
                raise ValueError("overlap evidence must match the exact rig and pose files")
            report = check_bake(rig, spec, read_json(a.bindings), read_json(a.frames), evidence)
        if a.out:
            save_json(a.out, report)
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1
    except (ValueError, KeyError, TypeError, OSError) as e:
        print(f"Invalid handoff or evidence: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
