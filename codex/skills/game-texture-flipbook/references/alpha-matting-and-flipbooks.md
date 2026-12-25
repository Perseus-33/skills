# Alpha Matting, Sprites & Animated Flipbooks

All neural RGBA, matting, I2V, and Blender Cycles renders run headlessly on **Colab A100 only** (`colab --no-public-api ... --gpu A100`). Do not fall back to weaker GPU tiers.

## 1. Choosing the Alpha Extraction Method

| Subject Type | Recommended Method | Why |
| --- | --- | --- |
| Opaque stylized icons, props, decals, UI badges | `ComfyUI-layerdiffuse` (native latent RGBA) | Generates clean straight alpha natively during denoising — best edge fidelity for stylized glows, thin spikes, hair |
| Existing RGB render or photo of an opaque subject | `BiRefNet-V2` or `RMBG-2.0` | High-resolution foreground segmentation with crisp fine edges |
| Translucent VFX (smoke, steam, clouds, wispy spells, colored plasma) | **Dual-Pass Difference Matting** | Segmentation models fail on semi-transparent gas; difference against pure `#000000` and `#FFFFFF` recovers exact continuous alpha |
| Pure additive / emissive FX (`LightEmission = 1` in Roblox: fire, sparks, energy slashes, lens flares) | **`#000000` Luminance-Alpha** (or pure additive RGB) | Zero background tinting when blended additively; luminance directly encodes energy opacity |
| Occluding smoke / dust / ink / toon puffs | `ComfyUI-layerdiffuse`, chroma, or **Dual-Pass Difference Matting** | Preserves dark RGB values (charcoal/soot) that luminance-alpha would wrongly turn transparent |

## 2. Native Latent RGBA (`ComfyUI-layerdiffuse`)

Use `ComfyUI-layerdiffuse` headlessly via ComfyUI API on Colab A100:

1. Load SDXL or FLUX-compatible LayerDiffuse transparency LoRA/attention patch and `LayeredDiffusionDecodeRGBA` node.
2. Prompt the subject isolated on a clean neutral background (never ask for checkerboard patterns — that degrades alpha decoding).
3. Decode directly to 4-channel straight-alpha PNG (`RGBA`).
4. Still run **straight-alpha RGB edge dilation** (Section 6) before shipping to Roblox.

## 3. Foreground Cutout (`BiRefNet-V2` / `RMBG-2.0`)

Use when you already have an RGB sprite or Blender render without native alpha:

- **`BiRefNet-V2`**: preferred for sharp silhouettes, hard-surface props, foliage sprigs, and high-res (`1024×1024`) icons.
- **`RMBG-2.0`**: fast alternative with clean portrait/item edges.
- Post-process rule: inspect alpha histogram. For hard-edged icons, apply gentle feather clamp only if background haze (`alpha < 8`) remains; never hard-threshold wispy assets.

## 4. Dual-Pass Difference Matting (Translucent VFX)

When rendering or compositing semi-transparent VFX (e.g., Blender Cycles volumes, particle sims, or locked-seed two-background passes), capture the **exact same frame** against pure black (`C_B`, background = `0`) and pure white (`C_W`, background = `1`) in linear float `[0, 1]`:

$$\alpha = 1 - \text{mean}_{c}(C_W - C_B)$$

$$C = \frac{C_B}{\max(\alpha, \epsilon)}$$

- Set `ε` around `1e-3` to avoid division noise on empty pixels.
- Zero out RGB where `alpha <= 1e-3` **before** running RGB edge dilation so noisy pixels do not bleed outward.
- Clamp final `C` and `alpha` to `[0, 1]`.

```python
import numpy as np
from PIL import Image

def dual_pass_difference_matte(
    black_path: str,
    white_path: str,
    eps: float = 1e-3,
    alpha_floor: float = 0.005,
) -> np.ndarray:
    """Recover straight-alpha float32 RGBA (H, W, 4) in [0, 1] from #000 and #FFF passes."""
    cb = np.asarray(Image.open(black_path).convert("RGB"), dtype=np.float32) / 255.0
    cw = np.asarray(Image.open(white_path).convert("RGB"), dtype=np.float32) / 255.0

    diff = np.mean(cw - cb, axis=2)            # 1 on empty bg, 0 on opaque fg
    alpha = np.clip(1.0 - diff, 0.0, 1.0)
    alpha[alpha < alpha_floor] = 0.0

    rgb = cb / np.maximum(alpha[..., None], eps)
    rgb = np.clip(rgb, 0.0, 1.0)
    rgb[alpha == 0.0] = 0.0

    rgba = np.concatenate([rgb, alpha[..., None]], axis=2)
    return rgba
```

### Emissive `#000000` Luminance-Alpha (Additive FX Only)

For pure light VFX rendered on `#000000` (fireballs, lightning arcs, shock glows), recover clean un-darkened color using max-channel alpha (preserves vibrant saturation better than mean luminance):

```python
def luminance_alpha_emissive(black_path: str, floor: float = 0.01) -> np.ndarray:
    cb = np.asarray(Image.open(black_path).convert("RGB"), dtype=np.float32) / 255.0
    alpha = np.max(cb, axis=2)
    alpha[alpha < floor] = 0.0
    rgb = np.where(alpha[..., None] > 0.0, cb / np.maximum(alpha[..., None], 1e-3), 0.0)
    return np.concatenate([np.clip(rgb, 0.0, 1.0), np.clip(alpha, 0.0, 1.0)[..., None]], axis=2)
```

> Do **not** use luminance-alpha for smoke, soot, blood, or toon puffs — dark pigment becomes invisible. Use Dual-Pass Difference Matting, chroma, or `ComfyUI-layerdiffuse`.

## 5. Never Prompt Diffusion Directly for an `N×N` Grid

Prompting an image model for `"4x4 explosion sprite sheet"` produces inconsistent scale, drifting centroids, broken loop timing, and edge bleed between tiles.

Always generate a **true temporal sequence** from one of these three sources:

1. **`Wan 2.1` I2V (`start == end` seamless loop)** on Colab A100:
   - Author one clean hero keyframe first (pure `#000000` for emissive FX, or clean neutral matte ground for occluding FX).
   - Condition `Wan 2.1` First-Last-Frame / I2V with **identical start and end image** for looping fire/aura/smoke/portal cycles, or open start→fade-out for one-shot bursts.
   - Sample exactly 16 frames (`4×4`) or 64 frames (`8×8`) evenly across the cycle (skip duplicate final frame when looping!).
   - Matte every frame with `luminance_alpha_emissive` (emissive), `BiRefNet-V2`/`RMBG-2.0` (opaque), or chroma/difference (occluding).
2. **Blender Cycles on Colab A100** (preferred for physically crisp fire, shockwaves, debris, volumetric smoke):
   - Render transparent RGBA directly (`scene.render.film_transparent = True`, PNG RGBA, straight alpha) OR dual-pass `#000000` + `#FFFFFF` for complex refractive/additive shaders.
   - Lock orthographic camera, center emitter on world origin, and render exact frame count (`16` or `64`).
3. **Deterministic `NumPy` / `Pillow` / `pycairo` math** (local CPU, zero GPU cost):
   - Ideal for geometric slashes, shock rings, speedlines, stylized toon bursts, and seamless scrolling noise. See [procedural-vfx-masks.md](procedural-vfx-masks.md).

## 6. Straight-Alpha RGB Edge Dilation (Anti-Black-Halo Pass)

When Roblox generates mipmaps, transparent pixels `(0, 0, 0, 0)` average their black RGB into neighboring semi-transparent edges, creating ugly dark halos. Always dilate foreground RGB outward into zero-alpha pixels while **leaving the alpha channel untouched**:

```python
import numpy as np
from scipy.ndimage import distance_transform_edt

def dilate_rgb_straight_alpha(rgba_u8: np.ndarray, alpha_threshold: int = 4) -> np.ndarray:
    """Fill transparent RGB with nearest opaque/visible pixel RGB (zero black halos)."""
    out = rgba_u8.copy()
    mask = out[..., 3] > alpha_threshold
    if not np.any(mask) or np.all(mask):
        return out
    _, indices = distance_transform_edt(~mask, return_indices=True)
    out[..., :3] = out[indices[0], indices[1], :3]
    # Alpha stays strictly untouched
    return out
```

## 7. Centroid Registration & `Grid4x4` / `Grid8x8` Packing

Always center frames, enforce **2–4 px transparent cell gutters** (prevents bilinear/mipmap bleed across neighboring cells), dilate RGB **per frame** (so adjacent cells never bleed into each other), and pack into a `1024×1024` RGBA PNG.

```python
import numpy as np
from PIL import Image

def align_and_pack_flipbook(
    frames_rgba: list[np.ndarray],
    grid: int = 4,                  # 4 for Grid4x4 (16 frames), 8 for Grid8x8 (64 frames)
    atlas_size: int = 1024,         # Roblox standard POT
    gutter_px: int = 3,             # 2-4 px safety gutter per cell edge
    align_centroid: bool = True,    # False only for directional bursts that intentionally travel
) -> Image.Image:
    expected = grid * grid
    if len(frames_rgba) != expected:
        raise ValueError(f"Expected {expected} frames for {grid}x{grid}, got {len(frames_rgba)}")

    cell = atlas_size // grid
    inner = cell - 2 * gutter_px
    if inner <= 16:
        raise ValueError(f"Inner cell too small ({inner}px); reduce gutter or grid size")

    atlas = np.zeros((atlas_size, atlas_size, 4), dtype=np.uint8)

    for idx, frame in enumerate(frames_rgba):
        f = frame.astype(np.uint8)
        fh, fw, _ = f.shape

        if align_centroid:
            a = f[..., 3].astype(np.float32)
            total = a.sum()
            if total > 10.0:
                ys, xs = np.indices(a.shape)
                cy = float((ys * a).sum() / total)
                cx = float((xs * a).sum() / total)
                dy = int(round(fh / 2.0 - cy))
                dx = int(round(fw / 2.0 - cx))
                # Shift without wrapping
                shifted = np.zeros_like(f)
                sy0, sy1 = max(0, -dy), min(fh, fh - dy)
                sx0, sx1 = max(0, -dx), min(fw, fw - dx)
                shifted[sy0 + dy:sy1 + dy, sx0 + dx:sx1 + dx] = f[sy0:sy1, sx0:sx1]
                f = shifted

        pil_cell = Image.fromarray(f, mode="RGBA").resize((inner, inner), Image.Resampling.LANCZOS)
        cell_arr = np.asarray(pil_cell, dtype=np.uint8)

        # Pad with gutter, then dilate RGB strictly within this cell tile
        padded = np.zeros((cell, cell, 4), dtype=np.uint8)
        padded[gutter_px:gutter_px + inner, gutter_px:gutter_px + inner] = cell_arr
        padded = dilate_rgb_straight_alpha(padded)

        row, col = divmod(idx, grid)
        atlas[row * cell:(row + 1) * cell, col * cell:(col + 1) * cell] = padded

    return Image.fromarray(atlas, mode="RGBA")
```

## 8. Mandatory Sprite & Flipbook QA Gates

1. **Resolution & Grid:** Exact `1024×1024` `RGBA` PNG; `Grid4x4` (16 frames, `256 px` cells) or `Grid8x8` (64 frames, `128 px` cells).
2. **Gutter Bleed Check:** Confirm alpha is `0` along the outer `2–4 px` border of every cell (RGB may be non-zero from edge dilation — that is intentional and prevents black halos).
3. **Halo Inspection:** Composite the final sheet over solid `#808080` and `#EAEAEA` in a quick PNG proof — reject and re-matte if dark outlines appear around translucent edges.
4. **Loop Seam Check (looping FX):** Compare frame `N-1` → frame `0` visually in a preview GIF to confirm no pop or scale jump.
5. **Motion Readability:** Verify no clipped corners inside any cell; keep peak FX radius inside ~85% of the `inner` cell region.
