---
name: flowrpotdevs-model
description: Make Roblox "stud models" in the flowrpotdevs look - part-based creatures and props covered ALL OVER in small molded square studs in each face's own colour, with saturated eyes, plates, glow seams and dust - or turn one into high-resolution voxel art painted cube by cube, by script. Starts from a reference image, or a concept card agreed through questions; plans every part (size, position, hex) with hero shots and a numbered exploded diagram, and waits for an explicit yes before building, clip-checking every pose, rendering and making a Roblox viewer place. Every model carries its rig as data (rig.json, a Blender armature) for animation. Use whenever someone says stud model, studded, studs all over, voxel look, voxel detail or "like the Anvilwing", or wants a part-based Roblox alien, pet, mount or boss made from a picture, description or idea, or re-studded, voxelised, rigged, clip-checked, rendered or shown in Studio. Not for soft vinyl toys, classic 2-stud Part builds or sculpted realistic models.
license: MIT (see LICENSE)
---

# flowrpotdevs-model: molded stud models

> **Version 1.1** (2026-11-29): the voxel detail look and the rig as data for animation.
>
> **First time on this machine?** Needs Python 3.10+ with numpy and Pillow (and scipy for the voxel
> look). Renders need Blender 4.2 or newer (tested on 5.2); the Roblox place needs Rojo (StyLua optional). Paths come from
> `--blender` / `--rojo`, the `BLENDER` / `ROJO` / `STYLUA` env vars, `LOCAL.md` here (copy
> `LOCAL.template.md`), PATH, then the standard Blender install folders.

The look: every flat face of the model carries a regular grid of shallow square studs molded into
the surface, in the face's own colour, so light and shadow show the pattern and the part outlines
stay crisp. It reads as one cast toy, not as bricks glued on. Glowing parts, eyes, dark sockets,
mouths and ivory tips stay smooth so the face reads. A few fine motes drift round the feet.

Always in this order, with the person's yes between each step:

1. **A reference image.** Ask for one first. No image? Brainstorm with questions until the person
   agrees a concept card (`references/brainstorm.md`).
2. **The plan.** Hero shots, a numbered exploded diagram listing every part with its size and
   colour hex, `plan.md` with every part's numbers and hex, and a board beside the references.
3. **The person's explicit yes to that plan**, then the build. A model built before its plan is
   approved is built twice.

## Quick start

```
python scripts/flowrpot_model.py plan  <plan.json>            # blockout, plan.md, hero, exploded, board
python scripts/flowrpot_model.py all   <plan-out/model.json> --out <work folder>/<name>
```

| Stage | Command | Writes |
|---|---|---|
| Plan | `palette REF.png [REF2 ...]` | The dominant colours of the references as hex, with their share, and `palette.png` |
| Plan | `grid REF.png --height H` | The reference with a stud grid over it, to read sizes in studs |
| Plan | `plan PLAN.json` | `plan-out/model.json` (the blockout as a part spec), `plan.md` (every part, colour, size, position, joint; floating-part checks; rest size), `renders/board.png`, `hero.png`, `hero_open.png`, `front/side/back.png`, `exploded.png` (every part numbered, with its size and colour hex), `palette.png` |
| Plan | `explode MODEL.json` | An exploded diagram of any part spec, numbered, with the parts list |
| Build | `stud MODEL.json --out OUT` | `OUT/model.json` (old studs stripped, new studs, `dust` block), `OUT/stud_report.json` |
| Build | `check OUT/model.json` | `OUT/clip_report.json`; PASS, or FAIL with every pair that clips and the pose |
| Build | `render OUT/model.json` | `OUT/renders/sheet.png` (game camera, front, side, back, open pose), `phone.png` (64 px creature, 100 px face) |
| Build | `roblox OUT/model.json` | `OUT/roblox/` Rojo project and `<Name>-Viewer.rbxl`: every part as an exact mesh, the reveal and the dust |
| Voxel look | `voxel MODEL.json --out OUT [--ab]` | High-resolution voxel art painted in layers: `OUT/<Name>-voxel.blend` (an armature, one mesh per bone), renders, `clip_report.json`, `rig.json`. `--ab` builds A (no studs) and B (voxel studs) side by side in one `.blend` |

`plan`, `stud` and `voxel` also write `rig.json`, the model's bones for animation (below).
`all` runs stud, check, render and roblox in order. Build options: `--pitch P` fixes the grid
(default: model height / 34, kept within 0.2-0.5 studs); `--fine` adds half-size studs on facets
too small for a full one (off: a reviewer read them as noise); `--smooth-rims` keeps the edge faces
of thin plates smooth (off: the approved Anvilwing keeps them; use it for stacked fins or
feathers); `--keep-studs`; `--no-dust`; `--step` (motion sweep step, 0.01 s). A 100-part plan
renders in about two minutes; `stud` on a 15-stud model takes about a minute.

## Stage 1: plan from references

1. **Start with a reference image, every time.** Before any plan or code, ask the person for:
   - the whole subject from the front, the side, and the back or three-quarters;
   - a close-up of the face or head;
   - anything that moves, in both positions (wings folded and open, jaw shut and open);
   - the size in studs, or what it stands next to in the game;
   - colours that must match exactly, and what glows.

   Concept art, screenshots, toys, sketches and phone photos of drawings all work. Ask for the
   files on disk: pictures pasted into a chat can only be read by eye, and `palette` and `grid`
   need the pixels. If references exist for an earlier version of the model, still ask: the person
   may have new ones.

   **No image?** Do not plan from a loose description. Brainstorm with them: a few questions at a
   time, with concrete options to pick from (what it is and its job in the game, body plan, size
   and motion, palette as hex, the one signature feature), then write a short concept card and ask
   whether it matches what they have in mind. Repeat until they say yes. The rounds, the card and
   how it feeds the plan are in `references/brainstorm.md`. The agreed card is the reference.
2. **Break each reference down.** Look at every image yourself, then write down for each one:
   - what it shows: the view, the pose and what is cut off;
   - the silhouette as blocks: torso, neck, head, legs, tail, wings, as boxes and wedges with
     their proportions (head to body, leg length to body height, tail to body), read with `grid`;
   - the colour regions: `palette` gives the hexes, and you decide which region each belongs to;
   - what glows, and where the glow sits (seams, eyes, mouth, hems);
   - the details that survive at phone size, and the ones to drop;
   - the stud translation (below).

   When two references disagree, say which one wins and why.
3. **Translate into stud language.** Organic forms become flat-faced blocks so studs can cover
   them. Scales become studs. Spikes, horns and claws become tapered blocks or spikes. Membranes
   become flat panels, studded. Muscle masses become broad boxes and octagon plates. Glow becomes
   Neon seams and Neon eyes, mouths and hems, which stay smooth. Lift a near-black body to a dark
   tone with value about 0.3: studs on near-black lose their shading at phone size. Keep one main
   hue, one accent hue and one glow colour.
4. **Write `plan.json`.** `references/plan.md` has the format and a worked example. Every part
   gets an id, a name, a parent, a shape, a size in studs, a world position, a rotation, a palette
   colour and a note when the reason is not obvious. Left-right pairs are written once, with
   `mirror`. Moving parts get a joint: pivot, axis, rest angle, open angle and timing. Build the
   model in the pose that is easiest to write (wings open) and use the rest angle to fold it.
   A small generator script (loops for spikes, tail links and wing fingers) is easier to keep
   right than a long hand-written file. **Joint every part that should ever move**, not only what
   the reveal moves: hips and knees, each neck segment with the head under it, the jaw, eyelids
   for a blink, each tail link. A joint the reveal does not use has `rest` = `open` = 0. An
   animation can only turn what has a joint (`references/rig.md`).
5. **Run `plan` and read everything it gives back:**
   - `plan.md` ends with checks. A floating part (touching nothing) is a mistake in a position.
     Compare the rest size with the target size, and with earlier versions of the model. The stud
     preview lists parts that should carry studs but are too thin for two: thicken them (bones
     about 0.6, horns and spikes about 1.0 at the base) or say in the plan that they stay smooth.
     A thin part that stays bare breaks "studs all over".
   - Look at `board.png` (the references beside the hero shot and the front, side and back views)
     and `exploded.png`. Check that the silhouette matches the references, that the neck and tail
     bend the right way (a rotation sign is the usual fault), that nothing pokes through, and that
     glow seams sit on surfaces instead of hanging in the air.
   - Fix `plan.json` and run `plan` again until the board matches the references.
6. **Show the plan and ask the person to confirm it.** Send `hero.png` and `hero_open.png`,
   `exploded.png` (every part numbered, with its size and colour hex), `board.png` and `plan.md`
   (every part's shape, size, position, rotation and hex), with a short list of the choices you
   made (lifted colours, dropped details, size changes) and the questions only the person can
   answer. Then ask plainly: "Does this plan look good? Say yes and I will build it, or tell me
   what to change."
   - **Only an explicit yes starts Stage 2.** Silence, praise of one part ("the head is cool") or
     a reply about something else is not a yes: ask again.
   - Any change they ask for goes into `plan.json`, then `plan` runs again and the new pictures
     are shown again for a new yes. Keep the approved plan (for example `plan-approved.json`).
   - If the build later needs a change the plan did not foresee (a part too thin for studs, a
     joint that clips), make the smallest change and report it with the build. A change to the
     look (silhouette, colours, adding or removing features) goes back to the person first.

## Stage 2: build

1. **Start from the approved blockout**, `plan-out/model.json`. Its parts are flat-faced, so
   studs go straight onto them. For a shape the planner cannot make, write a restyle pass with the
   helpers (`references/restyle.md`). Keep ids and joints. Never delete an earlier model or place.
2. **Stud it**: `flowrpot_model.py stud`. Read the printed counts: studs, parts studded, sites
   left out because a neighbour hides them, and sites left out because a moving part passes over
   them. `stud_report.json` lists the parts that got none; check each one is meant to be smooth.
3. **Clip-check every pose**: `flowrpot_model.py check`. It sweeps the rest pose, the open pose,
   the whole reveal and an idle cycle. Designed overlaps that are already there in the open pose,
   such as a spar set into its membrane, are allowed. A FAIL lists the pairs and the poses. Fix
   the shape or the joint, not the check.
4. **Render and look**: `flowrpot_model.py render`, then open `sheet.png` and `phone.png`
   yourself. At 64 px the outline must read, and at 100 px the face must read: two clear eyes, not
   a dark band. Then run a critic round. Give the sheet, the phone check and the references to a
   reviewer that did not build the model, and ask for a score out of 10 and the three worst
   faults. Fix and re-render until the faults are small. `references/look.md` lists what reviewers
   marked down before, with the fix for each.
5. **Roblox place**: `flowrpot_model.py roblox`, then open the `.rbxl` in Studio and press Play.
   The Output prints `[Name] N exact meshes, 0 box stand-ins, T triangles, S studs`, and any box
   stand-in is named with its reason. If your project has one thread that owns Studio, hand that
   thread the `.rbxl` path instead of opening it yourself.
6. **Show the person** the sheet, the phone check and the Studio view before starting the next
   model. Report where the build differs from the approved plan and from the references.

## The voxel detail look

A second look for the same part models: high-resolution voxel art, about 80 cubes tall at 0.2
studs a cube, with every cube painted in layers. The layers:
- hue-shifted tone ramps from light and cavity, and speckle;
- scales, bands, rims and bright tips with rings;
- glow cores and glow spill, rendered with bloom;
- teeth built as blocks.

It came from the creator asking for "more layers to the definition of this model" and pointing
at a reference video of voxel creatures.

1. Start from the approved part model (a plan blockout or a studded build: its studs are stripped).
2. Run `voxel MODEL.json --out OUT --ab`. Show the person the side-by-side `.blend` and let them
   pick A (no studs) or B (voxel studs).
3. Look at `face` and `face_closed` up close: teeth are blocks on the lip line with sockets in the
   other jaw, never a painted band. Read `clip_report.json`: single cubes at the start of a fold
   are grid rounding; anything deeper than 0.4 studs is a real clash.
4. Keep the chosen settings as a `"voxel"` block in `model.json`, so the next build repeats them.

Every step, number and name rule is in `references/voxel.md`. Not built yet: a low-poly bake for
Roblox (about 48,000 raw triangles is far too many for one model on a phone).

## Animation-ready: the rig as data

Every model carries its rig as data, so an animation tool can move any model without knowing it:

- **`rig.json`** has one bone per joint plus `Root`. Each bone has its role (wing, jaw, leg, neck,
  tail, eyelid ...), side, chain and segment (`Leg1.L.2` is the front left knee), parent, pivot,
  axis and angles, its mirror twin, and the parts it moves. The reveal is stored as keys and the
  idle as sines.
- **`notJointed`** lists the movable-looking parts no joint drives yet. Fix those in the plan
  before the build.
- **The voxel `.blend`** has an armature built from the same data. Each bone's Y axis is its joint
  axis, each mesh is weighted 1.0 to its bone, and the reveal and idle are actions on the
  armature.
- **An animation tool** picks bones by role and side and turns them about their axes. It never
  needs a model's part ids.

The contract, the role words and how to plan joints are in `references/rig.md`.

## Rules of the look

The numbers behind each rule, and the reviews they came from, are in `references/look.md`.

1. **Studs all over.** Every flat face of every part that is not on the skip list gets the grid:
   body, head, neck, legs, tail, wings, plates, horns. "The studs need to be all over the model,
   not just in some places." Do not hand-pick plates.
2. **One stud module per model, scaled to it.** Pitch = height / 34 (0.44 on a 15-stud creature),
   stud width 50 % of the pitch, relief 13.6 % of the pitch, top square 62 % of the foot (steep
   sides catch light), border margin 23 % of the pitch. Smaller than 0.2 reads as noise in
   Roblox; bigger than 0.5 reads as Lego bricks.
3. **Tone on tone.** Same colour and material as the host face. Colour comes from the parts.
4. **Keep these smooth:** Neon or emissive parts, eyes, lenses, pupils, glints, dark sockets and
   recesses (value under 0.16), mouths, tongues, fangs, teeth, beaks, claws, toes, effect
   terminals and anything see-through. They are what makes the face and the tips read.
5. **The outline stays crisp:** the grid runs along each face's longest edge, centred, and stops
   a margin short of every edge. A face that fits fewer than two full studs stays smooth (lone
   studs read as stray flecks), and so do down-facing faces near the ground (they read as holes).
6. **Nothing clips in motion:** a stud whose top comes within relief + 0.02 of a part that moves
   relative to it, in any pose, is left out. Hidden studs (inside a neighbour, under the ground)
   are left out too.
7. **Shapes under the studs:** broad shallow octagon plates hug the body (square shields read as
   loose cubes); the face has wide saturated eyes in dark sockets under a lifted brow, never a
   near-black visor band ("sunglasses" at phone size); dark pockets, not slits, for vents.
8. **Dust, not sparkle storms:** 6-10 motes a second in all, 0.7-1.2 s each, solid square motes
   about 0.32 studs on a 15-stud model, an 8-12 mote burst as the reveal opens, around the feet and
   flanks, the head kept clear. Colours follow the model's accent hue unless the brief names them.
   The first numbers (0.16-stud soft-glow motes, 0.45-0.85 s) could not be seen in Studio.

## Checks before showing anything

- Before the plan: a reference image, or a concept card the person agreed to.
- Plan stage: the person said yes to this plan (not an earlier one), no floating parts, the rest size is reported against the target, the stud preview
  lists no thin part that should carry studs (or each one is meant to be smooth), and the board
  was compared with every reference.
- `stud` printed studs on most parts, and every part listed without studs is meant to be smooth.
- `check` says PASS, or every listed contact is explained and accepted by the person.
- You looked at `sheet.png` and `phone.png`, and a critic round ran on them.
- In Studio: N exact meshes and 0 box stand-ins, and the model faces the spawn.
- `rig.json` lists a bone for everything that should move, and its `notJointed` list is empty or
  every entry is meant to stay still.
- Report the triangle count. Each stud adds 12 triangles (the Anvilwing went from 7,092 to about
  39,600), and many studded models on one screen cost a phone more than one hero model.

## What it cannot do

| Not reachable | What you get | Fallback |
|---|---|---|
| Reading exact colours from images pasted into a chat | Colours read by eye, marked as such in the plan | Save the images to disk and run `palette` |
| Organic curves, sculpted muscles, scales as geometry | Flat-faced blocks, wedges and spikes; the studs stand in for scales | A sculpted model through another tool; this look is blocky by design |
| Studs on curved shells (spheres, lathed domes) and thin faceted limbs | Studs only where a facet fits two full studs; a smooth dome or an octagonal leg about a stud thick stays smooth | Plan those parts as broad boxes or a few large facets |
| Single-mesh models (GLB, OBJ) | Nothing: the tool needs parts | Plan the model from pictures of it instead |
| Breath beams, fire, trails | Not parts | A VFX pass in the game |
| A finished game asset | A viewer that builds meshes at run time | For a game, upload each part's mesh once and reuse the MeshParts |

## Files

| Path | What it is |
|---|---|
| `scripts/flowrpot_model.py` | The command line: palette, grid, plan, explode, stud, check, render, roblox, all, voxel |
| `scripts/planner.py` | Plan stage: palette extraction, the stud grid, plan.json to blockout (box, wedge, octagon, prism, cylinder, taper, spike; mirror twins), plan.md, floating-part check, exploded layout and labels |
| `scripts/studkit.py` | The library: load and strip, the rig and poses, stud sites, studs all over, motion sweep, clip check, dust, restyle helpers, and `rig_manifest` (rig.json) |
| `scripts/voxel.py` | The voxel look: voxelise per moving group, round, rims and grooves, teeth, paint layers, clip check |
| `scripts/voxel_blend.py` | Blender script for the voxel look: armature, one mesh per bone, reveal and idle actions, bloom, renders |
| `scripts/voxel_compare.py` | Blender script that puts two voxel builds side by side under an orthographic camera |
| `scripts/render_blender.py` | Blender script the renders run (flat shaded, studio light, floor, ortho exploded view) |
| `assets/roblox/` | Rojo project template and the viewer client script |
| `references/plan.md` | The plan.json format, the breakdown checklist and a worked example |
| `references/brainstorm.md` | No reference image: the question rounds, the concept card and how it feeds the plan |
| `references/look.md` | Every number of the look and the review lessons behind it |
| `references/voxel.md` | The voxel detail look: each step and layer with its numbers, the teeth rule, the clip check, the Blender scene, the name rules, measurements |
| `references/rig.md` | The rig as data for animation: `rig.json`, bone names, roles, chains, and how to plan joints |
| `references/spec.md` | The model.json part spec format |
| `references/restyle.md` | Writing a restyle pass with the helpers |
