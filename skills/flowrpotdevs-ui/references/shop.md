# Worked example · a sci-fi furniture shop

> Players should recognize a lamp, see whether they can buy it and return to the shelf they came from. The target is a blue equipment console with chunky edges. Keep the current catalog and transaction behavior.

## Compare three layouts

Hold the item, price, background, viewport and stock constant. Try a long name such as “Adjustable Lunar Reading Lamp” and a shelf with only two items as well as a full page.

| Layout | Best question to ask | First failure to check |
|---|---|---|
| Grid beside a preview | Can players compare many silhouettes at once? | The preview squeezes the last column off a narrow screen. |
| List with inline detail | Can players compare similar names and prices? | Expanding a row pushes its action below the fold. |
| Large item with a short shelf | Can players see the change in finish or shape? | The next item or return path disappears. |

## Take the grid into production

Use a dark recessed well, a blue steel rim with fixed corner fasteners and a narrow bright lip along the top. Put ornament on the shell. Give each item one consistent stage with a neutral floor shadow. If the project has both cutouts and live models, choose one preview for each item. Keep the name, price and stock as live text. A selected tile gets an inset outline and a check. A separate outer ring follows controller focus.

For wide screens, fit the preview and purchase area alongside the shelf. Calculate how many minimum-width tiles fit after gaps and padding. When the preview leaves too little room, open it as a detail page. Keep the shelf's scroll anchor and restore it by item ID. Leave two remaining tiles at the regular size. Check the bottom row above the actual inset.

| Player action or event | Visible result | Check |
|---|---|---|
| Enter a category | Category title and relevant items | Back returns to categories. Close exits to play. |
| Choose an item | Illustration, name, price and availability agree | Paging or sorting keeps the same ID. |
| Reach an unavailable item | Requirement, shortage or sold-out label | A disabled button has an explanation. |
| Request a purchase | One pending state | Repeated taps cannot send duplicate requests. |
| Receive a reply | Confirmed inventory and balance, or an actionable error | A late reply cannot overwrite a different selection or reopen the shop. |
| Lose an item during refresh | Nearest valid focus or a useful empty state | Back and Close remain usable. |

## Animate the shelf

Keep the price, arrows and header anchored. Slide the shelf one width inside a clip. Reverse on Previous, including when wrapping from the first page to the last. Use the [motion guide](motion.md) for timing, immediate reduced-motion changes and rapid reversal tests.

## Carry the look to other screens

Extract the rim, well, spacing, label sizes, icons and focus treatment into existing shared components. Inventory can reuse the shelf and replace Buy with Equip when appropriate. A gameplay HUD may only need the small meter and typography. Keep the playfield clear.

Compare the reference and build at equal size. Include a phone capture showing the final row, a wide view with the preview open and a failure state with focus restored. Label mockups and runtime captures separately.
