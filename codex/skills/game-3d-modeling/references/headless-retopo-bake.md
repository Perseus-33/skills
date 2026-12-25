# Headless Blender High-to-Low Retopo, UV & Cycles Bake

Treat every AI-generated `.glb` as an **unoptimized high-poly sculpt**. Run this mandatory headless Blender (`blender --background --python ...`) pipeline on Colab A100 before shipping any mesh to Roblox.

## Stage Order

```text
raw/<id>_high.glb
  1. Geometry cleanup (trimesh / pymeshlab)
  2. Import to Blender, normalize scale, Ctrl+A Apply Transforms, set bottom/grip pivot
  3. Duplicate high → create low via organic OR hard-surface retopo + LODs
  4. Unwrap clean non-overlapping UVs (xatlas / smart_project island_margin=0.015)
  5. Cycles A100 CUDA selected_to_active cage bake (NORMAL +Y, AO, ROUGHNESS, unlit DIFFUSE)
  6. Export game-ready FBX/GLB + 4 PBR PNGs + JSON report
```

## 1. Pre-Blender Cleanup (`trimesh` / `pymeshlab`)

AI outputs frequently contain floating dust islands, duplicate vertices, zero-area slivers, and inverted faces. Sanitize before opening Blender:

```python
import trimesh, pymeshlab

# Keep largest watertight-worthy component(s) or drop tiny floating shards (< 1% area)
ms = pymeshlab.MeshSet()
ms.load_new_mesh("raw/asset_high.glb")
ms.meshing_remove_duplicate_vertices()
ms.meshing_remove_duplicate_faces()
ms.meshing_remove_null_faces()
ms.meshing_remove_connected_component_by_diameter(
    mincomponentdiag=pymeshlab.PercentageValue(5.0)
)
ms.meshing_repair_non_manifold_edges(method="Remove Faces")
ms.meshing_re_orient_faces_coherently()
ms.save_current_mesh("work/asset_clean_high.ply")

# Quick sanity check with trimesh
m = trimesh.load("work/asset_clean_high.ply", force="mesh")
print({"verts": len(m.vertices), "faces": len(m.faces), "watertight": m.is_watertight})
```

> Do not strip legitimate detached modular parts (e.g., `CubePart` outputs); process each sub-part independently and preserve relative offsets.

## 2. Import, Apply Transforms & Pivot Alignment

In Blender `bpy`, always reset transforms (`Ctrl+A` equivalent) and place the origin deliberately:

- **Props / furniture / environment kits:** Origin at **bottom-center** (`min_z`, center `x/y`) so parts sit flush on floors without floating or sinking.
- **Held weapons / tools:** Origin at the **grip center** with forward/up axes matching Roblox `Tool` / `Grip` orientation.
- **Accessories:** Origin aligned to the target avatar attachment bone center.

```python
import bpy
from mathutils import Vector

def apply_all_transforms(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

def set_bottom_center_pivot(obj):
    apply_all_transforms(obj)
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    cx = 0.5 * (min(v.x for v in corners) + max(v.x for v in corners))
    cy = 0.5 * (min(v.y for v in corners) + max(v.y for v in corners))
    mz = min(v.z for v in corners)
    bpy.context.scene.cursor.location = Vector((cx, cy, mz))
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    obj.location = Vector((0.0, 0.0, 0.0))
    apply_all_transforms(obj)
```

Verify outward normals after import (`bpy.ops.mesh.normals_make_consistent(inside=False)` in Edit Mode) and enforce real-world metric scale before converting to Roblox studs (see `roblox-meshpart-caps.md`).

## 3. Topology Reduction: Organic vs. Hard-Surface

Always duplicate `high_obj` into `low_obj` so the original sculpt remains untouched for cage baking.

| Surface Class | Primary Method | Settings / Notes |
|---|---|---|
| **Organic / creatures / stylized sculpts / rocks** | `bpy.ops.object.quadriflow_remesh` (or `MeshAnything V2` for artist-like low-poly quad/tri topology) | Run voxel remesh lightly first if non-manifold; `quadriflow_remesh(target_faces=..., use_preserve_sharp=True, use_preserve_boundary=True, seed=42)`. Follow with mild smooth/shrinkwrap onto `high_obj` if silhouette softens. |
| **Hard-surface / weapons / armor / architecture** | Two-pass `DECIMATE`: **Planar** then **Collapse** with **Preserve Boundary** | Pass 1 `PLANAR` (`angle_limit=math.radians(3.0)`) flattens coplanar triangles from marching cubes. Pass 2 `COLLAPSE` hits target tri budget while preserving UVs/borders/sharp creases (`use_collapse_triangulate=True`). |

```python
import bpy, math

def decimate_hard_surface(obj, target_tris, planar_deg=3.0):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    m_planar = obj.modifiers.new("Dec_Planar", "DECIMATE")
    m_planar.decimate_type = "DISSOLVE"
    m_planar.angle_limit = math.radians(planar_deg)
    m_planar.delimit = {"SHARP", "SEAM", "MATERIAL"}
    bpy.ops.object.modifier_apply(modifier=m_planar.name)

    tri_count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tri_count > target_tris:
        m_col = obj.modifiers.new("Dec_Collapse", "DECIMATE")
        m_col.decimate_type = "COLLAPSE"
        m_col.ratio = max(0.02, min(1.0, target_tris / tri_count))
        m_col.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=m_col.name)

    # Mark crisp normals and triangulate consistently for MikkTSpace baking
    m_tri = obj.modifiers.new("Triangulate", "TRIANGULATE")
    m_tri.keep_custom_normals = True
    bpy.ops.object.modifier_apply(modifier=m_tri.name)
```

For boundary preservation on open shells or modular seams, pin boundary vertices to a vertex group (`boundary_vg`) and pass `m_col.vertex_group = "boundary_vg"` with `m_col.invert_vertex_group = True` so seams never shrink or crack apart.

### LOD Chain

Generate optional LOD meshes from `low_obj` (do not re-unwrap UVs—keep shared UVs for texture reuse where possible, or disable decimate across UV seams):
- **LOD0:** Full budget (e.g., 2k–10k tris hero prop, `<= 4k` accessory).
- **LOD1:** ~50% of LOD0 (mid-distance).
- **LOD2:** ~20–25% of LOD0 (far silhouette).

## 4. Non-Overlapping UV Unwrap

Use `xatlas` (Python package) for tightly packed chart layouts on dense/decimated meshes, or Blender's `smart_project` as a reliable zero-extra-dependency headless baseline:

```python
def unwrap_low_uv(obj, island_margin=0.015, angle_deg=66.0):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if not obj.data.uv_layers:
        obj.data.uv_layers.new(name="UVMap")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(angle_deg),
        island_margin=island_margin,
        area_weight=0.0,
        correct_aspect=True,
        scale_to_bounds=False,
    )
    bpy.ops.uv.pack_islands(margin=island_margin, rotate=True)
    bpy.ops.object.mode_set(mode="OBJECT")
```

- Always use `island_margin >= 0.015` (roughly 15 px at `1024×1024`) to prevent mipmap bleeding across seams.
- If using `xatlas`, run `vmapping, indices, uvs = xatlas.parametrize(verts, faces)`, rebuild `low_obj` loop UVs, then run `pack_islands` check for zero overlaps.

## 5. Cycles A100 CUDA `selected_to_active` Cage Bake

Force Cycles CUDA on the A100 before baking—never let Blender silently fall back to CPU:

```python
import bpy

def enable_a100_cuda(scene):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "CUDA"
    prefs.get_devices()
    cuda_devs = [d for d in prefs.devices if d.type == "CUDA"]
    assert cuda_devs, "No CUDA device detected — aborting bake (A100 required)."
    for d in prefs.devices:
        d.use = (d.type == "CUDA")
    scene.cycles.device = "GPU"
    print("Baking on CUDA:", [d.name for d in cuda_devs])
```

### Mandatory 4-Map Bake Settings

Create an inflated cage duplicate (`cage_obj`) via Solidify/Displace (`offset ≈ 0.01–0.03` × bounding-box diagonal) or `use_cage=True` with `cage_extrusion`, plus `max_ray_distance ≈ 2 × cage_extrusion`. Set `scene.render.bake.margin = 16`, `use_selected_to_active = True`, `use_clear = True`, and `samples = 32`–`64` (AO `64`, Normal/Diffuse/Roughness `16–32`).

| Map | Bake Type | Color Space | Critical Flag |
|---|---|---|---|
| **Normal (`OpenGL +Y`)** | `NORMAL` | `Non-Color` | `normal_space='TANGENT'`, `normal_r='POS_X'`, `normal_g='POS_Y'`, `normal_b='POS_Z'` (Roblox expects OpenGL `+Y`!) |
| **Ambient Occlusion** | `AO` | `Non-Color` | `samples=64`; optionally multiply subtly into albedo only if desired, or store separately for lookdev |
| **Roughness** | `ROUGHNESS` | `Non-Color` | Read from high-poly Principled BSDF; clamp away pure `0.0` mirror artifacts unless intended |
| **Unlit Albedo / Base Color** | `DIFFUSE` | `sRGB` | `pass_filter={'COLOR'}` ONLY (`DIRECT` & `INDIRECT` **unchecked**) so zero lights/shadows bake in! |
| **Metalness** *(if metallic)* | `EMIT` (temp reroute) | `Non-Color` | Route Metallic socket → Emission temporarily because Cycles lacks a native `METALNESS` bake pass |

```python
def bake_maps(high_obj, low_obj, res=1024, out_dir="out/maps", extrusion=0.02):
    scene = bpy.context.scene
    enable_a100_cuda(scene)
    bake = scene.render.bake
    bake.use_selected_to_active = True
    bake.use_cage = False  # or True with bake.cage_object = cage_obj
    bake.cage_extrusion = extrusion
    bake.max_ray_distance = extrusion * 2.5
    bake.margin = 16
    bake.margin_type = "EXTEND"

    bpy.ops.object.select_all(action="DESELECT")
    high_obj.select_set(True)
    low_obj.select_set(True)
    bpy.context.view_layer.objects.active = low_obj

    def run_pass(img_name, colorspace, bake_type, pass_filter=None, samples=32):
        img = bpy.data.images.new(img_name, width=res, height=res, alpha=False)
        img.colorspace_settings.name = colorspace
        mat = low_obj.data.materials[0]
        mat.use_nodes = True
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        for n in mat.node_tree.nodes:
            n.select = False
        tex.select = True
        mat.node_tree.nodes.active = tex

        scene.cycles.samples = samples
        kwargs = {"type": bake_type}
        if pass_filter is not None:
            kwargs["pass_filter"] = pass_filter
        bpy.ops.object.bake(**kwargs)
        img.filepath_raw = f"{out_dir}/{img_name}.png"
        img.file_format = "PNG"
        img.save()
        mat.node_tree.nodes.remove(tex)

    run_pass("normal", "Non-Color", "NORMAL", samples=16)
    run_pass("ao", "Non-Color", "AO", samples=64)
    run_pass("roughness", "Non-Color", "ROUGHNESS", samples=16)
    run_pass("albedo", "sRGB", "DIFFUSE", pass_filter={"COLOR"}, samples=16)
```

### Bake Troubleshooting

- **Green/blue patches on normal map:** Hit rays missed the high-poly mesh → increase `cage_extrusion` or build an explicit inflated cage matching silhouettes.
- **Black crevices / self-intersection streaks:** Two opposing faces share tight gaps → split parts before baking or use a custom cage with `max_ray_distance` bounded tightly below the gap width.
- **Dark/washed shadows in albedo:** Forgot `pass_filter={'COLOR'}` — `DIRECT`/`INDIRECT` must be disabled.
- **Inverted lighting bumps in Roblox:** Normal map was baked as DirectX `-Y` instead of OpenGL `+Y` (`normal_g='POS_Y'`).
