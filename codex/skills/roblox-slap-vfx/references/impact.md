# Prop silhouette and impact timing

From `animations/vfx/cutscenes/` use `local Kit = require("./SwordCutsceneKit")`. Construct closures once in setup. Drive them from `hooks.update(t, dt)` in scene seconds.

## Steel, scabbard and highlights

- `Kit.slim(parent, name, meshType, size, color, material, reflectance)` returns an anchored Part with touch, query, collision and shadow disabled. Its carrier stays at `Vector3.one * 0.05`. Set the child `SpecialMesh.Scale = size / 0.05` for visual dimensions below the 0.05-stud Part.Size clamp. Resize the mesh through the draw. Use `Enum.MeshType.Wedge` for a fine point. `Kit.wedge` creates an ordinary WedgePart.
- `local mouth, poseSword, getTip = Kit.katana(scene, opts)` expects `accent` and a nonzero root-local `aim(t)`. Call `poseSword(t)` before reading `getTip()` in world space. Use `edgeColor`, `glintTime` and `tipGlint` to direct attention. Keep the right hand on the grip in close-up.
- For a variant, sample the local curve `(0, 0.19*(d/4.45)^2, -d)`. Align eight sections over 4.13 studs using the midpoint and tangent of each chord. Taper the 0.012-thick silver face from 0.068 to 0.036 wide. Separate dark spine and 0.008 × 0.014 bright edge, then finish with a 0.32 wedge and bevel. Retain the fine tsuba rim, gold habaki and crossed diamond wrap.
- For a guided draw pass `saya = {unlock, draw, drive, align, slide, click, release}` as **named time fields**. Follow `SwordSheathCutscene.luau`. The eight lacquer sections follow the curve. Clip each exposed facet to the drawn length and hide the tip when seated. Leave release after click + 0.16 s for the IK fade. The mouth stays unparented without a saya.
- `Kit.starGlint(scene, accent)` returns `glint(worldPosition, age, size)`. Give the four tapered camera-facing rays one meaningful target at unlock, tip or latch. Pass age relative to the cue and continue through 0.24 s to turn them off.

## Contact on the scene clock

Use the paired `SwordSlashCutscene.luau` as a starting point. The following fragment uses its non-critical Strong timings. Supply scene and accent from setup and merge the functions into the existing hooks.

```luau
local victim = assert(scene.ctx.victim)
local torso = Kit.part(victim, "UpperTorso")
local arc = Kit.slashArc(scene, torso, accent, {
    startTime = 0.66, hitTime = 0.78, releaseTime = 0.94,
    endTime = 1.50, rollDeg = -34, span = 10.5, widthScale = 1,
})
local flash = Kit.victimFlash(scene, victim, torso, 0.78, 0.44, accent)
local function update(t: number, _dt: number)
    arc(t)
    flash(t)
end
local function onEvent(name: string)
    if name == "Hit" then
        scene.impact()
        scene.screenSlash(-34, 0.36, accent)
        scene.speedLines(0.24, accent)
    end
end
```

1. Sweep both halves into the torso at Hit. Each stacks accent, white and ink Beams with widths 1.02, 0.85 and 0.74 times widthScale, tapering to zero. Default yawOffsetDeg is 90. Hold the sweep until release, then fade the ribbon and clear shards. Match its projected diagonal to the screen slash at the actual camera angle.
2. `CutscenePlayer` draws three sakuga radial burst frames with white ignition, dark ink and receding violet. The edge-to-edge slash sweeps in 0.045 s using viewport dimensions. Check portrait and wide frames. These overlays and the arc do not freeze the pose. Use the existing clip key with `hitStop = true` (0.02× until the next key).
3. For a delayed result run `Kit.chestSeam(scene, torso, HIT, SHATTER, angleDeg, accent)` then `Kit.shatterBurst(scene, torso, SHATTER, duration, accent)` as time callbacks. The callback from `Kit.shockRing(scene, accent)` takes origin-local center, progress, radius and rise. Avoid stacking another flash over the first.

## Existing effects outside the kit

`sword_slash/SwordSlashVFX.IaidoEffects(attacker, contact, mouth, scene.quality)` returns cue, update and destroy. Defer destroy immediately, advance with **dt**, and forward only unclaimed events. Iaido handles Unlock, Sheath and Shatter locally.

For marker playback inspect `VFXRouter.BindImpact`. Its `ANIME_IMPACT_CUES` select `DuelArenaLighting.PlayImpactFrame` (BW, Monochrome, Inverted, Crimson or Prism, 2–4 frames) and optional `PulseSpeedLines`. Otherwise Hit uses `FlashImpact`. `POLISH_PROFILES` adds crater, shock_flat, shock_up or slash. `CombatFeel.BindTrack` defers marker feedback until the reaction starts and owns speed, trauma, highlights and FOV. Retain returned unbinds and pulse cancels. Avoid a second track or camera driver on seeked CutscenePlayer clips.
