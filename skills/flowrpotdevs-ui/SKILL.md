---
name: flowrpotdevs-ui
description: "Design, animate, implement or critique Roblox in-game interfaces from a screenshot, motion reference or written brief. Use for HUDs, shops, menus, sliding panels, page transitions, button feedback, reduced motion and responsive UI kits, including Luau and Rojo integration."
---

# Roblox UI

Start from the image the creator wants to match, or their best description. Aim for a player who knows what to do, sees the result and can return to play. Match the requested output, whether a review, editable design, asset kit or working screen.

## Read the reference

- Open the supplied images at native size and at the intended viewport. Identify the game, player task, screen state and elements that must stay. If several references serve different purposes, assign each a role such as layout, finish or interaction. An existing game screenshot may show the problem, while a second image shows the target.
- Measure the biggest content blocks as fractions of the usable screen. Trace alignment, inner padding, corner shapes, edge thickness, type levels, icon framing, light direction, shadows and colors by function. Mark the play area and touch zones to protect. Separate observed facts from guesses about hidden states, fonts and animation.
- A good written brief is enough. Translate adjectives into visible choices. For “cozy potion bag, easy to use one-handed,” try a warm paper well, dark ink, broad bottle silhouettes, a persistent selected outline and a reachable Use button with the quantity beside it. Use project art to settle unspecified details. Ask for an image **or** a short description of the screen, primary action and desired look only if the direction is missing.
- Use [the pack study](references/ui-packs.md) when translating pixel art, nine-slice panels, bars or sprite sheets. For game-specific examples, consult [the screen studies](references/screens.md). Samples guide choices only when they fit this brief.

If the creator wants options, compare the same data, selection and viewport in each version. Vary one significant choice per direction, such as a grid with a separate preview, a list with inline detail or a full-height item stage. Explain which task each layout favors. Once a direction is chosen, record the shared rules before extending it to more screens. See the [worked shop example](references/shop.md).

## Build one working state first

1. Identify the source of truth for layout, inventory, prices, progression and controls. Read the project's instructions and inspect the current screen in context. Keep existing architecture, assets, events and public names when integrating.
2. Write the interaction in one line, such as “pick chair → preview in room → place or go back to the same shelf.” Decide what stays visible, what waits for an action and which information belongs next to that action. Resolve competing primary buttons by player state.
3. Build the hardest representative state first, with real icons, a plausible long label and the live background. Use a reusable panel, button and selected item to establish the visual language. Keep labels editable. Separate art, readable content, focus ring and hit area. Check the first version against the reference at equal display size before extending the set.
4. Cover the states the task actually needs. For example, distinguish locked from unaffordable and owned from equipped. Show why an unavailable choice is blocked. Provide a way back from previews, pending requests and errors. Preserve selection by stable identity, even if rows move. Let the server confirm rewards and purchases.
5. For Roblox implementation, use the project's existing UI stack. Respect screen insets, core controls and scrolling bounds. Anchor groups to their intended edges, let content drive lists, constrain scaling and reflow crowded layouts. Keep decorative images out of the input path. Route touch, mouse and controller activation through the same action, with visible focus, sensible neighbor order and Back behavior. Release listeners and restore input on close, interruption or respawn.

## Direct the motion

For an animated UI, read [the motion guide](references/motion.md). If a video is supplied, compare the trigger, direction, distance, acceleration, overlaps and resting frame. With a still or a description, preserve the approved resting design and treat timing as a proposal. Keep the control that initiated navigation steady. Slide the smallest group that explains what changed. Give Back a predictable reverse path.

Use the existing motion controller when one owns the target. For a free wrapper without one, adapt [Slide.luau](assets/Slide.luau). Commit selection and action state independently of animation. Test reversing a transition, repeated input, focus after settling, closing during work and changing Reduce Motion while a panel moves. Show moving work at normal speed, with a replay or short clip when useful. Identify the runtime used for the preview.

For [side entrances, shelves and scrolling](references/motion.md#side-entrances-shelves-and-scrolling), assign each menu an entry edge and give each gesture one owner. Let the native list handle wheel, thumb and touch. Ease explicit jumps to a selected item and yield to the player immediately. Check intermediate positions in Play, including a burst of wheel input and a mid-slide reversal.

## Prove the match

Compare the result and reference at the same aspect ratio. Check the silhouette and hierarchy first, then the spacing, type, material and states. Correct the largest visible mismatch and recheck it. A concept may be evaluated as a mockup. For functional work, exercise the real path from entry to result and back.

Use the smallest supported viewport, a wider view and relevant controls. Check the last item, long names, cutouts, text scaling, HUD over bright and dark gameplay, held movement during taps, fast repeated input and a failed or interrupted action. Pair color with shape or text. Keep essential feedback understandable with motion reduced.

Deliver the requested screen or files with a preview and a short account of what matched, what changed for playability and which device or runtime checks actually ran. Keep private work local unless the creator requests publication.
