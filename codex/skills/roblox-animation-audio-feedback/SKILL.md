---
name: roblox-animation-audio-feedback
description: Improve Roblox game feel and juice through layered animation, audio, VFX, trauma-based camera shake, hit-stop, eased tweens, squash & stretch, knockback curves, UI transitions, and mobile-safe accessibility toggles.
last_reviewed: 2026-12-25
---

# Roblox Animation, Audio & Game Feel

Make every core action feel punchy, readable, and responsive without hurting mobile FPS or player comfort. Keep visual juice off collision bodies and always snap back to rest values when effects end or cancel.

## Feedback Stack & Tiers

Layer cues starting from a real state change (never duplicate on rollback/prediction): animation (anticipation, impact, recovery), SFX, VFX (`roblox-vfx`), UI pop/delta, and world reaction.

| Tier | Trauma | Hit-stop | Particles | Extra | Example events |
| --- | :---: | :---: | :---: | --- | --- |
| **Small** | `0.10–0.20` | none | `0–4` | tick SFX, micro-scale | footstep, coin, UI hover |
| **Medium** | `0.30–0.50` | `0.04–0.06 s` | `6–12` | brief tint/flash | normal hit, landing, pickup |
| **Large** | `0.70–1.00` | `0.10–0.15 s` | `20–40` | flash, FOV punch, number pop | crit, boss slam, KO, explosion |

## Core Juice Recipes (Roblox / Luau)

### 1. Trauma-based camera shake (non-drifting)

Accumulate `trauma` in `[0, 1]`; decay linearly using real time (`os.clock()`), never scaled delta. Drive offset/roll by `trauma^2 * strength` sampled with `math.noise` (never raw per-frame `math.random()`, which buzzes like static). Always undo before Roblox camera scripts run and apply after, using `BindToRenderStep`:

```luau
--!strict
local RunService = game:GetService("RunService")
local trauma, t, lastOffset = 0, 0, CFrame.identity
local DECAY, MAX_ROLL, MAX_OFFSET, STRENGTH = 1.2, 0.06, Vector2.new(0.8, 0.5), 0.7

local function addTrauma(amount: number)
	trauma = math.clamp(trauma + math.max(0, amount), 0, 1)
end

-- BindToRenderStep("ShakeUndo", Enum.RenderPriority.Camera.Value - 1, function()
--   local cam = workspace.CurrentCamera
--   if cam and lastOffset ~= CFrame.identity then
--     cam.CFrame *= lastOffset:Inverse()
--     lastOffset = CFrame.identity
--   end
-- end)
-- BindToRenderStep("ShakeApply", Enum.RenderPriority.Camera.Value + 1, function(dt)
--   local cam = workspace.CurrentCamera
--   if not cam or trauma <= 0 then return end
--   trauma = math.max(0, trauma - DECAY * dt)
--   local shake = trauma * trauma * STRENGTH
--   t += dt * 22
--   lastOffset = CFrame.new(
--     math.noise(t, 1.3) * MAX_OFFSET.X * shake,
--     math.noise(t, 4.7) * MAX_OFFSET.Y * shake, 0
--   ) * CFrame.Angles(0, 0, math.noise(t, 8.1) * MAX_ROLL * shake)
--   cam.CFrame *= lastOffset
-- end)
```

### 2. Hit-stop (single owner, real-time deadline)

Use **one owner** for speed pauses so overlapping hits never restore early or speed up slow-motion. Keep the latest deadline via `os.clock()` and restore the speed active before the first hit. In multiplayer, freeze **only** local `AnimationTrack:AdjustSpeed(0)` and VFX emitter `TimeScale = 0` — never stall the server simulation. Keep freezes `<= 0.15 s` and buffer late inputs through them.

```luau
--!strict
local stopUntil, prevTrackSpeed = 0, 1
local function hitStop(track: AnimationTrack, duration: number, slow: number?)
	if duration <= 0 then return end
	if stopUntil == 0 then prevTrackSpeed = track.Speed end
	stopUntil = math.max(stopUntil, os.clock() + duration)
	track:AdjustSpeed(math.min(track.Speed, math.max(slow or 0.05, 0)))
	task.delay(duration, function()
		if os.clock() >= stopUntil then
			stopUntil = 0
			if track.IsPlaying then track:AdjustSpeed(prevTrackSpeed) end
		end
	end)
end
```

### 3. Eased tweens & squash/stretch

Apply squash/stretch to a **visual-only** child/mesh or `UIScale`, never the physics collision `BasePart`. Cancel any active tween first and restore the saved base scale on completion/destroy.

| Goal | `Enum.EasingStyle` | `Enum.EasingDirection` | Use |
| --- | --- | --- | --- |
| Pop / overshoot | `Back` | `Out` | pickups, damage pops, buttons |
| Lively bounce | `Elastic` / `Bounce` | `Out` | playful lands (use sparingly) |
| Settle / rest | `Cubic` / `Quad` | `Out` | default UI & knockback settle |
| Anticipation | `Cubic` | `In` | wind-up before a fast strike |
| Smooth glide | `Sine` | `InOut` | camera moves, panel slides |

```luau
--!strict
local TweenService = game:GetService("TweenService")
local function popScale(uiScale: UIScale, base: number)
	uiScale.Scale = base * 1.25
	TweenService:Create(uiScale, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = base }):Play()
end
```

### 4. Knockback curves, flash & number pops

- **Knockback:** apply a short clamped impulse (`AssemblyLinearVelocity` or `LinearVelocity`) away from the hit normal, decaying with ease-out feel; pair with brief control lockout (not a long stun) and server authority.
- **Flash:** tint via `Highlight` (respect the 255-instance cap; pool/destroy) or material color for `1–3` frames, then tween back.
- **Number pops:** spawn rising `BillboardGui` damage numbers with `Cubic Out` ease and small random horizontal drift so stacked hits fan out.

## Gotchas & Accessibility

- **Gotchas:** shaking the physics body desyncs aim/collision; raw `math.random()` per frame buzzes; overlapping hit-stops cut freezes short; ignoring rest snaps causes scale/camera drift; over-juicing footsteps causes nausea and hides real hits; audio does not slow during track hit-stop (keep stops short or lower `PlaybackSpeed`).
- **Reduce screen shake:** multiply trauma output by a `0–100%` player setting (default `0.6–0.8`).
- **Reduce camera motion:** disable shake roll (`MAX_ROLL = 0`) and FOV punches.
- **Photosensitivity (WCAG 2.3.1):** cap large bright flashes at `<= 3` per second; offer a **Reduce Flashing** toggle that replaces white flashes with a subtle static tint.

## Next Steps

- Verify particle budgets and marker-driven VFX timing with `roblox-vfx`.
- Profile mobile frame time and particle/UI spikes with `roblox-performance`.
- Verify input responsiveness, mute/reduce-motion readability, and console health with `roblox-testing`.
