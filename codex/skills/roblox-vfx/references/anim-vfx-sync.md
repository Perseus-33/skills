# Animation Marker-to-VFX Sync (R6 and R15)

Core rule: **the animation is the timeline; VFX reacts to its markers.** Do not hardcode `task.wait(0.37)` beside `track:Play()` — speed changes, hit-stop, or stun interrupts immediately desync hardcoded timers. Attach named markers to keyframes and drive auras, trails, bursts, hit-stop, and camera punch from `AnimationTrack:GetMarkerReachedSignal`.

## 1. Standard marker vocabulary

Author consistent marker names across both R6 and R15 `KeyframeSequence`s so one binding table drives both rigs without branching:

| Marker | Typical `value` | VFX / feedback action |
| --- | --- | --- |
| `Charge` / `WindUp` | `"ground"`, `"hands"`, `"weapon"` | Start sustained charge aura/glow (tagged `"charge"`); optional slight FOV widen. |
| `Cast` / `Ensnare` | `"targets"`, `"beam"` | Spawn projectiles or dual-beam tendrils from caster to targets. |
| `TrailOn` / `SwingStart` | `"Weapon"`, `"RightHand"` | Enable sustained limb/weapon trail (tagged `"trail"`). |
| `TrailOff` / `SwingEnd` | `"Weapon"`, `"RightHand"` | Release `"trail"` so existing ribbon segments finish fading cleanly. |
| `WhipRight` / `WhipLeft` | `""` or intensity | Directional sweep VFX, ground shockwave, camera shake. |
| `Hit` / `Slam` | `"light"`, `"heavy"`, `"finisher"` | One-shot burst + shockwave + hit-stop + camera shake + impact frame (heavy only). |
| `Release` / `Throw` | `""` | Final launch burst; release `"charge"` and `"tendril"` tags. |
| `Footstep` / `Land` | `"LeftFoot"`, `"RightFoot"` | Small dust puff at foot ground position. |

Give every beat a marker (including target beats like `Lift`, `SlamHit`, `Land`, `Reset`) and place an anticipation key ~0.1 s before each snap so hits read cleanly.

## 2. Rig-agnostic R6 / R15 anchors

Resolve logical anchor names instead of hardcoding `"RightHand"` or `"UpperTorso"`:

| Anchor name | R15 | R6 | Follow mode |
| --- | --- | --- | --- |
| `Root` | `HumanoidRootPart.RootAttachment` | `HumanoidRootPart.RootAttachment` | `Full` |
| `Ground` / `Feet` | `HumanoidRootPart` shifted `-(HipHeight + Size.Y/2)` | `HumanoidRootPart` shifted `-3` studs | `Flat` |
| `Torso` / `Chest` | `UpperTorso.BodyFrontAttachment` | `Torso.BodyFrontAttachment` | `Full` |
| `LowerTorso` | `LowerTorso` | `Torso` | `Full` |
| `Head` | `Head.FaceCenterAttachment` | `Head.FaceCenterAttachment` | `Full` |
| `RightHand` / `LeftHand` | `RightHand.RightGripAttachment` / `LeftHand.LeftGripAttachment` | `Right Arm` / `Left Arm` grip or `(0, -1, 0)` tip | `Full` |
| `RightArm` / `LeftArm` | `RightLowerArm` / `LeftLowerArm` | `Right Arm` / `Left Arm` | `Full` |
| `RightFoot` / `LeftFoot` | `RightFoot` / `LeftFoot` | `Right Leg` / `Left Leg` at `(0, -1, 0)` | `Full` |
| `Weapon` / `OffHand` / `Sheath` | `BodyAttach` / `OffHandAttach` / `SheathAttach` | Same | `Full` |

Follow modes (keep effect parts `Anchored = true` so Humanoid physics are undisturbed):
- **`Full`**: matches anchor position and rotation every `Heartbeat` (hand glow, blade aura).
- **`Position`**: follows position only, staying world-upright (halos, floating sigils).
- **`Flat`**: follows horizontal XZ and yaw only, staying level on the floor during lunges/slams (ground rings, cast circles).

R6 limbs sweep wider shoulder arcs with no elbow/knee bend; attach slash bursts to `Root` with a forward offset (e.g., `CFrame.new(0, 0.2, -4)`) for consistent arcs across R6/R15.

## 3. Binding pattern (`bind.lua` architecture)

Key guarantees for every marker binding session:
1. **Separate sustained from one-shot:** sustained auras/trails (`Rate > 0`) carry a tag (e.g. `"charge"`, `"trail"`). Releasing a tag sets `Enabled = false` and waits `Lifetime.Max` before destroying so particles/ribbons never pop off mid-air.
2. **Interrupt & cancel safety:** disconnect all `GetMarkerReachedSignal` connections and release all sustained/tagged handles on both `track.Stopped` (stun/death/cancel) and `character.AncestryChanged` (despawn). Detect early cancel with `track.Length > 0 and track.TimePosition >= track.Length - 0.05`.
3. **Zero-remote cosmetic binding (`onAnimator`):** for replicated animations (footsteps, weapon trails, idle auras), subscribe once per spawned character to `animator.AnimationPlayed` on each observing client and bind matching `AnimationId` / `Animation.Name` entries locally.

```luau
--!strict
local RunService = game:GetService("RunService")

type Handle = {
	finished: boolean,
	_sustained: boolean?,
	release: (self: Handle, fadeSeconds: number?) -> (),
	stop: (self: Handle) -> (),
	setTimeScale: ((self: Handle, scale: number) -> ())?,
}

local function bindTrack(
	track: AnimationTrack,
	character: Model,
	markers: { [string]: (value: string, ctx: any) -> () },
	onStop: ((isCancel: boolean) -> ())?
)
	local conns: { RBXScriptConnection } = {}
	local active: { Handle } = {}
	local tagged: { [string]: { Handle } } = {}
	local cleaned = false

	local ctx = { track = track, character = character }

	function ctx:keep(handle: Handle, tag: string?): Handle
		table.insert(active, handle)
		if tag then
			tagged[tag] = tagged[tag] or {}
			table.insert(tagged[tag], handle)
		end
		return handle
	end

	function ctx:release(tag: string?, fade: number?)
		local list = if tag then tagged[tag] else active
		if not list then return end
		for _, h in list do
			if not h.finished then h:release(fade) end
		end
		if tag then tagged[tag] = nil end
	end

	local function cleanup(isCancel: boolean)
		if cleaned then return end
		cleaned = true
		for _, c in conns do c:Disconnect() end
		table.clear(conns)
		for _, h in active do
			if not h.finished and h._sustained then
				h:release()
			end
		end
		if onStop then onStop(isCancel) end
	end

	for name, cb in markers do
		table.insert(conns, track:GetMarkerReachedSignal(name):Connect(function(value: string)
			if not cleaned then cb(value, ctx) end
		end))
	end
	table.insert(conns, track.Stopped:Connect(function()
		local nearEnd = track.Length > 0 and track.TimePosition >= track.Length - 0.05
		cleanup(not nearEnd)
	end))
	table.insert(conns, character.AncestryChanged:Connect(function(_, parent)
		if not parent then cleanup(true) end
	end))

	return { handles = active, ctx = ctx, cleanup = function() cleanup(true) end }
end

local function onAnimator(
	animator: Animator,
	character: Model,
	map: { [string]: { [string]: (value: string, ctx: any) -> () } }
): RBXScriptConnection
	return animator.AnimationPlayed:Connect(function(track)
		local anim = track.Animation
		local markers = anim and (map[anim.AnimationId] or map[anim.Name])
		if markers then
			bindTrack(track, character, markers)
		end
	end)
end

return { bindTrack = bindTrack, onAnimator = onAnimator }
```

## 4. Synchronized hit-stop, camera punch, and impact frames

- **Lockstep hit-stop:** never freeze particles without freezing the character. Save each playing `AnimationTrack.Speed` and each active handle's time scale, set both to `0`, wait in real time (`task.delay` / `os.clock()`), then restore only tracks still playing and handles not yet finished. Keep hits short (`0.04–0.08 s`).
- **Non-drifting camera shake:** bind **two** `BindToRenderStep` callbacks with a unique per-module GUID suffix:
  - `Enum.RenderPriority.Camera.Value - 1`: multiply `cam.CFrame` by `lastOffset:Inverse()` to undo last frame's shake before Roblox camera scripts run.
  - `Enum.RenderPriority.Camera.Value + 1`: compute squared decay `(1 - elapsed / fade)^2 * math.rad(mag)` via `math.noise`, multiply `cam.CFrame * offset`, and store `lastOffset`. Unbind and undo when active shakes empty so the camera never drifts permanently.
- **Distance gating:** scale shake magnitude by `1 - (dist / maxDistance)` (default `250` studs) and skip completely beyond range.
- **FOV pulse & impact frames:** store base FOV once in a camera attribute (`_VFXBaseFov`) so overlapping pulses restore the true base. Stack `ColorCorrectionEffect` impact frames (`2–3` frames, auto-destroyed) + FOV punch (`-8` to `-14`) + strong shake only on heavy hits and finishers; respect photosensitivity caps (`<= 3` large flashes/s) and reduce-flash settings.

## 5. Code-driven effects & client-server split

- **Code-driven clocked handles:** wrap procedural parts (Bezier tendrils/chains updated via one `workspace:BulkMoveTo` per frame, floor cracks at `y + 0.04`, segmented Neon bolts) in a handle with `:setTimeScale(s)`, `:release(fade)`, and `:stop()`, stepped from a single `Heartbeat` using `dt * handle._scale` so hit-stop and cancel cleanup handle them identically to emitters.
- **Server owns gameplay, client owns presentation:**
  - Disposable impact sparks: `UnreliableRemoteEvent`.
  - Ordered start/stop ability cues: `RemoteEvent` (plus replicated state attribute for late joiners on active auras).
  - Replicated animations (footsteps, weapon swings, idle auras): `onAnimator` on each observing client with zero remote traffic.
- **Target reactions (client-side):** never unanchor a server-owned NPC locally. Clone targets into a client-only folder, hide originals (`LocalTransparencyModifier = 1`, disable collision/query/name display), drive or `BallSocketConstraint`-ragdoll the proxy (keep `Humanoid` for R6 clothing with `EvaluateStateMachine = false`, `PlatformStand = true`, `BreakJointsOnDeath = false`, `RequiresNeck = false`), and always restore originals on finish or cancel. Note that physics ignores `Bind.hitstop` unless anchored during scale `0` and restored with saved velocities.
