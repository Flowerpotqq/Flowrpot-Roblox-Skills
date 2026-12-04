# Third-party notices

flowrpotdevs-animation (MIT, Copyright (c) 2026 Flowerpotqq) folds in ideas and adapted code from
two MIT-licensed skills. Their material was rewritten in this skill's own words; the Luau helpers
in `scripts/` are adaptations and carry a credit header.

| Source | Commit | What was used | Where |
|---|---|---|---|
| nonlooped/roblox-suite, folder `roblox-animation` (https://github.com/nonlooped/roblox-suite) | `c714ea4` | Motion-system choice, track preload and cleanup, marker-driven integration and server validation, IKControl setup with hinge or ball-socket limits at the Motor6D pivots, TweenService and UI tween practice; `AnimationLoader.lua`, `IKSetup.lua`, `TweenHelper.lua` | `references/roblox.md`; `scripts/AnimationKit.luau`, `scripts/CreatureIK.luau` |
| TabooHarmony/roblox-brain, `skills/gameplay/roblox-animation-vfx` (https://github.com/TabooHarmony/roblox-brain) | `52f03ef` | Stopped and Ended semantics, weight convergence, DidLoop and duration maths, Server Authority notes, effect phases (warning, contact, peak, decay), bursts, flipbooks, trails and beams, pooling and cleanup, tween ownership | `references/roblox.md`, `references/vfx-cues.md`; `scripts/AnimationKit.luau` |

`scripts/AliveKit`, `scripts/gen_rows.py` and `references/walk.md`, `alive.md` and `alivekit.md`
are original. They use published facts and methods named where they are used (gait
studies, a penguin waddle study, a game postmortem's interest-score method, the Roblox engine
docs); no text or code from those sources is included.

Facts measured or cited by scenario-labs/skills and dylantarre/animation-principles (both MIT) are
quoted as short facts with their source named in `references/roblox.md`, `references/blender.md`,
`references/timing.md` and `references/checks.md`; no text or code from them is included.

## nonlooped/roblox-suite

```
MIT License

Copyright (c) 2026 nonlooped

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## TabooHarmony/roblox-brain

```
MIT License

Copyright (c) 2026 TabooHarmony

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
