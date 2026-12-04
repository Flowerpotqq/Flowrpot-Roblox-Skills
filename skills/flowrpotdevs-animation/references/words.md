# Plain words to a Roblox-ready animation

> The scripts ran on three rigs and the numbers in the reports were measured on their output; nothing has been
> loaded in Roblox or Studio (see "Not tested").

A sentence such as "make it roar and stomp", "a sleepy idle", "a happy spin when fed" or "flap and take off"
becomes a brief, the brief becomes an animation, for any model that has a `rig.json` (`flowrpot-rig/1`) and a
`ranges.md` (`rig.md`, `built-model.md`). No code is written per model: the rig says which bones answer
"forward", "up" or "open", and `ranges.md` says how far they may turn.

## The route

1. `python scripts/words.py "a happy spin when fed" --rig rig.json [--rarity Rare] --out brief.json`.
   It finds verbs (with aliases), adjectives, "X and Y" sequences (played in order) and "when fed" style
   triggers (noted in the brief; the game fires them), resolves every pose against the rig, and writes a
   brief draft in `motion_brief.py`'s format plus a `recipe` block. It prints the brief's questions with the
   defaults filled, the words it did not know, the fallbacks it used and every RIG CHANGE (a group the rig
   lacks that no fallback can cover), then runs `motion_brief.py check`.
2. **Show the brief and wait for the person's explicit yes** (SKILL.md, section 1). Nothing is made before.
   Verbs that need an answer the sentence cannot give (flight and other locomotion: speed, stride) exit 2
   from the check; ask, fill `brief.json`, check again.
3. `python scripts/make_action.py brief.json --rig rig.json --ranges ranges.md --out DIR [--clip adapter.py]
   [--setup ModelSetup.luau] [--repeat N]`. It runs `motion_brief.py check` itself and refuses a brief that
   does not pass. Output in `DIR`:
   - `action.json`: the rig's `clips` format (tracks `{bone: [[t, absolute degrees], ...]}`, a body track,
     markers, and `rest` for bones the clip does not key). 30 keys a second.
   - `frames.json`: the same file the preview runner writes (`fps`, `frames[{t, body, angles, lids, label,
     markers}]`, `cameras`, `sheet`), ready for a renderer. No video is made here.
   - `Clip.rbxmx`: a KeyframeSequence, Linear, 30 keys a second, pose names nested as the joint tree,
     the pose CFrame a rotation about the joint's X by (angle - rest), KeyframeMarkers for the markers.
     Keyed poses have Weight 1, path-only poses Weight 0. Pose names come from `--setup` (a Setup file's
     `{ name = ..., part = ... }` rows), else `rig.json` `voxel.meshes`, else `jointPartName`.
   - `body_track.json`: the root's rise, forward, pitch, roll, yaw per frame. The root is moved by code,
     not by the KeyframeSequence, so the game plays it with `scripts/AliveKit/BodyTrack.luau`:
     `python scripts/track_to_luau.py OUT/body_track.json` makes a ModuleScript of it, and
     `BodyTrack.play(model, require(that), { syncTo = animationTrack })` moves the anchored body in step
     with the clip (the clip's TimePosition drives it). `alivekit.md`, "BodyTrack", has the rest.
   - `report.md`: what was measured, what was not.
4. Check: the report lists the clean-range clamps, the largest step per joint per frame at 60 fps (flag over
   10 degrees), the phase lengths against the 2-frame floor, and, with `--clip`, the clip and contact
   numbers. Render `frames.json` (each frame's body, joint angles, lids and markers; no renderer is
   included, so pose the model per frame in Blender) and look before showing anything (SKILL.md,
   sections 6 and 9).
5. Blender and export: `blender -b COPY.blend -P scripts/blender_action.py -- DIR OUT.blend` keys the action
   onto a copy's armature bones (or onto objects named like the bones when there is no armature), adds
   timeline and pose markers, and saves beside the proof. It refuses to save over the file it opened. It
   puts every bone at its rest angle first, so a copy that carries a leftover pose comes out right.

## How a bone is found and turned (rigdata.py)

- Groups come from `role` plus `side`, `chain` and `segment`: head, neck, jaw, arm, leg, wing (and fin),
  ear (and antenna), tail, brow. A role is refined by the bone's name and its parent's role when the rig
  tags a bone too loosely. Selectors: `leg@lead` (the front leg or arm chain), `ear@L`, `tail.last`.
- Each bone turns about one axis, right-hand rule, degrees from the as-built pose (+Y up, +Z front, +X the
  creature's left). A direction (up, down, forward, back, left, right, open, close, outward, inward) is
  resolved per bone: s = sign(dot(axis x (tip - pivot), direction)), judged on the rest pose first, then the
  as-built pose. The tip is the mean of the child pivots, else the parts' centroid, else a default by role.
  A bone answers a direction only inside about 70 degrees of it.
- Amplitude = share x the clean limit on that side x 0.9. The clean limit is the bold "clean" cell of the
  rest row of `ranges.md`. A bone with no row, or under 1.5 degrees of clean room, does not move: a range is
  never guessed.
- A missing group uses the verb's `needs` fallback, else `fallbacks` in `vocab.json` (another group, then
  a body turn), else it is listed as a rig change. The model is never altered.

## vocab.json (schema `flowrpot-words/1`)

Top level: `weights`, `stop` (ignored words), `generic_nouns` (creature, dragon, ... and the rig's own model
name are ignored), `intensifiers` (very 1.5, slightly 0.5), `adjective_aliases`, `adjectives`, `triggers`,
`rarity`, `angle_ref_height`, `fallbacks`, `verbs`.

A **verb** is a recipe:

| key | meaning |
|---|---|
| `aliases` | the words that call it ("take off", "bite", "twirl") |
| `weight`, `agility`, `mood`, `purpose`, `priority`, `loop`, `reactable`, `end` | the brief fields it implies; `end` is `rest` or `hold` (a held last pose) |
| `base_seconds` | the whole move at the verb's own weight; each phase is a `share` of it |
| `phases` | `[{name, share, ease, ease_ch, drift}]`: anticipation, action, hold, follow_through, settle (a number may follow: `action2`); `ease_ch` overrides the ease of one channel (a spin's yaw is linear) |
| `poses` | per phase, `"group[@sel][.seg]": {direction: share}`; a group a phase does not list keeps its last pose, and the settle returns everything to rest |
| `body` | per phase: `rise`, `fwd` (a fraction of the model's height), `pitch`, `roll`, `yaw`, `turn` (degrees; the spin's turn is never scaled) |
| `waves` | `{target: "group:direction" or "body:channel", share, cycles or hz, shape (sine, pos, catch: a slow droop and a quick snap back, or nodoff: the same nod read big, starting on a snap past rest to -0.85 in the first 8.3 percent of the cycle, a settle by 25 percent, then a slow droop to 1; with a loop the cycles are rounded to fit, so pick hz so that hz times the loop length is near a whole number), phase, during}`: a loop's breathing, a wag; for a body channel the share is degrees (pitch, roll) or a fraction of the height (rise) |
| `secondary` | `{group, spring_hz, gain}`: a damped spring chain (zeta 0.6) for tail, ears; `gain` widens each later link |
| `needs` | `{group: {required, fallback: [...]}}` where a missing group must not drop the move |
| `leaves_ground` | true when the move may take a foot or fist off the ground (hop, spin, stomp, wave); false keeps every contact down (the float gate) |
| `markers` | `{name, phase, at}`: KeyframeMarkers (`at` 0 to 1 within the phase) |
| `effects` | rows for the brief's effect field, or `"none"` |
| `repeat` | how many times a one-shot is played in a row (a stomp is two); every go but the last has its settle cut to 30 percent |
| `wants` | `{group: text}`: the rig change this verb would need to look right; printed in the report when the group fell back, was skipped or was cut below half |
| `overshoot` | fraction of the action's travel passed before the follow-through returns (a planted foot never overshoots) |

An **adjective** scales `time`, `amp`, `anticipation` and `overshoot`, moves `weight_steps` and
`agility_steps` (tied to the weight and agility rows of `timing.md`), may add a `bias` (a constant offset on a
group or on the `body` (pitch and roll in degrees, rise and fwd as a fraction of the height), for example sleepy lowers the head) and `add_waves` (happy adds a tail wag). Intensifiers scale an
adjective's pull. A **rarity** row (`--rarity`) does the same for a species class.

Add a verb: copy the nearest verb, give it aliases, set the phases and poses with shares of the clean range
(never degrees), and run `python scripts/words.py --list`. Test it on two very different rigs and read the
RIG CHANGE lines: a verb is good when it degrades by fallback instead of failing. Add an adjective the same
way. Every correction that comes from a render goes into `lessons.md` first.

## What make_action.py does to the poses

- Each phase fills its channels with the phase's ease from the last value to its target (the action's end
  passes the target by the overshoot, the follow-through returns). Waves and biases ride on top with a soft
  start and end.
- Overlap (`alive.md`, model F): a child bone lags its parent 2 frames per moving generation (cap 6, one extra
  frame on the right of a pair); tail and ear chains use a damped spring instead; a jaw is never held back.
  A loop is tiled before the springs run, so the seam is clean.
- Every angle is clamped to its clean range and the clamp is counted in the report.
- A loop starts where it ends (the last key repeats the first).

### The clip adapter (`--clip`)

A python file that defines `get_clip()` returning an object with `pokes_of(angles) -> {bone: cubes}` (absolute
degrees, every bone) and, for ground contact, `contacts(angles, body_4x4) -> {bone: (lowest y, mean xz)}` and
`rest_contact`. `pokes_of` counts only overlap that shows (a poking cube whose cell has an empty face-neighbour in the
posed model); an adapter may set `last_hidden` to the buried ones, which the report logs and never scales.
Every key frame is posed on the build's own cubes. Gates: 12 visible cubes per bone, 0.1 studs of foot slide and
of sink, and 0.05 studs of float (a foot or fist that should stay down lifts) in a verb whose
`leaves_ground` is false. A failing phase is scaled and the clip rebuilt, at most 4 times:

- clip pokes: the groups that poke, in the failing phase and the one before, by 0.45 to 0.85 in proportion to
  the excess (an arm that clears stays full size); waves and biases of those groups are scaled with them;
- sink: the body's crouch, forward, pitch and roll (the waves and bias on those channels too) in the failing phase, in proportion
  to the excess; slide: the legs and the group of the planted bone that slides (an arm that is a fist on the ground), in the
  phase and the one before; float: the body and the group of the bone that lifts, in that phase; a hop's rise
  and a spin's turn are never scaled.
  The report then shows how far the gates let the body go (authored against kept) and a "Rig change wanted" section from the `wants` text
  (only when a step whose verb wants that group was cut below half, or fell back).

Before the gates, **push**: in a verb whose `leaves_ground` is true, a leg that gets longer lifts the body instead of
putting its foot into the ground. A knee that folds at a crease (the pivot at the back of the shin) swings the ankle down
before it comes up, so part-way through the fold the foot would be under the ground; the body rises at that frame by how
far the joints alone put the deepest contact under its rest height, plus up to 0.03 studs so the sweeping foot clears the
ground instead of dragging (the other feet leave the ground with the body). The authored crouch is not pushed. The
report gives the push (studs, frames, seconds). Without it, a stomp on a crease knee is cut to a few percent by the sink
gate: the lift only clears past about 85 degrees (front) or -70 (hind), and every fold passes the band between.

The scale used per phase and group is in the report. When four tries are not enough the report says FAIL and
shows what is left.

## Limits to read before trusting a clip

- A group that must be cut to 5 to 20 percent to clear the clip gate means the poses fight on that rig (two
  stacked ear links, a short neck); the report lists it. Fix it in the model's ranges, not by trimming.
- A rig with tiny ranges (a short neck, small head ranges) gives a small roar or nod. The clip is honest, not big.
- A verb whose group is missing is made by its fallback, for example a nod by a body pitch; the fallback is
  printed and in the report. If no bone and no fallback can do it, it is a rig change for the model's owner.
- A clip in which no joint can move (a rig with only a body) writes identity poses and the motion is
  `body_track.json` alone; the report says so.

## Use a measured handoff

For a named action checked through the [animation handoff](animation-handoff.md), pass its JSON to
`make_action.py --handoff HANDOFF.json` alongside the rig, ranges and baked clip adapter. The
selected hinges stay inside their measured sweep. Other bones keep the existing range policy.
Recheck the generated take using the same baked bindings and fresh combined-pose evidence.

## Foot-led preview blocking

- **Stomp** defaults to one strike. At a 30 fps heavy starting pace, block roughly 15 frames
  to load, five to hold the raised sole, three to strike, two to hold contact, eight for
  recoil and thirteen to settle. Keep the lead paw down through the two held frames.
  A delayed wing or tail accent starts after contact. Check actual sole height and floor
  penetration after the retry pass, since position correction and joint limits can shrink the
  pose. An explicit count is still available through `make_action.py --repeat`.
- **Walk** belongs to the locomotion brief and the gait row in [walk.md](walk.md). Start with
  one or two lateral-sequence cycles and an explicit measured leg length, distance, and foot
  plant tolerance. Use visible world travel and record displacement against fixed floor marks.
  Check ankle position and the baked sole independently. A pinned ankle can still rock the
  toe through the floor. Keep a separate record of the physical checks and the phone
  preflight in [checks.md](checks.md).

## Not tested

- The `.rbxmx` and the Luau around it have never been loaded in Roblox or Studio: no pose name, weight, marker
  or priority has been seen working there. `BodyTrack.luau`'s maths is tested headless in Lune against the
  Python that wrote the track; its `play()` has not run in Studio.
- The vocabulary is tuned on two verbs, each on one rig: the spin, on a 5.7-stud biped (its first try now passes
  the gates with nothing scaled; 4 of 14 spinning frames face away, from 12 of 16), and the stomp, on a 16-stud
  quadruped with crease knees (a 6-frame hold at the top, a nod, a tail swish and a wing flick after Contact, a
  rebound; the contact squash eased to rise -0.003 and pitch -1 so the gate passes); and the adjective "sleepy" on a
  6-stud ape with a head pitch joint (the head droops 1.15 of its clean range, 12 to 14.4 degrees, with a nod-off
  and catch every 5 s). The other verbs keep their
  starting values, which built rigs cut to between 0.1 and 0.5 on the first try.
- The Blender route was run once on a copy of one model (the keys, the interpolation, the markers and the
  root matrix were read back and agree with `frames.json`); the no-armature path was not run.
- No clip was watched at true speed or on a phone. Poses between the 30 fps keys were not clip-checked.
- The flight verbs (flap, take off, land) ask for speed and stride and were run only as smoke tests.
- Vocabulary values (phase shares, easings, waves, adjective scales) are starting values reasoned from
  `timing.md`, not tuned on a rig by eye.
