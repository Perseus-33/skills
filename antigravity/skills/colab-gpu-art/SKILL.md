---
name: colab-gpu-art
description: Operate the owner's included Google AI Pro Colab GPU compute units via `colab --no-public-api` for Blender 4.3.2 Cycles CUDA rendering, 3D modeling, animation, map lighting, VFX flipbook generation, and image-to-3D jobs. Use before ANY graphics, 3D, VFX, animation, or render task.
---

# Colab GPU Art Pipeline (Google AI Pro Included Units)

## Hard Rules (Non-Negotiable)
1. **Always use included Google AI Pro Colab units** for 3D modeling renders, Cycles baking/lighting, animation reels, VFX mask/flipbook generation, map lookdev, and GPU mesh generation.
2. **Never silently fall back to local Intel UHD 620 rendering.** If Colab access or capacity fails, stop and ask the owner before running heavy local graphics. Keep Roblox Studio playtests, Rojo builds, and Luau integration local.
3. **Never buy units, enable paid billing, or exceed the included balance.** Never expose credentials or commit auth/keyring files.
4. **Always use `--no-public-api`** on this machine (proven working on CLI 0.8.1).
5. **Always stop the exact named runtime you created**, even on error or timeout, and report exact before/after compute units.

## Standard GPU Job Lifecycle

### 1. Preflight (Always First — 0 Units)
```bash
colab --no-public-api usage
colab --no-public-api sessions
```
Confirm sufficient included balance and check for any unrelated sessions (NEVER touch or stop sessions you did not create).

### 2. Choose the Right GPU
- **`T4` (~1.32 units/hr — Default):** Blender 4.3.2 Cycles CUDA renders, 75-frame animation reels, VFX mask/flipbook sheets, texture baking, lighting strips, reimport checks (`art/day12/job.py`, `EL4CTEO/blender-skills`, `SyphoDev` scripts).
- **`L4` / `A100` (Higher burn rate — Only when justified):** Heavy GPU image-to-3D synthesis (e.g., Hunyuan3D / TripoSR from Nano Banana concepts) or multi-pass high-sample hero turntable renders.

### 3. Prepare Minimal, Original Inputs Locally First
- Stage only the exact Python job scripts, helper modules (`lpm.py`, `inspect_scene.py`, `gate_report.py`, `asset_card.py`), and Nano Banana concept PNGs needed for the run.
- Never upload `.env`, credentials, auth files, or the entire Git repository.
- Use a unique session name and remote scratch directory: `/content/mh12-<unique-suffix>`.

### 4. Allocate, Verify CUDA, Execute, Retrieve, Checksum, Stop
```bash
SESS="mh-art-$(date -u +%H%M%S)"
colab --no-public-api new -s "$SESS" --gpu T4

# Upload only needed job files
colab --no-public-api upload -s "$SESS" ./job_bundle/ /content/"$SESS"/

# Verify GPU & run bounded job (must print Cycles CUDA device + SHA-256 of output archive)
colab --no-public-api exec -s "$SESS" -- "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
colab --no-public-api exec -s "$SESS" -- "cd /content/$SESS && python3 -u job.py master"

# Download deliverables and verify SHA-256 BEFORE stopping
colab --no-public-api download -s "$SESS" /content/"$SESS"/result.zip ./result.zip
sha256sum ./result.zip
```

### 5. Mandatory Teardown & Usage Report (ALWAYS Run — Even on Failure!)
```bash
colab --no-public-api stop -s "$SESS"
colab --no-public-api sessions
colab --no-public-api usage
```
Report to the owner:
- Session name & GPU type
- Remote CUDA confirmation & runtime duration
- Output files + verified SHA-256
- Balance before → after and exact units consumed (`0.00/hr`, `0` active assignments confirmed).

## One-Shot Self-Cleaning Alternative
For self-contained single-file jobs that don't need multi-step interactive debugging:
```bash
colab --no-public-api run --gpu T4 script.py
```
`colab run` (without `--keep`) automatically tears down the VM even if the script errors.

## Blender 4.3.2 CUDA Verification Snippet (Include in Every Remote Render Script)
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
print("Cycles CUDA devices:", [d.name for d in cuda_devices])
```
