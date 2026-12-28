# AI Skills (Antigravity + Codex)

> **Setting up a second laptop with Gemini / Antigravity?**
> Follow **[SISTER_SETUP.md](./SISTER_SETUP.md)** — an agent-executable onboarding runbook covering Windows (PowerShell / Git Bash), macOS, and Linux, idempotent `GEMINI.md` / `AGENTS.md` rules, safe per-machine auth, and automated PASS/FAIL self-checks.

All **33 Antigravity skills** + `GEMINI.md` and **32 Codex skills** + `AGENTS.md` (strict 1:1 parity across both platforms, with `prompt-enhancer` kept Antigravity-only).

## Highlights (Latest Suite Cleanup & Upgrade)

- **Consolidated & Audited Skill Suite (27 Antigravity / 26 Codex):**
  - Removed 7 redundant or out-of-scope skills (`animate-roblox-characters`, `blender-character-workflow`, `game-feel`, `game-visuals`, `roblox-vfx-animation`, `stylized-niagara-vfx`, `vfx-fx`).
  - Merged `roblox-vfx-animation` into [`roblox-vfx`](./antigravity/skills/roblox-vfx/SKILL.md) (adding R6/R15 `Animator` marker-to-VFX sync in `references/anim-vfx-sync.md`).
  - Merged `game-feel` into [`roblox-animation-audio-feedback`](./antigravity/skills/roblox-animation-audio-feedback/SKILL.md).
  - Kept every `SKILL.md` <= 180 lines with valid YAML frontmatter, zero broken symlinks, and zero broken relative links.
- **Max-ROI A100 Colab Pipeline (`colab-gpu-art`):**
  - Enforces `--no-public-api --gpu A100` (with zero silent T4/L4/V100 or CPU/iGPU fallback).
  - Adds warm-session batching (`job_manifest.json`), single-archive `tar`/`sha256sum` staging & verification, PyTorch TF32/`bfloat16` + Blender 4.3 CUDA/OptiX recipes, and `EXIT`-trap zero-idle teardown with before/after unit reporting.
- **Headless Game & Roblox Production Skills:**
  - `roblox-animation`: Headless R15/R6 Blender animation, retargeting, Cycles QA renders, and Colab A100 motion pipelines (`HY-Motion-1.0`, `MotionLCM`, `GVHMR`).
  - `roblox-vfx-headless`: Headless Roblox VFX authoring with browser-sim verification, procedural textures, Colab A100 Blender Cycles baking, and `VFXKit` Luau export.
  - `game-3d-modeling`: Colab A100 image/text-to-3D generation (`TRELLIS.2`, `Hunyuan3D-2.1`, `TripoSG`, `Hi3DGen`, `SPAR3D`, `CubePart`), headless Blender retopology/UV/PBR baking, and Roblox `MeshPart` caps.
  - `game-texture-flipbook`: Production 2D sprites, seamless PBR maps, procedural VFX masks, alpha matting, and `4x4`/`8x8` RGBA flipbooks via Colab A100 and local `NumPy`/`Pillow`/`pycairo`.

## Included Skills (`33` Antigravity / `32` Codex)

| Category | Skills |
| --- | --- |
| **Roblox Slap R15 Cutscene Suite** | `anime-ref-director`, `r15-lune-poser`, `roblox-slap-cutscene`, `roblox-slap-playtest`, `roblox-slap-sfx`, `roblox-slap-vfx` |
| **Colab & 3D / VFX / Textures** | `colab-gpu-art`, `game-3d-modeling`, `game-texture-flipbook`, `roblox-animation`, `roblox-sharp-vfx`, `roblox-vfx`, `roblox-vfx-headless` |
| **Roblox Engineering & Audio** | `roblox-animation-audio-feedback`, `roblox-architecture`, `roblox-audio`, `roblox-characters-animation`, `roblox-code-review`, `roblox-combat-systems`, `roblox-cutscene`, `roblox-data-stores`, `roblox-luau`, `roblox-networking`, `roblox-performance`, `roblox-security`, `roblox-sfx`, `roblox-testing`, `roblox-tooling` |
| **Workflow & Engineering Hygiene** | `requesting-code-review`, `systematic-debugging`, `verification-before-completion`, `writing-plans` |
| **Antigravity-Only** | `prompt-enhancer` (paired with `GEMINI.md` Neon Prompt Enhancer rule) |

## Quick Install

- **Second laptop (Windows / macOS / Linux, step-by-step for your AI agent):** see **[SISTER_SETUP.md](./SISTER_SETUP.md)**.
- **One-command fresh install (Linux / macOS):**

```bash
git clone --depth 1 https://github.com/Perseus-33/skills.git && bash skills/install.sh
```

To update later:

```bash
cd skills && git pull && bash install.sh
```
