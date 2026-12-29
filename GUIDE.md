# Best ways to use these skills

Install only the stages you want. The examples use Claude Code. Codex users can install the same folders under `~/.codex/skills/`.

## 1. Install the skills

1. Download the repository or use the [release packages](https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills/releases) in a compatible client.
2. From the repository copy the desired folders from `skills/` into `~/.claude/skills/` or the project's `.claude/skills/`. Keep the folder names unchanged.
3. If a folder supplies `LOCAL.template.md`, you can copy it to `LOCAL.md` for tool locations outside PATH. Keep local configuration private.
4. Start a new session and describe what you want. Give a precise brief or ask for ideas.

| Folder | Where to start |
|---|---|
| [flowrpotdevs-model](skills/flowrpotdevs-model/) | Text, a reference picture or a part spec |
| [flowrpotdevs-animation](skills/flowrpotdevs-animation/) | An existing rig and requested motion |
| [flowrpotdevs-cinematics](skills/flowrpotdevs-cinematics/) | A storyboard idea, approved model or timed clip |
| [flowrpotdevs-ui](skills/flowrpotdevs-ui/) | A screenshot, clip or description, the player action and the smallest target screen |

## 2. Requirements

| Tool | Needed by | For | Notes |
|---|---|---|---|
| Python 3.10+ | all four | Python scripts | |
| `numpy` | model and animation | everything in the model skill; motion compilation and walk measurements in the animation skill | `pip install numpy` |
| `Pillow` | model and UI | model tools and the optional UI reference inspector | `pip install pillow` |
| `scipy` | model | the voxel look | `pip install scipy` |
| Blender 4.2 or newer | model and animation | renders, plans and the voxel look (model); clip keying and the handoff's binding check (animation) | model tested on 5.2; animation handoff tests run headless on 5.2.2 |
| Rojo | model and animation, optional | building the model's viewer `.rbxl`; building a test place for animation | without it the model's Rojo project is still written |
| StyLua | model, optional | formatting the generated Luau | |
| Lune | animation, optional | running the BodyTrack spec (`lune run scripts/AliveKit/spec/BodyTrack.spec.luau`) | |
| Roblox Studio | all four, optional | viewer and runtime checks | the animation Luau has not run in Studio yet |

`LOCAL.md` keys: the model skill reads `blender`, `rojo` and `stylua`; the animation skill reads
`blender` and `rojo`. The model skill also finds tools from `--blender` and `--rojo`, the
`BLENDER`, `ROJO` and `STYLUA` environment variables, PATH and the standard Blender install
folders.

The Cinematics timeline tool runs on Python 3.10+ with the standard library. The Luau module requires a host project. Storyboarding needs neither.

For UI, start with a screenshot or a written brief. The inspector is optional and reads local files. To compare designs, keep the same inventory items and viewport across versions. Try [the shop walkthrough](skills/flowrpotdevs-ui/references/shop.md) for preview, purchase and return behavior.

For animated menus, follow the [motion guide](skills/flowrpotdevs-ui/references/motion.md). The optional [Slide module](skills/flowrpotdevs-ui/assets/Slide.luau) runs on the Roblox client. From the repository root, `lune run tests/slide.luau` checks its lifecycle with simulated signals. Verify rendering, input and focus in Studio.

## 3. Connect the stages

1. Start with the action. For a grand reveal, sketch the key frame and camera first so the model has space and joints for the gesture. List the fixed features and the areas open to interpretation.
2. Review a model plan in the requested finish. For smooth parts use `--no-studs` on `plan` and `stud`. To remove floating motes also use `--no-dust` on `stud`. For voxel art include a painted preview. Approve the plan before production.
3. Keep the model version, `rig.json`, scale, pivots and signed axes together. Measure the clean ranges and verify the intended combined poses with the [handoff checks](skills/flowrpotdevs-model/references/animation-handoff.md).
4. Approve a motion brief and rig sheet. Use [recipes](skills/flowrpotdevs-animation/HOW-IT-WORKS.md) for general gestures or [explicit keys](skills/flowrpotdevs-animation/references/custom-motion.md) for precise timings. Review the exported motion before integration.
5. Link [the shot](skills/flowrpotdevs-cinematics/README.md) to the named marker and duration in `action.json`. Keep the camera, actor and cues on one clock. Verify the exit, repeat, skip and reduced-motion path in your project.

The standalone viewer demonstrates built-in movement. You need a host controller to play exported animation and cinematic tracks. Test the target rig, camera and Luau controllers in your own place and on device.

## 4. Starting prompts

Paste one into Claude Code and replace the lines in square brackets.

### Animate a model you already have

```
Install the flowrpotdevs-animation skill from https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills:
copy skills/flowrpotdevs-animation into ~/.claude/skills/. Check that I have Python 3.10+ with numpy
and Blender 4.2 or newer, and tell me anything that is missing before you install it.
Then use the skill to animate my model. Read its rig.json first, or write one from its joints and
show it to me. If there is no ranges.md, measure the joint ranges before anything else. Ask me the
motion brief questions, then show me the brief and the rig sheet and wait for my yes before you
make any motion. Work on a copy and never change my model's files.
My model: [path to the folder with the model and its rig.json]
My animation: [the move, for example "a calm idle", "a heavy tail sweep attack" or "make it walk"]
```

The model must be built from separate parts joined at hinges. A single mesh with no parts cannot
be animated by this skill.

### Make a model, then animate it

```
Install the flowrpotdevs-model and flowrpotdevs-animation skills from
https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills: copy skills/flowrpotdevs-model and
skills/flowrpotdevs-animation into ~/.claude/skills/. Check that I have Python 3.10+ with numpy,
Pillow and scipy, and Blender 4.2 or newer, and tell me anything that is missing before you install.
First use flowrpotdevs-model to make me a stud model. Start from my reference image, or brainstorm a
concept card with me if I have none. In the plan, give a joint to every part that should move in
the animations below. Show me the plan, hero shots and exploded diagram and wait for my yes before
you build. After the build, check that rig.json's notJointed list is empty.
Then use flowrpotdevs-animation: measure the ranges, ask me the motion brief questions for each
animation, and wait for my yes on the brief and again on the rendered motion.
My model: [describe your creature, pet or prop, or attach a reference image]
Animations I want: [for example "idle, walk, a happy hop when fed"]
```

## 5. Tips for the best results

### Give good references

- Save pictures to disk and give Claude the paths. Pictures pasted into a chat can only be read by
  eye; the model skill's `palette` and `grid` commands need the pixels.
- Send the whole subject from the front, the side, and the back or three-quarters, plus a close-up
  of the face.
- Show anything that moves in both positions: wings folded and open, jaw shut and open.
- Say the size in studs, or what it stands next to in your game, and which colours must match
  exactly and what glows.
- A written brief is enough. Ask for a concept card if you are still exploring.

### Plan the joints with the animation in mind

An animation can only turn what has a joint. Tell the model skill which moves you want before it
plans, so it joints every part that should move: hips, knees and ankles for walking; one joint per
neck segment plus a head joint; a jaw hinged at the back of the mouth; one joint per tail link;
shoulder, elbow and wrist for a wing that folds. For a blink, plan an eyelid part over each eye and
a brow part above it. Eyes painted into the face are never animated.

### Answer the brief

- Give any fixed timings and identify parts that must stay still. For recipe motion include weight, trigger and desired effects, including “none”.
- For a walk, know the speed and stride you want, or accept the defaults.
- "I don't know" is a fine answer: Claude takes the default and marks it.
- A link to a video of a similar move helps. Claude takes the beat timings from it.

### Approve plans on purpose

Only an explicit yes moves either skill past a gate. Praise of one part is not a yes. If something
is wrong, say what to change; the plan or brief is redone and shown again for a new yes. Keep the
approved plan so the next build repeats it.

### Revise one feature

Name the change and keep earlier decisions fixed. Recheck the downstream work it affects. Moving a hinge can change clearance and framing. Changing the soundtrack alone should preserve both.

### What to check in Studio

- **Model viewer place:** press Play. The Output prints `[Name] N exact meshes, 0 box stand-ins, T
  triangles, S studs`. Any box stand-in is named with its reason. The model should face the spawn.
- **Triangles:** each stud adds 12 triangles. A fully studded 15-stud creature is about 40,000.
  Many studded models on one screen cost a phone more than one hero model.
- **AliveKit (first run):** no errors and no `AliveKit:` warnings; the model stands on the floor
  facing the camera; the whole body hops with the limbs attached; the blink works; feet stay
  planted on the walk. Then run the phone test in
  `skills/flowrpotdevs-animation/references/alivekit.md` before trusting the cap of 8 fully animated
  creatures.
- **Clips:** test with a temporary id from `AnimationClipProvider:RegisterAnimationClip` (Studio
  only) and wait for `Length > 0`. Upload them yourself for the live game.
- **Phone size:** watch each animation at true speed with the creature about 80 to 150 px tall.

## 6. Common mistakes and how to fix them

| Problem | Why it happens | Fix |
|---|---|---|
| Claude asks questions instead of animating | The animation skill never animates from a vague prompt | Answer the brief, say "I don't know" for defaults, or accept the offered shortcut |
| A part cannot move | It has no joint, or is in `notJointed` | Add the joint in the model's plan and rebuild. The animation skill will not fake it by moving a neighbour |
| `make_action.py` stops with "no ranges.md" | The clean ranges were never measured | Ask Claude to measure the ranges first (`references/built-model.md`) |
| The motion is clean but too small to see | The joint's clean range is tight | Ask for the rig change Claude lists, with its numbers. Never push a joint past its clean range |
| The report says the clip check was not run | No clip adapter was given with `--clip` | Have Claude write an adapter for the model. A check that did not run is not a pass |
| The creature looks stiff or robotic | One clip, or loops on the same period | Use the layer stack: separate loops on periods that share no factor, chains that lag, holds that drift |
| Feet slide on a walk | The gait runs on time, not distance | Use AliveKit's pinned-foot walk, or keep walk speed equal to stride divided by period |
| AliveKit joints do not move | An Animator in the model overwrites `Motor6D.Transform` | Remove the Animator for the AliveKit route. While a baked clip plays on the same model, unregister the kit and register it again after |
| No blink | The eyes are painted into the face | Plan eyelid parts in the model, or accept no blink |
| Colours are slightly off | The reference was pasted into the chat | Save the image to disk and run `palette` |
| A single GLB or OBJ will not load | The model skill needs a part spec | Plan the model from pictures of it instead |
| The voxel model is too heavy for Roblox | The voxel look is about 48,000 raw triangles for a 16-stud creature, with no low-poly bake yet | Use the stud look for the game, or the voxel look for renders |
| Waiting for Claude to upload | The skills never upload or publish | Upload clips and assets yourself under the experience's owner |

## 7. Where to read more

- Model skill: [README](skills/flowrpotdevs-model/README.md),
  [SKILL.md](skills/flowrpotdevs-model/SKILL.md), the rig contract in
  [references/rig.md](skills/flowrpotdevs-model/references/rig.md).
- Animation skill: [README](skills/flowrpotdevs-animation/README.md),
  [HOW-IT-WORKS.md](skills/flowrpotdevs-animation/HOW-IT-WORKS.md),
  [SKILL.md](skills/flowrpotdevs-animation/SKILL.md), and what is built and what is not in the
  table at the end of `SKILL.md`.
- [UI prompts and setup](skills/flowrpotdevs-ui/README.md), [screen studies](skills/flowrpotdevs-ui/references/screens.md) and [sprite and nine-slice measurements](skills/flowrpotdevs-ui/references/ui-packs.md).
