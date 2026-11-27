# The look, in numbers, and where each number came from

Every rule here was set on the Anvilwing (a 15-stud-tall, 147-part dragon, 2026-11-27) and then
checked again on other models from the same library. "The creator" is the person who owns the
look; their words are quoted where a rule came from them.

## Contents

1. The stud module
2. Where studs go and where they do not
3. Motion and hidden studs
4. Shapes and face (review lessons)
5. Dust
6. Glow and effects
7. Checks and what they caught
8. Worked numbers

## 1. The stud module

| Number | Anvilwing value | As a ratio (what the tool scales) | Why |
|---|---|---|---|
| Pitch (centre to centre) | 0.44 studs | height / 34, kept in 0.2..0.5 | The brief's range was 0.38-0.50 on a 15-stud model. Below 0.2 the grid reads as noise in Roblox; above 0.5 it reads as Lego bricks glued on |
| Stud width (foot) | 0.22 | 50 % of pitch | The brief: "45-55 % of the pitch". Narrower reads as dots, wider merges into a waffle |
| Relief (height) | 0.06 | 13.6 % of pitch | The top of the brief's 0.03-0.06 range. A first pass at 0.035 was judged "L marks" (thin light/dark lines, not studs) at game distance |
| Top square | 62 % of the foot | `top` | Steep sides catch light on one side and shadow on the other, so each stud reads as a raised square from every angle. A flat-sided (100 %) stud reads as a printed square |
| Margin to the face edge | 0.10 | 23 % of pitch | Keeps every part's outline crisp; studs that run to the edge make the outline look nibbled |
| Seat | the foot sinks 0.01 into the face | fixed | No crack between stud and face in any renderer |
| Half-size row | pitch / 2, same ratios | `fine` (off by default, `--fine`) | The creator's direction: "Use a smaller square profile on lenses, tips and thinner fittings". Applied per face region (only a facet too small for one full stud gets it). On the Dockyard Gryphon, 691 half-size studs were judged "noise, not a molded pattern" (critic r1), so it is opt-in |
| Minimum per face | 2 studs | `min_region` | A face that fits only one stud stays smooth: single studs on a beak and brow read as "stray flecks" (Gryphon critic r1) |
| Rim faces of thin plates | studded | `smooth_rims` (off, `--smooth-rims`) | Thick stacked feathers with studded edges read as "a pile of separate bricks" (Gryphon critic r1). Turning rims smooth for every plate also stripped the approved Anvilwing's feet (all 72 studs) and muzzle sides, so it is opt-in per model |

Grid layout: coplanar triangles form one face region. The grid runs along the region's longest
border edge, is centred on the region, and keeps a stud only if all four foot corners lie inside
the region and its centre is at least margin + half width from every border edge.

One pitch for the whole model. Mixing pitches across big parts (a coarse body grid, a fine head
grid) reads as two models glued together; only the small-facet fallback is finer.

## 2. Where studs go and where they do not

The creator, 2026-11-27, after a pass that studded chosen plates only: "The studs need to be all
over the model, not just in some places." So every flat face of every part gets the grid unless
the part is on this list:

| Kept smooth | How the tool knows | Why |
|---|---|---|
| Glowing parts | `material` Neon or `emission` > 0 | Studs on a glow read as noise and dim it |
| Eyes, lenses, pupils, irises, glints | name contains eye, lens, pupil, iris, glint | The face must read at 100 px |
| Dark sockets, recesses, mouths, inner jaws, tongues | name, or colour value under 0.16 | A studded dark socket turns grey and the eye loses its frame |
| Fangs, teeth, claws, toes, talons, nails | name | Ivory tips read as tips only when smooth |
| Effect terminals and emitters | name contains terminal, emitter, glow | They anchor effects |
| See-through parts | `opacity` under 0.99 | Studs show through |
| Vent pockets, gill vents | name | They are dark pockets by design |
| Beaks | name | A face feature, like fangs; studs on a beak's small facets read as flecks |
| Down-facing faces near the ground | world normal and height | Studs on soles read as holes from the game camera |

Tone on tone: a stud takes the host part's colour and material. Never a second colour; colour
comes from the parts, and the studs only show the light.

Naming matters: the skip list works on part names. When a model names parts badly ("Part 12"),
rename them in the restyle pass, or check `stud_report.json`'s list of parts with no studs and
the sheet for studded eyes.

## 3. Motion and hidden studs

- A stud is left out if a point just above its foot lies inside another part as built, or if it
  would sit under the ground (y below its own relief). On the Anvilwing that was 2,673 sites:
  without this cull, studs float inside neighbouring parts and poke through thin ones.
- A stud is left out if, in any pose of the sweep, its top centre or any top corner comes within
  relief + 0.02 of a part that has moved relative to it (or is inside it). The sweep is: as built,
  the open (catch) pose, the whole reveal at 0.01 s, and one idle cycle. Found on the Anvilwing:
  folded wings closed onto studs on the spar tops (contacts 0.04-0.12 deep at single 0.01 s
  frames that a 0.05 s check missed). The sweep left out 190 wing sites; the generic tool, which
  also sweeps the neck, jaw and tail, leaves out 328.
- Parts that never move relative to each other (joints with no rest, open or idle angle) are not
  compared, so a static seam keeps its studs.

## 4. Shapes and face (review lessons)

The first full Anvilwing restyle scored 5/10 with a reviewer who had not built it. Each fault and
the fix that cleared it:

| Fault as the reviewer wrote it | Fix |
|---|---|
| "L marks": the studs read as thin L-shaped lines | Relief 0.035 -> 0.06 and a 62 % top (section 1) |
| Shoulder and hip shields read as "loose cubes" | Broad shallow octagon plates, about 0.8 deep, hugging the body (`octagon_plate`) |
| The face read as "sunglasses" at 100 px | Eyes 1.6x taller in view, saturated cyan (#2FD8E8, not pale), in dark sockets, the brow lifted off the eyes, a plum (#4A2A5E) snout rather than near-black |
| Vents read as staples | Dark pockets behind the vents, not thin slits |
| A small tail cap was lost at phone size | Enlarge end caps until they read at 64 px |
| Branching lightning read as "spikes" | No branches; one strand with a thin fringe and a pale core (#FFF1C4) |

The Dockyard Gryphon (an unrestyled library model, studded by the tool alone) scored 5/10 twice
for its finish against the Anvilwing. What held it back was the model's shapes, not the studs:
- Octagonal legs and a tapered tail about a stud thick have facets too narrow for two studs, so
  they stay smooth while the box body and head are dense with studs. The Anvilwing's legs are
  boxes. Reshape such limbs in a restyle pass before studding.
- A very large flat face (a 5-stud cube head) carries a dense grid at the standard pitch; the
  same pitch on the Anvilwing's smaller plates reads coarser. The reviewer accepted the pitch in
  round 2; a coarser pitch (height / 25) left the feathers almost bare.
- A near-black body shows little stud shading at game distance; lift its value a little.
- Studs on top faces bump the outline seen edge-on (the reviewer asked for a one-pitch margin;
  the Anvilwing keeps 0.23 of a pitch and was approved, so the margin stays).

Anvilwing v5 (planned from references, critic r1 6/10 finish, 5/10 references, 6/10 phone; r2 7, 6, 7.5):
- An eye on the side of a box head faces away from the game camera; even turned forward it sticks
  out of the outline. Put the eyes on the front face of the head, under the brows, in a dark socket.
- Neon brightens a colour towards white and pushes red up: #B45CFF read pink, #A060FF lilac. Pick
  glow and eye colours bluer and deeper than the reference (#8A4DFF glow, #7A3DFF eyes read violet).
- A large bevel (0.25 on a 5-stud torso) leaves a smooth corner strip that ends in a point and reads
  as a stray cone; 0.12 reads as cast plastic.
- Spikes sunk into the body need about 1.5 times the reference height to read above it.
- A critic may read a close-up camera's studs as a different stud size: check the pitch in
  `stud_report.json` before changing it.

General rules from the same reviews:
- One body hue, one accent hue, one glow hue. Neighbouring parts need real contrast in value or
  hue; two pale tones of one hue side by side read as one blob.
- The game camera looks from about 15 degrees above at three quarters. Judge that view first.
- At 64 px the outline must read; at 100 px the face must read as eyes, not a band.

## 5. Dust

The creator's brief for the Anvilwing: fine purple dust and a few four-point sparkles, most around
the outside of the paws and below the flanks, the head kept clear.

| Number | Value |
|---|---|
| Total rate | 6-10 motes a second (the tool aims at 7.4) |
| Lifetime | 0.7-1.2 s (the brief's 0.45-0.85 s could not be seen in Studio) |
| Mote | 0.32 studs on a 15-stud model (was 0.16), a solid square (empty texture, to match the studs), pops in, holds, shrinks; LightEmission 0.15 (was 0.6) so it keeps its colour against a bright sky |
| Burst | 8-12 motes as the reveal opens (first joint's start time) |
| Emitters | one mote and one sparkle per foot (up to four feet), one mote below each flank |
| Speed, lift | 0.6-1.6 and 0.6 studs/s on a 15-stud model, scaled with height |
| Colours | Anvilwing v4.3: motes #C9B0F0 -> #8E5CE6, sparkles #F3EAFF -> #B07CFF. Other models: a light and a deep tone of the most saturated accent hue (s 0.4 v 0.96 -> s 0.75 v 0.72), so a mote reads on a pale sky and on a dark body |
| Burst time | when the first joint that opens starts (an idle-only joint, such as a swaying tail, does not count) |
| Head clear | the highest mote's highest rise stays below the top of the model (`headClearStuds` > 0) |

Motes are not locked to the part, so a walking model leaves a short trail.

**Seen in Studio (Anvilwing v4.3, daylight sky):** all 11 emitters ran at 7.4 motes a second, but
no lavender motes were visible at idle, and only one faint pale puff showed at the reveal. At game
distance none of it read: 0.16-stud soft-glow motes with additive light vanish against a bright
sky. The numbers above (bigger, longer-lived, solid square motes in their own colour) are the fix,
first built for Anvilwing v5 and **not yet seen in Studio**. When a model is built, check the dust
in Studio and write down here what read.

## 6. Glow and effects

- Neon parts stay smooth and keep their own colour. Bloom in the viewer is threshold 1.4, so only
  real glow blooms.
- Effects that the source model defines (lightning, beams) are not rebuilt by this tool; keep
  them, and apply section 4's lightning lesson if they branch.

**Studs in Studio light (Anvilwing v4.3, same captures):** on the near-black body under a bright
sky, each stud's shaded sides show as a short dark mark and its lit top barely differs from the
face, so up close the grid can read as dents or perforations rather than raised studs; on the
blue membranes the lit edges show as white dashes. This is one reason to lift a near-black body to
a value of about 0.3 (section 4). Not yet tested: whether a higher relief or a top square nearer
the foot reads as raised in Studio.

## 7. Checks and what they caught

| Check | Caught |
|---|---|
| Clip check every pose at 0.01 s (stud sweep) and 0.03 s (contact report) | Folded wings through studs; a 0.05 s check missed single-frame contacts |
| Designed overlaps allowed only up to their open-pose depth | Spars set into membranes are fine; anything deeper is a real clip |
| The contact report tests every vertex of each part, in chunks, not a sample | A 1,500-vertex sample skipped the base mesh once studs were added and missed contacts; the full test finds 28 pairs on the bare Anvilwing v4.3, most of them designed joint sockets an older wing-only check never covered |
| A plan has no floating parts before it is built | `plan` lists any part that touches nothing in the built, rest and open poses. A part touching at one end only is not caught: the first Anvilwing v5 plan's straight tail seam left the bent tail and ran into the air, seen only in the board's side view |
| Stud preview in `plan` (every part that should carry studs fits two) | The approved Anvilwing v5 plan: wing bones 0.38-0.55 thick, knuckles, horns and spikes got no studs (1,626 studs on 43 of 100 parts). Thickened (bones 0.6-0.7, horns 1.0 at the base, spikes about 1.0 wide) and built at the v4.3 pitch: 2,558 studs on 63 parts |
| Hinge plane | A folding part that sits behind its hinge swings INTO the body when it folds: Anvilwing v5's membranes sat 0.55 behind the shoulder hinge and the folded wing went 0.52 into the torso and through the hips. Put the hinge in the plane of the thinnest moving sheet (the membranes) and tilt the fold axis a little outward ([0, 1, 0.3]) so the folded tips flare clear |
| 64 px silhouette, 100 px face | The "sunglasses" face; a lost tail cap; Anvilwing v5's side-facing eyes, which read as pale slivers ("earmuffs") at 100 px until moved onto the front of the head under the brows |
| A reviewer who did not build it, before showing | Every fault in section 4 |
| In Studio: N exact meshes, 0 box stand-ins | Building all meshes at once ran out of EditableMesh memory (8 built, 173 boxes); one at a time with opaque content fixed it |

## 8. Worked numbers

| Model | Height | Parts | Pitch | Studs | Parts studded | Triangles before -> after |
|---|---|---|---|---|---|---|
| Anvilwing v4.3 (hand script) | 15.0 | 147 | 0.44 | 2,712 | 88 | 7,092 -> 39,636 |
| Anvilwing, this tool, `--pitch 0.44` | 15.0 | 147 | 0.44 | 2,555 | 84 (the 4 lost had one stud each) | 7,092 -> 37,752 |
| Dockyard Gryphon, this tool, defaults | 15.8 | 58 | 0.465 | 2,438 | 24 | 2,104 -> 31,360 |

The tool leaves out about 6 % more Anvilwing studs than the hand script did because it also
sweeps the neck, jaw and tail motion, not only the wings.

Each stud is 8 vertices and 12 triangles. Budget: one hero model at 40,000 triangles is fine on
a phone; a pen of twenty is not. For crowds, raise the pitch (fewer, bigger studs) or use the
studded model only up close.
