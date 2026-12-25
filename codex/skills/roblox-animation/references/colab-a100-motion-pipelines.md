# Colab A100 Headless Motion Pipelines & Visual QA Gate

Use Google Colab **A100 ONLY** (`--gpu A100`) via `colab --no-public-api` for heavy neural motion generation (`HY-Motion-1.0`, `MotionLCM`), video-to-mocap (`GVHMR`), and multi-view Cycles CUDA QA renders.

> **Hard GPU Policy:** Always allocate **`--gpu A100`**. Never select, recommend, or silently fall back to weaker GPU tiers or weak local CPU/iGPU rendering without explicit user approval. If A100 capacity or Colab auth fails, stop and ask the user.

## 1. Colab A100 Lifecycle (`colab --no-public-api`)

1. **Preflight (0 units):** Check included balance and existing sessions (never stop sessions you did not create).
   ```bash
   colab --no-public-api usage
   colab --no-public-api sessions
   ```
2. **Stage minimal inputs locally:** Include only the exact scripts, prompts/video, rig `.blend`, and helper modules needed. Never upload `.env`, tokens, credentials, or the whole Git repository.
3. **Allocate A100, verify CUDA, execute, retrieve, checksum, stop:**
   ```bash
   SESS="rbx-anim-$(date -u +%H%M%S)"
   colab --no-public-api new -s "$SESS" --gpu A100
   colab --no-public-api upload -s "$SESS" ./job_bundle/ /content/"$SESS"/

   colab --no-public-api exec -s "$SESS" -- "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
   colab --no-public-api exec -s "$SESS" -- "cd /content/$SESS && python3 -u run_job.py"

   colab --no-public-api download -s "$SESS" /content/"$SESS"/out.zip ./out.zip
   sha256sum ./out.zip
   ```
4. **Mandatory teardown (always run — even on error or timeout):**
   ```bash
   colab --no-public-api stop -s "$SESS"
   colab --no-public-api sessions
   colab --no-public-api usage
   ```
   Confirm `0` active sessions you created and record exact balance before → after, GPU (`A100`), runtime duration, and output SHA-256. For self-contained single-file jobs, `colab --no-public-api run --gpu A100 script.py` auto-stops the VM when finished (omit `--keep`).

## 2. Text-to-Motion Pipelines (2026)

Generate raw 3D humanoid motion clips from natural-language prompts before retargeting to Roblox R15/R6 (see [retargeting-and-baking.md](retargeting-and-baking.md)).

### A. `Tencent-Hunyuan/HY-Motion-1.0` (Hero / Production Quality)
- **Best for:** Stylized combat strikes, weapon swings, emotes, parkour, complex multi-beat actions requiring high fidelity.
- **Ecosystem integrations:**
  - `ComfyUI-HY-Motion1` for batched prompt-to-motion graph workflows.
  - `hy-motion-fbx-exporter` to convert generated SMPL/skeleton outputs directly into rigged `.fbx` clips ready for headless Blender retargeting.
- **Remote execution checklist:**
  - Clone/install pinned commit inside `/content/$SESS/deps/` and verify Hugging Face / checkpoint availability (never commit tokens).
  - Verify upstream CLI/node flags against the repo README before invoking, since model revisions evolve.
  - Prompt with **concrete biomechanics + direction + ending pose** (e.g., *"right-handed straight cross punch, pivots hips and shoulders 45 degrees, steps forward with left foot, snaps back to boxing guard"*), not vague adjectives.
  - Request durations matching Roblox game timing (combat **0.5–1.2 s** raw before trimming/speed-ramping to **0.3–0.7 s** at 30 FPS).
  - Export raw `.npz` / `.bvh` / `.fbx` plus a JSON manifest storing prompt, seed, FPS, frame count, and checkpoint SHA/revision.

### B. `MotionLCM` (Fast Latent Consistency Prototyping)
- **Best for:** Rapid ideation, blocking locomotion variations, or batch-generating candidate takes in seconds on A100.
- **Workflow:** Generate 4–8 prompt/seed candidates at 20–30 FPS, run cheap numeric checks (root drift, hip height, peak velocity, foot contact), discard weak takes, and either polish the winner or re-generate hero quality with `HY-Motion-1.0`.
- **Output:** Standard SMPL/AMASS or HumanML3D 3D joint positions/rotations converted to `.bvh`/`.fbx` before retargeting.

## 3. Video-to-MoCap: `zju3dv/GVHMR`

Use **`zju3dv/GVHMR`** (Gravity-View Human Motion Recovery) when adapting reference videos, martial-arts footage, or actor recordings into Roblox animations.

- **Why GVHMR over camera-space estimators:** Standard per-frame estimators recover pose in camera space, introducing horizon tilt, floating, camera drift, and severe foot-skate whenever the camera pans or tracks. **GVHMR** recovers SMPL motion in a **world-grounded Gravity-View coordinate system**, preserving true vertical gravity, global translation, and grounded stance contacts.
- **Input video guidelines:**
  - Single clearly visible subject; avoid heavy occlusion and fast strobe blur.
  - Trim to the exact action + 0.5 s padding before/after; resample to **30 FPS** locally via `ffmpeg -i raw.mp4 -vf fps=30 -c:v libx264 -crf 18 clip_30fps.mp4`.
  - Keep camera steady when possible, though GVHMR handles moving/handheld cameras far better than camera-space models (verify ground-plane alignment after export).
- **Expected artifacts:**
  - World-grounded SMPL params (`.pt`/`.npz`: `global_orient`, `body_pose`, `transl`, `betas` — check exact key names in the installed GVHMR version).
  - Convert SMPL sequence → `.bvh` or `.fbx` (or directly apply rotations via headless Blender script) with **30 FPS**, then run IK foot-locking + hip-height clamping per [retargeting-and-baking.md](retargeting-and-baking.md).
- **Reference QA rule:** Keep a few trimmed frames from the source video to build a **video vs rendered contact sheet** side-by-side comparison. Check weapon/prop orientation separately per Step 3 of [headless-workflow.md](headless-workflow.md).

## 4. Visual QA Gate: 2-View Cycles CUDA on Colab A100

Before importing ANY generated or retargeted clip into Roblox Studio, render a mandatory **2-view (front + 3/4) plain-grey dummy QA pass** using Blender Cycles CUDA on **Colab A100**.

### Remote Cycles CUDA Snippet (Assert GPU Active)
```python
import bpy

scene = bpy.context.scene
scene.render.engine = "CYCLES"
prefs = bpy.context.preferences.addons["cycles"].preferences
prefs.compute_device_type = "CUDA"
prefs.get_devices()
cuda_devices = [d for d in prefs.devices if d.type == "CUDA"]
assert cuda_devices, "No CUDA GPU found in Blender Cycles on A100!"
for d in prefs.devices:
    d.use = (d.type == "CUDA")
scene.cycles.device = "GPU"
scene.cycles.use_denoising = True
scene.cycles.samples = 16  # crisp silhouette QA, fast on A100
print("Cycles CUDA devices:", [d.name for d in cuda_devices])
```

### Mandatory QA Deliverables
1. **Two fixed cameras framed on full animation bounds** (`margin=1.10`):
   - **Front** (catches symmetry, torso lean, leg crossing, weapon centerline).
   - **3/4** (catches punch reach, kick height, depth, elbow/knee silhouette, foot-skate).
   - Render plain neutral grey (`"plain": true` or override material) against a high-contrast dark/mid-grey ground grid at `y = 0` so grounding/floating/penetration is instantly obvious.
2. **Annotated Pillow Contact Sheet (`qa_contact_sheet.png`):**
   - Tile Front (top or left) and 3/4 (bottom or right) sampled evenly across key beats or every 2nd frame.
   - Annotate header with: clip name, source pipeline (`HY-Motion-1.0` / `MotionLCM` / `GVHMR` / `JSON`), FPS (`30`), frame count/duration, GPU (`A100`), foot-slip max, min foot Y.
   - Label each cell with `fXX | t=0.XXs | FRONT/3Q`.
3. **30 FPS Animated GIF (`qa_preview.gif`):**
   - Side-by-side Front + 3/4 hstack encoded with `palettegen=stats_mode=diff` + `paletteuse=dither=bayer:bayer_scale=3` at `30 FPS`.
   - Pull frames back out of the **finished GIF itself** to verify no dropped/corrupt frames or palette flicker.

### Pass Criteria Before Studio Import
- No rest-pose lock, no detached limbs, no IK roll snap/flip, no sudden 1-frame pop.
- Grounded stance feet sit cleanly on the `y = 0` grid with no visible sliding or sinking.
- Clear silhouette at anticipation, contact, and follow-through; weapon `_intent` matches visually.
- For R6 moves, confirm pose strength and limb slides match [r6-force.md](r6-force.md) and community baseline.
- Package `qa_contact_sheet.png`, `qa_preview.gif`, baked `.fbx` / `.rbxanim` / JSON spec, and `manifest.json` (with SHA-256) before stopping the A100 runtime.
