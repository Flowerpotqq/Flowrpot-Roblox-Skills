# AliveKit: one shared script, one row of data per species

> New in 1.0. `scripts/AliveKit/` is Luau that has **not been run in Roblox**: not type-checked,
> not linted, not played. Its maths was measured in a Python mirror (`alive.md`, `walk.md`). The
> open engine questions are at the end, with the test that settles them.

## The route: code, no Animator

- The creature's body part is the **anchored root**. The kit moves every root once a frame with
  `workspace:BulkMoveTo(parts, cframes, Enum.BulkMoveMode.FireCFrameChanged)` in one
  `RunService.PreSimulation` handler for all creatures.
- Each joint is a `Motor6D` whose X axis is the hinge. The kit writes
  `Motor6D.Transform = CFrame.Angles(math.rad(angle - rest), 0, 0)`. Never `C0` or `C1`.
- **No Animator** in the model: an Animator overwrites `Transform` before PreSimulation, even with
  nothing playing [read: Motor6D reference, a 2023 bug report]. Authored one-shots (a roar, a reveal)
  can still be clips on an AnimationController, never on the same joints at the same time as the kit.
- Why code and not clips: only code pins a foot in world space, and it needs no upload. Clips cannot
  move an anchored root, and the Animator's LOD throttle is documented for remote characters only.
- Client-side and cosmetic: every client animates what it sees. The server sets state (collected,
  asleep) and checks every hit itself; markers are hints for effects.

## Using it

```lua
local AliveKit = require(path.to.AliveKit)
local h = AliveKit.register(model, "StandinBiped") -- a name in Rows.species, or a row table
h:onMarker(function(name) ... end)                  -- returns a disconnect function
AliveKit.junkLanded(position)                       -- an object landed at a position: creatures in startle
                                                    -- range startle; it is also a point of interest to look at
h:collected()                                       -- the happy hop
h:setSpeed(studsPerSecond)                          -- walk (rows with legs.mode "pinned")
h:setPivot(pivot)                                   -- the game moved it to a new home spot
h:unregister()                                      -- writes the rest pose; destroyed models leave by themselves
```

`register(model, row, opts)`: `opts.seed` (the phase and every random roll), `opts.sleepAfter`
(seconds idle before sleep), `opts.root` (default `model.PrimaryPart`), `opts.base` (the file frame
in the world; default the pivot turned half round), `opts.eyes` (parts the blink scales shut, for box
stand-ins). Read-outs: `AliveKit.count()`, `AliveKit.lastStepMs`, `AliveKit.tiers`. The step is
labelled `AliveKit` in the MicroProfiler.

**The model must have:** a PrimaryPart (the anchored body); one Motor6D per row bone, **named as the
bone** ("Neck.1"), X on the hinge, `C0` at the rest angle; the joined parts unanchored; its pivot at
the file origin facing the file's +Z. A rig builder makes this from `rig.json` (`rig.md`). A
`restDegrees` attribute on a motor that disagrees with the row prints a warning, and so does a row
bone with no motor.

**Stud builds** (1.3): their `<Model>Setup.luau` makes this layout: the body anchored and set as the
PrimaryPart, every other part unanchored and massless, one Motor6D per joint named as the bone with X
on the hinge, the pivot on the ground under the body [read in the Setup files, not run]. A bone with a
`scaleRange` (a cheek puff) has a Motor6D that only places its pivot: leave it out of the row's hinge
bones and drive its size in code. The Setup leaves the body CanCollide true: turn it off for a
displayed creature (`game-motion.md`, section 4).

## The rows

Rows are JSON, turned into Luau by `python scripts/gen_rows.py ROWS_DIR OUT_DIR` (keys starting
with `_` are notes and are dropped). The examples are in `scripts/alivekit-rows/`; the generated
example is `scripts/AliveKit/Rows/`.

**Shared (every creature):** `shared.json` (frame rate, the gait gravity 35, breaks, blink, look-at
scores, sleep, startle habituation, airborne feet, LOD, chain spring, loop periods), `rarity.json`
(`alive.md`, Rarity rows), `reactions.json` (light and heavy startle, happy hop and shift).

**A reaction** is tracks of keys `[t, value, ease]` or `[t, value, "arc", height]` (the ease shapes
the segment that ends at that key) on channels, plus `markers [[t, name]]` and
`impulses [[t, chain, amount]]`. Times are seconds, stretched by the rarity's `timeScale`.

**A species row**, field by field:

| Field | What |
|---|---|
| `name`, `rarity`, `size` | the module name; picks the rarity row; the longest side of the model's box in studs (scales the loop periods) |
| `rangesMeasured` | true only when the limits come from the build's `ranges.md` (`rig.md`) |
| `bones` | per bone: `rest`, `lo`, `hi` in degrees (clean range), and for leg IK and previews `parent`, `axis`, `pivot` |
| `loops` | breath, drift, sway, shift: `base` period name, `shape`, `markers`, `drive` = `[target, amplitude, lagFrames]`; a target is a bone or `body.rise`, `body.roll`, ... |
| `chains` | per chain: `links`, `driver` (what swings it), `impulse` scale; optional `mirror` links and `mirrorLagFrames`. Reactions kick the chains **named `tail` and `ears`** (the names in `reactions.json`): name a species' chains to match, or add impulses for other names there |
| `blink` | `lids` (lid bones; the lid part shows only while a blink plays), `hidden`, `open`, `closed` angles, `brows`; or `eyes = true` for stand-in eye boxes. **Painted eyes:** `"blink": {"eyes": false, "brows": []}` (the key must be there) |
| `look` | `pivot` (the head point), `halfLife`, `yaw` and `pitch` as `[bone, gain]` (gain ±1 by the sign in `ranges.md`; an empty list when there is no such joint), `yawLimit`, `pitchUp`, `pitchDown`, `bodyTurn` (`"turnInPlace"` for a walking biped, else `"none"`) |
| `channels` | how a reaction's normalised channels (`head.pitch`, `neck.lift`, `wing.flare`, `frontFoot.lift`, `body.rear`) map to **bones**: `[bone, degrees per unit, lagFrames]`. `body.pitch` and `body.roll` cannot be targets; the body is scaled by `body` below |
| `body` | `tiltPivot`, `rearPivot`, `rear` (degrees per unit), `pitchLimit`, `rollLimit` (the planted-feet budget, `walk.md`), `rise` (scales the reaction tables' body rise, which is in studs for a creature about 5 studs tall: about size / 5 for a light row with knees; **rigid legs cannot crouch**, so the light hop's crouch of -0.152 × `rise` sinks their feet: keep `rise` at 0.6 or less, or 0, and check the feet), `shift` |
| `sleep` | `nod` as `[bone, degrees]`, `brows` |
| `legs` | `mode` (`"pinned"` walks, `"rigid"` stands), `type` (`"K"` hip-knee-ankle; `"A"` rigid shank), `biped`, `list` of legs: `name`, `hip`, `knee`, `ankle`, `kneeSign` (+1 or −1: the way the knee bends as the leg shortens; left out, the kit takes it from the as-built bend, and a straight as-built knee gets +1, which may be the wrong way: set it so the bend moves the shin's lower end toward the back for a knee that bends backward), `offset` (when the leg lifts, as a fraction of the cycle), `footDrop` (the planted ankle pivot's height above the ground), and for type A `soleHalfWidth` (ankle-to-outside-sole distance) and `soleZ` (forward coordinate of the support edge), measured from the baked foot; `walk`: `enabled`, `stride` (studs a cycle, before the reach cap), `swing` (seconds in the air), `apex` (the ankle's lift at mid swing), `speed` (the design speed the tests and previews use; the game sets the real one with `setSpeed`; the kit walks a row when `mode` is `"pinned"`, and `enabled` is only a note for people), `reach` (share of full stretch, 0.995), `turnRadius` and `turnRate` (a biped's turn in place) |
| `breaks` | which idle breaks it may roll (`"glance"`, `"shift"`); list both |

**Signs:** every angle turns about the bone's `axis` by the right-hand rule, as `rig.json` counts. A
front knee may bend at + and a hind knee at −: read each bone's "+ moves" column in `ranges.md`.

Build a row from the brief and `ranges.md`, never from guesses (`built-model.md` has the route): every `lo`/`hi`, look limit and
channel gain must keep the poses clean. Set `rangesMeasured` to false and say so in the report when
the limits are guessed.

## The phone test (run once per project, before trusting the cap)

A test place with box stand-ins and a panel: 1, 8 and 20 creatures; modes none, code (the kit) and
clip (the same idle as an uploaded clip); a 3 s walk.

1. In Studio first: no errors or `AliveKit:` warnings; stand-ins on the floor and facing the camera;
   the whole body hops with the limbs attached (if the limbs stay behind, `BulkMoveTo` does not carry
   the joined parts); blinks; feet planted on the walk.
2. On a phone (publishing a test place and uploading the clip are for the person to do):
   landscape, graphics quality fixed, plugged in, 15 s after each switch. Read the MicroProfiler's
   frame time and the `AliveKit` label, `lastStepMs`, FPS and memory for each mode and count.
3. A proposed pass line (set your own): the `AliveKit` label at 20 averages 1.0 ms or less, worst
   2.5 ms; code costs at most 3 FPS and 1.5 ms over none at 8 and 20; 20 costs at most 1.5 × 8 (the
   cap works). If it fails, lower `lod.cap` (8 to 5) and test again.
4. **For a game with a crowd** (many players, each with an area full of creatures) the same test
   continues at one area's load, half and the full load, with real builds in every area: the method,
   what to count and the budget table are in `game-motion.md`, section 4. Every pass line stays
   proposed until a phone has run it.

## BodyTrack (an add-on for baked clips)

A KeyframeSequence turns Motor6Ds; it cannot move the anchored body. `BodyTrack.luau` plays the body part
of a clip (a hop's rise, a spin's turn, a crouch, a rear-up) from `body_track.json`:

- `BodyTrack.new(track)` checks it (frames 1/fps apart, every channel a number); `:sample(t)` gives the five
  channels, linear between frames, held at the ends, wrapped for a loop; `:matrix(t)` gives CFrame.new's
  twelve numbers; `:cframe(t)` the CFrame.
- `BodyTrack.play(model, track, opts)` moves the model's anchored PrimaryPart each PreSimulation:
  body = base · offset(t) · (base⁻¹ · body at start), base = the model's pivot turned to the file's +Z.
  `opts.syncTo = AnimationTrack` follows that clip (it waits for the clip to start, because a fresh clip
  reports Length 0 for a few milliseconds); else `opts.speed`. `opts.onDone` runs when a one-shot ends;
  `stop()` puts the body back.
- While a baked clip plays on a model the kit also drives, unregister the kit's handle first and register
  it again after: the kit writes `Motor6D.Transform` in PreSimulation, after the Animator, so it would win.
- Tested headless: `lune run scripts/AliveKit/spec/BodyTrack.spec.luau` (11 checks: the matrix against the
  Python's own body_matrix to 1e-9 on a one-shot spin and an 18 s loop, the samples, the ends, the loop
  period, an orthonormal rotation, refused bad tracks). `spec/make_bodytrack_vectors.py` rebuilds the vectors
  from any `body_track.json`. `play()` has not run in Studio.

## Unverified (the phone test settles them)

- `BulkMoveTo` carrying the Motor6D-joined parts with the anchored root.
- `Transform` written in PreSimulation holding with no Animator.
- The cost per creature and whether 8 fully alive creatures fit a phone frame.
- Python and Luau agree by reading, not by running side by side.
