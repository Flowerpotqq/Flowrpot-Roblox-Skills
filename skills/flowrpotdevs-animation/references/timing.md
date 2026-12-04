# Timing tables

> Labels: [measured] by someone on a rig or footage; [cited] stated by a named source;
> [computed] arithmetic from a formula; [estimate] reasoned starting value, not yet watched on a
> rig or a phone. Everything is [estimate] unless labelled. Frames at 30 fps, 60 fps in brackets;
> seconds are the truth. Change a number only through `lessons.md`.

## Beats and weight

| Weight | Example | Total | Anticipation | Action to contact | Hit-stop | Follow-through | Settle |
|---|---|---|---|---|---|---|---|
| Light | jab, peck, tail flick | 0.33-0.50 s | 2-3 (4-6) | 1-2 (2-4) | 0-1 (0-2) | 3-4 (6-8) | 4-5 (8-10) |
| Medium | sword slash, bite | 0.60-0.83 s | 4-6 (8-12) | 2-3 (4-6) | 2 (4) | 4-6 (8-12) | 6-8 (12-16) |
| Heavy | hammer slam, roar thrust | 1.0-1.5 s | 9-14 (18-28) | 3-4 (6-8) | 3-4 (6-8) | 6-9 (12-18) | 10-14 (20-28) |
| Colossal | boss stomp, tail sweep | 1.8-2.7 s | 18-30 (36-60) | 4-6 (8-12) | 4-6 (8-12) | 10-15 (20-30) | 18-24 (36-48) |

As weight rises [computed], anticipation grows from 20% to 36% of the clip, the action shrinks
from 12% to 7%, and follow-through plus settle stays near half.

- Action is the shortest moving beat: action frames <= anticipation frames / 2. **Light** moves:
  action <= anticipation (the Light anticipation is itself only 2-3 frames).
- Smallest visible beat: 2 frames (0.067 s). **The one exception is a Light action: 1.5 frames
  (0.05 s, 3 at 60)**, as in a small creature's hop launch out of a 0.10 s crouch (built and rendered
  on a stand-in, no pop flagged; not yet watched on a phone). Lesson 2026-11-29.
- Enemy anticipation a player must react to: at least 0.25 s plus the answer's start-up (8 frames,
  15 at 60, plus) [cited, GDKeys]. Player-triggered: 0-3 frames (about one in Hollow Knight)
  [cited].
- Overshoot past contact: 6-10 deg of twist on R15 [measured]; 5-15% of the swing on
  a creature.
- Anticipation depth: 15-30% of the action's travel, the wrong way (a reveal hop squashes
  to 0.72 before stretching to 1.30).
- Others' defaults [cited]: scenario-labs/skills holds 6, snaps 2-3, settles 1-2, reacts 6, darts
  eyes 1-2, brows 3-10, smears 1 frame; dylantarre/animation-principles: hit-stop 2-5 at 60 fps,
  heavy attack startup 12-20, recovery 16-24.

## Agility

| Step | Reads as | Anticipation | Action | Peak speed, 90 deg swing | Overshoot | Spring (Hz, zeta) | Settle |
|---|---|---|---|---|---|---|---|
| 1 | twitchy, insect | 0.03-0.07 s (1-2 f) | 1 f | over 2,000 deg/s | 3-5% | 6, 0.7 | 0.15 s |
| 2 | agile, cat | 0.07-0.13 s (2-4) | 2 f | 1,200-1,500 | 5-10% | 4, 0.7 | 0.23 s |
| 3 | athletic, default | 0.13-0.20 s (4-6) | 2-3 f | 900-1,300 | 8-12% | 4, 0.5 | 0.32 s |
| 4 | heavy, bear | 0.30-0.47 s (9-14) | 3-4 f | 600-900 | 10-16% | 3, 0.5 | 0.42 s |
| 5 | colossal, dragon | 0.60-1.00 s (18-30) | 4-6 f | 400-700 | 12-20% of a larger, slow travel | 2, 0.5 | 0.64 s |

Two dials: fast action + short wind-up = agile (cat swipe); fast + long = powerful (dragon bite);
slow + short = floaty (ghost); slow + long = sluggish (golem turn).

Conversions [computed]: frames = seconds x fps, rounded, minimum 2 for a visible beat; average
speed deg/s = degrees x fps / frames (90 deg in 3 frames = 900; an ease-in peaks 1.5-2 x
higher at the end); zeta = -ln(os) / sqrt(pi^2 + ln(os)^2) with overshoot os as a fraction;
natural frequency f = 4 / (zeta x 2 pi x settle).

## Player moves and enemy moves

The 100 ms first response, the 0.25 s reaction and the Hollow Knight values are [cited].

| | Player-triggered | Enemy, dodgeable | Enemy undodgeable, or showpiece |
|---|---|---|---|
| First visible change | frame 0-1, under 0.1 s | not needed | not needed |
| Anticipation, Light | 0-2 (0-4) | 8 + answer start-up, typically 10-12 (20-24) | 2-3 (4-6) |
| Anticipation, Medium | 1-3 (2-6) | 12-15 (24-30) | 4-6 (8-12) |
| Anticipation, Heavy | 4-8 (8-16), a pose pop on frame 1 | 15-24 (30-48) | 9-14 (18-28) |
| Anticipation, Colossal | 9-15 (18-30), a charged move | 20-36 (40-72) | 18-30 (36-60) |
| Weight shows in | follow-through, hit-stop, shake | anticipation, follow-through | both |
| Recovery | cancellable from a marked frame, often 40-60% through | long, the player's opening: 10-30 (20-60) | weight table |
| Effects on frame 0 | whoosh and trail at once | ground tell or glow | glow, or by brief |

Dodgeable anticipation = reaction 0.25 s + the answer's start-up (frames before the block or dodge
takes effect) + a buffer (0 hard, 4-10 frames easier). A block effective after 10 frames needs
at least 18 frames [cited]. Children on touch screens react more slowly: add the 4-10 frame
buffer to anything dodgeable (no source for its size).

Cancel windows for the brief: `CancelFrom` (first frame movement or another attack may interrupt;
default the end of the follow-through), `ComboWindow` (contact to `CancelFrom` + 4), `Committed`
(no cancel; default off). The settle after `CancelFrom` plays only if the player does nothing.

## Easing per beat

Share of the distance covered at 25 / 50 / 75% of the time [computed; Back Out uses the
standard 1.70158, Roblox's exact constant unconfirmed]: Linear 25 / 50 / 75 (dead stop at the
end); Quad In 6 / 25 / 56 (ends at 2 x average speed); Cubic In 2 / 13 / 42 (3 x); Quint In 0.1 /
3 / 24 (5 x); Quad Out 44 / 75 / 94; Cubic Out 58 / 88 / 98; Sine InOut 15 / 50 / 85; Back Out 82
/ 109 / 106 (passes the target by about 10%).

| Beat | Spacing | Curve (Roblox name) |
|---|---|---|
| Anticipation | leave rest gently, slow into the wound-up pose | Quad Out or Sine Out; Sine InOut for a heavy mover |
| Anticipation hold | not freeze | 2-5% drift on Linear |
| Action to contact | accelerate, arrive at top speed; never ease out before contact | Quad In (medium), Quart or Quint In (heavy snap), or 1-2 frames Linear |
| Follow-through | carry contact speed past the target and lose it | Quad Out or Cubic Out |
| Overshoot and return in one key | pass and come back | Back Out, or a spring for a second smaller bounce |
| Settle | return with no second pop | Sine InOut, at most 0.35 s below Heavy |
| Cycles | no corners at the ends | Sine InOut per half, or a sine (the flap downstroke is the exception) |
| Constant spins | constant speed | Linear, the one place it is right |
| Camera and UI follow | critical lag, no overshoot | `TweenService:SmoothDamp` |

A Medium slash, sword tip angle by frame: 0 rest 0; 2 -22 (anticipation, Quad Out); 5 -30 (wound
up); 6 -28 (drifting hold); 7 +35 (action, Quad In); 8 +100 (contact); 10 +112 (overshoot, Quad
Out); 13 +104 (return); 20 +100, then recover (settle, Sine InOut).

## Holds and symmetry

A drift under about one phone pixel is the same as no drift.

| Hold | Length | Drift | Curve |
|---|---|---|---|
| Anticipation, light move | 0-2 (0-4) | 2-3% further into the wind-up | Linear |
| Anticipation, heavy move | 3-6 (6-12) | 3-5% further, plus 0.5-1 deg tremble if charged | Linear; tremble noise 8-12 Hz |
| Contact hold after a strike | 4-8 (8-16), on top of hit-stop | settle from overshoot toward contact, 5-10% of the swing | Sine InOut |
| Reaction or "look" | 8-15 (16-30) | breath continues; head drifts 1-2 deg | Sine InOut |
| Any idle rest | never still for over 10 frames (0.33 s) | breath scale 2-3% | sine |

| Pair | Offset | Amplitude difference | Notes |
|---|---|---|---|
| Arms in a two-handed swing | 1-2 (2-4), dominant hand leads | 5-10% | the head leads both |
| Feet landing from a jump | 1-2 (2-4) | none | |
| Ears, antennae, brow blocks in an idle | 2-3 (4-6) | 10-20% | cheapest "alive" trick on a blocky face |
| Wings in level flight or hover | 0 | 3-5%; fold timing 0-1 frame | real wings beat together |
| Wings in a banked turn | 0 | outer stroke 10-20% larger | reads as steering |
| Eyelids in a blink | 0 | none | a lag reads as a wink or damage |
| Head against chest in a turn | head leads 2-4 (4-8) | head 60-70% of the turn | eyes lead the head by 2-3 more |

Twin test: mirror the right curve and subtract; under 2% of its range at 0 frames of best
lag is a twin. Flag it unless the pair is wings in level flight or eyelids. Quadruped legs follow
the gait, not taste.

## Chains: lag and gain

> **1.0, measured:** when a chain is stepped as springs in code (each link springing to its parent's
> world angle), use **damping 0.6 for every link**, whatever the class below: at 2 Hz and 0.4 a 4-link
> tail's tip overshot 73%; at 0.6, 20%, settling in 1.0 s (`alive.md`, Springs). The zeta column is for
> one spring on its own.

| Chain | Delay a joint | Gain a joint | Total lag | One-shot spring (Hz, zeta) |
|---|---|---|---|---|
| Stiff, heavy (neck toward head) | 1-2 (2-4) | 0.7-0.85 (shrinks) | up to 6 frames over 4 joints | 3, 0.7 |
| Wing: root, elbow, wrist, finger | 1-2 (2-4) | 1.10-1.20 | 10-20% of the cycle | 4, 0.6 |
| Tail, thick root | 2-3 (4-6) | 1.15-1.30 | up to half a cycle at the tip | 3 at root to 2 at tip, 0.4-0.5 |
| Floppy (antenna, ribbon, ear) | 2-4 (4-8) | 1.20-1.40 | may pass half a cycle (an S) | 2, 0.3 |

Formulas [computed]: phase per joint = 360 x delay / period (2 frames in a 1.0 s cycle = 24 deg,
6.7%). Cycle: angle_i(t) = gain_i x A x sin(2 pi t / T - i x phase), an exact loop with no
state. Cheap one-shot: angle_i(t) = gain_i x angle_root(t - i x delay). Physical one-shot, when
gameplay drives the root: each frame accel = -w^2 (x - target) - 2 zeta w v, w = 2 pi f, target =
the parent's motion.

Checks: each joint peaks after its parent; total lag on a wing at most 90 deg of phase (25%
of the cycle), on a tail 180-360 deg allowed; tip amplitude at most 2.5 x the root on a tail,
1.6 x on a wing; no delay under 1 frame at the playback rate (0.02 s is 0.6 frames at 30 and
vanishes); the last joint settles 0.3-0.7 s after the root stops, by weight.

## Flap rate by size

Pennycuick's formula with rough inputs gives a pigeon 6.6 Hz, an eagle 3.0, a swan 3.3 [computed
from estimated masses]. The game rule pins the length^-1/2 law for style: f = 3.5 Hz x sqrt(2 /
span in studs) (a real 0.56 m bird beats near 7 Hz, too fast to draw). Span in studs: rate, period,
frames a cycle at 30 (60):

2 (small pet): 3.5 Hz, 0.29 s, 9 (17) · 4 (pet): 2.5 Hz, 0.40 s, 12 (24) · 8 (mount): 1.75 Hz,
0.57 s, 17 (34) · 12 (large mount): 1.4 Hz, 0.70 s, 21 (42) · 20 (15-stud dragon): 1.1 Hz, 0.90 s,
27 (54) · 30 (boss): 0.9 Hz, 1.11 s, 33 (66) · 40 (world boss): 0.8 Hz, 1.28 s, 38 (77).

At least 8 frames a cycle show push, bottom, fold and top, so the fastest full flap at 30 fps is
3.75 Hz; faster drops the fold for two or three poses and a blur or ghost wing. Below about 0.6 Hz
a flap reads as drifting: add glides.

| Mode | Rate | Stroke | Body tilt | Body rise | Extras |
|---|---|---|---|---|---|
| Cruise | x 0.85 | +35 / -25 deg | level, 0-10 deg | 5% of body height | 3-5 beats, then a 1-2 s glide, wings 5-10 deg up |
| Hover | x 1.0-1.15 | +55 / -35 | nose up 30-45 deg | 10% | fore-aft sweep: the tip draws a figure-eight; legs hang |
| Take-off | x 1.3 for three beats | +70 / -45, first downstroke 1.3 x | nose up 45-60 deg | 18%, gaining height each beat | 0.3-0.5 s crouch first; dust at the first downstroke |
| Landing flare | x 1.3 for two or three beats | large, pitched back 40 deg | nose up 40 deg | 10% | legs reach forward; squash on touchdown |

## The flap cycle

Phase in percent of the cycle (0 = wings at the top, about to push down); angles from the wing
held level; H / C / T = hover, cruise, take-off.

| Part | Motion | Amplitude H / C / T | Phase of the extreme | Easing |
|---|---|---|---|---|
| Wing root, flap | up, then down | up +55 / +35 / +70; down -35 / -25 / -45 | top 0, bottom 52 | down Quad In to mid-stroke then Sine Out; up Sine InOut |
| Wing root, hang | hold near the top while the wing re-opens | drift 2-3 deg | 92-100 | Linear |
| Wing root, sweep | forward going down, back going up | +15 / +8 / +20; -10 / -5 / -10 | forward 40, back 85 | Sine InOut |
| Wing root, twist | leading edge down pushing, up recovering | down 12; up 30 / 20 / 40 | down 25, up 75 | Sine InOut |
| Elbow (inner fold) | straight pushing, folded rising | 40 / 30 / 55 | straight 0-50, most folded 72, straight by 97 | fold Sine InOut; re-open Quad In (a snap) |
| Wrist (outer fold) | same, later and more | 60 / 45 / 75 | straight 5-55, most folded 78 | as elbow, 2 frames later |
| Finger or tip | passive drag | up 15 going down, drooped 25 going up | up 30, down 80 | 2 frames after the wrist, gain 1.15 |
| Body, height | rises with the push | 10 / 5 / 18% of body height | lowest 5, highest 58 | Sine InOut |
| Body, pitch | nose lifts with the push | 4 / 2 / 6 | nose-up 35 | Sine InOut |
| Neck, 3-4 links | cancels the body so the head stays level | head travels 25-40% of the body's | each link 2 frames later | gain 0.8 a link |
| Head | small nod leading the beat | 2-3 | nose-down 45 | Sine InOut |
| Tail, 4-5 links | counter-swings | root 6, gain 1.2 a link | root lowest 65, 3 frames a link | chain |
| Hind legs | dangle | 5 | back-most 65 | spring 3 Hz, zeta 0.5 |
| Jaw | effort breath, take-off only | opens 5 | open 30 | Sine InOut |

Checks: downstroke 50-56% of the cycle; span at mid-upstroke 60-80% of
mid-downstroke (front view); tip peak 8-20% of the cycle after the root's; body highest
5-10% after the wings' lowest; head rise under 40% of the body's; at least 8
frames a cycle; left and right in phase, amplitude within 5%.

## Idle layers

For a creature about 15 studs long; scale every period by sqrt(length / 15).

| Layer | Amplitude | Period | Frames at 60 | Curve |
|---|---|---|---|---|
| Breath (chest scale; wing roots and shoulders ride it) | chest 2-3%; shoulders 1-2 deg | 4.3 s (the formula's 6 s for 500 kg is shortened so it shows) | 257 | sine, in 45%, out 55% |
| Neck and head drift (head counters) | neck root 2-4 deg; head 1-2 | 6.1 s | 367 | sine plus noise, each link 2 frames later |
| Micro-noise (head yaw, pitch, roll) | 0.5-1.5 deg | 0.2-0.5 Hz content only | none | smooth noise (Perlin or summed sines), never white |
| Tail sway | root 4-6 deg, gain 1.2 a link | 3.0 s | 181 | sine, each link 3 frames later |
| Weight shift (hips sideways, one foot unloads) | hips 3-5% of body width; foot lifts 5-10% of leg length | every 9.8 s on average (randomise 30%), lasts 0.6-1.0 s | 587 (mean) | shift Sine InOut over 6-8 frames, then the lift |
| Blink | see blink | random 2-6 s | random | |
| Wing shuffle (break) | roots 10-15 deg, fold joints 20 | every 12-20 s, lasts 0.8 s | random | four beats, Medium |
| Look-around (break) | head yaw 25-40 deg, head leads | every 8-15 s, 1.5 s with a hold | random | Heavy head turn, blink at the start |
| Jaw | 1-2 deg with the breath; pant 5-8 deg at 2-3 Hz if hot or tired | the breath | 257 | sine |

Breathing by mass [computed from the allometric rate; the game value is an estimate because real
big-animal rates are too slow to notice]: 1 kg 1.2 s (use 1.5-2.0); 10 kg 2.2 s (2.2-2.8);
70 kg 3.6 s (3.0-3.6); 500 kg 6.0 s (4.0-4.5); 5,000 kg 10.9 s (4.5-6.0, with a visible
pause at the top).

The never-still layer in code (loops, breaks every 6 to 10 s, look-at, reactions, sleep) is in
`alive.md`; its base periods are this table's, nudged by the rule below.

Rules: cyclic periods in whole frames at 60 fps share no factor (gcd 1), and no ratio sits within 3% of 1:1, 1:2, 2:3 or 3:4; nothing idle above 1 Hz except panting and trembles; idle head
rotation under 5 deg; no stretch longer than 20 s without an idle break; a random phase per
creature, set at spawn; idle breaks queued one at a time.

## Blink and brows

| Phase | Small or quick | Default | Large, sleepy or heavy | Curve |
|---|---|---|---|---|
| Close | 1 (2), 0.03 s | 2 (4), 0.07 s | 3 (6), 0.10 s | Quad In |
| Shut | 1 (2), 0.03 s | 1-2 (2-4) | 3 (6), 0.10 s | hold |
| Open | 2 (4), 0.07 s | 4 (8), 0.13 s | 6 (12), 0.20 s | Quad Out |
| Whole | 4 (8), 0.13 s | 7-8 (14-16), 0.23-0.27 s | 12 (24), 0.40 s | open = 2 x close |

- Upper lid covers 80-90% of the eye; a modelled lower lid rises 10-20% with
  it. The brow drops 5-10% of the eye's height (or pitches 3-5 deg), starting with the
  close, lowest when shut, back 1-2 frames after the lid. Slow blinks nod the head 0.5-1 deg.
  A new look direction changes while the lid is shut.
- Interval random, uniform 2-6 s (mean 4 s) [cited range], never fixed. 10-20% are
  doubles: the second starts 4-6 frames after the first ends, in the quick column.
- Blink on the first 2 frames of a head turn over 30 deg, then reset the timer. No blink in the 0.5
  s before an attack; one in the settle. Hit or shock: eyes snap wide in 2 frames, no blink for 0.5
  s. Tired or calm: interval x 0.7, large column, half-lids at rest (30% down). Alert:
  interval x 1.5, quick column.
- An eye under about 6 phone pixels tall cannot show a lid blink: use a 2-frame decal swap.
- Eye darts: 1-2 frames, no easing; hold at least 8-12 frames; eyes lead the head by 2-3
  frames; the pupil moves 15-30% of the eye width.

## Jaw: roar and bite

Angles from shut (0). "Gape" is the model's largest clean opening: ask or measure it (many blocky
dragons clip past 40-50 deg).

| Roar (Heavy) | Jaw | Head and neck | Frames | Curve |
|---|---|---|---|---|
| Anticipation | rest 3 deg to 0, clenched; brows down | head back and down, neck coils 10-15 deg, chest fills 4% | 10-14 (20-28) | Sine InOut, then a 2-3 frame drifting hold |
| Action | to 110% of the roar gape (40 deg roar: 44) | head thrusts forward and up past its mark | 3-4 (6-8) | Quad In |
| Overshoot return | back to 100% | head back 20% of the thrust | 3 (6) | Quad Out |
| Sustain | flutter +-2 deg at 10-12 Hz; head shakes 1 deg | chest empties; wings half spread | 20-45 (0.7-1.5 s) | noise, decaying to half |
| Close | to 5 deg, then rest 3 | head returns 2 frames after the jaw | 10-15 (20-30) | Sine InOut |
| Settle | one blink; breath resumes | | 8-12 (16-24) | |

| Bite | Jaw | Head and neck | Medium | Heavy | Curve |
|---|---|---|---|---|---|
| Anticipation | opens 80-100% of gape | rears back 15-25 deg, eyes wide | 5 (10) | 10-12 (20-24); at least 8 if dodgeable | Quad Out, drifting hold |
| Action | snaps to 0 | lunges forward and down | 2 (4) | 2-3 (4-6) | Quint In or Linear |
| Contact hold | 0, clenched | hit-stop 2-4 frames; shakes 3 deg sideways if it caught something | 2 (4) | 3-4 (6-8) | hold |
| Rebound | opens 10-15% and closes | recoils 20% | 4 (8) | 6 (12) | out fast, back slow |
| Settle | to rest 3 deg | returns | 7 (14) | 12 (24) | Sine InOut |

Other jaw use: rest 2-3 deg (teeth just apart) or 0 if it looks better shut, chosen once; breath
+1-2 deg on the out-breath, lagging the chest 3-4 frames; pant 5-8 deg around 12 deg open
at 2-3 Hz (large) or 4-5 Hz (small), tongue 2 frames behind; growl 6-10 deg with +-1 deg
flutter at 12 Hz for 0.5-1 s, brows down 5 deg; snap warning (a Light move) open 20 deg in 3
frames, shut in 1; chew 10 deg at 1.5-2 Hz for 3-5 cycles, each 5% smaller, sliding
sideways 3% if the rig allows.

Checks: never under 0 (no rebound through the teeth) or over the clean gape; roar minimum before
maximum (the clench exists); bite maximum before minimum, snap at most 3 frames; flutter under fps
/ 4 (12 Hz needs 60 fps; cap at 7 Hz at 30); the head starts 1-3 frames before the jaw.

## Quadruped walk

> **1.0:** in code, drive the phase by distance and pin the planted feet (`walk.md`): 0.000 studs of
> slide against 0.89 for a time-driven cycle. This table is for authored clips and for the footfall
> order. Pitch-only hips cannot turn a quadruped in a pen (smallest clean radius about 39 studs on a
> 26-stud body); a hip yaw joint brings it to 3.9.

Footfall phases, 0 = left hind lands [cited order, duty and lag]: heavy walk duty 0.75-0.80,
LH 0, LF 0.25, RH 0.50, RF 0.75 (3 feet down, briefly 4); ordinary walk duty 0.60-0.70, same
order (3 and 2 alternating); trot duty 0.50 (0.35-0.50), LH and RF at 0, LF and RH at 0.50
(diagonal pairs); pace duty 0.50, LH and LF at 0, RH and RF at 0.50 (same side).

Heavy walk, creature about 15 studs; scale the period by sqrt(length / 15):

| Part | Motion | Amplitude | Phase | Easing |
|---|---|---|---|---|
| Period | one cycle | 1.6 s (48 frames, 96 at 60) | | |
| Foot, stance | flat, fixed in the world | sweep = 0.75 x stride | 75% of the cycle from landing | Linear relative to the body |
| Foot, swing | lift, reach, plant | lift 5-10% of leg length; heel lands 1 frame before the toe | the other 25% | lift Quad Out, plant Quad In |
| Hips / shoulders, height | up at each hind / fore mid-stance | 2-4% of leg length | 0.375, 0.875 / 0.125, 0.625 | Sine InOut |
| Hips, yaw | with the hind legs | 5-8 deg | when a hind foot lands | Sine InOut |
| Shoulders, yaw | opposite the hips, a quarter cycle later | 4-6 deg | when a fore foot lands | Sine InOut |
| Hips and shoulders, roll | drop on the side whose foot is up | 3-5 deg | mid-swing of that foot | Sine InOut |
| Head | nod once per fore step | 2-4 deg, lowest just after a fore foot lands | 0.30, 0.80 | Sine InOut, 2 frames behind the shoulders |
| Tail | sideways, opposite the hips | root 5 deg, gain 1.2, 3 frames a link | | chain |
| Folded wings | bounce | 2 deg | 2-3 frames after the shoulders | spring 3 Hz, zeta 0.5 |

The spine's side bend follows from the two yaws. Speed without sliding [computed]: speed = stride
/ period, stance = duty x period, sweep = speed x stance (stride 8, 1.6 s, duty 0.75: 5.0 studs/s,
stance 1.2 s, sweep 6.0; stride 6, 1.2 s: 5.0 studs/s, 0.9 s, 4.5; stride 10, 1.0 s, trot 0.50:
10.0 studs/s, 0.5 s, 5.0). Playback rate = actual speed / authored speed, or rebuild the stride;
flag a planted foot moving more than 2% of leg length during stance.

Stepping in place: shift the body away from the lifting foot 3-5% of body width over 6-8 frames (Sine InOut); lift 5-10% of leg length over 4-5 frames once the shift is
70% done; hang 2-3; plant in 3 (Quad In) with a 1-2% body dip settled in 6;
recentre over 8-10. One foot every 8-12 s, never the same foot twice running, never two at
once.

## Attacks, hit-stop and shake

Frame data at 60 fps (30 in brackets); startup includes the first active frame.

| Class | Startup | Active | Recovery | Total |
|---|---|---|---|---|
| Light (player jab) | 4-8 (2-4) | 2-4 (1-2) | 12-18 (6-9) | 0.3-0.5 s |
| Medium (slash, bite) | 12-18 (6-9) | 4-6 (2-3) | 20-28 (10-14) | 0.6-0.85 s |
| Heavy (slam) | 24-36 (12-18) | 6-8 (3-4) | 32-46 (16-23) | 1.0-1.5 s |
| Colossal (boss stomp) | 44-72 (22-36) | 8-12 (4-6) | 56-78 (28-39) | 1.8-2.7 s |
| Hornet dash [measured] | (15) | (10) | (10) | 1.17 s |

Hit-stop, bracketed by Smash's 0.12-0.53 s and an earlier game's 0.05-0.12 s: Light 0.03-0.05 s (2-3 frames at 60, 1-2 at 30), both freeze or skip it; Medium 0.07-0.10 s (4-6,
2-3), the victim shakes 2-3% of its size; Heavy 0.12-0.17 s (7-10, 4-5), the
camera does not freeze; finisher or boss 0.20-0.30 s (12-18, 6-9), at most once per move.
Floor: one whole frame at the playback rate. Multi-hit: each hit 40-60% of the single
value, full on the last.

Camera shake = trauma^2, trauma added at contact and lost at a decay rate per second [cited model;
class values estimate]: Light 0.15 trauma, 3.0 decay, lasts 0.05 s, roll 1 deg; Medium 0.30, 2.5,
0.12 s, 1.5 deg; Heavy 0.50, 2.0, 0.25 s, 2 deg; Finisher 0.80, 1.6, 0.50 s, 3 deg; maximum offset
at trauma 1 is 0.5 studs or 2% of screen height for every class (Bevy's example defaults:
1.0, 0.5, 2.0 s, 20 pixels, 10 deg [cited]). Squared trauma means a Light hit shows 2% of
the maximum and a Finisher 64%. Noise 15-25 Hz, biased along the hit for the first 2
frames; off or a quarter under Reduce effects; local to the player's camera, with a restore path.

Contact frame order (60 fps): 0 first active frame, sound, flash, hit-stop and trauma begin; 0 to
N freeze (both hold, victim shakes, trail stays drawn); N + 1 burst, ring, knockback, follow-through
resumes; N + 2 to N + 4 sparks and debris; then recovery, dust, shake decayed.
