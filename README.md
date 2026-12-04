# Flowrpot Roblox Skills

Skills for Claude that make Roblox content by script: no image or 3D generator, no credits,
no uploads.

| Skill | What it makes |
|---|---|
| [`flowrpotdevs-model`](skills/flowrpotdevs-model/) | Roblox **stud models**: part-based creatures and props covered all over in small molded square studs, each in its face's own colour, with smooth eyes, sockets, glow seams and a light dust effect. It always starts from a reference image (or brainstorms one with you), shows hero shots, a numbered exploded diagram with every part's colour hex and a board, and builds only after your explicit yes. It can also turn a model into **high-resolution voxel art** painted cube by cube, and every model carries its **rig as data** (`rig.json`, a Blender armature) for animation |
| [`flowrpotdevs-animation`](skills/flowrpotdevs-animation/) | Version 1.3. **Animation for part-built models** (creatures, pets, bosses and props of rigid parts joined by Motor6Ds, in the stud or the voxel look): wings that fold as they flap, legs with working joints, jaws, blinks, lagging tails, and effects timed to the motion. It never animates from a vague prompt: it asks a few multiple-choice questions with defaults to fill a **motion brief**, checks the model's `rig.json` and joint ranges, and animates only after your explicit yes. It writes keys, a KeyframeSequence and a measured report, and walks and idle life run as code from one shared Luau script and a row of data per species. The Luau has not run in Roblox Studio or on a phone yet |

New to these skills? Read [GUIDE.md](GUIDE.md): installing both, the model-to-animation pipeline, prompts to paste, tips and common mistakes. How the animation skill works, stage by stage: [HOW-IT-WORKS.md](skills/flowrpotdevs-animation/HOW-IT-WORKS.md).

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

## Starting prompt: animation

To animate a model that has a `rig.json` (every model from `flowrpotdevs-model` has one), paste this,
then replace the last two lines:

```
Install the flowrpotdevs-animation skill from https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills:
copy skills/flowrpotdevs-animation into ~/.claude/skills/. Check that I have Python 3.10+ with numpy
and Blender 4.2 or newer, and tell me anything that is missing before you install it.
Then use the skill to animate my model. Read its rig.json first, measure the joint ranges if there is
no ranges.md, ask me the motion brief questions, and show me the brief and the rig sheet before you
make any motion.
My model: [path to the folder with the model and its rig.json]
My animation: [the move, for example "a calm idle" or "a heavy tail sweep attack"]
```

For model-then-animate in one go, see the prompt in [GUIDE.md](GUIDE.md#make-a-model-then-animate-it).

## Install

**Claude Code:** copy a skill folder from `skills/` into your skills folder:

- personal: `~/.claude/skills/<skill-name>/`
- one project: `.claude/skills/<skill-name>/`

**Claude apps that take skill uploads:** download the `.skill` file from the
[releases page](../../releases) (each skill has its own release) and upload it.

Each skill's own `README.md` lists what it needs installed (Python, Blender, optional Rojo) and
how to run it.

## Licence

MIT: see [`LICENSE`](LICENSE). Use, change and share these skills freely; keep the copyright notice.
