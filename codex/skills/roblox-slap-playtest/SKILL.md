---
name: roblox-slap-playtest
description: >-
  Wires Roblox Slap moves into the playtest arena, verifies the Lune RBXL,
  delivers it to the configured Windows host and checks Studio playback,
  leaks and cancellation. Excludes connection setup (remote-windows-studio),
  Jest or TestEZ (roblox-testing), shot authoring (roblox-slap-cutscene),
  pose creation, reference analysis, sound design and effect implementation.
---

# Verify the Roblox Slap arena

Work from the repository root and read `AGENTS.md`. Separate a read-only audit from a game edit or delivery.

1. For a missing move, wrong reaction or missing impact use [registration and dispatch](references/wiring.md). Trace the actual UI branch before adding bindings.
2. To inspect an existing place use the [read-only Lune check](scripts/check_arena.luau) in this trusted checkout.

```sh
lune run skills/roblox-slap-playtest/scripts/check_arena.luau
```

3. For authorized game edits follow [build, Windows delivery and Studio QA](references/delivery.md) after each edit. Never build or push during a read-only review. Report build, transfer and observed playback separately.

## Scope

Route asset and scene work to `r15-lune-poser` for FK, `anime-ref-director` for references, `roblox-slap-vfx` for visuals and `roblox-slap-sfx` for sound. R6 timelines and Blender animation belong to `roblox-cutscene` and `roblox-animation`.
