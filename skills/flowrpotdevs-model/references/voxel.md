# The voxel detail look

`flowrpot_model.py voxel` turns a part model (`model.json`) into high-resolution voxel art. Every
cube is painted in layers, the moving parts stay separate, and the result opens in Blender. It
was made on the Anvilwing (v6, 2026-11-27). The creator wanted far more detail: "make this very
high quality ... Add more layers to the definition of this model". Then they pointed at a
reference video of high-resolution voxel creatures and said "I want a similar look".

## Contents

1. What the look is
2. Running it
3. What each step does, with its numbers
4. Teeth (a rule from the creator)
5. The clip check
6. The Blender scene
7. Names the tool reads
8. Measured on the Anvilwing
9. What it cannot do yet

## 1. What the look is

The reference models, broken down frame by frame:

- **Resolution.** About 70 cubes tall. At 0.2 studs a cube, a 16-stud model is about 80 cubes tall.
- **Shading.** Each colour region has 3 to 5 hue-shifted tones: lighter tops, darker creases and
  under-sides, shadows cooler and lights warmer.
- **Speckle.** Single cubes a tone lighter or darker break up the flat areas.
- **Markings.** Bands, rings on horns, bright tips and rims round plates.
- **Glow.** Glowing cubes that run to white at the core, with the colour spilling onto the cubes
  next to them, rendered with bloom.
- **Form.** Rounded masses turned into cubes, not boxes. The silhouette is soft, and every step
  of the surface is one cube.

This is a different look from the molded studs. The studs read as a cast toy. The voxel look
reads as pixel art in 3D, and its detail lives in the paint as much as in the shape.

## 2. Running it

```
python scripts/flowrpot_model.py voxel MODEL.json --out OUT          # one variant
python scripts/flowrpot_model.py voxel MODEL.json --out OUT --ab     # A no studs, B voxel studs, side by side
```

- **One variant** writes:
  - `OUT/voxels.npz`, `voxel_stats.json`, `clip_report.json` and `rig.json` (the bones, see
    `references/rig.md`);
  - `OUT/<Name>-voxel.blend`, with an armature that has one bone per joint (section 6);
  - `OUT/renders/` with `hero_open`, `hero_rest`, `side_open` and `back_open`, plus `face` and
    `face_closed` when the model has eyes.
- **`--ab`** builds `OUT/A-plain` and `OUT/B-studs` and writes `OUT/<Name>-voxel-AB.blend` with
  both side by side under an orthographic camera. A perspective camera made the nearer model look
  bigger. Show the person the AB file and let them pick.

Timing on the Anvilwing (100 parts, 16 studs tall): about 8 s for the voxels and under a minute
for each Blender scene with its six renders; `--ab` takes about 2 minutes in all.

Options. A flag given on the command line wins. Otherwise a `"voxel"` block in `model.json` sets
the look per model as data, for example `"voxel": {"studs": true, "veins": true, "round": 1.2}`
with the keys `vox`, `round`, `seed`, `studs`, `teeth`, `veins` and `glowHex`. Anything left
unset takes the default below.

| Option | Default | Effect |
|---|---|---|
| `--vox` | 0.2 | Cube size in studs |
| `--round` | 1.4 | Rounding of body masses, in cubes (0 = boxy) |
| `--studs` | off | Raised 2x2-cube studs on the hide and plates (variant B) |
| `--veins` | off | Dark veins on wing membranes, radiating from the knuckle |
| `--no-teeth` | off | Skip the tooth blocks and gum |
| `--glow-hex` | the glow colour with the most cubes | Glow spill colour |
| `--seed` | 7 | Speckle pattern |
| `--no-blend`, `--no-render`, `--views` | | Voxels only; scene without renders; which views to render |

The default build has no veins because that is the look the creator was shown. The Anvilwing v6
test meant to paint veins, but its name match never found the membranes, so none were painted.
`--veins` now finds them by moving group. Its look has not been judged yet.

## 3. What each step does, with its numbers

**1. Voxelise.** The model's studs are stripped first, because the voxel look replaces them.
- Each moving group is voxelised in the built pose. A group is the body, or a jointed part with
  its children.
- A cube is filled from 8 sub-samples of the part's winding number:
  - body and plate parts need half of them inside;
  - thin details need one in eight, so horns and claws keep their tips.
- The grid is symmetric in x, with K cells each side of the centre line, so left and right
  voxelise alike.
- When two parts share a cube, the later category in this order wins: body, membrane, plate,
  detail, socket, glow, eye.

**2. Round.** Each group's body and plate cubes are blurred with a Gaussian of sigma 1.4 cubes and
thresholded at 0.5.
- New fillet cubes take the part of the nearest cube.
- Body corners the blur drops are carved off. Details are never carved.
- This turns boxes into rounded masses: the "rounded forms turned into cubes" of the reference.

**3. Geometry layers.**
- **Rims:** plate cubes next to the body step out one cube along their main normal, a lip round
  every plate and shield.
- **Grooves:** belly, throat and chest-plate parts lose every third row of cubes across their length.
- **Studs (`--studs`):** 2x2-cube nubs on a 4-cube pitch on the hide and plates, never on faces
  that point down.

**4. The mouth.** When there is a snout and a jointed jaw (section 4).

**5. Paint.** Each surface cube gets a tone from -3 to +3 on a 7-step ramp of its part's colour.
- **The ramp:** each step changes lightness by about 17 %. Shadows shift toward blue and get more
  saturated; lights shift toward pink and get paler.
- **The base tone:** `1.35 * (light - 0.2) - 4 * cavity + 0.25`.
  - `light` is the dot product of the smoothed normal and the light direction (0.35, 0.85, 0.45).
  - `cavity` is a blur of the filled cubes at sigma 3, minus 0.5: positive in creases, negative on
    edges.

Then these layers are added on top:

| Layer | Where | Rule |
|---|---|---|
| Scales | body hide | 6x4-cube cells, alternate rows offset by 3; lower edge -1, side edge -0.5, upper edge +0.7 |
| Bands | belly, throat, chest plate | Every third row -1.1, the row after it +0.55 |
| Shield rims | shields | Convex edge cubes +0.9, the field -0.25 |
| Tips and rings | horns, spikes, claws, blades, crests | A ramp to a bright tip, 3.4 x (position along the part - 0.35); a dark ring (-0.7) every third ninth, none on the last fifth |
| Bone rings | fingers, spars, knuckles | -0.6 on every fifth diagonal, +0.25 elsewhere |
| Veins (`--veins`) | wing membranes | Lighter toward the hem; dark lines every 13 degrees round the knuckle |
| Speckle | everything but teeth | ±0.25 noise, then 2.5 % of cubes +1 and 2.5 % -1 |

The colour layers:

| Layer | Rule |
|---|---|
| Glow cores | Glowing parts are mixed toward near-white by how many glowing neighbours a cube has. Their glow value is 1 |
| Glow spill | Cubes near glow (Gaussian sigma 1.8) take up to 60 % of the glow colour and a glow value up to 0.35 |
| Eyes | A dark slit pupil one cube wide down the middle of the front faces |
| Nostrils | Two dark cubes on the snout top near its tip, at 0.45 of the snout's half-width |

**6. Export.** The script writes every exposed cube face, including the faces between two moving
groups. Each face carries its colour, its glow value and its group.

## 4. Teeth (a rule from the creator)

The creator, on the first renders: "The teeth still look a little weird. Can you please fix this
issue?"

The first pass had three faults:
- the teeth were a painted band of alternating light and dark cubes, which read as zebra stripes
  round a hollow tray;
- the fangs were chunky 2x2 blocks;
- glow spill washed the inner teeth violet.

What the tool does now:

- **Teeth are blocks on the lip line,** never paint. The lip is the outer ring of the jaw's full
  outline, seen from above, over the front 70 % of the jaw.
  - Upper teeth hang 2 cubes from the lowest snout-side cube.
  - Lower teeth rise 2 cubes from the highest jaw cube.
  - They alternate along the lip: upper, gap, lower.
  - Each tooth closes into a socket in the other jaw, so the shut mouth does not clip.
- **The front centre stays open.** An upper and a lower tooth there fused into one white brick.
- **Fangs** are the longest teeth: 4 cubes, 2 wide at the root and 1 at the tip. They hang from
  the snout just in front of the jaw, at 0.65 and 0.85 of the jaw's half-width.
- **Teeth have their own tone,** brighter at the tip and darker at the root, with no crease
  darkening, no speckle and no glow spill.
- **The mouth floor and roof are a dark gum** in the glow's hue. The floor is picked by structure:
  the top cube of every jaw column. Picking it by normal failed, because the normals under the
  glow bar point sideways and left a lavender tray.
- **Before showing,** render `face` (mouth open) and `face_closed`, look at both up close, and read
  the jaw's line in `clip_report.json`.

## 5. The clip check

Each moving group's cubes are swept through every pose of the reveal and the idle, in 0.05 s
steps, and moved by the joint's rotation. For each pose, the check measures how deep any cube
sits inside the other groups' cubes: the distance transform of their filled cells, in studs.

- `clip_report.json` gives, per group, the deepest point, the pose and the number of cubes inside.
- One cube (0.2 studs) at the start of a fold is the grid's own rounding. Look at anything deeper
  than 0.4.
- The check catches real faults. In two forced bad poses it reported 0.72-0.80 studs:
  - the jaw shut 30 degrees too far;
  - the wings folded to 110 degrees.

## 6. The Blender scene

- **The armature.** `<Name> rig` has one bone per bone in `rig.json`, parented as the joints are,
  plus `Root`.
  - Each bone's head sits on its joint pivot, and its Y axis runs along the joint axis.
  - Turning a pose bone about its local Y (AXIS_ANGLE, axis 0, 1, 0) turns that joint.
  - Checked on the Anvilwing: the deformed vertices matched the rig's own maths to 0.000003
    studs, and the renders matched the earlier object-based build pixel for pixel.
- **Meshes.** One mesh per bone, built with `foreach_set`, with shared corners merged.
  - Each mesh's vertex group is named after its bone, with every vertex weighted 1.0.
  - An Armature modifier drives it.
- **Actions.** The reveal is keyed on the pose bones as the action `reveal` (rest, open, hold,
  close). The idle sway is keyed as the action `idle`, which is kept but not assigned. An
  animation tool adds its own actions the same way.
- **Colour and glow.** Colour is a face-corner `col` attribute (byte colour, linear). Glow is a
  face float `glow`, which drives emission at 6 times the colour.
- **Stage.** A violet-grey world, a dark floor, a warm sun key light, a cool area fill and a
  violet area rim. The Standard view transform: Filmic and AgX washed the tones out.
- **Bloom.** The compositor's Glare node in Bloom mode, threshold 1.0. It runs through
  `scene.compositing_node_group` on Blender 5, with a fallback for older versions.
- **Framing.** The camera and lights scale from the model's size. The scene was tuned on a model
  26.3 studs across.
- **Holding open.** The open-pose renders use the middle of the window in which every moving joint
  is held open.

## 7. Names the tool reads

The tool needs no extra fields in `model.json`. It reads part names, which are case-insensitive
and matched as substrings:

A part can set either one outright with `"voxel": {"category": "plate", "kind": "pointed"}` in
`model.json`. Otherwise these name rules decide:

| Category or kind | Matched by |
|---|---|
| eye | `eye`, `pupil`, `iris` (not `socket`, `brow`, `lid`, `ridge`) |
| glow | material `Neon` |
| socket | `socket` |
| membrane | `membrane` |
| plate | `plate`, `shield` |
| detail | `spike`, `horn`, `claw`, `fang`, `crest`, `brow`, `blade`, `knuckle`, `finger`, `spar` |
| pointed (tips and rings) | `horn`, `spike`, `claw`, `fang`, `blade`, `crest` |
| bone (rings) | `finger`, `spar`, `knuckle` |
| bands (grooves) | `belly`, `throat`, `chest plate` |
| snout / jaw (teeth) | `snout`, `muzzle` or `upper jaw` for the snout; `jaw` for the jaw, which must be jointed. The jaw and snout must be in different moving groups |
| mouth glow | a glow part with `jaw`, `mouth` or `tongue` in its name. Teeth may replace its cubes |

- Everything else is body.
- A model with no snout-and-jaw pair gets no teeth, and the build says so.
- Each Blender mesh is named "<Name> <bone>", for example "Anvilwing Wing.L". The body is
  "<Name> body".

## 8. Measured on the Anvilwing

On 2026-11-27: Anvilwing v5 (100 parts, 16 studs tall, 21.9 studs across with the wings open).

| | A: no studs | B: voxel studs |
|---|---|---|
| Grid | 116 x 86 x 138 cells | the same |
| Cubes | about 50,700 | about 52,300 |
| Visible faces (raw triangles) | about 24,100 (48,100) | about 26,800 (53,700) |
| Colours in use | about 420 | about the same |
| Clip check, every pose | 0 cubes inside another group | 1-3 single cubes (0.2 studs) at the start of the wing fold and in the tail idle |
| Mouth | 6 upper and 4 lower teeth, 12 fang cubes | 4 upper and 4 lower (the studs change the snout's lowest cubes), 12 fang cubes |
| Bones | Root, Tail, Wing.L, Wing.R, Jaw | the same |

The creator saw A and B side by side in Blender and is choosing between them.

## 9. What it cannot do yet

| Not there yet | What you get | Next step |
|---|---|---|
| A Roblox-ready mesh | Raw cube faces, about 48,000 triangles: far over a phone budget for one model | A bake: greedy-mesh the cubes into large quads and put the colours in a texture atlas. Not built yet |
| Studio | Nothing is uploaded or built for Roblox | After the bake, the same viewer place as the stud models |
| Judged by a critic | The Anvilwing look was judged only by the creator, on A and B | A critic round on the renders before the next model |
| Organic sculpting | Rounded masses from blurred blocks | The shapes still come from the part plan; plan the forms well first |
