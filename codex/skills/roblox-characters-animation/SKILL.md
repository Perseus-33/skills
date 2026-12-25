---
name: roblox-characters-animation
description: Characters and animation - Humanoid properties/states, spawning (LoadCharacterAsync), health and damage, HumanoidDescription appearance, Animator/AnimationTrack playback, priorities and markers, default animation replacement, Tools, TweenService, IKControl, Character Controller Library (beta). Use when changing movement, abilities, damage, respawn, avatars, animations, tweens, or tools/weapons.
---

# Characters and animation

## Character basics

- A player character is a `Model` with a `Humanoid`, `HumanoidRootPart` (move via `character:PivotTo(cframe)`), R15 body parts, and an `Animate` LocalScript.
- Configure defaults in Studio **Avatar Settings** and `StarterPlayer` (`CharacterWalkSpeed`, `CharacterJumpHeight` or `CharacterUseJumpPower` + `CharacterJumpPower`).
- Custom character: `StarterCharacter` in `StarterPlayer`. Custom spawns: `Players.CharacterAutoLoads = false`, then `player:LoadCharacterAsync()` (`LoadCharacter` is deprecated).
- Bind per-character logic in `CharacterAdded`. With `Workspace.PlayerCharacterDestroyBehavior` (on by default), old characters destroy right after `CharacterRemoving` and `Player` 5 s after `PlayerRemoving` -- read needed attributes/`UserId`/leaderstats **before** yielding. `Disabled` opt-out is removed end of Feb 2027.
- `Workspace.RejectCharacterDeletions` is forced on from Jan 12, 2027: clients cannot replicate deleting character parts; destroy from the server.
- **Avatar Joint Upgrade** (mandatory for R15 Feb 18, 2027; `StarterPlayer.AvatarJointUpgrade` removed): engine R15 uses `AnimationConstraint` + `BallSocketConstraint` and `AccessoryRigidConstraint`, not `Motor6D`/`AccessoryWeld`. Find joints by class, drive procedural poses via `AnimationConstraint.Transform` inside `RunService:BindToSimulation`, and never animate `Attachment.CFrame`. `IKControl` respects ball-socket limits. Custom `Motor6D` models and R6 are untouched.
- Client-set `WalkSpeed`/`JumpHeight` are exploitable; enforce limits server-side or via server authority (`roblox-security`).

## Health and damage (server)

```luau
--!strict
local Players = game:GetService("Players")

local function damage(target: Model, amount: number, source: Player?)
	local humanoid = target:FindFirstChildOfClass("Humanoid")
	if not humanoid or humanoid.Health <= 0 then
		return
	end
	humanoid:SetAttribute("LastDamagedBy", if source then source.UserId else 0)
	humanoid:TakeDamage(amount) -- respects ForceField; use Health -= amount to bypass
end

Players.PlayerAdded:Connect(function(player)
	player.CharacterAdded:Connect(function(character)
		local humanoid = character:WaitForChild("Humanoid") :: Humanoid
		humanoid.MaxHealth = 150
		humanoid.Health = 150
		humanoid.Died:Once(function()
			print(`{player.Name} died (killer {humanoid:GetAttribute("LastDamagedBy")})`)
		end)
	end)
end)

return damage
```

- Disable default regen by deleting/replacing the `Health` script in `StarterCharacterScripts`.
- `Humanoid.BreakJointsOnDeath = false` + constraints for ragdolls.
- **Single Collider / Consistent Gameplay preset**: uniform mass, `HipHeight`, collider; limbs stay non-collidable. Ragdolls need `Humanoid.EvaluateStateMachine = false`; `HumanoidRootPart` skips `Touched`/raycasts/overlaps and sinks after death (read death pos from `UpperTorso`). With **Use hitbox** (`TouchAndQueryDetectionMode`), hits report `HitboxPart`, never a limb -- resolve via `hit.Parent:FindFirstChildOfClass("Humanoid")`. `BodyPartsCollidableOnDeath` controls corpse collisions.
- States: `ChangeState`, `SetStateEnabled`, `StateChanged`. Read-only helpers: `MoveDirection`, `FloorMaterial`, `RootPart`, `SeatPart`.
- `humanoid:MoveTo(position)` walks NPCs (times out after 8 s; re-issue for long paths).

## Appearance

```luau
--!strict
local Players = game:GetService("Players")

local function applyUniform(player: Player)
	local character = player.Character
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not humanoid then
		return
	end
	local ok, description = pcall(function()
		return Players:GetHumanoidDescriptionFromUserIdAsync(player.UserId)
	end)
	if not ok then
		return
	end
	description.Shirt, description.Pants, description.HeightScale = 123456, 654321, 1.05
	pcall(function()
		humanoid:ApplyDescriptionAsync(description) -- server-side; replicates
	end)
end

return applyUniform
```

`Player:LoadCharacterWithHumanoidDescriptionAsync(description)` spawns directly with an outfit. Non-Async variants are deprecated.

## Animation playback

```luau
--!strict
local function playAttack(character: Model, animation: Animation): AnimationTrack?
	local humanoid = character:FindFirstChildOfClass("Humanoid")
	local animator = humanoid and humanoid:FindFirstChildOfClass("Animator")
	if not animator then
		return nil
	end
	local track = animator:LoadAnimation(animation) -- Humanoid:LoadAnimation is deprecated
	track.Priority = Enum.AnimationPriority.Action
	track.Looped = false
	track:GetMarkerReachedSignal("Hit"):Connect(function(param)
		print("hit frame reached", param)
	end)
	track:Play(0.1)
	return track
end

return playAttack
```

- Play own character animations on the **client** (replicates via Animator); NPC animations on the server (or clients for high-count cosmetic NPCs).
- Load each `Animation` once per Animator and reuse tracks (per-Animator track limit). Exception: server authority.
- Priorities: `Core < Idle < Movement < Action < Action2 < Action3 < Action4`. Events: `Stopped`, `Ended`, `GetMarkerReachedSignal` (`KeyframeReached` is superseded).
- Animation assets must be owned by or shared with the experience owner or they silently fail in live servers.
- Override defaults by editing `Animate` children (`animate.run.RunAnim.AnimationId`) or shipping a custom `Animate` in `StarterCharacterScripts`.
- Use `IKControl` for procedural look-at/foot planting/reaching.
- **Animation Graphs**: blend via `track:SetParameter(name, value)`. **State Machine** nodes track state/transitions (`(Any)` for interrupts); **Expression** nodes run one-line Luau math.

## Tweening

```luau
--!strict
local TweenService = game:GetService("TweenService")

local info = TweenInfo.new(0.6, Enum.EasingStyle.Quad, Enum.EasingDirection.Out)
local open = TweenService:Create(door, info, { CFrame = door.CFrame * CFrame.new(0, 8, 0) })
open.Completed:Once(function(state)
	print("door tween finished:", state)
end)
open:Play()
```

- Tween **anchored** parts or UI; use constraints for physics objects. Tween visual motion on **clients** (server tweens stutter and replicate every frame).
- Models: tween a `CFrameValue` and call `model:PivotTo(value)` in `Changed`, or weld to a primary part.
- `TweenService:GetValue(alpha, style, direction)` for custom curves; `SmoothDamp` for follow motion.

## Tools

`Tool` in `StarterPack`/`Backpack` with `Handle` (or `RequiresHandle = false`). `Equipped`, `Unequipped`, `Activated` fire on both sides (validate `Activated` rate/state server-side). Keep weapon logic in tagged modules rather than scripts per tool clone.

## Character Controller Library (beta)

CCL (`require("@rbx/AvatarAbilities")`) replaces the fixed Humanoid state machine with composable abilities coordinated by labels, sensors, conditions (`StartsWhen`/`RunsWhile`), conflicts (`Blocks`/`Stops`/`Suspends`), and lifecycle callbacks. Opt-in only (Beta Features + Avatar Settings -> Movement -> Abilities); APIs may change. Dec 2026 beta additions: **object interaction** (R15 + `AuthorityMode = Server` only) and **High-Fidelity Motion** (motion matching + root motion, 150+ clips). CCL animation runs on Animation Graphs.

Sketch: [references/character-controller-library.md](references/character-controller-library.md).

## Related skills

`roblox-security` (movement/damage validation), `roblox-combat-systems` (combat), `roblox-animation-audio-feedback` (feel & juice).
