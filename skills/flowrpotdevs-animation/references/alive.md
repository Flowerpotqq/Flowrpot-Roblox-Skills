# The alive layer: never still, from one row of data

> New in 1.0. The behaviour of `scripts/AliveKit` and the numbers behind it. Measured in a Python
> mirror of the kit on a box biped and on a baked 26-stud dragon (Blender previews); not run in
> Roblox or on a phone. The row format and the API are in `alivekit.md`.

## What runs every frame, in order

1. The never-still loops (breath, drift, sway, weight shift).
2. Any reaction or idle break, as tracks on top.
3. The sleep pose.
4. The body: tilt, rear, rise and the pinned-foot walk (`walk.md`).
5. The legs by IK.
6. The look-at.
7. The spring chains (tail, ears, antennae), kicked by impulses from reactions.
8. The blink.
9. Every joint clamped to its row range, then written.

## Never-still loops

- Four loops: **breath** (the body rises a few hundredths of a stud, 0.025 on a 5-stud biped, the head and ears a few frames later; markers
  `BreathIn`, `BreathOut`), **drift** (head or neck), **sway** (tail), **weight shift** (body roll).
- Base periods for a 15-stud creature: breath 4.28 s, sway 3.02, drift 6.12, shift 9.71. Scale each by
  √(size / 15).
- Round each period to whole frames at 60 fps, and nudge them until no two share a factor and no
  ratio sits within 3% of 1, 1/2, 2/3 or 3/4. The kit's `pickPeriods` does it: 0 bad pairs at any size
  from 2 to 40 studs [measured]. Worked example (26.2 studs): breath 339, drift 485, sway 233, shift
  769 frames.
- A random phase per creature, from its seed. Nothing idle faster than 1 Hz.
- Measured in the previews: the longest stretch with no joint moving was 0.067 s (dragon) and 0
  (biped).

## Breaks: one every 6 to 10 seconds

- Roll one break every 6 to 10 s (a calm creature), never the same one twice running, never during a
  reaction, faded in and out over 0.25 s.
- In the kit: a glance and a weight shift. Designed and not built: stretch, sniff, yawn.
- No break that needs a joint the row cannot move cleanly. A sit or lie-down waits until `ranges.md`
  shows the legs can fold.

## Look-at with interest scores

| Target | Score | How it fades |
|---|---|---|
| A player within 15 studs | 100 × (1 − d / 15) | |
| An event spot within 20 studs (something landed, food) | 80 | halves every 3 s |
| Another creature within 8 studs | 30 | |
| Idle gaze drift | 10 | a new random point every 4 to 8 s |

- Switch only to a target at least 20% better, and only after 1.5 s on the current one. A target
  that has been watched drops to half its score for 10 s. Markers `LookStart`, `LookEnd`.
- The aim rides springs: half-life 0.12 s for a small creature, 0.25 s for a heavy one, 0.05 s for a
  startle's snap.
- Limits come from the clean ranges. Past the yaw limit a biped turns its body in place. A creature
  with no head yaw only nods (and tilts, if its rig has a head roll joint); a quadruped with no head
  yaw cannot look sideways at all until a rig change adds one. **A creature with no clean head or
  neck joint cannot look in the kit at all:** the look drives bones only (a look through body moves is
  open question 17 in `lessons.md`).

## Reactions

Two tables by weight, picked by the rarity row: **light** (quick and bouncy) and **heavy** (slow).
Their body rise is in studs for a creature about 5 studs tall; the species row's `body.rise` scales it
(a 9-stud creature: about 1.8). Angles are in channel units the row maps to its bones.

| Reaction | Light | Heavy |
|---|---|---|
| **Startle** (an event within 10 studs) | head snaps (spring half-life 0.05 s); a 0.25-stud hop; ears kick on spring impulses; holds the look 0.4 s; settles 0.2 s. Marker `StartleHit` | no hop: the head pulls back in 2 to 3 frames, the body drops 0.05 studs, the tail and wings flare; hold 0.6 s, settle 0.45 s |
| **Happy hop** (collected, fed) | crouch 0.10 s down 0.152 studs (30% of the hop, the wrong way first); launch 0.05 s; 0.34 s in the air to a 0.506 apex; land; a small second dip; settle. Head up and level, ears up, no head roll. Twice for the commonest rows. Markers `HopLaunch`, `HopLand` | a **proud stomp**: the body rears about the hind ankles (which counter-turn so the soles stay flat), both front feet lift and slam on `HopLand`; then a proud hold |
| **Sleep, standing** | after 60 to 90 s with nothing to look at: breath 1.5× slower, lids (if it has them) close over 1.2 s, the head nods; marker **`SleepStart`** for a Zzz effect. A player within 15 studs or an event wakes it in 0.3 s (`SleepEnd`) | the same, slower |

- **Happy and startle must differ in silhouette.** The first light hop (crouch 15%, apex 0.25, the
  same head roll as the startle) read as the startle in a reviewer's stills [measured: a visual review of the stills].
  Fix: a deeper crouch, twice the height, the head up and level instead of rolled.
- **Habituation:** the third startle within 10 s plays at half size (rise 0.275, 0.267, 0.129
  [measured]).
- The startle is stylised on purpose: in animals the legs follow the head 145 to 395 ms later
  [read]; here it is 3 to 6 frames, so it reads on a phone.

## Rarity rows

| Rarity | Table | Time scale | Happy hops | Speed spring half-life | Overshoot |
|---|---|---|---|---|---|
| Common | light | 1.0 | 2 | 0.10 s | 10% |
| Uncommon | light | 1.0 | 2 | 0.12 | 8% |
| Rare | light | 1.25 | 1 | 0.15 | 6% |
| Epic | heavy | 1.0 | 1 | 0.20 | 4% |
| Legendary | heavy | 1.0 | 1 | 0.25 | 2% |

Rare's row is a choice (no source): the light table, slower, one hop. Rename or add rows freely; a
species row names its rarity.

## Springs: damping 0.6 for chains

- Use **model F**: each link's world angle springs toward its parent's world angle plus its own
  offset (rest plus any loop drive).
- At 2 Hz [measured, 4-link chain, step input]: damping 0.4 overshoots **73%** at the tip, because
  each link rides the one before; damping **0.6** overshoots 20% and settles in 1.0 s, at most 2.4°
  a frame. The kit's 3-link chain at 0.6: link 1 overshoots 9.5% and settles in 0.47 s, link 3 19.3%
  and 0.98 s.
- A single spring may keep 0.3 to 0.5 (`timing.md`); a chain of two or more links gets 0.6.
- Model R (each link springs relative to its parent) overshot 72 to 140% at every damping tried:
  do not use it.
- Step springs in closed form (exact for any dt), so the result does not depend on the frame rate.
  Reactions kick chains with impulses in degrees a second.

## LOD and the cap of 8

| Tier | Where | What runs |
|---|---|---|
| full | within 45 studs, on screen, the nearest **8** | everything, every frame |
| mid | 45 to 140 studs, or past the cap | everything at half rate, staggered so they do not all step on one frame |
| rest | past 140 studs | the rest pose, written once; the clocks keep running |
| off | off screen | nothing; chains re-seed when it comes back |

The 45 and 140 come from the 2-pixel visibility gates; **the cap of 8 is a guess until the phone
test** (`alivekit.md`).

A game can hold far more than a pen: many players, each with an area full of creatures, can put
hundreds on one server. The tiers above carry that crowd; the mesh LOD swap, the effects by tier and
the table of what to measure on the phone are in `game-motion.md`, section 4.

## Markers the kit fires

`BreathIn`, `BreathOut`, `LookStart`, `LookEnd`, `StartleHit`, `HopLaunch`, `HopLand`, `SleepStart`,
`SleepEnd`, `FootDown_<leg>`. Effects and sounds hang off these (`vfx-cues.md`). A marker raised by a
game event between frames is kept until the next step and fired then.

## Eyes painted into the face are never animated

If the eyes are painted or baked into the face, there is no blink, no eye pop, no glow pulse and no
eye dart, and no new eye part is added unless the person asks for one. Write the difference in the
brief ("eyes painted in: no blink"). A blink needs lid parts on joints (or, on a box stand-in, eye
boxes the kit scales shut).

## When the clean ranges are too tight to read

Every pose can pass the clip check and the motion can still be too small to see. Worked example: the
26-stud dragon's alive layer was clean (worst pose 1 cube, no frame over 2), but the look-at was ±4°,
the stomp lifted 0.17 studs with a 1.9° rear and the sleep nod was 5°. A reviewer scored it 4/10:
"looks like idle"; 0.17 studs on that body is about 1 pixel in a phone-sized view. Every bigger value
they asked for (look 12 to 15°, lift 0.5, rear 5 to 6°, nod 12 to 15°) poked cubes.

- Do not push a joint past its clean range to make the move read.
- Ask for the rig change with numbers (more neck and brow clearance, a head yaw bone, hip and knee
  room), and for an effect cue that carries the beat meanwhile (dust on `HopLand`).
- Say in the report that the motion is clean but too small to read until the rig changes.
