# From a built model: rig and ranges in, a species row and a clean render out

The usual input is a model that is already built: a baked `.blend` or `.glb` (its parts, or its
cubes merged into parts), its `rig.json` (`rig.md`) and its `ranges.md` (`rig.md`, Ranges first).
Never change the model's files. Work on a copy in your own folder; the model's maker owns the model.

## The route

1. **Read the rig.** From `rig.json`: every bone's name, parent, pivot, axis, role, side and chain,
   and `notJointed`. Coordinates are Roblox studs: +Y up, +Z the model's front, +X the model's left.
2. **Read the ranges.** From `ranges.md`: each bone's clean range (at most 2 visible pokes),
   its usable range (at most 12), the sign in words ("+ moves forward"), the pose it was measured
   from (rest, or a hold such as a reveal), and any combined poses already checked.
3. **Use the [animation handoff](animation-handoff.md) and list what the brief needs against what the rig has**, bone by bone: the walk's hips, knees and
   ankles for articulated legs, or hips, levelling ankles and measured outside sole edges for a rigid-shank waddle. For a look, check neck and head yaw and pitch. Include lids for a blink and the required tail or ear links.
   - **No `ranges.md`:** measure first. Sweep each bone alone in 5-degree steps from rest, every
     other bone at rest, count the pokes it pushes into another bone, and write the table
     (clean, usable, sign, pose). Then clip-check the combined poses the motion needs. No row is
     written from guessed limits; if one must be, mark it `rangesMeasured = false` and say so.
   - **No joint for a part the motion needs** (a head yaw, a hip yaw for turns, a lid): list it as a
     rig change for the model's maker, with the numbers it needs ("Head.2 yaw, clean ±15"), and leave
     that motion out until it exists. **Never cut, split or re-pivot the model yourself.** A part
     with no joint that should still move (a shell that "ripples") is the same: a rig change.
   - **A bone with no row in `ranges.md`, or no sign words:** hold it at rest and measure it as above.
     The sign follows from its axis by the right-hand rule (+Y up, +Z front, +X the creature's left):
     + about X tips the front down, + about Y turns the front toward +X, + about Z lifts the +X side.
     Write the words in your notes, never into the model's files.
   - **The brief's weight against the rarity row:** the rarity row picks the game's reaction table;
     the brief's weight times one clip. When they disagree, ask once, and leave the row unless the
     person changes it.
   - **Painted-in eyes:** no blink, no eye pop, no glow (`alive.md`).
4. **Write the species row** (`alivekit.md`, the row format) from the two files:
   - `bones`: `rest` from the rig (usually 0 for as-built), `lo`/`hi` = the clean range (never the
     usable one), `parent`, `axis`, `pivot` copied from `rig.json` for the legs and anything IK or a
     preview needs.
   - `look`: `yaw` on the bone whose clean range turns the head sideways, `pitch` on the one that
     nods, with gains of ±1 by the sign in `ranges.md`; `yawLimit`, `pitchUp`, `pitchDown` inside the
     clean range. No clean head yaw: `bodyTurn = "turnInPlace"` for a walking biped, `"none"`
     otherwise. No clean head joint at all: empty lists, and the creature does not look (say so).
   - `channels`: each reaction channel's degrees per unit, so that the channel's largest value in the
     reaction table stays inside the clean range (a hop's `head.pitch` of 1 unit must be clean).
   - `body`: `pitchLimit` and `rollLimit` from the planted-feet budget (`walk.md`); `tiltPivot` and
     `rearPivot` at the feet's middle and the hind feet.
   - `legs`: use `mode = "pinned"` when a measured gait passes, with `type = "K"` for articulated legs or `"A"` for a proven rigid-shank waddle. Use `mode = "rigid"` for a stationary leg plan. The stride from the clean hip range (`walk.md`).
     Count every contact: fists or a tail on the ground are feet too.
   - `chains`, `loops`, `sleep.nod`: amplitudes inside the clean ranges. Name a chain `tail` or `ears`
     if the reactions should kick it.
   - `size`: the longest side of the model's box.
   - When a range is too short for the move to read, keep the clean value and write the rig change.
5. **Fit the walk and the alive layer** inside those limits: run the motion, then check that every
   joint stayed inside `lo`..`hi` for the whole clip (the kit clamps, but a clamp held for long reads
   as a stop). For a straight walk, check the world-space swing from liftoff through touchdown separately from stance slide. Use the baked sole corners for floor clearance and the outside edge as the waddle pin.
6. **Clip-check every sampled pose** with every bone posed together, with the same solids and the
   same poke measure as `ranges.md` (the moving bone's cubes or samples landing on another bone where
   they show). Pass: at most 12 visible pokes per bone in every frame (checks.md 41; the clean ranges
   are the 2-poke line). A bone whose range was measured from a hold (a reveal) is
   only clean in that hold: check it there.
   - **Each clean range holds only with its neighbours at rest.** Two neighbours, each inside its own
     clean range, can poke together (worked example: a wing at -4 with its tip at -4 gave 7 pokes,
     each clean alone). Check the neighbouring pairs the motion moves together (a wing and its tip, a
     fin beside a wing, the head and the body) and cut both until the pair is clean.
   - Pokes hidden inside the body (a face nodding into its own pod) are not counted by that measure:
     report them separately.
7. **Render on the copy** (`blender.md`): the model's armature posed per frame from the motion,
   Workbench, 30 fps, two cameras (the game camera and a close one), a contact sheet and an MP4.
   **Watch the MP4 at true speed** before anyone else sees it, then a stills review (a fresh reviewer,
   a kid's eye), and fix what it finds through `lessons.md`.
8. **Report** per model: the row, the measured numbers (worst clip frame, foot slide, largest step per
   frame), what moved in place instead of walking and why, the rig changes asked for, and what was not
   watched or tested.

## Worked examples (one game's built creatures)

| Model | What its ranges allowed | What the route did |
|---|---|---|
| 5.7-stud biped, rigid shanks | hips clean ±10 (its brief wanted ±19.5) | waddle: a 0.95-stud stride, 2.26 steps a second, 1.07 studs/s, hips 9.9° [measured] |
| a biped standing on its fists | head nod clean only at 0; hips ±15 against the ±36 its stride needed; four contacts | no head nod (body moves carry the look); it moves in place |
| a pod-bodied biped on pads | face ±4, mitts -5 to 4, pads ±15 | small face moves; no mitt lift; the stride, when it walks, comes from the body's rock |
| a legless glider | wings -8 to 10 | a small flap; eyes baked in, so no blink |
| a 26-stud quadruped dragon | look ±4, a 0.17-stud front lift, a 5-degree nod, no clean walk | clean but too small to read: rig changes asked for |

## Stud builds (from 1.3, 2026-12-03)

A stud build is plain blocks with the studs as a tiled texture, and it animates by the same route as
a voxel build: the same `rig.json` (`flowrpot-rig/1`), the same Motor6D rig, the same rows and clips.
What to know [read from six stud builds' import notes, `rig.json`, `ranges.md` and Setup files; none
has run in Roblox]:

- **Parts and joints.** One MeshPart per bone, named `<Model> <Bone>` (`Grazer Head`); extra colours
  (eyes, glints) are separate meshes welded to their bone's main mesh, so they ride along and are
  never keyed. `<Model>Setup.luau` lifts the meshes out of the importer's wrappers and makes one
  Motor6D per joint, named after the bone, its X along the joint axis, at the rest angle; a socket
  (an attachment for effects, such as `MuzzleVFX`) is made the same way. A joint is then tried as
  `model["Grazer Head"].Head.Transform = CFrame.Angles(math.rad(8), 0, 0)`.
- **Names for a clip.** Pass the Setup file: `make_action.py ... --setup GrazerSetup.luau` reads its
  joint table (either quote style), so the KeyframeSequence poses carry the Studio part names. Without
  it the poses fall back to `jointPartName` and may not match.
- **The clip measure.** The studs cannot clip; the blocks can. A poke is a surface sample on a
  0.125-stud grid more than 0.02 inside a block of another bone, visible when the air beside it can
  see out. Seams (a block turning into its own parent) and contacts (any other pair) are counted
  apart: "clean" is at most 2 visible contact pokes, and the seam depth is a second column. Read both
  columns of `ranges.md` (on one four-legged build: a tight range with seams under half a cube, and a
  plan range with contacts clean and seams up to 0.34 deep).
- **A bone table for the scripts.** A stud build's `ranges.md` is written per joint and per case
  ("Hip alone", "Hip with ankle = -hip", "Hoof1 / Hoof2"), which `rigdata.read_ranges` cannot map to
  bones; `make_action.py` stops when no row matches a bone. Write a bone table in your own folder
  (`| Bone | Clean | Pose |`, one row per bone name in `rig.json`, `lo to hi`; `+N` and `±N` read),
  pick the column on purpose (contacts clean for the game camera, seams under half a cube for a close
  shot), say which in the report, and pass it with `--ranges`. Never edit the build's own file.
- **The clip adapter.** `--clip` needs a Python module written for the build (none ships with the
  skill). Its `get_clip()` returns an object with:
  - `pokes_of(angles)`: `angles` is `{bone: absolute degrees}`; it poses the build's own solids (cubes
    on a voxel build, blocks on a stud build) and returns `{bone: visible pokes}`. It may also set
    `last_hidden` to `{bone: hidden pokes}` for the report.
  - optional, for ground contact: `rest_contact`, `{contact name: (y, (x, z))}` at rest, and
    `contacts(angles, body)`, the same for a pose, where `body` is the root's 4 × 4 matrix. With these
    `make_action.py` also measures slide, sink and float, and pushes the body up in moves that leave
    the ground.
  Until an adapter exists, the report says the clip check was not run.
- **Scale channels.** A bone whose `planLimits` say `"control": "scale"` with a `scaleRange` (puffed
  cheeks, 1.0 to 1.28, a uniform scale about the pivot) has no hinge: its Motor6D only places the
  pivot and its axis is a placeholder. Drive it as a code layer on the part's size, never as a Motor6D
  angle or a clip key.
- **LOD.** The LOD mesh has its own Setup file with the same joints (12 in both on one build), so the same
  row drives either mesh.
- **Collision.** The Setup leaves the body part CanCollide true and the rest massless; a displayed creature
  turns the body's collision off too (`game-motion.md`, section 4).
