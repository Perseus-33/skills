# Headless Blender Retargeting, Foot-Locking & Baking

Convert raw outputs from `HY-Motion-1.0`, `MotionLCM`, `GVHMR` (SMPL), or external BVH/FBX mocap into clean, grounded, **30 FPS** Roblox R15 or R6 animations headlessly via Blender CLI (`blender -b rig.blend --enable-autoexec -P retarget_bake.py -- ...`).

## 1. Coordinate System Normalization

| Source / Target | Up Axis | Forward Axis | Notes |
|---|---|---|---|
| SMPL / GVHMR / Roblox | `+Y` | `−Z` (Roblox) / `+Z` (some SMPL tools) | Always verify facing direction on frame 0 via front + 3/4 QA render |
| HY-Motion-1.0 / BVH / Mixamo FBX | `+Y` (typical) | `+Z` or `−Z` | Normalize to match Blender rig rest facing before constraining |
| Blender | `+Z` | `−Y` | Target authoring space for `.blend` rigs |

Never guess yaw offsets blindly: rotate the source armature root only in multiples of 90° until its rest facing matches the Roblox rig's rest facing (both facing `−Y` in Blender), and verify with a 1-frame front + 3/4 probe.

## 2. Bone Mapping & Pre-Bake Safety Guards

### Mandatory Rig Guards (Run Before Retargeting)
1. **Disable IK on the target R15 rig and key frame 0:**
   ```python
   for prop in ("ARM_IK_FK.L", "ARM_IK_FK.R", "LEG_IK_FK.L", "LEG_IK_FK.R"):
       if prop in rig.pose.bones or prop in rig:
           rig[prop] = 0.0
           rig.keyframe_insert(data_path=f'["{prop}"]', frame=0)
   ```
   (On rigs where custom properties live on a pose bone or control object, set and key them on that exact owner — check with `../scripts/calibrate_rig.py`.)
2. **Respect the rest-pose Action trap:** Never clear the rig's rest-pose Action without replacing it with a valid rest frame, or limbs collapse into the torso. Bake into the active Action or duplicate the rest Action first, bake, and confirm `rig.animation_data.action` points to the new baked Action before exporting or rendering.
3. **Standardize frame rate:** Set `scene.render.fps = 30`, `scene.render.fps_base = 1.0`, and resample incoming mocap (e.g., 20/24/60 FPS) onto exact integer 30 FPS frames.

### Bone Mapping Overview (SMPL / HY-Motion → Roblox R15)

| Source (SMPL / Humanoid) | Target Roblox R15 (`FK_*` / Motor6D Part) | Notes |
|---|---|---|
| `Pelvis` / `Hips` | `ROOT` / `LowerTorso` | Drives root translation + pelvis yaw |
| `Spine1`, `Spine2`, `Spine3` | `UpperTorso` (`UpTorso`) | Combine gently; keep lean/twist off `TORSO` if it moves legs |
| `Neck`, `Head` | `Head` | Counter-tilt slightly to maintain forward eyeline |
| `L/R_Shoulder`, `L/R_Elbow` | `FK_UpperArm.L/R`, `FK_LowerArm.L/R` | Author in FK; clamp shoulder + elbow collisions |
| `L/R_Wrist` | `FK_Hand.L/R` | Orient palm/weapon grip deliberately |
| `L/R_Hip`, `L/R_Knee` | `FK_UpperLeg.L/R`, `FK_LowerLeg.L/R` | Scale stride translation to R15 leg ratio (~34% height vs human ~43%) |
| `L/R_Ankle`, `L/R_Foot` | `FK_Foot.L/R` | Counter-rotate grounded ankle flat to floor |

Use `COPY_ROTATION` constraints (`mix_mode='REPLACE'`, world/local space matched to calibrated rest frames — or rest-offset helper empties when rest axes differ) rather than raw quaternion copying across mismatched rest orientations. For `LowerTorso`/`ROOT`, map scaled translation (`pos_scale` based on leg-length ratio: `r15_leg_len / source_leg_len`).

## 3. IK Foot-Locking & Hip-Height Clamping

Raw text-to-motion and monocular video-to-mocap exhibit residual **foot-skate** (horizontal slide during stance) and **vertical drift** (sinking below or floating above `y = 0`). Clean this **after** retargeting and **before** final FK baking:

1. **Detect stance intervals per foot** (Left and Right independently):
   - Mark frame `f` as grounded stance when `foot_z <= ground_z + contact_eps` (e.g., `0.04`–`0.08` studs equivalent) AND horizontal foot speed `<= vel_eps` (small threshold relative to walk/run speed).
   - Smooth isolated 1-frame dropouts/spikes using a 3-frame median filter while preserving intentional **run airborne frames** (never clamp a run flat — see [locomotion.md](locomotion.md)).
2. **Pin world XY during stance (IK foot-lock):**
   - For each contiguous stance interval `[f0, f1]`, anchor the foot's horizontal position to the contact average (or `f0` landing point).
   - Blend in/out over 2–3 frames around liftoff/touchdown using a temporary IK foot constraint (keeping pole vectors stable and recording FK roll afterward) so knees don't pop on release.
3. **Clamp hip height (`ROOT` / `LowerTorso` vertical axis):**
   - Measure `min_foot_z = min(left_foot_sole_z, right_foot_sole_z)` per frame.
   - If `min_foot_z < ground_z` (sinking), raise root Z by `ground_z - min_foot_z` so feet never penetrate the floor.
   - During grounded stance intervals, if `min_foot_z > ground_z + float_eps`, lower root Z toward contact (capped so legs never hyper-extend past `0.98 * full_leg_len`).
   - Do **not** clamp root down during airborne flight phases of jumps or runs.
4. **Log numeric QA metrics** into the run manifest: `max_stance_slip`, `min_foot_z`, `airborne_frame_count`, `frame_count`, `duration_s`.

## 4. 30 FPS Baking Command (Visual Keying)

Once constraints, foot-locking, and hip clamping look clean numerically, bake onto pure FK pose keyframes at 30 FPS and strip all constraints:

```python
import bpy

bpy.context.scene.render.fps = 30
bpy.context.scene.render.fps_base = 1.0
bpy.ops.object.mode_set(mode="POSE")
bpy.ops.pose.select_all(action="SELECT")

bpy.ops.nla.bake(
    frame_start=frame_start,
    frame_end=frame_end,
    only_selected=False,
    visual_keying=True,
    clear_constraints=True,
    clear_parents=False,
    use_current_action=False,
    clean_curves=False,
    bake_types={"POSE"},
)

# Re-verify IK/FK switch stays 0.0 across baked range
for f in (frame_start, frame_end):
    for prop in ("ARM_IK_FK.L", "ARM_IK_FK.R", "LEG_IK_FK.L", "LEG_IK_FK.R"):
        if prop in rig:
            rig[prop] = 0.0
            rig.keyframe_insert(data_path=f'["{prop}"]', frame=f)
```

**Why each flag matters:**
- `visual_keying=True`: Captures the final evaluated world/local pose *including* all constraints, foot-locks, and IK solves.
- `clear_constraints=True`: Removes source/IK constraints after baking so playback and export depend purely on self-contained FK keyframes (prevents double-transforms and missing-target bugs).
- `clean_curves=False`: Keeps every 30 FPS frame exact so fast strikes and contact snaps are never smoothed away.

## 5. R15 → R6 Conversion Notes

When adapting a baked R15 animation to a Roblox R6 rig:
- R6 has **single rigid block limbs (no elbows/knees)** and uses **`Pose.CFrame` socket slides** to sell force (see [r6-force.md](r6-force.md)).
- Map `UpperArm + LowerArm` → `Right/Left Arm` rotation **plus** `pos` slide (up to ~`1.0` stud forward on punches, pulled back on guards).
- Map `UpperLeg + LowerLeg` → `Right/Left Leg` rotation **plus** `pos` slide (up to ~`1.5` studs up into torso on crouches).
- Split pelvis yaw (~35% of torso twist) so legs never cross on heavy punches.
- Emit joint-space specs using [../scripts/r6_joint.py](../scripts/r6_joint.py), verify numeric overlaps/slip with [../scripts/r6_clip.py](../scripts/r6_clip.py), and output Luau via [../scripts/r6_luau.py](../scripts/r6_luau.py).
- Always inspect against **3+ measured free Creator Store R6 clips** on Roblox's real R6 dummy before shipping.

## 6. Export Formats: `.rbxanim` / Luau & FBX

### A. `.rbxanim` / `KeyframeSequence` Pipeline (Recommended for Roblox Rig Accuracy)
1. Validate full rotation parity between Blender render and Roblox `CFrame` chain:
   ```bash
   blender --background <rig>.blend --enable-autoexec --python ../scripts/rbx_axis_check.py -- spec.json --mid
   ```
2. Generate Studio builder Luau:
   ```bash
   python ../scripts/to_roblox.py clip.json > build.lua
   ```
3. Run `build.lua` in Studio to create `ReplicatedStorage.CustomAnims`, verify exact duration, and either test via `KeyframeSequenceProvider:RegisterKeyframeSequence` or publish headlessly via [../scripts/luau/dump_kfs.luau](../scripts/luau/dump_kfs.luau) + [../scripts/upload_animation.py](../scripts/upload_animation.py) (or [../scripts/anim_group_upload.py](../scripts/anim_group_upload.py)).
4. **`.rbxanim` plugin compatibility:** If importing via a Blender-to-Roblox `.rbxanim` importer/exporter, keep the baked FK Action active on the target control/deform armature with `clear_constraints=True` and zero leftover IK drivers.

### B. FBX Export (Exact Scale, Zero Curve Simplification)
Use these exact flags so Roblox Studio imports full 30 FPS fidelity without popped contact frames or unit scaling drift:

```python
bpy.ops.export_scene.fbx(
    filepath=out_fbx,
    use_selection=True,
    object_types={"ARMATURE"},
    apply_unit_scale=True,
    apply_scale_options="FBX_SCALE_UNITS",
    bake_anim=True,
    bake_anim_use_all_bones=True,
    bake_anim_use_nla_strips=False,
    bake_anim_use_all_actions=False,
    bake_anim_force_startend_keying=True,
    bake_anim_step=1.0,
    bake_anim_simplify_factor=0.0,
    add_leaf_bones=False,
)
```

- **`FBX_SCALE_UNITS`:** Prevents 100× scale explosions or micro-translations between Blender meters and Roblox/FBX units.
- **`bake_anim_simplify_factor=0.0`:** Disables F-curve decimation so sharp contact frames, hit-stops, and locked stance feet never drift or pop between keyframes.

## 7. Pre-Import Gate

Do not import into Studio until **all three** pass:
1. Numeric check log: `max_stance_slip`, `min_foot_z`, `duration_s`, zero NaN/inf transforms, zero dropped frames.
2. Rotation parity: `rbx_axis_check.py` (for JSON/Luau path) or re-import test confirms intact bone transforms.
3. **2-view (front + 3/4) Cycles CUDA QA contact sheet + 30 FPS GIF rendered on Colab A100** (see [colab-a100-motion-pipelines.md](colab-a100-motion-pipelines.md)).
