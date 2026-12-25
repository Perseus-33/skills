---
name: roblox-vfx
description: "Build and optimize Roblox 3D visual effects. Use for ParticleEmitter, flipbooks, Beam, Trail, Highlight, one-shot bursts, Animator marker-to-VFX sync, and mobile fill-rate budgets."
last_reviewed: 2026-12-25
---

# roblox-vfx

**Official sources:** https://create.roblox.com/docs/en-us/effects/particle-emitters, https://create.roblox.com/docs/reference/engine/classes/ParticleEmitter, https://create.roblox.com/docs/reference/engine/classes/Beam, https://create.roblox.com/docs/reference/engine/classes/Trail, https://create.roblox.com/docs/reference/engine/classes/Highlight

## Scope and boundaries

- **Use `roblox-vfx` (this skill)** for in-engine Roblox `ParticleEmitter`, `Beam`, `Trail`, `Highlight`, mobile fill-rate budgets, client emission, and Studio `Animator` marker-to-VFX synchronization.
- **Use `roblox-vfx-headless`** for full offline/browser-sim VFX kits, anime ultimates/summons, Cycles-baked meshes/flipbooks, and Studio kit harvesting/export.
- **Use `game-texture-flipbook`** for generating/packing 2D textures, sprites, seamless PBR maps, VFX masks, and `4x4`/`8x8` RGBA flipbook sheets.
- **Use `roblox-animation-audio-feedback`** for camera shake, hit-stop, squash/stretch, easing, and accessibility juice across gameplay moments.

## Choosing an effect primitive

- **`ParticleEmitter`** (parent to `Attachment` for point bursts or `BasePart` for surface/volume emission): sparks, smoke, hits, weather. For one-shot bursts, keep `Rate = 0` and call `emitter:Emit(count)`; clone templates and destroy after `Lifetime.Max` rather than mutating shared continuous emitters.
- **`Beam`:** ribbon connecting two `Attachment`s (lasers, tethers, spell arcs).
- **`Trail`:** ribbon swept behind a moving object between two `Attachment`s (sword swings, projectiles).
- **`Highlight`:** outline + interior fill (`DepthMode`: `AlwaysOnTop` vs `Occluded`). Client cap is **255 simultaneous `Highlight` instances**, and disabled `Highlight`s still count toward the cap, so destroy or pool unused highlights.

## Performance and client emission

- **Emit cosmetic VFX on the client:** broadcast gameplay events via `RemoteEvent` (or `UnreliableRemoteEvent` for ephemeral high-frequency hints) and spawn/emit locally so clients scale counts to graphics quality.
- **Drive timing from animation markers, not `task.wait`:** connect `AnimationTrack:GetMarkerReachedSignal` to spawn bursts, toggle trails, and release sustained auras cleanly on interrupt/cancel. See [anim-vfx-sync.md](references/anim-vfx-sync.md).
- **Overdraw is the main mobile bottleneck:** fewer, slightly larger particles beat huge counts of tiny overlapping quads; test at lowest graphics quality (the engine throttles particle counts and can degrade flipbooks on low-end devices).
- **Flipbooks:** require square textures with `FlipbookLayout` (`Grid2x2`, `Grid4x4`, `Grid8x8`); verify `ZOffset`, `LightEmission` (additive glow), and `LightInfluence` against scene lighting.
- **Cleanup:** set `Enabled = false` and call `:Clear()` before reparenting or destroying continuous emitters so orphaned particles do not linger; destroy one-shot clones after `Lifetime.Max`.

<!-- catalog:references:start -->
## Reference index

- [particle-emitter-properties.md](references/particle-emitter-properties.md): Tune particle appearance, motion, emission, or rendering cost.
- [shapes-flipbooks-and-advanced.md](references/shapes-flipbooks-and-advanced.md): Configure emitter shapes, animated textures, bursts, or distance culling.
- [anim-vfx-sync.md](references/anim-vfx-sync.md): Sync R6/R15 `Animator` markers to VFX handles, logical anchors, trails, hit-stop, camera punch, and cancel-safe cleanup.
<!-- catalog:references:end -->
