# flowrpotdevs-model

A Claude Code skill that makes Roblox **stud models**: part-based creatures and props covered all
over in small molded square studs, each stud the same colour and material as its face, with
smooth eyes, sockets, glow and tips, and a light dust effect. No image or 3D generator, no
credits, no uploads.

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

## Install

Copy this folder into your skills folder:

- Claude Code (personal): `~/.claude/skills/flowrpotdevs-model/`
- A project: `.claude/skills/flowrpotdevs-model/`

Then ask Claude for a "stud model", "studs all over" or "molded studs", or run the tool yourself.

## Requirements

| Tool | For | Notes |
|---|---|---|
| Python 3.10+ with `numpy` and `Pillow` | everything | `pip install numpy pillow` |
| Blender 4.2 or newer | `render` | Tested on 5.2. Found from `--blender`, `BLENDER`, `LOCAL.md`, PATH or the standard install folders |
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

Options: `--pitch P` (default: model height / 34, kept within 0.2-0.5 studs), `--fine` (half-size
studs on facets too small for a full one), `--smooth-rims` (thin plates keep their edge faces
smooth), `--keep-studs`, `--no-dust`, `--step`.

The plan format and the breakdown checklist are in `references/plan.md`; the brainstorm for
people with no reference image is in `references/brainstorm.md`; the part spec format is in
`references/spec.md`; every number of the look and the review behind it is in
`references/look.md`; per-model restyles (new plates, recolours, faces) are in
`references/restyle.md`.

## What it cannot do

- Studs need flat faces: smooth domes and thin faceted legs stay mostly smooth unless reshaped.
- It needs a part spec, not a single GLB/OBJ mesh.
- Each stud adds 12 triangles; a fully studded 15-stud creature is about 40,000 triangles.

## Licence

No licence has been chosen yet, so the owner keeps all rights. Ask before reusing or
redistributing it.
