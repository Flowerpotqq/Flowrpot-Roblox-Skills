# A game profile: the states, body plans, budgets and timings a game asks of its creatures

> Added in 1.2, made binding in 1.3 (the brief checker demands the game block, `motion_brief.py set`
> checks the motion set, crowd numbers are marked proposed, size tiers added). Nothing here has run in
> Roblox or on a phone. Numbers tagged [measured] come from a build's own files; every other number is
> proposed: change it through `lessons.md`.

A render that looks good is not a finished creature when a game puts its creatures through many
situations. A creature is finished when it plays every state the game puts it in, reads at phone size
in each one, and costs little enough that the whole crowd fits one server.

Write that down once per game as a **game profile**: the states every creature must play, the body
plans and what each must show, what changes with rarity, the size tiers, and the crowd budget. Every
item then becomes a row value or a brief, and the brief's `game` block (`brief.md`, Q42-44) and
`motion_brief.py set` check against it.

**This page is an example profile**, for a game where collectable creatures arrive in a spawn
sequence, live in a home area, can be picked up and carried by other players, and come in five
rarities. `scripts/motion_brief.py` ships with the same example at the top of the file
(`GAME_STATES`, `ANATOMY`, `OPENING_S`). Replace those three with your game's own states, body plans
and timings; the checks read them, so nothing else in the script changes. Keep the rules of sections
2 and 3 whatever the game: they are general animation knowledge.

## 1. The motion set (example: ten states)

Every creature ships every state. A state is a brief of its own (or a row value in the kit), and the
brief names which state it is (`brief.md`, Q43). `python scripts/motion_brief.py set DIR` lists the
states that have a brief passing its own check and the ones still missing (check 44).

| # | State | When it plays | Made as | What must read |
|---|---|---|---|---|
| 1 | Idle | in its home area, standing or hovering | the alive layer (`alive.md`): never-still loops plus one break every 6-10 s | breathing, looking, weight shifts; never a frozen pose |
| 2 | Locomotion | wandering inside its home area | the kit's gait for the body plan (section 2 below, `walk.md`) | the body plan's own way of moving; feet pinned |
| 3 | Turning | every change of heading | steps, arcs or a bank, by body plan | the body leads with the head; no spinning on a planted foot |
| 4 | Start and stop | every wander leg | a start lean against travel, a stop with a settle | weight: the body lags at the start and overshoots at the stop |
| 5 | Spawn arrival | the creature first appears (dropped from a vehicle, out of a crate or portal, hatched) | one-shot clip or body track | how this body gets out: climb, drop, float, unfold |
| 6 | Reveal | the end of the spawn sequence, to the camera | one-shot, standing still | size and variant; the silhouette at its widest |
| 7 | Carried | a player or NPC picks it up and carries it (every body plan and size) | a held pose plus a struggle loop | distress that reads from below: limbs paddle, tail lashes, head looks back home |
| 8 | Recover | the carry is broken (dropped, knocked loose) | fall, land, dazed beat, shake-off | a landing with weight, then the creature collects itself |
| 9 | Return home | after the recovery, or when the game sends it home | a hurried variant of state 2 (or a short arrival if the game moves it home in one jump) | purpose: head forward, a quicker step inside the real-world pace |
| 10 | Personality | an idle break on a timer | a one-shot from the species' design sheet | the one thing that makes this species itself |

Rules that hold for any motion set:

- **The game state never waits on a clip.** The server owns every result (a capture, a spawn, a
  pick-up, a transfer); the clip is told the state and plays it. A long spawn sequence is skippable:
  every state from the arrival on must be safe to cut to the idle at any frame.
- **A carry is visual only.** The carried pose must not change the carrier's collision or speed.
  Every part of a carried creature is CanCollide false and massless; the anchored root follows the
  carrier's attachment. A giant creature looks comically big overhead and still collides like any
  other.
- **The reveal plays standing.** On a rig where the reveal pose meets a walking limb (for example a
  head lifted 8 deg with puffed cheeks that hit the front leg once the hip passes -10 deg, read from
  `ranges.md`), the reveal never overlaps a walk.
- **Nothing the server decides hangs on the client.** A result the server has settled is not lost
  when a clip fails, is skipped or the player leaves; a rejoin shows the settled state at its idle,
  never replays a clip to reach it.
- **Fit the spawn sequence's length.** The example profile aims the whole sequence (the delivery and
  the creature together) at about 1.5 s for Common and Uncommon, 2 s Rare, 3 s Epic and 4 s Legendary
  (`OPENING_S`; targets, not fixed). The creature's arrival and reveal are the end of that time, not
  added after it.

### Size tiers

If the game scales creatures by tier (say 1×, 2×, 4× and 8× visual size), the motion set must hold at
every tier, from one row:

- **Distances scale with the size, times with its square root.** Stride, lift, pivots and spring
  lengths multiply by the visual scale; loop periods, step times and spring frequencies by its square
  root (`alive.md`, `walk.md`: the same Froude number at every size). Angles do not change. Pinned feet
  keep slide at 0 at every scale only if the stride is scaled with the legs: test the largest tier on
  the speed ramp too.
- **Scale the model, not the clip.** The model is scaled once when it spawns (its parts and Motor6D
  offsets together); the clip and the kit's rows stay the same apart from the two rules above.
  Whether the game's scaling call moves the Motor6D offsets with the parts is unverified: check it on
  the first scaled creature in Studio before trusting it.
- **Big tiers wander less.** A wander leg is a share of the home area, not a fixed distance in studs;
  a tier too big to wander turns and plays its idle in place (proposed: the two largest tiers).
- **The largest tier should read as extraordinary**, for example a reveal that keeps growing past the
  expected size, while it collides like any other creature.

### By rarity (example)

| Rarity | Sound | Presentation |
|---|---|---|
| Common, Uncommon | may share a sound family: one set of calls reused across species, pitched and timed per species | the shared states, the species' personality break |
| Rare | unique creature sounds | as above, with its own call on the reveal |
| Epic | unique | a signature idle and a signature reveal (if the design sheet asks only for the reveal, plan both: the idle may be the lighter one) |
| Legendary | unique | a signature idle and a signature reveal, the most distinctive motion in the game |

Every sound fires from the same marker as its effect (`vfx-cues.md`). With sound off the motion still
reads. The alive layer's rarity rows (`alive.md`) still set the feel: commons quick and bouncy, the
rarest slow and heavy. Where a species' design says otherwise (a Common whose steps are heavy), the
design wins for its gait and the rarity row keeps the reactions.

The rarities the checker accepts are the keys of `OPENING_S`, and each must have a row in
`scripts/alivekit-rows/rarity.json` (AliveKit looks the row up by name). To add a rarity, add both,
and test the Luau.

## 2. Body plans: what each must show

Each creature's brief has a `game.shows` answer for every item below (the checker refuses it
otherwise, and an item a state cannot show is answered `n/a: why`), and the written brief lists them as
its ANATOMY MUST-SHOW table. The kit or the clip must show every item, at phone size.

| Anatomy | Must show | Brief entries | Where the numbers are |
|---|---|---|---|
| Biped | distinct footfalls; arms and body that answer the legs | one `FootDown_<leg>` per footfall with a contact pose that reads (a dip of the body, a dust puff); arms counter-swing against the legs; the torso rolls toward the planted foot | `walk.md` (waddle, knee walk), `timing.md` |
| Quadruped | a correct gait; weight moving between the legs; tail and head that follow | footfall order hind, same-side fore, other hind, other fore at duty 0.75; the body rolls and drops over the planted pair; the head nods against the hips; the tail lags the hips 2-3 frames a link | `walk.md`, `timing.md` Quadruped walk, checks 29 and 21 |
| Floating | a smooth hover; secondary sway; banking and acceleration | a hover bob on one sine (no noise above 0.5 Hz); hanging chains (tentacles, fins) lag as springs at damping 0.6; the body rolls into a turn and pitches nose-down on speeding up, nose-up on braking | `alive.md` Springs; check 16 jitter |
| Winged | wingbeats that push air; the whole body banks; glides that blend | the flap cycle (fold on the way up, the tip trails the wrist, the body drops and rises against each beat); a turn rolls the root, the outer wing higher; flap to glide blends over at least 0.3 s with the wings settling into the glide pose with overshoot | `timing.md` Flap rate, The flap cycle; checks 18-20 |
| Blob | squash and stretch; a bounce that recovers | scale parts in code with the volume kept (height scale × width scale² ≈ 1); squash on landing, stretch on take-off, an overshoot back to round. On a part-built model scale is a code layer (the part's `Size`, and the joint offsets of the parts riding on it, moved with it), never a clip: a KeyframeSequence pose carries a CFrame, not a scale | `timing.md` easing; rig: scale allowed (Q29); the bone the rig marks as scaled (a cheek puff, 1.0-1.28) |
| Serpentine | segmented movement; a body that follows through | a travelling wave with a fixed phase step per segment; each segment a spring at damping 0.6; the tail tip lags most | `alive.md` Springs; check 11 chain order |
| Titan | heavy moves; long anticipation; impacts that land | the Colossal row, Heavy at the least (anticipation 18-30 frames, agility 5); every footfall a contact with dust, a short hit-stop and camera trauma near the player | `timing.md` Beats and weight, Attacks |
| Multi-legged | a gait that fits the leg count | six legs wave or tripod | `walk.md` Body plans |

A hybrid (a mechanical or object-like creature) takes the entry of the body plan it moves like, plus
its machine parts as secondary chains. **Never make unrelated species move alike**: two species with
different anatomy, or with the same anatomy and different personalities, do not share a gait row, a
loop period set or a personality break (check 46).

## 3. Quality: what must be there, what must not

Each item is tied to a check in `checks.md`; the report answers every row.

| Must show | Checked by |
|---|---|
| Anticipation | 3 (wrong way first, 15-30%), 1 (beats present) |
| Weight | the weight row; 21 (head steadiness); the body's drop and settle on contacts |
| Follow-through | 5, 6 (overshoot and settle) |
| Secondary motion | 11, 12 (chain order and gain) |
| Exaggeration | 34, 39, 41, 45 (big enough at phone size) |
| Personality | the species' personality break exists and differs from the other species' (44, 46) |
| Clear silhouette | 42 (phone preflight); the key pose read at 64 px tall |
| Smooth transitions | 17 (loop seam), 37 (pops); every state change fades (0.1-0.3 s) |

| Must not show | Checked by |
|---|---|
| Sliding feet | 28 (on a speed ramp with a stop) |
| Floating contact points | a planted sole sits on the floor: sink 0 and stance lift under 0.02 studs (the handoff bake report) |
| Unnatural deformation | rigid parts only turn; scale only on parts the rig marks as scaled, inside its range, volume kept |
| Jitter | 16 |
| Disconnected limbs | every part touches its parent in every sampled pose; a joint gap that opens (a wedge between a leg and a levelled hoof) is measured and must not show at phone size |
| Too fast | 24 (idle under 1 Hz); real-world step pace (`walk.md`); a hurried return at most 1.3 × the walk's step rate |
| Robotic | 7 (no linear stretches), 9 (no dead holds), 10 (no twins) |
| Identical motion across species | 46 |

**Big enough to read is part of quality.** A tail at ±10 deg was clean and invisible: a reviewer
(2026-12-02) could not tell +10 from -10 on a built quadruped from behind even at full size, and
asked for ±20-25 deg with a short overshoot. Clean ranges that are tight are the usual cause of weak
motion; use the reach in `rigdata.REACH` and gate on visible overlap (check 41), and when the rig
itself is too tight, ask for the rig change with numbers (`alive.md`, the last section). Starting
floors at phone size: tail ±20-25 deg at the root, head look and nod 12-15 deg (a reviewer's asks on
a 26-stud dragon, `alive.md`). A floor the clean range cannot reach is a rig change, not a pushed
joint.

## 4. A game with many creatures on screen: the budget

Say each player's home area shows N creatures and a server holds P players: N × P displayed
creatures on one server (20 a player and 10 players make 200). Test the game at that load on a
representative phone, and measure the budget there; do not guess it.

**How the crowd runs (cheap by design):**

- **Code, not NPCs.** Displayed creatures run on the all-code route (`alivekit.md`): no Humanoid, no
  pathfinding each frame, no physics. The anchored root moves by `workspace:BulkMoveTo`, joints by
  `Motor6D.Transform`, from one shared loop. Sines, springs and pinned feet are the layers; nothing
  simulates.
- **The server sets states, the client animates.** The server picks a wander target now and then
  (seconds apart, inside the home area's bounds) and sets the state (idle, wander, carried,
  recovering, returning). Only state changes replicate; never a CFrame a frame.
- **Collision off.** Every creature part is CanCollide false, CanTouch false, CanQuery false where
  the game allows, massless. The interaction prompt sits on one invisible part. A stud build's Setup
  file may leave the body part CanCollide true and the rest massless (`built-model.md`, Stud builds):
  turn the body's collision off for display, or use a separate simple collision part.
- **Distance tiers** (`alive.md`, LOD): full for the nearest 8 within 45 studs and on screen; half
  rate, staggered, out to 140; the rest pose written once beyond; nothing off screen. Most of the
  crowd is in other players' areas and sits in the cheap tiers.
- **Mesh LOD by screen size.** Swap to the low mesh only when the creature is 64 px tall or less on
  screen. On one stud build (1,372 triangles, LOD 476) the low mesh lost the brow and cheek edges at
  100 px (160 outline pixels differ); at 64 px 48 differed and at 40 px 18 [measured].
- **Effects by tier.** Idle particles run only in the full tier; a personality break's burst plays in
  full and half tiers; nothing beyond.

**Count what each build already carries** before the test, from its `rig.json`, bake report and
Setup file: Motor6Ds, MeshParts (one per bone plus welded colours, hero and LOD), hero and LOD
triangles. Multiply by the crowd: 200 creatures of a 12-joint, 20-part build are 2,400 Motor6Ds and
4,000 MeshParts on the server. The Motor6D count is what the kit writes in the full tier; the part
count is what every client draws.

| Creature | Rarity | Motor6Ds | MeshParts (hero = LOD) | Triangles hero | Triangles LOD |
|---|---|---|---|---|---|
| (one row per build) | | | | | |

**The method: a measured budget on a phone** (proposed; it extends the kit's phone test in
`alivekit.md`):

1. **The device.** The weakest phone the game must run on, named in the report with its model and
   Roblox graphics level. Plugged in, landscape, graphics quality fixed (not automatic), the same for
   every run.
2. **The place.** All N × P home areas at their real spacing, each with its N creatures, a mix in the
   shipped proportions (mostly Commons). Until enough real creatures exist, place copies of the builds
   you have: their Motor6D and part counts are the cost. Collision off on every creature part.
3. **The runs.** For 0, N (one area), a half and the full load, each with the kit off and on, and the
   camera at the player's own area: wait 15 s after each switch, then record 60 s. A second set with
   the camera where most areas are in view.
4. **The numbers.** From the MicroProfiler and the Developer Console: frame time median and 95th
   percentile, the kit's own `AliveKit` label (median and worst), FPS, client memory (total, and the
   mesh and texture categories), particles alive at the busiest moment (a personality break on the
   nearest 8), network receive per second, and the count of Animator and AnimationController instances
   left. Every number with the device, the run and the date.
5. **The budget.** The share for creatures is what fits under the device's frame budget (33.3 ms at
   30 FPS) after the rest of the game; until the game exists, the proposed caps below hold. Write the
   measured column, then move the caps to what passed; a cap no run has tested stays marked proposed.

| Item | Proposed cap (until measured) | Measured |
|---|---|---|
| Frame time with the full load placed, kit on, against kit off | at most 1.5 ms more (median), 3 ms (95th percentile) | |
| The kit's own label at the full load | median 1.0 ms or less, worst 2.5 ms | |
| Animator or AnimationController per creature | none on the code route; count any that remain | |
| Motor6Ds per creature | 12 for Common to Rare, 20 for Epic and up (a build over its cap: the test decides whether the cap or the rig moves) | |
| MeshParts per creature (one per bone plus welded colours) | 20 for Common to Rare, 40 for Epic and up | |
| Triangles per creature, hero mesh | by rarity from Common up: 3,000, 4,500, 6,000, 8,000, 12,000; the LOD mesh about a third of the hero | |
| Texture memory | shared stud tiles (one set of 256 px tiles for the whole game) | |
| Particles alive at the busiest moment | 200 for one player's view | |
| Replication | state changes only; under 1 KB a second per home area | |

If the full load does not fit, lower the full-tier cap (8 to 5), widen the rest tier, drive fewer
joints in the mid tier (a stud build's LOD mesh keeps every joint), then cut bones: never cut a state
of section 1.

## 5. Worked briefs

Two worked briefs in this example profile's terms are in `brief.md`: 6 (a four-legged grazer, a
Common) and 7 (a winged floater, a Rare).
