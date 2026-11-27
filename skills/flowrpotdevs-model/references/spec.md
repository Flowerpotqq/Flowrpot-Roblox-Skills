# The model.json format (part spec, specVersion 3)

Roblox units (studs), +Y up, +Z is the model's front. One JSON object:

```json
{
  "specVersion": 3,
  "species": "Anvilwing",
  "parts": [ ... ],
  "joints": [ ... ],
  "effects": [ ... ]
}
```

A top-level `"voxel"` block, for example `{"studs": true, "veins": true}`, sets the voxel look for
this model (`references/voxel.md`). A part's own `"voxel": {"category": ..., "kind": ...}`
overrides how the voxel look reads its name.

Any other top-level keys are kept as they are. The tool adds `studFinish` (the stud report),
`dust` (the dust block), `flowrpotModel` (the style used) and refreshes `partCount`,
`triangleCount` and `uniqueInstanceIds`.

## Part

| Key | Meaning |
|---|---|
| `id` | Unique id, e.g. `"P17"` |
| `name` | Human name. The skip list reads it (eye, socket, claw, ...), so name parts for what they are |
| `parent` | Parent part id or `null` for the root. Children follow their parent's joint |
| `position` | Rest position of the part's origin, world space |
| `rotationXYZ` | Rest rotation in degrees. Rest transform = T(position) * Rz * Ry * Rx |
| `geometry.vertices` | Part-local vertices `[[x, y, z], ...]` |
| `geometry.faces` | Polygons as vertex index lists (0-based). Triangles, quads or convex n-gons; the tool fan-triangulates them and winds every triangle outward |
| `hex` | Colour, `"#RRGGBB"` (sRGB) |
| `material` | `"SmoothPlastic"` or `"Neon"` (others render as SmoothPlastic in the viewer) |
| `emission` | 0..1; above 0 counts as glowing (no studs) |
| `roughness`, `metalness` | 0..1, used by the Blender renders |
| `opacity` | 0..1; under 0.99 is see-through (no studs) |
| `localDimensions` | Size of the part's own box (refreshed by the helpers) |
| `moldedRelief` | Optional. Studs baked into this mesh by an earlier pass: `baseVertexCount` and `basePolygonCount` mark the original mesh (studs come after it), `count` the studs. `strip_studs` cuts the mesh back to the base. The tool writes the same record for its own studs |

## Joint

| Key | Meaning |
|---|---|
| `part` | The part it turns (with everything under it) |
| `pivot` | Rotation centre, rest world space |
| `axis` | Rotation axis, rest world space (normalised by the tool) |
| `restDegrees` | Angle at rest (the tucked or idle pose) |
| `catchDegrees` | Angle in the open pose (the reveal's peak) |
| `startSeconds`, `durationSeconds`, `holdSeconds`, `returnSeconds` | Reveal timing: ease from rest to open (smoothstep), hold, ease back |
| `idleDegrees`, `idlePeriodSeconds`, `idlePhaseDegrees` | Idle sway: rest + idle * sin(2 pi t / period + phase) |
| `role`, `side`, `bone` | Optional rig names for animation (`rig.json`): the bone's role (leg, neck, wing ...), side (L, R) and name. Read from the part names when absent (`references/rig.md`) |

A part's posed matrix = (parent's delta * own rotation about the pivot) * rest. Missing timing
keys count as 0, so a joint with only `catchDegrees` jumps to open at t = 0.

## Effects

Kept as they are; the tool does not rebuild them. The dust block's burst happens at the earliest
joint start unless `dust_block(spec, burst_at=...)` is given.

## Other formats

- A list of Roblox Parts (an `.rbxmx` of blocks and wedges): write a converter that emits one
  part per Part with a box (`studkit.box`) or wedge geometry, its CFrame as position and rotation,
  its Color and Material. Then stud as usual.
- A single mesh (GLB, OBJ, FBX): not a part spec. Split it into parts by colour region and by
  moving piece first; studs need flat faces and joints need separate parts.
