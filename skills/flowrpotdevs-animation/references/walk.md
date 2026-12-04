# Walking: distance drives the gait, planted feet are pinned

> New in 1.0. Measured on box stand-ins and a test dragon's joint pivots with a Python mirror of
> `scripts/AliveKit`. Nothing here has run on a phone or in Roblox. The worked examples are a
> 5.7-stud biped and a 26-stud quadruped dragon; use your own creature's numbers.
> Tags: [measured] on a stand-in or a baked model, [derived] from a formula, [read] from a source,
> [guess] a starting value.

## The core: one rule for every legged body

- **One gait phase per creature, advanced by distance**: phase += distance / stride. It only decides
  *when* each leg lifts (the leg's `offset` in the cycle), never where a foot is.
- **A planted foot is pinned in world space.** Its joint angles come from IK: the 2-bone solve for a
  hip-knee-ankle leg, θ = asin(dz / L) for a rigid shank.
- **A lifted foot swings to its next target in a fixed swing time** (a Hermite curve with a lift
  apex). Duty then falls as speed rises, as it does in animals, with no extra code [read: insect
  swing times stay constant across speeds].
- **Speed rides a critically damped spring** (half-life 0.10 to 0.25 s by agility), clamped at 0, so
  the body never backs up. Stop overshoot belongs to the head, tail and ears, never to the body.
- **The stop:** a foot in the air finishes its swing to a spot under its hip, pinned feet stay put,
  then the creature stands. A time-driven cycle leaves a foot hanging.

| Speed ramp 0 → 2 → 0.8 → 2 → 0 studs/s, 10 s, 83 stances | Worst slide per stance |
|---|---|
| distance phase, feet pinned | **0.000 studs** [measured] |
| distance phase, feet not pinned | 0.51 |
| ordinary time-driven cycle | 0.89 |

The slide gate is **0.08 studs**: about 2 pixels at 20 studs on a phone [derived; the phone's 720 px
and 70° view are a guess]. A pinned foot cannot slide at any frame rate.

## Stride follows from the clean range

The stride can never be longer than the legs can reach inside their clean range. Work out the
stance **half-sweep** (how far a planted foot can sit ahead of or behind its hip) in three steps,
and take the smallest:

1. **The leg's geometry.**
   - **Rigid shank, or any leg that stays straight and swings at the hip:** a swing of ±θ moves
     the foot ±L·sin θ, so the sweep is 2·L·sin θ. **L is the hip pivot to the ankle pivot** when the
     ankle counter-turns to keep the sole flat (hip to sole only with no ankle joint), and the leg's
     rest lean comes off θ first. Worked example (5.7-stud biped): L = 1.551, so its clean ±10° gives
     a sweep of 0.534 studs (not 1.08: an early estimate used hip to sole and forgot the next step).
   - **Hip, knee and ankle (type K), planted by IK:** the leg must stand **crouched**. The reach is
     √((reach·Lmax)² − h²), with Lmax = thigh + shin (hip pivot to ankle pivot), h = the hip pivot's
     height above the planted ankle pivot (row: `hip y − footDrop`) and reach about 0.995. A leg that
     stands straight (h = Lmax) has no reach at all.
2. **The clean ranges.** Solve the leg at both ends of the sweep (foot at +half-sweep and at
   −half-sweep) and check the hip, knee and ankle angles are inside their clean ranges. Shrink the
   half-sweep until they are. **One-sided ranges:** a knee clean only from 0 to 20 can only bend
   further, so a foot planted under a straight knee cannot move at all. Stand the legs at mid-range
   (crouched, with room to open and to close), or ask for the range.
   **How, for a hip-knee-ankle leg:** put the ankle pivot at (±h, footDrop) under the hip, solve the
   two links for the hip and knee angles, set the ankle to keep the sole flat (it counter-turns by
   the hip plus knee change), and test all three against their clean ranges. Halve h until they pass,
   then step back up by 0.01 studs. **A narrow ankle range caps the sweep too:** the sole-flat
   counter-turn needs the ankle to cover the hip and knee change (worked example: an ankle clean only
   ±20 held a quadruped to a 0.13-stud half-sweep and a 0.03-stud lift, under the 0.08 gate). Then
   check the lift: the ankle at its apex mid swing, the knee and ankle still inside. The kit clamps a
   joint at its limit silently, so a row that skips this check walks with sliding feet.
3. **The speed.** The stride is the sweep plus the body's travel while a foot is in the air:
   stride = max(0.05, min(S, 2·half-sweep + v·Tswing)), and the half-sweep used = min(half-sweep,
   (stride − v·Tswing) / 2). Slow steps are short steps. **A waddle needs both feet down for a
   moment** (duty above 0.5) so the roll can hand over from one sole to the other: that caps v·Tswing.
   Worked example: sweep 0.534 + 1.07 studs/s × 0.40 s = a 0.95-stud stride at duty 0.555, 2.26 steps a
   second [measured in the kit's mirror; 1.08 would need duty 0.5].

- The kit does steps 1 and 3 on its own. **It does not do step 2:** it clamps a joint to its row range
  after the IK, silently, and a clamped planted leg slides. Do step 2 when you write the row.
- Keep the step rate (next section) and let the speed fall with the stride: the 5.7-stud biped above
  goes from the 2.3 studs/s its brief wanted to 1.07 [measured], both hips at 9.9°, lift 0.22.
- **Start from standing:** the first foot lifts at once (phase = max(phase, min over legs of
  (count + 1 + offset) − 0.03)). Without it a planted ankle slid **0.36 studs** on a speed ramp; with
  the reach rule and this start, **0.019** [measured].
- **Swing lift** (row `walk.apex`, the ankle's rise at mid swing): at least 0.08 studs (the clearance
  gate), up to 5-10% of the leg length, and no more than the clean knee fold allows. At a ±10° hip
  swing a straight-legged quadruped's knee must fold 22° for 0.08 studs at mid swing, 46° to hold it
  over the middle 60% of the swing (27° and 54° for 0.15) [measured].
- **When the clean range is short, shorten the stride.** Never let a joint leave its clean range to
  reach a longer one. If the stride that fits is too short to read, the walk waits for a rig change.
  Worked example: the 26-stud dragon's longest usable straight-leg stride was 0.82 studs (at most
  12 cubes poking), 0.6 studs/s at its cadence: a creep, not a walk. The ask that unblocks it is
  exact: hips clean for ±10° (better ±15°), front knee 0 to 25°, hind knee −25 to 0°.

## Step timing: real-world pace

Give every creature the same Froude number, Fr = v² / (g·h) ≈ 0.08 (a calm stroll [guess]), with
real-scale gravity g = 35 studs/s² (1 stud = 0.28 m) and h the hip height. Stride ≈ 2.3·Fr^0.3·h ≈
1.08·h (Alexander's rule; the constants are unconfirmed [read, secondary]).

| Hip height h (studs) | Speed (studs/s) | Strides a second | Steps a second (two legs) |
|---|---|---|---|
| 1.7 to 2.0 | 2.2 to 2.3 | 1.11 to 1.19 | about 2.2 |
| 2.2 | 2.5 | 1.05 | 2.1 |
| 2.75 | 2.8 | 0.94 | |
| 4.3 | 3.5 | 0.75 | |

- Roblox gravity (196.2) gives small bipeds 5 steps a second, which reads as frantic. A king penguin
  waddles at about 2.5 steps a second [read: Willener et al. 2016]; a toddler at about 3.
- The world keeps Roblox gravity for physics. Only the creature's own gait and code-driven hops use 35:
  a 0.5-stud hop then hangs 0.34 s (0.14 s at Roblox gravity). Floatier suits small creatures; judge
  it on heavy ones.
- Then cap by the rig: the speed is stride × strides a second, with the stride from the clean range.

## Body plans

| Plan | Walk | Turns | Measured |
|---|---|---|---|
| **Two legs, rigid shanks** | **waddle**: the body rolls 7 to 9° about the planted foot's outer sole edge (a penguin's 7.4 to 8.5°), so the planted foot stays put and the other lifts track × sin(roll), about 0.2 studs. Duty above 0.5 | about the planted foot's sole edge | in the kit (type `"A"`): contact-point slide 0.00007 studs, sole corners 0.008 walking straight, lift 0.22, hips inside ±10 at 30, 60 and 144 fps. Turning in place keeps the contact point but sweeps the sole corners about 1 stud a stance (no gate for that yet). A standing waddler's body cannot rise or roll for the loops and reactions: its legs fix it |
| **Two legs, knees** | 2-bone IK on pinned feet, offsets 0 and 0.5 | in place about the hips | planted ankle slide 0.042 / 0.015 studs on the kit's stand-in |
| **Two legs on pads** | rock and pivot: roll onto one pad, yaw about it, plant; **hold the pads 3° toe-down** | yaw more on one side: 10° a stride gives a 4.7-stud radius | slide 0 only with the toe-down hold; a flat pad scuffs 0.09 to 0.17 |
| **Four legs** | lateral-sequence walk, duty 0.75; legs lift (row `offset`) at LH 0, LF 0.25, RH 0.5, RF 0.75 | **only with a hip yaw joint** (below) | slide 0 (pinned). A rigid-shank body bobs only L(1 − cos θ), 0.005 studs at 5°, so the visible bob must come from head and tail springs kicked on each footfall (not in the kit yet) |
| **Six legs** | slow: a wave from back to front, duty about 0.83, offsets exactly 1/6; quicker: a tripod, duty 0.5 | hip yaw, as for four legs | slide 0 at 30, 60 and 144 Hz; the tripod never has fewer than 3 feet down; offsets off 1/6 leave only 4 feet down for 2% of the cycle |
| **No legs** (drift, swim, glide) | drift with a bob and a nose tilt into travel; a wing tip trails its root by **0.25 of a cycle**, in loops of whole cycles | free | a 0.15 lag jumps 3.4° a frame (fails); 0.25 stays at 3°. 0.25 draws a banana-shaped tip path; a clear figure-eight needs 0.35 |

Not measured: a one-hinge-per-joint solve on six legs; any of these from game footage.

## Turning

- **A planted foot slips by about its lever × the body's yaw during its stance**, where the lever is
  the foot's distance from the turn pivot. Keep yaw per stance ≤ 0.08 / lever (radians). A formula
  that counts only the stride chord under-estimated the slip 11-fold [measured].
- **So turning steps are short steps.** On a turn, cut the stride and the yaw per step together until
  every planted foot stays under the gate.
- **Pitch-only hips cannot turn a quadruped in a small space.** Worked example (26-stud dragon):
  slip 0.84 studs at a 4-stud radius, 0.26 at 12, 0.076 at 40, so the smallest clean radius is about
  **39 studs**. With a **hip yaw joint** (two bones at one pivot: yaw parent, pitch child) it falls to
  **3.9** [measured; the formula gives 4.35]. The rig change to ask for: a yaw bone at each hip,
  the parent of the pitch bone at the same pivot, clean to at least the yaw a step needs (step length
  ÷ turn radius, in radians: 1-stud steps on a 4-stud radius need about 14°), so about ±15 to ±20
  [derived]. Without it, a turn on the spot takes the long radius (worked example: 90° in about 19 s
  for a 4-stud quadruped).
- Without hip yaw: walk straight, or hop-turn small light creatures (all feet off, yaw in the air,
  30 to 45° a hop [derived, not tried]). A shuffle-turn on pitch hips skids 3.2 studs × the yaw on a
  26-stud body: rejected.
- Bipeds turn freely about the planted foot (measured for the pad pivot; reasoned for the waddle).
- Use the lever rule for every turn radius. A chord-only arc formula, R ≈ w + (duty·S)² / 0.64,
  ignores the lever and predicted 11 times too little slip: do not use it.

## The planted-feet budget for body motion

Any body pitch or roll while feet are down moves each foot by lever × angle:

- pitch ≤ asin(0.08 / half the fore-aft foot spacing); roll ≤ asin(0.08 / half the track).
- Worked example (26-stud dragon): 1.9° of pitch, 2.1° of roll. Bipeds roll freely about the sole
  edge: that roll *is* the waddle.
- Cap the start and stop lean at that budget (real-scale gravity alone would ask 12 to 18°). A bank
  of up to 2° in curves fits every budget.

## Airborne feet (hops, startles)

- On take-off each foot **eases from its last ground pose** to its hang point under the hip over
  0.07 s, tucked by 0.08 × clamp(height off the ground / 0.15, 0, 1), never below the ground.
- On landing the pins go where the feet hang.
- Why: switching straight to the hang pose popped a knee 25.6° in one 60 fps frame. A lead-reach
  blend made it 39°, a height tuck 20°, easing from the take-off pose 10.6° [measured]. Lesson
  2026-11-29 in `lessons.md`.

## What a walk brief adds

Speed and stride (or the cadence from the hip height), the body plan, the turn method (in place,
arcs or hop), the clean hip and knee ranges from `ranges.md` and the stride they give, the slide
gate, and the footfall markers (`FootDown_<leg>`) with their effect or "none". `motion_brief.py`
checks period = stride / speed.

## In the kit, and not

- `scripts/AliveKit` walks rows with `legs.mode = "pinned"` and `type = "K"` (hip, knee, ankle) or
  `type = "A"` (a rigid shank: the waddle), any number of legs, each with its `offset` (when it lifts,
  as a fraction of the cycle). The game sets
  the speed (`setSpeed`); the creature walks along its facing; a biped turns in place toward what it
  looks at. Run in the mirror on a two-legged stand-in (K) and a built 5.7-stud biped (A).
- **Not in the kit:** a heading or wander call (a pen wander needs one: today the game moves the
  creature with `setPivot` between walks), any quadruped or six-leg turn (hip yaw), the pad pivot,
  the hop-turn, spring kicks on footfalls, and a warning when a planted leg is clamped. The four-leg,
  six-leg and wing proofs used separate research code.
