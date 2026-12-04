# Effects timed to the motion

> Values are [estimate] unless labelled. Effect phases, pooling, attachment and flipbook notes are
> adapted from TabooHarmony/roblox-brain (MIT; see `THIRD-PARTY-NOTICES.md`). Frames at 30 fps
> unless stated.

## Design an effect before wiring it

Start from the gameplay signal (where the hazard is, when contact happens, what changed) and shape
four phases, one job per layer: **warning** in the anticipation (what is coming and where; must
read as different from the hit), **contact** on the contact frame (impact point and direction,
a clear silhouette before any secondary layer), **peak** a few frames later (ring, sparks, debris;
brief, dense spectacle only on rare events), **decay** in the settle (dust, smoke, glow; quiet, low
contrast, fading to nothing).

- Test the silhouette with sound and post-processing off, at game distance, on dark and bright
  backgrounds; a slash's tapered tail trails its direction of travel.
- Stagger the layers; nothing appears and vanishes on the same frame.
- A natural effect is several behaviours (a water hit: surface ring, heavy splashes, fine
  droplets, mist), each with its own lifetime, speed, size and transparency. A bright fill with a
  darker edge beats stacked unrelated shapes.
- Under Reduce effects or reduced motion, drop nonessential layers before the contact cue.

## Which effect on which beat

Times relative to the contact frame C.

| Beat | Effect | Starts | Ends | Typical values |
|---|---|---|---|---|
| Anticipation | charge glow (PointLight, Neon, emissive pulse) | first frame | C | brightness 0-1, Quad In; pulse 6-10 Hz in the last third |
| Anticipation | gather particles, drawn inward | 20% in | C - 2 frames | rate rising; lifetime 0.2-0.4 s |
| Anticipation | ground tell for enemy attacks (ring, shadow) | first frame | C | grows to the hit area by C |
| Action | weapon or limb trail | first frame of the action | C + 2, then fades over its lifetime | lifetime 0.10-0.25 s; width tip to root, tapering to 0 |
| Action | stretch or ghost copies | fastest 1-3 frames | C | see smears |
| Action | whoosh | 1-2 frames before the fastest frame | | |
| Contact | hit-stop, impact frame, contact sound, camera trauma | C | C + hit-stop | `timing.md`, attacks |
| Contact | flash, core burst | C (or the first frame after the freeze) | 0.05-0.15 s | snaps on, fades slowly |
| Peak | ring or shockwave | C + 1-2 frames | 0.25-0.5 s | grows fast, slows |
| Peak | sparks, debris | C + 2-4 frames | 0.3-0.8 s | fast out, drag |
| Follow-through | trail fades; embers follow the weapon | C + 2 | + 0.3 s | |
| Decay | dust, smoke, lingering glow | C + 4-6 frames | 0.5-1.5 s | slow, low contrast |
| Cycles (flap, walk) | a puff per beat: dust at each footfall, or a downstroke near the ground | a marker each cycle | 0.3-0.5 s | scaled by weight |

Trails by move:

| Move | Lifetime | Segments at 60 fps (30) | Width | Notes |
|---|---|---|---|---|
| Light swipe | 0.08-0.12 s | 5-7 (2-4) | part width to 0 | too few slabs at 30 fps: use a crescent mesh or a Beam tail |
| Sword slash | 0.15-0.25 s | 9-15 (5-8) | blade length at the head, 0 at the tail | attachments at the blade's root and tip |
| Heavy slam | 0.25-0.35 s | 15-21 (8-11) | wide, width scale 0.7-0.2 | add a thinner bright core |
| Wing downstroke (take-off) | 0.20 s | 12 (6) | wing tip only, thin | near the ground or on a boss only |
| Tail sweep | 0.30 s | 18 (9) | tail-tip height | plus ghost copies |

Lightning trail: 8-16 segments per bolt (depth 3-4; 32 only on a hero effect); redraw every
2-4 frames at 60 fps (15-30 Hz), every 1-2 at 30; bolt life 0.10-0.20 s (2-3
redraws); sideways offset 10-15% of the bolt length; width 0.15-0.4 studs with a core
at half that; 0-2 forks at half depth. Each redraw is a flicker: keep the lit area small or cap
bright redraws at 3 a second.

## The hand-off row

One row per effect in the brief; a VFX pass builds from this alone.

| Field | Example (dragon bite) |
|---|---|
| Name | `BiteSnapBurst` |
| Marker | `Contact`, parameter `heavy` |
| Phase, beat and offset | contact, + 0 frames |
| Attachment | `Head/JawTip`, world-aligned |
| Kind | burst plus ring |
| Size | 0.6 x head width |
| Duration | 0.12 s burst, 0.35 s ring |
| Colour and value | near-white core, species colour edge |
| Sound | `BiteClack`, on the same marker |
| Camera | trauma 0.5 |
| Flash budget | silhouette only |
| Owner and cleanup | pooled; reset on return |
| Off under Reduce effects | ring and flash |

Standard marker names: `AnticipationStart`, `ActionStart`, `Contact`, `FollowEnd`, `FootDown_LH`
(LF, RH, RF), `WingDown`, `BlinkShut`, `JawOpenMax`, `LoopPoint`. One marker name with a parameter
string ("left,heavy") beats many names.

## Impact frames and smears on rigid parts

| Recipe | What changes | Frames at 60 (30) | Counts as flashes | Use for |
|---|---|---|---|---|
| Silhouette flash | Highlight on attacker and victim: fill white, fill transparency 0-1 | 2 on, 4-6 fade (1 on, 2-3 fade) | 0 if under a quarter of the screen | Medium hits; the safe default |
| White frame | full-screen ColorCorrection brightness up, or a white overlay, snap on, fade | 1-2 on, 6-10 fade (1, 3-5) | 1 | Heavy hits |
| Two-tone frame | ColorCorrection saturation -1, contrast up; attacker and victim Highlighted in opposite tones | 2-3 (1-2) | 1 | Heavy hits, finishers |
| Inverted frame | dark overlay with white Highlight silhouettes (no invert switch is known) | 1-2 (1) | 1 | finishers only |
| Full sequence | two-tone, white, normal | 2 + 2 + fade (1 + 1 + fade) | 2 | once per fight or reveal |

Limits: full-screen flashes at most 3 in any second [cited], design target 2, so at most one full
sequence a second; on combos a silhouette flash per hit and a full-screen flash on the last only;
never saturated red full-screen flashes; the shortest impact frame is 1 frame at the playback rate
(33 ms at 30 fps reads; never half frames); Reduce effects replaces every full-screen flash with
the silhouette flash; the impact frame starts on the contact frame, inside the hit-stop. Keep
screen effects local, brief and optional, and never over an enemy's telegraph or the player's
next input.

Smear stand-ins [smear kinds and 1-2 frame length cited; Roblox mapping estimate]:

| Anime smear | Rigid-part stand-in | Values | Frames at 60 (30) |
|---|---|---|---|
| Elongated in-between | scale the part along its travel, thinner across | 1.3-2.0 x long, 0.8-0.9 x across; only above about 600 deg/s or 40 studs/s | 2-3 (1-2), centred on the fastest frame |
| Multiples | 2-4 anchored, non-colliding clones along the arc | transparency 0.5, 0.7, 0.85; one frame of travel apart | each lives 3-5 (2-3) |
| Duplicated parts | a fainter copy of the limb one frame behind | transparency 0.6 | action beat only |
| Smear trail | a Trail on two tip attachments, or a crescent mesh | lifetime 0.10-0.25 s; width from blade length to 0 | action beat, off 2 frames after contact |
| Blob | one stretched Neon part in the weapon's colour | covers the arc between two frames | 1-2 (1) |
| Motion lines | speed-line particles or beams along the velocity | | action beat |

A smear is worth it when the part moves more than about a quarter of its own length per frame; a
90 deg slash in 2 frames at 30 fps always qualifies.

## Building, pooling and cleanup in Roblox

- **Bursts:** a cloned emitter with `Rate = 0`, then `Emit(n)`, removed after its longest
  particle lifetime; shape over life with `NumberSequence` and `ColorSequence`; a few reusable
  templates, not a new emitter per hit.
- **Continuous emitters** stop cleanly by `Enabled = false`, letting live particles expire, then
  destroying (destroying kills every particle at once). `Sparkles`, `Fire` and `Smoke` have fixed
  looks and no `Emit`: placeholders only.
- **Flipbooks:** `FlipbookLayout` matching the image (`Custom` with `FlipbookSizeX`/`Y` for
  non-square grids); `FlipbookMode` `OneShot` plays once over the lifetime, `Loop` repeats;
  `FlipbookStartRandom` with `FlipbookFramerate` 0 picks one static frame per particle. Pad frames
  against bleeding; paint tintable shapes in neutral values on transparency. Low-memory clients
  may drop expensive flipbooks.
- **Trails and beams** need two attachments on stable parts that live as long as the effect and
  move with the animated part; remove the trail with its owner.
- **Pool** frequent effects (hit sparks, footstep dust). On return, reset parent and enabled
  state, attachments, transparency, colour and size sequences, tweens, connections and expiry.
- **Owners:** `Debris:AddItem` for a simple one-shot; an owner object when the effect has
  connections or can be cancelled. A move that can restart needs an idempotent trigger.
- **Readiness:** a replicated model's attachments may arrive after it: wait with a bound, apply
  once, cancel pending work when the model is removed.
- **One property, several phases** (rise, hold, exit): start each tween after the last completes
  under the same owner; `TweenInfo.DelayTime` is not a queue.
- **Budget the simultaneous view** (several players repeating the move near the camera, on a
  phone, low and high graphics): screen coverage, overlap, lights and unique animated textures
  cost more than the emitter count suggests. Scale secondary layers before the contact cue.
  Particles, beams, trails and lights do not render in a ViewportFrame.
- Inspect imported effect scripts before running them; rebuild with your own assets when the
  rights are unclear.
