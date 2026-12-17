---
name: flowrpotdevs-animation
description: Animate or review custom Roblox part rigs, creatures and props. Use for precise timed gestures, held poses, locomotion, loops, mechanical actions, layered character acting and reveal markers.
license: MIT (see LICENSE)
metadata:
  version: "1.4"
---

# Animate the requested performance

Use the person's latest brief, model and reference beats. Record what moves, what stays fixed, direction, energy, timing, contact frames, playback and output. Preserve deliberate choices like stepped movement, silence, a locked jaw or a frozen pause. Ask only about missing decisions that change the move. Offer a default when invited. Reuse approved answers. Change only the requested tracks on revision.

1. For review, a rig check, or a written plan, stop at the requested deliverable.
2. For exact timing, held poses, a custom hinge or motion outside the vocabulary, use [explicit keys](references/custom-motion.md). Follow that brief and approval path. Skip the recipe questionnaire, timing ratios, extra life layers and game profile. Use a project animator for unsupported controls like continuous root paths or scale. Never substitute an unrelated verb.
3. For a conventional gesture, use the recipe workflow below. The recipe builds its own phases at 30 fps. Editing brief timing alone does not retime it. Compare the exported keys to the brief and switch to explicit keys for precise constraints. Use the game's full profile only when requested.
4. For a grand reveal, share model revision, measured socket, contact markers, clip length, final pose and timing with `flowrpotdevs-cinematics`. Preserve any already-approved camera or audio cues. If a requested angle exceeds a clean range, show the conflict and propose a pivot change or smaller gesture before proceeding.

Both routes use [the rig check](#2-the-rig-check). Keep technical constraints on binding, collision, gameplay readability and flash safety. The remaining artistic guidance describes the lively creature preset. Review only the stages that apply to the requested output. Test Luau in the target project before shipping.

## Recipe workflow

1. **The motion brief.** No brief, no animation. Vague request? Ask (below).
2. **The rig check.** The model must have a joint for everything the brief moves.
3. **The person's yes to the brief and the rig sheet.**
4. **Blocking**, then **motion** (easing, overlap, layers), then the **numeric lint** and renders.
5. **The effects cue sheet**: every effect tied to a marker on a beat.
6. **The person's yes to the rendered motion**, then **Roblox**: rig, clips, code layers, markers.
7. **Lessons.** Keep project-specific preferences in the project brief.

## 1. The motion brief (the gate)

**Never accept a vague prompt.** "Make a sword slash", "make this walk", "animate the dragon"
leave timing, weight and effects to a guess, and a guessed animation reads stiff. Build nothing
until these eight fields are filled:

| # | Field | What it pins down |
|---|---|---|
| 1 | Purpose and where it plays | gameplay, idle, locomotion, cutscene, showcase; who triggers it; the camera |
| 2 | Weight | Light, Medium, Heavy, Colossal: sets every beat's length |
| 3 | Agility | 1 twitchy to 5 colossal: anticipation length, peak speed, overshoot, settle |
| 4 | Anticipation | the kind (wind back, crouch, inhale, clench) and its length |
| 5 | Follow-through | overshoot, settle, hit-stop |
| 6 | Secondary parts | which chains lag (tail, neck, wing fingers), how floppy, what the face does |
| 7 | Effects and sound | trail, lightning trail, impact frame, burst, dust, or an explicit "none" |
| 8 | Playback | one-shot, loop or hold; what keeps running underneath; key rate |

How to ask (the questions with options and defaults are in `references/brief.md`: 32, plus 9 for
walks and the alive layer, plus 3 for a game's creatures):

- Read the prompt and the model's `rig.json` first, and skip what they already answer.
- Ask only unresolved questions, with options if useful. Accept free-form answers.
- "I don't know" takes the default, and the brief marks that field `default`.
- Never skipped: weight, who triggers it, effects (even when the answer is none), and for
  locomotion the speed and stride. For flight: hover, cruise or take-off.
- Say what is missing and offer the defaults. Do not lecture about animation. If the person does
  not know the words (anticipation, follow-through), ask in plain terms: "Should it wind up
  first? A quick flick, a short wind-up or a big obvious one?"
- Offer one shortcut when it fits: "Use all defaults for a Medium enemy attack?"
- **For a creature that must play a game's full motion set**, the brief has a `game` block: its
  anatomy, which state of the game profile it is and its rarity (`references/brief.md` Q42-44), and
  `shows`, one answer per must-show item of its anatomy (section 11), or `n/a: why` for this state. The
  checker refuses the brief (exit 2) until all are there. One brief per state;
  `python scripts/motion_brief.py set BRIEFS_DIR` says which states are missing (check 44).

Then write the brief (template in `references/brief.md`): beats in seconds and frames, the primary
joints with their angles, the secondary chains with delay and gain, the markers, the effects, and
open questions. Check it with `python scripts/motion_brief.py check brief.json` (exit 0 ready,
2 fields missing, 3 a rule failed), show it, and ask: "Does this brief look right? Say yes and I
will animate it, or tell me what to change." Only an explicit yes moves on. Praise of one part,
or a reply about something else, is not a yes.

**When motion reference is useful**, use supplied footage or an available breakdown
(`references/video-references.md` lists pages by topic), count how long each beat lasts, and put
those timings in the brief. Use reference timing where the brief leaves it open. Say
in the brief which reference was used, or that none was found.

**From plain words.** `python scripts/words.py "a happy spin when fed" --rig rig.json` turns a sentence
into a brief draft (verbs, adjectives, "and" sequences, triggers) with the rig's fallbacks and rig changes
listed. It makes nothing: show the brief, wait for the yes, then `scripts/make_action.py` builds the keys, a
KeyframeSequence, the report and the clip check; `scripts/blender_action.py` keys a copy of the blend.
How it works, how to add a verb and what is untested: `references/words.md`.

## 2. The rig check

**For a model built for this action, use its [animation handoff](references/animation-handoff.md).** Check the model skill's joint sockets, signed axes, Blender binding and measured action probe before committing to a gait. For a legacy model, run the same check on recovered evidence and label it.

**Most models arrive built:** a baked `.blend` or `.glb` with its `rig.json` and `ranges.md`. Follow
`references/built-model.md`: read the rig and the ranges, write the species row from them, fit the
motion inside the clean ranges, clip-check, render on a copy. No `ranges.md`: measure first. No joint
for a part the motion needs: list it as a rig change; never cut or re-pivot the model yourself.

**Two looks, one route.** A voxel build is cubes merged into parts; a **stud build** is plain blocks
with the studs as a tiled texture (one MeshPart per bone, extra colours welded to it, a
`<Model>Setup.luau` that makes the Motor6Ds). Both use the same `rig.json` and the same Motor6D
rig, so everything here applies to both. What differs is the clip measure: a voxel build counts
cubes, a stud build counts surface samples on its blocks (the studs are texture and never clip) and
splits **seams** (a block turning into its own parent at the joint) from **contacts** (any other
pair). "Pokes" in this skill means whichever the build's own `ranges.md` counts
(`references/built-model.md`, Stud builds). Pass the build's Setup file to `make_action.py --setup`
so the clip's poses carry the Studio part names.

An animation can only turn what has a joint. Read the model's `rig.json` (format `flowrpot-rig/1`,
defined in `references/rig.md`: one hinge bone per joint, found by `role`, `side`, `chain` and
`segment`; angles in degrees about `axis` through `pivot`). A model with no `rig.json` gets one
written from its joints first, and shown.

| The brief asks for | The rig needs |
|---|---|
| Wings that flap and fold | shoulder, elbow, wrist (and a tip) per wing |
| Legs that walk | hip, knee and levelling ankle per articulated leg. A rigid-shank waddle uses hip, levelling ankle and a measured sole edge |
| Mouth | a jaw hinged at the back of the mouth, with its clean gape in degrees |
| Blink with a brow dip | an eyelid part over each eye hinged at its top edge, a brow part above it |
| Neck and head life | one joint per neck segment and a head joint; jaw, eyes and horns ride on the head |
| Tail sway | one joint per link |

- Anything in `notJointed`, or a part the motion needs that the model does not have (eyelids,
  brows, a held prop), goes back to the model's plan first. Plan it as a part with a joint, show
  it, get the yes. Do not fake a missing joint by moving a neighbour.
- A bone is one hinge. A joint that must turn two ways (a wing root that beats and sweeps) is two
  bones at one pivot, parent and child.
- Sweep every joint to both limits and render it before trusting its role name (a "wing" hinge
  may sweep fore and aft instead of flapping). Clip-check the poses; a model's own check covers
  only its reveal and idle. Record each joint's safe range in the brief.
- **Ranges first.** Every build ships a `ranges.md`: each bone's clean range (at most 2 visible
  pokes), its usable range, and the combined poses the motion needs (`references/rig.md`).
  The motion fits the measured ranges; a guessed range is marked as a guess. One exception, from
  `scripts/make_action.py`: it widens each range by role (`rigdata.REACH`: hips and shoulders 25 deg,
  tail, neck and head links 20 each way) so the motion reads at phone size, and prints a
  "Widened:" line in the report. The clip check then decides what is clean (checks.md rule 41).
  When the ranges are
  tight the motion may be clean and still too small to read: say so and ask for the rig change with
  numbers, never push a joint past its clean range.
- **Eyes painted into the face are never animated:** no blink, no eye pop, no glow, and no eye parts
  added unless the person asks. The brief says "eyes painted in: no blink".
- Show the rig sheet (the model with every joint, its axis and its range) with the brief.

## 3. Layers: what makes it alive

Plan a stack, not one clip. A layer owns its joints and no other layer keys them.

| Layer | Joints | Made as | Clock |
|---|---|---|---|
| Breath | body, chest; tail root rides it | looping clip | 4.3 s on a 15-stud creature |
| Stance or walk | legs | looping clip | walk period = stride / speed |
| Wings at rest, or the flap | wings | looping clip | flap rate from wingspan |
| Neck and head | neck links, head | code: spring, slow noise, look-at | drift about 6 s, noise under 0.5 Hz |
| Blink and brows | eyelids, brows | code: random timer | every 2-6 s, some doubles |
| Jaw | jaw | clip, or code with the breath | on events |
| Action (roar, hit, emote) | whatever it needs, never lids and brows | one-shot clip on top | from the brief's beats |

- Give every loop a different period, none a multiple of another, with a random phase per
  creature, so the whole never visibly repeats.
- Scale periods by the square root of size. Nothing idle moves faster than once a second.
- A move worth making shows on the screen it plays on: a few pixels at the game camera.

## 4. Walks and the alive layer, in code

For creatures that walk, or many creatures alive at once (pets, a pen, a herd), the whole stack runs
as code from **one shared script and one row of data per species**: `scripts/AliveKit`
(`references/alivekit.md`; Luau, **not yet run in Roblox**). The brief still comes first; its
answers become row values.

**Walks** (`references/walk.md`):
- **The gait phase is driven by distance, and planted feet are pinned in world space**; a lifted foot
  swings in a fixed time. Measured on a speed ramp: 0.000 studs of slide, against 0.89 for a
  time-driven cycle. On a stop, a lifted foot finishes its swing; then the body stands.
- **Real-world step timing:** the same Froude number for every size, with real-scale gravity
  (35 studs/s²): about 2 steps a second for a small creature, slower for big ones. Roblox gravity
  gives 5 a second, which looks frantic.
- **Per body plan:** two rigid legs waddle (a 7-9° roll about the planted sole edge lifts the other
  foot about 0.2 studs); knees walk by IK; pads rock and pivot; four legs walk at duty 0.75; six
  legs wave or tripod; no legs drift with a lagging wing tip.
- **Turning:** a planted foot slips by its lever × the yaw, so turning steps are short steps. Bipeds
  turn on the spot. Pitch-only hips cannot turn a quadruped in a small space (smallest clean radius
  39 studs on a 26-stud body); a hip yaw joint brings it to 3.9.
- **The stride follows from the clean range:** the sweep (2·L·sin θ for a straight leg swinging
  ±θ, L hip to ankle pivot) plus the body's travel while a foot is up. A 5.7-stud biped at its clean
  ±10°: a 0.95-stud stride at 1.07 studs/s, not the 2.07 and 2.3 it wanted. Shorten the stride, keep
  the step rate, let the speed fall.

**The alive layer** (`references/alive.md`):
- **Never-still loops** (breath, drift, sway, weight shift) on whole-frame periods that share no
  factor, a random phase each, and **one idle break every 6 to 10 s** for a calm creature.
- **Look-at by interest scores** (a near player 100, a fresh event 80, another creature 30, drift
  10; switch only for 20% better after 1.5 s), aimed by springs inside the clean ranges.
- **Reactions:** a startle when something lands near, a happy hop when collected or fed, different in
  silhouette; **sleep standing** after a long idle with a **`SleepStart`** marker for a Zzz.
- **Rarity rows:** commons quick and bouncy, the rarest slow and heavy.
- **Springs with damping 0.6** for every chain (at 0.4 a 4-link tail's tip overshoots 73%).
- **LOD with a cap of 8** fully alive creatures (a guess until the phone test in `alivekit.md`):
  full within 45 studs, half rate to 140, the rest pose beyond, nothing off screen. A server with
  hundreds of displayed creatures runs on these tiers; its budget is section 12.

## 5. Timing rules

The tables are in `references/timing.md`. The rules that hold for every move:

- **Four beats:** anticipation, action, follow-through, settle. Weight lengthens the anticipation
  and the settle, never the action. The action is the shortest beat.
- **Anticipation goes the wrong way first**, 15-30% of the travel. A move a player must
  dodge needs a long one (at least 0.25 s plus the start-up of the player's answer); a player's
  own move needs a short one and puts its weight in the settle.
- **Easing belongs to the beat.** Ease out into the anticipation, ease in to the contact (never
  slow down before the hit), overshoot 5-15%, then settle. Linear only for spins and
  snaps of one or two frames.
- **Chains lag.** Each link follows its parent 1-3 frames late. Tails and wing tips swing wider
  toward the tip; a neck swings less toward the head so the head stays readable. A chain stepped as
  springs uses damping 0.6.
- **A Light action may be 1.5 frames** (0.05 s); every other beat is at least 2 frames.
- **Hold by drifting.** A held pose keeps moving 2-5%. A frozen hold reads as dead.
- **Never twin.** Left and right land 1-3 frames apart, except wings in level flight and
  eyelids.
- **A flap is heavy when the wing folds on the way up, the tip trails the wrist, and the body
  drops and rises against each beat.** A hinge waving up and down reads as a toy.
- **A blink closes about twice as fast as it opens**, and the brow follows a frame late.
- **A jaw closes before it opens wide.** A bite is the reverse.
- **Feet do not slide.** Walk speed = stride / period; a planted foot stays put. In code, drive the
  phase by distance and pin the planted feet (section 4).
- **No pops at take-off or landing.** Feet leave the ground in their last pose and ease to where
  they hang; a step change popped a knee 25.6 deg in one frame (`references/walk.md`).
- **Arcs.** The tip of a wing, the head and a claw each draw a smooth arc or a figure-eight.

## 6. Authoring in Blender (headless)

The API facts and the export maths are in `references/blender.md`.

1. Build the armature from `rig.json`: one bone per joint, the bone's rest frame on the joint
   frame, rigid parts bone-parented. A hinge is then one number per key.
2. **Block** the key poses with stepped keys: one pose per beat boundary. Render a contact sheet
   and judge the poses and the silhouette before any easing exists.
3. **Hold the holds.** Copy each key pose to the end of its hold before changing interpolation, or
   the next move leaks back through the hold.
4. **Motion pass:** per-beat easing, overshoot, the chain lag, the asymmetry offsets, the loops
   closed on a copy of their first key.
5. **Lint by numbers before looking** (`references/checks.md`): loop seam, pops, foot slide,
   twins, dead holds, broken arcs, joints past their safe range, clipping in every sampled pose.
6. **Look.** A contact sheet from two angles, an arc overlay for each tip, and a clip at true
   speed. Motion reads differently from stills, so watch the clip too. Judge against the brief
   and the reference, not against the spec you wrote.
7. Show the person the clip and the sheet with the brief beside it, and wait for the yes.

## 7. Effects cue sheet

Effects are part of the animation, planned in the brief and fired by markers
(`references/vfx-cues.md`):

- Each effect belongs to one beat and phase: **warning** (charge glow, gathering particles, ground
  tell) in the anticipation, the trail in the action, **contact** (flash, burst, hit-stop) on the
  contact frame, the **peak** (ring, sparks) a few frames later, the **decay** (dust, smoke) in the
  settle. Stagger the layers; one job each.
- One row per effect: name, marker and offset, attachment, kind, size, duration, colour, sound,
  camera shake, owner and cleanup, and the reduced-effects fallback.
- Trails follow the fastest tip for 0.10-0.25 s and stop with the action. Impact frames last 1-3
  frames (default a silhouette flash on the model); at most two full-screen flashes a second.
  Rigid parts cannot smear: use a short stretch, ghost copies or a trail.
- An effect and its sound fire from the same marker. With effects and sound off, the motion must
  still read.
- Bursts use `Rate = 0` and `Emit(n)` with a bounded lifetime; frequent effects come from a pool
  that resets every property; trails and beams keep both attachments alive. Budget the busiest
  moment on a phone.

## 8. Roblox

Details, the traps and the open tests are in `references/roblox.md`; `scripts/AnimationKit.luau`
and `scripts/CreatureIK.luau` are the helpers (not run in Studio).

- **Rig:** one Motor6D per moving group, built by script from `rig.json`; the rest welded. An
  AnimationController with an Animator, no Humanoid. Unique part names (`Wing_L_1`). `C0` and
  `C1` place the pivot once (joint frame X on the hinge axis); after that only `Transform` moves.
- **Clips:** CurveAnimation (hand-specified, partial layers) or KeyframeSequence (baked keys). A
  layer clip keys only its own joints; in a KeyframeSequence, path-only poses get Weight 0, or
  they mask the layers below. Priority decides per joint; one priority table per creature.
- **Track lifecycle:** preload the Animation instances, load each clip once per Animator and keep
  the track, play with a fade (default 0.1 s), never `Stop(0)`. Chain the next move on `Stopped`
  (the fade begins), clean up on `Ended` (the pose is released). When the model is removed, stop
  every track and disconnect every connection.
- **Code layers** (blink, neck, look-at) write `Transform` in one `PreSimulation` handler, one
  owner per joint, with a short fade when ownership changes.
- **The all-code route** (walks with pinned feet, crowds of creatures): no Animator at all, the
  anchored root moved by `workspace:BulkMoveTo`, `Motor6D.Transform` written by `scripts/AliveKit`
  from the species row, LOD with a cap. Unverified in Roblox until the phone test
  (`references/alivekit.md`): run it once per project before trusting the cap.
- **IK** is off by default. For a foot on uneven ground or a head tracking a target: an
  IKControl with a Pole, plus hinge or ball-socket limits whose attachments sit at the Motor6D
  pivots (`C0`, `C1`), or knees bend backwards.
- **Tweens** only for what is not a joint: root position, model pivot or scale, lights, UI around
  the creature. Never `C0`, `C1` or `Transform`.
- **Where it runs:** a non-player creature animates on each client from a state the server sets;
  effects fire on the client from `GetMarkerReachedSignal`. Markers are hints: the server checks
  every hit itself (distance, timing window, state). Under Server Authority, look tracks up again
  after a rollback and make predicted effects reversible.
- **Testing:** a temporary id from `AnimationClipProvider:RegisterAnimationClip` works in Studio
  only; wait for `Length > 0`. Let all tracks fade out before measuring a clip.
- **Publishing needs the person.** List every clip with its priority, loop flag and markers, and
  ask them to upload under the experience's owner. Never upload or publish yourself. When someone
  else runs the Studio tests, hand them the place and the test list.

## 9. Checks before showing anything

- The brief has all eight fields, the person said yes to this brief, and it names its reference.
- `rig.json` has a bone for every joint the brief moves, each with a clean range from the build's
  `ranges.md` (or marked as a guess).
- Every sampled pose is clip-checked, combined poses included. Only overlap that shows counts: at most
  12 visible pokes per bone in any frame (a cube on a voxel build, a surface sample on a stud build).
  Overlap hidden inside the model is logged, not counted (checks.md rule 41); on a stud build a seam
  is reported apart and must not show at phone size. The clip check needs `--clip` with a per-model
  adapter: a Python module whose `get_clip()` poses the build's own solids and answers `pokes_of`.
  Without one, the report says the check was not run, and that is not a pass.
- The lint passes, or every finding is explained in the report. A walk's slide is tested on a speed
  ramp with a stop.
- You looked at the contact sheet and the true-speed clip yourself, effects off and on.
- Each effect has a marker and a cleanup, and the flash count is inside the limit.
- **Big enough to read at phone size** (checks.md 45): watched at true speed with the creature about
  80-150 px tall. A tail at ±10 deg was clean and could not be told apart even at full size; the
  tail root swings ±20-25 with a short overshoot, a look or nod at least 12 deg. Tight clean ranges
  are the usual cause of weak motion: reach past the clean table and gate on visible overlap (checks.md
  41), and when the rig itself is too tight, ask for the rig change with numbers.
- **The quality list** (checks.md 47): anticipation, weight, follow-through, secondary motion,
  exaggeration, personality, a clear silhouette and smooth transitions are each shown, and none of
  sliding feet, floating contacts, unnatural deformation, jitter, disconnected limbs, too fast,
  robotic motion or motion copied from an unrelated species. Each line names the check that shows it.
- For a game creature: the motion-set report (checks.md 44) and the twin-species check (46).
- The report says what was measured, what was not tested (Studio, a phone), and what differs
  from the brief.

## 10. When something is wrong: iterate the rules

Every mistake, and every correction from the person, becomes a rule change before the fix is
shown:

1. Add a dated entry to `references/lessons.md`: what was asked, what was made, what was wrong (in
   the person's words when they said it), and the cause.
2. Change the rule that would have prevented it: a number in `references/timing.md`, a question in
   `references/brief.md`, a check in `references/checks.md`, or a line in this file. If no rule
   covers it, write one.
3. Apply the rule to every like case, not only the model in hand, and re-run the lint.
4. Tell the person which rule changed.

A lesson that only restates the fix ("made the blink faster") is not done: the rule and its new
number are the lesson.

## 11. A game's creatures: the motion set

When a game puts every creature through many situations, a render is not a finished creature: a
creature is finished when it plays every state the game puts it in. Write the game's requirements
down once as a **game profile** (`references/game-motion.md` is a worked example, and
`scripts/motion_brief.py` carries the same example in `GAME_STATES`, `ANATOMY` and `OPENING_S`:
replace them with your game's). Worked briefs: `references/brief.md`, 6 and 7.

- **Every state, every creature.** The example profile has ten: idle; locomotion suited to its body;
  turning; start and stop; spawn arrival; reveal; carried (every anatomy and size can be picked up);
  recover (from a broken carry); return home; its personality behaviour from its design sheet. One
  brief per state.
- **The server never waits on a clip.** Spawns, pick-ups and transfers are the server's; the clip
  plays the state it is told, and every state from the arrival on can be cut to the idle at any frame
  (a long spawn sequence is skippable). A result the server has settled is never lost when a clip
  fails, is skipped or the player leaves. A carry is visual only: no collision, no speed change.
- **By rarity** (example): Common and Uncommon may share a sound family; Rare and up have unique
  creature sounds; Epic and up get a signature idle and a signature reveal. The example's whole spawn
  sequence aims at about 1.5 s Common and Uncommon, 2 Rare, 3 Epic, 4 Legendary: the arrival and reveal
  fit inside it.
- **Entries by anatomy** (the brief answers each item in `game.shows`, or `n/a: why` for its state;
  the checker refuses it otherwise):

| Anatomy | Must show |
|---|---|
| Biped | distinct footfalls (a `FootDown` per foot with a contact that reads); arms and body answer the legs |
| Quadruped | a correct gait (duty 0.75, footfall order); weight moving over the planted pair; tail and head that follow |
| Floating | a smooth hover; secondary sway on springs; banking into turns and pitching on speed changes |
| Winged | wingbeats that fold on the way up; the whole body banks; flap-to-glide blends |
| Blob | squash and stretch with the volume kept; bounce and recovery |
| Serpentine | a travelling wave a segment at a time; smooth follow-through to the tip |
| Titan | heavy moves on the Heavy or Colossal row (the checker fails a lighter one); long anticipation; every impact lands (dust, hit-stop, shake) |
| Multi-legged | a gait that fits the leg count (six legs wave or tripod) |

- **Never make unrelated species move alike.** Different anatomy, or the same anatomy with a different
  personality, means no shared gait row, loop periods or personality break.
- **Every size tier.** If the game scales creatures, every state plays at every size: distances
  (stride, lift, pivots) scale with the size, times with its square root. Scaling must never make a
  state unreadable or a foot slide (`references/game-motion.md`, Size tiers).
- **Quality and avoid lists** are written into every game brief by the checker and answered in the
  report (checks.md 47).

## 12. A crowd of creatures on one server

When each player's area shows many creatures and a server holds many players, hundreds of creatures
are displayed at once. Test that load on a representative phone, with a measured budget: the method
and the table to fill are in `references/game-motion.md`, section 4. **Every number below is
proposed until that test measures it.**

- **Lightweight behaviour, not NPC simulation:** the all-code route (section 4, `alivekit.md`), no
  Humanoid, no per-frame pathfinding, no physics; the server sets a state and a wander target seconds
  apart, inside the creature's home area; only state changes replicate.
- **Distance-based update rate:** full for the nearest 8 on screen within 45 studs, half rate and
  staggered to 140, the rest pose beyond, nothing off screen.
- **LOD swap by screen size:** the low mesh at 64 px tall or less (on one stud build, 1,372 to 476
  triangles: at 100 px the low mesh visibly loses edges [measured]). Idle particles only in the full
  tier.
- **Collision off** on every creature part (CanCollide, CanTouch, CanQuery where allowed; massless).
- **Measure on the phone, then set the limits:** frame time at one area's load, half and full (kit
  on against off), the kit's own time, Animators left, Motor6Ds and MeshParts per creature (proposed
  caps 12 Motor6Ds up to Rare, 20 from Epic; a build over its cap means either the cap or the rig moves
  after the test), triangles per creature (under the proposed rarity targets in `game-motion.md`),
  texture memory, particles at the busiest moment, replication. If it does not fit, lower the
  full-tier cap first, then drive fewer joints in the mid tier (a LOD mesh keeps every joint), then cut
  bones; never cut a state.

## What exists in version 1.4

| Piece | State |
|---|---|
| Explicit hinge keys | [Custom motion](references/custom-motion.md) exports user-timed keys and markers. Check binding and geometry separately. |
| Brief gate, question bank, template | written; `scripts/motion_brief.py` checks a brief and prints the beats (tested; the BOM crash and the Light row fixed in 1.0 and re-tested 2026-12-03: UTF-8, UTF-8 with a BOM and UTF-16 briefs, and every weight and agility pair; a Medium move at agility 3 failing its own default fixed in 1.3) |
| Walk and alive-layer rules (`walk.md`, `alive.md`) | measured on box stand-ins and a baked 26-stud dragon with a Python mirror of the kit (the mirror is not included); not on a phone |
| `scripts/AliveKit` (body driver, pinned-foot gait for hip-knee-ankle legs, never-still loops, look-at, startle, happy hop, sleep, springs, LOD) and `scripts/gen_rows.py` with example rows | written; the Luau **not run in Roblox** (not type-checked, linted or played) |
| Rigid-shank waddle in the kit (type `"A"`) | written; measured in the mirror on a built biped (26 tests pass); the Luau not run |
| Hip yaw in the kit (four- and six-leg rows walk with their offsets but cannot steer), pad pivot, hop-turn; a heading or wander call | not built (measured in research code only) |
| Timing, checks, effects, Roblox, Blender and rig references | written from research; the 1.0 sections measured, the rest mostly untested on a rig |
| `scripts/AnimationKit.luau` (load, play, markers, cleanup, tweens) and `scripts/CreatureIK.luau` (IK with joint limits) | written; not run in Studio |
| Plain words to a brief, keys, KeyframeSequence, report (`references/words.md`); Blender keying of a copy | written; run on three rigs and one Blender copy; the `.rbxmx` not loaded in Roblox; the vocabulary tuned on two verbs (spin, stomp) and one adjective (sleepy), each on one rig |
| `scripts/AliveKit/BodyTrack.luau` (plays `body_track.json` in step with a clip) | the maths tested headless in Lune (11 checks against the Python); `play()` not run in Studio |
| Armature builder for Blender, sheets, arc overlays, true-speed clip | not built |
| The numeric lint as a script | partly: the walk and spring tests ran in the kit's mirror, which is not included; the full lint is specified in `references/checks.md` |
| Roblox rig builder, clip builder | not built |
| Game profiles (`references/game-motion.md`, sections 11 and 12, brief questions 42-44, checks 44-47) | written in 1.2; no full motion set has been made to them yet; the crowd budget not measured on a phone |
| `motion_brief.py` `game` block (anatomy, state, rarity, `shows`, `signature`: required once present, must-show answers demanded, names checked against the profile, sound rule, signature moves owed, spawn sequence length, the quality and avoid list in the written brief) and `set` (check 44) | written in 1.2, demands and `set` in 1.3; run on a full ten-state Common set, an Epic set with gaps (missing states, no signature idle, an unanswered item, a bare "n/a", a Medium titan) and a brief without the block |
| Stud builds | 1.3: `make_action.py --setup` reads their Setup files (tested on six builds: the joint names come out); no clip adapter for a stud build is included, so `--clip` needs one written for the build (the contract is in `references/built-model.md`, The clip adapter) |
| Worked briefs 6 (a four-legged grazer) and 7 (a winged floater) | starting values; the grazer's walk numbers from a built model's measured probe, the floater's from trial limits (nothing measured) |
| A four-leg rigid-shank row, footfall kicks for head and tail, a heading or wander call, hip yaw turns | not built (a four-legged rigid-shank waddle needs the first two, any wandering creature the third) |

## Files

- `scripts/motion_brief.py`: `blank` prints an empty brief; `check BRIEF.json` lists missing
  fields with the question to ask, prints the beats, runs the rule checks, writes `<name>.brief.md`.
  A `game` block (anatomy, state, rarity, shows, signature) makes it a game creature's brief and adds
  the demands and checks; `set FILES|DIR` checks one creature's motion set (check 44). The game profile
  it checks against is the example at the top of the script: replace it with your game's.
- `scripts/words.py`, `motionplan.py`, `rigdata.py`, `vocab.json`: plain words to a brief draft and the poses
  for any `rig.json` (the vocabulary is data). `scripts/make_action.py`: a yes-approved brief to `action.json`,
  `frames.json`, `Clip.rbxmx`, `body_track.json` and a measured `report.md`. `scripts/blender_action.py`: keys a
  copy of a blend. `scripts/track_to_luau.py`: `body_track.json` to a ModuleScript for
  `scripts/AliveKit/BodyTrack.luau` (spec in `scripts/AliveKit/spec/`). See `references/words.md`.
- `scripts/AnimationKit.luau`: preload, load once, play, markers, Stopped and Ended, mute, cleanup
  on removal; tweens and sequences for non-joint properties.
- `scripts/CreatureIK.luau`: IKControl with a Pole, limits at Motor6D pivots, reach clamp.
- `scripts/AliveKit/`: `init.luau` (register, the one loop, LOD, writes, markers), `Alien.luau`
  (every layer of one creature, pure), `Parts.luau` (blink, reactions, leg IK, gait, LOD tiers),
  `Maths.luau` (random streams, curves, springs, chains, loop periods), `Rows/` (generated).
- `scripts/alivekit-rows/`: the shared, rarity and reaction rows and one example species row (a box
  biped); `scripts/gen_rows.py ROWS_DIR OUT_DIR` turns rows into `Rows/`.
- `references/`: `game-motion.md` (an example game profile: the states, anatomy entries, rarity,
  size tiers, the quality and avoid map, the crowd budget), `brief.md` (fields, 44 questions, template,
  seven worked briefs), `rig.md` (the
  `rig.json` contract, ranges first), `built-model.md` (from a built model to a clean render),
  `walk.md` (pinned-foot gait, stride, timing, body plans,
  turns), `alive.md` (loops, breaks, look-at, reactions, sleep, rarity, springs, LOD),
  `alivekit.md` (the code route, API, row format, the phone test), `timing.md` (every timing
  table), `checks.md` (the lint), `vfx-cues.md`
  (effect phases, trails, impact frames, pooling), `roblox.md` (rig, tracks, layers, IK, tweens,
  replication, traps), `blender.md` (armature, keys, export, the hinge convention),
  `words.md` (plain words to an animation), `video-references.md`, `lessons.md` (lessons and open questions).
