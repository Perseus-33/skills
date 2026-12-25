# Roblox `MeshPart` Caps, `SurfaceAppearance` & QA Gate

Every asset leaving the headless Blender bridge must pass these engine limits and visual QA gates before Roblox Studio import.

## 1. Hard Geometry & Budget Caps

| Asset Class | Recommended Target | Hard Cap | Notes |
|---|---|---|---|
| **Any single `MeshPart`** | — | **20,000 tris** | Roblox auto-decimates above 20k tris (~65,535 verts), destroying silhouettes & UVs. Split giant hero props into modular sub-parts instead. |
| **Hero prop / centerpiece / weapon** | **2,000–10,000 tris** | 20,000 tris | Higher only for close-up camera focal assets. |
| **Modular environment kit / static prop** | 500–3,000 tris | 10,000 tris | Prefer trim sheets / shared atlas where many copies spawn. |
| **Rigid accessories / UGC items** | 800–3,500 tris | **4,000 tris** | Strict marketplace cap on rigid accessories. |
| **VFX debris / small pickups** | 100–600 tris | 1,500 tris | Keep draw & instance memory minimal on mobile. |

> Count **triangulated faces**, not quads or n-gons (`sum(len(p.vertices) - 2 for p in mesh.polygons)`), and ensure every sub-mesh in a multi-part `.fbx`/`.glb` individually stays under the cap.

## 2. Collision & Watertight Manifold Requirements

Roblox computes physics hulls from the uploaded geometry based on `CollisionFidelity`:

- **`PreciseConvexDecomposition`:** Requires **watertight, 2-manifold, outward-wound** geometry (zero holes, zero non-manifold edges, zero internal stray faces, zero zero-area slivers). Use for hollow archways, curved ramps, bowls, or weapons where hitbox accuracy matters.
- **`Hull` / `Box`:** Preferred for decorative props, clutter, and high-count environment scatter to cut physics memory and broadphase cost.
- **Validation rule:** Before export, assert with `trimesh` or Blender `bmesh`:
  - `non_manifold_edges == 0`
  - `boundary_edges == 0` (when targeting `PreciseConvexDecomposition`)
  - `degenerate_faces == 0`
  - No inverted shell volume (`mesh.volume > 0` for closed meshes).

If a visual shell contains paper-thin ribbons/cloth, either solidify it (`>= 0.02` studs thick) or set `CanCollide = false` and wrap it with an invisible simple collision box part.

## 3. `SurfaceAppearance` 4-Map PBR Contract

Attach a `SurfaceAppearance` child to each `MeshPart` with **at most `1024×1024` textures** (use `512×512` for small clutter/accessories to conserve mobile VRAM):

| Property | Map | Format / Color Space | Critical Constraints |
|---|---|---|---|
| `ColorMap` | Delit Albedo / Base Color | PNG (RGBA if alpha cutout/overlay), **sRGB** | `<= 1024×1024`. Unlit only—no baked highlights, shadows, or directional gradients. |
| `NormalMap` | Tangent-space Normal | PNG (RGB), **Non-Color** | `<= 1024×1024`. **OpenGL `+Y` (`X+ Y+ Z+`)** with MikkTSpace tangents exported on the mesh! Never DirectX `-Y`. |
| `RoughnessMap` | Roughness | PNG (Grayscale/RGB), **Non-Color** | `<= 1024×1024`. `0` = glossy mirror, `1` = matte. Avoid flat `0` unless polished chrome/glass. |
| `MetalnessMap` | Metalness | PNG (Grayscale/RGB), **Non-Color** | `<= 1024×1024`. Primarily binary (`0` dielectric, `1` bare metal); intermediate values only at painted/rusted transitions. |

**Channel packing / AlphaMode notes:**
- Set `SurfaceAppearance.AlphaMode = Enum.AlphaMode.Overlay` for decals/stickers over `MeshPart.Color`, or `Transparency` for crisp foliage/fencing cutouts (keep solid props `Opaque`).
- Upload textures independently if bundling into `.fbx`/`.glb` triggers downscaling or drops tangents; verify `NormalMap` shows relief when rotating a `PointLight` around the imported part in Studio.

## 4. Stud Scale & Export Orientation

Roblox uses **Y-up, right-handed** coordinates and **studs** as the unit:

- **Scale factor:** **`1 stud ≈ 0.28 meters`** (`1 meter ≈ 3.5714 studs`).
- **Quick reference:** Standard R15/R6 character height ≈ `5.0–5.5 studs` (~`1.4–1.55 m`); doorway height ≈ `7–8 studs`; sword blade length ≈ `3.5–4.5 studs`; tabletop height ≈ `2.5–3.0 studs`.
- **Blender export (`Z-up` meters → Roblox `Y-up` studs):**
  - Model in meters, scale by `3.5714` on export (or apply `global_scale=1.0` and set Studio importer scale unit to `Meters` → `Studs` consistently — **pick one rule per repo and record it in `meta.json`**).
  - FBX export flags: `apply_unit_scale=True`, `axis_forward='-Z'`, `axis_up='Y'`, `use_mesh_modifiers=True`, `mesh_smooth_type='FACE'`, `use_tspace=True` (embeds MikkTSpace tangents for OpenGL normal maps!), `embed_textures=False` (ship clean PNGs alongside FBX/GLB).
  - Always check bounding box dimensions in `meta.json` (`size_studs: [x, y, z]`) before importing so a prop never arrives at `0.02` studs or `400` studs.

## 5. Multi-Angle A100 Cycles QA Turnaround Gate

Never claim an asset is ready from a single screenshot or from numbers alone. Before stopping the Colab A100 runtime, render a **contact sheet turnaround** on Cycles CUDA using the **final low-poly mesh + final 4 baked PBR maps** (NOT the high-poly sculpt!):

### Required Camera Angles (Neutral HDRI / 3-Point Studio Rig)

1. **Front (`0°`)** — confirms primary silhouette & face proportions.
2. **Back (`180°`)** — catches AI hallucination, blank backfaces, or crushed normals.
3. **Left (`90°`) & Right (`270°`)** — catches profile thickness & asymmetry errors.
4. **3/4 Hero (`35° yaw, 25° pitch`)** — judges specular/roughness/metalness response.
5. **Top (`+85° pitch`)** — exposes UV seam splits, caps, and hollow holes.
6. **Wireframe Overlay (3/4 + Back)** — confirms even topology, preserved bevels, and zero wasted interior tris.

### Automated Gate Script Checklist

Emit `out/<asset_id>_qa.json` alongside `out/<asset_id>_turnaround.png`:

```python
def check_roblox_caps(tri_count, tex_res, asset_class, non_manifold, boundary, has_opengl_normal):
    caps = {"hero": 10000, "prop": 10000, "accessory": 4000, "debris": 1500}
    hard_cap = 20000
    errors = []
    if tri_count > hard_cap:
        errors.append(f"HARD CAP exceeded: {tri_count} > {hard_cap}")
    if asset_class in caps and tri_count > caps[asset_class]:
        errors.append(f"Class '{asset_class}' target exceeded: {tri_count} > {caps[asset_class]}")
    if tex_res > 1024:
        errors.append(f"Texture resolution {tex_res} > 1024")
    if non_manifold > 0:
        errors.append(f"Non-manifold edges: {non_manifold}")
    if asset_class == "hero" and boundary > 0:
        errors.append(f"Open boundary edges ({boundary}) break PreciseConvexDecomposition")
    if not has_opengl_normal:
        errors.append("NormalMap must be OpenGL +Y tangent space")
    return {"pass": len(errors) == 0, "errors": errors}
```

### Final Pre-Handoff Checklist

- [ ] `out/<id>_qa.json` shows `"pass": true`.
- [ ] All 4 PBR maps exist at `<= 1024×1024`, visually free of black voids, baked shadows, or DirectX-inverted bumps.
- [ ] Turnaround sheet inspected across **all 6 views + wireframe** (backside clean, pivot seated cleanly on ground/grip).
- [ ] Deliverable archive SHA-256 verified locally before calling `colab --no-public-api stop -s "$SESS"`.
- [ ] Colab A100 runtime confirmed stopped (`0` active assignments) and before/after compute units logged.
