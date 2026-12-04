# Lessons: every mistake changes a rule

The skill improves itself: every mistake Claude makes, and every correction from the person,
changes a rule here, so the same mistake is not made twice.

## How to add a lesson

When a build, a check or the person shows something is wrong, add an entry at the top of the log
before the fix is shown:

```
### YYYY-MM-DD: <the mistake in one line>
- Asked: <the brief, or the person's words>
- Made: <what the animation did>
- Wrong: <what was wrong; quote the person when they said it>
- Cause: <the rule, number or missing question that let it happen>
- Rule changed: <file and line: the old text or number, then the new one>
- Applies to: <every like case, not only this model>
- Checked: <the lint line, sheet or clip that shows the fix>
```

A lesson is finished only when "Rule changed" names a file. "Made the blink faster" is a fix;
"blink close 2 frames to 1 for creatures under 4 studs, `timing.md`, Blink and brows" is a lesson.
When a new lesson contradicts an older one, keep both and say which wins and why.

## Open questions (not lessons yet: settle each on the first build)

Settled in 1.0 and moved to the log: 2 (the Light row), 5 (it does not arise on the all-code route;
kept as 5b for code over clips), 7 (two bones at one pivot is the rule for hip yaw and head yaw).
Settled in 1.3: 12 (the checker shortens its own default action; lesson 2026-12-03).

| # | Question | Where it bites | How to settle it |
|---|---|---|---|
| 1 | Key rate: one source finds 24 fps exports enough, others bake at 30 or 60 | clip size against smoothness | Build one flap at 30 and 60 keys a second and as sparse curves; compare at true speed on a phone |
| 3 | Flap downstroke share (50-56%) and brow dip (3-5 deg) have no source | the flap and the blink | Count frames in slow-motion bird and bat footage; watch the blink at the game camera |
| 4 | Do path-only poses in a code-built KeyframeSequence mask lower layers unless their Weight is 0? | every partial layer clip | Measured by another skill's authors; repeat it on our rig |
| 5b | Does the Animator reset `Transform` on joints no track keys? Only matters for code layers over clips; AliveKit uses no Animator | code layers over clips | Read `Transform` on an unkeyed joint in a playtest |
| 6 | The phone cost of the all-code route, and whether 8 fully alive creatures fit (the LOD cap) | how many creatures can be alive at once | The phone test in `alivekit.md`: 1, 8 and 20 creatures, code against a clip, MicroProfiler |
| 8 | Hinge axis conventions (Blender bone X, Roblox joint frame X, a voxel armature's bone Y) | armature builder, exporter, Luau rig | **Decided:** `rig.json` is the contract, the hinge on X, a voxel bone's Y converted at the boundary (`blender.md`). Still to do: one joint end to end in Studio |
| 9 | A wing hinge may sweep fore and aft instead of flapping | the rig check | Rule in `SKILL.md` section 2: sweep and render each joint first |
| 10 | `LoadAnimation` caching: the same track or a new one? | track lifecycle | Load twice in a playtest; `AnimationKit.luau` caches either way |
| 11 | `BulkMoveTo` carrying Motor6D-joined parts with an anchored root, and `Transform` holding in PreSimulation with no Animator | the whole all-code route | The phone test's Studio step (`alivekit.md`) |
| 12 | **Settled 2026-12-03.** The agility step pulled a Medium anticipation under twice its action | every quick Medium brief | The checker now shortens its own default action to fit (down to the 2-frame floor); a twitchy Medium move (agility 1) still fails and is told to give `anticipation.seconds` |
| 13 | The checker's beat table times one strike; for a loop or a layer stack it means little | walk and alive-layer briefs | A stack mode that checks the rows' periods and the reactions' beats; until then write them in the brief |
| 14 | Hip yaw turns, the pad pivot and the hop-turn were measured on stand-ins but are not in the kit (the rigid-shank waddle is, since 1.0) | walks for those body plans | Write each into `Parts.luau` with its row and re-run the slide test on a ramp |
| 19 | A waddle turning in place sweeps its sole corners about 1 stud a stance while the contact point stays put; no gate says how much sole twist reads as sliding | biped turns | Watch a turn at true speed at the game camera and set a gate |
| 15 | The kit clamps a planted leg to its row range silently, and a clamped planted leg slides | any row whose ranges are tighter than its stride | Warn (once per leg) when a stance leg is clamped; until then check the ranges at both ends of the sweep when writing the row (`walk.md`) |
| 16 | No heading or wander call, no quadruped turn, no spring kick on footfalls | a pen wander; a quadruped's footfall bob | Add `setHeading` (bipeds turn in place, quadrupeds need hip yaw), and a chain impulse on `FootDown_*` |
| 17 | A creature with no clean head or neck joint cannot look: the kit's look drives bones only, and the body turn needs pinned legs | built models whose head is clean only at 0 | Let `look.yaw` and `look.pitch` target `body.yaw` and `body.pitch`, inside the planted-feet budget |
| 18 | A rigid-legged row cannot crouch: the hop's crouch sinks the feet, and `rise` scales crouch and lift together | the light hop on rigid legs | A separate `crouch` key in `body`, 0 for rigid legs |

## Log

### 2026-12-03: the brief listed a game's rules but did not demand them
- Asked: make the skill hold a game's own requirements for its creatures (a set of states every creature plays,
  anatomy rules, the quality and avoid lists, a crowd budget) as firmly as its other rules.
- Made (1.2, 2026-12-02): the rules were written into `game-motion.md`, brief questions 42-44 and checks 44-47, and
  `motion_brief.py` gained an optional `game` block, but a game brief with no anatomy, state or rarity only got a
  note, the anatomy's must-show list was printed and never answered, and nothing counted the ten states.
- Wrong: a rule a brief can skip is not a gate ("never accept a vague prompt" applies to a game's own rules too).
- Cause: the block was advisory; no question was asked for it.
- Rule changed: `motion_brief.py`: once the `game` block exists, anatomy, state and rarity are required (exit 2 with
  Q42-44), and `game.shows` must answer every must-show item of each anatomy, or `n/a: why` (a bare `n/a` is no
  answer); a titan on the Light or Medium row fails; the written brief carries the anatomy table and the 8 + 8 quality
  and avoid lines (check 47); new `set` command for check 44 (the ten states, plus signature idle and reveal from
  Epic up, one rarity per creature). `brief.md` Q42-44 and the template, `SKILL.md` sections 1 and 11, checks 44.
- Applies to: every game creature's brief, every state.
- Checked: a ten-state Common set passes `set` (exit 0); an Epic set with two states missing, no signature idle, an
  unanswered item, a bare `n/a` and a Medium titan is caught on each (exit 3); a brief without the block checks as
  before (the Light flick, exit 0).

### 2026-12-03: the checker's own Medium default failed its own rule
- Asked: test every weight and agility pair while re-checking two earlier bugs (the BOM crash and the Light row).
- Made: a default Medium brief at agility 3 (the shortcut "all defaults for a Medium attack") exited 3: action 2.5
  frames against half of a 4.98-frame anticipation. Agility 1-2 failed too, and Heavy at 1 (open question 12).
- Cause: the beat table's action and the agility-pulled anticipation were averaged separately, never against rule 2.
- Rule changed: `motion_brief.py` `beats`: with the table's own anticipation (no `anticipation.seconds`), the action is
  cut to at most half of it (Light: all of it), never under the floor (2 frames; Light 1.5). The failure message now
  says to lengthen the anticipation or slow the agility. A brief that sets `anticipation.seconds` is checked as before,
  so `words.py`'s raise-the-anticipation loop still sees the table's action.
- Applies to: every brief that takes the default beats.
- Checked: all 20 weight and agility pairs; only Medium at agility 1 still fails (3.25-frame anticipation cannot hold a
  2-frame action at half), with the hint. The two earlier bugs re-tested: a Light brief passes at every agility,
  and UTF-8, UTF-8 with a BOM and UTF-16 copies of a brief give exit 0. The Setup and ranges readers in
  `make_action.py` now take a BOM too.

### 2026-12-03: the scripts could not read the stud builds
- Asked: make the skill work on six creatures rebuilt in the stud look (plain blocks with the studs as a texture,
  chosen for simpler models).
- Made: `make_action.py --setup` read nothing from the stud Setup files (their joint table uses double quotes; the
  parser took single only), so the clip would carry bone names, not Studio part names. `rigdata.read_ranges` read no
  row of a stud `ranges.md` (written per joint and per case, "-30 to +20", "±45"), and a clip built on that would hold
  every unlisted bone at rest without a word. A cheek that scales (`planLimits.control: "scale"`) was a hinge bone
  with a placeholder axis that a verb could turn. The skill counted overlap in "cubes" only.
- Cause: every script and rule was written against the voxel builds.
- Rule changed: `make_action.py` `names_from_setup` takes either quote; `make_action.py` stops when the ranges file
  gives no bone row and lists the bones held at rest; `rigdata` reads `+N` and `±N`, and gives a scaled bone the role
  `scale` (never turned, never widened); `SKILL.md` section 2 (two looks, one route), `built-model.md` (Stud builds:
  parts, names, the clip measure with seams and contacts, the bone table, the scale channels, LOD, collision),
  `rig.md` (`planLimits`, `sockets`), `checks.md` 41 (a poke is the build's own unit; seams on a stud build gated by
  depth at phone size, proposed), `alivekit.md` (what the stud Setup files make).
- Applies to: every stud build, and any later look.
- Checked: the six stud Setup files give their joint names (one with 12 joints and a socket, the others 8 to 23
  joints); a box stand-in rig with a double-quoted Setup and a scaled cheek builds a clip whose poses carry the
  Setup's part names and no cheek; a stud-style ranges table stops `make_action.py` with the fix.
  Not checked: a stud clip adapter (none exists), any stud build posed or watched.

### 2026-12-03: the clip gate said 2 in four places and 12 in two
- Made: `checks.md` 35, `rig.md` and `built-model.md` step 6 still passed a clip at "at most 2 cubes in any frame",
  while check 41, `SKILL.md` section 9 and `make_action.py` gate at 12 visible per bone (lesson 2026-11-30).
- Wrong: two answers to one question; the report printed "frames over 2" while counting frames over 12.
- Cause: the 2026-11-30 change was applied to the new check, not to the older lines.
- Rule changed: every clip-pass line now reads 12 visible pokes per bone (check 41); the 2-poke line is the clean
  range of a `ranges.md` table only. `make_action.py` prints its real gate. 41 wins over the older lines.
- Applies to: every clip check.
- Checked: `grep` finds no clip pass line at 2 left in the skill.

### 2026-12-03: crowd numbers read as targets, and the size tiers were missing
- Made (1.2): the crowd budget gave "starting caps" and a measure table, but not how to measure, and nothing
  about size tiers the motion must survive.
- Wrong: a number nobody measured reads as a limit; a performance budget has to be measured on representative
  mobile hardware.
- Rule changed: `game-motion.md` section 4: every cap marked proposed until a phone run; count what each build
  carries (on six stud builds: Motor6Ds 8 to 23, MeshParts 15 to 40, hero triangles about 1,400 to 3,900, LOD about
  500 to 1,700); a five-step phone method (device, place, runs at no load, one area, half and full load with the kit
  off and on, the numbers, the budget); a build over the proposed Motor6D caps is for the test to settle.
  `game-motion.md` Size tiers (distances with the size, times with its square root, scale the model not the clip,
  big tiers wander less); the stud Setup's collidable body flagged. `SKILL.md` sections 11 and 12, `alivekit.md`
  phone test step 4.
- Applies to: every crowd number and every creature at every size.
- Checked: by reading only. Nothing has run on a phone or in Studio.

### 2026-12-02: a game's creature rules were added without a lesson
- Made: version 1.2 wrote a game's requirements for its creatures into the skill (`game-motion.md`, `SKILL.md` sections 11-12,
  brief questions 42-44, checks 44-47, worked briefs 6 and 7, the `game` block in `motion_brief.py`), with no entry
  here.
- Cause: a rule added from a new instruction was not treated as a rule change.
- Rule changed: this log: a rule added from a new instruction gets an entry, like one from a mistake.
- Applies to: every later instruction, from the person or from a game's design.
- Checked: the five 2026-12-03 entries above.

### 2026-11-30: a crease knee sank the foot part-way, so the stomp was cut to 5%
- Asked: redo a quadruped's stomp after its knees were rebuilt to fold at the crease (clean 0 to 90 front, -90 to 0
  hind; the hips stay pinned at -5 to 0 and 0 to 0).
- Wrong: the crease pivot swings the ankle down before it comes up: the front foot is 0.4 to 0.9 studs under the
  ground from knee 15 to 75 and clears only past 85. The sink gate scaled the stomp's leg to 0.09 (knee 7 degrees);
  the report still asked for the knee that had just been built, because the roar's leg cut counted against the stomp.
  The ranges table's bold bone names and "0 to 90 (was 0 to 15; ...)" cells were not read at all.
- Rule changed: make_action pushes the body up by what the joints alone sink, plus 0.03 to clear, in verbs that may
  leave the ground (words.md, push); "Rig change wanted" counts only the steps whose verb wants that group;
  rigdata reads bold bone cells and drops a parenthesis after the range.
- Checked: the knee now folds 0 to 81, the foot lifts 0.52 studs, the body rises up to 0.78 while the leg passes the
  band and drops 0.85 on the slam; worst 2 cubes, slide 0.015, sink 0.093; the spin on the 5.7-stud biped is
  unchanged (same files).

### 2026-11-30: a spin hid the face because its easing named the wrong channel
- Asked: tune the vocabulary on the one sentence clip that read (a spin on a 5.7-stud biped, 8/10).
- Wrong: the spin's per-channel ease was keyed `yaw`, but the body channel is `turn`, so it was ignored and
  the phase eases ran instead: slow through the back, quick through the front; 12 of 16 spinning frames
  faced away. Its ear shares (0.7) and crouch were also far past what the rig allows, so the first try
  poked 8 cubes and slid 0.36 studs before the retry loop cut them.
- Rule changed: `motionplan.load_vocab` refuses an `ease_ch` key that names no body channel the verb moves;
  the spin turns 0 to 120 (quadIn), 120 to 240 (linear), 240 to 360 (quadOut); ears 0.07 to 0.15; crouch
  -0.009 of the height. `words.md`, Not tested, says the vocabulary is tuned on this verb only.
- Checked: 4 of 14 spinning frames face away; the first try passes (2 cubes, slide 0.001, sink 0.089) with
  nothing scaled.

### 2026-11-30: plain words on three built rigs; the rig, not the words, capped two of them
- Asked: three clips from one sentence each ("roar and stomp" on a 32-bone dragon, "a happy spin when
  fed" on a 5.7-stud biped, "a sleepy idle" on a heavy creature with no clean head nod).
- Made: `words.py` and `make_action.py` built all three with no per-model code; every clip passed
  2 cubes and 0.1 studs of slide and sink, after the retry loop scaled the failing groups down.
- Wrong: first tries poked 24 and 8 cubes, and slid 0.2 to 0.36 studs: the vocabulary's starting
  amplitudes are far past what built rigs allow. The dragon's legs are clean to about 5° (one to 0),
  so its stomp was cut to 0.2 of the pose and does not read; the heavy creature's sleepy head fell
  back to a body pitch of 0.3°. A first visual review scored them 6, 7 and 3 out of 10.
- Rule changed: none yet; the report's "Rig change wanted" section names the joints (a knee fold
  clean 30 to 40° for a stomp, a head pitch joint for a sleepy droop).
- Applies to: every sentence on a built rig: read the rig-change list before promising a motion.
- Open: the vocabulary values are untuned starting values; tune them on more rigs, by eye at true speed.

### 2026-11-30: a fresh reader scored the skill 6/10 on a built quadruped (was 4/10)
- Asked: the skill alone, a made-up built quadruped with `rig.json` and `ranges.md`: an alive layer,
  a walk at a believable pace, one 90° turn on the spot.
- Tripped: `kneeSign` was not in the row table; no method for checking a sweep against the clean
  ranges (a narrow ankle capped it); no size for the hip yaw rig change; the version table and
  `walk.md` disagreed on four-leg walks; no rule for a part-measured bone, missing sign words, a
  jointless part that should move, or brief weight against the rarity row.
- Rule changed: `alivekit.md` legs row (`kneeSign`), `walk.md` step 2 (the how) and Turning (the rig
  change), `SKILL.md` table, `built-model.md` step 3.
- Applies to: every built model with legs.
- Checked: the brief it wrote passed `motion_brief.py check`; `gen_rows.py` ran on its rows.

### 2026-11-29: two built creatures failed the clip gate in combination, and a preview faked a look
- Asked: 9:16 showcase clips of a built biped (walk, turn, stop, look, hop) and a built heavy
  creature with no clean head joint (alive layer, startle, hop).
- Made: the first biped clip had its worst frame at 8 cubes and 113 frames over the gate, although every
  joint stayed inside its own clean range: ear springs during the head look and the startle (3 to 7
  cubes), and the turn's tail kick into a leg (5 to 8). The preview script for the heavy creature added
  a small body lean to stand in for a look the kit cannot make.
- Wrong: `ranges.md` sweeps one bone at a time, and the row's spring and channel ranges were set from
  those numbers alone. A lean added in the render script shows something the shipped Luau never does.
- Rule changed: `checks.md` 35 (combined poses: fix it in the row and re-run) and 40 (honest preview).
- Applies to: every row built from a build's `ranges.md`; every preview or showcase render.
- Checked: with the ear springs narrowed or held and the tail's range cut, the biped's clip is worst
  2 cubes, 0 frames over 2.

### 2026-11-29: the rigid-shank stride was estimated wrong
- Asked: a waddle for a 5.7-stud biped whose hips are clean to ±10 (the person chose shorter steps).
- Made: the estimate said ±10 gives a 1.08-stud stride.
- Wrong: the kit's solver gives 0.95 at 1.07 studs/s. The estimate used hip-to-sole for L (the ankle
  counter-turns, so it is hip to ankle pivot, 1.551 against 1.95) and treated the stride as the sweep
  (it is the sweep plus the body's travel during the swing); 1.08 would need duty 0.5, where a waddle
  never has both feet down to hand the roll over.
- Rule changed: `walk.md` Stride follows from the clean range (L, the speed step, duty above 0.5 for a
  waddle), the body plans table, `SKILL.md` section 4, `built-model.md` worked examples.
- Applies to: every rigid-shank or straight-leg walk.
- Checked: the kit's mirror on the built biped: hips 9.89 / 9.89, slide 0.00007 at the contact point,
  2.26 steps a second.

### 2026-11-29: a fresh reader could not plan a quadruped walk from the skill (critic 4/10)
- Asked: a fresh agent that read only the skill tried to brief and plan a walk and the alive layer for
  a made-up 9-stud quadruped (pitch-only hips ±8, knees clean one way only, painted eyes).
- Wrong: two stride formulas that disagreed (a straight-leg sweep against the kit's crouched-leg
  reach); undefined row fields (`footDrop`, `offset`, `walk.speed`); no warning that a knee clean only
  one way gives a planted foot no reach; "leave `blink` out" for painted eyes, which crashes the kit; a
  "nod and tilt" look with no tilt joint; reaction studs that do not scale with size; an arc-radius
  formula the measurements had already disproved; no steering for a quadruped.
- Cause: the rules were written from stand-ins whose legs and ranges suited the kit.
- Rule changed: `walk.md` Stride follows from the clean range (three steps: geometry, clean ranges at
  both ends of the sweep, speed; one-sided ranges; the kit does not check ranges), swing lift, leg
  offsets, the arc formula removed, the kit's gaps listed; `alivekit.md` every row field defined, signs,
  painted eyes as `"blink": {"eyes": false, "brows": []}`, `body.rise` scaling; `alive.md` the look
  without a yaw joint, the reaction scale; `motion_brief.py` a real-world pace note from
  `locomotion.hip_height_studs` and a note that a loop's beat table times only a reaction; open
  questions 15 and 16.
- Applies to: every built model whose ranges are tight or one-sided, every quadruped.
- Checked: both approved briefs still pass; a 5.5 studs/s walk on a 1.95-stud hip is now flagged.

### 2026-11-29: the Light row could never pass the checker
- Asked: a small creature's walk and reactions, Light by size.
- Made: the briefs were filled as Medium so `motion_brief.py check` would pass.
- Wrong: the Light row's action is 1-2 frames (1.5 in the middle) and the rule said no beat under 2
  frames, so every Light brief failed at exit 3. With the default anticipation it also failed "action
  at most half the anticipation".
- Cause: the floor and the ratio were written for Medium and heavier moves.
- Rule changed: `motion_brief.py` `rule_checks`, `timing.md` Beats and weight, `checks.md` 1 and 2,
  the `brief.md` rules. A Light action may be 1.5 frames (0.05 s) and only has to be no longer than the
  anticipation. Old: 2 frames, and half the anticipation.
- Applies to: every Light move (pecks, flicks, small creatures' hops and startles).
- Checked: a default Light brief and a twitchy (agility 1) one now pass, and both approved briefs still
  pass. The built 0.05 s launch out of a 0.10 s crouch was rendered on a stand-in and no pop was
  flagged; it has not been watched on a phone.

### 2026-11-29: `motion_brief.py` failed on a brief with a byte-order mark
- Asked: check a brief written from PowerShell.
- Made: `json.loads` on the file read as plain UTF-8.
- Wrong: "Unexpected UTF-8 BOM". PowerShell's `>` writes UTF-8 with a BOM, or UTF-16.
- Cause: the reader assumed plain UTF-8.
- Rule changed: `motion_brief.py` `read_json` reads UTF-8 with or without a BOM, and UTF-16 with one;
  `gen_rows.py` reads `utf-8-sig`.
- Applies to: every JSON file the skill's scripts read.
- Checked: the same brief as UTF-8, UTF-8 with a BOM and UTF-16 gives exit 0 each time (0.2 crashed on
  the BOM).

### 2026-11-29: a knee popped at take-off
- Asked: a hop and a startle hop on a two-legged stand-in.
- Made: at take-off the feet switched straight to a hang pose under the hips.
- Wrong: the knee jumped 25.6 deg in one 60 fps frame.
- Cause: a step change in the foot target. A lead-reach blend made it worse (39 deg); a height-scaled
  tuck brought it to 20.
- Rule changed: `walk.md` Airborne feet and the kit's `shared.feet`: feet leave in their take-off
  pose, ease to the hang point over 0.07 s, tuck in proportion to their height off the ground, never go
  below it, and land where they hang. `checks.md` 37 (pops) added.
- Applies to: every move that leaves the ground (hops, startles, jumps, take-offs).
- Checked: 10.6 deg in the worst 60 fps frame.

### 2026-11-29: a planted ankle slid on a speed ramp
- Asked: a stand-in walking 0 → 1.4 → 0 studs a second.
- Made: the stride from the row; the first step when the phase came round.
- Wrong: a planted ankle slid 0.36 studs (gate 0.08).
- Cause: at low speed the stride asked for more than the legs could reach, and from standing the first
  foot lifted late, so the planted foot was dragged.
- Rule changed: `walk.md` Stride follows from the clean range: the stride is capped by the legs' reach
  (slow steps are short steps) and the first foot lifts at once from standing. `checks.md` 28: test the
  slide on a ramp with a stop, not only at a steady speed.
- Applies to: every pinned-foot walk, and every stride chosen from a short clean range.
- Checked: 0.019 / 0.016 studs on the same ramp.

### 2026-11-29: markers raised by a game event were dropped
- Asked: a startle with its `LookStart` marker.
- Made: the event started the reaction between frames, and the next step cleared the marker list.
- Wrong: `LookStart` never fired for startles in the first previews.
- Cause: markers lived only inside one step.
- Rule changed: the kit keeps a pending list (markers from events survive into the next step);
  `checks.md` 38: every marker the brief names fires.
- Applies to: every marker an outside event can raise (startle, collected, wake).
- Checked: the dragon preview fired `LookStart` 3 times; the poses were unchanged.

### 2026-11-29: a 4-link tail rang at damping 0.4
- Asked: a spring tail with one-spring settings (2 Hz, damping 0.4, about 25% overshoot).
- Made: four links, each springing to its parent.
- Wrong: the tip overshot 73%.
- Cause: each link rides the one before, so the overshoot compounds down a chain.
- Rule changed: `alive.md` Springs and `timing.md` Chains: a chain uses damping 0.6 (model F); 0.4 is
  for one spring only.
- Applies to: tails, ears, antennae, strings: any chain of two or more links.
- Checked: 20% at the tip, settled in 1.0 s; the kit's 3-link chain 9.5% / 19.3%.

### 2026-11-29: a clean motion that nobody could see
- Asked: the alive layer on a 26-stud dragon with tight clean ranges.
- Made: every pose clean (worst 1 cube): look ±4 deg, a stomp lifting 0.17 studs with a 1.9 deg rear,
  a sleep nod of 5 deg.
- Wrong: a reviewer scored it 4/10, "looks like idle"; the lift is about 1 pixel in a phone view.
- Cause: the motion was cut to the ranges, and the ranges are too short to read at that size.
- Rule changed: `rig.md` Ranges first and `alive.md` (its last section): say the motion is too small
  to read, ask for the rig change with numbers and for an effect cue on the beat, never push past the
  clean range. `checks.md` 39 (readable) added.
- Applies to: every model with short clean ranges; the bigger the model, the worse.
- Checked: not fixed; it waits for the rig change.

### 2026-11-29: eyes painted into the face
- Asked: blinks and an eye pop on models whose eyes are painted on the face.
- Wrong: both need eye parts the models do not have. The person chose to keep them painted in.
- Rule changed: `alive.md` and `rig.md`: painted-in eyes are never animated and no eye part is added
  unless asked; the brief says "eyes painted in: no blink".
- Applies to: every model with painted or baked eyes.
