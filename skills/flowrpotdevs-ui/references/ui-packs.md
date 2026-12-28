# Reading a UI kit

Use these observations when they fit the brief. Supply your own files for measurements. No third-party artwork is bundled. Both Kenney archives examined contained CC0 license files. The ToffeeCraft sample examined had no license file. Use it for visual study and check terms before reusing or distributing its sprites.

## ToffeeCraft · UIBundleFree.zip

All eight PNGs are transparent sprite sheets under `UIBundleFree/`. Ignore Mac metadata. View on light and dark backgrounds. Several command clusters appear to use a 16 px pitch, but confirm individual boundaries. The sheets give no state map or hit boxes.

| Sheet | What carries the look | How to use the idea |
|---|---|---|
| `UiCozyFree.png` · 256×256 | Ceramic cup, coffee pot, rose-brown corners and cream tiles | Reserve the detailed prop for identity. Simplify repeated controls. |
| `MediavelFree.png` · 256×128 | Chain, bracketed plank, candle and red gauge | Pin the hangers. Extend the middle plank separately from the chain. |
| `freefantasy.png` · 256×256 | Lettered and blank wood signs at different heights, arrows and gems | Start from an empty frame with live type. Compare the shortest and tallest versions. |
| `FreeHorrorUi.png` · 256×256 | Near-black panels, red hearts, skull and subdued paired buttons | Maintain text contrast where trim nearly vanishes. Assign explicit state cues. |
| `FreeUI.png` · 224×256 | Gem crest, purple window, parchment commands and repeated glyphs | Pin the crest to the title. Reuse glyph shapes across color families. |
| `PastelUIFree.png` · 256×300 | Powder-colored frames, corner studs, tiles and diamonds | Add strong focus shapes and darker live text to subtle surfaces. |
| `FreeDemo.png` · 256×256 | Olive foliage around a columned panel and separate pills | Overhang a leaf outside content padding. Keep the reading surface quiet. |
| `freecasinoui.png` · 256×256 | Marquee bulbs and palette rows | Repeat a whole ornament at a stable pitch for a celebration. Match subject matter to the game. |

Compare nearest sampling at integer sizes for pixel art. Separate baked sample labels from the live UI. Keep the hit target independent of the visible sprite.

## Kenney · two resizing strategies

**Adventure 1.1** · `kenney_ui-pack-adventure.zip` contains 128 names at Default and Double PNG sizes, vectors and two XML atlases. Compare the panels, scrollbars, checks, patterns and minimap pieces. The same edge treatment supports distinct functions.

- In `PNG/Default/panel_brown.png` (64×64), columns and rows 8 through 55 repeat exactly. Try (8,8) to (56,56) as a nine-slice center. For `panel_brown_corners_a.png` the decorated corners leave shorter uniform runs, X [26,36) and Y [22,38). Confirm at narrow, square and wide sizes. The plain panel's cuts would stretch the brackets.
- A grid, fold or crest may need a tiled center or separate layer. Equal pixels alone cannot determine the intended cut. Ensure opposing caps fit at the smallest target.
- XML entries like `button_brownimg.png` correspond to `button_brown.png`. Removing the extra `img` matched all 128 dimensions per density in this pack. Atlas and standalone pixel values differ. Pick one source per component. Confirm the uploaded resolution before setting atlas offsets. Check seams on both backgrounds.

**Sci-Fi 2.0** · `kenney_ui-pack-sci-fi.zip` contains 60 default PNGs per color in Blue, Green, Grey, Red and Yellow, plus 70 Extras. All have Double and vector counterparts.

- In `PNG/Blue/Default/` the `bar_round_gloss_large_l.png` and `_r` caps are each 12×24. All 24 columns of `_m` repeat. At native height a 180 px bar can use 12 + 156 + 12. Clip a full fill inside the track or use a tiny state near zero. Check empty, sliver, half and full without negative widths or two caps at zero.
- The 192×64 `button_square_header_blade_rectangle_screws.png` has a diagonal break near the center. A broad center slice distorts it. Keep the blade fixed and grow a flat section. Treat screws, slots and color as a hierarchy.

## Measure a supplied file

From this skill directory, use Python with Pillow and actual paths. No files are extracted or written.

```text
python scripts/inspect_reference.py "reference.png"
python scripts/inspect_reference.py "reference.png" --region 12 20 150 84
python scripts/inspect_reference.py "UIBundleFree.zip"
python scripts/inspect_reference.py "kenney_ui-pack-adventure.zip" --member PNG/Default/panel_brown.png
```

Region coordinates exclude the right and bottom edges. Frequent opaque pixels may describe background scenery. Sample the label, edge and surface separately. Runs are local to the sampled area. For individual components confirm the borders visually with [Roblox’s nine-slice editor](https://create.roblox.com/docs/ui/9-slice).
