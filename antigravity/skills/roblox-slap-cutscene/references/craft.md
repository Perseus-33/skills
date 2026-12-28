# SwordCutsceneKit on the scene clock

Use `local Kit = require("./SwordCutsceneKit")` inside cutscenes. Build closures once in setup and advance them from update. Keep a single readable silhouette, a secondary motion arc and sparse glints. Spend the low-quality budget on edges first.

## Steel and contact

`Kit.slim(parent, name, meshType, size, color, material, reflectance)` returns an anchored, noncolliding Part with a 0.05-stud carrier and SpecialMesh.Scale = size / 0.05. Change mesh scale for thin details. Kit.katana uses eight curved sections, silver face 0.012 thick, dark spine, 0.008 × 0.014 emissive edge, tapered wedge point, gold habaki, tsuba rim, diamond wrap and optional curved lacquer saya. Avoid rectangular slab weapons and untextured neon dots.

`Kit.katana(scene, opts)` returns mouth Part, update(t), getTip(). Supply accent and a nonzero root-local aim(t) vector. Optional edgeColor, glintTime, tipGlint and saya = {unlock, draw, drive, align, slide, click, release} control the edge and guided draw. With saya, leave release later than click + 0.16 for the IK fade. Without saya the mouth is off-stage. Use the root or torso as the sound host. `Kit.starGlint(scene, accent)` returns a four-point glint function taking world position, age and size.

For a paired attack, initialize once with the following fragment. Supply the scene times, accent and victim UpperTorso part.

```luau
local arc = Kit.slashArc(scene, torso, accent, {
    startTime = HIT - 0.12, hitTime = HIT, releaseTime = RELEASE,
    endTime = RELEASE + 0.56, rollDeg = -34, widthScale = 1, span = 10.5,
})
local flash = Kit.victimFlash(scene, assert(scene.ctx.victim), torso, HIT, 0.44, accent)
local play, mix = Kit.soundRig(scene)
local function update(t: number, _dt: number)
    arc(t)
    flash(t)
    mix(t)
end
local function onEvent(name: string)
    if name == "Hit" then
        scene.impact()
        scene.screenSlash(-34, 0.36, accent)
        scene.speedLines(0.24, accent)
        play("Slash", torso, Kit.SFX.katanaSlash, 1.04, 0.88, 0.95, false, 1.5)
    end
end
```

Return the hooks in setup. Pair with a real Hit event and clip stop. The arc sweeps across a torso anchor, holds through release and slides away with fading wedge shards. Each half stacks accent/white/ink Beams (base widths 1.02/0.85/0.74 times widthScale) tapering to zero. Default yawOffsetDeg is 90. Match the projected diagonal to screenSlash in the actual camera. Its tip traverses the viewport over 0.045 s.

- `scene.impact()` requests three draw updates. White ignition, dark ink, then receding violet with radial spikes. This simulates polarity reversal with desaturation, contrast, exposure and graphic layers. There is no pixel inversion call. Three renders last about 50 ms at 60 Hz or 100 ms at 30 Hz, separate from the clip stop. Avoid stacking repeated flashes.
- For an optional windup vignette, fade a transparent-center edge mask below the impact layer, peak just before HIT and clear on release. Use a dedicated ScreenGui with DisplayOrder below 8, register destruction with scene.defer and check portrait fill. No built-in scene.vignette exists.
- For ground response call the function from `Kit.shockRing(scene, accent)` with origin-local center, progress 0–1, radius, rise. For a delayed cut keep a chest seam until SHATTER, then run `Kit.shatterBurst(scene, torso, SHATTER, 0.85, accent)` as a time callback. Separate radiating shards from later collapse. Preallocate debris in setup and fade small pieces before they cover the face.

## Lighting and weather

Call `Arena.ApplyMood("Daylight", 0)` before the entrance mood. For a storm use `Arena.ApplyMood("Storm", 0.55)` and the weight callback from `Kit.runtimeGrading(scene, 0.78, Color3.fromHex("E6F2FF"), 0.12, -0.10)`. Arguments are bloom intensity, tint, contrast, saturation. Drive weight by `Kit.smooth(t, 0.05, 0.55) * (1 - Kit.smooth(t, DAWN, END_TIME))`. Cue Daylight at DAWN with END_TIME−DAWN transition. Kit registers both temporary effects via scene.defer.

For a moonlit hero use `Kit.moonlitSky(scene, opts)` instead of doubling its bloom and grade. Advance with t. Include moonOffset, optional rimOffset, fadeInStart, fadeInEnd, dawnStart, endTime and fraction(t). SwordPlant uses (−82,16,−2) and 0.50→0.58 as the disc height target. Check actual framing since scale clamps. Keep negative space around the gaze. The helper restores the previous Sky and Atmosphere.

For a new backdrop follow mountMoon. Bake procedural RGBA details once at module scope on first use under pcall. Allocate with `AssetService:CreateEditableImage({Size = Vector2.new(384,384)})`, check allocation, WritePixelsBuffer once and assign `label.ImageContent = Content.fromObject(image)`. Cache the successfully populated image across plays. Destroy failed labels and supply a large layered gradient fallback (Kit uses 15 rings). Defer each scene's display objects and any extra lights or grading.

`Kit.moonlitRain(scene, root, opts)` returns update(t,dt). Supply the same fade/dawn/end times, optional centerZ and both freezeStart=HIT and freezeEnd=RELEASE. The weather clock runs at 0.05× during that interval. Rain visuals do not require rain audio.

## Sound punctuation

Call `Kit.preload()` early when available. `Kit.soundRig(scene)` also calls it, returns play and mix, and routes spatial sounds through AudioSync.PlayAt and SlapSFX. Preloading is asynchronous. Check IsLoaded and positive TimeLength in Studio for the target experience. Use roblox-sfx for new Creator Store verification. These IDs are marked verified in Kit.SFX.

| Event | Kit.SFX fields and numeric IDs |
|---|---|
| Tension and draw | unsheath 9119742466, whoosh 9125648149, windSlash 140180249061198 |
| Contact | katanaSlash 132229200249172, bladeSlice 99190005176058, steelRing 9119742967 |
| Seat and latch | sheath 93359309770990, latch 9116542106 |
| Delayed result | shatter 9114855870, collapse 9113480915 |

Pass `play(name, host, soundId, pitch, volume, life, swell?, reverbDecay?)` and call mix(t) each update. Slash, Slice, Ring and Click get an EQ lift. Swell ramps over 0.10 s, so reserve it for a slide. Place whoosh before contact, the dominant transient on Hit, a quieter ring at or just after it, then let the tail clear before the click. Use one event path per sound to avoid doubled marker attacks. Kit.SFX.skid is a bundled sound. Use verified Store cues for new work.

All normal moves, specials, standard finishers and standard victories use combat SFX only. No bombs or explosions, including impact_explosion_03.mp3. No music or ambient beds on standard scenes, even when weather is visible. Only top-tier signature finishers such as SwordFinisher_Iaido may use authorized beds. Duck under slash and click, lift subtly on victory, fade with dawn and defer Stop/Destroy. Tier 3 alone does not qualify.
