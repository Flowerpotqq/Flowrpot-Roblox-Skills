#!/usr/bin/env python3
"""Plain words to a motion brief draft.

    python scripts/words.py "make it roar and stomp" --rig rig.json [--ranges ranges.md] [--rarity Rare] [--out brief.json]
    python scripts/words.py --list                  # the verbs and adjectives this vocabulary knows

Reads the sentence, finds verbs (with aliases), adjectives, "X and Y" sequences and "when ..." triggers, builds each verb's
recipe from vocab.json scaled by the adjectives, resolves it against the rig and its clean ranges (so fallbacks and rig
changes show now), and writes a brief draft in motion_brief.py's format plus a `recipe` block that make_action.py builds from.
It prints the brief's questions with the defaults filled and the words it did not know. Nothing is made: the person must
reply yes to the brief first (SKILL.md, section 1). Exit 0 when the draft passes motion_brief.py check, 2 when no verb was
found, 3 when the check fails.
"""
import argparse
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import motion_brief as MB  # noqa: E402
import motionplan as MP  # noqa: E402
import rigdata as R  # noqa: E402

PLAIN = {
    "purpose": "What is it for: a gameplay move, an idle, locomotion, a cutscene or a showcase?",
    "trigger": "Who sets it off: the player, an enemy or NPC, or nobody (ambient)?",
    "weight": "How heavy should it feel: light, medium, heavy or colossal?",
    "agility": "How quick on its feet, from 1 twitchy to 5 colossal?",
    "anticipation.kind": "Should it wind up first? A quick flick, a short wind-up or a big obvious one?",
    "follow_through.overshoot_percent": "How springy at the end: none, a little, or rubbery?",
    "secondary.chains": "Which parts should lag behind (tail, neck, wings, ears, jaw)?",
    "effects": "Any effects or sound (dust, a ring, a trail, a flash), or none?",
    "playback.mode": "Play once and return to idle, loop, or hold the last pose?",
}


# ---------------------------------------------------------------- reading the sentence
def aliases_of(vocab):
    out = {}
    for name, v in vocab["verbs"].items():
        for a in v["aliases"] + [name]:
            out[a.lower()] = name
    return out


def find_trigger(text, vocab):
    m = re.search(r"\b(when|whenever|if|once)\b\s+(.*?)(?=\s+(?:and|then)\b|,|$)", text)
    if not m:
        return text, None
    phrase = m.group(0).strip()
    words = set(re.findall(r"[a-z']+", m.group(2)))
    for ev, t in vocab["triggers"].items():
        if words & set(t["words"]):
            trig = dict(event=ev, text=phrase, who=t["who"], note=t["note"], known=True)
            break
    else:
        trig = dict(event="custom:" + re.sub(r"[^a-z]+", "_", m.group(2)).strip("_"), text=phrase, who="player",
                    note="not in vocab.json: ask which game event this is", known=False)
    return (text[:m.start()] + " " + text[m.end():]).strip(), trig


def parse(text, vocab, model=""):
    """-> (items, unknown). items: ('verb', name, said) | ('adj', name, strength) | ('and',)"""
    text = text.lower()
    text, trig = find_trigger(text, vocab)
    toks = re.findall(r"[a-z']+|,", text)
    al = aliases_of(vocab)
    adj_names = set(vocab["adjectives"]) | set(vocab["adjective_aliases"])
    stop = set(vocab["stop"]) | set(vocab["generic_nouns"]) | set(re.findall(r"[a-z]+", model.lower()))
    items, unknown, i, strength = [], [], 0, 1.0
    while i < len(toks):
        t = toks[i]
        hit = next((n for n in (3, 2, 1) if i + n <= len(toks) and " ".join(toks[i:i + n]) in al), 0)
        if hit:
            said = " ".join(toks[i:i + hit])
            items.append(("verb", al[said], said))
            i += hit
            strength = 1.0
        elif t in adj_names:
            items.append(("adj", vocab["adjective_aliases"].get(t, t), strength))
            i += 1
            strength = 1.0
        elif t in vocab["intensifiers"]:
            strength = vocab["intensifiers"][t]
            i += 1
        elif t in ("and", "then", ",", "plus"):
            items.append(("and",))
            i += 1
        else:
            if t not in stop:
                unknown.append(t)
            i += 1
    return items, unknown, trig


def group_steps(items):
    """Attach adjectives to verbs: those just before a verb, else those just after it (an adverb)."""
    verbs = [k for k, it in enumerate(items) if it[0] == "verb"]
    steps = []
    for n, k in enumerate(verbs):
        lo = verbs[n - 1] + 1 if n else 0
        hi = verbs[n + 1] if n + 1 < len(verbs) else len(items)
        before, j = [], k - 1
        while j >= lo and items[j][0] != "and":
            if items[j][0] == "adj":
                before.append(items[j][1:])
            j -= 1
        after, j = [], k + 1
        while j < hi and items[j][0] != "and":
            if items[j][0] == "adj":
                after.append(items[j][1:])
            j += 1
        steps.append((items[k][1], items[k][2], before[::-1] or after))
    return steps


# ---------------------------------------------------------------- recipes
def build_step(vocab, verb, said, adjs, rarity, last):
    v = copy.deepcopy(vocab["verbs"][verb])
    sc = dict(time=1.0, amp=1.0, anticipation=1.0, overshoot=1.0)
    wst = ast = 0.0
    bias, extra_waves, names, wants = {}, [], [], {}
    row = vocab["rarity"].get(rarity) if rarity else None
    if row:
        sc["time"] *= row["time"]
        wst, ast = wst + row["weight_steps"], ast + row["agility_steps"]
    for name, s in adjs:
        a = vocab["adjectives"][name]
        names.append(name)
        for k in sc:
            sc[k] *= 1 + (a[k] - 1) * s
        wst += a["weight_steps"] * s
        ast += a["agility_steps"] * s
        for key, dirs in a.get("bias", {}).items():
            tgt = bias.setdefault(key, {})
            for d, share in dirs.items():
                tgt[d] = tgt.get(d, 0.0) + share * s
        for w in a.get("add_waves", []):
            extra_waves.append(dict(w, share=w["share"] * s))
        wants.update(a.get("wants", {}))
    sc["amp"] = min(1.5, max(0.3, sc["amp"]))
    W = vocab["weights"]
    weight = W[min(len(W) - 1, max(0, W.index(v["weight"]) + int(round(wst))))]
    agility = min(5, max(1, v["agility"] + int(round(ast))))
    phases = []
    for p in v["phases"]:
        k = MP.kind_of(p["name"])
        sec = v["base_seconds"] * sc["time"] * p["share"] * (sc["anticipation"] if k == "anticipation" else 1.0)
        if k == "settle" and not last and not v["loop"]:
            sec *= 0.5                                    # another move follows: its settle is cut in half
        if k == "anticipation" and v.get("reactable"):
            sec = max(sec, 8.5 / 30)                      # a move the player must answer: at least 8 frames (timing.md)
        if k == "action":
            sec = max(sec, (1.5 if weight == "light" else 2) / 30)
        phases.append(dict(p, seconds=round(sec, 4)))
    mood = next((m for m, adj in (("angry", "angry"), ("tired", "sleepy"), ("playful", "happy"), ("playful", "excited")) if adj in names), v["mood"])
    repeat = int(v.get("repeat", 1))
    if v.get("repeat_from_rarity") and row:
        repeat = int(row[v["repeat_from_rarity"]])
    step = dict(verb=verb, said=said, adjectives=names, scales={k: round(x, 3) for k, x in sc.items()},
                weight=weight, agility=agility, mood=mood, loop=v["loop"], repeat=repeat, priority=v["priority"],
                end=v["end"], overshoot=round(min(0.2, v["overshoot"] * sc["overshoot"]), 3), reactable=bool(v.get("reactable")),
                purpose=v["purpose"], anticipation_kind=v["anticipation_kind"], base_seconds=v["base_seconds"],
                phases=phases, poses=v["poses"], body=v["body"], waves=v["waves"] + extra_waves, bias=bias,
                secondary=v["secondary"], markers=v["markers"], needs=v["needs"], effects=v["effects"], ask=v["ask"],
                wants={**v.get("wants", {}), **wants})
    for k in ("start", "flight_mode", "preview_repeats"):
        if k in v:
            step[k] = v[k]
    return step


def effects_rows(steps):
    rows, used = [], {}
    for i, s in enumerate(steps):
        if not isinstance(s["effects"], list):
            continue
        for e in s["effects"]:
            n = used[e["name"]] = used.get(e["name"], 0) + 1
            rows.append(dict(e, name=e["name"] + ("" if n == 1 else f"_{n}"), step=i, full_screen=False,
                             colour="from the model's glow", reduce_effects_off=False))
    return rows


def draft(sentence, vocab, rig, rarity, trig, unknown, steps, notes):
    prim = max(steps, key=lambda s: (vocab["weights"].index(s["weight"]), s["base_seconds"]))
    pi = steps.index(prim)
    secs = lambda s, k: sum(p["seconds"] for p in s["phases"] if MP.kind_of(p["name"]) == k)  # noqa: E731
    taken = ["purpose", "weight", "agility", "anticipation.kind", "follow_through.overshoot_percent", "secondary.chains",
             "effects", "playback.mode"]
    if trig is None:
        taken.append("trigger")
    base = lambda k: k.split("@")[0].split(".")[0]  # noqa: E731
    used = {base(k) for ph in prim["poses"].values() for k in ph} | {base(w["target"].split(":")[0]) for w in prim["waves"]}         | {x["group"] for x in prim["secondary"]}
    groups = {g for g in ("tail", "neck", "wing", "ear", "jaw") if g in used and rig.pick(g)}
    wingspan = None
    wings = [b for b in rig.bones.values() if b.role == "wing" and b.side == "L"]
    if wings and any(s["verb"] in ("flap", "take off", "land") for s in steps):
        wingspan = round(2 * max(abs(b.pivot[0]) for b in rig.bones.values() if b.role == "wing"), 1)
    mode = "loop" if prim["loop"] else ("hold" if prim["end"] == "hold" else "one-shot")
    eff = effects_rows(steps)
    brief = {
        "name": "_and_".join(s["verb"].replace(" ", "_") for s in steps), "subject": rig.model,
        "size_studs": round(rig.height, 1),
        "reference": "none found for this move: beat lengths from references/timing.md for the weight class; poses from the rig's own clean ranges",
        "purpose": prim["purpose"], "trigger": (trig or {}).get("who") or ("ambient" if prim["purpose"] == "idle or ambient" else "enemy or NPC"),
        "reactable": any(s["reactable"] for s in steps), "camera": "phone, 20-40 studs",
        "weight": prim["weight"], "agility": prim["agility"], "mood": prim["mood"],
        "anticipation": {"kind": prim["anticipation_kind"], "seconds": round(secs(prim, "anticipation"), 3), "hold": "drift"},
        "follow_through": {"overshoot_percent": round(prim["overshoot"] * 100), "settle_seconds": round(secs(prim, "settle") or 0.3, 3),
                           "hit_stop_seconds": None},
        "secondary": {"chains": sorted(groups) or ["none in the rig"], "floppiness": "medium",
                      "face": "no lids or eyes moved by this clip (blink stays with the alive layer)"},
        "effects": eff if eff else "none",
        "playback": {"mode": mode, "fps": 30, "layers_under": [] if prim["loop"] else ["breath", "blink"]},
        "locomotion": {"speed_studs_per_s": None, "stride_studs": None, "period_s": None, "hip_height_studs": None},
        "flight": {"mode": prim.get("flight_mode") if wingspan else None, "wingspan_studs": wingspan},
        "defaults_taken": taken,
        "open_questions": [],
        "approved_by": None,
        "recipe": {"format": "flowrpot-words-recipe/1", "sentence": sentence, "rarity": rarity, "trigger": trig,
                   "unknown_words": unknown, "primary_step": pi, "steps": steps, "rig_notes": notes},
    }
    return brief


def settle_checks(brief):
    """Run motion_brief's own rules and raise the primary anticipation if they ask for it (up to three times)."""
    steps = brief["recipe"]["steps"]
    pi = brief["recipe"]["primary_step"]
    for _ in range(3):
        sec = MB.beats(brief)
        bad, _notes = MB.rule_checks(brief, sec)
        need = [b for b in bad if "action" in b or "react" in b]
        if not need:
            return bad
        want = max(2 * sec["action"] + 0.02, 8.5 / 30 if brief["reactable"] else 0.0, brief["anticipation"]["seconds"])
        brief["anticipation"]["seconds"] = round(want, 3)
        for p in steps[pi]["phases"]:
            if MP.kind_of(p["name"]) == "anticipation":
                p["seconds"] = round(want, 4)
        brief["defaults_taken"].append("anticipation.seconds (raised so motion_brief's rules pass)")
    return bad


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sentence", nargs="?")
    ap.add_argument("--rig")
    ap.add_argument("--ranges")
    ap.add_argument("--rarity")
    ap.add_argument("--vocab")
    ap.add_argument("--height", type=float)
    ap.add_argument("--out", default="brief.json")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()
    vocab = MP.load_vocab(a.vocab)
    if a.list or not a.sentence:
        print("verbs:", "; ".join(f"{k} ({', '.join(v['aliases'][:4])})" for k, v in vocab["verbs"].items()))
        print("adjectives:", ", ".join(vocab["adjectives"]), "| aliases:", ", ".join(vocab["adjective_aliases"]))
        return 0 if a.list else 1
    if not a.rig:
        ap.error("--rig rig.json is required")
    rig = R.Rig(a.rig, a.height)
    rpath = Path(a.ranges) if a.ranges else Path(a.rig).with_name("ranges.md")
    ranges = R.read_ranges(rpath)[0] if rpath.exists() else None
    if a.rarity and a.rarity not in vocab["rarity"]:
        ap.error("--rarity is one of " + ", ".join(vocab["rarity"]))
    items, unknown, trig = parse(a.sentence, vocab, rig.model)
    steps_in = group_steps(items)
    if not steps_in:
        print("No verb found in:", a.sentence)
        print("Known verbs:", ", ".join(vocab["verbs"]), "(python scripts/words.py --list)")
        print("Unknown words:", ", ".join(unknown) or "none")
        return 2
    steps = [build_step(vocab, v, said, adjs, a.rarity, n == len(steps_in) - 1) for n, (v, said, adjs) in enumerate(steps_in)]
    notes = []
    if ranges is None:
        notes.append(f"no ranges.md at {rpath}: measure the clean ranges first (references/built-model.md); nothing can be built without them")
    else:
        for i, s in enumerate(steps):
            plan = MP.compile_step(rig, ranges, vocab, s)
            for n in plan["notes"]:
                notes.append(f"step {i + 1} {s['verb']}: {n}")
            for n in plan["missing"]:
                notes.append(f"step {i + 1} {s['verb']}: RIG CHANGE {n}")
    brief = draft(a.sentence, vocab, rig, a.rarity, trig, unknown, steps, notes)
    if trig:
        brief["open_questions"].append(f"trigger: '{trig['text']}' is the game event `{trig['event']}`: the clip is made to play when the game raises it ({trig['note']})")
        if not trig["known"]:
            brief["open_questions"].append("which game event is that? (not in vocab.json)")
    for w in unknown:
        brief["open_questions"].append(f"unknown word '{w}': ignored")
    bad = settle_checks(brief)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(brief, indent=1), encoding="utf-8")

    print(f"SENTENCE   {a.sentence!r}")
    print("UNDERSTOOD " + " -> ".join(f"{s['verb']}" + (f" ({', '.join(s['adjectives'])})" if s["adjectives"] else "") +
                                      (f" x{s['repeat']}" if s["repeat"] > 1 else "") for s in steps))
    for i, s in enumerate(steps):
        print(f"  {i + 1}. {s['verb']:9s} {s['weight']:8s} agility {s['agility']}  "
              + "  ".join(f"{p['name']} {p['seconds']:.2f}s" for p in s["phases"]) + f"  | loop {s['loop']}, ends {s['end']}")
    if trig:
        print(f"TRIGGER    {trig['text']!r} -> game event `{trig['event']}` (noted in the brief; the clip itself is the same)")
    print("UNKNOWN WORDS:", ", ".join(unknown) if unknown else "none")
    if notes:
        print("RIG:")
        for n in notes:
            print("  -", n)
    else:
        print("RIG: every group the recipe needs is there with clean room")
    print("\nBRIEF QUESTIONS (draft answers filled in; reply to change any):")
    for key, q, opts, default in MB.HARD_EIGHT:
        val = MB.get(brief, key)
        if isinstance(val, list):
            val = f"{len(val)} rows: " + ", ".join(e["name"] for e in val) if val and isinstance(val[0], dict) else ", ".join(map(str, val))
        flag = "ASK (never skipped)" if key in ("weight", "trigger", "effects") else "default"
        print(f"  - {PLAIN.get(key, q)}\n      options: {opts}\n      draft: {val}   [{flag}]")
    for s in steps[:1] + steps[1:]:
        print(f"  ({s['verb']}) also worth asking:", "; ".join(s["ask"]))
    r = subprocess.run([sys.executable, str(HERE / "motion_brief.py"), "check", str(out)], capture_output=True, text=True)
    print("\nmotion_brief.py check:", "exit", r.returncode)
    print("\n".join("  " + ln for ln in (r.stdout or "").strip().splitlines()))
    print(f"\nWrote {out}. NOTHING IS MADE YET: show the brief and ask 'Does this brief look right? Say yes and I will animate it, or tell me what to change.'")
    print("Only an explicit yes goes on to: python scripts/make_action.py", out, "--rig", a.rig, "--ranges", rpath,
          "--out DIR --clip ADAPTER.py  (the per-model clip check: without it the overlap gate is not run, which is not a pass)")
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
