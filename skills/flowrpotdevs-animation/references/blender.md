# Blender: armature, keys, export

> Rules marked [measured] were measured in Blender 5.2.2 headless by this skill's authors; the test
> scripts are not shipped yet. [SL] marks facts measured or cited by scenario-labs/skills (MIT).
> Nothing here has been run in Studio.

## The hinge convention (settled)

`rig.json` is the contract: an explicit pivot and axis per bone, Roblox studs, +Y up, +Z front,
+X the model's left, right-hand rule, degrees from the as-built pose. Each tool converts at its own
boundary; no armature is rebuilt to change convention.

**`rig.json` to this skill's bone.** CNV maps Roblox (x, y, z) to Blender (x, -z, y).

```
X = normalize(axis)                                   # the hinge axis
d = next_pivot - pivot                                # child bone's pivot, else the part's far end
Y = normalize(d - (d . X) X)                          # toward the next pivot, square to X
Z = X x Y
F = frame(origin = pivot, X, Y, Z)                    # Roblox space
edit_bone.matrix = CNV @ F;  bone length = |d|        # head on the pivot, tail toward the next pivot
pose: rotation_euler.x = radians(angle)               # one number per key
```

**A model-skill voxel armature** keeps each bone's head on its pivot and its local **Y along the
joint axis** (pose `AXIS_ANGLE`, axis (0, 1, 0)). Do not rebuild it. Read its bones and convert:

```
pivot  = INV_CNV(bone.head_local)       # INV_CNV: Blender (x, y, z) -> Roblox (x, z, -y)
axis   = INV_CNV(bone Y axis)           # bone.matrix_local column 1
angle  = the AXIS_ANGLE angle about local Y, unchanged (same world axis, same sign)
F      = built from pivot and axis as above
any full rotation: T_ours = K T_theirs K^-1,  K = F_ours^-1 F_theirs
```

Check one joint end to end (rig.json, our bone, their bone, the Roblox replay) before trusting a
whole armature: the same angle must put the child part in the same place within 1e-4 studs.

## Hard rules [measured unless marked]

**Rig**
- One bone per joint, `eb.matrix = CNV @ F` as above. Rest = all angles 0. Mirror by negating the
  axis.
- One mesh per moving group, `parent_type = "BONE"`, `matrix_parent_inverse = (arm.matrix_world @
  bone.matrix_local @ Translation((0, bone.length, 0))).inverted()` (without it parts jump 14.75
  studs, because a child hangs off the bone tail). Armature object at identity.
- Joint audit first: sweep each joint; a model's "wing" hinge may sweep fore and aft and not flap,
  and finger hinges, eyelids and brow hinges are often missing. A second hinge is a parent bone at
  the same pivot, folded at export: T = T_A K T_B K^-1, K = F_A^-1 F_B.
- Joint placement [SL, cited]: pivot at the centre of the moving volume, pre-bend 1-3 deg, one
  local hinge axis per joint, IK target unparented from its chain, switches exactly 0 or 1. A
  one-value finger fold: a Transformation constraint mapping control scale 0..1 to rotation 90..0
  with extrapolation, not a driver.

**Keys**
- Hinge: `XYZ` Euler, index 0, unwrapped. Free joint: `QUATERNION`, each key through
  `make_compatible(previous)` so signs match.
- Write keys straight into F-curves; set interpolation, easing, handles and `back = 1.70158` on
  every key (`add()` leaves back at 0). Re-fetch keys after `fc.update()`.
- An Action overwrites only the channels it keys: `reset_pose` before authoring, sampling,
  rendering and saving. Export only joints leaving identity (1e-5). `use_fake_user = True` on every
  Action and copy.
- Block in `CONSTANT`, then spline, retime and offset. Never convert whole blocking to Bezier: key
  all controls on every pose and copy each pose to the end of its hold (pillars), spline the body
  only; naive splining drifted 84% of the next move into the hold, pillars 0.0 [SL,
  measured]. Do not pillar a contact inside continuous motion (landing speed fell from 0.101 to 0.007 m a frame) [SL, measured].
- Handles on keys 0, 4, 4, 0: AUTO_CLAMPED no overshoot, AUTO overshoots 25%, VECTOR none. A
  planted heel slipped 0.0 with VECTOR against 5.8 cm with AUTO_CLAMPED [SL, measured].

**Loops and timing**
- Keys on frames 0 and N equal; a Cycles modifier (`REPEAT`) on every curve; chain lag = key shift
  (fingers 3, 4, 5 frames); bake a copy to per-frame `LINEAR` keys. Gates: seam jump under 0.01
  deg, roughness under 1.05. Render frames 0 to N-1.
- No Noise modifier in loops (it breaks the seam); add whole-cycle sines after the bake (1, 2 and
  3 cycles at 1.6, 0.9 and 0.5 deg).
- 30 keys a second; 60 when the linear-rebuild error passes 0.25 deg (acceleration over 1,800
  deg/s^2). A flap rebuilt to 0.36 deg at 30 and 0.09 at 60. Six decimals.
- Set fps to 30 (factory default 24); clips start at frame 0; seeds and markers live in the clip
  spec, so a scripted clip is reproducible.

**Constraints and layers**
- IK as scaffolding: shin tail on the ankle pivot (0.001 studs), `chain_count = 2`, `use_tail =
  True`, `lock_ik_y` and `lock_ik_z` on hip and knee, a keyed 20 deg knee hint; bake, then delete.
- Bake the seen pose (`convert_space` POSE to LOCAL), keep the X angle, fail above 0.5 deg off the
  hinge. Never `anim_utils.bake_action` (192 curves against 9). Roblox reads channels, not
  constraints.
- Preview layers as NLA `REPLACE` strips, `extrapolation = "NOTHING"`, active Action cleared,
  influence keyed at the strip start; quaternion channels use Combine, never Add.

**Checks**
- Cameras from the whole clip's bounds, margin 1.10, Workbench 480 x 360. GIF at 50 fps or MP4
  (30 fps GIFs play unevenly). Judge from sheets, ghosts, trails and silhouettes.
- `score.json` per clip: speed, acceleration, seam, pops, spacing, foot slide under 0.05 studs per
  stance; export the implied body speed.
- Knee and elbow pops [SL, measured on planted faults]: extension ratio under 0.99 while bent
  (above 1.0 is stretch), rotation flips over 180 deg or quaternion sign flips, slip under 1 mm.
  Gravity at 24 fps is 0.01703 m a frame squared: fit a parabola to a fall and report the ratio.

## Pipeline

`rig.json` (with any added joints) -> `rig.blend` (assert nothing moved, 1e-4) -> one Action per
clip from a clip spec (pose table, offsets, seeds, markers, owned joints) -> bake a copy at 30 or
60 keys a second plus wobble -> verify (gates, sheets, ghosts, trails, silhouettes, GIF) -> export
`<clip>.clip.json` and replay it in numpy against Blender (gate 1e-3 studs) -> a Luau builder makes
the Motor6Ds and KeyframeSequences (run by whoever owns Studio).

## API facts, Blender 4.4-5.2

`action.fcurves`, `action.groups` and `action.id_root` are gone in 5.2; one layer, one strip per
Action; F-curves live in a channelbag reached through a slot. Working in 5.2.2:

```python
from bpy_extras import anim_utils
act = bpy.data.actions.new("Flap"); act.use_fake_user = True
slot = act.slots.new(id_type="OBJECT", name=ob.name)
ad = ob.animation_data or ob.animation_data_create()
ad.action = act; ad.action_slot = slot
bag = anim_utils.action_ensure_channelbag_for_slot(act, slot)
fc = bag.fcurves.ensure('pose.bones["P90"].rotation_euler', index=0, group_name="P90")
fc.keyframe_points.add(3)
fc.keyframe_points.foreach_set("co", [0, 0.61, 12, -0.70, 30, 0.61])
m = fc.modifiers.new("CYCLES"); m.mode_before = m.mode_after = "REPEAT"
fc.update()
```

Read with `anim_utils.action_get_channelbag_for_slot(act, act.slots[0]).fcurves`.
`render.opengl` fails headless: render with `BLENDER_WORKBENCH`.

## Export maths

```
bone rest = CNV * F          C0 = W0^-1 * F          C1 = W1^-1 * F
Part1.CFrame = Part0.CFrame * C0 * Transform * C1^-1
Transform = pose_bone.matrix_basis (FK) = convert_space(POSE -> LOCAL) (constraints)
hinge: Transform = CFrame.Angles(theta, 0, 0)
CFrame.new(x, y, z, R00, R01, R02, R10, R11, R12, R20, R21, R22)
```

W0, W1 are the rest CFrames of Part0 and Part1. Send 12 numbers, never Euler triples. Replay
error against Blender: 1.3e-05 [measured]. With the bone's rest frame on the joint frame, the
Roblox Pose CFrame equals the bone's `matrix_basis`, so this clip JSON beats FBX, glTF and the
add-ons for a rigid Motor6D rig. If FBX is ever needed [SL, cited]: armature only, scale 1, leaf
bones off, NLA and All Actions off, Force Start/End Keying, Simplify 0. SL's own bridge sends the
bone's local `matrix_basis` straight to the Roblox pose and maps world (x, y, z) to (-x, z, y),
worst tail error 0.0002 studs [SL, measured]; it uses a different frame from our CNV, so never mix
the two in one export.

## Unverified

- Everything in Studio: the Luau builder, playback, loop wrap, markers, layering.
- Roblox pose interpolation; CubicV2 against Blender `CUBIC` (so bake, and export no easing).
- FBX and glTF import of this rig; CurveAnimation.
- A four-leg IK walk; gate values from more than one clip.
- The flap hinge, lids and joint folding on a real model; the voxel-armature conversion above.
- Blender API pages were unreachable; nothing was run on 4.4-5.1.
