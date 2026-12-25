# AI Skills (Antigravity + Codex)

All **33 Antigravity skills** + `GEMINI.md` and **32 Codex skills** + `AGENTS.md` (including Roblox VFX, animation, cutscene, game-feel, SFX, Blender, strict Colab A100 policy, and the Antigravity-only Neon `prompt-enhancer`).

## Highlights (Latest Suite Update)

- **Headless Game & Roblox Production Skills:**
  - `roblox-animation`: Headless R15/R6 Blender animation, retargeting, Cycles QA renders, and Colab A100 motion pipelines (`HY-Motion-1.0`, `MotionLCM`, `GVHMR`).
  - `roblox-vfx-headless`: Headless Roblox VFX authoring with browser-sim verification, procedural textures, Colab A100 Blender Cycles baking, and `VFXKit` Luau export (with `roblox-vfx-headless` collision fixed so it cleanly coexists alongside `roblox-vfx`).
  - `game-3d-modeling`: Colab A100 image/text-to-3D generation (`TRELLIS.2`, `Hunyuan3D-2.1`, `TripoSG`, `Hi3DGen`, `SPAR3D`, `CubePart`), headless Blender retopology/UV/PBR baking, and Roblox `MeshPart` caps.
  - `game-texture-flipbook`: Production 2D sprites, seamless PBR maps, procedural VFX masks, alpha matting, and `4x4`/`8x8` RGBA flipbooks via Colab A100 and local `NumPy`/`Pillow`/`pycairo`.
- **Strict Colab A100 Policy (`colab-gpu-art`):** Enforces `--gpu A100` across all Colab rendering, 3D, texture, and motion jobs with no silent T4/L4/V100 fallback.

## One-Command Install (Linux)

```bash
git clone --depth 1 https://github.com/Perseus-33/skills.git && bash skills/install.sh
```

To update later:
```bash
cd skills && git pull && bash install.sh
```
