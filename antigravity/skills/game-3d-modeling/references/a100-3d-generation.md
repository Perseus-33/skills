# A100 3D Generation Model Routing & Setup

All generative 3D synthesis runs **strictly on Google Colab A100** (`colab --no-public-api ... --gpu A100`, 40 GB SXM4/PCIe or 80 GB high-RAM tier). Never fall back to weaker GPUs.

## Model Routing Matrix

| Model ID | Modality | Strength / Best Use | Native Output | Typical A100 VRAM |
|---|---|---|---|---|
| `microsoft/TRELLIS.2-4B` | Image → 3D | Hero stylized & organic props with O-Voxel structure and integrated PBR | Dense mesh + PBR maps (albedo, roughness, metalness, opacity) | ~24–36 GB (fits 40 GB / 80 GB comfortably) |
| `tencent/Hunyuan3D-2.1` | Image → 3D | Split 2-stage: `Hunyuan3D-Shape-v2-1` (~3.3B) + `hunyuan3d-paintpbr-v2-1` (~2B) for clean delit PBR textures | Watertight-friendly mesh + delit PBR texture set | Shape ~10 GB; Paint ~21 GB; Full ~29–34 GB |
| `VAST-AI/TripoSG` | Image / Text+Scribble → 3D | Large rectified-flow SDF (~1.5B); crisp silhouettes, mechanical/hard-surface weapons & armor | High-detail untextured SDF mesh (route to Blender or Hunyuan Paint) | ~12–18 GB |
| `bytedance/Hi3DGen` | Image → 3D | Normal-bridged geometry; preserves razor-sharp creases, chamfers, and engravings | Sharp high-poly untextured mesh | ~14–22 GB |
| `stabilityai/stable-point-aware-3d` (`SPAR3D`) | Image → 3D | Explicit point-cloud intermediate stage; fast turnaround and reliable occluded backsides | Textured 3D mesh (re-bake albedo/normals in Blender) | ~10–16 GB |
| `Roblox/cube` (`CubePart`) | Text + part schema → 3D | Open-vocabulary part-controllable generation for doors, turrets, chests, modular props | Semantically segmented modular sub-meshes ready for separate physics/animation | ~16–28 GB |

### Routing Rules of Thumb

1. **Single-hero prop needing PBR fast:** Start with `microsoft/TRELLIS.2-4B`. If lighting bleeds into base color, repaint/delit with `hunyuan3d-paintpbr-v2-1`.
2. **Hard-surface sword, blaster, mech trim, or emblem:** Generate geometry with `VAST-AI/TripoSG` or `bytedance/Hi3DGen`, then hand the untextured sculpt to `hunyuan3d-paintpbr-v2-1` (or procedural Blender PBR) before the High-to-Low bake.
3. **Interactive/breakable/animated multi-part asset:** Use `Roblox/cube` (`CubePart`) so hinges, blades, lids, and wheels emerge as distinct sub-parts rather than fused marching-cubes blobs.
4. **Concept sheet blockout / rapid silhouette tests:** Use `stabilityai/stable-point-aware-3d` (`SPAR3D`) to lock proportions and verify the rear silhouette before committing to a full `TRELLIS.2-4B` or `Hunyuan3D-2.1` run.
5. **High-res 80 GB vs. 40 GB A100:** Full `Hunyuan3D-2.1` shape + PBR paint without offloading stays well inside 40 GB (29–34 GB peak), and 80 GB allows batching multi-variant seeds or keeping `TRELLIS.2-4B` at `1024^3`–`1536^3` without sequential offload stalls.

## Input Image Preparation (Before Upload)

Bad input images produce warped backsides and baked shadows. Clean every reference locally first:

- **Single subject, centered, 75–85% frame fill** on neutral solid background (white/mid-gray or transparent RGBA PNG).
- **Even, diffuse studio lighting** — avoid dramatic colored rim lights, heavy cast shadows, motion blur, or fog.
- **3/4 front-elevated view (15°–30° pitch, 20°–35° yaw)** so both front face and depth thickness read unambiguously.
- **Minimum 1024×1024 RGBA**; keep hard silhouette edges crisp (run `rembg` / `BiRefNet` before shape inference when background clutter exists).
- **Multi-part assets for `CubePart`:** Write an explicit component schema listing distinct functional sub-parts (e.g., `blade`, `crossguard`, `grip`, `pommel`).

## Colab A100 Environment Setup (Pitfall-Proof)

Verify the GPU class, CUDA toolkit, and Python/PyTorch versions first:

```bash
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
nvcc --version
python3 -c "import torch; print(torch.__version__, torch.version.cuda, torch.cuda.get_device_capability())"
```

Expected compute capability on A100 is `(8, 0)` (Ampere SM80). Keep these environment variables exported for every install and run step:

```bash
export CUDA_HOME=/usr/local/cuda
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="8.0"
export MAX_JOBS=4
```

### Mandatory Setup Pitfall Fixes

1. **NEVER compile `flash-attn` from source on Colab.** Source builds frequently take 30–60+ minutes or OOM host RAM. Always install a **prebuilt wheel** matching your exact `torch`, `cuda`, and Python `cpXX` ABI:
   ```bash
   # Match versions printed above (example pattern — verify installed torch/cp tag first)
   pip install --no-build-isolation --only-binary=:all: flash-attn || \
     pip install "https://github.com/Dao-AILab/flash-attention/releases/download/v2.7.4.post1/flash_attn-2.7.4.post1+cu12torch2.5cxx11abiFALSE-cp311-cp311-linux_x86_64.whl"
   ```
   Check `torch._C._GLIBCXX_USE_CXX11_ABI` (`TRUE` vs `FALSE`) before picking the wheel URL; mismatching ABI causes `undefined symbol` errors at import.
2. **Sparse convolutions (`spconv-cu124`):** Pin the CUDA 12.4 wheel explicitly so `TRELLIS.2` / sparse voxel backends do not pull mismatched CUDA runtime libs:
   ```bash
   pip install spconv-cu124
   ```
   If Colab upgrades PyTorch to a newer CUDA minor version, verify `libcublas`/`libcudart` compatibility with `python3 -c "import spconv.pytorch as spconv; print(spconv.__version__)"`.
3. **`nvdiffrast` & `custom_rasterizer` builds:** Both require `CUDA_HOME=/usr/local/cuda` and `ninja` installed **before** invoking `pip install --no-build-isolation`:
   ```bash
   apt-get update -qq && apt-get install -y -qq ninja-build libgl1 libglib2.0-0
   pip install --no-build-isolation git+https://github.com/NVlabs/nvdiffrast.git
   # Inside Hunyuan3D-2.1 repo for its differentiable rasterizer:
   cd hy3dgen/texgen/custom_rasterizer && pip install --no-build-isolation .
   ```
   Setting `TORCH_CUDA_ARCH_LIST="8.0"` avoids compiling unused GPU architectures and cuts rasterizer build time to under a minute.
4. **Disk space & Hugging Face cache:** Point `HF_HOME=/content/hf_cache` and verify `df -h /content` has `>= 40 GB` free before downloading `TRELLIS.2-4B` or `Hunyuan3D-2.1` weights. Do not leave stale checkpoints between unrelated jobs.
5. **Memory hygiene between two-stage runs:** When chaining `TripoSG`/`Hi3DGen` → `hunyuan3d-paintpbr-v2-1` in one script, run each stage in a separate subprocess or explicitly `del pipe; gc.collect(); torch.cuda.empty_cache()` so VRAM returns cleanly to baseline.

## Standardized Stage-1 Output Contract

Every A100 generation script must write into `/content/$SESS/raw/`:

- `raw/<asset_id>_high.glb` — untouched high-poly mesh (plus per-part files when using `CubePart`).
- `raw/<asset_id>_meta.json` — model repo ID, checkpoint revision, seed, input image SHA-256, inference seconds, peak VRAM MB, and triangle/vertex counts.
- Keep `raw/` separate from `out/` so the High-to-Low Blender bridge is reproducible without burning extra A100 generation units.
