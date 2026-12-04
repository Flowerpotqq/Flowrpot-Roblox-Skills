# The rig as data: `rig.json` (format `flowrpot-rig/1`)

`rig.json` is the contract between a model and every animation tool. Each bone carries its own
pivot and axis, so a tool can move any model without knowing its species. Each tool converts at its
own boundary (Blender: `blender.md`; Roblox: `roblox.md`); no tool rebuilds the rig to change
convention. A model that comes without one gets one written from its joints, and shown, before the
brief is checked against it.

## Rules

- **A bone is one hinge.** Every joint becomes one bone, and so does `Root`, which carries every
  part no joint drives. A bone carries its joint's part and every child part with no joint of its
  own. A joint that must turn two ways (a wing root that beats and sweeps, a neck that pitches and
  yaws) is **two bones at one pivot**, parent and child.
- **Turning a bone:** about its `axis` through its `pivot`, in degrees, by the right-hand rule,
  measured from the as-built pose (0). `restDegrees` is the pose the game shows at rest;
  `openDegrees` the peak of the model's reveal.
- **Children turn with their parent.** A knee under a hip swings with the hip; a jaw under the last
  neck bone swings with the neck.
- **Coordinates are Roblox studs:** +Y up, +Z the model's front, +X the model's left. Pivots and
  axes are in the as-built pose.

```json
{
  "format": "flowrpot-rig/1",
  "model": "ExampleDragon",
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

| Field | Meaning |
|---|---|
| `name` | Unique: `Role[chain][.Side][.segment]`, e.g. `Wing.L`, `Jaw`, `Neck.2`, `Leg1.L.1` (front leg, hip), `Leg2.R.2` (back leg, knee) |
| `role` | What it is, for code that picks bones (table below) |
| `side` | `L`, `R` or empty; from the name, else from the pivot's x (+X is L) |
| `chain`, `segment` | Bones of one role and side linked parent to child form a chain, numbered front to back; segments run from the chain's root outward (`Tail.1` to `Tail.5`) |
| `mirror` | The bone with the same role, chain and segment on the other side |
| `parts` | The part ids this bone moves directly; child bones move theirs |
| `clips` | What the model already does: keys as `[seconds, degrees]` per bone, idles as sines. New clips use the same shape |
| `planLimits` | The plan's trial limits (`trialDegrees`), or `"control": "scale"` with a `scaleRange` for a bone that scales instead of turning (a cheek puff): no hinge, the Motor6D only places the pivot, the axis is a placeholder; driven in code on the part's size (1.3, from the stud builds) |
| `sockets` | Named attachments for effects (`MuzzleVFX`): a parent bone, a point and a forward direction |
| `notJointed` | Parts whose names say they could move (legs, arms, neck, head, ears, eyelids, tail, wings, fins, antennae) but that no joint drives; decorations riding on a limb are left out. Nothing listed can be animated until it gets a joint |

## Roles

From the joint's `role` if set, else from the joint part's name, else the most common role among
its parts. A name word starting with a key counts; the first match wins: eyelid (eyelid, lid,
blink), jaw (jaw, mandible), eye (eye, pupil, iris), wing, tail, neck, head (head, skull, snout,
muzzle, crest, horn), leg (leg, thigh, shin, knee, hip, foot, feet, paw, hoof, ankle, toe), arm
(arm, forearm, shoulder, elbow, hand, wrist, finger), ear, fin (fin, flipper), antenna (antenna,
feeler); anything else is body.

## What a model needs to be animatable

Give every part that should move its own joint, even when it is still at rest (`rest` = `open` = 0):

- **Legs:** a hip at the top of the upper leg, a knee at the top of the lower leg; the foot a child
  of the lower leg or on its own ankle.
- **Neck and head:** one joint per neck segment, each a child of the one before, and a head joint
  under the last; jaw, eyes and horns parented to the head.
- **Jaw:** hinged at the back of the mouth, about x.
- **Blink:** an eyelid part over each eye, hinged at its top edge, and a brow part above it. A
  glowing eye with no lid cannot blink.
- **Wings:** a shoulder (two bones if it beats and sweeps), plus elbow and wrist for a fold.
- **Tail:** one joint per link, each a child of the one before.

A joint whose reveal and idle are both 0 has been clip-checked only as built: the animation must
clip-check its own poses. Sweep and render each joint before trusting its role name.

## Ranges first: every build ships a `ranges.md`

A motion can only be as big as the model's clean ranges, so measure them before any brief is
written. Every build ships a `ranges.md` beside its `rig.json`:

- **Per bone:** the clean range (at most 2 visible pokes, every other bone at rest), the usable
  range (at most 12), the sign of each direction in plain words ("positive dips the brow"), and the
  pose it was measured from.
- **The combined poses the motion needs** (a walk's swing with the knee lift, a look with a nod),
  clip-checked as poses: a per-bone range says nothing about two bones moved at once.
- **What it implies:** the stride a clean hip range gives (`walk.md`, stride from range), the look
  limits, the biggest clean lift.

Then the motion fits the ranges, not the other way round:

- Row limits (`lo`, `hi`, look limits, channel gains) come from `ranges.md`. A guessed limit is
  marked as a guess in the row (`rangesMeasured = false`) and in the report.
- **Clip-check every sampled pose** of the finished motion, including combined poses, lids hidden
  where they hide. Pass: at most 12 visible pokes per bone in any frame (checks.md 41). Report the
  worst frame. A poke is a cube on a voxel build and a surface sample on a stud build; a stud build
  reports seams apart from contacts (`built-model.md`, Stud builds).
- **Tight ranges make small motion.** When the clean ranges are short, the motion is cut to fit and
  may be too small to read (`alive.md`, the last section): say so, and ask for the rig change with
  numbers instead of pushing a joint past its clean range.
- A part the motion needs and the model lacks (a lid, a head yaw bone, a hip yaw bone for turns) goes
  back to the model's plan. Eyes painted into the face stay painted: no blink (`alive.md`).
