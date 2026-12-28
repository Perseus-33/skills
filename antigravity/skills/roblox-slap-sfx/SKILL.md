---
name: roblox-slap-sfx
description: >-
  Designs and debugs Roblox Slap combat sound banks, transient layers, mix and
  cancel-safe playback when a task targets AudioSync, Kit.SFX or scene voices.
  Excludes new ID discovery and duration proof (roblox-sfx), general audio APIs
  (roblox-audio), shot direction (roblox-slap-cutscene), visual effects, arena
  wiring, pose authoring and reference breakdowns.
---

# Mix a Roblox Slap move

Read the audio policy in `AGENTS.md`. Under `animations/vfx/`, trace the move from `PlaytestArenaUI.client.luau` to its actual caller before changing a bank.

1. Use [the bank and mix guide](references/bank.md) for asset selection, layering and load checks. Standard turns, specials, finishers and victories use crisp combat SFX only. No bomb or explosion sounds. Only top-tier signature finishers such as `SwordFinisher_Iaido` qualify for music or ambient beds.
2. Use [playback and teardown](references/playback.md) to choose one trigger per voice. Map anticipation, contact, resonance and delayed punctuation onto existing beats. Keep hooks synchronous.
3. Audition cold and repeat plays. Interrupt mid-hit and during the tail, kill either actor and replay. Check for late starts, doubled contact, sound leaks and changed master volume.

## Scope

Leave visual implementation to `roblox-slap-vfx`, FK keys to `r15-lune-poser` and frame analysis to `anime-ref-director`. Use `roblox-cutscene` for R6 timelines and `roblox-animation` for Blender or Colab animation.
For game edits follow [roblox-slap-playtest](../roblox-slap-playtest/SKILL.md) for delivery and Studio checks. Keep audio reviews read-only.
