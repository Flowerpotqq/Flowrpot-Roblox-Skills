# Flowrpot Roblox Skills

Build a Roblox model, animate its joints and direct a reveal around the moment it moves. Design the interface players use to browse and equip it. Install any combination of the four skills. Describe the result in your own words, supply a reference, or start with an existing rig. Name the details to preserve and anything to leave out.

| Skill | What you can direct | Download |
|---|---|---|
| [Model 1.4](skills/flowrpotdevs-model/) | Shape, scale, palette, smooth parts, molded studs, painted voxels, joints and approval views | [Model .skill](https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills/releases/download/model-v1.4/flowrpotdevs-model-1.4.skill) |
| [Animation 1.4](skills/flowrpotdevs-animation/) | Character gestures, walks, loops, frame-accurate hinge motion, holds and contact markers | [Animation .skill](https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills/releases/download/animation-v1.4/flowrpotdevs-animation-1.4.skill) |
| [Cinematics 1.0](skills/flowrpotdevs-cinematics/) | Grand reveals, quiet showcases, camera paths, staged effects, repeat timing and exits | [Cinematics .skill](https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills/releases/download/cinematics-v1.0/flowrpotdevs-cinematics-1.0.skill) |
| [UI 1.0](skills/flowrpotdevs-ui/) | HUDs, shops, inventories, responsive layouts and interaction states from a screenshot or brief | [UI .skill](https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills/releases/download/ui-v1.0/flowrpotdevs-ui-1.0.skill) |

## Try a model, animation and reveal

> Make a smooth brass observatory box from my description. No face, studs or dust. Give it one lid hinge. Show me the model plan before building. Animate the lid opening from frame 6 to frame 18 at 24 fps and hold through frame 48. Reveal a miniature night sky with a single latch click at the stop. Keep the camera locked and finish on the inventory pose.

The [custom motion example](skills/flowrpotdevs-animation/references/custom-motion.md) and the [cinematic example](skills/flowrpotdevs-cinematics/README.md) use the same contact. Change the marker time once and rebuild the linked shot to carry that timing into the reveal.

## Start at any stage

- **Model only** — “Design a four-eyed voxel moth in pale green and gold. Show the wing clearance and a phone-size preview. Stop at the plan.”
- **Animation only** — “Use my rig and measured ranges. Animate just the left antenna tapping twice. Keep the body frozen and add no effects.”
- **Cinematics only** — “Storyboard a five-second grand entrance for my clockwork stag. Its antlers wind the tower clock. Keep the last second still. Include a reduced-motion version.”
- **UI only** — “Use my reference for the panel shapes and keep the existing inventory logic. Show a phone and desktop version with a long item name, an unavailable item and a controller focus ring.”

## Install

Copy the desired folder from [skills](skills/) into `~/.claude/skills/` for Claude Code or `~/.codex/skills/` for Codex. Keep the folder name and its contents together. For clients supporting skill uploads, use the individual files above or browse [all releases](https://github.com/Flowerpotqq/Flowrpot-Roblox-Skills/releases).

See the [creator guide](GUIDE.md) for dependencies, prompts, rig checks and troubleshooting. Scripts run locally. Rendering needs Blender, and Roblox playback needs integration and testing in your own project. These skills do not publish games or upload assets.

## License

[MIT](LICENSE). Keep the copyright and license notice when sharing. Animation also includes [third-party notices](skills/flowrpotdevs-animation/THIRD-PARTY-NOTICES.md).
