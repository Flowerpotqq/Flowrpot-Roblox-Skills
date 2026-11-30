# flowrpotdevs-model

A Claude Code skill that makes Roblox **stud models**: part-based creatures and props covered all
over in small molded square studs, each stud the same colour and material as its face, with
smooth eyes, sockets, glow and tips, and a light dust effect. It can also turn the same part
model into **high-resolution voxel art** painted cube by cube (the voxel detail look). Every model
carries its **rig as data** (`rig.json`, and an armature in the voxel `.blend`), so an animation
tool can move it. No image or 3D generator, no credits, no uploads.

How a model is made, with your yes between each step:

1. **A reference image.** Claude asks for one first. If you have none, it brainstorms with you:
   a few questions at a time with options to pick from, until you agree a short concept card.
2. **The plan.** Hero shots, a numbered exploded diagram listing every part with its size and
   colour hex, a plan of every part's shape, size, position and colour, and a board beside your
   references.
3. **Your yes to that plan.** Nothing is built before it. Changes go back into the plan and are
   shown again.
4. **The build.** Studs all over by script, a clip check of every pose, check renders in Blender,
   a critic round, and a Roblox viewer place.

## Starting prompt

Paste this into Claude Code, then replace the last line with your idea, or attach a picture:

```
Install the flowrpotdevs-model skill from https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills:
copy skills/flowrpotdevs-model into ~/.claude/skills/. Check that I have Python 3.10+ with numpy,
Pillow and scipy, and Blender 4.2 or newer, and tell me anything that is missing before you install it.
Then use the skill to make me a stud model. Start from my reference image, or brainstorm a concept
card with me if I have none, and show me the plan, hero shots and exploded diagram before you build.
My model: [describe your creature, pet or prop, or attach a reference image]
```

Want the voxel look? Add "then turn it into the voxel detail look" to the last line.

## Install

Copy this folder into your skills folder:

- Claude Code (personal): `~/.claude/skills/flowrpotdevs-model/`
- A project: `.claude/skills/flowrpotdevs-model/`

Then ask Claude for a "stud model", "studs all over" or "molded studs", or run the tool yourself.

## Requirements

| Tool | For | Notes |
|---|---|---|
| Python 3.10+ with `numpy` and `Pillow` | everything | `pip install numpy pillow` |
| `scipy` | `voxel` | `pip install scipy` |
| Blender 4.2 or newer | `render`, `plan`, `voxel` | Tested on 5.2. Found from `--blender`, `BLENDER`, `LOCAL.md`, PATH or the standard install folders |
| Rojo | `roblox` (building the `.rbxl`) | Optional: without it the Rojo project is still written |
| StyLua | formatting the generated Luau | Optional |

Copy `LOCAL.template.md` to `LOCAL.md` and fill in your tool paths if they are not on PATH.
`LOCAL.md` is git-ignored.

## Use

```
python scripts/flowrpot_model.py plan path/to/plan.json
python scripts/flowrpot_model.py all  path/to/plan-out/model.json --out out/mymodel
```

| Command | Does |
|---|---|
| `palette REF.png [...]` | The dominant colours of reference images, as hex with their share |
| `grid REF.png --height H` | A stud grid over a reference, to read sizes in studs |
| `plan PLAN.json` | The plan (`references/plan.md`) to a blockout part spec, `plan.md` with every part and its colour hex plus the checks (floating parts, size, parts too thin for studs), hero shots, front/side/back, a numbered exploded diagram with every part's size and hex, and a board beside the references |
| `explode MODEL.json` | An exploded, numbered diagram of any part spec |
| `stud MODEL.json --out OUT` | Strips studs an earlier pass baked in, adds studs all over, leaves out hidden studs and studs a moving part would hit, adds a dust block |
| `check OUT/model.json` | Clip check over rest, open, the whole reveal and an idle cycle |
| `render OUT/model.json` | `sheet.png` (game camera, front, side, back, open pose) and `phone.png` (64 px model, 100 px face) |
| `roblox OUT/model.json` | A Rojo project and `.rbxl` whose client script builds every part as an exact mesh and plays the reveal and dust |
| `all MODEL.json --out OUT` | The four in order |
| `voxel MODEL.json --out OUT` | The voxel detail look: voxels painted in layers (tone ramps, scales, bands, bright tips, glow spill, teeth as blocks), a clip check, a Blender scene with an armature and renders. `--ab` builds A (no studs) and B (voxel studs) side by side |

`plan`, `stud` and `voxel` also write `rig.json`: one bone per joint with its role (wing, jaw,
leg, neck, tail ...), side, chain, pivot, axis and angles, the reveal and idle as clips, and the
parts that look movable but have no joint yet. See `references/rig.md`.

Options: `--pitch P` (default: model height / 34, kept within 0.2-0.5 studs), `--fine` (half-size
studs on facets too small for a full one), `--smooth-rims` (thin plates keep their edge faces
smooth), `--keep-studs`, `--no-dust`, `--step`.

The plan format and the breakdown checklist are in `references/plan.md`; the brainstorm for
people with no reference image is in `references/brainstorm.md`; the part spec format is in
`references/spec.md`; every number of the look and the review behind it is in
`references/look.md`; per-model restyles (new plates, recolours, faces) are in
`references/restyle.md`; the voxel look is in `references/voxel.md`; the rig for animation is in
`references/rig.md`.

## What it cannot do

- Studs need flat faces: smooth domes and thin faceted legs stay mostly smooth unless reshaped.
- It needs a part spec, not a single GLB/OBJ mesh.
- Each stud adds 12 triangles; a fully studded 15-stud creature is about 40,000 triangles.
- The voxel look is a Blender look for now: about 48,000 raw triangles for a 16-stud creature, with
  no low-poly bake for Roblox yet.
- The Roblox viewer plays the reveal and idle from the joint data. It has no Motor6D rig and does
  not load other clips yet.

## Licence

MIT: see `LICENSE`. Use, change and share it freely; keep the copyright notice.
