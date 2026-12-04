# How flowrpotdevs-animation works

This page walks through the animation skill from start to finish: what goes in, what Claude asks
you, how the motion is made, and what Roblox gets at the end. Each stage names the scripts and
reference files that do the work, so you can open them and check.

Version 1.3. **Read this first:** none of the Luau in this skill has run in Roblox Studio or on a
phone yet. The Python scripts have been run and tested; the Roblox side is written but untested.
Each stage below says which parts are measured and which are not.

## The flow at a glance

```mermaid
flowchart TD
    A["Built model<br/>rig.json + ranges.md<br/>(.blend, .glb or part spec)"] --> B["Motion brief<br/>questions with defaults<br/>motion_brief.py check"]
    A --> C["Rig check<br/>a joint for every moving part<br/>rig_handoff.py (optional)"]
    B --> D{"Your yes to the<br/>brief and rig sheet"}
    C --> D
    D --> E["Motion<br/>make_action.py, layers, timing,<br/>walk and alive rows, VFX cues"]
    E --> F["Checks and renders<br/>report.md, clip check, true-speed watch"]
    F --> G{"Your yes to<br/>the motion"}
    G --> H["Roblox<br/>Clip.rbxmx, BodyTrack, AliveKit,<br/>AnimationKit, CreatureIK"]
    H --> I["Lessons<br/>references/lessons.md"]
```

Two gates need your explicit yes: one before anything is animated, one before anything goes to
Roblox. "Looks cool" about one part, or a reply about something else, is not a yes. Claude asks
again.

## 1. What goes in

The skill animates models built from **rigid parts or meshes joined by Motor6Ds**: creatures,
pets, bosses and props. It does not animate R15 or R6 avatars; another skill suits those better.

It needs three things from the model:

- **The model itself:** a baked `.blend` or `.glb`, or the part spec from `flowrpotdevs-model`.
  Claude works on a copy in its own folder and never changes the model's files.
- **`rig.json`** (format `flowrpot-rig/1`): one hinge bone per joint, each with a role (leg, wing,
  tail, jaw ...), side, chain, segment, pivot and axis, in Roblox studs (+Y up, +Z front, +X the
  model's left). The model skill writes it for every model. A model without one gets one written
  from its joints, and you see it before anything else happens. Format: `references/rig.md`.
- **`ranges.md`**: each bone's **clean range** (at most 2 visible pokes, where one part pushes
  into another) and **usable range** (at most 12), the sign of each direction in words, and the pose
  it was measured from. The model skill does not write this file. When it is missing, Claude
  measures first: it sweeps each joint alone in 5-degree steps and counts the pokes
  (`references/built-model.md`). `scripts/make_action.py` refuses to run without a `ranges.md`.

A voxel build from the model skill also carries a Blender armature in its `.blend` (each bone's Y
axis on its joint axis). The skill reads that armature as it is and does not rebuild it
(`references/blender.md`).

## 2. The motion brief (the first gate)

Claude does not animate from a vague prompt such as "make it walk". It first fills a **motion
brief** with eight fields:

| Field | What it decides |
|---|---|
| Purpose | gameplay, idle, locomotion, cutscene or showcase; who triggers it; the camera |
| Weight | Light, Medium, Heavy or Colossal: the length of every beat |
| Agility | 1 (twitchy) to 5 (colossal): wind-up length, peak speed, overshoot, settle |
| Anticipation | the wind-up: wind back, crouch, inhale or clench, and how long |
| Follow-through | overshoot, settle, hit-stop |
| Secondary parts | which chains lag (tail, neck, wing tips) and how floppy |
| Effects and sound | trail, burst, dust, flash, or an explicit "none" |
| Playback | one-shot, loop or hold; what keeps running underneath |

How Claude asks (`references/brief.md`):

- It reads your prompt and `rig.json` first and skips what they already answer.
- It asks 4 to 6 multiple-choice questions a round, each with a default, for at most 3 rounds.
- "I don't know" takes the default, and the brief marks that field `default`.
- Some questions are never skipped: weight, who triggers it, effects (even if the answer is
  none), and for walks the speed and stride. For flight: hover, cruise or take-off.
- If you do not know the animation words, it asks in plain terms: "Should it wind up first?"
- It may offer one shortcut, such as "Use all defaults for a Medium enemy attack?"
- It looks for reference footage of the move (`references/video-references.md`), takes the beat
  timings from it, and names the reference in the brief, or says none was found.

You can also start from a sentence. `scripts/words.py "a happy spin when fed" --rig rig.json`
turns plain words into a brief draft. It lists the rig's fallbacks and any rig changes it needs,
and it makes no animation.

Then `scripts/motion_brief.py check brief.json` checks the brief. Exit 0 means ready, 2 means
fields are missing (it prints the question to ask for each), 3 means a rule failed. For a complete
brief it prints the beats in seconds and frames and writes `<name>.brief.md`. Claude shows you the
brief and asks: "Does this brief look right?" Only an explicit yes moves on.

An optional `game` block in the brief is for creatures that must play a fixed set of states.
`motion_brief.py set BRIEFS_DIR` then lists which states still have no brief. The states, body plans
and timings it checks against are an example game profile (`references/game-motion.md`, and
`GAME_STATES`, `ANATOMY` and `OPENING_S` at the top of `motion_brief.py`): replace them with your
game's.

## 3. The rig check

An animation can only turn what has a joint. Claude compares what the brief needs with what the
rig has, bone by bone (`references/built-model.md`, `references/rig.md`):

| The brief asks for | The rig needs |
|---|---|
| Wings that flap and fold | shoulder, elbow, wrist (and a tip) per wing |
| Legs that walk | hip, knee and a levelling ankle per leg (or hip, ankle and a measured sole edge for a stiff-legged waddle) |
| A mouth | a jaw hinged at the back of the mouth |
| A blink with a brow dip | an eyelid part over each eye, hinged at its top edge, and a brow part |
| Neck and head life | one joint per neck segment and a head joint |
| A tail sway | one joint per link |

- **Missing joints go back to the model.** Claude lists each one as a rig change with numbers
  ("Head.2 yaw, clean ±15") and leaves that motion out. It never cuts, splits or re-pivots the
  model, and never fakes a missing joint by moving a neighbour.
- **Eyes painted into the face are never animated:** no blink, no eye pop, no glow.
- **Sweep before trusting a name.** Each joint is swept to both limits before its role name is
  trusted; a "wing" hinge may turn out to sweep fore and aft.
- **The motion fits the measured ranges.** `make_action.py` does widen each range by role so the
  motion reads at phone size (hips and shoulders 25 degrees, tail, neck and head links 20 each way)
  and prints a "Widened:" line. The clip check then decides what is clean.

**The animation handoff** (`references/animation-handoff.md`) is a stricter check for a named
action. One JSON file per move lists each required joint's socket, signed axis and sweep.
`scripts/rig_handoff.py` checks it in three steps:

```
python scripts/rig_handoff.py plan rig.json animation-handoff.json
blender -b model.blend --python-exit-code 2 --python scripts/rig_handoff.py -- blender-binds --out bindings.json
python scripts/rig_handoff.py bake rig.json animation-handoff.json --bindings bindings.json --frames frames.json --clearance overlap.json --out handoff-report.json
```

It compares sockets to within 0.05 studs and axes to within 2 degrees. For walks it also checks
foot slide, floor sink and swing lift. Its unit tests are in `scripts/test_rig_handoff.py`.

Claude then shows you the brief and the **rig sheet** (every joint, its axis and its range)
together, and waits for your yes.

## 4. How the motion is made

### Layers

A creature reads as alive when several small things move at once, each on its own clock. The
skill plans a stack of layers, and each layer owns its joints:

| Layer | Joints | Made as |
|---|---|---|
| Breath | body, chest | looping clip |
| Stance or walk | legs | looping clip, or code for pinned feet |
| Wings | wings | looping clip |
| Neck and head | neck links, head | code: spring, slow noise, look-at |
| Blink and brows | eyelids, brows | code: random timer, every 2 to 6 s |
| Jaw | jaw | clip, or code with the breath |
| Action (roar, hit, emote) | what it needs, never lids and brows | one-shot clip on top |

Loop periods never share a factor, and each creature gets a random phase, so the whole never
visibly repeats. Periods scale with the square root of the creature's size.

### Timing

The rules are in `SKILL.md` section 5. The tables are in `references/timing.md`.

- Every move has four beats: anticipation, action, follow-through, settle. The action is the
  shortest. Weight lengthens the anticipation and the settle, never the action.
- The anticipation goes the wrong way first, by 15 to 30 percent of the travel.
- Easing belongs to the beat: no slowing down before a hit, an overshoot of 5 to 15 percent, then
  a settle.
- Chains lag: each link follows its parent 1 to 3 frames late.
- Left and right land 1 to 3 frames apart, except wings in level flight and eyelids.
- A held pose keeps drifting 2 to 5 percent. A frozen hold reads as dead.

### From brief to keys: `make_action.py`

```
python scripts/make_action.py brief.json --rig rig.json --ranges ranges.md --out OUT [--clip adapter.py] [--setup Setup.luau] [--handoff handoff.json]
```

It re-checks the brief and refuses one that does not pass. It then builds every phase with its
easing and overshoot, lags child bones 2 frames per generation, runs tail and ear chains as
damped springs, clamps every angle to its range and counts each clamp. It writes:

- `action.json`: the keys, in the same `clips` format as `rig.json`.
- `frames.json`: every frame's pose, ready for a renderer.
- `Clip.rbxmx`: a Roblox KeyframeSequence at 30 keys a second, with KeyframeMarkers.
- `body_track.json`: the body's rise, forward, pitch, roll and yaw per frame. A KeyframeSequence
  cannot move the anchored body, so this track plays it in code.
- `report.md`: what was measured and what was not.

With `--clip`, a per-model adapter (a Python file whose `get_clip()` poses the model's own solids
and counts the pokes) checks every key frame. A phase that pokes, sinks a foot, slides or floats
is scaled down and rebuilt, up to 4 times. No adapter ships with the skill: one is written for each
model, to the contract in `references/built-model.md` (The clip adapter). Without it, the report
says the clip check was not run, and that is not a pass.

How each verb and adjective is built from data (`scripts/vocab.json`) is in `references/words.md`.
Tuning so far: two verbs (spin and stomp) and one adjective (sleepy), each on one rig. The other
verbs keep their starting values.

### Walks

Walk rules are in `references/walk.md`.

- **The gait is driven by distance, not time,** and planted feet are pinned in world space. On a
  speed ramp this measured 0.000 studs of slide, against 0.89 for a time-driven cycle.
- **Step timing uses real-world scale.** Every size walks at the same Froude number with a
  gravity of 35 studs/s² for the gait, which gives about 2 steps a second for a small creature.
  Roblox gravity would give 5, which looks frantic.
- **The stride follows from the clean hip range.** When the range is tight, the stride shortens,
  the step rate stays and the speed falls.
- **Body plans:** two stiff legs waddle with a roll about the planted sole edge, knees walk by IK,
  four legs walk at duty 0.75, legless creatures drift.

These numbers were measured on box stand-ins and one baked model with a Python mirror of the kit
(the mirror is not included), not in Roblox. Not built yet: hip yaw turns for four- and six-legged creatures, and a heading or
wander call.

### IK

IK is off by default. `scripts/CreatureIK.luau` sets up an IKControl with a Pole and joint limits
placed at the Motor6D pivots, for a foot on uneven ground or a head tracking a target
(`references/roblox.md`). AliveKit solves the knees of its pinned-foot walk itself. Neither has run
in Studio.

### Blender

`blender -b COPY.blend -P scripts/blender_action.py -- OUT OUT.blend` keys the action from `OUT`
onto a copy's armature bones, adds timeline and pose markers, and saves a new file. It refuses to
save over the file it opened. The hinge convention and the export maths are in
`references/blender.md`. This route has run once, on a copy of one model.

Renders follow `references/built-model.md`: the armature posed per frame, two cameras (the game
camera and a close one), a contact sheet and an MP4 watched at true speed. No render script ships
yet; Claude sets up the render for each model.

### The AliveKit runtime and its rows

For walks with pinned feet, or many creatures alive at once, the whole stack runs as code:
`scripts/AliveKit` (`references/alivekit.md`, `references/alive.md`).

- **One shared script.** One `PreSimulation` handler moves every creature's anchored body with
  `workspace:BulkMoveTo` and writes each joint's `Motor6D.Transform`. The model has no Animator,
  because an Animator would overwrite `Transform`.
- **One row of data per species.** Rows are JSON. `shared.json`, `rarity.json` and
  `reactions.json` hold what every creature shares; each species row holds its bones and clean
  ranges, loops, chains, blink, look-at, reaction channels, body limits, sleep and legs. Examples
  are in `scripts/alivekit-rows/`. `python scripts/gen_rows.py ROWS_DIR OUT_DIR` turns rows into
  Luau.
- **What it does:** never-still loops (breath, drift, sway, weight shift) with an idle break every
  6 to 10 s; look-at by interest scores; a startle, a happy hop, sleeping standing; springs with
  damping 0.6 on every chain; LOD with full motion for the nearest 8 within 45 studs, half rate to
  140, a rest pose beyond, nothing off screen.
- **Use:** `local h = AliveKit.register(model, "MySpecies")`, then `h:setSpeed(...)`,
  `h:collected()`, `h:onMarker(...)` and `h:unregister()`.
- **BodyTrack:** `scripts/AliveKit/BodyTrack.luau` plays a baked clip's body track in step with
  the clip. `python scripts/track_to_luau.py OUT/body_track.json` makes the ModuleScript it needs.

AliveKit has **not run in Roblox**: it has not been type-checked, linted or played. The cap of 8 is
a guess until the phone test in `references/alivekit.md` runs. BodyTrack's maths is tested headless
in Lune (11 checks); its `play()` has not run in Studio.

## 5. The effects cue sheet

Effects are planned in the brief and fired by markers on the beats (`references/vfx-cues.md`):

| Phase | Beat | Examples |
|---|---|---|
| Warning | anticipation | charge glow, gathering particles, a ground ring |
| Trail | action | a trail on the fastest tip for 0.10 to 0.25 s |
| Contact | the contact frame | flash, burst, hit-stop |
| Peak | a few frames later | ring, sparks |
| Decay | settle | dust, smoke |

Each effect gets one row: name, marker and offset, attachment, kind, size, duration, colour,
sound, camera shake, owner and cleanup, and what to drop under reduced effects. An effect and its
sound fire from the same marker. At most two full-screen flashes a second. Bursts use `Rate = 0`
and `Emit(n)`; frequent effects come from a pool. The motion must still read with effects and
sound off.

The cue sheet is a plan that a VFX pass builds from. `scripts/AnimationKit.luau` connects the
markers to effect callbacks in Roblox.

## 6. What Roblox receives

| File | What it is |
|---|---|
| `Clip.rbxmx` | a KeyframeSequence per action, with markers |
| `BodyTrack_<clip folder>.luau` + `scripts/AliveKit/BodyTrack.luau` | the body's motion for a baked clip |
| `scripts/AliveKit/` + the generated `Rows/` | walks and the alive layer as code |
| `scripts/AnimationKit.luau` | loads each clip once, plays with fades, hooks markers, cleans up on removal, tweens non-joint properties |
| `scripts/CreatureIK.luau` | IKControl with joint limits |

The rig in Roblox follows `references/roblox.md`: one Motor6D per moving group, built from
`rig.json`, the rest welded; an AnimationController with an Animator and no Humanoid for clips; no
Animator for the AliveKit route; `C0` and `C1` set once, then only `Transform` moves. **A rig
builder script is not built yet.** If your build has no setup script that makes the Motor6Ds,
Claude writes one from `rig.json` following those rules.

**Claude never uploads or publishes.** It lists every clip with its priority, loop flag and
markers, and you upload them under the experience's owner. For testing in Studio only,
`AnimationClipProvider:RegisterAnimationClip` gives a temporary id.

## 7. The checks

Before Claude shows you motion, it checks (`SKILL.md` section 9, `references/checks.md`):

- The brief has all eight fields, you said yes to it, and it names its reference.
- `rig.json` has a bone for every joint the brief moves, each with a measured range or marked as
  a guess.
- **Brief rules** (`motion_brief.py check`): the action is shorter than half the anticipation, no
  beat is under 2 frames, a move a player must dodge has enough warning, overshoot is at most 20
  percent, at most 2 full-screen flashes a second, every effect is on a marker, walk period equals
  stride divided by speed.
- **The report** (`make_action.py`): range clamps, the largest step per joint per frame (flagged
  over 10 degrees at 60 fps), phase lengths, and with `--clip` the poke, slide, sink and float
  numbers.
- **Clip check:** at most 12 visible pokes per bone in any frame. Overlap hidden inside the model
  is logged, not counted.
- **Big enough to read:** watched at true speed with the creature about 80 to 150 px tall. Tight
  clean ranges are the usual cause of weak motion; then Claude asks for a rig change with numbers.
- **The quality list:** anticipation, weight, follow-through, secondary motion and a clear
  silhouette are shown; sliding feet, floating contacts, jitter and robotic motion are absent.
- The report says what was measured, what was not tested (Studio, a phone) and what differs from
  the brief.

The full lint in `references/checks.md` is a specification. Only parts of it run as scripts so far.

## 8. Lessons

Every mistake, and every correction you give, becomes a rule change before the fix is shown: a
dated entry in `references/lessons.md`, then a changed number in `timing.md`, a question in
`brief.md`, a check in `checks.md` or a line in `SKILL.md`. The new rule then applies to every like
case, not only the model in hand.

## What is tested and what is not

| Piece | State |
|---|---|
| `motion_brief.py` | tested, including UTF-8, BOM and UTF-16 briefs and every weight and agility pair |
| `words.py`, `make_action.py` | run on three rigs; the `.rbxmx` has not been loaded in Roblox |
| `blender_action.py` | run once on a copy of one model |
| `rig_handoff.py` | unit tests in `test_rig_handoff.py`; headless Blender runs on 5.2.2 |
| Walk and alive-layer numbers | measured on stand-ins and one baked model in a Python mirror, not on a phone |
| `AliveKit`, `AnimationKit.luau`, `CreatureIK.luau` | written, not run in Studio |
| `BodyTrack.luau` | maths tested in Lune; `play()` not run in Studio |
| Rig builder, clip builder, render scripts, full lint as a script | not built |

The full table is at the end of `SKILL.md`.
