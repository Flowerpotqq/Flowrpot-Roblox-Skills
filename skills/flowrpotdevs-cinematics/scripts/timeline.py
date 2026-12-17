"""Check a reveal plan and emit normalized beats. Python 3.10+, standard library only."""
import argparse
import json
import math
from pathlib import Path


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def numeric(value):
    return type(value) in (int, float) and math.isfinite(value)


def compile_plan(plan, action=None, rig=None):
    duration = plan["seconds"]
    require(numeric(duration) and duration > 0, "seconds must be positive")
    repeat = plan.get("repeatSeconds", duration)
    require(numeric(repeat) and repeat > 0, "repeatSeconds must be positive")
    if rig is not None:
        require(rig["model"] == plan["model"], "Wrong rig for this model")
        names = {b["name"] for b in rig["bones"]}
        require(set(plan.get("bones", [])) <= names, "Unknown reveal bone")
    markers = {}
    if action is not None:
        require(action["meta"]["model"] == plan["model"], "Wrong action for this model")
        clip = action["clips"][plan["clip"]]
        require(abs(clip["seconds"] - duration) <= 0.0001, "Clip and shot lengths differ")
        if rig is not None:
            require(set(clip["tracks"]) <= names, "Unknown animation bone")
        for marker in clip.get("markers", []):
            markers.setdefault(marker["name"], []).append(marker["t"])
    elif "clip" in plan:
        raise ValueError("Supply --action for a linked clip")

    beats = []
    for row in plan["beats"]:
        require(("marker" in row) != ("t" in row), "Give either t or marker for each beat")
        if "marker" in row:
            hits = markers.get(row["marker"], [])
            require(len(hits) == 1, f"Missing or ambiguous marker {row['marker']}")
            t = hits[0]
        else:
            t = row["t"]
        require(numeric(t) and 0 <= t <= duration, "Beat outside shot")
        require(not beats or t > beats[-1]["t"], "Combine simultaneous cues in one beat and use increasing times")
        require(row["action"].strip() and row["camera"].strip(), "Each beat needs action and camera direction")
        beats.append({**row, "t": t, "k": t / duration, "repeatT": repeat * (t / duration)})
    require(beats and beats[0]["t"] == 0 and beats[-1]["t"] == duration, "Cover opening and handoff")
    require(plan["exit"].strip() and plan["reducedMotion"].strip(), "Describe exit and reduced motion")
    result = {**plan, "beats": beats}
    json.dumps(result, allow_nan=False)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan")
    parser.add_argument("--action")
    parser.add_argument("--rig")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    try:
        result = compile_plan(load(args.plan), load(args.action) if args.action else None,
                              load(args.rig) if args.rig else None)
        with open(args.out, "x", encoding="utf8") as stream:
            json.dump(result, stream, indent=2, allow_nan=False)
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as error:
        parser.error(str(error))
