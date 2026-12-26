---
name: roblox-sharp-vfx
description: Crafts slick, razor-sharp modern Roblox Battlegrounds & anime VFX (TSB / Jujutsu Shenanigans / shonen edit quality) — eliminating chunky untextured Beam rectangles, fat cartoon lightning, 2012 legacy spark blobs, and opaque primitive spheres. Enforces Big/Medium/Micro scale hierarchy, fractal midpoint-displaced tapered lightning filaments (0.02–0.08 studs), VelocityParallel needle sparks, scrolling alpha-masked VFX textures, Blender-sculpted UV-scrolling VFX MeshParts, and sharp Cycles preview shaders on Colab A100. Trigger whenever VFX looks chunky, thick, blocky, plastic, or flat, or when designing high-impact anime lightning, slashes, beams, impacts, and victory cinematics. Do NOT use for basic Studio mobile fill-rate docs (roblox-vfx), browser-sim harvesting (roblox-vfx-headless), or generic PBR texture/material synthesis (game-texture-flipbook).
---

# Slick & Sharp Roblox Battlegrounds VFX Craft

Eliminates chunky, flat, cartoon-looking VFX by enforcing **modern Battlegrounds / shonen anime visual sharpness** across Roblox Studio Luau modules, procedural RGBA VFX textures, custom Blender VFX meshes, and Cycles preview renders.

## The 6 Anti-Chunky Non-Negotiables

1. **NEVER use bare untextured `Beam` quads (`Beam.Texture == ""` is BANNED for hero FX):**
   - Untextured beams render as flat, blocky MS-Paint rectangles. Every lightning bolt, crescent slash, wind ribbon, and energy tether MUST use a crisp alpha-feathered scrolling texture (`TextureSpeed = 3–10`, `TextureMode = Wrap` or `Stretch`, `LightEmission = 1`, `LightInfluence = 0`, HDR `Brightness = 6–15`).
2. **NEVER use legacy 2012 Roblox particle blobs (`sparkles_main.dds` / `smoke_main.dds`) on hero effects:**
   - Replace with dedicated straight-alpha RGBA textures (1–3 px blinding white core + exponential colored glow falloff + RGB edge dilation, zero black halos).
3. **Enforce Big / Medium / Micro Scale Hierarchy (Razor Filaments, Not Fat Pipes):**
   - **Primary core arcs:** `0.04–0.09` studs width, **16–24 midpoint-displaced fractal segments**, tapering smoothly to **`0.00` needle tips** (never 5–8 blunt 0.30-stud zig-zags!).
   - **Capillary sub-forks:** `0.015–0.035` studs width, 3–6 jagged branches per primary bolt, snapping cleanly at **24–30 Hz** (`math.floor(age * 24)` seed step) with 1–2 frame persistence.
   - **Core + Feathered Sheath + Ink Accent:** 1 razor blinding white core (`#FFFFFF`, `Brightness = 10–15`) + 1 translucent feathered chromatic sheath (`Transparency = 0.40–0.70`, `1.8–2.4×` core width) + optional hair-thin obsidian ink contrast stroke (`#090C12`, `0.02–0.04` studs, `LightEmission = 0`).
4. **Sparks MUST Be Razor Needles (`VelocityParallel` + `Squash`):**
   - Set `Orientation = Enum.ParticleOrientation.VelocityParallel`, `Squash = NumberSequence.new(1.6, 2.8)`, tight `Size = 0.08–0.32` studs, explosive initial `Speed = 28–75`, high `Drag = 4–8`, and punchy `Lifetime = 0.12–0.35s`.
5. **Sculpt Custom VFX MeshParts Instead of Primitive Spheres/Cylinders:**
   - Author tapered hollow shock-cones, curved crescent slash ribbons with flowing `0..1` UVs, faceted crater rims, and jagged wind-vortex cones in headless Blender (`bpy`), driven by UV-scrolling alpha dissolve.
6. **Cycles Preview Parity (Strict Colab A100 Policy):**
   - Run all Blender 4.3 Cycles CUDA renders via `colab --no-public-api --gpu A100` (never fall back to T4/L4/V100 without explicit user approval).
   - **Never** render smoke as opaque grey matte balls or lightning as blunt 0.20-stud cylinders: use midpoint-displaced fractal tapered curves (`r = 0.012–0.042` tapering to `0.002` needles + capillary forks), Fresnel edge-faded plasma shells, and alpha-faded wispy noise cards/volumes.

## Sharpness Width & Segment Budget Reference

| VFX Element | Chunky Mistake (Avoid) | Slick & Sharp Target (Use) |
| :--- | :--- | :--- |
| **Hero Lightning Bolt** | 5–8 segments, `0.25–0.45` stud blunt width | **16–24 fractal segments**, `0.04–0.08` stud core tapering to `0.00` needle + `0.14` feathered halo |
| **Capillary Sub-Forks** | Missing or same width as main bolt | **8–14 segments**, `0.015–0.03` studs, 3–6 forks/bolt, 24 Hz jitter |
| **Sky Pillar / Beam Core** | Solid opaque 3-stud flat cylinder | Razor `0.45–0.75` stud HDR core + Fresnel/scrolling plasma sheath + spiral `0.03–0.06` stud wrap filaments |
| **Floor Fissure Cracks** | Fat `0.25`-stud neon pipes sitting on floor | Sharp tapered fractal veins (`0.08` base → `0.00` tip), recessed dark ink border + hot molten interior glow |
| **Impact Sparks** | Round `sparkles_main.dds` floating dots | `VelocityParallel`, `Squash = 1.8–2.6`, razor needle texture, `0.15–0.30s` lifetime, `Drag = 5` |
| **Dust / Smoke Plumes** | Opaque round spheres or dense white fog | Translucent stylized wispy alpha-noise plumes (`Transparency 0.45→1.0`), short burst, low fill-rate overdraw |

## Quick Execution Checklist

1. **Audit for Chunky Anti-Patterns:** Grep target Luau VFX for `Beam.Texture == ""` (missing texture), `sparkles_main.dds`, `smoke_main.dds`, `Width0 > 0.18` on lightning, `Segments < 10`, or `Enum.PartType.Ball` smoke.
2. **Generate Sharp RGBA Textures (Local CPU `NumPy`/`Pillow`):** Build razor filament, needle spark, scrolling streak, and fissure masks with straight-alpha RGB dilation (`BLEED >= 4`) — see [references/procedural-sharp-textures-and-meshes.md](references/procedural-sharp-textures-and-meshes.md).
3. **Wire Fractal Tapered Luau VFX:** Implement midpoint-displaced bolts + capillary sub-forks + `VelocityParallel` needle sparks + mobile `qualityScale()` + zero-leak `unbind()` — see [references/fractal-lightning-and-beams.md](references/fractal-lightning-and-beams.md).
4. **Verify Visually (Zero Blind Shipping):** Inspect both the RGBA textures over `#161722`/`#808080`/`#EAEAEA` (zero dark halos) AND the rendered contact sheets (confirm razor silhouettes, crisp white-hot cores, delicate micro-forks, and zero plastic blobs).

## Reference Index

- [references/fractal-lightning-and-beams.md](references/fractal-lightning-and-beams.md) — Midpoint-displacement fractal lightning + capillary fork Luau module pattern, textured scrolling `Beam` builder, `VelocityParallel` needle spark emitter, and anti-chunky audit checklist.
- [references/procedural-sharp-textures-and-meshes.md](references/procedural-sharp-textures-and-meshes.md) — Deterministic `NumPy`/`Pillow` sharp RGBA VFX texture generators (`lightning_filament`, `needle_spark`, `energy_streak`, `razor_shock_ring`), Blender `bpy` tapered shock-cone & crescent slash mesh recipes, and sharp Cycles CUDA Fresnel/fractal shaders for Colab A100.
