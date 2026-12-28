# Light, hero art and simulation cost

## Mood transitions

`animations/vfx/DuelArenaLighting.luau` exports `Moods`. `ApplyMood(name, transitionSeconds?)` cancels the previous tween, keeps GlobalShadows on and defaults to 0.45 s. Zero applies immediately.

| Name | ClockTime | Brightness | Ambient RGB | OutdoorAmbient RGB |
|---|---:|---:|---|---|
| Daylight | 14 | 2 | 145,145,145 | 175,175,175 |
| WarmAfternoon | 16 | 1.9 | 148,140,132 | 186,173,156 |
| Overcast | 12 | 1 | 149,154,160 | 168,174,181 |
| Sunset | 17.75 | 1.6 | 132,121,119 | 182,149,130 |
| Storm | 19.2 | 0.85 | 44,54,72 | 63,78,102 |
| MoonlitNight | 0.75 | 0.42 | 22,32,56 | 48,68,108 |

- Require `../DuelArenaLighting` as Arena from a scene. Begin with `Arena.ApplyMood("Daylight", 0)` and then the entrance mood. Blitz uses Storm over 0.55 s. `Kit.runtimeGrading(scene, 0.78, Color3.fromHex("E6F2FF"), 0.12, -0.10)` takes bloom intensity, tint, contrast and saturation. Drive its returned weight with `Kit.smooth(t, 0.05, 0.55) * (1 - Kit.smooth(t, DAWN, END_TIME))`.
- Maintain the Tier 3 mood across the 1.5–2.2 s final pose. Schedule Dawn only 0.5–0.7 s before END_TIME and call `Arena.ApplyMood("Daylight", END_TIME - DAWN)`. Fade art and weather with it. Blitz fades from 5.45 to 6.00 s. Keep the pose through the fade.
- Every temporary BloomEffect and grade must have immediate `scene.defer` destruction, including on interrupted setup. Both kit grading paths already do this. Never bake bloom. The player forces Daylight at 14:00 with duration zero, then calls `Arena.Reset()` on exit. Reset alone finishes the selected mood and clears pulses. Shared impact corrections and speed-line GUI may remain disabled.

## Frame-filling hero art

`Kit.moonlitSky(scene, opts)` owns sky, mist, rim, bloom and grade. Avoid doubling grading. Call the returned function with t. Match `VictorySwordPlantCutscene.luau` for a moon behind the silhouette.

- Supply `moonOffset` in origin space, optional `rimOffset`, `fadeInStart`, `fadeInEnd`, `dawnStart`, `endTime` and `fraction(t)`. SwordPlant uses (−82,16,−2) and target disc heights of 0.50 then 0.58 of the view. Check depth and FOV because billboard scale clamps at 1. Preserve negative space around the head.
- For another moon or energy core follow private `mountMoon` in `SwordCutsceneKit.luau`. Use a module-scope `EditableImage?` cache. On first use inside pcall, assert `AssetService:CreateEditableImage({Size = Vector2.new(384, 384)})`, write an RGBA buffer once with `WritePixelsBuffer`, then cache the populated image. Map `label.ImageContent = Content.fromObject(image)`. Add directional relief, noisy surface detail and alpha falloff. Avoid allocations in update.
- On failure discard the failed label and any uncached partial allocation. Keep the hero scale with layered gradient shapes. The moon fallback uses 15 rounded rings and a gradient. Never substitute a flat neon sphere. Release scene displays, restore displaced Sky and Atmosphere, and retain only the shared texture.

## Weather and quality

`Kit.moonlitRain(scene, root, opts)` returns `rain(t, dt)`. Supply the four fade and exit times above plus optional centerZ and both freezeStart and freezeEnd. SwordPlant uses Plant 1.52 to Release 1.62. Streaks and ripples advance at 0.05× in that interval. Keep scene time running for overlays and fades. For new airborne debris, advance a separate simulation clock at the same rate during hit-stop, or zero for an exact freeze. Resume from the accumulated age. Existing slash shards run on t and do not freeze automatically.

Keep GTX 1650 Studio **Edit Quality Level** within **Level02–Level04**. Runtime `scene.quality` reads SavedQualityLevel separately. Levels 1–4 give 0.38, 5–7 give 0.7, higher give 1, Auto or error gives 0.55.

| Detail | Formula with q = scene.quality | Low / high |
|---|---|---|
| Streaks | round(30 + 34q) | 43 / 64 |
| Ripples | round(10 + 10q) | 14 / 20 |
| Shatter shards | round(8 + 14q) | 13 / 22 |

Reduce secondary counts before touching silhouette, timing or contrast. Router shared particles use their own scale. `VFXRouter.GetActiveParticleBudget()` sums shared and batch 11–15 counters only. Check actual render cost, first-use image generation, repeats, bloom-off readability and interrupted cleanup separately.
