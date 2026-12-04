# Animation handoff

Use this when a model is requested to walk, stomp, turn, look, flap, blink, or perform another named action. The model owner defines the required joints and proves that the baked geometry can make the move. The animation owner fits the motion to that model version and tests it at the intended camera.

## Plan the move with the model

1. Write down the motion and pick the load, passing or peak, and contact poses before placing joints. A standing model and a reveal can leave every walking hinge untested.
2. In the front and side diagrams, mark the **parent, socket in studs, signed axis, moving mesh and intended angle envelope** for each required hinge. Put sockets where the two moving surfaces can stay joined through the full arc. Parent the cosmetic pieces and glow to the part they ride. Use two oriented bones at the same socket for an independent pitch and yaw requirement. Mirror the geometry and prove the signs on both sides.
3. For a sagittal articulated walk, connect hip → knee → levelling ankle. For simple vertical shanks, an ankle-line knee socket is a starting point. Compare it with the actual ankle and sole paths. An exterior crease can open without clipping and still drive the paw below the floor. Reserve room under the hip plates and around the calf and ankle. Use local cap faces as needed to keep the joint readable when bent.
4. For a rigid-shank waddle, give each shank a hip and a levelling ankle. Record `footDrop`, `soleHalfWidth` and `soleZ` from the baked sole, and pin the outside sole edge in the rolling stance. Record every support patch for fist- or tail-supported creatures. A support with no swing can hold an idle and needs its own locomotion design before it becomes a walking foot.
5. For a head look, choose yaw and pitch through the intended neck or head socket and keep the face below those hinges in the hierarchy. For a flap, put the hinge at the membrane root and check that both wing tips move in the requested direction. For a blink, plan separate lid meshes and their pivots. A rig needs the joints for the requested actions and body plan.

## Measured delivery

Ship the final `rig.json`, `ranges.md`, the baked rig, the handoff JSON and the proof files together. When exporting a Roblox setup, use the same parent names, pivots, directions and origin as the baked model. Keep the report from the target runtime when available. Blender uses (x, −z, y) for Roblox (x, y, z), with the Blender bone's local Y along the signed joint axis.

- Sweep each required hinge independently in both requested directions and record the clean range (≤2 visible pokes), usable range (≤12), sign and starting pose. Pose the real baked joints together for each required action. Record overlap on every key with the model's own collision adapter or equivalent baked geometry check. A wider usable limit must be chosen for the shot and its evidence recorded.
- For locomotion, use at least two complete gait cycles. Sample intentional support state every key. Export stance from the gait solver's state or tag support during blocking. The checker requires a supporting foot every frame, two touchdowns and at least one complete swing per foot. Follow the actual baked foot's pin and sole corners in world space from support through liftoff, passing and touchdown. A low paw can be swinging. Check the floor through the entire phase, including the edge of a tilted sole.
- For a stomp, build a separate support and lift probe. Check the acting sole rises while the support soles hold, then check impact against the floor. For a turn, measure hip yaw or the explicit alternative step strategy. The walk probe below is straight travel toward Roblox +Z.
- Watch the proof at intended speed and framing. Geometry, plant and direction checks can pass while the foot is hidden by a shell or unreadable in the shot.

### Handoff JSON

Create one file per move. The sockets and signed axes come from the approved plan or measured connection design. Keep those expectations when the baked rig is produced, so a shifted joint or reversed axis fails comparison.

```json
{
  "format": "flowrpot-animation-handoff/1",
  "motion": "nod",
  "maxVisiblePokes": 2,
  "joints": [
    {
      "bone": "Head.01",
      "parent": "Root",
      "role": "head",
      "socket": [0, 4.9, 1],
      "axis": [1, 0, 0],
      "positive": "nose down",
      "negative": "nose up",
      "sweep": [-10, 15],
      "minimumDegrees": 5
    }
  ]
}
```

- A `plan` check can run before measuring the sweep. For a `bake` check, set `sweep` to the measured allowed absolute degree interval for the submitted take. The machine report records whether every used sample stayed inside it. Preserve the separate clean and usable rows in `ranges.md`. `minimumDegrees` sets the minimum observed angular span. Set it above zero on a required moving joint for each non-walk probe.
- For `motion: "walk"`, add `walk` with `mode` `articulated` or `rigid`, `contactCount` from the motion brief, optional `floorY` (default 0), and `contacts`. Each contact is `{"name":"LF","chain":["Hip.L","Knee.L","Ankle.L"],"pin":[2,0,3],"sole":[[1.7,0,2.6],[2.3,0,2.6],[2.3,0,3.4],[1.7,0,3.4]]}`. Include every walking foot, exact bone names, the baked pin and the sole's limiting corners in global bind coordinates. The rigid contact chain is hip → ankle. For voxel builds sample the outer corners of the foot cells, including any protruding heel or toe.
- Default walk limits are 0.08 studs maximum stance drift, 0.08 maximum rearward swing travel, 0.05 maximum floor penetration and 0.05 maximum stance lift. Every complete swing needs at least 0.10 studs forward progress and 0.05 studs lift. Set a more useful scale-appropriate target under `walk.limits` using keys `slide`, `backtrack`, `sink`, `stanceLift`, `forward` and `swingLift`.
- Pose data contains `frames` with increasing `t` and absolute bone `angles` in degrees. A walk frame also contains a flat row-major 4×4 `body` matrix and a `stance` object with a boolean for each contact name. The checker applies the bones then the body to the authored foot geometry. It measures backtracking from the previous forward-most pin position, including touchdown. It reports the smallest forward reach and lift among the complete swings.
- Overlap evidence is `{"checkedFrames":73,"worstVisiblePokes":9,"rigSha256":"…","framesSha256":"…"}`. Write it from the same posed-geometry sampler that produced the counts. Use the SHA-256 of the exact rig and frames files. Re-sample and re-hash when either changes. The checker verifies coverage and file identity. The model's adapter does the geometry test.

### Run the checks

```text
python scripts/rig_handoff.py plan rig.json animation-handoff.json
blender -b model.blend --python-exit-code 2 --python scripts/rig_handoff.py -- blender-binds --out bindings.json
python scripts/rig_handoff.py bake rig.json animation-handoff.json --bindings bindings.json --frames frames.json --clearance overlap.json --out handoff-report.json
```

The Blender step uses the file's armature bind transforms and leaves the file open read-only. Add `--armature NAME` for a file with multiple armatures. The checker compares sockets within 0.05 studs and signed axes within 2°. It validates one request at a time and records the scope it checked. A non-walk machine pass covers joints, angular travel and overlap. The stomp support and impact, turn path, and phone playback need their own proof. Use the animation skill's phone preflight for screen-space clearance and impact. For an older build without a handoff, recover and label the planned connections and run the same probes before claiming support. Route missing joints, wrong sockets, shell collisions or failed contact paths to the model owner with the failing bone and sample.
