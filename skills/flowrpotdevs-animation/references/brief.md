# The motion brief: fields, questions, template, examples

> Starting values reasoned from research, not yet tested on a rig. Frames at 30 fps unless stated;
> seconds are the truth. For exact timing use [custom motion](custom-motion.md).

## The eight fields and the questions (32, plus 9 for walks and the alive layer, plus 3 for a game's creatures)

The eight fields are filled by: 1 purpose (Q1 to Q3), 2 weight (Q5), 3 agility (Q6), 4 anticipation
(Q10, Q11), 5 follow-through (Q13, Q14), 6 secondary parts (Q16), 7 effects and sound (Q22, or an
explicit "none"), 8 playback (Q19, Q28). Defaults in bold; ask a group only if the prompt and the
rig data have not answered it.

**Purpose**
1. What is it for? **gameplay action** / idle or ambient / locomotion / cutscene or reveal / UI or shop showcase
2. Who triggers it? player input / **enemy or NPC** / ambient (nobody)
3. How is it seen? **phone, third person, 20-40 studs** / close-up / far (over 80 studs) / fixed side view
4. Must a player be able to react to it? **yes (enemy attacks)** / no

**Weight and agility**
5. Weight class? Light / **Medium** / Heavy / Colossal
6. Agility step? 1 twitchy / 2 agile / **3 athletic** / 4 heavy / 5 colossal
7. Mood? **neutral** / alert / tired / angry / playful
8. Size (longest dimension, studs)? read from the model, else ask

**Beats and anticipation**
9. Total length? **from the weight table** / a fixed time the game needs
10. Anticipation kind? **wind back the opposite way** / crouch or squash / inhale / clench or coil / none (player light attack only)
11. Anticipation length? **from the table (Light 2-3 frames, Medium 4-6, Heavy 9-14, Colossal 18-30)**; at least 8 frames plus the answer's start-up if Q4 is yes
12. Hold at the top? none / **drifting hold 2-3 frames** / charged hold with tremble

**Follow-through**
13. Overshoot? none / **8-12%** / 15-20% (rubbery)
14. Settle? **from the agility step (0.15-0.64 s)** / cut short (cancellable from frame N)
15. Hit-stop on contact? none / **by weight (Medium 0.07-0.10 s)** / finisher 0.2-0.3 s

**Secondary action**
16. Which parts lag behind? from the rig: tail, neck, wings, ears, jaw, cloth; **all chains in the rig**
17. How floppy? stiff / **medium (2 frames a joint, gain 1.15-1.2)** / floppy
18. Face during the move? **eyes wide in anticipation, blink in the settle** / brows down / mouth open / none

**Loops and layers**
19. One-shot or loop? **one-shot returning to idle** / seamless loop / hold last pose
20. What keeps running underneath? **breath and blink** / nothing / full idle stack
21. Break symmetry? **yes, 1-3 frames** / no (wings in flight, eyelids)

**Effects and sound**
22. Effects? none / **default set for the weight (trail in the action, flash and burst at contact, dust in the settle)** / custom list
23. Trail? none / **plain trail** / lightning trail / ghost copies / stretch
24. Impact frame? none / **silhouette flash** / white frame / two-tone / full sequence
25. Sounds? **whoosh in the action, hit on contact** / custom / none

**Camera**
26. Camera shake? none / **trauma by weight (Medium 0.3)** / custom
27. Camera move? **none** / push-in on anticipation / pull-back on contact / fixed showcase

**Constraints**
28. Key rate? **30 fps keys, played at 60** / 60 fps keys / code-driven
29. Rig limits? **rigid parts, joints only** / scale allowed / decal swaps allowed
30. Reduce-effects fallback? **yes: no full-screen flash, shake at a quarter** / no
31. Limits from the model (clean jaw gape, wing fold range, clip-checked poses)? **read from rig data, else ask**
32. Locomotion only: speed (studs a second) and stride (studs)? **no default: must be asked**

**Walks and the alive layer add these** (the numbers behind each default are in `walk.md` and
`alive.md`). Ask them in the same rounds; each answer is a row value, not a clip.

33. Walk, step timing? **real-world pace: about 2 steps a second for a small creature, slower for big
    ones** / snappy (Roblox gravity, about 5 steps a second)
34. Walk, body plan and gait? **from the rig: waddle (two rigid legs), knee walk, rock-and-pivot (pads),
    quadruped walk at duty 0.75, six-leg wave or tripod, drift (no legs)**
35. Walk, turns? **in place (bipeds; quadrupeds only with a hip yaw joint)** / arcs only / hop-turn
    (small, light)
36. Walk, stride: **from the clean hip range in `ranges.md`** / a longer one, which needs a rig change
37. Alive layer, how lively? **calm: one break every 6-10 s** / busy: every 3-5 s
38. Alive layer, looking? **head tilts, nods and body turns with the joints there are** / add head yaw
    joints first
39. Alive layer, first reactions? **a startle when something lands near, a happy hop when collected or
    fed** / custom
40. Alive layer, sleep? **standing, after a long idle, with a `SleepStart` marker for a Zzz** / none
41. Alive layer, feel by rarity? **common quick and bouncy, the rarest slow and heavy** / all the same

**A creature that must play a game's full motion set adds these** (the rules behind each are in
the game profile, `game-motion.md`, an example). Ask them in the first round for any such creature;
its design sheet and `rig.json` usually answer them. In the JSON they are the `game` block, and once the
block is there `motion_brief.py check` refuses the brief (exit 2) until Q42-44 and every must-show
answer are filled.

42. Anatomy? biped / quadruped / floating / winged / blob / serpentine / titan / multi-legged; **from
    the rig and the design sheet** (a winged floater names both). Then each must-show item of each
    anatomy gets an answer in `game.shows` ("footfalls": "FootDown per foot, the body dips 0.1"), or
    `n/a: why` when this state cannot show it ("gait": "n/a: the idle stands"). A bare `n/a` is not an
    answer.
43. Which state of the motion set? (the example profile) idle / locomotion / turning / start and stop /
    spawn arrival / reveal / carried / recover / return home / personality; **no default: must be asked**
    unless the prompt names it. One brief per state; `motion_brief.py set DIR` lists the missing ones.
44. Rarity? common / uncommon / rare / epic / legendary, **from the design sheet**. It sets the sound
    (Common and Uncommon may share a family, Rare and up unique), whether a signature idle and reveal
    are owed (Epic and up), and the spawn sequence's length for the arrival and the reveal. For Epic
    and up, the signature idle and the signature reveal are briefs with `"signature": true`.

A brief for a loop or a layer stack has no strike to time: the checker's beat table describes the
stack's reactions at the brief's weight, and the loops' periods and the breaks' timing live in the
rows. Write those in the brief yourself.

## How to ask

- 4-6 questions a round, multiple choice, defaults shown; at most 3 rounds.
- "I don't know" takes the default; the brief says so and marks the field "default".
- One shortcut question can fill 20 answers: "Use all defaults for a Medium enemy attack?"
- Skip what the prompt answers ("heavy overhead slam" answers Q5 and Q10).
- Never skipped: Q5 weight, Q2 who triggers it, Q22 effects (even if none), Q32 for walks, flight
  mode for flaps.
- For someone new to animation, ask in plain words: "Should it wind up first?", not "Anticipation
  length?". Say what is missing and offer the defaults; do not lecture.
- Then write the one-page brief, run `motion_brief.py check`, show it and wait for an explicit yes.

First round for the common vague prompts: "make a sword slash" (all eight missing) Q2, Q5, Q6,
Q10, Q22; "make this walk" Q5, Q32, Q16, Q20; "make the dragon idle" Q7, Q20, Q16, Q18; "make the
dragon roar" Q1, Q9, Q22, Q26; "make it flap" flight mode (hover, cruise, take-off), Q5, Q16, Q22.

## The brief, one page

Anything taken from a default is marked "(default)".

```
MOTION BRIEF: <name>                      version <n>, <date>
Subject: <model>, <longest dimension> studs, rig: <rigid parts | scale ok | decal swaps>
Reference: <footage or breakdown used, with the beat times read from it | none found>
Purpose: <gameplay | idle | locomotion | cutscene | showcase>   Triggered by: <player | enemy | ambient>
Seen from: <camera, distance>             Must be reactable: <yes | no>
Weight class: <Light | Medium | Heavy | Colossal>   Agility step: <1-5>   Mood: <...>
Playback: <one-shot to idle | loop | hold>   Keys at <30 | 60> fps   Runs over: <breath+blink | idle stack | nothing>
Game creature: anatomy <...>   state <one of the profile's>   rarity <...>   sound <shared family | unique>   signature <yes | no>
ANATOMY MUST-SHOW     <every item of the body plan (game-motion.md section 2) with how this brief shows it, or n/a: why>
SIZE TIERS            <what scales with size, what with its square root; the largest tier checked>
QUALITY AND AVOID     <the checker writes the 8 + 8 lines (check 47); the report fills them>

BEATS                 seconds   f@30   f@60   curve          what happens
1 anticipation        ...       ...    ...    Quad Out       <kind, depth as % of travel, hold>
2 action              ...       ...    ...    Quad In        <path, peak deg/s>
  contact / hit-stop  ...       ...    ...    hold           <freeze, who>
3 follow-through      ...       ...    ...    Quad Out       <overshoot %>
4 settle              ...       ...    ...    Sine InOut     <time to rest, cancellable from frame N>
TOTAL                 ...       ...    ...
(for a cycle, replace with: period, phases in % of cycle, loop point)

PRIMARY JOINTS        rest    anticipation   contact   overshoot   notes
<joint>               deg     deg            deg       deg         <axis, safe range>

SECONDARY (chains and face)
<chain>               delay f@30/joint   gain/joint   spring (Hz, zeta)   notes
<face part>           what it does on which beat

LAYERS UNDERNEATH     <breath period, blink rule, anything paused during the move>
PRIORITY TABLE        <clip or code layer: priority, joints owned>
SYMMETRY              <which side leads, offset in frames>   ALLOWED BREAKS: <frames>
MARKERS               AnticipationStart @..., ActionStart @..., Contact @..., FollowEnd @..., LoopPoint @...
EFFECTS AND SOUND     marker + offset   attachment   kind   size   duration   colour   off under reduce-effects?
CAMERA                trauma <0-1>, decay </s>, move <none | push | pull>
FLASH BUDGET          <full-screen flashes in the busiest second, max 2>
CHECKS TO PASS        <from the lint: action shortest, no slide, arcs, no twins, loop seam, jaw limits, flash budget>
OPEN QUESTIONS        <anything still default or unknown>
APPROVED BY           <name, date>   (nothing is built before this line is filled)
```

Rules a script can enforce: every beat at least 2 frames (0.067 s; a Light action at least 1.5),
hit-stop at least 1 frame at the playback rate; the action the shortest moving beat, at most half
the anticipation (for Light, at most the anticipation); a
reactable move's anticipation at least 0.25 s plus the answer's start-up; overshoot 0-20%; secondary delay 1-4 frames a joint; a loop's first and last key equal in value and
slope, its period a whole number of frames; `Contact` on every move with a hit, `LoopPoint` on
every loop, one `FootDown_*` per footfall; every effect row names a marker; at most 2 full-screen
flashes in any second. One page is about 35-50 lines (5 beat rows, up to 8 primary joints, 5
secondary rows, 6 effect rows); a longer brief is two moves, so split it. The brief does not hold
the per-frame pose spec (that is the build output), mesh or texture changes, or gameplay numbers
such as damage.

## Five vague prompts turned into briefs (two game creatures follow)

Frames at 30 fps; double them for 60. Beat lines read: beat, seconds / frames, curve: what happens.

**1. "Make a sword slash".** Asked: Q2 enemy, Q5 Medium, Q6 3, Q4 yes (the dodge starts in 4
frames), Q22 default set with a plain trail.
- Anticipation 0.40 s / 12, Quad Out, last 3 frames a drifting hold: torso coils 30 deg away,
  blade behind the shoulder, head already on the target (leads by 2 frames); 12 = 8 reaction + 4
  dodge start-up.
- Action 0.10 / 3, Quad In: 130 deg sweep, average 1,300 deg/s.
- Hit-stop 0.067 / 2, hold: both freeze; the victim shakes 2%.
- Follow-through 0.17 / 5, Quad Out: overshoot 10% (13 deg past contact), torso twist +8.
- Settle 0.27 / 8, Sine InOut: back to guard; cancellable from frame 26. Total 1.00 / 30.
- Off hand lags 2 frames; cloth or hair 2 frames a joint, gain 1.2. Markers `ActionStart` 12,
  `Contact` 15, `FollowEnd` 22. Trail on blade root and tip frames 12-17, lifetime 0.18 s;
  whoosh at 12; silhouette flash, burst and hit sound at `Contact`; trauma 0.3; 0 full-screen
  flashes.

**2. "Make this walk" (the example dragon).** Asked: Q5 Colossal, Q32 5 studs a second with an
8-stud stride, Q16 neck, tail, folded wings, Q20 blink only.
- Period 1.6 s / 48, loop point 48; duty 0.75 (each foot down 36 frames, up 12); footfalls LH 0,
  LF 12, RH 24, RF 36; stance sweep 6 studs at a constant 5 studs a second against the body.
- Swing lifts 8% of leg length, Quad Out up, Quad In down. Hips +3% of leg length
  at frames 18 and 42, shoulders at 6 and 30; hips yaw 6 deg, shoulders 5, opposite, a quarter
  cycle apart; head nods 3 deg, lowest at 14 and 38; tail root 5 deg against the hips, 3 frames a
  link, gain 1.2; folded wings bounce 2 deg, 3 frames after the shoulders.
- Markers `FootDown_LH` 0, `FootDown_LF` 12, `FootDown_RH` 24, `FootDown_RF` 36, `LoopPoint` 48.
  Dust puff and thud on each `FootDown`; trauma 0.1 within 30 studs. Check: no planted foot moves
  over 2% of leg length.

**3. "Make the dragon idle".** Asked: Q7 calm, Q20 full stack, breaks (wing shuffle, look-around),
Q18 blink with brows. The `timing.md` idle table, with periods made prime at 60 fps: breath 4.28 s
(257 frames; chest 2.5%, wing roots and jaw +1.5 deg), neck drift 6.12 s (367; root 3 deg, head
cancels half), tail sway 3.02 s (181; root 5 deg, gain 1.2, 3 frames a link), head noise 1 deg
under 0.5 Hz. Blink close 3, shut 2, open 5 frames, brows 4 deg back 2 frames late, every 2-6 s,
15% doubles. Breaks, one at a time: weight shift every 8-12 s (hips 4% of width over 7 frames,
foot lifts 8% for 5); look-around every 8-15 s (yaw 30 deg over 14 frames, hold 20, return 16,
blink on the first 2); wing shuffle every 12-20 s (roots 12 deg, folds 20, 24 frames). No effects
(optional nostril puff every third out-breath).

**4. "Make the dragon roar".** Asked: Q1 boss intro and in-fight taunt, Q9 about 2.4 s, Q22 breath
cone and shockwave ring, Q26 trauma and push-in.
- Anticipation 0.40 / 12, Sine InOut with a 3-frame drifting hold: jaw clenches to 0, head coils
  back and down 12 deg, chest fills 4%, brows down.
- Action 0.13 / 4, Quad In: head thrusts forward and up, jaw to 44 deg; wings start opening 3
  frames later. Overshoot return 0.10 / 3, Quad Out: jaw to 40, head back 20% of the thrust.
- Sustain 1.00 / 30, noise: jaw flutter 2 deg at 7 Hz, head shake 1 deg, chest empties, tail lashes.
- Close 0.40 / 12, Sine InOut: jaw to 3 deg, head 2 frames after. Settle 0.33 / 10: one blink,
  breath resumes. Total 2.37 / 71.
- Markers `AnticipationStart` 0, `ActionStart` 12, `JawOpenMax` 16, `FollowEnd` 49. Throat glow
  ramps over frames 0-12; gather particles 3-10; at `JawOpenMax` a breath cone from the jaw
  attachment for 1.0 s, one ground ring, roar sound; push-in 5% over the anticipation,
  trauma 0.3 topped up through the sustain. Flashes: 0 in a fight, 1 two-tone frame on the boss
  intro only.

**5. "Make it flap" (the example dragon, hovering).** Asked: hover, Q5 Colossal, Q16 neck, tail,
hanging legs, Q22 dust only near the ground. The `timing.md` flap cycle at hover values for a
20-stud span: period 0.9 s / 27 frames (1.1 Hz), loop point 27; root +55 deg at 0, -35 at 14,
hang 25-27; sweep forward 15 at 11; twist up 30 at 20; elbow 40 at 19, wrist 60 at 21, straight by
26; tip 2 frames behind the wrist, gain 1.15; body rises 10% (lowest frame 1, highest 16), nose up
4 deg at 9 on a 35 deg nose-up hold; neck 2 frames a link, gain 0.8; tail root 6 deg, lowest at 18;
legs swing 5 deg, spring 3 Hz. Markers `WingDown` 7, `LoopPoint` 27; whoosh at `WingDown`, a dust
ring when within one body height of the ground. Checks: mid-upstroke span 60-80% of
mid-downstroke, the tip path encloses area, at least 8 frames a cycle.

## Two game creatures: the motion set in short

The example game profile (`game-motion.md`) asks every creature for ten states. These two invented
creatures show how the states, the anatomy entries and the rig meet. Each state is still its own
one-page brief with its own yes; the lines below are the starting values for those briefs, not
approved briefs. Numbers marked [measured] were measured on the built model the first example is
based on; the rest are starting values.

**6. Bumblehoof (Common, quadruped; lazy and sleepy; short, heavy waddling steps; its personality move
is a sneeze that blows a small puff and briefly costs it its balance).** Rig: 12 Motor6Ds on an
anchored Root: Head (pitch, + nose down), Tail (yaw), Hip1/2.L/R (pitch, + leg back), Hoof1/2.L/R
(pitch, levelled = minus the hip), Cheek.L/R (no hinge: a uniform scale 1.0-1.28 in code). No knees,
no hip yaw, no lids (eyes painted: no blink). 6.75 × 6.00 × 8.25 studs; clean ranges in its
`ranges.md`.
- ANATOMY quadruped: footfalls LH, LF, RH, RF at duty 0.75; weight moves by a body roll toward the
  planted pair inside the planted-feet budget (`walk.md`: half track 1.375 gives roll at most 3.3 deg,
  half fore-aft spacing 1.5625 gives pitch at most 2.9 deg); the head nods 3-4 deg against each front
  footfall; the tail lags the hips. A rigid shank barely bobs (swing lift 0.055 [measured]): the
  weight must come from the roll and from head and tail kicked on each `FootDown` (kicks: not in the
  kit yet).
- Weight Heavy for the steps (its design asks for heavy steps), the Common row for reactions;
  agility 4; mood sleepy.
- Locomotion: the walk probe's gait, 1.2 s a cycle at 0.97 studs a second, stance hips -14 to 14,
  swing to -18 [measured: 73 frames, slide 0, sink 0, worst visible contact 0]. The kit's rigid-shank
  type is two-legged only: a four-leg rigid row is a kit change (open).
- Turning: pitch-only hips cannot turn on the spot. Wide arcs with the lever rule's radius, or the
  rig change to ask for: a yaw bone at each hip, ±15-20 deg (`walk.md`, Turning).
- Start and stop: start with the head dipping 4 deg and a 2 deg back-lean (inside the budget), rear
  foot first; stop by finishing the lifted feet, a 2.9 deg forward pitch overshoot, a 0.4 s settle
  and one slow breath.
- Idle: breath 4.3 s scaled by the square root of size, cheeks riding it 1.00-1.04 (the tight clean
  range); the tail sway at **±20-25 deg with a short overshoot**, not a ±3 starting idle (a reviewer
  could not see ±10 even full size); head drift inside -4 to 1 (tight) or ±10 (the plan range, seams
  show close up); sleep standing early, breaks every 8-10 s.
- Personality (the sneeze), standing only: inhale 0.5 s (cheeks to 1.20, head -6 nose up), sneeze 0.1 s
  (head +6, cheeks snap to 1.00, marker `Sneeze` fires a small puff at a muzzle effects socket), then
  the balance loss: the body rolls 6 deg about the sole edges of one side (a roll about the edge, not
  the slip budget), so the other side's hooves lift about 0.29 studs (track 2.75 × sin 6 deg); the
  lifted front leg paws forward (hip -10) for 0.4 s, and springs at damping 0.6 settle it in 0.8 s.
  Sound: the Common shared family, a squeak-sneeze.
- Spawn arrival: drops out of whatever delivers it and lands on all four at once: root dips 0.15
  studs, front hips -8 and rear +8 for 3 frames (a splay), a dust puff at `Land`.
- Reveal: a 1.9 s starting reveal (head to +8, cheeks 1.28) is longer than the Common spawn sequence's
  about 1.5 s in total. Cut its hold (0.6-1.4 s) to 0.3 s, or start it under the delivery's last
  0.4 s. Never during a walk (head +8 with cheeks over 1.00 meets the front leg, `ranges.md`).
- Carried: held level, legs paddle out of phase at ±18 deg about 1.2 Hz (no floor: only seams count),
  tail lashes ±25, head pitched to look down, cheeks 1.12 (worried).
- Recover: falls with the legs splayed, lands with a root dip and a 3 deg roll wobble, head wobbles
  ±6 for 1 s (dazed), one tail shake, then the return.
- Return home: the same gait with the step rate at most 1.3 × (period down to about 0.95 s), head
  forward 4 deg.
- Checks to pass: contacts-only clip check (the seams are a known rig property: 215 visible seam pokes
  at the plan range [measured]); the leg-to-hoof wedge gap (up to 0.09 studs at ±18) unseen at phone
  size; tail amplitude at phone size; it shares no gait row or period set with any other Common
  walker in the game.

**7. Driftwing (Rare, winged and floating; curious and elegant; glides, banks, gentle wing motion;
aerial rolls; unique sound).** Rig (every limit is a trial limit, nothing measured): Wing.L/R (axis Z,
trial -9 to 16), WingTip.L/R (children, ±10), Tail1-4 (yaw chain, ±12 a link), and the Root's
`bankAndRoll` pivot (0, 1.1, 0.9) about +Z, applied to the anchored root in code. No head or jaw joint
(the face turns with the body). A `Trail` socket on Tail4. 12.5 wide × 3.0 tall × 13.4 long.
- ANATOMY winged and floating: hover bob on one sine (0.2 studs, about 3.6 s); the root rolls into
  every turn (roll from the yaw rate, capped at 28 deg, the plan's bank pose) with the outer wing
  higher; pitch 5 deg nose-down when speeding up, nose-up when braking; flap to glide blends over at
  least 0.3 s; the tail is a travelling S, 3 frames a link, at damping 0.6.
- Weight Medium, agility 3, the Rare row (time scale 1.25, overshoot 6%).
- Locomotion: glide 3-5 s, then 2-3 flaps. Flap rate for a 12.5-stud span in cruise about 1.2 Hz
  (`motion_brief.py`): wing root +16 to -9, the tip 2 frames behind, gain 1.15; the body rises against
  each downbeat. Gentle means few flaps, not small ones: a ±4 deg starting idle will not read at phone
  size; check the trial range (+16/-9) reads, and ask for a rig change with more range if it does not.
- Turning: banked arcs; there are no feet, so any radius is clean. Start and stop: one strong flap to
  start; a flare (wings to +16, nose up 8 deg) to stop.
- Personality (the aerial roll): anticipation 0.3 s (root dips 0.3 studs, wings to +16), the roll
  0.5 s (360 deg about the `bankAndRoll` pivot; linear allowed for a spin), wings tucked toward -9
  during it, overshoot 8 deg back and a 0.4 s settle; the tail follows a link at a time. Markers
  `RollStart` (a trail on the `Trail` socket, its own call) and `RollEnd` (trail stops).
- Spawn arrival: glides out of whatever delivers it with the wings folded to -9, unfolds to +16 over
  0.4 s, settles into the hover. Reveal: a 1.8 s reveal (wings +16, tips +10) fits the Rare spawn
  sequence of about 2 s; add a quarter roll to show the underside.
- Carried: held flat, wings flutter ±6 deg at 3 Hz (a distress beat, above the idle rate on purpose),
  the tail lashes at full chain range. Recover: tumbles (a half roll), wings flare to +16 to catch the
  air, settles into the hover. Return home: cruise with steady flaps.
- Checks to pass: no floor contact, so check the hover height holds (no drift into the ground); the
  flap's tip path encloses area (check 19); jitter (16) in the bob; nothing in its motion borrowed from
  any other floater in the game.
- Open: no head joint, so curiosity shows only through body pitch and yaw; the rig change to offer
  is a small head nod joint. A measured `ranges.md` replaces every limit above.
