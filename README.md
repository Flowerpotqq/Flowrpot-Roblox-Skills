# Flowrpot Roblox Skills

Skills for Claude that make Roblox content by script: no image or 3D generator, no credits,
no uploads.

| Skill | What it makes |
|---|---|
| [`flowrpotdevs-model`](skills/flowrpotdevs-model/) | Roblox **stud models**: part-based creatures and props covered all over in small molded square studs, each in its face's own colour, with smooth eyes, sockets, glow seams and a light dust effect. It always starts from a reference image (or brainstorms one with you), shows hero shots, a numbered exploded diagram with every part's colour hex and a board, and builds only after your explicit yes. It can also turn a model into **high-resolution voxel art** painted cube by cube, and every model carries its **rig as data** (`rig.json`, a Blender armature) for animation |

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
