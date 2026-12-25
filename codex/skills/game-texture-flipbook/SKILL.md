---
name: game-texture-flipbook
description: Generates and packages production 2D game textures, RGBA sprites, seamless PBR maps, procedural VFX masks, and animated flipbooks using headless Colab A100 (`FLUX.1`, `SDXL`, `ComfyUI-layerdiffuse`, `StableMaterials`, `CHORD`, `DeepBump`, `Wan 2.1`, Blender Cycles) and local `NumPy`/`Pillow`/`pycairo`. Covers PBR delighting, OpenGL `+Y` normal checks, `50%` wrap seam tests, `BiRefNet-V2`/`RMBG-2.0` and dual-pass difference matting, RGB edge dilation, and `4x4`/`8x8` RGBA packing for Roblox. Use when creating textures, decals, icons, sprites, PBR materials, SurfaceAppearance maps, VFX masks, or flipbooks. Do NOT use for 3D mesh generation/retopo (`game-3d-modeling`), Studio particle emitter wiring (`roblox-vfx`), or full browser-sim VFX kits (`roblox-vfx-headless`).
---

# Game Texture, Sprite & Flipbook Pipeline

Headless workflow for shipping clean, artifact-free 2D game textures, PBR materials, transparent sprites, procedural VFX masks, and animated flipbooks targeting Roblox (`SurfaceAppearance`, `ParticleEmitter`, `Decal`, `ImageLabel`).

## Hard Rules

1. **Colab A100 ONLY** for all diffusion, video, SVBRDF delighting, matting-model inference, and Blender Cycles renders: always pass `--gpu A100` with `colab --no-public-api`. Never fall back to weaker GPU tiers or heavy local GPU inference. If A100 capacity fails, stop and report to the user.
2. **Always tear down your exact named runtime** (`colab --no-public-api stop -s "$SESS"`), even on failure, and verify zero active assignments and before/after compute units.
3. **Never prompt image diffusion directly for an `N×N` flipbook grid.** Grids hallucinate inconsistent silhouettes, drifting centroids, and torn edges. Generate temporally (`Wan 2.1` I2V loop, Blender Cycles A100, or deterministic `NumPy`/`Pillow`/`pycairo` math), then pack.
4. **Always deliver straight-alpha RGBA with RGB edge dilation** (bleeding foreground RGB into zero-alpha pixels) so mipmaps never create black halos in Roblox.
5. **Respect power-of-two (POT) dimensions** (`512×512`, `1024×1024`) and mandatory QA gates before handing assets to Studio or asset pipelines.

## Workflow Decision Matrix

| Deliverable | Primary Method | Compute | Reference |
| --- | --- | --- | --- |
| Seamless PBR set (Albedo, Normal, Roughness, Metalness) | `FLUX.1-dev`/`FLUX.1-schnell` circular-pad, `StableMaterials`, `MatFuse`, `CHORD`, `DeepBump` | Colab A100 | [seamless-pbr-and-delighting.md](references/seamless-pbr-and-delighting.md) |
| Transparent UI icons, decals, opaque sprites | `ComfyUI-layerdiffuse` latent RGBA, or `BiRefNet-V2` / `RMBG-2.0` cutout | Colab A100 | [alpha-matting-and-flipbooks.md](references/alpha-matting-and-flipbooks.md) |
| Translucent VFX sprites (smoke, fire, wispy magic) | Dual-Pass Difference Matting (`#000000` + `#FFFFFF`) or luminance-alpha for emissive FX | Colab A100 / Local | [alpha-matting-and-flipbooks.md](references/alpha-matting-and-flipbooks.md) |
| Animated `4×4` / `8×8` flipbook sheets | `Wan 2.1` I2V (`start == end` loop), Blender Cycles A100, or math-driven frames → pack | Colab A100 / Local | [alpha-matting-and-flipbooks.md](references/alpha-matting-and-flipbooks.md) |
| Crisp slashes, shock rings, streaks, noise masks | Deterministic `NumPy` / `Pillow` / `pycairo` generation (zero GPU cost) | Local CPU | [procedural-vfx-masks.md](references/procedural-vfx-masks.md) |

## Standard Colab A100 Job Lifecycle

Run preflight first (0 units), execute bounded A100 work, retrieve and checksum outputs, then stop the session:

```bash
colab --no-public-api usage
colab --no-public-api sessions

SESS="gtf-$(date -u +%H%M%S)"
colab --no-public-api new -s "$SESS" --gpu A100
colab --no-public-api exec -s "$SESS" -- "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
colab --no-public-api upload -s "$SESS" ./job_bundle/ /content/"$SESS"/
colab --no-public-api exec -s "$SESS" -- "cd /content/$SESS && python3 -u run_job.py"
colab --no-public-api download -s "$SESS" /content/"$SESS"/out.zip ./out.zip
sha256sum ./out.zip

colab --no-public-api stop -s "$SESS"
colab --no-public-api sessions
colab --no-public-api usage
```

For single-file scripts that need guaranteed auto-teardown:

```bash
colab --no-public-api run --gpu A100 run_job.py
```

Stage only minimal scripts and inputs; never upload credentials, `.env`, or the whole repo.

## End-to-End Execution Checklist

1. **Choose the right lane** using the Decision Matrix above (do not spend A100 units on simple radial/slash masks that `NumPy`/`pycairo` synthesize faster and cleaner).
2. **Generate at native resolution** (`1024×1024` for hero PBR/sprites; per-frame `256×256` or `128×128` for `4×4`/`8×8` atlas cells inside a `1024×1024` sheet).
3. **Run matte & cleanup** for any RGBA asset:
   - Emissive-only FX (`LightEmission = 1`): `#000000` background → luminance-alpha or additive black-ground RGB.
   - Occluding smoke / dust / stylized ink: `ComfyUI-layerdiffuse`, `BiRefNet-V2` / `RMBG-2.0`, or Dual-Pass Difference Matting.
   - Run straight-alpha RGB edge dilation before saving/packing.
4. **Run mandatory QA gates** before marking complete:
   - **Dimensions & Format:** PNG, exact POT (`512×512` or `1024×1024`), `RGBA` for sprites/flipbooks, `RGB` (or `L` for grayscale) where alpha is unused.
   - **Seam Test (tileable PBR):** `np.roll` by `(H//2, W//2)` — inspect cross-center seam delta & visual strip.
   - **Normal Map Convention:** Verify OpenGL `+Y` tangent-space green channel (top-lit slopes have `G > 128`, flat plane ≈ `(128, 128, 255)`).
   - **Flipbook Packing:** Centroid-aligned frames, 2–4 px transparent cell gutters, zero edge clipping, `Grid4x4` (16 frames) or `Grid8x8` (64 frames) in row-major order.
   - **Alpha Halo Check:** Composite over mid-gray `#808080` and bright `#EAEAEA` backgrounds to confirm zero dark fringe.
5. **Deliver & hand off:** Output verified PNGs + brief QA summary (resolution, mode, seam score, normal convention, sheet grid, and A100 compute units before → after).

## Reference Map

- [references/seamless-pbr-and-delighting.md](references/seamless-pbr-and-delighting.md) — `FLUX.1-dev`/`FLUX.1-schnell` circular padding, `StableMaterials`, `MatFuse`, `CHORD` SVBRDF delighting, `DeepBump`, seam & OpenGL `+Y` QA, Roblox `SurfaceAppearance` packing.
- [references/alpha-matting-and-flipbooks.md](references/alpha-matting-and-flipbooks.md) — `ComfyUI-layerdiffuse`, `BiRefNet-V2`/`RMBG-2.0`, Dual-Pass Difference Matting formula & code, emissive vs occluding smoke rules, `Wan 2.1` I2V / Blender Cycles temporal frames, centroid registration, RGB edge dilation, `Grid4x4`/`Grid8x8` packer.
- [references/procedural-vfx-masks.md](references/procedural-vfx-masks.md) — Zero-GPU `NumPy`/`Pillow`/`pycairo` recipes for soft glows, stylized slash arcs, shock rings, seamless fBM noise, and quick alpha-halo inspection contact sheets.

## Boundaries

- **3D meshes, UVs, sculpting, retopology:** use `game-3d-modeling`.
- **Roblox Studio `ParticleEmitter`/`Beam`/`Trail` wiring & tuning:** use `roblox-vfx`.
- **Full browser-simulated VFX kits & multi-layer anime moves:** use `roblox-vfx-headless`.
