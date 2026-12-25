---
name: roblox-security
description: Anti-exploit design - never trust the client, validate every remote argument (NaN, spoofed instances, strings), rate limiting, ProximityPrompt/ClickDetector abuse, network ownership, movement and hit validation, economy/trade duplication, code confidentiality, secure teleports, Device Trust API, heuristics, Ban API. Use when writing server handlers for client input, combat/economy/trading, or reviewing for exploits.
---

# Roblox security

**Exploiters fully control their client**: they can run any Luau, read every replicated script (decompiled), fire any remote with any arguments at any rate, edit local properties (`WalkSpeed`, prompt `Enabled`, `MaxActivationDistance`), and move anything they have network ownership of. Security comes from server design.

## Core rules

1. **The server decides.** Clients send *intent* ("I pressed attack aiming here"), never *results* ("I dealt 50 damage", "give me 100 coins").
2. **Validate every argument** of every `OnServerEvent`/`OnServerInvoke`: type, structure, range, finiteness.
3. **Validate context**: alive, in range, off cooldown, owns the item, allowed to act.
4. **Rate limit** everything a client can trigger (remotes, prompts, touches, clicks).
5. **Keep secrets server-side**: server code in `ServerScriptService`/`ServerStorage`; API keys via `HttpService:GetSecret()`; never ship unreleased content to production.
6. **Prefer silent mitigation** (drop, clamp, correct state) over instant kicks; escalate on repeated signals.

## Argument validation & rate limiting

Treat every handler parameter after `player` as `unknown` and narrow with server-side validators (`number` rejecting NaN/`±inf`, `integer`, `string` checking max length + valid UTF-8, `vector3` checking finiteness + magnitude, `instanceIn` checking real `Instance` + class + trusted container, `enum` allow-list).

- Look items up by ID in **server** tables (`ITEMS[itemId]`); never read prices/stats from client data or replicated `ValueBase` instances.
- Cap table sizes and iterate client tables defensively.
- Use a per-player **token bucket** rate limiter (cleaned up on `PlayerRemoving`) for expensive or exploitable actions: DataStore/Badge/HTTP calls, cloning, teleports, currency grants, broadcasts.

Full `Validate` module and `newLimiter` implementation: [references/patterns.md](references/patterns.md).

## Client-triggered instances are not safe

| Object | What exploiters can do | Server must |
| --- | --- | --- |
| `ProximityPrompt` | Fire while disabled; alter distance/LOS/`HoldDuration` locally. Only `Triggered` gets a distance check. | Re-check enabled state, distance, alive, cooldown. |
| `ClickDetector` | Fire from any distance even when disabled (no server checks). | Same as above. |
| `DragDetector` | Click events unchecked; drag checks only `Enabled` and `PermissionPolicy`. | Validate drag results on the server. |
| `Touched` on client-owned parts | Fake or suppress touches. | Validate with server-side distance/overlap queries. |

Anchor parts holding these objects, or call `part:SetNetworkOwner(nil)` for server ownership.

## Network ownership and movement

Clients own their character physics (teleport, fly, noclip, speed hack, fling, suppress `Touched`). Options, strongest first:

1. **Server authority** (`Workspace.AuthorityMode = Server`, opt-in): server simulates movement with client prediction and rollback, eliminating movement exploits.
2. **Server movement checks**: compare horizontal (XZ) displacement per interval against max speed + latency tolerance; exempt legitimate server-triggered teleports via a server flag; rubber-band instead of kicking.
3. Keep gameplay-critical unanchored parts server-owned: `part:SetNetworkOwner(nil)`.

## Combat validation (hit reports)

Client sends origin, direction/target part, and timestamp. Server checks:
- Origin near character's **server** position (tolerance scaled by `player:GetNetworkPing()`).
- Target alive, enemy, within weapon range; claimed hit point near target's server position.
- Server raycast against **static** geometry finds no wall between origin and target.
- Fire rate, ammo, reload/sprint state tracked on server. See `roblox-combat-systems`.

## Economy, trading, purchases

- Currency, inventory, and prices exist only on the server; check balance and apply atomically.
- Trades: validate both sides fully, commit both, then save both; revert everything on failure. Lock items during trades and save immediately after to prevent leave-before-save dupes.
- Robux purchases: grant only in `MarketplaceService.ProcessReceipt` (developer products) or after a server ownership check (passes). Never trust `PromptProductPurchaseFinished` from the client.

## Confidentiality

- Any replicated `LocalScript`, client `Script`, or `ModuleScript` can be decompiled -- never mix server-only branches into shared modules.
- Replicated models, UI, and attributes can be data-mined; keep unreleased content in separate private universes.
- Clients can teleport to **any place in the universe**: set **Access Control for Places -> Secure within universe only** in Creator Dashboard, and verify eligibility on join (default deny).
- Never store API keys in scripts or attributes; use `HttpService:GetSecret`.

## Device trust (hardware attestation)

`Player.DeviceTrustLevel` (server-read) reports `Pending` -> `Unknown` / `None` / `Standard` / `Full` (Android/Chromebook/Quest supported; web `None`; iOS/desktop/console `Unknown` -- **`Unknown` != untrusted**; Studio `Pending`). Complements server validation, never replaces it.

- Prefer routing (ranked queues) or gating (trading) over rejecting players; treat `Pending` as untrusted for sensitive features.
- One-per-place join hook: `IntegrityService.EvaluatePlayerDeviceTrust` (snippet in [references/patterns.md](references/patterns.md)).

## Detection and consequences

Layer heuristics on top of validation: fastest completion time, resource gain rate, inhuman cadence, honeypot remotes. Accumulate suspicion score; ladder: silent log -> quiet mitigation -> restrict features -> kick/ban. Delay visible consequences so exploiters cannot bisect checks.

Enable `Players.BanningEnabled` and use `Players:BanAsync` (wrapped in `pcall`, fallback to `:Kick`; prefer time-limited bans and check `GetBanHistoryAsync`). Ban Lists (Creator Dashboard, from Jan 29, 2027) share bans across games. Snippet: [references/patterns.md](references/patterns.md).

Security review checklist and vulnerable-code patterns: [references/checklist.md](references/checklist.md).

## Related skills

`roblox-networking`, `roblox-combat-systems`, `roblox-data-stores`, `roblox-code-review`.
