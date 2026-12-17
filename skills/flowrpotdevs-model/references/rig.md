# The rig, as data: what an animation tool can count on

Every model this skill makes carries its rig as plain data, so an animation tool can move any
model without knowing it. The tool finds bones by role and side, then turns each one about its
axis. Nothing in the model is hard-wired to a species.

Who writes `rig.json`, all from the same function, `studkit.rig_manifest`:

| Command | Writes |
|---|---|
| `plan` | `plan-out/rig.json`, plus a "Rig for animation" section in `plan.md` |
| `stud` / `all` | `OUT/rig.json`, next to `model.json` |
| `voxel` | `OUT/rig.json`, plus an armature in the `.blend` built from it |

## 1. The rules

- **A bone is a joint.** Every joint in `model.json` becomes one bone, and so does `Root`, which
  carries every part no joint drives. A bone carries its joint's part and every child part that
  has no joint of its own.
- **Turning a bone.** A bone turns about its `axis` through its `pivot`, in degrees, by the
  right-hand rule.
  - The angle is measured from the as-built pose, which is 0.
  - `restDegrees` is the pose the game shows at rest. `openDegrees` is the peak of the reveal.
- **Children turn with their parent.** A knee bone under a hip bone swings with the hip. A jaw
  under the last neck bone swings with the neck.
- **Coordinates are Roblox studs:** +Y up, +Z the model's front, +X the model's left. Pivots and
  axes are in the as-built pose.
- **In Blender:** (x, y, z) becomes (x, -z, y). The voxel scene's armature puts each bone's head
  on its pivot and its Y axis along the joint axis. Turning a pose bone about its local Y
  (`rotation_mode` AXIS_ANGLE, axis 0, 1, 0) is the same as turning the joint.

## 2. rig.json

```json
{
  "format": "flowrpot-rig/1",
  "model": "Anvilwing",
  "bones": [
    {"name": "Root", "role": "root", "side": "", "chain": 0, "segment": 0, "joint": null, "parent": null,
     "pivot": [0, 0, -2.45], "axis": [0, 1, 0], "parts": ["P01", "..."], "mirror": null},
    {"name": "Wing.L", "role": "wing", "side": "L", "chain": 1, "segment": 1, "joint": "P90",
     "jointPartName": "Wing arm spar L", "parent": "Root", "pivot": [2.5, 8.4, 0.25],
     "axis": [0, 0.958, 0.287], "restDegrees": 76, "openDegrees": 15, "parts": ["P90", "..."], "mirror": "Wing.R"}
  ],
  "clips": {
    "reveal": {"interpolation": "smoothstep between keys", "seconds": 2.7,
               "tracks": {"Wing.L": [[0, 76], [0.3, 76], [0.9, 15], [2.1, 15], [2.7, 76]]}},
    "idle": {"interpolation": "sine: base + amplitude * sin(2 pi t / period + phase)",
             "tracks": {"Tail": {"base": 0, "amplitude": 6, "periodSeconds": 3.0, "phaseDegrees": 0}}}
  },
  "notJointed": {"leg": ["Fore upper leg L", "..."], "neck": ["Neck base", "..."]},
  "summary": "4 moving bones under Root: ... Movable-looking parts with no joint yet: ..."
}
```

**The bone fields:**

| Field | Meaning |
|---|---|
| `name` | Unique. Written `Role[chain][.Side][.segment]`, for example `Wing.L`, `Jaw`, `Neck.2`, `Leg1.L.1` (front leg, hip) or `Leg2.R.2` (back leg, knee), unless the plan names the bone |
| `role` | What it is, for code that picks bones (below) |
| `side` | `L`, `R` or empty. Read from the name (`L`/`R`/left/right), else from the pivot's x (+X is L) |
| `chain`, `segment` | Bones of one role and side linked parent to child form a chain. Chains are numbered front to back; segments run from the root of the chain outward. A tail of five joints is `Tail.1` to `Tail.5`, all chain 1 |
| `mirror` | The bone with the same role, chain and segment on the other side |
| `parts` | The part ids this bone moves directly. Its child bones move theirs |

**The clips** describe what the model already does: the reveal as keys, the idle as sines. An
animation tool adds its own clips in the same shape: per bone, a list of `[seconds, degrees]`.

**`notJointed`** lists parts whose names say they could move (legs, arms, neck, head, ears,
eyelids, tail, wings, fins, antennae) but that no joint drives. Decorations that ride on a limb
(plates, shields, glow seams, spikes, scales) are left out. An animation cannot move a listed
part until the plan gives it a joint, so read this list at the plan stage.

## 3. Roles

A bone's role comes from the plan (`"role"` on the joint) or, failing that, from the name of its
joint part. If that name says nothing, the most common role among the parts it carries wins. Names
are split into words, and a word that starts with one of these keys counts. The first role that
matches wins:

| Role | Keys |
|---|---|
| eyelid | eyelid, lid, blink |
| jaw | jaw, mandible |
| eye | eye, pupil, iris |
| wing | wing |
| tail | tail |
| neck | neck |
| head | head, skull, snout, muzzle, crest, horn |
| leg | leg, thigh, shin, knee, hip, foot, feet, paw, hoof, ankle, toe |
| arm | arm, forearm, shoulder, elbow, hand, wrist, finger |
| ear | ear |
| fin | fin, flipper |
| antenna | antenna, feeler |
| body | anything else |

## 4. Planning a model that can be animated

Use the [animation handoff](animation-handoff.md) for named motions. It covers the planned socket, swept geometry clearance and contact path checks on the bake.

An animation can only turn what has a joint. Give every part that should move its own joint in
the plan, even when the reveal leaves it still (`rest` = `open` = 0):

- **Walking legs:** use a hip at the load-bearing socket, a knee at the turning centre of the two segments, and a levelling ankle. Mark the sole pin and the limiting toe and heel corners. A rigid-shank waddle still needs a levelling ankle and an outside-edge pin.
- **Neck and head:** one joint per neck segment, each a child of the one before, and a head joint
  under the last. Parent the jaw, eyes and horns to the head, so they move with it.
- **Jaw:** hinged at the back of the mouth, about x.
- **Blink:** an eyelid part over each eye, hinged at its top edge. A glowing eye with no lid
  cannot blink.
- **Wings:** a shoulder joint, plus an elbow or wrist joint for a fold.
- **Tail:** one joint per link, each a child of the one before.

Then:
- Use `mirror` in the plan, so the right side gets its joint and its bone name automatically.
- Set `role` or `bone` on a joint only when the name would not say it. Clear role keywords in the
  part names are enough.
- Check `plan.md`'s "Rig for animation" section before showing the plan. An empty `notJointed`
  list means everything that looks movable can move.

Joints between parts change the build as well as the animation:
- **The clip check** sweeps every joint through its reveal and idle. A joint whose reveal and idle
  are both 0 is checked only as built, so the animation tool must clip-check its own poses.
- **The voxel look** makes a separate mesh and rounding group for every joint. Each joint leaves a
  seam where its group meets the next, as the real hinge would.

## 5. What is not built yet

- **Roblox.** The viewer place poses parts from the same joint data, but plays only the reveal
  and the idle. It has no Motor6D rig and does not load clips.
- **Blender to Roblox.** The voxel armature has not been exported to Roblox (FBX or a skinned
  MeshPart).

Both belong to the animation skill. This skill hands over the data and the armature it needs.
