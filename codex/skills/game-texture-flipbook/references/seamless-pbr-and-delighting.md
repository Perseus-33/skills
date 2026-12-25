# Seamless PBR Synthesis, Delighting & Roblox Packing

All neural synthesis and decomposition in this reference run headlessly on **Colab A100 only** (`colab --no-public-api ... --gpu A100`). Do not fall back to weaker GPUs or local CPU diffusion.

## 1. Choosing the Material Generation Backend

| Task | Tool | Strengths | Notes |
| --- | --- | --- | --- |
| High-detail stylized or realistic tileable albedo | `FLUX.1-dev` / `FLUX.1-schnell` + circular `Conv2d` padding | Sharp detail, strong prompt fidelity; `schnell` (4 steps) for fast drafts, `dev` (24–28 steps) for finals | Apply circular padding patch before inference; avoid directional lighting words |
| Direct PBR map generation from text/image | `gvecchio/StableMaterials` | Jointly outputs BaseColor, Normal, Roughness, Height/Metalness with seamless support | Best starting point for grounded stone, wood, fabric, ground tiles |
| Controllable multi-map material fusion/editing | `MatFuse` | Condition on palette, sketch, or partial maps to produce coherent SVBRDF channels | Useful for matching biome palettes across multiple materials |
| Photograph / albedo delighting & SVBRDF decomposition | Ubisoft `ComfyUI-Chord` (`CHORD`) | Removes baked highlights/shadows from input images and estimates BaseColor, Normal, Roughness, Metalness | Run on **every** generated albedo that contains baked directional shading |
| Fast normal + roughness from single seamless color/height | `DeepBump` (`seamless=True`) | Lightweight, deterministic seamless tile wrapping, reliable normal extraction | Pass `overlap="MEDIUM"` or `"LARGE"` for crisp crevices without tile edges |

## 2. Circular-Padding Patch for Tileable Diffusion (`Conv2d`)

Patch all 2D convolutions in the UNet/VAE/decoder **before** running inference so edges wrap seamlessly across both axes (`H` and `W`).

```python
import torch.nn as nn

def enable_circular_padding(module: nn.Module, skip_names: tuple[str, ...] = ()) -> int:
    """Switch every Conv2d in `module` to circular padding for seamless wrapping."""
    patched = 0
    for name, layer in module.named_modules():
        if any(s in name for s in skip_names):
            continue
        if isinstance(layer, nn.Conv2d) and layer.padding != (0, 0):
            layer.padding_mode = "circular"
            patched += 1
    return patched
```

### Prompt & Pipeline Tips for `FLUX.1-dev` / `FLUX.1-schnell`

- Describe **flat orthographic material surface**: `"top-down flat orthographic texture, even diffuse ambient lighting, no shadows, no perspective, no vignette, seamless repeating <material>"`.
- Explicitly forbid baked highlights: avoid `"sunlit"`, `"dramatic lighting"`, `"spotlight"`, `"glossy glare"`, `"3D render"`.
- For `FLUX.1-dev` (Apache/non-commercial weights check required per license) or `FLUX.1-schnell` (Apache-2.0):
  - Remember `FLUX` uses patchified DiT attention in the transformer; circular-padding the **VAE decoder** eliminates decode-boundary seams, and pairing with `CHORD` or seamless offset-inpainting fixes any macro-scale low-frequency seam introduced by global attention.
  - Practical A100 recipe: generate at `1024×1024` → offset by `(512, 512)` → run low-strength (`0.35–0.45`) inpaint mask over the center cross band (`~160 px` wide) with circular VAE padding → offset back by `(-512, -512)` → run `CHORD` delighting.

```python
# Minimal diffusers skeleton (Colab A100, bf16)
import torch
from diffusers import FluxPipeline

pipe = FluxPipeline.from_pretrained(
    "black-forest-labs/FLUX.1-schnell",  # or FLUX.1-dev for final hero sets
    torch_dtype=torch.bfloat16,
).to("cuda")
enable_circular_padding(pipe.vae)

img = pipe(
    prompt="top-down flat orthographic stylized mossy cobblestone texture, even overcast diffuse light, no cast shadows, no vignette, repeating pattern",
    width=1024,
    height=1024,
    num_inference_steps=4,      # 24-28 for FLUX.1-dev
    guidance_scale=0.0,         # 3.5 for FLUX.1-dev
).images[0]
img.save("albedo_raw.png")
```

## 3. Multi-Map Synthesis (`StableMaterials` & `MatFuse`)

When you need full PBR channels directly instead of albedo-only:

- **`gvecchio/StableMaterials`**: run on Colab A100 in `bf16`/`fp16` with seamless tiling enabled; outputs aligned `basecolor`, `normal`, `roughness`, `height`, and optionally `metallic`. Use the same flat-light prompt vocabulary and verify the returned normal convention before Roblox upload (some checkpoints output DirectX `-Y` — flip green channel if needed).
- **`MatFuse`**: ideal when extending an existing game palette. Feed a color swatch or rough layout mask, generate a tileable SVBRDF set, and verify seam continuity after generation.

## 4. Delighting & SVBRDF Decomposition (`ComfyUI-Chord`)

Generated textures often retain subtle baked rim lights or ambient gradients that clash with Roblox dynamic lighting. Run Ubisoft `ComfyUI-Chord` (`CHORD`) headlessly via ComfyUI API on Colab A100:

1. Input: `albedo_seamless.png` (`1024×1024`).
2. `CHORD` outputs:
   - **Delighted BaseColor** (flat albedo stripped of cast light/shadows)
   - **Normal Map** (check `+Y` vs `-Y` convention below!)
   - **Roughness Map** (grayscale, linear)
   - **Metalness Map** (grayscale, linear; mostly `0` for non-metals)
3. Re-check seams on **every** decomposed map — neural delighters occasionally introduce minor border gradients. If seam delta rises, blend a narrow cosine-feathered wrap or re-pass through `DeepBump(seamless=True)` for the normal map.

## 5. `DeepBump` Seamless Normal & Roughness

For reliable tangent-space normals directly from a seamless height or delighted albedo map:

```python
# Run on Colab A100 (or CPU for small textures) using DeepBump module
# Ensure input array is float32 in [0, 1] shaped (C, H, W)
# DeepBump expects seamless=True to wrap gradients across tile boundaries.
import numpy as np
from deepbump import module_color_to_normals, module_normals_to_curvature, module_normals_to_height

def make_seamless_normal(rgb_float_chw: np.ndarray, overlap: str = "MEDIUM") -> np.ndarray:
    # Returns float32 (3, H, W) in [0, 1], OpenGL +Y convention
    return module_color_to_normals.apply(
        rgb_float_chw,
        overlap=overlap,       # "SMALL" | "MEDIUM" | "LARGE"
        progress_callback=None,
    )
```

Verify the installed `DeepBump` commit supports `seamless=True` on tiling filters (`module_color_to_normals.apply` / CLI `--seamless` flag or wrapper). Always confirm the output visually with the OpenGL `+Y` check below.

## 6. Mandatory PBR QA Gates

Run this script on **every** PBR set before delivery or Studio upload.

```python
import numpy as np
from PIL import Image

def check_seam_50_percent(path: str, band_px: int = 8) -> dict:
    """Roll image by (H//2, W//2) so original borders cross at center."""
    arr = np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)
    h, w, _ = arr.shape
    rolled = np.roll(arr, shift=(h // 2, w // 2), axis=(0, 1))

    # Measure mean absolute jump across the center horizontal & vertical seams
    v_jump = np.mean(np.abs(rolled[:, w // 2] - rolled[:, w // 2 - 1]))
    h_jump = np.mean(np.abs(rolled[h // 2, :] - rolled[h // 2 - 1, :]))

    # Baseline jump between typical neighboring interior pixels
    base_v = np.mean(np.abs(arr[:, 1:w - 1] - arr[:, :w - 2]))
    base_h = np.mean(np.abs(arr[1:h - 1, :] - arr[:h - 2, :]))

    ratio_v = float(v_jump / max(base_v, 1e-4))
    ratio_h = float(h_jump / max(base_h, 1e-4))

    # Save visual 50%-rolled proof image for inspection
    out_path = path.replace(".png", "_qa_roll50.png")
    Image.fromarray(rolled.astype(np.uint8)).save(out_path)
    return {
        "file": path,
        "ratio_v": round(ratio_v, 2),
        "ratio_h": round(ratio_h, 2),
        "pass": ratio_v < 1.35 and ratio_h < 1.35,
        "proof": out_path,
    }

def check_opengl_normal_plus_y(normal_path: str, height_path: str | None = None) -> dict:
    """Verify flat neutral RGB ~(128,128,255) and OpenGL +Y green channel."""
    n = np.asarray(Image.open(normal_path).convert("RGB"), dtype=np.float32)
    mean_rgb = n.mean(axis=(0, 1))
    b_ok = bool(mean_rgb[2] > 200.0)
    xy_centered = bool(108.0 <= mean_rgb[0] <= 148.0 and 108.0 <= mean_rgb[1] <= 148.0)

    corr_y = None
    flip_needed = None
    if height_path:
        h = np.asarray(Image.open(height_path).convert("L"), dtype=np.float32)
        # Image y increases downward: top edge of a raised bump has h[y+1] > h[y-1]
        # OpenGL +Y normal points up (G > 128) on that top edge => POSITIVE correlation
        dy_down = h[2:, 1:-1] - h[:-2, 1:-1]
        gn = n[1:-1, 1:-1, 1] - 127.5
        corr_y = float(np.corrcoef(dy_down.ravel(), gn.ravel())[0, 1])
        flip_needed = bool(corr_y < -0.1)

    return {
        "file": normal_path,
        "mean_rgb": [round(float(x), 1) for x in mean_rgb],
        "b_channel_ok": b_ok,
        "xy_centered": xy_centered,
        "height_vs_green_corr": None if corr_y is None else round(corr_y, 3),
        "likely_directx_flip_g": flip_needed,
    }
```

### Converting DirectX (`-Y`) to OpenGL (`+Y`)

Roblox `SurfaceAppearance.NormalMap` uses **OpenGL `+Y`** tangent-space normals. If `likely_directx_flip_g` is `True` (or top edges of raised bumps appear green-inverted/dark-underlit in test renders), invert only the green channel:

```python
n = np.asarray(Image.open("normal_dx.png").convert("RGB"), dtype=np.uint8).copy()
n[..., 1] = 255 - n[..., 1]
Image.fromarray(n, mode="RGB").save("normal_gl.png")
```

## 7. Roblox `SurfaceAppearance` Packing Standards

| Slot | Filename Convention | Mode / Color Space | Size | Notes |
| --- | --- | --- | --- | --- |
| `ColorMap` | `<asset>_albedo.png` | `RGB` (sRGB) | `512×512` or `1024×1024` | Delighted, zero baked shadows |
| `NormalMap` | `<asset>_normal.png` | `RGB` (Linear, OpenGL `+Y`) | `512×512` or `1024×1024` | Flip `G` if source is DirectX `-Y` |
| `RoughnessMap` | `<asset>_roughness.png` | `L` grayscale (Linear) | `512×512` or `1024×1024` | `0` = mirror smooth, `255` = matte |
| `MetalnessMap` | `<asset>_metalness.png` | `L` grayscale (Linear) | `512×512` or `1024×1024` | Omit/solid `0` for pure dielectrics |

- Verify exact **power-of-two** dimensions (`512×512` for tiling props/trim, `1024×1024` for hero floors/walls).
- Never pack alpha into `ColorMap` unless you intentionally configure `AlphaMode` (`Overlay` or `Transparency`).
- Always verify `50%` wrap proof (`_qa_roll50.png`) shows zero cross-lines across all 4 maps — seam check the normal and roughness maps, not just albedo.
