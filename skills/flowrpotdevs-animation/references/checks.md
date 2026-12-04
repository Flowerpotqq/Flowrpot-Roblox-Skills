# The numeric lint

> All thresholds are starting values [estimate]; tune them on real clips through `lessons.md`.
> Frames at 30 fps unless stated.

Inputs: per-frame local joint rotations, per-frame world positions of the named tips and feet, the
brief (beats, markers, allowed breaks), and the playback speed for locomotion. Sample at 30 and 60
fps. The thresholds come from the matching section of `timing.md` unless named.

**Beats and spacing**
1. Beat order: anticipation, action, follow-through, settle present and in order, markers exist;
   every beat at least 2 frames (a Light action at least 1.5).
2. Action is shortest: frames(action) <= frames(anticipation) / 2; for a Light move, <= the anticipation.
3. Anticipation goes the wrong way: the primary joint's first move opposes the action, depth 15-30% of the travel.
4. Peak speed of the primary joint within 25% of the agility step's range.
5. Overshoot 0-20%, and within 5 points of the brief.
6. Settle (contact until the joint stays within 2% of rest) within 30% of the brief.
7. No linear segments: over 2 frames at constant velocity (variation under 5%) on a non-spin joint.
8. No ease-out into contact: speed on the frame before contact at least 80% of the action's peak.
9. Dead hold: all joints under 0.1 deg change and all tips under 0.2% of body length for over 10 frames.
10. Twins: mirrored left and right differ under 2% of range at 0 lag (except wings in level
    flight and eyelids).

**Chains and arcs** (tests in the next section)
11. Chain order: each joint peaks after its parent, 1-4 frames a joint.
12. Chain gain: tip / root amplitude at most 2.5 on a tail, 1.6 on a wing.
13. Corner at speed. 14. Straight chord. 15. Pop. 16. Jitter. 17. Loop seam.

**Flap and cycles**
18. Flap asymmetry: span at mid-upstroke / mid-downstroke 0.60-0.80.
19. Flap loop area: over 5% of stroke height x span (front view).
20. Body answers the wings: body highest 5-10% of the cycle after the wings' lowest.
21. Head steadiness: head rise / body rise under 0.4 in flight, 0.6 in a walk.
22. Frames per cycle: period x fps at least 8.
23. Layer periods: gcd of cyclic periods in frames at 60 fps is 1; no ratio within 3% of
    1:1, 1:2, 2:3, 3:4.
24. Idle rate: fastest idle layer under 1 Hz, except pant and tremble.

**Face, jaw, feet**
25. Blink asymmetry: open time / close time 1.5-2.5.
26. Blink schedule: intervals spread at least 1 s.
27. Jaw limits: never under 0, never over the clean gape.
28. Foot slide: a planted foot moves under 2% of leg length, and under 0.08 studs, during each stance;
    test it on a speed ramp (0 to full and back, with a stop), not only at a steady speed (`walk.md`).
29. Footfall order (walk): hind, same-side fore, other hind, other fore, a quarter cycle apart.
30. Speed match: stride / period within 5% of the speed the game plays it at.

**Hits, effects, screen, rig**
31. Hit-stop floor: freeze x playback fps at least 1 frame.
32. Flash budget: at most 2 full-screen flashes in any 1 s (`vfx-cues.md`).
33. Effects tied to markers: every effect row names a marker that exists.
34. Pixels: the largest on-screen travel at the brief's camera distance at least 2-3 pixels, or
    drop the motion.
35. Clipping: clip-check every sampled pose, combined poses included (not only the extremes): at most
    12 visible pokes per bone in any frame (rule 41; the clean ranges in `ranges.md` are the 2-poke
    line, `rig.md`, Ranges first). Report the worst frame. Every joint
    inside its own clean range is not enough: `ranges.md` sweeps one bone at a time, and two moving
    neighbours meet (worked example: a turn's tail kick, clean alone, put 5 to 8 pokes into a leg; ear
    springs on a head look and a startle reached 7). Fix it in the row: narrow that spring's or channel's
    range, or hold the bone, and re-run the whole clip.
36. Safe range: every joint stays inside the clean range from `ranges.md`.
37. Pops: the largest joint change in one frame at 60 fps, per joint; a step change at a take-off or a
    landing is the usual cause (`walk.md`, Airborne feet). Flag over 10 deg a frame and explain it.
38. Markers: every marker the brief names fires, including ones raised by a game event between frames.
39. Readable: a move that passes every check can still be too small to see; the pixels check (34) on the
    smallest reaction, and a stills review with a kid's eye (`alive.md`, the last section).
40. Honest preview: a preview or showcase render shows only what the kit makes from the row. No motion
    added in the render script (a lean, a look, an extra hop): if the kit cannot make a beat, the clip
    goes without it and the gap is listed. Camera, light and framing are free.

**Severity.** Fails block the hand-off: 1, 2, 22, 27, 28, 31, 32, 33, 35, 36, 38 (44 to 47 at the end of this file have their own line). Flags need a fix or
a one-line reason: the rest. **Report** one row per finding: check (number, name); result (pass,
flag, fail); where (joint or tip, frames at 30 and 60 fps); measured (number, unit); threshold;
what the brief says (the field, or "allowed break").

## Arcs

Sample the tip's world position p_i each frame (wrap a cycle). v_i = p_(i+1) - p_i, s_i = |v_i|,
s_max the largest step, turn_i the angle between v_(i-1) and v_i. Measure in render pixels, not
normalised 0..1 coordinates, which squeeze one axis and invent sharp turns at apexes [measured by
scenario-labs/skills].

| Fault | Test | Why |
|---|---|---|
| Corner at speed | turn_i over 35 deg while s_(i-1) and s_i are over 25% of s_max | a slow reversal at an extreme is fine; a sharp turn while fast is a broken arc |
| Straight chord | the path between two extremes within 2% of its length from the line while the joint turned over 20 deg | a position lerp where an arc belonged |
| Pop | s_i over 3 x the median of the four neighbouring steps, outside a declared action beat | a missing in-between or a flipped rotation |
| Jitter | the sideways part of v_i (against the smoothed path) flips sign more than twice in 6 frames | too-fast noise, or two layers fighting |
| Dead flap | area inside one wing-tip cycle, front view, under 5% of stroke height x span | a hinge waving: up retraces down |
| Loop seam | the step across the loop point differs from its neighbours' mean by over 20% | a hitch once per cycle |

Paths wanted: wing tip in a hover (side view) a figure-eight or leaning oval, fore-aft travel 15-25% of stroke height; wing tip in cruise or take-off (front view) a "D", the up path 15-30% of the span closer to the body; head in a turn a shallow dip of 3-6% of
head height at mid-turn; claw or sword tip one arc from wind-up through contact to overshoot
(wind-up and strike may form a loop), sagitta at least 10% of the chord; foot flat in
stance and an arc in swing, lifting 5-10% of leg length; tail tip a travelling S, a
flattened figure-eight.

**Allowed breaks** the test skips, listed by frame in the brief: the contact frame (the tip stops
or reverses in one frame), a hit reaction's head snap, the frame a foot lands, eye darts and
blinks.

41. **Overlap counts only when it shows, and the generator reaches past the clean table** (2026-11-30, after a reviewer
    found both clips looked unfinished: a stomp and a sleepy idle built inside 5-degree clean ranges barely moved).
    - A poke is the build's own unit of overlap: a cube on a voxel build; on a stud build (plain blocks, the studs
      a texture that never clips) a surface sample on a 0.125-stud grid that lands more than 0.02 inside a block of
      another bone (the build's own clip measure, behind the clip adapter, and its `ranges.md`). Both are about one 0.125-stud cell.
    - A poke is a fault only when it shows: on a voxel build its cell has an empty face-neighbour in the posed
      model (every shown cube, all bones together); on a stud build the air beside it can see out of the posed
      model. Buried overlap (a thigh top inside the torso, a chin lip inside the chest) is logged as hidden and
      never cuts the motion.
    - The gate is 12 visible pokes per bone (the "usable" line of a ranges table: a few pixels at phone size).
      Sink and slide stay at 0.1 studs.
    - **Seams on a stud build** (a block turning into its own parent at the joint: a leg into the torso, a hoof
      into its leg) are counted apart from contacts (any other pair). A seam is not gated by count; its depth is
      reported, and a seam over half a cube (0.0625 studs) deep must not show in the phone-size watch (rule 45).
      Proposed until a stud build has been watched at phone size (lesson 2026-12-03).
    - The generator may reach, each way from rest: hips and shoulders 25 degrees, every tail link 20, neck and head
      links 20; knees and elbows their measured range (`rigdata.REACH`, `widen`). The report lists what it widened.
    - The bar is a clip watched at true speed at phone size, where a child sees the motion; a score on stills is not.

42. **Phone preflight for foot-led showcases.** Use the shot camera and project posed geometry
    into a 360×640 viewport. Keep the silhouette at least 8 px inside every edge throughout the
    shot. Measure vertical sole clearance against the floor directly below the same world point
    in the same camera. For a walk, look for at least 5 px at the near fore and hind swing peaks.
    For each stomp contact, require a fall of at least 12 px from a raised sole in the preceding
    six 30 fps frames. Use the intended striking sole on an asymmetric rig. Start with these
    working thresholds and record the results, camera, and any missed frames before spending
    time on the full render. A geometric projection can count an occluded foot. Review the
    silhouette and plant in a 12 fps contact sheet, then play the 30 fps clip at phone size
    without a label or sound and ask what action reads.

43. **Stage the foot before the reaction.** Start at 35–60° toward the action side. Choose the
    lowest angle that separates the near and far paws. Keep the key lighting, then add a soft
    low fill aimed at the shin and sole, against a floor bright enough to show their shadow.
    Give walking shots fixed ground marks about half a leg length apart and follow about 70%
    of root travel, with framing checked from first frame to last. Preserve a shot without a
    camera jolt to judge the actual impact.

**A game's creatures** (the game profile; `game-motion.md` is an example)

44. **Motion set complete.** Before a creature is called finished, each state of the game profile has a
    brief (`motion_brief.py set` lists the missing ones) with a yes and a clip or row that plays it; in
    the example profile: idle, locomotion, turning, start and stop, spawn arrival, reveal, carried,
    recover, return home, personality. Epic and up also have a signature idle and a signature reveal.
    The report lists the states with "made", "open" or "blocked by" (a rig change, a kit change). A
    render of one state is not a finished creature.
45. **Reads at phone size.** Watch each state at true speed with the creature about 80-150 px tall (the
    game camera on a phone), effects and sound off. The tail root swings at least ±20 deg (a reviewer,
    2026-12-02: ±10 could not be told apart even at full size), a head look or nod at least
    12 deg, and every move passes check 34. A move under its floor is a flag; if the clean range is the
    cause, it is a rig change with numbers, never a joint pushed past check 41's gate.
46. **Not a twin species.** Two unrelated species (different anatomy, or the same anatomy and a
    different personality) share no gait row, no set of loop periods within 3% of each other, and no
    personality break. Compare each new creature with every creature already made for the game.
47. **The quality list.** The report answers each of anticipation, weight, follow-through, secondary
    motion, exaggeration, personality, a clear silhouette and smooth transitions with the check that
    shows it, and each of sliding feet, floating contacts, unnatural deformation, jitter, disconnected
    limbs, too fast, robotic and identical motion with the check that rules it out (the map is in
    `game-motion.md`, section 3). A floating contact is a planted sole with sink over 0 or a stance
    lift over 0.02 studs; a disconnected limb is a part that leaves its parent, or a joint gap that
    shows at phone size.

Severity for 44-47: 44 and 46 block "finished" for a creature but not the hand-off of one state; 45 and
47 are flags with a fix or a one-line reason.
