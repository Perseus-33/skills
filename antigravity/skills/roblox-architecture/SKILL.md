---
name: roblox-architecture
description: Roblox project structure and client/server model - replication, where code and assets belong (ServerScriptService, ReplicatedStorage, StarterPlayer), RunContext, service/controller bootstrapping, player/character lifecycle, CollectionService components, attributes, streaming-safe client code, library choices. Use when starting a project, deciding where code goes, or fixing replication/streaming bugs.
---

# Roblox game architecture

## The model in one paragraph

Every Roblox game is a **server** (authoritative, runs `Script`s, sees everything, owns DataStores) plus one **client** per player (runs `LocalScript`s / client `Script`s, renders, reads input). The server's DataModel **replicates** to clients automatically. Client changes do **not** replicate back, except physics of network-owned parts (its character by default), its own `Humanoid` state/animations, and remote calls. Assume every client is compromised (`roblox-security`). Design every feature as: *client requests -> server validates and decides -> state replicates -> clients render*.

## Where things go

| Container | Runs/visible on | Put here |
| --- | --- | --- |
| `ServerScriptService` | Server only | Server `Script`s and server-only ModuleScripts (game logic, data, anti-cheat). |
| `ServerStorage` | Server only | Server-only assets: maps, NPC templates, tools, secrets-adjacent config. |
| `ReplicatedStorage` | Both | Shared modules (types, config, pure logic), `RemoteEvent`s, client-cloned assets. |
| `ReplicatedFirst` | Client, first | Loading screen only (replicates before everything else). |
| `StarterPlayer.StarterPlayerScripts` | Client (copied once) | Client entry point and controllers. |
| `StarterPlayer.StarterCharacterScripts` | Client (copied per spawn) | Per-character client scripts (rarely needed). |
| `StarterGui` | Client (copied to `PlayerGui`) | `ScreenGui`s (`ResetOnSpawn = false` unless reset on death is wanted). |
| `Workspace` | Both (streamed) | The 3D world only; never code or templates. |
| `Lighting`, `SoundService`, `Teams`, `TextChatService` | Both | Their respective config objects. |

- Code in `ReplicatedStorage` is **downloadable by exploiters** -- never put server logic, secrets, admin lists, or anti-cheat thresholds there.
- Non-`Legacy` `Script.RunContext` (`Server`, `Client`, `Plugin`) runs **regardless of container** (a `Client` Script in `ReplicatedStorage` runs on every client). Keep templates free of unintended scripts.

## Project layout (Rojo-style, recommended)

```text
src/
  server/            -> ServerScriptService.Server   (init.server.luau = entry point)
    Services/        -> one ModuleScript per system (DataService, CombatService, ...)
  client/            -> StarterPlayer.StarterPlayerScripts.Client (init.client.luau)
    Controllers/     -> one ModuleScript per client system (InputController, UIController, ...)
  shared/            -> ReplicatedStorage.Shared (types, config, pure logic, network definitions)
Packages/            -> ReplicatedStorage.Packages (Wally/pesde dependencies)
ServerPackages/      -> ServerScriptService.ServerPackages
```

One entry script per side, everything else a ModuleScript for deterministic load order and testability. Tooling setup: `roblox-tooling`.

## Core code patterns

Full copy-paste implementations for all three patterns below live in [references/patterns.md](references/patterns.md):

- **Bootstrapping**: two-phase `init()` (sync, no yields) then `task.spawn(start)` with `debug.setmemorycategory(name)`. Mirror `Services` with `Controllers`. Frameworks like Knit are unnecessary unless an existing project already uses one.
- **Player & character lifecycle**: handle existing `Players:GetPlayers()` and `player.Character` on startup; re-bind per-character state on `CharacterAdded`; save, release locks, and clear player-keyed tables on `PlayerRemoving`; flush saves in `game:BindToClose` (~30 s budget).
- **CollectionService components**: connect `GetInstanceAddedSignal` / `GetInstanceRemovedSignal`, process `GetTagged(TAG)` on startup, and store per-instance cleanup callbacks. Scales cleanly and handles streaming. Configure components with **attributes** instead of `IntValue`/`StringValue` children.

## Sharing state

| Need | Use |
| --- | --- |
| Small per-instance/per-player values visible to clients | Attributes on the instance / `Player` (server sets). |
| Events and requests | `RemoteEvent` / `UnreliableRemoteEvent` (`roblox-networking`). |
| Large or per-player private state (inventory, quests) | Server-owned tables + snapshot/diff remotes to that player only. |
| Same-side communication | Module calls or typed Signal module -- not `BindableEvent`, `_G`, or `shared`. |
| Persistent data | `roblox-data-stores`. Cross-server: MessagingService / MemoryStore. |

## Streaming (on by default for new places)

With `Workspace.StreamingEnabled`, clients only have nearby parts:
- `WaitForChild` (with timeout when optional) or nil-check anything in `Workspace`.
- `ModelStreamingMode = Atomic` for models needed whole; `Persistent` only when always required (memory cost).
- Treat `GetChildren`, raycasts, and property reads of streamed-out parts as partial/stale; run full-world queries server-side.
- Pre-stream destinations server-side with `player:RequestStreamAroundAsync(position)` before teleporting.
- Scopes, racing, free cameras: `player.FrustumStreaming = Enum.FrustumStreamingMode.Automatic`.

Full catalog & Workspace settings: [references/streaming.md](references/streaming.md).

## Anti-patterns

- Loose `Script`s duplicated inside parts/models (use tags + one service).
- Polling loops (`while task.wait(0.1) do check() end`) instead of events or `Heartbeat` with `deltaTime`.
- Trusting the client for game state, or firing remotes every frame.
- `_G`/`shared` globals, circular requires, yielding at module top level.
- Cloning maps into `Workspace` from the client.
- Storing per-player data in the character (destroyed on death).

Library ecosystem (signals, cleanup, networking, UI, ECS, data): [references/ecosystem.md](references/ecosystem.md).

## Related skills

`roblox-networking`, `roblox-security`, `roblox-data-stores`, `roblox-combat-systems`, `roblox-tooling`, `roblox-performance`.
