---
name: roblox-slap-vfx
description: >-
  Implements and tunes Roblox Slap procedural props, impact layers, hero
  images, weather and grading when a request targets in-engine duel visuals
  or scene.quality. Excludes general Battlegrounds styling and Blender/Colab
  VFX (roblox-sharp-vfx), emitter budgets (roblox-vfx), browser simulation
  and harvesting (roblox-vfx-headless), shots (roblox-slap-cutscene),
  sound, arena registration, pose authoring and reference extraction.
---

# Build effects for the duel arena

Read `AGENTS.md` and the target scene in `animations/vfx/cutscenes/`. Use the existing event times, actor marks and camera. Keep Luau `--!strict`.

1. For steel, thin props, glints and contact read [weapon and impact recipes](references/impact.md). Keep a clear silhouette and a single decisive contact. No block weapons or placeholder dots.
2. For sky art, presets, hit-stop weather or performance read [lighting and quality](references/lighting.md). Cache hero textures, scale secondary detail by `scene.quality` and leave zero baked BloomEffect.
3. Allocate in setup, update without yielding, parent local geometry to `scene.folder` and register external state and cleanup with `scene.defer`. Inspect first play, repeat play, death and R cancel at contact and during the hold.

## Scope

Use `anime-ref-director` for reference breakdowns and attach frames with `-i` to every Astra visual prompt. Leave FK keys to `r15-lune-poser`, Blender animation to `roblox-animation`, R6 timelines to `roblox-cutscene` and audio to `roblox-slap-sfx`.
Use [roblox-slap-playtest](../roblox-slap-playtest/SKILL.md) for routing, delivery after game edits and Studio QA. Keep visual audits read-only.
