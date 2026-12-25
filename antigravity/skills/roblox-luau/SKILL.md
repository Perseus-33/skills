---
name: roblox-luau
description: Modern, type-safe Luau for Roblox, covering --!strict and the new type solver, generics, string interpolation, if-expressions, task library, require-by-string, module/OOP patterns, error handling with retries, buffer/vector, and legacy APIs to avoid. Use when writing, refactoring, or explaining any Roblox script, fixing type errors, or modernizing old Lua code.
---

# Modern Luau for Roblox

Luau is Roblox's gradually-typed Lua 5.1 derivative. Apply these defaults to **every** script unless the project clearly uses another convention.

## Defaults for all generated code

1. `--!strict` at the top of new ModuleScripts (and Scripts when practical). Type public functions.
2. Fetch services with `game:GetService("Name")` at the top, never `game.Name`.
3. Use `task.wait`, `task.spawn`, `task.defer`, `task.delay`, `task.cancel`. Never `wait`, `spawn`, `delay`.
4. Wrap yielding engine calls that can fail (DataStore, HTTP, Marketplace, Teleport, `*Async`) in `pcall`.
5. Prefer `*Async` APIs (`LoadCharacterAsync`, `GetProductInfoAsync`, `UserHasBadgeAsync`, etc.).
6. Disconnect connections and destroy created instances (see "Cleanup" below).
7. Naming: `PascalCase` for services, modules, classes, types, instances; `camelCase` for locals/functions; `SCREAMING_SNAKE_CASE` for constants.
8. Tabs for indentation (StyLua default), double quotes.

## Modern syntax notes

Snippets for compound assignment, if-expressions, string interpolation, generalized iteration, `table.freeze`/`create`/`clone`, and `math.lerp`: [references/patterns.md](references/patterns.md).

- `pairs`/`ipairs` still work; generalized iteration is preferred and iterates arrays in order.
- `#t` is only defined for arrays without holes; setting `t[i] = nil` in the middle creates holes.
- Numbers are doubles (exact integers to 2^53); use `math.floor`/`//` for integer math.
- Avoid `tick()`: use `os.clock()` for benchmarks, `workspace:GetServerTimeNow()` for synced time, `os.time()`/`DateTime.now()` for wall-clock UTC.
- **Studio betas (not for published code yet):** `if local`/`if const` and `while local`/`while const` bindings; **Luau Modularity** (`export` values/functions/types with frozen module tables and cyclic requires when every module uses `export`). Enable under File -> Beta Features before using them.

## Types (new type solver)

Roblox's **new type solver** is generally available (`Workspace.UseNewLuauTypeSolver`, `Workspace.LuauTypeCheckMode`). Write code that checks cleanly under `--!strict`.

```luau
--!strict
export type Item = { id: string, name: string, stack: number, tags: { string }? }
type Rarity = "Common" | "Rare" | "Legendary"

local function first<T>(list: { T }): T?
	return list[1]
end

local part = workspace:FindFirstChild("Door") :: BasePart?
```

- Refine before use: `if part then ... end`, `if typeof(x) == "Instance" and x:IsA("BasePart") then`.
- `typeof(v)` knows Roblox types (`"Vector3"`, `"Instance"`); `type(v)` only knows Lua types.
- Avoid `any` except at trust boundaries (remote payloads, decoded JSON) -- validate, then narrow.

Generics, type packs, `read`/`write`, type functions, OOP typing, strict migration: [references/type-system.md](references/type-system.md).

## Modules and require

ModuleScripts run once per environment (server or each client) and cache one return value. A module in `ReplicatedStorage` required by both sides runs twice with separate state.

```luau
local Config = require("./Config") -- sibling (script.Parent)
local Utils = require("@self/Utils") -- child of script
local Shared = require("@game/ReplicatedStorage/Shared") -- absolute from game
```

- String paths (`./`, `../`, `@self/`, `@game/`) **do not wait** for replication; use instance paths with `WaitForChild` when replication is not guaranteed.
- **Aliases** (opt-in): a `.config` ModuleScript returning `{ luau = { aliases = { Shared = "./Shared" } } }` enables `require("@Shared/...")` beneath its parent. `.luaurc` is not read inside the DataModel.
- Never create circular requires; break cycles with dependency injection or events.
- Never yield at module top level (blocks every requirer).

OOP class pattern, exponential-backoff `retry`, and cleanup code: [references/patterns.md](references/patterns.md).

## Concurrency: the task library

| Call | Behavior |
| --- | --- |
| `task.spawn(fn, ...)` | Run now (until first yield) on a new thread. |
| `task.defer(fn, ...)` | Run at the end of the current resumption cycle. |
| `task.delay(t, fn, ...)` | Run after `t` seconds. Returns a thread you can `task.cancel`. |
| `task.wait(t?)` | Yield >= `t` seconds (one frame if omitted); returns elapsed time. |
| `task.cancel(thread)` | Stop a spawned/delayed thread. |
| `task.desynchronize()` / `task.synchronize()` | Parallel Luau (inside Actors) -- see `roblox-performance`. |

- Per-frame work: `RunService.Heartbeat`, `PreSimulation`/`PostSimulation`, or `BindToRenderStep` (client). Use `deltaTime`, not `while true do task.wait() end`.
- Write handlers for **deferred** signal behavior (`Workspace.SignalBehavior = Deferred`): do not assume handler side effects are visible right after `:Fire()`.
- Never yield inside metamethods or synchronous `Changed` callbacks.

## Cleanup (memory leaks are the #1 Roblox bug)

- `Instance:Destroy()` disconnects that instance's connections and locks `Parent`; it does **not** clear Lua table references -- nil out entries on `PlayerRemoving`/`Destroyed`.
- Use `:Once()` for one-shot connections and a Trove/Janitor/Maid helper for grouped cleanup.
- Keys that are `Player`/`Instance` objects in long-lived tables leak unless explicitly removed.

## Buffers and vectors

- `buffer` suits compact network payloads, large grids, and binary serialization.
- `buffer.readvectorf32x3(b, offset)` / `buffer.writevectorf32x3(b, offset, v)` (and `x2`, Z = 0) move a whole `vector` in one instruction (2-3x faster than three `f32` calls).
- `SerializationService:SerializeValue(value)` / `:DeserializeValue(b)` converts booleans, numbers, strings, buffers, Roblox datatypes, and nested arrays/string-keyed dictionaries to/from `buffer` (no Instances, functions, cyclic tables, or boolean keys; limits: 100 levels, 250,000 entries, 4 MiB; wrap in `pcall`).

Snippets: [references/patterns.md](references/patterns.md). Stdlib quick reference: [references/stdlib-cheatsheet.md](references/stdlib-cheatsheet.md).

## Legacy APIs

Do not write `wait`/`spawn`/`delay`, `game.Workspace`, `Instance.new(class, parent)`, `Humanoid:LoadAnimation`, `Model:SetPrimaryPartCFrame`, `FindPartOnRay`, `Body*` movers, or non-`Async` yielding methods. Full legacy -> current deprecation map: [../roblox-code-review/references/deprecated-apis.md](../roblox-code-review/references/deprecated-apis.md) (via `roblox-code-review`).

## Performance idioms (only where it matters)

- Measure first (`debug.profilebegin`/`profileend`, MicroProfiler, Script Profiler).
- `--!native` / `@native` for math-heavy code with typed parameters (mind compile time + memory limits).
- Cache `Instance` lookups and services outside loops; reuse `RaycastParams`/`OverlapParams`.
- Build large strings with `table.concat` or `buffer`, not repeated `..` in loops.

## Related skills

`roblox-architecture`, `roblox-networking`, `roblox-performance`, `roblox-code-review` (review checklist & full deprecation map).
