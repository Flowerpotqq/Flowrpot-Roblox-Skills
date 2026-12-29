# Motion for Roblox interfaces

Use movement to answer one question at a time. Where did this panel come from? Which page did I reach? Which object just changed? If the resting image and the trigger already make the change obvious, a simple state swap may be enough.

## Read the reference

For footage, record a few frames before input, the first moving frame, the midpoint and the first settled frame. Measure time from timestamps, or use frame difference divided by the known frame rate. Express travel as a fraction of the **parent's** usable width or height. Compare the fraction travelled halfway through. A fast start followed by braking suggests ease-out. Identify anything held still and any point where controls become usable. For a still, describe the proposed movement separately from what the picture establishes.

Build the settled poses first. Test one open → choice → Back sequence at normal speed. Watch again at half speed for a one-frame flash, duplicated labels, wrong turn direction or late focus. A slow replay diagnoses defects. Judge responsiveness at full speed.

## Worked study · a sci-fi furniture shop

These values describe a working browser prototype in a 1200 × 675 design space. Adapt them to travel and frequency. [Carbon's motion guide](https://www.carbondesignsystem.com/building-blocks/foundations/motion/overview) relates duration to distance and distinguishes entering, leaving and moving within a view. [Roblox UI animation](https://create.roblox.com/docs/ui/animation) explains the corresponding properties and easing options. The times below are design choices.

| Trigger | Moving group and path | Timing | What stays put |
|---|---|---|---|
| Open | Shell rises 132 design px while appearing. Shelf follows by 44 px. | 280 ms ease-out, shelf 200 ms after a 60 ms delay | Gameplay camera and backdrop |
| Next or Previous | Inside a clip, push the old shelf left and the new one in from the right. Reverse both paths for Previous. | 260 ms cubic in-out on both | Arrows, balance, filter and stage |
| Choose an item | Bring in the illustration from 74 px along the selection direction. Lift the new facts by 12 px. | 210 ms and 160 ms, overlapping | Price and action target locations |
| Browse and return | Move the entire content area by one width inside its viewport. Reverse when leaving the category grid. | 310 ms cubic in-out | Header, close button and wallet |
| Open room and return | Slide and fade the preview from the right. Return from the left. | 250 ms ease-out | Selected item ID and page |
| Close | Drop and fade the shell along its entry path. | 180 ms ease-in | Reopen position |
| Press | Briefly shrink the art inside a button. | 80 ms | Hit area, neighboring cells and focus ring |

Keep fingers and eyes anchored. A large sweep can explain a navigation change, but repeating it for every item makes comparison harder. The illustrated item and its text refer to the same ID from the first frame. With motion reduced, switch directly to the final state and retain checks, names, prices, eligibility and focus.

## Side entrances, shelves and scrolling

Decide which edge belongs to each menu. A shop opened from a left rail can enter from the left, while a collection opens from the right. Return each to its own edge. Test the resting layout first. Try these timings in your own project and adjust them during playtesting.

| Action | Move | Keep steady |
| --- | --- | --- |
| Open or dismiss | Offset the common carrier from its captured home by ±1.02 parent widths. Use 300 ms cubic out to open, 180 ms quad in to exit. Check the entire silhouette clears the viewport including the side rail and insets. | Fit scale, internal layout and the gameplay HUD |
| Change shop tabs | Slide visible art 48 units and names 26 units from the direction of travel over 190 ms. Stagger by 14 ms for up to six rows. A single feature illustration can travel 72 units. | Prices, choice targets and purchase controls |
| Page through furniture | Push the strip one clipped width in 260 ms. Keep Browse and Back paired at 310 ms. Reveal a chosen item over 210 ms and its details over 160 ms. | Header, arrows and selection by item ID |
| Change an Index zone | Slide each visible portrait through its own clip over 220 ms. Carry the outgoing image and silhouette tint. Use a smaller shift for the selected zone icon. | Card positions, rarity, focus and navigation |
| Reveal an offscreen selection | Move the minimum distance to make the row visible. Try 160 ms cubic out for a short trip or 210 ms beyond a viewport. | The list container, scrollbar and unrelated controls |

Use a single writer per property. On reversal start from the displayed position. Stop the old clock and disconnect stale completions. Reuse lightweight art for outgoing pages. Never clone an active camera or a purchase button. Block displaced slots until their art and bound ID agree. Preserve focus by stable ID and revalidate price and eligibility when the player acts. Balance updates should leave resting art alone.

### Let the player take over

1. Separate discrete paging from free scroll. Leave wheel input, touch inertia and the thumb with the native [ScrollingFrame](https://create.roblox.com/docs/reference/engine/classes/ScrollingFrame). Measure a slow notch and a burst of three in Play. An extra tween on each canvas change can swallow most of a burst.
2. For an explicit command such as Find Mine, stop earlier navigation, call `ResetScrollVelocity()`, read `CanvasPosition` in rendered pixels and clamp the destination between zero and `max(0, AbsoluteCanvasSize.Y - AbsoluteWindowSize.Y)`. Recompute after layout. Restore saved offsets immediately when returning from details.
3. Yield on touch, pointer press, wheel, a foreign canvas write, a size change, hiding or closing. Ignore simple hover. Recheck reduced motion during travel and settle immediately when enabled. Disconnect at rest and on destruction.
4. Try a rapid page reversal, a wrap, an interruption by hand, and a tap on moving artwork. Verify the visible item, selected ID, focus, preview count and action still agree. Inspect real Studio samples of the intermediate positions as well as the final frame. A simulated deadline alone cannot prove fluid movement.

## Choose the Roblox implementation

1. **Existing controller.** Search for a motion layer, screen attributes and preferences before adding code. A shared window controller may already move the whole menu while another module owns button feedback. Trace the actual route before choosing the owner. Use a separate wrapper for independent art motion. Follow Roblox’s [UI animation guidance](https://create.roblox.com/docs/ui/animation) for easing and [TweenBase](https://create.roblox.com/docs/reference/engine/classes/TweenBase) for cancellation.
2. **Fixed collection of adjacent pages.** Try [UIPageLayout](https://create.roblox.com/docs/reference/engine/classes/UIPageLayout) inside an unrotated frame with `ClipsDescendants` enabled. Put arrows and header outside. Set `TweenTime`, `EasingStyle` and `EasingDirection` explicitly. Decide which of touch, wheel and gamepad navigation the layout handles, especially if a page also scrolls. Avoid double handling. `Animated = false` makes page changes instant. Keep your current page ID independent of animation completion.
3. **Independent drawer or custom page pair.** Use [Slide.luau](../assets/Slide.luau) in a client ModuleScript for a free-positioned visual wrapper. Configure the resting and fully parked positions for its anchor and size. When using a [UIListLayout](https://create.roblox.com/docs/reference/engine/classes/UIListLayout) or grid, animate an inner visual child inside a fixed cell. A layout can override a direct child's position. For a moving shelf, animate the parent of the grid.
4. **Short slide plus fade.** Keep fades separate from the position writer. If using a [CanvasGroup](https://create.roblox.com/docs/reference/engine/classes/CanvasGroup), verify clipping and memory behavior on target devices. A pure slide is often enough. When parked inside the visible area, also hide or fully fade the resting off-state to avoid a flash.

### Example · right drawer

Place `Slide` beside a LocalScript. The panel is a direct child of a clipped viewport and has its right edge anchored to the viewport. Its 42% width is smaller than the 46% parking distance. Adapt the names to the actual project.

```luau
local Slide = require(script.Parent.Slide)
local root = script.Parent
local panel = root.Viewport.Drawer
root.Viewport.ClipsDescendants = true
panel.AnchorPoint = Vector2.new(1, 0)
panel.Size = UDim2.fromScale(0.42, 1)
panel.Visible = false
local drawer = Slide.bind(panel, UDim2.fromScale(1, 0), UDim2.fromScale(1.46, 0))

local open = false
local function setOpen(value)
    open = value
    drawer:Set(value)
end
local toggle = root.Toggle.Activated:Connect(function() setOpen(not open) end)
local back = panel.Back.Activated:Connect(function() setOpen(false) end)
script.Destroying:Connect(function()
    toggle:Disconnect()
    back:Disconnect()
    drawer:Destroy()
end)
```

The module controls only position and visibility. Gate drawer actions with the logical `open` state, including controller activation. Disable selection on outgoing controls and transfer focus to an available destination or the original opener. Keep the opener and Back accessible during transitions. Use `drawer:Set(value, true)` to snap on a project-specific reduced-effects override. For a changed parent layout that invalidates the poses, destroy the binding and bind the recomputed endpoints in the current state.

For a paired slide, bind one full-width page parked at X = −1 and another at X = 1, each resting at X = 0 with left anchors. Set both to `{enter = 0.26, exit = 0.26, style = Enum.EasingStyle.Cubic, direction = Enum.EasingDirection.InOut}`. Call `left:Set(false)` and `right:Set(true)` in the same turn. Swap the booleans to reverse. Keep input and the active item on the incoming page.

## Failures worth reproducing

- Tap Next then Previous halfway through. [TweenBase](https://create.roblox.com/docs/reference/engine/classes/TweenBase) explains cancellation and playback state. Disconnect the old callback before cancelling, start from the current position and ignore stale or cancelled completions. Do not queue every tap. Use the actual button direction when paging across a wrap boundary.
- Close while a model is loading. Reopen on another item. Ignore stale replies, release the old preview, preserve the new selection and restore the correct focus. Purchases, inventory changes and rewards never depend on a tween finishing.
- Enable [Reduce Motion](https://create.roblox.com/docs/production/publishing/accessibility) mid-slide. Observe `GuiService.ReducedMotionEnabled`, settle in-flight movement immediately and suppress nonessential translation, scale, idle motion and stagger. Check both incoming and outgoing pages.
- Reflow during travel, then try a short final shelf, a two-item filter, a long translated label and controller Back. Ensure the last card stays reachable. Keep hit rectangles still during press feedback. Verify outgoing content cannot fire. In the browser study, unwrapping a slide initially dropped keyboard focus. Restoring it to the same live control after cleanup fixed the failure.
- Close, destroy and reopen repeatedly. Check for leftover listeners, hidden active controls, a stranded dim layer or growing work per frame. Report simulated checks, real Studio checks and device playtests separately.
