# Procedural VFX Masks & QA Proof Helpers (Local CPU)

For crisp geometric VFX masks, slash arcs, shock rings, streaks, and seamless noise, prefer deterministic `NumPy` / `Pillow` / `pycairo` generation over diffusion. It runs in milliseconds locally, consumes **zero** Colab A100 units, guarantees exact symmetry, and produces mathematically clean straight alpha.

## 1. Soft Glow & Radial Falloff Mask

```python
import numpy as np
from PIL import Image

def make_radial_glow(size: int = 512, power: float = 2.6, core_boost: float = 0.25) -> Image.Image:
    y, x = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    r = np.sqrt(x * x + y * y)
    falloff = np.clip(1.0 - r, 0.0, 1.0) ** power
    core = np.exp(-(r * r) / 0.04) * core_boost
    alpha = np.clip((falloff + core) * 255.0, 0, 255).astype(np.uint8)
    rgba = np.full((size, size, 4), 255, dtype=np.uint8)
    rgba[..., 3] = alpha
    return Image.fromarray(rgba, mode="RGBA")
```

Keep RGB pure white (`255, 255, 255`) on tintable grayscale/white VFX masks so Roblox `ParticleEmitter.Color` tints cleanly with zero black halo risk.

## 2. Stylized Crescent Slash Arc

```python
import numpy as np
from PIL import Image

def make_slash_arc(
    size: int = 512,
    radius: float = 0.68,
    thickness: float = 0.14,
    sweep_deg: float = 155.0,
    sharpness: float = 2.2,
) -> Image.Image:
    y, x = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    r = np.sqrt(x * x + y * y)
    theta = np.arctan2(y, x)  # [-pi, pi]

    half_sweep = np.deg2rad(sweep_deg) * 0.5
    ang_norm = np.clip(1.0 - np.abs(theta) / half_sweep, 0.0, 1.0)
    taper = np.sin(ang_norm * np.pi * 0.5) ** 1.1  # smooth pointed tips

    local_thick = np.maximum(thickness * taper, 1e-4)
    dist = np.abs(r - radius) / local_thick
    mask = np.clip(1.0 - dist, 0.0, 1.0) ** sharpness
    mask *= (ang_norm > 0.0).astype(np.float32)

    alpha = np.clip(mask * 255.0, 0, 255).astype(np.uint8)
    rgba = np.full((size, size, 4), 255, dtype=np.uint8)
    rgba[..., 3] = alpha
    return Image.fromarray(rgba, mode="RGBA")
```

## 3. Shock Ring (Animated Frame Generator)

Produce exact mathematical frames directly ready for `align_and_pack_flipbook(..., align_centroid=False)`:

```python
import numpy as np

def make_shock_ring_frames(count: int = 16, size: int = 256) -> list[np.ndarray]:
    y, x = np.mgrid[-1.0:1.0:complex(size), -1.0:1.0:complex(size)]
    r = np.sqrt(x * x + y * y)
    frames = []
    for i in range(count):
        t = i / max(count - 1, 1)
        ring_r = 0.08 + 0.72 * (1.0 - (1.0 - t) ** 2.2)   # fast burst, smooth slow-out
        ring_w = 0.14 * (1.0 - 0.7 * t)
        fade = np.clip(1.0 - t ** 1.6, 0.0, 1.0)
        band = np.clip(1.0 - np.abs(r - ring_r) / max(ring_w, 1e-3), 0.0, 1.0) ** 1.8
        alpha = np.clip(band * fade * 255.0, 0, 255).astype(np.uint8)
        rgba = np.full((size, size, 4), 255, dtype=np.uint8)
        rgba[..., 3] = alpha
        frames.append(rgba)
    return frames
```

## 4. Seamless Periodic Noise (Erosion / Dissolve / Scroll Maps)

Build exact tileable noise in the frequency domain so wrap seams are mathematically **zero**:

```python
import numpy as np
from PIL import Image

def make_seamless_fbm_noise(size: int = 512, seed: int = 42, beta: float = 2.0) -> Image.Image:
    """Periodic 1/f^beta noise via FFT; 50% wrap seam delta is mathematically zero."""
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    freq = np.sqrt(fx * fx + fy * fy)
    freq[0, 0] = 1.0  # avoid divide-by-zero DC

    spectrum = (rng.normal(size=(size, size)) + 1j * rng.normal(size=(size, size))) / (freq ** beta)
    spectrum[0, 0] = 0.0

    field = np.fft.ifft2(spectrum).real
    field = (field - field.min()) / max(field.max() - field.min(), 1e-6)
    return Image.fromarray((field * 255.0).astype(np.uint8), mode="L")
```

## 5. Crisp Vector Decals & UI Badges (`pycairo`)

When you need razor-sharp inked comic bursts, warning stripes, runes, or HUD icons, draw at `2×` supersampled resolution in `pycairo` (`FORMAT_ARGB32`, convert premultiplied BGRA → straight RGBA) and downsample with `Image.Resampling.LANCZOS`:

```python
import cairo
import numpy as np
from PIL import Image

def cairo_surface_to_straight_rgba(surface: cairo.ImageSurface) -> np.ndarray:
    """Convert Cairo premultiplied ARGB32 (BGRA little-endian) to straight-alpha RGBA."""
    buf = np.frombuffer(surface.get_data(), dtype=np.uint8).reshape(
        surface.get_height(), surface.get_width(), 4
    )
    b, g, r, a = [buf[..., i].astype(np.float32) for i in range(4)]
    scale = np.where(a > 0, 255.0 / np.maximum(a, 1.0), 0.0)
    rgba = np.stack([
        np.clip(r * scale, 0, 255),
        np.clip(g * scale, 0, 255),
        np.clip(b * scale, 0, 255),
        a,
    ], axis=-1).astype(np.uint8)
    return rgba
```

## 6. Quick Alpha-Halo Inspection Proof Sheet

Composite any RGBA sprite or flipbook side-by-side over black (`#000000`), mid-gray (`#808080`), and bright (`#EAEAEA`) to expose dark fringes instantly before uploading:

```python
from PIL import Image

def save_halo_proof(rgba_path: str, out_path: str) -> None:
    fg = Image.open(rgba_path).convert("RGBA")
    w, h = fg.size
    bgs = [(0, 0, 0, 255), (128, 128, 128, 255), (234, 234, 234, 255)]
    sheet = Image.new("RGB", (w * len(bgs), h))
    for i, bg_color in enumerate(bgs):
        tile = Image.new("RGBA", (w, h), bg_color)
        tile.alpha_composite(fg)
        sheet.paste(tile.convert("RGB"), (i * w, 0))
    sheet.save(out_path)
```
