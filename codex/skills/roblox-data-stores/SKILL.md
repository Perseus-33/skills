---
name: roblox-data-stores
description: Persistence and cross-server data - DataStoreService (UpdateAsync, retries, budgets, limits), session locking with ProfileStore, schema migrations, OrderedDataStore leaderboards, MemoryStore queues/sorted maps/hash maps, MessagingService, right-to-be-forgotten. Use when saving player data, building leaderboards or queues, or fixing data loss, duplication, or throttling.
---

# Roblox data stores and cloud services

## Choose the service

| Need | Service | Notes |
| --- | --- | --- |
| Player progress, inventory, settings | **DataStore** via ProfileStore (session-locked) | One key per player (`User_{UserId}`), <= 4 MB. |
| Global leaderboards | `OrderedDataStore` | Integer values only; periodic updates, cached reads. |
| Fast, temporary, cross-server state | `MemoryStoreService` | Sorted maps, queues, hash maps; TTL <= 45 days. |
| Matchmaking queues, live events, server lists | MemoryStore queue / sorted map | Not durable -- never the only copy of valuable data. |
| Broadcast to all servers | `MessagingService` | <= 1 kB per message, best effort, no delivery guarantee. |
| Live-ops values without publishing | Experience configs (`ConfigService`) | Configured in Creator Hub. |

## Player data: use session locking

Two servers must never own the same player's data at once (teleports, fast rejoins), or items duplicate and progress is lost. **ProfileStore** (loleris) implements session locking, auto-save, `AddUserId`, `Reconcile`, and `BindToClose` flushing. Mutate `profile.Data` directly on the server rather than calling `SetAsync` per change.

Boilerplate `DataService` and schema migration helper: [references/profilestore-patterns.md](references/profilestore-patterns.md).

## Raw DataStoreService rules (when not using a wrapper)

- **Buffer in memory**: load on join, mutate in memory, save periodically (2-5 min with jitter), on leave, at checkpoints (purchases), and in `game:BindToClose`.
- **`UpdateAsync` over `SetAsync`** when writes depend on prior state or multiple servers write the key. Transform must be pure and fast (no yields); return `nil` to cancel.
- **Retry transient errors** with exponential backoff + jitter in key order (never let an old retry overwrite newer data). Treat a failed write as "outcome unknown".
- Store only plain tables, numbers, strings, booleans, and `buffer`s (serialize `Vector3`/`CFrame`, validate UTF-8; never `Instance`/functions/sparse tables).
- Keys and store names <= 50 chars; value <= 4,194,304 chars after JSON encoding. Use stable keys (`User_{UserId}`), never display names.
- Enable **File -> Experience Settings -> Security -> Enable Studio Access to API Services** and use a test universe/store name in Studio.

Complete raw implementation: [references/raw-datastore.md](references/raw-datastore.md).

## Budgets and limits (2026)

| Limit | Value |
| --- | --- |
| Experience-wide standard reads / writes | `300 + 40 x CCU` / `300 + 20 x CCU` per min (shared with Open Cloud) |
| Default per-server reads / writes | `60 + 40 x players` per min each (configurable) |
| Ordered writes per server | `30 + 5 x players` per min |
| Per-key throughput | 25 MB/min read, 4 MB/min write |
| Storage (latest versions, compressed) | `500 MB + 1 MB x lifetime users` |
| Queue per request type | 30 pending requests, then errors 301-306 |

- `UpdateAsync` consumes both read and write budget. Check `DataStoreService:GetRequestBudgetForRequestType(...)` before bulk work; tune once at startup with `SetRateLimitForRequestType`.
- Don't pre-compress; Roblox compresses automatically. Use versions (`ListVersionsAsync`, `GetVersionAtTimeAsync`) instead of backup keys.

## Schema versioning and migrations

Store a `version` field. On load, run ordered migration functions up to `CURRENT_VERSION`, then reconcile defaults. Never delete fields in the same release that stops writing them, and never reuse field names with different meanings. Code: [references/profilestore-patterns.md](references/profilestore-patterns.md).

## Leaderboards (OrderedDataStore)

- Values must be integers; write on a schedule or meaningful change, not every increment.
- Read top N with `GetSortedAsync(false, 100)` on **one** server loop (e.g. every 60 s), cache, and replicate.
- Include the period in the store name (`Wins_2026W39`) for seasonal boards, or use a MemoryStore sorted map.
- **Roblox-native leaderboards**: register the `OrderedDataStore` in Creator Hub and toggle "Active leaderboard" for built-in Global and Friends tabs (one active board per game; initialize scores on join).

## MemoryStore essentials

- Quotas (experience-wide): `64 KB + 1.2 KB x users` memory; `1000 + 120 x CCU` request units/min.
- `MemoryStoreSortedMap` (ranked data, server browsers), `MemoryStoreQueue` (matchmaking/work queues with invisibility timeout), `MemoryStoreHashMap` (high-volume KV).
- Always set expirations, retry throttling with `pcall`, keep items small, and keep `UpdateAsync` transforms pure (they retry internally on conflict).

## MessagingService essentials

- Message <= 1 kB. Per server: `600 + 240 x players` sends/min; `20 + 8 x players` subscriptions.
- **Best effort**, unordered: use for cache-refresh notifications and announcements, never as source of truth. Wrap in `pcall`.

More code (queue matchmaking, announcements, RTBF): [references/memory-and-messaging.md](references/memory-and-messaging.md).

## Right to be forgotten

Use static key patterns (`PlayerData/User_{userId}`) so automated RTBF in Creator Dashboard can erase player data. Link keys to user IDs via `SetAsync(key, value, { userId })`, the second return value of an `UpdateAsync` transform, or ProfileStore's `AddUserId`.

## Related skills

`roblox-security` (duplication and trade exploits), `roblox-architecture`, `roblox-code-review`.
