# A100 Optimization & Production Wrapper Recipes

Ready-to-paste snippets for Google Colab **A100 (40GB / 80GB VRAM)** via `colab --no-public-api --gpu A100`.

## 1. PyTorch A100 Tensor Core Setup

Ampere (A100) supports **TF32** and native **bfloat16** (`bf16`) on Tensor Cores. Because `bf16` keeps `fp32`'s exponent range, no `GradScaler` is needed.

```python
import gc, torch

assert torch.cuda.is_available(), "CUDA GPU not available!"
gpu_name = torch.cuda.get_device_name(0)
vram_gb = torch.cuda.get_device_properties(0).total_memory / (1024**3)
print(f"GPU: {gpu_name} | VRAM: {vram_gb:.1f} GB")
assert "A100" in gpu_name, f"Policy violation: expected A100, got {gpu_name}"

torch.backends.cuda.matmul.allow_tf32 = True
torch.backends.cudnn.allow_tf32 = True
torch.set_float32_matmul_precision("high")
torch.backends.cudnn.benchmark = False  # enable only for fixed-shape loops

def maybe_compile(model: torch.nn.Module) -> torch.nn.Module:
    try:
        return torch.compile(model, mode="reduce-overhead")
    except Exception as exc:
        print(f"torch.compile skipped: {exc}")
        return model

def run_bf16_stage(model, inputs):
    with torch.inference_mode(), torch.amp.autocast("cuda", dtype=torch.bfloat16):
        return model(inputs)

def clear_vram(label: str = "") -> None:
    gc.collect()
    torch.cuda.empty_cache()
    torch.cuda.ipc_collect()
    free_gb, total_gb = (x / (1024**3) for x in torch.cuda.mem_get_info())
    print(f"[VRAM after {label or 'clear'}] {free_gb:.1f}/{total_gb:.1f} GB free")
```

**Full-Power 40GB vs 80GB (`--high-mem`):** Scale batch/`chunk_size` from `vram_gb` (e.g., `batch=8` on 80GB, `4` on 40GB). Generate **4–8 seeds/variants** per loaded model in one pass + render a comparison contact sheet before `del model; clear_vram("stage")`. Proactively pass `--high-mem` for `TRELLIS.2-4B`, `Hunyuan3D-2.1`, `FLUX.1-dev`, and `Wan 2.1`.

## 2. Zero-Wait Dependency Setup

Keep Colab's preinstalled CUDA-matched `torch` intact. Use `hf_transfer`, `ninja`, `TORCH_CUDA_ARCH_LIST="8.0"`, and prebuilt wheels to skip slow builds:

```bash
set -euo pipefail
export HF_HUB_ENABLE_HF_TRANSFER=1
export CUDA_HOME=/usr/local/cuda
export PATH="$CUDA_HOME/bin:$PATH"
export TORCH_CUDA_ARCH_LIST="8.0"  # A100 Ampere SM 8.0 only

python3 -c 'import torch; print("torch:", torch.__version__, "cuda:", torch.version.cuda, "cxx11abi:", torch._C._GLIBCXX_USE_CXX11_ABI)'

pip install -q --no-input hf_transfer ninja spconv-cu124
pip install -q --no-input --no-build-isolation "git+https://github.com/NVlabs/nvdiffrast.git"

# Prebuilt FlashAttention-2 wheel (match printed torch/cuda/py/abi tags):
# Releases: https://github.com/Dao-AILab/flash-attention/releases
# FA_WHL="flash_attn-2.7.4.post1+cu12torch2.6cxx11abiFALSE-cp311-cp311-linux_x86_64.whl"
# pip install -q --no-input "https://github.com/Dao-AILab/flash-attention/releases/download/v2.7.4.post1/${FA_WHL}"
```

Check `pip show flash-attn nvdiffrast spconv-cu124` before reinstalling in a warm session.

## 3. Blender 4.3 Cycles A100 Tuning

Prefer `OPTIX` (RT/Tensor acceleration) with automatic fallback to `CUDA`. Keep `use_persistent_data = True` so BVH and textures stay resident in A100 VRAM across animation frames, flipbooks, and turntables.

```python
import bpy

def configure_cycles_a100(
    samples: int = 256,
    adaptive_threshold: float = 0.015,
    tile_size: int = 2048,
    use_persistent_data: bool = True,
) -> str:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences

    backend, active_devices = None, []
    for candidate in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = candidate
            prefs.get_devices()
            matches = [d for d in prefs.devices if d.type == candidate]
            if matches:
                for d in prefs.devices:
                    d.use = (d.type == candidate)
                backend, active_devices = candidate, [d.name for d in matches]
                break
        except Exception as exc:
            print(f"Backend {candidate} unavailable: {exc}")

    assert backend and active_devices, "No OPTIX or CUDA GPU found in Blender Cycles!"
    scene.cycles.device = "GPU"
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"

    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = adaptive_threshold
    scene.cycles.adaptive_min_samples = max(16, samples // 8)
    scene.render.use_persistent_data = use_persistent_data

    # Optimal memory/tile budget for A100 40GB / 80GB VRAM
    scene.cycles.use_auto_tile = True
    scene.cycles.tile_size = tile_size
    scene.cycles.debug_use_spatial_splits = False
    scene.cycles.debug_use_compact_bvh = False
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 10.0

    print(f"Cycles backend={backend} devices={active_devices} tile={tile_size}")
    return backend
```

**Full-Power Presets:** Use `samples=256–512`, `adaptive_threshold=0.015`, and **2048×2048** cage bakes (downsampled to 1024×1024 for Roblox `SurfaceAppearance`) whenever included balance >30 units. Use `tile_size = 1024` only for `>= 4K` frames with heavy multi-pass AOVs on 40GB. Disable `use_persistent_data` (and call `read_factory_settings(use_empty=True)`) only when swapping unrelated `.blend` scenes hits VRAM limits.

## 4. Production Wrapper Template

```bash
#!/usr/bin/env bash
set -euo pipefail

STAGE_DIR="${1:-./stage}"          # scripts + job_manifest.json + minimal inputs only
OUT_DIR="${2:-./colab_out}"
SESS="mh-art-$(date -u +%Y%m%d-%H%M%S)"
REMOTE_DIR="/content/${SESS}"
HIGH_MEM_FLAG="--high-mem"         # default 80GB A100 for heavy 3D/diffusion/video; set "" for lighter Blender jobs

# Archive format: prefer zstd (fast), fall back to gzip
if command -v zstd >/dev/null 2>&1; then
  IN_ARCH="inputs.tar.zst"; OUT_ARCH="outputs.tar.zst"
  TAR_PACK=(tar --zstd -cf); TAR_UNPACK=(tar --zstd -xf)
else
  IN_ARCH="inputs.tar.gz"; OUT_ARCH="outputs.tar.gz"
  TAR_PACK=(tar -czf); TAR_UNPACK=(tar -xzf)
fi

mkdir -p "$OUT_DIR"
TMP_ARCH="${OUT_DIR}/${IN_ARCH}"

if find "$STAGE_DIR" -maxdepth 3 \( -name ".env*" -o -name "*.pem" -o -name ".git" \) | grep -q .; then
  echo "ERROR: Refusing to upload secret or .git files from $STAGE_DIR" >&2
  exit 1
fi

# 1. Preflight (0 units)
colab --no-public-api usage
colab --no-public-api sessions

# 2. Pack single input archive before allocating A100
"${TAR_PACK[@]}" "$TMP_ARCH" -C "$STAGE_DIR" .
sha256sum "$TMP_ARCH"

# 3. Guaranteed zero-idle teardown trap
SESSION_CREATED=0
cleanup() {
  local rc=$?
  [[ "$SESSION_CREATED" -eq 1 ]] && { colab --no-public-api stop -s "$SESS" || true; }
  colab --no-public-api sessions || true
  colab --no-public-api usage || true
  exit "$rc"
}
trap cleanup EXIT INT TERM

# 4. Allocate A100 (strict policy: NEVER downgrade to a weaker tier)
colab --no-public-api new -s "$SESS" --gpu A100 ${HIGH_MEM_FLAG}
SESSION_CREATED=1

# 5. Single upload
colab --no-public-api upload -s "$SESS" "$TMP_ARCH" "${REMOTE_DIR}/${IN_ARCH}"

# 6. Remote unpack, A100 assert, batched manifest run, pack + sha256
colab --no-public-api exec -s "$SESS" --timeout 0 --env HF_HUB_ENABLE_HF_TRANSFER=1 -- "
set -euo pipefail
mkdir -p '${REMOTE_DIR}/work' '${REMOTE_DIR}/out'
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader | tee '${REMOTE_DIR}/out/gpu.txt'
grep -q 'A100' '${REMOTE_DIR}/out/gpu.txt' || { echo 'ERROR: Non-A100 GPU allocated!' >&2; exit 2; }
${TAR_UNPACK[*]} '${REMOTE_DIR}/${IN_ARCH}' -C '${REMOTE_DIR}/work'
cd '${REMOTE_DIR}/work'
python3 -u job.py --manifest job_manifest.json --out-dir '${REMOTE_DIR}/out'
${TAR_PACK[*]} '${REMOTE_DIR}/${OUT_ARCH}' -C '${REMOTE_DIR}/out' .
(cd '${REMOTE_DIR}' && sha256sum '${OUT_ARCH}' > '${OUT_ARCH}.sha256')
cat '${REMOTE_DIR}/${OUT_ARCH}.sha256'
"

# 7. Download & verify sha256 BEFORE trap tears down the VM
colab --no-public-api download -s "$SESS" "${REMOTE_DIR}/${OUT_ARCH}" "${OUT_DIR}/${OUT_ARCH}"
colab --no-public-api download -s "$SESS" "${REMOTE_DIR}/${OUT_ARCH}.sha256" "${OUT_DIR}/${OUT_ARCH}.sha256"
(cd "$OUT_DIR" && sha256sum -c "${OUT_ARCH}.sha256")
echo "Verified download: ${OUT_DIR}/${OUT_ARCH}"
```

Keep `job.py` multi-stage via `--manifest job_manifest.json` so one warm A100 boot completes every queued mesh, texture, flipbook, and render. If the remote VM lacks `zstd`, force `tar -czf` / `tar -xzf` or install `zstd` once in stage 0.
