# Flowrpot Cinematics 1.0

Direct a reveal from a model, reference or written idea. Install this folder on its own or alongside Flowrpot Model and Animation. The Python example needs Python 3.10+ with no extra packages. The optional Luau module needs a host controller and scene.

> Reveal my brass box as a tiny observatory in two seconds. Keep the camera still. Let the stars appear when the lid reaches its stop. One quiet click, no particles. End on the inventory pose.

Run from the skill folder, using an unused output path.

```sh
python scripts/timeline.py assets/reveal.json --out shot.json
```

[The sample](assets/reveal.json) holds the box closed until 0.25 s and reaches the stop at 0.75 s. The compiled beat is at 0.375 of the shot and 0.5625 s in the 1.5 s replay. Each beat combines all cues for that instant. Use any beat names, directions and durations that fit the brief. Keep the opening at zero and the last beat at the shot duration.

## Connect a real animation

Use the same model name as the rig. For the matching lid example from the animation skill, add `"clip": "Unseal"` and `"bones": ["Lid"]` at the top level in a copy named `linked.json`. Replace `"t": 0.75` with `"marker": "Open"` in the third beat. Use explicit times for repeated marker names.

```sh
python scripts/timeline.py linked.json --rig rig.json --action take01/action.json --out linked-shot.json
```

The checker requires matching clip length and model names when linked. It checks bone names against a supplied rig. Verify the model revision, joint bindings, contacts and framing separately.

## Play in a project

Bring the compiled data into your project as a Luau table. Require [RevealClock](scripts/RevealClock.luau) from its installed location. Supply non-yielding callbacks for your actors and camera, one-off cues and cleanup.

```luau
local playback = RevealClock(plan, {isRepeat = false, reducedMotion = false},
    drawScene, playCue, restoreScene)
playback.update(0)
-- From the host update loop call playback.update(elapsedSeconds).
-- Call playback.stop() on skip or replacement.
```

`drawScene(k, reduced)` samples the tracks, including the final pose at 1. `playCue(beat)` receives each crossed beat once. `restoreScene(reason)` must disconnect the update and release scene resources. Reduced motion draws the end state without crossing cues. The module schedules callbacks. You supply the models, animation, set, camera curves and actual sound or effects. See [SKILL.md](SKILL.md) for the directing and review workflow.
