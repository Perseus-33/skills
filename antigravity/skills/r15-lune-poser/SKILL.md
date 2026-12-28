---
name: r15-lune-poser
description: >-
  Authors and verifies Blender-free Roblox Slap R15 FK poses, hit reactions and
  victory clips when a request needs a beat table, ground solve, JSON spec or
  Lune RBXM roundtrip. Excludes roblox-animation (Blender or Colab A100),
  roblox-cutscene (R6), roblox-sharp-vfx (general VFX) and roblox-sfx (audio sourcing).
---

# R15 duel posing

Work from the Roblox Slap root. Read `AGENTS.md` and compare the target spec and its scene keys before moving a marker. Keep shot design and playback in `roblox-slap-cutscene`.

1. Choose the nearest exporter in `animations/scripts/`. Use `export_hit_reactions.py` for recovery or airborne frames and `export_victory_sword_plant.py` for a held pose. Import the builders for inspection. Running either main writes existing files.
2. Block the contact, silhouette and exit around the exact f00 idle seam with the [beat and axis guide](references/beats.md). Specify measurable world-space goals before tweaking angles.
3. Follow the [solver and export procedure](references/solve.md). Assert anatomy before serialization. Keep spec, model, markers and scene timing in sync.
4. For a dense duel clip, run the [read-only verifier](scripts/check_clip.py) against the saved pair. Check the actual pose in Studio from the scene camera. Confirm no skating, hand drift, inverted gaze or idle bounce at the end of victory.

```sh
python3 skills/r15-lune-poser/scripts/check_clip.py Victory_SwordPlant
```

The verifier needs Python 3, Lune and this trusted checkout. It uses the repository converter and exporter geometry. It assumes linear full-body 30 Hz, non-looping Action and a grounded seam. Crit's flight is built in. Supply other airborne targets with e.g. `--air '{"6":0.15,"7":0.23,"8":0.10}'`. For a diagnosis keep it read-only.

For authorized game edits, run `lune run animations/scripts/build_playtest_rbxl.luau` after each edit. Check 61 clips, 27 impact atlases, 28 VFX modules, 14:00 daylight and zero baked BloomEffect. Then run `scp roblox-slap-playtest.rbxl windows:C:/Users/studio/Desktop/roblox-slap-playtest.rbxl`. Keep Studio Edit Quality Level at Level02–Level04 on GTX 1650. Respect narrower task limits on writes and delivery.
