# flowrpotdevs-animation (version 1.4)

A Claude Code skill that animates **part-built Roblox models** (creatures, pets, bosses and props
made of rigid parts or meshes joined by Motor6Ds, in the stud look or the voxel look) so they feel alive: wings that fold as they flap, legs with
working joints, a jaw, blinks with a brow dip, a neck that drifts, tails that lag, and effects
timed to the motion. It pairs with `flowrpotdevs-model` but works on any part-built model once the
model has a `rig.json` (format in `references/rig.md`). For R15 or R6 avatars a separate skill is
better.

For mechanical movement, a locked pose or a particular key rate, follow [custom motion](references/custom-motion.md). The included example opens a lid on frame 18 at 24 fps and holds it to frame 48. A reveal can use the same marker for the camera, prop and sound.

For the 30 fps recipe workflow:

1. **A motion brief.** Claude never animates from "make it walk" or "make a slash". It asks a few
   multiple-choice questions at a time, each with a default, until eight things are pinned down:
   purpose, weight, agility, anticipation, follow-through, secondary parts, effects and playback.
   Not sure what those mean? Answer "I don't know" and it takes the default, or it asks in plain
   words.
2. **A rig check.** Every part the motion moves must have a joint. Missing joints or parts
   (eyelids, brows) go back to the model's plan first.
3. **Your yes** to the brief and the rig sheet.
4. **Blocking, motion, a numeric lint and renders**, then **your yes** to the motion.
5. **Roblox:** a Motor6D rig, clips, code-driven layers, IK, tweens and marker-timed effects, each
   with its cleanup. Claude never uploads or publishes a clip: it lists them for you to upload.
6. **Lessons.** Keep project preferences with your brief.

New in 1.0: **walks and the alive layer as code.** One shared Luau script (`scripts/AliveKit`) and
one row of data per species make creatures walk with pinned feet (no sliding, a stride that fits
the model's clean joint ranges, real-world step timing) and stay alive when idle: breathing,
looking at players and events, startles, a happy hop, sleeping standing, with LOD so a crowd stays
cheap. The rules and their measured numbers are in `references/walk.md` and `references/alive.md`.

New in 1.2 and 1.3: **a game's full motion set.** For a game whose creatures must play many states
(for example idle, locomotion, turning, start and stop, a spawn arrival, a reveal, being carried,
recovering, returning home, a personality move), you write a game profile (an example is in
`references/game-motion.md` and at the top of `scripts/motion_brief.py`; replace it with your game's).
The brief then carries the state, the body plan and the rarity, demands an answer for each thing that
body plan must show, and `motion_brief.py set` says which states are still missing. A crowd budget
(hundreds of creatures on one server) gives the method for measuring it on a phone; its numbers stay
proposed until measured.

The Luau has not run in Roblox or on a phone. Nothing here is finished until it has.

## Install

Copy this folder into your skills folder:

- Claude Code (personal): `~/.claude/skills/flowrpotdevs-animation/`
- A project: `.claude/skills/flowrpotdevs-animation/`

Then ask Claude to animate a model ("make my dragon idle", "a heavy tail sweep attack", "why does
my walk look robotic?").

## Requirements

| Tool | For | Notes |
|---|---|---|
| Python 3.10+ | briefs, action compilation and handoff checks | NumPy for motion compilation and walk measurements |
| Blender 4.2 or newer | renders, clip authoring and binder extraction | verified headless on 5.2.2 for the handoff tests |
| Rojo | building a test place (optional) | |
| Roblox Studio | running the Luau helpers and AliveKit | not run in Studio yet; `references/alivekit.md` has the first test |

Copy `LOCAL.template.md` to `LOCAL.md` and fill in tool paths that are not on PATH. `LOCAL.md` is
git-ignored.

## Use

Check a brief before anything is animated:

```
python scripts/motion_brief.py blank > brief.json     # an empty brief to fill
python scripts/motion_brief.py check brief.json       # exit 0 ready, 2 fields missing, 3 a rule failed
python scripts/motion_brief.py set briefs/            # one creature's motion set: which states are missing
```

`check` prints each missing field with the question to ask, its options and the default; for a
complete brief it prints the beats in seconds and frames at 30 and 60 fps, runs the rule checks
(action shorter than half the anticipation, no beat under 2 frames, enough warning on a move a
player must dodge, overshoot at most 20 percent, at most 2 full-screen flashes a second, every
effect on a marker, walk period = stride / speed, flap rate from wingspan) and writes
`brief.brief.md`.

In Roblox, `scripts/AnimationKit.luau` loads each clip once, plays with fades, hooks markers to
effects, cleans everything up when the model is removed and tweens non-joint properties;
`scripts/CreatureIK.luau` sets up an IKControl with joint limits placed at the Motor6D pivots.

For walks and idle life in code, write one row per species (start from
`scripts/alivekit-rows/standin_biped.json`; every field is in `references/alivekit.md`), then:

```
python scripts/gen_rows.py my-rows/ path/to/AliveKit/Rows
```

and in a client script `AliveKit.register(model, "MySpecies")`.

## Recipe and runtime coverage

The [animation handoff](references/animation-handoff.md) checks the approved joint design, baked binding, measured range and action evidence before authoring. The runtime checks below are open.

Written: the process and rules (`SKILL.md`), the question bank and brief template, the `rig.json`
contract with ranges first, timing tables, the lint specification, the effects cue sheet, the
Roblox and Blender notes, video references, `motion_brief.py` (tested), the walk and alive-layer
rules (measured on stand-ins and a baked model with a Python mirror of the kit; the mirror is not
included), AliveKit (including the rigid-shank waddle) and the row generator, the two Luau helpers,
plain words to a brief and keys (`words.py`, `make_action.py`), keying a copy in Blender
(`blender_action.py`), and the game-profile checks (`motion_brief.py set`).

Not run: any of the Luau in Roblox Studio or on a phone. Not built: hip yaw turns (four- and six-leg
rows walk but cannot steer) and a heading or wander call inside the kit, the Blender armature builder
and render scripts, the full lint as a script, and the Roblox rig and clip builders. Numbers outside the 1.0 sections come
from research and have not been tested on a rig.

## Licence

MIT: see `LICENSE`. The Luau helpers and some Roblox notes are adapted from two MIT skills,
credited in `THIRD-PARTY-NOTICES.md`. AliveKit is original code.
