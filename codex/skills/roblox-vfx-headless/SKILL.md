---
name: roblox-vfx-headless
description: Build pro-grade Roblox VFX headlessly (anime moves, slashes, beams, impacts, auras, ultimates, summons) with references-first gating, approved storyboards, a deterministic browser simulator of Roblox VFX instances, 2,000+ procedural textures, Blender 4.3 Cycles CUDA meshes/flipbooks on Colab A100, Studio kit export, hit reactions, and an optional harvester for owned free packs or offline .rbxl/.rbxm files emitting VFXKit Luau modules (no harvested effects ship). Trigger for headless VFX authoring, browser-sim frame-by-frame review, VFX flipbook baking, Studio kit export, or harvesting owned VFX packs. Do NOT use for lightweight Studio-only ParticleEmitter/Beam/Trail runtime budgets (roblox-vfx), Studio anim-marker sync (roblox-vfx-animation), or interactive Blender MCP FX (vfx-fx).
---

# Roblox VFX (Headless)

> **First time on this machine?** Read `LOCAL.md` in this folder. If missing, copy [LOCAL.template.md](LOCAL.template.md) to `LOCAL.md` and fill in local paths (`ROBLOX_VFX_LIB`, Blender path, Lune folder, research folder, Open Cloud env var name). Never commit or share `LOCAL.md`.

Two routes live in this skill:

1. **Author (primary, shippable):** Gather reference stills, approve a storyboard for original moves, generate original textures/meshes (Colab A100 for Blender Cycles CUDA bakes), build parametric effect definitions in `sim/`, inspect frame by frame, then export a Studio kit via `sim/studio_kit.js`.
2. **Harvest (prototypes & reference study):** Read emitters out of owned free packs or offline `.rbxl`/`.rbxm` files into a private library outside this skill folder, classify/search, and emit a `VFXKit` Luau module. **No harvested effects ship.**

## Non-Negotiable Rules

1. **RULE ZERO — make the real thing:** Creatures, weapons, books, craters, and debris are real Blender meshes with custom textures—never generic beams, blobs, or flat decals as stand-ins.
2. **References first:** Every move starts from real still references passing `scripts/ref_board.py`. Original moves also require an approved storyboard before building.
3. **Colab A100 ONLY for GPU renders:** Run all Blender 4.3 Cycles CUDA renders, volume flipbooks, and heavy bakes on Google Colab **A100** (`colab --no-public-api ... --gpu A100`). If A100 capacity is unavailable, stop and ask the owner before falling back to any other tier.
4. **No harvested effects shipped:** Keep harvested libraries strictly outside this skill folder and check licences (`references/os_pack_study.md` section 10). Reference-matched anime recreations are private studies unless rebuilt from original assets.
5. **Accepted looks stay:** Never restyle an approved effect unprompted; keep passes revertible with backups on disk.

## First-Run Asset Build (Once per Machine)

Generates ~250 MB of original PNGs and OBJs (requires `numpy`, `scipy`, `pillow`; optional: `playwright`, `zstandard`, `opencv-python`, Lune):

```bash
cd sim/tex && python make_textures.py && python make_magic_tex.py && python make_painted.py
cd lib && python build_library.py        # 2,000+ textures; run from FILE, not stdin
cd ../../mesh
blender -b -P make_meshes.py             # use Blender path from LOCAL.md if off PATH
blender -b -P make_props.py
blender -b -P make_dragon.py
cd ../tex && python make_prop_tex.py     # skins for props (needs meshes/props.json)
```

Start the workbench with `python sim/serve.py` and open the printed URL to preview the three worked examples (`explosion_crimson`, `eclipse_rend`, `riptide_lance`).

## Pre-Recording Gate (All Checks Must Pass Before Capture)

| Check | Pass Criterion |
|---|---|
| `python sim/tools/sa_parent_check.py` | 0 `SurfaceAppearance` off a `MeshPart` |
| `lune run sim/tools/lune/build_check.luau <kits/*.luau>` | Every kit OK (run from folder with `aftman.toml`/`rokit.toml`) |
| `lune run sim/tools/lune/compile_check.luau <scripts>` | Every script OK |
| `node sim/tools/phys_audit.js [prefix]` | No gap, sink, hover, or `STILL DOWN` |
| `python sim/tools/seq_check.py sim/effects/<name>.json` | Every sequence starts at 0, ends at 1, monotonic |
| Sim snap (`sim/snap.js` or `sim/tools/headless_strip.py`) | Tiled sheet reviewed at all beat times |
| Quick warm ([warm_kit.luau](references/warm_kit.luau)) | Every MeshPart + `Emit(1)` per texture drawn 8 frames behind title card |
| World-dim kits (`{"do": "world"}`) | `ExposureCompensation` uses `(h.exposureBase or 0) + x` behind `h.dim`/`h.screen` |
| Studio take | 0 "being generated", 0 FX/caster collisions on target, get-up ≥ `-0.05`, worst frame ~40 ms |

> Technical checks never prove visual quality—always judge frames side-by-side with the reference still and storyboard.

## Core Entry Points

| Job | Script / Module |
|---|---|
| Reference gate & ref-vs-ours sheet | `scripts/ref_board.py` |
| Parametric worked examples | `sim/effects/build_explosion.py`, `build_eclipse_rend.py`, `build_riptide_lance.py` |
| R6 character FX & helpers | `sim/effects/fxlib.py`, `fxmore.py`, `fxprops.py`, `fxpolish.py`, `roblox_units.py` |
| Search 2,000+ generated textures | `python sim/tex/lib/find_tex.py slash glow` |
| Headless sim strip & metrics | `sim/tools/headless_strip.py`, `scripts/critic_gate.py` |
| Export Studio kit (`<e>.luau` + `<e>.assets.json`) | `node sim/studio_kit.js effects/<e>.json <out>` |
| OBJ → FBX (180° Y fix for Roblox) | `sim/mesh/obj_to_fbx.py`, `scripts/offline/obj2fbx.py` |
| Blender cel volume flipbooks | `sim/blender/volume_flipbook.py` (run with Cycles CUDA on Colab A100) |
| Offline `.rbxl`/`.rbxm` harvest & sim replay | `scripts/offline/harvest_files.py`, `scripts/offline/os_to_sim.py` |
| Studio harvest, classify, curate, emit | `scripts/recipe_server.py`, `payload.py`, `verify_vfx.py`, `classify_lib.py`, `find_vfx.py`, `curate.py`, `emit_luau.py` |

## Multiplayer Delivery Summary

- **Persistent character FX (auras, trails):** build on **Server** inside character (`references/CharacterVFX.server.lua`) so late joiners see it and cleanup tracks character lifecycle.
- **One-shot gameplay FX (hits, casts, explosions):** server fires `RemoteEvent:FireAllClients(moveName, cframeOrPart, seed)`; each client plays locally from its kit. Caster predicts locally and ignores matching echo ID.
- **Security:** remotes carry move names and positions only—never effect properties. Rate-limit client playback and always call `destroy()`.

## Reference Index (Progressive Disclosure)

Read the reference matching your task before editing or generating assets:

- [references/authoring-and-sim-loop.md](references/authoring-and-sim-loop.md): References-first `ref_board.py` gate, storyboard-first design, construction rules, browser sim QA, `fxpolish.py`, and `HitSystem.luau` ragdoll/get-up rules.
- [references/blender-cycles-a100-baking.md](references/blender-cycles-a100-baking.md): Colab **A100 ONLY** Blender 4.3 Cycles CUDA baking, `film_transparent=True`, straight-alpha RGB dilation & cell gutters, emissive `#000000` vs occluding matte capture, `LightInfluence=0` + `Brightness` 2–10, mesh UV/orientation rules.
- [references/harvester-and-vfxkit.md](references/harvester-and-vfxkit.md): Offline `.rbxl`/`.rbxm` and owned Creator Store pack harvesting, `verify_vfx.py`, classification, `curate.py`, `emit_luau.py` / `VFXKit`, compositions, recipe JSON schema, and harvester traps.
- [references/studio-traps-and-calibration.md](references/studio-traps-and-calibration.md): Measured Studio calibrations (`Size`, HDR `Brightness` curve, `"brightness": "studio"`), pro-pack metrics summary, silent Studio/sim traps, 200k Source cap, and `CALIBRATE` items.
- Existing design & runtime refs: [DESIGN.md](references/DESIGN.md), [BEATS.md](references/BEATS.md), [character_effects.md](references/character_effects.md), [os_pack_study.md](references/os_pack_study.md), [property-surface.md](references/property-surface.md), [HitSystem.luau](references/HitSystem.luau), [warm_kit.luau](references/warm_kit.luau), [VFXKit.lua](references/VFXKit.lua), [CharacterVFX.server.lua](references/CharacterVFX.server.lua), [corpus/CATEGORIES.md](references/corpus/CATEGORIES.md), [corpus/STATS.md](references/corpus/STATS.md).
