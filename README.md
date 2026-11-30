# Flowrpot Roblox Skills

Skills for Claude that make Roblox content by script: no image or 3D generator, no credits,
no uploads.

| Skill | What it makes |
|---|---|
| [`flowrpotdevs-model`](skills/flowrpotdevs-model/) | Roblox **stud models**: part-based creatures and props covered all over in small molded square studs, each in its face's own colour, with smooth eyes, sockets, glow seams and a light dust effect. It always starts from a reference image (or brainstorms one with you), shows hero shots, a numbered exploded diagram with every part's colour hex and a board, and builds only after your explicit yes. It can also turn a model into **high-resolution voxel art** painted cube by cube, and every model carries its **rig as data** (`rig.json`, a Blender armature) for animation |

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

**Claude Code:** copy a skill folder from `skills/` into your skills folder:

- personal: `~/.claude/skills/<skill-name>/`
- one project: `.claude/skills/<skill-name>/`

**Claude apps that take skill uploads:** download the `.skill` file from the
[latest release](../../releases/latest) and upload it.

Each skill's own `README.md` lists what it needs installed (Python, Blender, optional Rojo) and
how to run it.

## Licence

MIT: see [`LICENSE`](LICENSE). Use, change and share these skills freely; keep the copyright notice.
