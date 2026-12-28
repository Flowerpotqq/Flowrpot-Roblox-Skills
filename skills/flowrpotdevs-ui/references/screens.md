# Which screen should inform this one?

Choose an example with the same decision and input constraints as the brief. Treat the examples as hypotheses for playtests. A screenshot can establish geometry. A change in player behavior needs separate evidence.

## A player must act immediately

- **First launch.** List the numbers a new player sees at join, windup, flight and reward. Try keeping distance in flight and showing value at the reward. Defer stats until the player can act on them. Test the returning player's HUD separately.
- **Party round.** Keep score and turn order anchored while the middle switches between action, recipient selection and play. Try ten seats, two similar long names and a departure just before Send. Label ineligible players and prevent identity mistakes after a reshuffle.
- **[Super Striker League and Spellbound RPG](https://create.roblox.com/docs/production/game-design/ui-ux-design)** show two different solutions. Possession changes actions in place in the former. One button discloses three low-frequency destinations in the latter. Never bury a timed defense. Change state mid-gesture and verify a release cannot fire the new action.
- **[Flight World](https://devforum.roblox.com/t/running-successful-experiments-insights-from-top-creators/4549276)** separated mobile camera pan from altitude. Roblox reports an 8.2% playtime increase for that experiment. Treat this as a reason to test simultaneous input in a new game. It gives no forecast for another title.

### Inspect the examples side by side

Compare Super Striker League [off the ball](https://prod.docsiteassets.roblox.com/assets/game-design/ui-ux-design/ui-ux-design-6.png) and [in possession](https://prod.docsiteassets.roblox.com/assets/game-design/ui-ux-design/ui-ux-design-7.png). The three touch targets form the same triangle. Shoot stays bottom left. The top command changes from Tackle to Deke, and the lower right changes from Sprint to Pass. A player can follow the ball without hunting for a new control cluster.

In [Spellbound's open menu](https://prod.docsiteassets.roblox.com/assets/game-design/ui-ux-design/ui-ux-design-2.png), the colored book stays on the right and three white symbols expand left with labels above. Keep an opener recognizable and stationary while it also acts as the return path.

In [Jailbreak's season pass](https://prod.docsiteassets.roblox.com/assets/game-design/ui-ux-design/ui-ux-design-8.png), a numbered spine connects alternating free and premium rewards. A gold band with an explicit label marks the gated row. Try squinting at the screen, then mask the color. Ensure the tier and eligibility are still clear before players spend anything.

## A player must find, compare or equip something

- **Furniture shop.** Distinguish Back from Close. Carry category, scroll and selection through a preview. Try returning after a stock change. See the [shop example](shop.md).
- **[Adopt Me!](https://www.playadopt.me/news/farm-pets-backpack-improvements)** remembers category scroll, searches nicknames and lets players lock a pet. Try a filter, switch tabs and return. Try the same name on two items. Preserve identity when sorting, and explain an empty result.
- **[Berry Avenue RP](https://create.roblox.com/docs/production/game-design/ui-ux-design).** Pair reversible outfit changes with a large, lit preview beside compact swatches. Mark selection with more than hue. Check Done, cancel and reopen against the actual save contract.
- **Repeated actions.** Watch a reward arrive during a held input. Can the player see the next target? Reduce the popup footprint or defer the reveal if it obscures precision play.

## Regression tests grounded in real failures

[Pet Simulator 99](https://www.biggames.io/post/pet-simulator-99-update-19) fixed controls hidden by a phone notch and unreachable final rows. A [later hatch fix](https://www.biggames.io/post/pet-simulator-99-update-105) addressed a HUD that remained hidden after an error. Test scrolling to the final entry with the longest translations, interrupt a reveal and check focus, input and HUD restoration.

[Adopt Me’s historical exit-button report](https://devforum.roblox.com/t/changing-the-default-touch-movement-control/178856/13) illustrates an interaction between projected controls and thumbstick input. Sweep the camera while moving and tapping, including on a tablet. Follow the current [Roblox layout guide](https://create.roblox.com/docs/ui/position-and-size). Try a width-only change and a partner disconnect.

For a focused study, record first successful input, wrong taps, time to resume, and whether a repeat player keeps their position. Compare the same task on the same device.
