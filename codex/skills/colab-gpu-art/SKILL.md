---
name: colab-gpu-art
description: Unleashes the owner's 200 included Google AI Pro Colab A100 compute units via `colab --no-public-api --gpu A100` in Full-Power mode (multi-variant 3D/texture/motion generation, 2K supersampled PBR bakes, high-sample Blender 4.3 Cycles renders, volumetric VFX flipbooks, and QA reels) with zero idle waste. Use for ANY visual, 3D, VFX, texture, animation, lookdev, or heavy GPU compute task.
---

# Colab A100 GPU Art Pipeline (Full-Power Mode)

Actively **use** the owner's included Google AI Pro **200 Colab A100 compute units/month** to produce studio-grade game art—spend units generously on **visual quality and multi-variant exploration**, and spend **zero** units on idle VMs.

See [references/a100-optimization.md](references/a100-optimization.md) for copy-pasteable PyTorch Tensor Core, FlashAttention/nvdiffrast, Blender 4.3 OptiX/Cycles Full-Power presets, and bash `trap` + `tar` + `sha256sum` recipes.

## Hard Rules (Non-Negotiable)

1. **A100-Only GPU Policy:** Always pass `--gpu A100` (`colab --no-public-api ... --gpu A100`). Proactively add `--high-mem` (A100 80GB VRAM / extra RAM) for heavy diffusion, 3D, or video models (`TRELLIS.2-4B`, `Hunyuan3D-2.1`, `FLUX.1-dev`, `Wan 2.1`) and large multi-variant batches. Never select or fall back to T4, L4, V100, or weaker tiers without explicit user approval. Never silently fall back to local CPU/iGPU rendering—if A100 capacity is unavailable, stop and ask the owner.
2. **Default to A100 for All Visual & Compute Work:** Push 3D generation, high-to-low PBR baking, volumetric VFX sims, flipbook rendering, motion synthesis (`HY-Motion-1.0`/`GVHMR`), texture synthesis/delighting/upscaling, lookdev, and QA contact sheets to A100 by default. Only keep strictly Studio-bound work local (Roblox Studio playtests, Rojo live sync, quick Luau edits).
3. **Spend on Quality, Never on Idle or Overages:** Never buy extra units or enable paid billing beyond the included balance. Never upload, print, or commit `.env`, credentials, tokens, keyrings, or the full Git repository.
4. **CLI Flag:** Always include `--no-public-api` (verified on CLI 0.8.1).
5. **Guaranteed Teardown & Audit:** Always stop the exact named session you created—even on error, interrupt, or timeout—and report balance **before → after** plus **`0` active assignments** (never stop unrelated sessions you did not create).

## Full-Power A100 Pacing (Use Your 200 Units Well)

- **Healthy included balance (>30–50 units remaining):** Run **Full-Power Mode** by default:
  - **Multi-variant exploration:** Generate **4–8 seeds/variants** per hero prop, texture, VFX burst, or motion clip in one warm batch and render an A100 comparison contact sheet so the owner picks the best result instead of settling for attempt #1.
  - **Production render quality:** Use **256–512 Cycles samples** (with OIDN + adaptive sampling), **2K→1K supersampled PBR cage bakes**, full **6-view + wireframe turntables**, and smooth **30–60 FPS** animation/VFX QA reels.
  - **Real sims & AI pipelines:** Prefer real Blender volumetric fire/smoke/energy, `Wan 2.1` temporal flipbooks, `CHORD` delighting + AI upscaling, and `TRELLIS.2` / `Hunyuan3D-2.1` + headless retopo over cheap local approximations.
- **Low balance (<30 units remaining):** Switch to tighter sample counts (128 samples, 2 variants) and mention remaining balance in the report.

## Max-ROI Lifecycle

### 1. Preflight (0 Units)
```bash
colab --no-public-api usage
colab --no-public-api sessions
```
Confirm sufficient included balance and record `BEFORE_BALANCE`. Note any unrelated active sessions and leave them untouched.

### 2. Warm-Session Batching
- Combine **all** pending renders, Cycles PBR bakes, texture/flipbook passes, and 3D generation jobs into **one** warm A100 session.
- Drive stages from a single `job_manifest.json` + multi-stage `job.py` so VM boot, CUDA warmup, and dependency installs are amortized once.
- Call `torch.cuda.empty_cache()` between stages and keep heavy models resident only while their stage runs.
- Use `colab --no-public-api exec -s "$SESS" --timeout 0` for long silent installs or renders (default `--timeout` is `30s`).

### 3. Single-Archive Staging
- Stage only exact scripts, helpers, `job_manifest.json`, and input concept assets into `./stage/`.
- Pack inputs into **one** archive before upload (`tar --zstd -cf inputs.tar.zst -C ./stage .`, or `tar -czf inputs.tar.gz -C ./stage .`).
- Upload once, unpack on `/content/$SESS/`, and verify A100 availability (`nvidia-smi --query-gpu=name,memory.total --format=csv,noheader`) before running heavy stages.
- Pack all deliverables into **one** archive (`outputs.tar.zst`) with `sha256sum`, download it, and run `sha256sum -c` locally **BEFORE** tearing down the VM.

### 4. Guaranteed Zero-Idle Teardown
Wrap every multi-step run in a bash `EXIT` trap so failures never leak compute units:

```bash
SESS="mh-art-$(date -u +%Y%m%d-%H%M%S)"
cleanup() {
  colab --no-public-api stop -s "$SESS" || true
  colab --no-public-api sessions
  colab --no-public-api usage
}
trap cleanup EXIT

colab --no-public-api new -s "$SESS" --gpu A100
# ... single upload -> unpack -> verify A100 -> run manifest -> pack + sha256 -> download + verify ...
```

Use the full production wrapper in [references/a100-optimization.md](references/a100-optimization.md#4-production-wrapper-template).

For self-contained single-file jobs that need no interactive steps:
```bash
colab --no-public-api run --gpu A100 script.py
```
`colab run` (without `--keep`) automatically releases the VM on exit or error.

## Execution Hygiene

- **Never idle-poll interactively:** Prepare `job.py`, `job_manifest.json`, and all inputs completely locally before running `colab new`.
- **Fail fast on missing GPU:** Assert `A100` in `nvidia-smi` and assert CUDA/OptiX devices in Blender before starting renders or downloads.
- **Keep assets clean & compact:** Write deterministic output paths listed in `outputs.sha256`; avoid saving uncompressed intermediates inside the output archive.
- **Respect VRAM tier (40GB vs 80GB):** Check `memory.total` at job start and tune batch size/tile budget accordingly (recipes in [references/a100-optimization.md](references/a100-optimization.md)).

## Final Report Format

Always report after teardown:
- **Session & GPU:** `$SESS`, exact `nvidia-smi` name + VRAM (`A100-SXM4-40GB` / `80GB`)
- **Runtime & Stages:** Total wall time and stages completed in the warm batch
- **Deliverables:** Output archive/files + verified local `sha256sum`
- **Units & Teardown:** Balance **before → after**, units consumed, and `0` active assignments confirmed (`0.00/hr`)
