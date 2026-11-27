# Writing a restyle pass

The stud step finishes a surface; it does not fix shapes, colours or a face. When a brief asks for
more than studs ("redo it in this style", a concept sheet with a new palette, a reviewer's fault
list), write a short per-model script that changes the spec, saves it, and then run `stud` on the
result. Keep the script beside the model (`make_<version>.py`) so every change can be traced and
re-run. Never overwrite the source model or an older version: write a new folder per version.

## Pattern

```python
import sys
sys.path.insert(0, r"<this skill>/scripts")
import studkit as sk

spec = sk.load("v1/model.json")
sk.strip_studs(spec)                      # start from the bare shapes
by = {p["id"]: p for p in spec["parts"]}

# colours: by old hex or by a word in the part name
sk.recolour(spec, {"#2B2340": "#4A2A5E", "eye": "#2FD8E8"})

# a shield that read as a loose cube -> a broad octagon plate hugging the body
p = by["P55"]
sk.reshape(p, sk.octagon_plate(depth=0.8, height=2.6, width=2.4))

# a new part, and its mirror twin
brow = sk.new_part("P200", "Brow plate R", "P18", "#4A2A5E", [0.9, 12.1, 3.2], [0, 0, -8],
                   sk.box([1.4, 0.35, 0.9], bevel=0.06))
spec["parts"] += [brow, sk.mirror_x(brow, "P201", "Brow plate L")]

sk.order_parents(spec)
sk.save(spec, "v2/model.json")
```

Then `python flowrpot_model.py all v2/model.json --out v2/out`.

## Helpers

| Helper | Makes | Notes |
|---|---|---|
| `box(dims, bevel)` | A bevelled box centred on the origin | Bevel defaults to 12 % of the smallest side, at most 0.08. Flat faces stud well; the chamfers stay smooth and frame each face |
| `prism(poly, depth, bevel)` | A convex outline `[(y, z), ...]` extruded along local x, chamfered on both caps | For fins, plates, crests |
| `octagon_plate(depth, height, width, cut)` | A shallow octagonal armour plate, depth along local x | The fix for "loose cubes" |
| `new_part(id, name, parent, hex, position, rotation, geometry, material, emission)` | A full part dict | `geometry` is a `(vertices, faces)` pair from the shape helpers |
| `reshape(part, geometry, position, rotation)` | Replaces a part's mesh (and optionally its transform) | Clears `moldedRelief` |
| `mirror_x(part, id, name)` | The left twin of a right part | Mirrors position x and the y/z rotations |
| `recolour(spec, mapping)` | Changes colours by old hex or by name keyword | Returns how many parts changed |

Shape helpers return convex solids. For a concave shape, build it from several parts.

## Lessons for the shapes under the studs

- Flat faces carry the look. A smooth dome or a lathed curve gets studs only where its facets are
  big enough; rebuild such a part as a faceted solid (8-16 sides) if it should be studded.
- Broad shallow plates hug the body; small cubes stuck on read as loose blocks.
- Give each face a dark socket around a wide, saturated eye, and lift the brow off the eye. A
  near-black band across the face reads as sunglasses at phone size.
- Keep a part on its joint's parent chain: a plate on a leg must be a child of that leg, or it
  stays behind when the leg moves (and the clip check will say so).
- After a restyle, run `check`: new or moved parts are where clips come from.
