# Flowrpot Roblox UI

Turn a reference image or a short description into a screen players can use. Start with the task, the visual target and the devices you care about. Ask for a critique, comparable mockups, reusable components or an implementation in your existing Roblox project.

## Four ways to start

**From a screenshot**

> Use the first image for how my shop works and the second for how it should look. Keep prices and category names editable. Show me three layouts on the same small phone with the same lamp selected.

**From a description**

> Design a weathered science station inventory. Give the selected item a raised steel rim and an amber latch. Keep the player visible. Let me compare locked, selected and equipped states in grayscale.

**From a chosen design**

> Carry the approved shop design into my inventory and crafting menu. Use the existing Luau controllers and item IDs. Test a purchase failure, a controller user returning from a preview and a player closing the menu while moving. Report which checks you ran.

**From a motion reference**

> Use my clip for timing. Slide the shelf while keeping the header and purchase controls fixed. Reverse direction on Back, preserve controller focus and show what happens if I enable Reduce Motion mid-slide.

## Animate a panel

The [motion guide](references/motion.md) covers drawer setup, paired page transitions, scrolling and interruption tests. The optional [Slide.luau module](assets/Slide.luau) moves a wrapper and handles visibility, reversal, cleanup and Roblox’s Reduce Motion setting. The host UI owns input, selection, purchases and focus. If your project already animates the panel, follow its existing controller.

## Install and inspect

Copy `flowrpotdevs-ui` into `~/.codex/skills/` or `~/.claude/skills/`. In Codex, invoke `$flowrpotdevs-ui`. A description alone is enough for design work.

For optional pixel measurements, run these commands from this folder with Python 3.10+ and your own file.

```sh
python -m pip install "Pillow>=9.1"
python scripts/inspect_reference.py "shop.png"
python scripts/inspect_reference.py "shop.png" --region 12 20 150 84
```

The inspector reports the dimensions, alpha bounds, common opaque colors and, for regions up to 2048 pixels per side, repeated rows and columns. These are candidates for a stretchable surface. Confirm corners, symbols and seams at the intended size.

Read the [shop walkthrough](references/shop.md), [screen studies](references/screens.md) and [UI pack measurements](references/ui-packs.md). The skill includes instructions, a Luau module and a read-only image inspector. Supply the project, art and a Studio test environment for in-game work.

[MIT license](LICENSE) covers the included files. Third-party packs are separate.
