---
name: roblox-combat-systems
description: Design, implement, and review Roblox combat systems. Use for melee, ranged, abilities, cooldowns, hit detection, damage validation, status effects, enemy AI hooks, combat UI, balance knobs, VFX/SFX, and exploit-resistant remotes.
---

# Roblox Combat Systems

## Goal

Make combat readable, responsive, and server-authoritative. Clients predict feedback immediately; the server owns hit confirmation, damage, cooldowns, state transitions, and rewards.

## Authority Rules

- Client sends *intent* only: action ID, aim origin/direction, and `workspace:GetServerTimeNow()` timestamp.
- Server validates cooldown, combat state, range, line of sight, team/friendly fire, stamina, and target liveness.
- Never let the client decide final hit, damage, knockback magnitude, kill credit, or loot.
- Rate-limit combat remotes (`roblox-security`) and keep authoritative balance tables in `ServerStorage` or read-only shared modules.

## Combat Loop & Implementation Areas

- Phases: **anticipation -> action (active hitbox window) -> impact (hit-stop, VFX/SFX) -> recovery**.
- Status effects with explicit duration, stacking rule (`refresh` / `stack` / `ignore`), and cleanup on death/leave.
- Enemy AI hooks: target selection, aggro table, telegraphing, and leash distance.
- Reward/kill credit tied strictly to server-confirmed contribution.

## Server-Authoritative Patterns

### 1. Cooldown & state-machine table

Track per-player state server-side and clear it on `PlayerRemoving` / `CharacterRemoving`.

```luau
--!strict
export type CombatState = "Idle" | "Windup" | "Active" | "Recovery" | "Stunned"
type Fighter = { state: CombatState, stateUntil: number, cooldowns: { [string]: number } }

local TRANSITIONS: { [CombatState]: { [CombatState]: boolean } } = {
	Idle = { Windup = true, Stunned = true },
	Windup = { Active = true, Stunned = true, Idle = true },
	Active = { Recovery = true, Stunned = true },
	Recovery = { Idle = true, Stunned = true },
	Stunned = { Idle = true },
}

local function canUseAbility(fighter: Fighter, id: string, now: number): boolean
	if fighter.state ~= "Idle" and now < fighter.stateUntil then
		return false
	end
	return now >= (fighter.cooldowns[id] or 0)
end

local function setState(fighter: Fighter, nextState: CombatState, duration: number, now: number): boolean
	if not TRANSITIONS[fighter.state][nextState] then
		return false
	end
	fighter.state = nextState
	fighter.stateUntil = now + duration
	return true
end
```

### 2. Lag compensation timestamp window

Clamp the client-supplied attack timestamp to a bounded window derived from `workspace:GetServerTimeNow()` and `player:GetNetworkPing()` so high-latency players feel fair without allowing time-spoofing.

```luau
--!strict
local MAX_REWIND_SECONDS = 0.25

local function validateTimestamp(player: Player, clientTime: unknown): number?
	if typeof(clientTime) ~= "number" or not math.isfinite(clientTime) then
		return nil
	end
	local serverNow = workspace:GetServerTimeNow()
	local maxAllowedLag = math.min(MAX_REWIND_SECONDS, player:GetNetworkPing() * 1.5 + 0.08)
	if clientTime > serverNow + 0.05 or (serverNow - clientTime) > maxAllowedLag then
		return nil -- future or too stale
	end
	return clientTime
end
```

### 3. Spatial hitbox validation (`GetPartBoundsInBox` / `Shapecast`)

Reuse `OverlapParams` / `RaycastParams` with `FilterType = Enum.RaycastFilterType.Exclude` to avoid allocations per swing. Use `GetPartBoundsInBox` for melee arcs/sweeps and `Shapecast` for thick projectiles or lunges.

```luau
--!strict
local function getMeleeTargets(attacker: Model, size: Vector3, offset: CFrame, params: OverlapParams): { Model }
	local root = attacker:FindFirstChild("HumanoidRootPart") :: BasePart?
	if not root then
		return {}
	end
	params.FilterDescendantsInstances = { attacker }
	local hits = workspace:GetPartBoundsInBox(root.CFrame * offset, size, params)
	local seen: { [Model]: boolean } = {}
	local targets: { Model } = {}
	for _, part in hits do
		local model = part:FindFirstAncestorOfClass("Model")
		local humanoid = model and model:FindFirstChildOfClass("Humanoid")
		if model and humanoid and humanoid.Health > 0 and not seen[model] then
			seen[model] = true
			table.insert(targets, model)
		end
	end
	return targets
end

local function sweepProjectile(origin: Vector3, radius: number, delta: Vector3, params: RaycastParams): RaycastResult?
	return workspace:Spherecast(origin, radius, delta, params)
end
```

### 4. Client-predicted VFX/SFX via `RemoteEvent`

1. Attacker client immediately plays swing animation, local trail, and anticipation SFX (passing `workspace:GetServerTimeNow()` to `CombatAction:FireServer`).
2. Server validates state, cooldown, timestamp, and hitbox/shapecast; applies authoritative damage and knockback.
3. Server broadcasts `CombatEvent:FireAllClients(actionId, attacker, targets, serverTime)` (or minimal packed `buffer` for high-frequency games) so other clients play VFX/SFX and attacker confirms hit-stop/damage numbers. Never spawn combat VFX from the server.

## Output & Verification Checklist

Document: combat state flow, server validations, balance knobs, feedback hooks, and exploit/regression test cases.

## Related skills

Validate remotes and damage paths with `roblox-security`, add impact feel with `roblox-animation-audio-feedback`, tune payloads with `roblox-networking`, and verify multiplayer behavior with `roblox-testing`.
