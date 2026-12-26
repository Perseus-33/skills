# Procedural Sharp VFX Textures, Custom Meshes & Cycles Shaders

Zero-GPU `NumPy`/`Pillow` recipes for razor-sharp RGBA VFX textures (with straight-alpha RGB dilation so Roblox mipmaps never produce black halos), Blender `bpy` sculpted VFX meshes, and sharp Cycles preview shaders for **Colab A100** (`--gpu A100`).

## 1. Sharp RGBA VFX Texture Suite (`NumPy` + `Pillow`, Local CPU)

Generate crisp power-of-two (`512×512` or `1024×1024`) straight-alpha RGBA textures instead of using untextured `Beam` quads or legacy `sparkles_main.dds`:

```python
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

def dilate_straight_rgb(rgba: np.ndarray, bleed_px: int = 4) -> np.ndarray:
    """Bleed foreground RGB into alpha=0 pixels to prevent dark mipmap halos in Roblox."""
    out = rgba.copy()
    alpha = out[..., 3]
    mask = alpha > 0
    if not mask.any() or mask.all():
        return out
    dist, idx = distance_transform_edt(~mask, return_indices=True)
    fill = (~mask) & (dist <= bleed_px)
    for c in range(3):
        out[..., c][fill] = out[..., c][idx[0][fill], idx[1][fill]]
    return out

def make_lightning_filament(size: int = 512) -> Image.Image:
    """Razor-thin horizontal lightning filament texture for scrolling Roblox Beams."""
    y = np.linspace(-1.0, 1.0, size, dtype=np.float32)[:, None]
    x = np.linspace(0.0, 1.0, size, dtype=np.float32)[None, :]
    # Subtle high-frequency jagged centerline offset
    wiggle = (
        0.045 * np.sin(x * 6.0 * np.pi)
        + 0.022 * np.sin(x * 17.0 * np.pi + 1.3)
        + 0.011 * np.sin(x * 39.0 * np.pi + 2.7)
    ) * np.sin(x * np.pi)
    d = np.abs(y - wiggle)
    # 1-2px blinding white core + tight exponential halo falloff (zero blocky box edge!)
    core = np.exp(-((d / 0.032) ** 2))
    halo = np.exp(-((d / 0.19) ** 1.35)) * 0.65
    end_taper = np.sin(np.clip(x, 0.0, 1.0) * np.pi) ** 0.35
    alpha = np.clip((core + halo) * end_taper, 0.0, 1.0)
    rgb_hot = np.clip(core * 1.4 + halo * 0.6, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., 0] = np.round(rgb_hot * 255).astype(np.uint8)
    rgba[..., 1] = np.round(rgb_hot * 255).astype(np.uint8)
    rgba[..., 2] = np.round(np.clip(rgb_hot * 1.08, 0.0, 1.0) * 255).astype(np.uint8)
    rgba[..., 3] = np.round(alpha * 255).astype(np.uint8)
    return Image.fromarray(dilate_straight_rgb(rgba, 4), "RGBA")

def make_needle_spark(size: int = 256) -> Image.Image:
    """Razor diamond-needle spark sprite for VelocityParallel ParticleEmitters."""
    y = np.linspace(-1.0, 1.0, size, dtype=np.float32)[:, None]
    x = np.linspace(-1.0, 1.0, size, dtype=np.float32)[None, :]
    # Sharp tapered diamond (pinched horizontally, long vertically along velocity)
    width_env = np.clip(1.0 - np.abs(y) ** 0.85, 0.0, 1.0)
    d_x = np.abs(x) / np.maximum(width_env * 0.22, 1e-4)
    core = np.exp(-(d_x ** 2)) * (width_env ** 0.4)
    halo = np.exp(-((np.abs(x) / np.maximum(width_env * 0.55, 1e-4)) ** 1.6)) * width_env * 0.45
    alpha = np.clip(core + halo, 0.0, 1.0)
    rgba = np.zeros((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = 255
    rgba[..., 3] = np.round(alpha * 255).astype(np.uint8)
    return Image.fromarray(dilate_straight_rgb(rgba, 4), "RGBA")
```

## 2. Custom Blender VFX Meshes (Headless `bpy`)

Replace Roblox primitive cylinders/spheres with clean UV-mapped VFX MeshParts (`<= 1,500` tris each, applied transforms, clean `0..1` UVs for Roblox `SurfaceAppearance` or scrolling `Texture`):

- **Tapered Hollow Shock-Cone:** Truncated open cylinder (`radius_bottom=0.6`, `radius_top=2.4`, `height=1.8`, `48` radial segments, open caps), UV `V` running `0→1` bottom-to-top so alpha dissolve wipes cleanly along the cone.
- **Razor Crescent Slash Arc:** Swept 220° thin ribbon (`48` segments) whose cross-section tapers to `0.00` knife-edges on both leading/trailing tips (`width(u) = sin(u * pi)^1.6`), UV `U` along arc and `V` across thickness for crisp anime crescent scrolling.
- **Stylized Crater Rim Shards:** 12–16 radially arrayed beveled low-poly rock wedges tilted outward (`15°–38°`) with sharp planar facets (flat-shaded or weighted normals) — never smooth blobby spheres!

## 3. Sharp Cycles Preview Shaders (Colab A100, Zero Chunky Artifacts)

When rendering Blender 4.3 Cycles CUDA previews on **Colab A100** (`colab --no-public-api --gpu A100`):

1. **Fractal Tapered Lightning Tubes (NEVER thick blunt cylinders!):**
   - Build every preview bolt with recursive midpoint displacement (`depth = 4` → 17 points, plus 3–5 capillary sub-forks of `depth = 3`).
   - Core radius: **`0.014–0.032` studs** (primary) and **`0.006–0.015` studs** (capillary forks), tapering smoothly to **`0.0015`** at both/outer tips!
   - Wrap only the primary bolt in a **Fresnel edge-faded glow sheath** (`2.6×` radius, `Transparent BSDF` mixed with `Emission` by `(1 - abs(dot(N, I)))^2.4` so edges feather smoothly into zero instead of showing a hard neon pipe silhouette!).
2. **Wispy Alpha-Faded Smoke (NEVER opaque round grey spheres!):**
   - Mix `Principled BSDF` / `Emission` with `Transparent BSDF` driven by **3D procedural `Noise Texture` × radial `Layer Weight (Facing)^2.2`** so every smoke puff has soft turbulent edges and delicate translucency — never hard-edged matte balls.
3. **Sharp Post-Bloom in `pack()`:**
   - Apply dual-radius Gaussian bloom (`sigma = 2.5` tight razor glow + `sigma = 11` soft atmospheric aura) **only** to pixels above high HDR luminance (`> 235`), keeping dark slate silhouettes and hair-thin bolts needle-sharp!
