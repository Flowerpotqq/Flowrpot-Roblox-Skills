# Roblox: rig, clips, tracks, layers, IK, tweens, traps

> Nothing here has been run in Studio by this skill's authors. Labels: [measured] by another
> skill's authors in Studio; [docs] Roblox documentation; [cited] a named developer; [estimate]
> reasoned. Source codes: SL = scenario-labs/skills, NL = nonlooped/roblox-suite, RB =
> TabooHarmony/roblox-brain, DT = dylantarre/animation-principles (all MIT). NL and RB material is
> adapted here in our own words (`THIRD-PARTY-NOTICES.md`).

## Rig

1. One Motor6D per moving group, parented under the child part; everything that does not move is
   welded; collisions off on moving parts. An AnimationController with an Animator, no Humanoid.
2. Pose name = child part name: unique, underscores only, one root; bone names from `rig.json`
   with dots turned to underscores (`Wing_L_1`) [docs].
3. `Part0.CFrame * C0 * Transform == Part1.CFrame * C1`; `C0` and `C1` set once at build, never at
   run time [docs].
4. Joint frame F from `rig.json`: origin at the pivot, **X on the hinge axis**, Y toward the next
   pivot. `C0 = Part0.CFrame:ToObjectSpace(F)`, `C1 = Part1.CFrame:ToObjectSpace(F)`; a hinge pose
   is `CFrame.Angles(a, 0, 0)`, a ball pose `CFrame.fromOrientation`. This matches the Blender
   bone's local X (`blender.md`), measured end to end in a replay to 1.3e-05 studs.
5. Joint helpers accept both Motor6D and AnimationConstraint. Bones move only the render: a
   skinned creature needs its own collider [docs].
6. Only moving groups get a joint; a hero creature needs about thirty. Gate clips past 180 studs
   on screen and code layers past about 45 studs (2 pixels of motion) [estimate]. Many NPCs:
   anchor and stop tracks out of range (halved server CPU in one shipped game) [cited].

## Clips

- Baked motion: KeyframeSequence, Linear, 30 keys a second. Hand-specified, partial or
  offset-timed clips: CurveAnimation (a folder per part with Rotation as Euler XYZ and Position,
  one MarkerCurve per marker name) [measured, SL].
- CubicV2 only; a loop ends on a copy of its first pose. In the Animation Editor, `Constant`
  easing is a snap.
- A layer clip has channels only for its own joints. In a code-built KeyframeSequence, poses only
  on the path to a keyed part get `Weight = 0` and keyed poses `Weight = 1`, or the parents
  override lower tracks (a waist read 0 instead of 30) [measured, SL].
- A changed clip is a new asset id. Ship uploaded ids the experience owner owns or is granted;
  only the person uploads.
- Testing: `AnimationClipProvider:RegisterAnimationClip` gives a temporary id (bare id, no
  prefix) that works in Studio only. A fresh clip reports `Length` 0 for 9-14 ms and does
  nothing until loaded: wait for `Length > 0`, with a bound [measured, SL]. Before measuring a clip
  in Edit, stop all tracks and step 0.5 s: a finished non-looped clip fades about 0.3 s into the
  next (31.8 against 22.5 deg) [measured, SL].

## Track lifecycle

`scripts/AnimationKit.luau` implements this.

| Step | Rule |
|---|---|
| Preload | `ContentProvider:PreloadAsync` on the Animation instances (never on tracks), only for the state about to play; a missing asset leaves gameplay valid and warns |
| Load | once per Animator per clip, when the model spawns, never in an input path; keep the track in your own table (limit 256 tracks per Animator). Whether a second `LoadAnimation` of the same Animation returns the same track is disputed (NL says yes; our notes say a new track), so never rely on either |
| Play | `Play(fade, weight, speed)`, fade default 0.1 s; never play an action without a fade; `TimePosition` only after `Play` |
| Mid-play | `AdjustWeight`, `AdjustSpeed`; `Speed`, `WeightCurrent`, `WeightTarget` are read-only. A fade has settled when `abs(WeightCurrent - WeightTarget) < 0.01` |
| Mute | `AdjustWeight(0.0001)`, not 0; after `Stop`, `AdjustWeight` does nothing until `Play` |
| Stop | always with a fade: `Stop(0)` can freeze Motor6Ds |
| Signals | `Stopped` fires when the fade begins, on a natural end and on an explicit `Stop`: chain the next move here and guard the explicit case. `Ended` fires when the track no longer touches the pose: clean up here. Markers fire within one frame (266 ms for a 250 ms marker at speed 2); `Stopped` at 500 ms, `Ended` at 816 ms [measured, SL; RB agrees] |
| Loops | count cycles with `DidLoop`, not the clock; one pass lasts `Length / Speed` at constant positive speed (speed 0 pauses: never divide by it) |
| Matching | match tracks across client and server by `AnimationId`, not name [measured, SL] |
| Removal | on the model's removal (`AncestryChanged` with no parent, or `Destroying`), stop every track with a fade and disconnect every marker, `Stopped`, `Ended` and `DidLoop` connection |
| Never | `Humanoid:LoadAnimation` (deprecated); polling `TimePosition` for timing; `KeyframeReached` for new work; timing hits with `task.wait` |

## Layering

- Priority order: Core < Idle < Movement < Action < Action2 < Action3 < Action4. The enum numbers
  are not ranks (Core is 1000) [measured, SL; NL and RB agree].
- Tracks blend per joint from high priority down until the weights reach 1. A higher priority
  wins only the joints it keys, but an identity key still claims its joint. Equal priority blends
  by weighted mean (90 and 60 deg give 75; weights 1 and 0.25 give 84) [measured, SL].
- One priority table by job; two tracks share joints at one priority only if their weights sum
  to 1. Never one low priority for everything (idles fight actions) or Action for everything.
- Animation graphs (since July 2026) offer masks, additive layers and one-shots inside one track
  [docs]; version 1 uses plain tracks, and the layer table maps onto graph nodes later.

## Code layers

> **1.0: the all-code route.** For creatures that walk with pinned feet or must stay alive in a crowd,
> skip the Animator entirely: an anchored root moved by `BulkMoveTo`, `Motor6D.Transform` written by
> one PreSimulation loop, LOD with a cap. That is `scripts/AliveKit` (`alivekit.md`; not yet run in
> Roblox). The rules below are for code layers on top of Animator clips.

- Write `Transform` only in one shared `RunService.PreSimulation` handler (one argument, dt;
  `Stepped` passes time, dt), after the Animator and before physics [measured, SL: a 45 deg layer
  held 41.9].
- One owner per joint, set with `=`; hand-overs fade 0.15-0.25 s. Multiply onto a clip's pose
  only when `Animator.EvaluationThrottled` is false. Code layers do not replicate.
- Look-at in `rig.json` axes: yaw = atan2(d.X, d.Z), pitch = -asin(d.Y); an exact critically
  damped spring; `math.noise` never on integer inputs (it returns 0).
- Blink in code: close 0.06 s, hold 0.04, open 0.10; gap 2.5-6 s; 15% doubles; brow
  1/30 s late, dip at least 0.15 stud.

## Markers, effects and the server

- Effects fire from `track:GetMarkerReachedSignal(name)` on the machine that plays the clip, with
  detail in the marker's parameter string. Keep handlers small; defer gameplay side effects with
  `task.defer` so the animation evaluator does not stall.
- Markers are timing hints, never proof. Damage, rewards and progression are decided by the
  server: distance, facing, timing window, state, stamina. A disabled effect never changes a
  gameplay result.
- A creature that is not a player's character: the server sets `State`, `StateAt` and target
  attributes; each client creates the Animator, plays the tracks, runs the code layers and fires
  the effects. Nothing replicates (`Priority`, `TimePosition` and `Transform` do not anyway).
- A player's own character: tracks played on the client replicate through the Animator only if
  the experience or the player owns the asset. NPC tracks that gameplay depends on are played by
  the server [docs, NL].
- Markers can start a UI tween, an IK reach, a sound or a hitbox window on the server's own
  timeline; the same marker starts the effect and its sound.

## Server Authority projects

- Synchronized animation logic shared by client and server runs in `RunService:BindToSimulation()`
  (needs `Workspace.UseFixedSimulation`). Camera, particles and sound stay outside it.
- Rollback can stop or replace tracks: keep the animation id in state and look the track up again
  each tick (`Animator:GetPlayingAnimationTracks()` and match `Animation.AnimationId`) instead of
  caching handles. At most 8 active tracks per Animator [docs, via SL and RB].
- Predicted effects must be reversible: drive them from synchronized state and cancel them when a
  rollback changes it; skip one-shot presentation while `RunService:IsResimulating()` is true.
- `BindToAnimation` runs at a fixed rate; do not assume it runs before Animator updates unless
  `UseFixedSimulation` is on [docs, NL].

## IKControl

`scripts/CreatureIK.luau` implements this. Off by default.

- Type `Position` (or `LookAt` for a head), `ChainRoot` the highest joint that may bend,
  `EndEffector` the foot or head, `Target` an Attachment, and a `Pole` for the knee direction.
  Smooth with `SmoothTime`; Weight 0.999, because 1.0 twisted a neck [cited]; one cited head setup
  reached 0.05 deg from its target [measured, SL].
- Limits: a HingeConstraint (or BallSocketConstraint with `LimitsEnabled` and an `UpperAngle`,
  e.g. 80 deg for a wrist) in the same model, its two attachments placed exactly at the Motor6D
  pivot (`C0` on Part0, `C1` on Part1). A HingeConstraint turns about its attachment's X axis, the
  same as the joint frame's hinge axis, so the attachments take `C0` and `C1` unchanged. Without
  limits, knees and elbows bend backwards.
- Keep the target within 95% of the chain's reach. `Weight = 0` still costs: disable
  instead. Run it where the creature animates (each client); one cited setup creates look-at IK
  on the server for player characters. Tune live in a Play session.
- Markers can switch an IKControl on and off (a foot plant, a grab).

## TweenService

- Only non-joint properties, on the client: the root's position, the model's pivot or scale,
  lights, transparency, colour, UI around the creature (health bar, cooldown ring). Never `C0`,
  `C1` or `Transform`, which the Animator owns.
- Easing values for joint keys come from `TweenService:GetValue`, baked into linear keys; eleven
  styles, never Bezier or Spring.
- One tween per property at a time: cancel the old one before starting a conflicting one. Chain
  phases on `Completed`; `Completed` also fires with `PlaybackState.Cancelled`, so check the state
  and the owner before destroying a shared or pooled target. Destroy tweens and disconnect handlers
  when their owner goes. Never start a tween every frame for a value computed once.
- UI motion in scale with an AnchorPoint (plus `UIAspectRatioConstraint` when size is tweened);
  fade a whole panel through a CanvasGroup's `GroupTransparency`; text reveals through
  `MaxVisibleGraphemes`.

## Example: a dragon with 32 joints

Root (anchored) > Body > Neck_1 to Neck_3 > Head > Jaw, Eyelid_L/R, Brow_L/R; Wing_L/R_1 to 3; four
legs of 3; Tail_1 to 4.

- Clips (24 joints): Breath (Body, tail; Idle), Stand (legs; Idle), WingRest (wings; Idle), Flap
  (wings; Movement, 0.9 s), Walk (legs; Movement), Jaw (Action), Roar and Hit (all but lids and
  brows; Action3). Action4 spare, Core unused.
- Code (8 joints): Neck_1 to 3 and Head (look-at shares 0.15, 0.20, 0.25, 0.40; half-lives 0.30-0.12 s; limits 70 and 35 deg; drift at 0.3 Hz; breath sine), lids and brows (blink). Code
  releases the neck during Roar and Hit.
- Hinge axes in model space (+Z front, +X left): left wing (0, 0, 1), right wing (0, 0, -1), jaw
  and lids (1, 0, 0), legs (-1, 0, 0); neck, head, tail and brows turn two ways, so each is two
  bones at one pivot.

## Traps

Pose easing direction reads reversed from TweenService. A graph's NPC template plays on the server.
Frame rate and input latency differ by device: judge easing on a real phone and profile many
creatures with the MicroProfiler.

## Where sources disagree

- Key rate: SL bakes 24 fps (citing two animators; measured one key per frame on dense import);
  DT and we bake 30 or 60. Our curves are sparse, so the bake rate does not set the key count.
  Settle with a side-by-side (lessons, open question 1).
- One source says Core is the highest priority and `Stopped` fires after the fade; SL measured the
  opposite, and NL and RB agree with SL. We follow SL.
- Track caching: NL says the same Animation returns the same cached track; SL and RB say do not
  cache under Server Authority. We keep our own table and look tracks up after rollback.
- IK placement: our layer runs IK on the client; a cited setup creates look-at IK on the server.
- DT says "never leave curves linear"; SL measured VECTOR (linear) handles keeping a planted heel
  from slipping. Both hold: linear for plants and bakes, eased between poses.
- One animator judges only from the shot camera; others (and we) pose from all directions.

## Unverified (test on the first build)

Container poses masking lower layers; `Transform` reset on unkeyed joints; root pose naming;
temporary ids in a live server; Euler curve units; MarkerCurve placement; CubicV2 direction; the
axis-table signs; joint cost on phones; IK order and the Pole bug; Motor6D after the avatar
changes of 2026; script-built graphs.
