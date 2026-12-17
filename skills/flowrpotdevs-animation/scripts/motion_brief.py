#!/usr/bin/env python3
"""Check a motion brief before anything is animated.

Run:  python scripts/motion_brief.py check BRIEF.json [--out brief.md]
      python scripts/motion_brief.py blank > BRIEF.json

Exit 0: the brief is complete and passes the rule checks (the beats are printed and brief.md written).
Exit 2: fields are missing; each is printed with the question to ask, its options and the default.
Exit 3: complete, but a rule check failed.

The numbers are starting values from references/timing.md. Seconds are the truth; frames are
rounded at 30 and 60 fps. The brief may be UTF-8 with or without a byte-order mark, or UTF-16 with one
(PowerShell's `>` writes those).

Game creatures: a brief with a "game" block {"anatomy", "state", "rarity", "shows", "signature"} is the brief
of a creature that must play a game's full motion set. Then anatomy, state and rarity are required (exit 2 asks
for them), and "shows" must answer every must-show item of each anatomy (references/game-motion.md section 2)
with how this brief shows it, or "n/a: <why>" (exit 2 lists the unanswered items). The names are checked
against the game profile below; the sound rule, the signature moves owed and the spawn sequence's length are
printed; the written brief carries the quality and avoid list (check 47). A brief without the block is checked
as before.

      python scripts/motion_brief.py set BRIEF.json [BRIEF.json | DIR ...]
checks one creature's motion set (check 44): every brief is checked, the briefs are grouped by "subject", and
each subject must have a brief for every state in GAME_STATES (Epic and up: an idle and a reveal marked
"signature": true). Exit 0 complete, 2 states missing, 3 a brief failed its own check.

Light moves: the action may be 1.5 frames at 30 fps (0.05 s, 3 at 60), the one beat allowed under 2 frames,
and it only has to be no longer than the anticipation (not half of it). Lesson 2026-11-29 in lessons.md.
"""
import json
import math
import sys
from pathlib import Path

# beats in frames at 30 fps: (anticipation, action, hit_stop, follow_through, settle), low-high
WEIGHT = {
    "light": ((2, 3), (1, 2), (0, 1), (3, 4), (4, 5)),
    "medium": ((4, 6), (2, 3), (2, 2), (4, 6), (6, 8)),
    "heavy": ((9, 14), (3, 4), (3, 4), (6, 9), (10, 14)),
    "colossal": ((18, 30), (4, 6), (4, 6), (10, 15), (18, 24)),
}
# agility step: (anticipation s low-high, action frames, overshoot % low-high, settle s)
AGILITY = {
    1: ((0.03, 0.07), 1, (3, 5), 0.15),
    2: ((0.07, 0.13), 2, (5, 10), 0.23),
    3: ((0.13, 0.20), 3, (8, 12), 0.32),
    4: ((0.30, 0.47), 4, (10, 16), 0.42),
    5: ((0.60, 1.00), 5, (12, 20), 0.64),
}
BEATS = ("anticipation", "action", "hit_stop", "follow_through", "settle")

# The default game profile: an EXAMPLE of what a game asks of its creatures (references/game-motion.md).
# Replace GAME_STATES, ANATOMY and OPENING_S with your own game's states, body plans and spawn-sequence lengths;
# everything below reads them, so nothing else needs to change.
GAME_STATES = ("idle", "locomotion", "turning", "start and stop", "spawn arrival", "reveal", "carried",
               "recover", "return home", "personality")
ANATOMY = {  # each body plan's must-show items, and how a brief usually shows them
    "biped": {
        "footfalls": "a FootDown marker per foot and a contact that reads (the body dips, dust)",
        "arms and body": "arms counter-swing the legs; the torso rolls toward the planted foot",
    },
    "quadruped": {
        "gait": "footfall order hind, same-side fore, other hind, other fore at duty 0.75",
        "weight transfer": "the body rolls and drops over the planted pair",
        "tail and head": "the head nods against the hips; the tail lags the hips 2-3 frames a link",
    },
    "floating": {
        "hover": "one smooth bob (no noise above 0.5 Hz), contact points never meant to touch",
        "sway": "hanging parts (tentacles, fins) lag as springs at damping 0.6",
        "banking and acceleration": "rolls into turns; nose down speeding up, nose up braking",
    },
    "winged": {
        "wingbeats": "the flap cycle: fold on the way up, the tip trails the wrist, the body answers",
        "banking": "the whole body rolls into a turn, the outer wing higher",
        "glide transitions": "flap to glide blends over 0.3 s or more, settling with overshoot",
    },
    "blob": {
        "squash and stretch": "scaled in code with the volume kept (height x width^2 about 1)",
        "bounce and recovery": "squash on landing, stretch on take-off, overshoot back to round",
    },
    "serpentine": {
        "segmented movement": "a travelling wave, a fixed phase step per segment",
        "follow-through": "each segment a spring at damping 0.6; the tip lags most",
    },
    "titan": {
        "heavy moves": "the Colossal (or Heavy) weight row, slow peaks",
        "anticipation": "18-30 frames of wind-up on the big moves",
        "impacts": "every contact lands: dust, a short hit-stop, camera trauma near the player",
    },
    "multi-legged": {
        "gait": "a gait that fits the leg count: six legs wave or tripod",
    },
}
QUALITY = ("anticipation", "weight", "follow-through", "secondary motion", "exaggeration", "personality",
           "clear silhouette", "smooth transitions")
AVOID = ("sliding feet", "floating contact points", "unnatural deformation", "jitter", "disconnected limbs",
         "excessive speed", "robotic movement", "identical motion across unrelated species")
GAME_QUESTIONS = {
    "game.anatomy": ("Anatomy (Q42)?", " | ".join(ANATOMY), "from the rig and the design sheet"),
    "game.state": ("Which state of the motion set (Q43)?", " | ".join(GAME_STATES), "none: always ask"),
    "game.rarity": ("Rarity (Q44)?", "common | uncommon | rare | epic | legendary", "from the design sheet"),
}
# the example profile's whole spawn sequence (whatever delivers the creature, its arrival and its reveal) in seconds by
# rarity; the keys are also the accepted rarities, matching the rows in scripts/alivekit-rows/rarity.json
OPENING_S = {"common": 1.5, "uncommon": 1.5, "rare": 2.0, "epic": 3.0, "legendary": 4.0}

# the eight fields: key path, question, options, default
HARD_EIGHT = [
    ("purpose", "What is it for?", "gameplay action | idle or ambient | locomotion | cutscene or reveal | showcase", "gameplay action"),
    ("trigger", "Who triggers it?", "player | enemy or NPC | ambient", "none: always ask"),
    ("weight", "Weight class of the mover?", "light | medium | heavy | colossal", "none: always ask"),
    ("agility", "Agility step?", "1 twitchy | 2 agile | 3 athletic | 4 heavy | 5 colossal", "3"),
    ("anticipation.kind", "What is the anticipation?", "wind back | crouch | inhale | clench | none", "wind back"),
    ("follow_through.overshoot_percent", "How much overshoot?", "0 | 8-12 | 15-20", "10"),
    ("secondary.chains", "Which parts lag behind?", "list from rig.json: tail, neck, wings, ears, jaw", "all chains in the rig"),
    ("effects", 'Which effects? (a list, or the word "none")', "none | trail | lightning trail | impact frame | burst | dust | custom", "none: always ask"),
    ("playback.mode", "One-shot, loop or hold?", "one-shot | loop | hold", "one-shot"),
]
BLANK = {
    "name": "", "subject": "", "size_studs": None, "reference": "",
    "purpose": None, "trigger": None, "reactable": None, "camera": "phone, 20-40 studs",
    "weight": None, "agility": None, "mood": "neutral",
    "anticipation": {"kind": None, "seconds": None, "hold": "drift"},
    "follow_through": {"overshoot_percent": None, "settle_seconds": None, "hit_stop_seconds": None},
    "secondary": {"chains": None, "floppiness": "medium", "face": "eyes wide, blink in the settle"},
    "effects": None,
    "playback": {"mode": None, "fps": 30, "layers_under": ["breath", "blink"]},
    "locomotion": {"speed_studs_per_s": None, "stride_studs": None, "period_s": None, "hip_height_studs": None},
    "flight": {"mode": None, "wingspan_studs": None},
    "game": {"anatomy": None, "state": None, "rarity": None, "shows": {}, "signature": False},
    "defaults_taken": [],
}


def get(d, path):
    for key in path.split("."):
        if not isinstance(d, dict) or d.get(key) is None:
            return None
        d = d[key]
    return d


def read_json(path):
    raw = Path(path).read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):
        return json.loads(raw.decode("utf-16"))
    return json.loads(raw.decode("utf-8-sig"))


def missing(brief):
    out = [row for row in HARD_EIGHT if get(brief, row[0]) in (None, "", [])
           and not (row[0] == "secondary.chains" and get(brief, row[0]) == [])]
    purpose = str(brief.get("purpose") or "").lower()
    if "locomotion" in purpose:
        for key, q in (("locomotion.speed_studs_per_s", "Speed in studs a second?"), ("locomotion.stride_studs", "Stride length in studs?")):
            if get(brief, key) is None:
                out.append((key, q, "a number", "none: always ask"))
    if get(brief, "flight.wingspan_studs") is not None and get(brief, "flight.mode") is None:
        out.append(("flight.mode", "Hover, cruise or take-off?", "hover | cruise | take-off", "none: always ask"))
    if is_game(brief):
        out += game_missing(brief)
    return out


def is_game(brief):
    g = brief.get("game") or {}
    return isinstance(g, dict) and any(g.get(k) for k in ("anatomy", "state", "rarity", "shows", "signature"))


def kinds_of(brief):
    kinds = (brief.get("game") or {}).get("anatomy") or []
    canon = {norm(k): k for k in ANATOMY}
    return [canon.get(norm(k), norm(k)) for k in ([kinds] if isinstance(kinds, str) else kinds)]


def game_missing(brief):
    """A game creature's brief: anatomy, state and rarity asked, and every must-show item answered."""
    out = []
    for key, (q, opts, default) in GAME_QUESTIONS.items():
        if get(brief, key) in (None, "", []):
            out.append((key, q, opts, default))
    shows = {norm(k): v for k, v in ((brief.get("game") or {}).get("shows") or {}).items()}
    for kind in kinds_of(brief):
        for item, how in ANATOMY.get(kind, {}).items():
            answer = str(shows.get(norm(item)) or "").strip()
            if not answer or norm(answer) in ("n/a", "na", "none"):
                out.append((f"game.shows.{item}", f"{kind}: how does this brief show {item}? (or 'n/a: why' for this state)",
                            how, "none: always ask"))
    return out


def beats(brief):
    """Seconds per beat: the weight table's middle, pulled toward the agility step, then overrides."""
    w = WEIGHT[str(brief["weight"]).lower()]
    ag = AGILITY[int(brief["agility"])]
    sec = {name: (lo + hi) / 2 / 30 for name, (lo, hi) in zip(BEATS, w)}
    sec["anticipation"] = (sec["anticipation"] + sum(ag[0]) / 2) / 2
    sec["settle"] = (sec["settle"] + ag[3]) / 2
    if str(get(brief, "anticipation.kind")).lower() == "none":
        sec["anticipation"] = 0.0
    for name, key in (("anticipation", "anticipation.seconds"), ("settle", "follow_through.settle_seconds"), ("hit_stop", "follow_through.hit_stop_seconds")):
        if get(brief, key) is not None:
            sec[name] = float(get(brief, key))
    # with the table's own anticipation, the table's action must obey rule 2 (lesson 2026-12-03): at most half the
    # anticipation (Light: at most all of it), never under the beat floor. A Medium move at agility 3 failed by
    # 0.01 frame before this. A brief that sets anticipation.seconds is checked against the table's action as it is.
    light = str(brief["weight"]).lower() == "light"
    if sec["anticipation"] > 0 and get(brief, "anticipation.seconds") is None:
        floor = (1.5 if light else 2) / 30
        sec["action"] = max(floor, min(sec["action"], sec["anticipation"] * (1.0 if light else 0.5)))
    return sec


def rule_checks(brief, sec):
    bad, note = [], []
    f30 = {k: v * 30 for k, v in sec.items()}
    light = str(brief.get("weight")).lower() == "light"
    share = 1.0 if light else 0.5  # a Light anticipation is itself only 2-3 frames
    if sec["anticipation"] > 0 and f30["action"] > f30["anticipation"] * share + 1e-9:
        bad.append(f"action ({f30['action']:.1f} f) is longer than {'the' if light else 'half the'} anticipation ({f30['anticipation']:.1f} f): the action is the shortest beat; "
                   "lengthen the anticipation (anticipation.seconds) or choose a slower agility step")
    for k in ("anticipation", "action", "follow_through", "settle"):
        floor = 1.5 if (light and k == "action") else 2
        if 0 < f30[k] < floor - 1e-9:
            bad.append(f"{k} is {f30[k]:.1f} frames at 30 fps: no beat under {floor:g} frames")
    if brief.get("reactable") and f30["anticipation"] < 8:
        bad.append(f"a move the player must react to needs at least 8 frames of anticipation (has {f30['anticipation']:.1f})")
    ov = float(get(brief, "follow_through.overshoot_percent"))
    if ov > 20:
        bad.append(f"overshoot {ov:g}% is past 20%")
    eff = brief.get("effects")
    if isinstance(eff, list):
        flashes = [e for e in eff if isinstance(e, dict) and "flash" in str(e.get("kind", "")).lower() and e.get("full_screen")]
        total = sum(sec.values()) or 1
        if len(flashes) / total > 2:
            bad.append(f"{len(flashes)} full-screen flashes in {total:.2f} s: at most 2 a second")
        for e in eff:
            if isinstance(e, dict) and not e.get("marker"):
                bad.append(f"effect {e.get('name', '?')} has no marker")
    elif str(eff).lower() != "none":
        bad.append('effects must be a list of rows or the word "none"')
    loco = brief.get("locomotion") or {}
    if loco.get("speed_studs_per_s") and loco.get("stride_studs"):
        period = loco["stride_studs"] / loco["speed_studs_per_s"]
        note.append(f"walk period = stride / speed = {period:.2f} s")
        if loco.get("period_s") and abs(loco["period_s"] - period) > 0.02 * period:
            bad.append(f"period {loco['period_s']} s does not match stride / speed ({period:.2f} s): the feet will slide")
    hip = loco.get("hip_height_studs")
    if hip:
        v_fr = math.sqrt(0.08 * 35.0 * hip)  # walk.md: Froude 0.08 at real-scale gravity
        note.append(f"real-world pace for a {hip:g}-stud hip: about {v_fr:.2f} studs/s, stride {1.08 * hip:.2f} before the clean-range cap")
        if loco.get("speed_studs_per_s") and loco["speed_studs_per_s"] > 1.5 * v_fr:
            note.append(f"speed {loco['speed_studs_per_s']:g} is over 1.5x the real-world pace: it will look frantic (walk.md, Step timing)")
    if get(brief, "playback.mode") == "loop":
        note.append("loop: the beat table above times one reaction at this weight; the loop periods, breaks and stride live in the rows (alive.md, walk.md)")
    span = get(brief, "flight.wingspan_studs")
    if span:
        rate = 3.5 * math.sqrt(2 / span) * {"cruise": 0.85, "hover": 1.0, "take-off": 1.3}.get(str(get(brief, "flight.mode")).lower(), 1.0)
        note.append(f"flap rate about {rate:.2f} Hz, period {1 / rate:.2f} s ({round(30 / rate)} frames at 30 fps)")
        if 30 / rate < 8:
            bad.append("a flap cycle needs at least 8 frames at 30 fps")
    if not brief.get("reference"):
        note.append("no reference named: find one, or write 'none found'")
    game_checks(brief, sec, bad, note)
    return bad, note


def norm(word):
    return " ".join(str(word).lower().replace("_", " ").replace("-", " ").split())


def game_checks(brief, sec, bad, note):
    """The game block (game-motion.md). Unknown names fail; the rest are notes."""
    if not is_game(brief):
        return
    g = brief.get("game") or {}
    for kind in kinds_of(brief):
        if kind in ANATOMY:
            note.append(f"anatomy {kind} must show: " + "; ".join(f"{k} ({v})" for k, v in ANATOMY[kind].items()))
        else:
            bad.append(f"game.anatomy '{kind}' is not one of: {', '.join(ANATOMY)}")
    if "titan" in kinds_of(brief) and str(brief.get("weight")).lower() in ("light", "medium"):
        bad.append("a titan moves on the Heavy or Colossal weight row (game-motion.md section 2: heavy movements)")
    state = norm(g.get("state") or "")
    if state and state not in GAME_STATES:
        bad.append(f"game.state '{state}' is not one of: {', '.join(GAME_STATES)}")
    rarity = norm(g.get("rarity") or "")
    if rarity and rarity not in OPENING_S:
        bad.append(f"game.rarity '{rarity}' is not one of: {', '.join(OPENING_S)}")
        return
    if not rarity:
        return
    if rarity in ("common", "uncommon"):
        note.append("sound: may use a shared sound family, pitched and timed for this species")
    else:
        note.append("sound: unique creature sounds (rarity Rare or above)")
    if rarity in ("epic", "legendary"):
        note.append("owed: a signature idle and a signature reveal (Epic and above)")
        if state in ("idle", "reveal") and not g.get("signature"):
            note.append(f"this {state} is not marked \"signature\": true; the set check (motion_brief.py set) will ask for one")
    if state in ("spawn arrival", "reveal"):
        total = sum(sec.values())
        target = OPENING_S[rarity]
        note.append(f"spawn sequence target for {rarity}: about {target:g} s for the delivery, the arrival and the reveal together "
                    "(OPENING_S); skippable from Epic up, and the server's result never waits on the clip")
        if total > target:
            note.append(f"this {state} lasts {total:.2f} s, past the whole sequence's {target:g} s: cut a hold or overlap the delivery")
    if state == "carried":
        note.append("carried: visual only; every part CanCollide false and massless, the root follows the carrier's attachment")
    if state in ("spawn arrival", "reveal", "carried", "recover"):
        note.append("cut to idle: the state must be safe to cut to the idle at any frame (a skip, a pick-up, a rejoin)")
    note.append("size tiers: if the game scales its creatures, the motion must hold at every size (game-motion.md, Size tiers)")


def sheet(brief, sec, notes):
    rows = "\n".join(f"| {k.replace('_', ' ')} | {v:.3f} | {round(v * 30)} | {round(v * 60)} |" for k, v in sec.items())
    eff = brief["effects"]
    eff_txt = "none" if not isinstance(eff, list) else "\n".join("- " + json.dumps(e) for e in eff)
    return f"""# MOTION BRIEF: {brief.get('name') or 'unnamed'}

Subject: {brief.get('subject') or '?'} | Size: {brief.get('size_studs') or '?'} studs | Reference: {brief.get('reference') or 'none named'}
Purpose: {brief['purpose']} | Triggered by: {brief['trigger']} | Reactable: {brief.get('reactable')} | Camera: {brief.get('camera')}
Weight: {brief['weight']} | Agility: {brief['agility']} | Mood: {brief.get('mood')}
Game creature: {game_line(brief)}
Playback: {get(brief, 'playback.mode')} at {get(brief, 'playback.fps') or 30} fps keys | Underneath: {', '.join(get(brief, 'playback.layers_under') or []) or 'nothing'}

## Beats

| Beat | Seconds | Frames at 30 | Frames at 60 |
|---|---|---|---|
{rows}
| total | {sum(sec.values()):.3f} | {round(sum(sec.values()) * 30)} | {round(sum(sec.values()) * 60)} |

Anticipation: {get(brief, 'anticipation.kind')}, hold: {get(brief, 'anticipation.hold')}
Overshoot: {get(brief, 'follow_through.overshoot_percent')}%
Secondary: {get(brief, 'secondary.chains')} ({get(brief, 'secondary.floppiness')}); face: {get(brief, 'secondary.face')}

## Effects and sound

{eff_txt}

## Notes

{chr(10).join('- ' + n for n in notes) or '- none'}
- Defaults taken: {', '.join(brief.get('defaults_taken') or []) or 'none'}
{game_section(brief)}
APPROVED BY: (nothing is built before this line is filled)
"""


def game_line(brief):
    g = brief.get("game") or {}
    if not is_game(brief):
        return "not a game creature"
    sig = " | signature" if g.get("signature") else ""
    return f"anatomy {' and '.join(kinds_of(brief)) or '?'} | state {g.get('state') or '?'} | rarity {g.get('rarity') or '?'}{sig}"


def game_section(brief):
    """The ANATOMY MUST-SHOW answers and the quality and avoid list (check 47), for the report to answer."""
    if not is_game(brief):
        return ""
    shows = {norm(k): v for k, v in ((brief.get("game") or {}).get("shows") or {}).items()}
    rows = [f"| {kind} | {item} | {shows.get(norm(item), '?')} |" for kind in kinds_of(brief) for item in ANATOMY.get(kind, {})]
    q = "\n".join(f"- [ ] {x}: shown by ..." for x in QUALITY)
    a = "\n".join(f"- [ ] no {x}: ruled out by ..." for x in AVOID)
    return f"""
## Anatomy must-show (game-motion.md section 2)

| Anatomy | Item | How this brief shows it |
|---|---|---|
{chr(10).join(rows)}

## Quality and avoid (check 47: the report names the check for each line)

{q}
{a}
"""


def check_one(path):
    """(exit code, brief or None, text) for one brief, the same verdict as `check` without writing files."""
    try:
        brief = read_json(path)
    except (OSError, ValueError) as err:
        return 1, None, f"unreadable: {err}"
    gaps = missing(brief)
    if gaps:
        return 2, brief, "missing " + ", ".join(k for k, *_ in gaps)
    if str(brief["weight"]).lower() not in WEIGHT or int(brief["agility"]) not in AGILITY:
        return 2, brief, "weight or agility out of range"
    bad, _ = rule_checks(brief, beats(brief))
    return (3, brief, "; ".join(bad)) if bad else (0, brief, "ok")


def check_set(args):
    """Check 44: one creature's motion set (every state in GAME_STATES), each with a brief that passes its own check."""
    files = []
    for a in args:
        p = Path(a)
        files += sorted(p.glob("*.json")) if p.is_dir() else [p]
    subjects = {}
    for f in files:
        code, brief, text = check_one(f)
        if brief is None or not is_game(brief):
            print(f"  skip {f.name}: {text if brief is None else 'not a game creature brief'}")
            continue
        subjects.setdefault(brief.get("subject") or "?", []).append((f, code, brief, text))
    if not subjects:
        print("NO GAME BRIEFS: give the briefs of one creature (files or a folder)")
        return 2
    worst = 0
    for subject, rows in subjects.items():
        print(f"{subject}:")
        have, sig = {}, set()
        rarities = {norm((b.get("game") or {}).get("rarity") or "") for _, _, b, _ in rows} - {""}
        for f, code, brief, text in rows:
            g = brief.get("game") or {}
            state = norm(g.get("state") or "")
            have.setdefault(state, []).append((f.name, code))
            if g.get("signature"):
                sig.add(state)
            print(f"  {state or '?':17s} {f.name}: {['ok', 'unreadable', 'NOT READY', 'RULE FAIL'][code]}" + ("" if code == 0 else f" ({text})"))
            worst = max(worst, 3 if code == 3 else 0)
        absent = [s for s in GAME_STATES if s not in have]
        if len(rarities) > 1:
            print(f"  rarity differs between briefs: {', '.join(sorted(rarities))}")
            worst = max(worst, 3)
        if rarities & {"epic", "legendary"}:
            absent += [f"signature {s}" for s in ("idle", "reveal") if s not in sig]
        if any(code == 2 for r in have.values() for _, code in r):
            worst = max(worst, 2)
        if absent:
            print(f"  MISSING: {', '.join(absent)}")
            worst = max(worst, 2)
        else:
            print("  every state has a brief (each still needs its yes and a clip or row: check 44)")
    return worst


def main(argv):
    if len(argv) >= 2 and argv[1] == "blank":
        print(json.dumps(BLANK, indent=2))
        return 0
    if len(argv) >= 3 and argv[1] == "set":
        return check_set(argv[2:])
    if len(argv) < 3 or argv[1] != "check":
        print(__doc__)
        return 1
    path = Path(argv[2])
    brief = read_json(path)
    gaps = missing(brief)
    if gaps:
        print(f"NOT READY: {len(gaps)} field(s) missing. Ask (4 to 6 a round):")
        for key, q, opts, default in gaps:
            print(f"  {key}: {q}\n      options: {opts}\n      default: {default}")
        return 2
    if str(brief["weight"]).lower() not in WEIGHT or int(brief["agility"]) not in AGILITY:
        print("NOT READY: weight must be light, medium, heavy or colossal; agility 1 to 5")
        return 2
    sec = beats(brief)
    bad, notes = rule_checks(brief, sec)
    out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else path.with_name(path.stem + ".brief.md")
    out.write_text(sheet(brief, sec, notes), encoding="utf-8")
    for k, v in sec.items():
        print(f"  {k:15s} {v:6.3f} s  {round(v * 30):3d} f@30  {round(v * 60):3d} f@60")
    for n in notes:
        print("  note:", n)
    if bad:
        print("RULE CHECK FAILED:")
        for b in bad:
            print("  -", b)
        return 3
    print(f"OK: brief complete. Wrote {out}. Show it and wait for a yes.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
