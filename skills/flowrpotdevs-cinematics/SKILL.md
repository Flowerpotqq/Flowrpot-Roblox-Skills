---
name: flowrpotdevs-cinematics
description: Direct, implement or review custom Roblox model reveals, entrances, item showcases and cutscenes. Coordinate rig acting, props, camera, miniature sets, audio, screen effects and the transition back to gameplay.
license: MIT (see LICENSE)
metadata:
  version: "1.0"
---

# Direct a model reveal

## Read the brief before choosing a shot

Identify the audience, subject, signature detail, mood, framing, duration, aspect ratio, audio and effects preferences, ending and deliverable. Take explicit choices over examples. Keep exclusions, supplied timings and locked tracks intact through revisions. Ask only about genuinely conflicting or consequential missing choices. If invited to invent, state a few assumptions and proceed. For an open pitch, offer distinct actions that use the model differently.

A request for a storyboard ends with shot directions and timecodes. A camera-only edit preserves the acting. For implementation, inspect the target project's conventions, scene controller, camera owner, input handling and available assets first. Keep a new prototype local when there is no host project. Do not require a specific game, rarity, reward screen or sibling skill.

## Start with the action

- Review the model from its intended viewing angle. Determine actual bounds, standing height, pivot, front and up, joint parents, clean signed ranges, attachments and existing clips. Use the same revision as the animation. Never infer joints from the subject's name.
- With `flowrpotdevs-model`, request the model, `rig.json`, dimensions, socket names and contact proof. With `flowrpotdevs-animation`, read the selected clip, rest binding, markers, root track and final pose. With another tool, map equivalent data explicitly. For a rigid object, use its pivot, environment or camera for motion. Ask before modifying the source rig.
- Choose an action that reveals something particular. A buried animal's ears can twitch before it digs free. A giant whose horns form an arch can turn through it and catch a crown. A silent product shot might reveal the engraved underside with a single slow turn. Keep the action readable without decorative effects.
- A useful starting pattern is clue, action, consequence, clear hold. Change it for an immediate reveal, comic pause, seamless loop, locked composition or user-specified sequence. For articulated turns, moving platforms, waves and lightning see [staging and motion](references/staging.md).

## Share time across departments

Write a beat sheet in seconds. Mark takeoff, contact, holds and the handoff before authoring props, joints, lens, sound or effects. Drive them with one normalized clock `k = clamp(elapsed / duration, 0, 1)`. Preserve absolute contact times when promised. For a shorter replay use a separate plan if music or physics prevents proportional retiming. Identify angle units explicitly and convert once.

The [worked example](README.md) compiles a shot with [timeline.py](scripts/timeline.py). It can resolve named motion markers, check duration and match rig names. For playback, adapt the [Luau clock](scripts/RevealClock.luau) to the existing controller or use the host clock. Never drive the same track from two clocks. A plan is useful without a runtime.

## Stage and shoot

1. Work on a disposable actor or a preview copy. Preserve approved proportions, materials, accessories and variant details. Evaluate the root, then named joints in parent order, then the posed sockets for attachments. Rebind if rest changes. Check limits and combined poses. Share the prop transform through the last grounded frame.
2. Compose for the widest requested shot. Measure the frame using actual bounds through the move. Keep the face or signature detail, silhouette, contact surface and important controls visible. Use standing heights to scale a miniature. Verify screen directions in the real camera. Keep other players and the live map outside the set.
3. For grand reveals, layer a near silhouette, physical landing surface, landmark and distant horizon. Echo the subject in the landmark. Let one event travel through the set, such as lamps dimming with distance after impact. For a minimal brief keep only the surfaces needed to read the action. Light for separation at the target display size.
4. Follow the gesture with the lens. Hold on contact long enough for the requested emotion. Inspect the leading edge, tail and eyeline through camera pushes and the final blend. Match the host's required framing, field of view and actor transform at the last frame. Loops need matching position and velocity.
5. When requested, anchor trails to moving sockets, beams to both endpoints and brief particle bursts to physical contact. Keep highlights away from the focal point. Avoid strobing. Respect user sound settings and reduced motion. Suppress duplicate flashes or calls. Reuse objects and reduce density to the device budget before removing story beats.

## Exit and verify

The host owns eligibility, skip policy and the final screen. Keep gameplay and rewards server-authoritative and independent from presentation completion. Route normal finish, skip, replacement, errors and interruption through a single cleanup. Disconnect updates, cancel delayed work, stop audio and effects, restore changed joints, visibility, camera, lens, controls and UI, and remove the temporary set. Give reduced motion a readable still or the specified alternative.

Review the opening, anticipation, contact, payoff and exit in motion. Compare the first play with a repeat, listen for late cues, and inspect the frames on either side of contact. Check narrow and wide framing, HUD overlap, size extremes, variants, reduced motion, interruption and replay. Look for frozen limbs, foot drift, prop gaps, leftover effects and camera jumps. Fix the weakest beat and retest the same interval. Stop when the brief reads and the transition is clean.

Report the output paths, chosen assumptions, tested cases and unresolved risks. Distinguish simulated checks, rendered previews, private Studio runs and real devices. Label retimed footage, injected outcomes or substituted audio. A preview cannot prove a gameplay reward. Do not publish a place or upload assets as part of a preview.
