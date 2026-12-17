# Exact timing and held poses

Use this path for explicit timing, unusual verbs, mechanical motion, stillness or a different key rate. Keep a short motion brief covering the requested pose, trigger, rate, contacts, framing, effects and playback. Confirm it with the rig sheet before generating motion. Keep a requested freeze completely still. Disable competing idle, blink and procedural layers on affected parts during playback.

For example, a person asks for a brass box that waits six frames, opens by frame 18 and stays open until frame 48. No bounce, face or effects. Use the actual hinge name and measured range from their model. Here the as-built pose is closed.

```json
{
  "name": "Unseal", "fps": 24, "endFrame": 48, "mode": "hold",
  "tracks": {"Lid": [[0, 0], [6, 0], [18, 65]]},
  "markers": [{"name": "Open", "frame": 18}]
}
```

Save as `motion.json` and choose a fresh output folder.

```sh
python scripts/custom_motion.py motion.json --rig rig.json --ranges ranges.md --out take01
```

- Use a [measured range table](built-model.md) with columns `Bone | Clean | Pose`, e.g. `Lid | 0 to 70 | rest`. Narrow to any smaller handoff limits first. Specify absolute hinge degrees including rest, in increasing integer frames from zero. Only key the bones intended to move. This exporter never widens limits or adds automatic follow-through.
- Interpolation is linear between keys. Shape easing with intermediate keys. Repeat a value to hold. Each track holds its last value through the inclusive end frame. A loop must return to its starting angle. Check seam velocity by eye. For a hold beyond the clip, keep the pose in the playback controller until released.
- The tool writes `Clip.rbxmx` and `action.json`. As in the recipe exporter, verify the root part and child names, Motor6D local X binding, and rest pose in the destination. Pass `--setup ModelSetup.luau` for the supported setup format. Check every binding in the file before playback. Root travel, scale changes, audio and effects belong to separate tracks.
- Check combined poses for overlap, contacts, angular jumps, and readability at playback speed. Individual ranges cannot establish collision safety. Hand the exact duration and named markers to cinematics. Here the hinge reaches 65° at 0.75 seconds and the shot ends at 2 seconds.
