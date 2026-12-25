---
name: game-3d-modeling
description: Generates and optimizes production game-ready 3D props, weapons, accessories, and modular hard-surface or organic assets via Colab A100 image-to-3D and text-to-3D synthesis, headless Blender retopology, UV unwrapping, Cycles PBR baking, and Roblox MeshPart/SurfaceAppearance validation. Use when creating 3D meshes from concept art or text, running TRELLIS.2, Hunyuan3D-2.1, TripoSG, Hi3DGen, SPAR3D, or CubePart on A100, converting raw AI .glb sculpts to clean low-poly game assets, baking OpenGL normal/AO/roughness/albedo maps, or fixing Roblox triangle/collision/scale caps. Do NOT use for character rigging/skinning/weights (`blender-character-workflow`), skeletal animation (`roblox-animation`), or 2D textures/flipbooks (`game-texture-flipbook`).
---

# Game 3D Modeling (Colab A100 → Blender → Roblox)

Production pipeline for turning concept images or text prompts into clean, PBR-baked, engine-ready Roblox `MeshPart` assets. **Every GPU step runs strictly on Google Colab A100 (`--gpu A100`, 40 GB or 80 GB VRAM)** via `colab --no-public-api`.

## Non-Negotiable Rules

1. **Colab A100 only:** Allocate every remote GPU runtime with `--gpu A100`. Stop and report if A100 capacity or compute balance is unavailable; never fall back to weaker GPUs or local CPU/iGPU Cycles rendering.
2. **Treat AI `.glb` outputs as high-poly sculpts:** Never ship raw marching-cubes, O-Voxel, or dense diffusion meshes straight into Roblox. Every generated asset must pass the headless Blender High-to-Low bridge before export.
3. **Always stop your named session:** Verify SHA-256 checksums, download deliverables, call `colab --no-public-api stop -s "$SESS"`, and confirm `0` active assignments and before/after compute units.
4. **Roblox contracts first:** Every exported `MeshPart` must satisfy `<= 20,000` tris (tighter per-asset targets below), watertight manifold geometry for `PreciseConvexDecomposition`, stud scale (`1 stud ≈ 0.28 m`), and 4-map `SurfaceAppearance` PBR (`<= 1024x1024`, OpenGL `+Y` normal).
5. **Boundaries:** Hand off rigging/skinning/weights to `blender-character-workflow`, skeletal clips to `roblox-animation`, and standalone 2D textures/sprite sheets/flipbooks to `game-texture-flipbook`.

## End-to-End Pipeline

```text
Concept PNG / Prompt
  │
  ▼  1. A100 Synthesis        → references/a100-3d-generation.md
Raw High-Poly .glb (+ optional delit PBR)
  │
  ▼  2. Headless Blender      → references/headless-retopo-bake.md
Cleanup → Apply Transforms → Pivot → Retopo/Decimate + LODs
  → Non-Overlapping UVs → Cycles A100 CUDA Cage Bake (4 maps)
  │
  ▼  3. Engine Gate & QA      → references/roblox-meshpart-caps.md
Tri/Manifold/Scale Check → Export FBX/GLB + PBR → A100 Cycles Turnaround
```

## Quick Model Routing (A100)

| Need | Primary Model | Output |
|---|---|---|
| Hero props & stylized assets with full PBR | `microsoft/TRELLIS.2-4B` | O-Voxel mesh + full PBR maps |
| Delit albedo + PBR repaint / multi-view fidelity | `tencent/Hunyuan3D-2.1` (`hunyuan3d-paintpbr-v2-1`) | Watertight shape + delit PBR |
| Crisp hard-surface weapons, armor, sci-fi bevels | `VAST-AI/TripoSG` or `bytedance/Hi3DGen` | Sharp normal-bridged SDF geometry |
| Fast iteration / point-cloud structural completeness | `stabilityai/stable-point-aware-3d` (`SPAR3D`) | Complete backside mesh + texture |
| Modular, separately scriptable/animated sub-parts | `Roblox/cube` (`CubePart`) | Semantically segmented sub-meshes |

See [a100-3d-generation.md](references/a100-3d-generation.md) for VRAM profiles, prebuilt wheel setup, and Colab A100 commands.

## Quick Roblox Asset Targets

| Asset Class | Target Tris | Max Tris | Collision Fidelity | Max PBR Res |
|---|---|---|---|---|
| Modular kit / prop | 500–3,000 | 10,000 | `Box` / `Hull` | `512`–`1024` |
| Rigid accessory / tool | 800–3,500 | 4,000 | `Box` / `Hull` | `512`–`1024` |
| Hero weapon / centerpiece | 2,000–10,000 | 20,000 | `PreciseConvexDecomposition` | `1024` |
| Hard engine cap (`MeshPart`) | — | **20,000** | Watertight manifold required | **1024** |

## Colab A100 Job Lifecycle

```bash
# 1. Preflight (0 units)
colab --no-public-api usage
colab --no-public-api sessions

# 2. Allocate A100 session & upload minimal job bundle
SESS="g3d-a100-$(date -u +%H%M%S)"
colab --no-public-api new -s "$SESS" --gpu A100
colab --no-public-api upload -s "$SESS" ./job_bundle/ /content/"$SESS"/

# 3. Verify A100 CUDA, run generation + headless Blender retopo/bake/QA
colab --no-public-api exec -s "$SESS" -- "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader"
colab --no-public-api exec -s "$SESS" -- "cd /content/$SESS && python3 -u run_pipeline.py"

# 4. Download & verify checksum BEFORE stopping
colab --no-public-api download -s "$SESS" /content/"$SESS"/deliverables.zip ./deliverables.zip
sha256sum ./deliverables.zip

# 5. Mandatory teardown (even on failure)
colab --no-public-api stop -s "$SESS"
colab --no-public-api sessions
colab --no-public-api usage
```

For single-file unattended jobs, `colab --no-public-api run --gpu A100 script.py` auto-stops the VM on exit or error.

## Reference Guides

- [a100-3d-generation.md](references/a100-3d-generation.md) — Open-source model routing, A100 40 GB / 80 GB sizing, `flash-attn` / `spconv-cu124` / `nvdiffrast` build pitfall fixes, and preprocessing.
- [headless-retopo-bake.md](references/headless-retopo-bake.md) — `trimesh`/`pymeshlab` cleanup, transform/pivot hygiene, organic vs. hard-surface retopo & LODs, `xatlas`/`smart_project` UVs, and Cycles A100 CUDA `selected_to_active` cage baking.
- [roblox-meshpart-caps.md](references/roblox-meshpart-caps.md) — Hard engine budgets, watertight collision checks, `SurfaceAppearance` 4-map contract, stud conversion (`1 stud ≈ 0.28 m`), and multi-angle A100 Cycles turnaround QA gate.

## Definition of Done

1. Raw AI sculpt archived separately from optimized game mesh (never uploaded as final asset).
2. Clean low-poly mesh + optional LODs have applied scale/rotation (`1,1,1` / `0,0,0`), bottom or grip-aligned pivot, outward normals, and verified manifold check.
3. Four PBR maps (`ColorMap`, `NormalMap` OpenGL `+Y`, `RoughnessMap`, `MetalnessMap`) baked via cage with no black artifacts, seams, or baked lighting.
4. Automated budget check passes (`<= 20,000` tris hard cap and class target, `<= 1024x1024` textures, accurate stud bounding box).
5. Multi-angle A100 Cycles QA turnaround sheet (front/back/left/right/3-quarter/top + wireframe overlay) inspected and archived alongside SHA-256 checksums.
6. Colab A100 session confirmed stopped with compute units before/after reported.
