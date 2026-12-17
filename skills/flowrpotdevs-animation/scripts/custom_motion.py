"""Export approved frame-accurate hinge keys. Does not measure collisions or bind a rig."""
import argparse
import json
import math
from pathlib import Path

import numpy as np

import rigdata
from make_action import names_from_setup, pose_names, write_rbxmx


def check(condition, message):
    if not condition:
        raise ValueError(message)


def export(plan, rig, ranges, out, setup=None):
    fps, end = plan["fps"], plan["endFrame"]
    check(type(fps) is int and fps > 0 and type(end) is int and end > 0, "Use positive integer fps and endFrame")
    check(plan["mode"] in ("loop", "hold", "one-shot"), "Choose loop, hold or one-shot")
    loop = plan["mode"] == "loop"
    check(plan["tracks"], "Specify at least one hinge")
    check(len(rig.order) == len(rig.bones) == 1 + len(list(rig.descendants(rig.root))), "Invalid bone tree")
    samples = {}
    for bone, keys in plan["tracks"].items():
        check(bone in rig.bones and bone != rig.root and rig.bones[bone].scale_range is None,
              f"{bone} is not a hinge")
        check(bone in ranges, f"Missing clean range for {bone}")
        low, high = ranges[bone]
        prev = -1
        for frame, angle in keys:
            check(type(frame) is int and prev < frame <= end, f"{bone} needs increasing frames within the clip")
            check(type(angle) in (int, float) and math.isfinite(angle) and low <= angle <= high,
                  f"{bone} at {frame} outside {low} to {high} degrees")
            prev = frame
        check(keys and keys[0][0] == 0, f"Start {bone} on frame 0")
        check(not loop or keys[0][1] == keys[-1][1], f"Close the loop for {bone}")
        frames, angles = zip(*keys)
        samples[bone] = np.interp(np.arange(end + 1), frames, angles)

    markers = []
    for event in plan.get("markers", []):
        frame = event["frame"]
        check(type(frame) is int and 0 <= frame <= end and event["name"].strip(), "Invalid marker")
        markers.append({"name": event["name"], "t": frame / fps})
    if setup:
        mapping, body = names_from_setup(setup)
        required = set(samples)
        for bone in samples:
            required.update(rig.ancestors(bone))
        check(body and required <= mapping.keys(), "Setup must map the body and all keyed bones and ancestors")
    names, root, source = pose_names(rig, setup, "part")
    check("not unique" not in source and root not in names.values(), "Supply unique part names using --setup")
    out.mkdir(parents=True, exist_ok=False)
    result = {"anim": list(samples), "B": samples, "nf": end + 1}
    write_rbxmx(out / "Clip.rbxmx", plan["name"], loop, 2, rig, result, names, root, markers, None, fps=fps)
    clip = {"seconds": end / fps, "loop": loop, "markers": markers, "body": {},
            "tracks": {b: [[k / fps, float(v)] for k, v in enumerate(values)] for b, values in samples.items()},
            "rest": {b: rig.bones[b].rest for b in rig.order if b != rig.root and b not in samples}}
    data = {"clips": {plan["name"]: clip}, "meta": {"model": rig.model, "fps": fps, "mode": plan["mode"],
            "binding": source, "angles": "absolute degrees from the as-built pose", "collisionChecked": False}}
    (out / "action.json").write_text(json.dumps(data, indent=2, allow_nan=False), encoding="utf8")
    print(f"{end + 1} keys at {fps} fps. Verify binding, combined poses and contacts before delivery.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path)
    parser.add_argument("--rig", required=True)
    parser.add_argument("--ranges", required=True)
    parser.add_argument("--setup")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    try:
        export(json.loads(args.plan.read_text(encoding="utf-8-sig")), rigdata.Rig(args.rig),
               rigdata.read_ranges(args.ranges)[0], args.out, args.setup)
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as error:
        parser.error(str(error))
