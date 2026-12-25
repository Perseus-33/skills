# Blender 4.3 Cycles CUDA Baking on Colab A100

## 1. Strict GPU Policy: Colab A100 ONLY

All Blender 4.3.2 Cycles CUDA renders, volumetric flipbooks, Geometry Nodes FX bakes, and heavy mesh/texture generation run on included Google AI Pro Colab **A100** units (`colab --no-public-api ... --gpu A100`).

- **Never select or silently fall back to weaker GPU tiers.** If A100 capacity is unavailable, stop and ask the owner before running elsewhere.
- **Always pass `--no-public-api`**, never upload secrets/credentials or the entire repo, and **always stop your exact named runtime** even on error or timeout.

```bash
# 1. Preflight (0 units)
colab --no-public-api usage
colab --no-public-api sessions

# 2. Allocate A100, upload minimal bundle, verify CUDA, run job
SESS="vfx-bake-$(date -u +%H%M%S)"
colab --no-public-api new -s "$SESS" --gpu A100
colab --no-public-api upload -s "$SESS" ./job_bundle/ /content/"$SESS"/
colab --no-public-api exec -s "$SESS" -- "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
colab --no-public-api exec -s "$SESS" -- "cd /content/$SESS && blender -b -P bake_job.py -- --out out/"

# 3. Download + verify SHA-256 BEFORE stopping
colab --no-public-api download -s "$SESS" /content/"$SESS"/result.zip ./result.zip
sha256sum ./result.zip

# 4. Mandatory teardown & usage report
colab --no-public-api stop -s "$SESS"
colab --no-public-api sessions
colab --no-public-api usage
```

For self-contained single-file jobs, `colab --no-public-api run --gpu A100 script.py` automatically tears down the VM on completion or error.

### Mandatory Cycles CUDA Verification Snippet

Include this inside every remote Blender render script (note: `sim/blender/volume_flipbook.py` defaults to `CPU` for local preview—override it with this block on Colab A100):

```python
import bpy

scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
cuda_devices = [d for d in prefs.devices if d.type == "CUDA"]
assert cuda_devices, "No CUDA GPU found in Blender Cycles!"
for d in prefs.devices:
    d.use = (d.type == "CUDA")
scene.cycles.device = "GPU"
scene.render.film_transparent = True
scene.view_settings.view_transform = "Standard"
print("Cycles CUDA devices:", [d.name for d in cuda_devices])
```

## 2. Procedural Flipbook & Volume Baking (`sim/blender/volume_flipbook.py`)

Bake stylized cel fireballs, smoke billows, and dust puffs with stepped (constant-ramp) procedural density/color shaders—no heavy fluid simulation required:

```bash
blender -b -P sim/blender/volume_flipbook.py -- \
  --preset fireball --frames 16 --size 256 --samples 24 --out explo_fireball_4x4.png
```

- **Presets:** `fireball` (hot cream/yellow/orange/red cooling to dark smoke, `emit=8.0`), `smoke` (lit 3-tone dark billow), `dust` (lit pale ground puff).
- **Render settings:** `film_transparent = True`, `view_transform = "Standard"`, `cycles.volume_step_rate = 0.5`, `volume_max_steps = 512`.
- **Coverage template:** frame 0 small, peak at `t = 0.13–0.33`, erode from `~0.4`, empty/gone by `~0.85`.
- **Layout:** square grids only (`Grid2x2`, `Grid4x4`, `Grid8x8`), frames ordered left-to-right, top-to-bottom. For hero anime close-ups, export **one texture per frame** (256–1024 px, drawn at 2× and downsampled) because 2×2 sheets of 512 px cells blur when scaled up.
- **No moderation-risk swirls:** never draw 3 or 4 curled/hooked arms around a center (pinwheel/triskelion) in any sigil, rune, or swirl; use one spiral, concentric rings, or straight wedges.

## 3. Straight-Alpha Cleanup, Edge Dilation & Cell Gutters

Premultiplied renders saved directly into RGBA PNGs leave **black halos** around sprites and flipbook edges when Roblox performs bilinear filtering or mipmapping.

1. **Un-premultiply / Straight RGB:** Ensure saved PNG pixels store straight (non-premultiplied) RGB where `alpha > 0`.
2. **RGB Edge Dilation (bleed fill):** For every transparent pixel (`alpha == 0`), propagate the nearest opaque/semi-transparent pixel's RGB outward by **4–8 px** while keeping `alpha = 0`. A simple distance-transform or iterative morphological dilation (`scipy.ndimage.distance_transform_edt`) eliminates dark seams completely:
   ```python
   import numpy as np
   from scipy.ndimage import distance_transform_edt

   def dilate_rgb(rgba: np.ndarray, pad_px: int = 8) -> np.ndarray:
       # rgba: uint8 HxWx4, straight alpha
       rgb = rgba[..., :3].copy()
       alpha = rgba[..., 3]
       opaque = alpha > 0
       if not np.any(opaque) or np.all(opaque):
           return rgba
       dist, idx = distance_transform_edt(~opaque, return_indices=True)
       fill = (~opaque) & (dist <= pad_px)
       for c in range(3):
           rgb[..., c][fill] = rgb[..., c][idx[0][fill], idx[1][fill]]
       out = rgba.copy()
       out[..., :3] = rgb
       return out
   ```
3. **2–4 px Cell Gutters (+ 4–11% Frame Padding):** Inside any flipbook sheet, reserve a **2–4 px fully transparent gutter** around every cell edge (and keep drawn ink within 4–11% padding of the cell frame). This prevents neighboring frames from bleeding in at grazing angles or lower mip levels.

## 4. Emissive vs Occluding Capture Strategies

Choose capture backdrop by how the layer composites in Roblox:

| Layer Type | Capture Backdrop | Alpha & Compositing |
|---|---|---|
| **Emissive / additive** (fire cores, lightning, flares, laser glints, soft halos) | Pure **`#000000`** (black) or `film_transparent=True` with pure emission pass | Straight RGB stays bright; pair with `LightEmission = 1` (or separate flat cel body `LightEmission = 0` + additive glow behind it). Avoid white-wash stacking. |
| **Occluding / dark / cel** (smoke billows, ink slashes, dust walls, burn marks, black backing strokes) | `film_transparent=True`, or chroma / **difference-matting** against two contrasting flat plates (e.g., white vs black/green) | Preserves true opaque edges and dark values without black halos or additive washout. Use `LightEmission = 0` (or negative `LightEmission` down to `-1` for flame edges/halftone shade). |

> **Dark aura rule:** never stack an additive glow over black flames (turns into candy floss). Use `LightEmission = 0` on dark envelopes, or place a dark copy behind bright strokes (same texture, `LightEmission = 0`, 1.0–1.25× size).

## 5. Roblox Particle Calibration for Baked Sheets

Calibrated against Studio's HDR tone-mapped particle pipeline (full formula in [studio-traps-and-calibration.md](studio-traps-and-calibration.md)):

- **`LightInfluence = 0`** on stylized/glowing sheets so scene lighting does not drag them toward grey (used on 94% of pro-pack layers). Give night smoke slightly more emissive/brightness if `LightInfluence > 0`.
- **`Brightness` 2–10** as your core working range (never assume `1` = full brightness—in Studio HDR, `1` is dim, `5` is mid, **`10` is full saturated colour**).
  - Flat cel body / baked opaque sheets: `LightEmission = 0`, `Brightness = 8–10` (up to `16` for crisp hero strokes).
  - Additive accent / line sheets: `LightEmission = 1`, `Brightness = 3–6`.
  - Soft glows: `LightEmission = 1`, `Brightness = 2–3`.
- **Snap flipbooks** in anime style (no cross-fade) and keep `FlipbookMode = OneShot` for bursts; step on 2s where appropriate.
- **No solid-core texture on huge planes** (renders as a hard disc); use `glow_falloff`.

## 6. Mesh + Shader Assets (Slash Arcs, Craters, Debris, Creatures)

Generate hero 3D silhouettes in Blender (`sim/mesh/make_meshes.py`, `make_props.py`, `make_dragon.py`, textures via `sim/tex/make_prop_tex.py`, placement via `sim/effects/fxprops.py`):

- **Slash arcs & swept ribbons:** thin textured crescent bands vanish—use real crescent meshes (`crescent_wall`, `wave_blade`) or one swept ribbon OBJ per drawn frame along the real blade path.
- **Craters & debris:** real crater rim meshes (`crater()`, `debris()`) colored to arena stone, never bare decals. Faceted, irregular solid shards (ice/rock/crystal) that crack then fly via `toss` physics and melt/shrink staggered.
- **UV layout:** U along motion (tiling), V across, filling `0..1`. Roblox has **no mesh UV scroll**—animate with `Size`, `CFrame`, `Transparency`, or `SurfaceAppearance.Color` tweens.
- **Shared-space multi-part meshes:** Roblox scales a mesh's bounding box by `Size`, so align sub-parts (jaw, legs, wings) via `place(origin, centre * K)` and `box_of(mesh, K)`.
- **OBJ → FBX 180° Y fix:** Open Cloud rejects `.obj`, and naive Blender export flips `-Z` forward onto Roblox `+Z` (creatures fly backwards). **Always convert with `sim/mesh/obj_to_fbx.py` or `scripts/offline/obj2fbx.py`**, and verify with an asymmetric test mesh (red at `-Z`, blue at `+Z`).
- **SurfaceAppearance rules:** must be parented to a `MeshPart` (never a plain `Part`); emissive maps saturate without blooming—white-hot comes from `Neon` or `LightEmission` particles. Plain `Neon` shows sharper silhouette than `Neon` + soft-glow `SurfaceAppearance`.
- **Upload & preload:** upload textures as Image and FBX meshes as Model (Open Cloud key env var named in `LOCAL.md`); resolve each Model ID to its inner `MeshId` via `InsertService:LoadAsset`. Preload `SurfaceAppearance` map IDs directly; never pass bare `MeshId` strings to `PreloadAsync` (pass the `MeshPart`). Hide mesh parts at `t = 0` under the floor if first-frame texture pop-in occurs.
