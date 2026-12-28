---
name: roblox-slap-cutscene
description: >-
  Designs, implements and reviews Roblox Slap fixed-mark R15 duel turns,
  finishers and victories when a request involves CutscenePlayer shots,
  scene retiming, choreography or held endings. Excludes standalone sound
  design, effect implementation, arena wiring and delivery, as well as
  roblox-cutscene (R6 timelines), roblox-animation (Blender or Colab A100),
  roblox-sharp-vfx (general VFX) and roblox-sfx (audio sourcing).
---

# Direct an R15 duel

Start from `AGENTS.md`, `animations/vfx/CutscenePlayer.luau`, the nearest module under `animations/vfx/cutscenes/` and its caller in `PlaytestArenaUI.client.luau`. Every move runs as an in-engine cutscene. Use roblox-cutscene for storyboard and staging principles and roblox-sharp-vfx for visual craft. Keep the R15 player in charge.

| Tier | Duration | Shots | Exit |
|---|---|---|---|
| 1 normal turn | 1.1–1.8 s | 2–3 | Windup, hit-stop and crisp contact, immediately recover to stance |
| 2 special turn | 2.2–4.0 s | 3–4 | Mood accent, signature arc, hit-stop, screen slash and speed lines, recover to stance |
| 3 finisher or victory | 5.5–8.5 s | 5–7 | Dramatic lighting and choreography, hold the heroic frame for 1.5–2.2 s through END_TIME |

Tier 3 covers `SwordFinisher_*`, `TitanPunchFinisher_*`, `SlapFinisher_*`, `ScytheFinisher_*`, `EnergyBeamFinisher` and `Victory_*`.

1. Storyboard mark positions, eyelines, silhouette, action, camera, light, VFX and sound on one clock. Use [shot and timing patterns](references/shots.md). For new visual references use anime-ref-director and attach clean frames with `-i` to every Codex Astra visual prompt. See [research and access notes](references/research.md) for evidence and limits.
2. Map clip markers to scene seconds, then build a `--!strict` definition using the [player contract](references/player.md). Hand new FK keys to r15-lune-poser. Tiers 1–2 have no victory hold. For every finisher and Victory_* keep the winner out of DuelIdle until teardown. Add only breath and signature gaze in PreSimulation via postPose. Begin the Daylight fade only in the final 0.5–0.7 s.
3. Set shared beats with the [effect and audio recipes](references/craft.md). Use [roblox-slap-vfx](../roblox-slap-vfx/SKILL.md) for visual implementation and [roblox-slap-sfx](../roblox-slap-sfx/SKILL.md) for the mix.
4. Run [scene checks](references/verification.md) and use [roblox-slap-playtest](../roblox-slap-playtest/SKILL.md) for arena wiring and delivery after game edits. Respect read-only review scope.
