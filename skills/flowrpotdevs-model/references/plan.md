# The plan stage: references to plan.json

The plan is the contract between the references and the build. It lists every part with its
shape, size, place, rotation and colour, every joint with its angles, and the palette with the
role of each colour. `flowrpot_model.py plan` turns it into a blockout part spec and the pictures
the person approves. Nothing is studded or restyled until they have said yes.

## 1. Breakdown checklist (write this before plan.json)

For each reference image:

| Question | Write down |
|---|---|
| What does it show? | The view (front, side, three-quarters, close-up), the pose, what is cut off |
| What is the silhouette in blocks? | Torso, neck, head, legs, tail, wings as boxes and wedges, with ratios: head to torso length, leg length to torso height, tail to body length, wingspan to height |
| What are the colour regions? | Run `palette` on the image and name each hex: body, belly or plates, spikes and horns, bone, membrane, sockets, glow |
| What glows? | Where: seams, eyes, mouth, wing hems; and how strongly. Glow is one colour |
| What reads at phone size? | Keep: outline features (horns, spikes, wings, tail blade), the eyes and the main glow. Drop: fine scales, wrinkles, small texture |
| What becomes what in studs? | See the table in section 4 |

Then, across the images: where they disagree, which wins and why; the target height in studs;
what moves and how far.

`grid REF.png --height H --top Y0 --bottom Y1` draws a stud grid over a side or front view, with the
subject's top and bottom rows in pixels, so sizes can be read off in studs.

## 2. plan.json

Coordinates are Roblox studs: **+Y up, +Z the front (the face looks along +Z), +X the model's
left**, feet on y = 0. Positions (`at`) and rotations (`rot`) are in WORLD space for the pose the
model is built in, not relative to the parent.

```json
{
  "name": "Anvilwing",
  "brief": "one paragraph: what the model is and what the references decide",
  "heightStuds": 15,
  "references": [
    {"path": "refs/side.png", "shows": "side view, wings open", "takes": "spike rows, wing fingers, tail blade"}
  ],
  "palette": {
    "scale": {"hex": "#3B2F55", "role": "body, neck, head, legs, tail"},
    "glow":  {"hex": "#B45CFF", "glow": true, "role": "seams, wing hems"}
  },
  "parts": [ ... ],
  "joints": [ ... ],
  "notes": ["choices the person should know about"]
}
```

A `references` entry with a `path` (absolute, or relative to plan.json) is placed on the board
beside the renders. An entry with only a `name` (a picture seen in a chat, or the agreed concept
card when there was no image: `references/brainstorm.md`) is listed in plan.md.

A palette entry is a hex string or `{hex, glow, role}`. A part whose colour has `glow: true` is
built as Neon (emission 0.6) and stays smooth when studded.

### Parts

| Key | Meaning |
|---|---|
| `id` | Short and unique, such as `P07`. Keep ids stable from plan to build |
| `name` | Words the stud rules read: a name containing eye, socket, mouth, fang, claw, glow and the rest of the skip list stays smooth (`references/look.md`) |
| `parent` | The part it hangs from; `null` for the root. Joints carry children with them |
| `shape` | `box`, `wedge`, `octagon`, `prism`, `cylinder`, `taper`, `spike` (below) |
| `size` | `[x, y, z]` in studs, in the part's own axes before rotation |
| `at` | World position of the part's centre |
| `rot` | `[rx, ry, rz]` degrees, applied X, then Y, then Z |
| `color` | A palette name (or a hex) |
| `material`, `opacity`, `bevel` | Optional. Glow colours imply Neon. `bevel` softens box edges (0.1-0.25 reads as cast plastic) |
| `mirror` | `{"id": "P26", "name": "Main horn R"}`: builds the right twin by flipping x. A twin's parent is the twin of the parent when there is one |
| `note` | Why the part is the way it is, when that is not obvious. Shown in plan.md |

Rotation signs (right-hand rule): **+rx tips the top of a part forward** (towards +Z), so a neck
leaning forward has a positive rx and a tail drooping towards the back has a negative one; +ry
turns the front towards +X; +rz tips the top towards -X. A neck that looks like a stack of
diamonds in the side view almost always has the wrong sign.

### Shapes

| Shape | Size means | Extra keys | Use it for |
|---|---|---|---|
| `box` | width x, height y, depth z | `bevel` | Torso, neck links, head, legs, feet, plates, glow seams |
| `wedge` | x, y, z: a ramp rising towards the back (-z) | `bevel` | Brows, snouts, sloped armour |
| `octagon` | depth x, height y, width z: a flat eight-sided plate | `cut`, `bevel` | Shoulder and hip shields that hug the body |
| `prism` | `size[0]` = thickness along x | `poly`: `[[y, z], ...]` outline | Wing membranes, tail blades, fins (turn with `rot` to lay it flat) |
| `cylinder` | x, y, z with `sides` faces along y | `sides` (8) | Pipes, rings. Studs only fit if each facet is two studs wide |
| `taper` | x, y, z: a box narrowing to `top` (0-1) at +y | `top`, `lean` `[x, z]` | Horns, tusks, tapering tail links |
| `spike` | x, y, z: a pyramid pointing +y | `lean` `[x, z]` | Spine spikes, claws, fangs (point it with `rot`) |

### Joints

| Key | Meaning |
|---|---|
| `part` | The moving part; its children move with it |
| `pivot` | World point it turns about |
| `axis` | World axis; the angle follows the right-hand rule |
| `rest` | Degrees from the built pose to the rest pose (the pose the game shows) |
| `open` | Degrees from the built pose at the peak of the reveal. 0 = the built pose |
| `start`, `ease`, `hold`, `ret` | Reveal timing in seconds: when it starts, how long it takes to open, how long it holds, how long it takes to return |
| `idle`, `idlePeriod`, `idlePhase` | Idle sway: amplitude in degrees, period in seconds (default 3.1), phase in degrees |
| `mirror` | The twin part's id, if the planner should not infer it from a mirrored part |
| `role`, `side`, `bone` | Optional names for the animation rig. Leave them out when the part names say it ("Fore upper leg L" is a leg on the left). A mirrored joint gets the other side and the bone name with `.L` and `.R` swapped |

**Joint everything that should move, not only what the reveal moves.** An animation can only turn
a part that has a joint. Give legs a hip and a knee, the neck one joint per segment with the head
under it, the jaw a hinge, each eye a lid if it should blink, and the tail one joint per link,
each a child of the one before. A joint the reveal does not use has `rest` = `open` = 0. The
"Rig for animation" section of `plan.md` lists the movable-looking parts that still have no
joint. The rules and the `rig.json` format are in `references/rig.md`.

A joint on a mirrored part is mirrored too: pivot x flipped, axis `(ax, -ay, -az)`, the same
angles, so both sides move as a pair.

**Build in the easiest pose, fold with `rest`.** Wings are easiest to write open, flat in the
x-y plane. A rest angle of about 76 degrees about a shoulder axis folds them back along the flanks;
the reveal swings them open. Put the pivot in the plane of the membranes, not the spar in front of
them: anything behind the hinge swings into the body as it folds. Tilting the axis a little
(`[0, 1, 0.3]`) flares the folded tips outward, clear of hips and legs. An open angle of about 15
(not 0) keeps the open wings swept back, so the near wing does not point at the 3/4 game camera.

## 3. What `plan` gives back

| File | Look for |
|---|---|
| `plan.md` | The palette with part counts, every part's numbers, the joints, and the checks: floating parts in the built, rest and open poses, the rest size against the target, and the stud preview (parts that should carry studs but are too thin for two) |
| `renders/board.png` | References (when on disk), the hero shot at rest and open, front, side and back. Compare the silhouette with each reference |
| `renders/exploded.png` | Every part pulled apart from the centre with its id, and the parts list with size, colour swatch and hex. The person checks the parts and colours here |
| `renders/hero.png`, `hero_open.png` | The three-quarter shot to show first |
| `renders/palette.png` | The plan's colours with their names and hexes |
| `model.json` | The blockout part spec. Stage 2 starts from this file |
| `rig.json` | The bones for animation: one per joint, with role, side, chain, pivot, axis and angles, the reveal and idle as clips, and the movable-looking parts that have no joint (`references/rig.md`) |

Fix the plan until there are no floating parts and the board matches the references, then show
the hero shots, the exploded view, the board and plan.md, and ask the person whether the plan
looks good. Only an explicit yes starts the build; any change means a new `plan` run and a new
showing.

## 4. Stud translation

| In the reference | In the plan |
|---|---|
| Scales, skin texture | Nothing: the studs are the surface |
| A long curved neck or tail | 3-4 box links, each rotated a little more, each sunk about a fifth into the next |
| Horns | `taper` with `top` 0.25, swept back with a negative rx, at least 1.0 thick at the base so studs fit |
| Spines, crests | A row of `spike`s about 1.0 x 1.3 at the base, leaning back, sunk a little into the part below, about 1.5 times the reference height so they read above it |
| Wing bones and membranes | `box` spars (bone colour) at least 0.6 thick, from shoulder to wrist and wrist to each tip; `prism` membranes between them; Neon `box` hems about 0.24 thick on the torn edges. The hinge goes in the membranes' plane (section 2, Joints) |
| Thickness for studs | A face takes a row of studs only when it is about 2 x (margin + half a stud) + bevel wide: about 0.6 studs at pitch 0.44. `plan` lists every part that should carry studs but is too thin (the stud preview); thicken it or accept it smooth |
| Glowing cracks, veins, seams | Thin Neon `box` strips set into the surface (about a third sunk), not floating over it |
| Glowing eyes | A Neon `box` inside a dark socket `box`, set into the head, not standing out of the outline |
| Open mouth glow | A Neon `box` between the upper snout and the hinged jaw |
| Near-black body | A dark tone with value about 0.3 (#3B2F55 rather than #151020), so the studs still shade |
| Breath, fire, smoke | Not parts: an effect pass in the game |

## 5. Worked example (excerpt)

From the Anvilwing v5 plan as built, written by a small generator script so the loops stay readable:

```python
part("P07", "Neck base", "box", (3.2, 3.0, 3.0), (0, 8.7, 3.3), "scale", rot=(35, 0, 0), bevel=0.2)
part("P25", "Main horn L", "taper", (1.0, 3.2, 1.0), (1.0, 15.1, 6.3), "spike", parent="P13",
     rot=(-62, 0, -18), top=0.25, mirror=("P26", "Main horn R"))
part("P23", "Glowing eye L", "box", (0.75, 0.55, 0.3), (0.78, 14.27, 8.7), "eye", parent="P13",
     mirror=("P24", "Glowing eye R"))   # on the front of the head, under the brow
# joints
{"part": "P90", "pivot": [2.5, 8.4, 0.25], "axis": [0, 1, 0.3], "rest": 76, "open": 15,
 "start": 0.3, "ease": 0.6, "hold": 1.2, "ret": 0.6, "idle": 3, "idlePeriod": 2.4}
```

The first run of that plan showed what the checks are for: the neck links had the wrong rotation
sign and leaned back, the tail rose instead of drooping, and an 8-stud glow seam ran straight
past the tail's bend into the air. Each was visible in the side view on the board.

The build then caught what the plan stage did not check at the time (it does now):
- The wing bones, knuckles, horns and spikes were too thin for studs. That left 1,626 studs on 43
  of 100 parts, so the horns went from 0.75 to 1.0 thick and the bones from 0.38-0.55 to 0.6-0.7.
- The shoulder hinge sat in the spar (z 0.8), in front of the membranes (z 0.25). So the folded
  wing swung 0.52 studs into the torso and through the hips. The fix was the pivot at z 0.25 and
  the axis tilted to [0, 1, 0.3].
- The eyes sat on the sides of the head and were turned slightly backward (ry +22). At 100 px
  they read as pale slivers.
