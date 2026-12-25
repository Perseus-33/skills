---
name: roblox-animation
description: Authors, generates, retargets, verifies, and exports headless Roblox R15 and R6 character animations from JSON pose specs, rigged GLBs, text-to-motion (HY-Motion-1.0, MotionLCM), or video-to-mocap (GVHMR) using Blender CLI and Colab A100 Cycles QA renders (2-view contact sheets and 30 FPS GIFs). Use when automating punches, combos, walks, runs, emotes, idles, or weapon swings without opening Blender's UI; fixing detached, popping, flipping, or skating limbs; extracting GLB clips; adding R6 combat slides or smear frames; or converting R15 to R6. Do NOT use for interactive Blender MCP posing (`animate-roblox-characters`), Studio Luau `Animator`/`Humanoid` playback (`roblox-characters-animation`), or mesh rigging/skinning (`blender-character-workflow`).
---

# Roblox Animation (Headless + Colab A100 Motion Pipelines)

> **First run on this machine?** Check `LOCAL.md` (copy from `LOCAL.template.md` if missing) for rig `.blend`, Blender, `ffmpeg`, Rojo, and upload env var names. Never store secrets in files.

Author animations as **data** (JSON pose specs, extracted GLB channels, or neural motion outputs), retarget/bake headlessly to **30 FPS FK Actions**, verify visually via **2-view contact sheets + 30 FPS GIF**, and prove playback on **Roblox's real R6/R15 rig in Studio**.

## Core Non-Negotiables

1. **Rest-Pose Action Trap:** Most Roblox `.blend` rigs store their rest pose in an active Action re-evaluated during render. Setting pose values directly fools numeric probes while rendering rest pose; clearing the Action collapses limbs into the torso. **Always insert keyframes into that same Action** (see [references/traps.md](references/traps.md), traps 1–49).
2. **Author & Export in FK (Flip `*_IK_FK = 0.0`):** Roblox `KeyframeSequence` is a per-joint `Motor6D` rotation tree. Position-only IK leaves limb roll free and branch-hops. Rigs ship in IK mode (`1.0`); key `ARM_IK_FK.L/R = 0.0` and `LEG_IK_FK.L/R = 0.0` at frame 0 before posing or baking.
3. **Colab A100 ONLY GPU Policy:** Heavy neural motion (`HY-Motion-1.0`, `MotionLCM`, `GVHMR`) and Cycles CUDA QA renders run via `colab --no-public-api ... --gpu A100`. **NEVER select or fall back to weaker GPU tiers or weak local CPU/iGPU rendering without explicit user approval.** Always stop your exact session and verify balance before/after.
4. **Real-Rig Studio Proof:** Blender renders verify specs, never final appearance. Judge final clips on Roblox's actual R6/R15 dummy (`Players:CreateHumanoidModelFromDescription`), never a box replica. Record review takes with one fixed camera.
5. **Visual QA Gate Before Studio Import:** Inspect the **2-view (front + 3/4) plain-grey Cycles CUDA contact sheet and finished 30 FPS GIF itself** — never trust exit code 0 or source PNGs alone. Never relax a tolerance to turn a red check green.
6. **Prop Research First:** Before keying any weapon/tool clip, verify real-world grip/carry and record `_intent` in the spec so the sheet is judged against reality (not circularly against your own wrong spec).

## Choose Your Pipeline

| Source | Primary Route | Reference |
|---|---|---|
| Hand-authored JSON pose spec (punches, kicks, emotes, guards) | Calibrate → JSON FK spec → `scripts/anim_render.py` → `scripts/to_roblox.py` | [references/headless-workflow.md](references/headless-workflow.md) |
| **Text-to-Motion** (`HY-Motion-1.0` / `ComfyUI-HY-Motion1` / `hy-motion-fbx-exporter`, `MotionLCM`) | Generate on **Colab A100** → retarget + foot-lock + 30 FPS bake → A100 QA gate | [references/colab-a100-motion-pipelines.md](references/colab-a100-motion-pipelines.md) |
| **Video-to-MoCap** (`zju3dv/GVHMR`) | World-grounded Gravity-View SMPL recovery on **Colab A100** (prevents camera drift & foot-skate) → retarget + bake → A100 QA gate | [references/colab-a100-motion-pipelines.md](references/colab-a100-motion-pipelines.md) |
| Rigged GLB with built-in clips (e.g., Meshy) | `scripts/glb_clips.py` → `scripts/upload_animation.py` (new sparse clips: `scripts/bone_clip.py`) | [references/headless-workflow.md](references/headless-workflow.md) |
| Retarget / R15→R6 / FBX or `.rbxanim` bake | `blender -b rig.blend -P ...` → IK foot-lock + hip clamp → `nla.bake` → `.rbxanim` / FBX | [references/retargeting-and-baking.md](references/retargeting-and-baking.md) |

## Quick Commands

### 1. Calibrate & Preview a JSON FK Spec (Local CLI)
```bash
blender --background <rig>.blend --enable-autoexec --python scripts/calibrate_rig.py
blender --background <rig>.blend --enable-autoexec --python scripts/sweep_control.py -- FK_UpperLeg.R:rot TORSO:rot
blender --background <rig>.blend --enable-autoexec --python scripts/anim_render.py -- spec.json out/
```
Author at **30 FPS** (combat **0.3–0.7 s**, 5 beats: idle → anticipation → contact → follow-through → recovery), `"plain": true`, `"ease": "in"` into contact / `"out"` to settle. Start from [references/pose-recipes.md](references/pose-recipes.md) and check [references/readability.md](references/readability.md).

### 2. Colab A100 Generation & 2-View Cycles CUDA QA Gate
```bash
colab --no-public-api usage && colab --no-public-api sessions
SESS="rbx-anim-$(date -u +%H%M%S)"
colab --no-public-api new -s "$SESS" --gpu A100
colab --no-public-api upload -s "$SESS" ./job_bundle/ /content/"$SESS"/
colab --no-public-api exec -s "$SESS" -- "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
colab --no-public-api exec -s "$SESS" -- "cd /content/$SESS && python3 -u run_job.py"
colab --no-public-api download -s "$SESS" /content/"$SESS"/out.zip ./out.zip && sha256sum ./out.zip
colab --no-public-api stop -s "$SESS" && colab --no-public-api sessions && colab --no-public-api usage
```
Deliverables before Studio import: **front + 3/4 plain-grey Cycles CUDA renders → annotated Pillow contact sheet + 30 FPS GIF**.

### 3. Retarget, Bake (30 FPS) & Export
- Headless Blender: `blender -b rig.blend --enable-autoexec -P retarget_bake.py -- ...`
- Apply **IK foot-locking** during grounded stance + **hip-height clamping** (no floor sink, preserve run flight frames).
- Bake with `bpy.ops.nla.bake(..., visual_keying=True, clear_constraints=True, clean_curves=False, bake_types={'POSE'})`.
- **FBX:** `apply_scale_options='FBX_SCALE_UNITS'`, `bake_anim_simplify_factor=0.0`, `bake_anim_force_startend_keying=True`, `add_leaf_bones=False`.
- **`.rbxanim` / Luau `KeyframeSequence`:**
  ```bash
  blender --background <rig>.blend --enable-autoexec --python scripts/rbx_axis_check.py -- spec.json --mid
  python scripts/to_roblox.py kick.json punch.json > build.lua
  ```
  Run `build.lua` in Studio (verify exact loaded duration), test session-locally via `KeyframeSequenceProvider:RegisterKeyframeSequence(seq)` (bare ContentId string), or publish headlessly via `scripts/luau/dump_kfs.luau` + `scripts/upload_animation.py` (`scripts/anim_group_upload.py` for groups). Note: `scripts/r15_export.py` needs unshipped `_lt_world` annotations — prefer `to_roblox.py` → dump → `upload_animation.py`.

## R6, Locomotion, Smear Frames & Priority Rules

- **R15 vs R6:** Prefer R15 (dedicated elbows/knees). On R6 (rigid blocks), use `Pose.CFrame` socket **slides** (`pos` field in `scripts/r6_joint.py`; arm ≤ ~1.0 stud, leg ≤ ~1.5 stud), torso turn 40°+, pelvis ~35% of torso twist so legs never cross. Always measure 3+ free Creator Store R6 clips on the real rig before keying. Check custom-mesh Motor6D C0/C1 via `scripts/r6_clip.py` and emit Luau with `scripts/r6_luau.py`. Details: [references/r6-force.md](references/r6-force.md) and `references/r6show/Engine.luau`.
- **Walks & Runs:** Read [references/locomotion.md](references/locomotion.md) (run bounce vs walk vault, breaking stiffness, community R6 recipe, 4 numeric checks).
- **Smear Frames (optional, R6):** 1/30 s ViewportFrame strip stacks driven by a `Smear` marker (thrust streak, sweep ghosts+arcs, hit teeth). See [references/smear-frames.md](references/smear-frames.md) and [references/SmearFX.luau](references/SmearFX.luau).
- **Priority Masking:** Default `Animate` plays at `Core`; a full-body idle at `Idle`+ freezes legs while walking. Keep idles at `Core`, omit legs, or author walk/run at `Movement`. See [references/runtime.md](references/runtime.md).

## Key Existing Scripts (`scripts/`)

| Script | Purpose |
|---|---|
| `calibrate_rig.py`, `sweep_control.py`, `fk_probe.py`, `probe_bone.py`, `fk_crouch.py` | Rig inspection, IK/FK state, axis sweeps, FK probes |
| `anim_render.py` | Headless JSON-spec render into active Action with integrity asserts |
| `rbx_axis_check.py`, `to_roblox.py` | Blender↔Roblox rotation parity proof & Luau `KeyframeSequence` builder |
| `r6_joint.py`, `r6_clip.py`, `r6_luau.py` | R15→R6 / Motor6D C0/C1 joint-space authoring, numeric checks, Luau emitter |
| `glb_clips.py`, `bone_clip.py` | Extract GLB animation channels & author sparse creature clips |
| `luau/dump_kfs.luau`, `upload_animation.py`, `anim_group_upload.py` | Dump, Rojo-build `.rbxm`, and Open Cloud upload |

## Reference Map

- [references/headless-workflow.md](references/headless-workflow.md) — Spec schema, prop research table, rendering, GLB clips, R15/R6, Studio export, caveats.
- [references/colab-a100-motion-pipelines.md](references/colab-a100-motion-pipelines.md) — Colab A100 lifecycle, `HY-Motion-1.0`, `MotionLCM`, `GVHMR`, 2-view Cycles CUDA QA gate.
- [references/retargeting-and-baking.md](references/retargeting-and-baking.md) — Coordinate normalization, bone maps, IK foot-locking, hip clamping, 30 FPS bake, R15→R6, FBX/`.rbxanim`.
- [references/pose-recipes.md](references/pose-recipes.md) & [references/readability.md](references/readability.md) — Combat angles, timing, silhouette checks.
- [references/r6-force.md](references/r6-force.md) & [references/r6show/Engine.luau](references/r6show/Engine.luau) — R6 slide mechanics, combat force & community baselines.
- [references/locomotion.md](references/locomotion.md) — Walk/run gait mechanics & numeric checks.
- [references/smear-frames.md](references/smear-frames.md) — Optional R6 anime smear module & examples.
- [references/runtime.md](references/runtime.md) — Live-game playback notes & [references/studio-binder.lua](references/studio-binder.lua).
- [references/traps.md](references/traps.md) — 49 known Blender/Roblox animation traps (includes `AnimationConstraint`, no `Quad` easing, custom-rig traps 44–48).
