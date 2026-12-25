# Headless Authoring, Verification & Studio Export Workflow

Detailed procedure for authoring Roblox R15 and R6 animations headlessly from JSON pose specs, rigged GLBs, and custom rigs. See [traps.md](traps.md) (49 documented traps) before debugging unexpected poses.

## 1. Rig Calibration & Rest-Pose Action Trap

Most Roblox `.blend` rigs ship a Blender Action holding their rest pose. Blender re-evaluates that Action during render: setting pose values directly makes numeric probes report success while rendered frames stay stuck in the rest pose. Clearing the Action collapses limbs into the torso.

**Fix:** Insert keyframes directly into that same Action, call `frame_set()` per frame, and render. Untouched bones hold rest values by constant extrapolation, and you get a real exportable Action. `scripts/anim_render.py` handles this automatically.

Run calibration on any rig you have not used before:

```bash
blender --background <rig>.blend --enable-autoexec --python ../scripts/calibrate_rig.py
blender --background <rig>.blend --enable-autoexec --python ../scripts/sweep_control.py -- FK_UpperLeg.R:rot TORSO:rot
```

- `calibrate_rig.py` reports deform vs control armature, the Action trap, IK/FK switch state, and active controls.
- `sweep_control.py` measures each axis's direction, sign, and usable range (including rotation-only controls).

**IK/FK switch (most rigs default to `1.0` = IK):** Flip and key at frame 0 so `frame_set()` never flips them back:

```json
"properties": {
  "ARM_IK_FK.L": 0.0, "ARM_IK_FK.R": 0.0,
  "LEG_IK_FK.L": 0.0, "LEG_IK_FK.R": 0.0
}
```

Measured convention on a standard Rigify-style community R15 rig (re-verify with `sweep_control.py` on yours): limbs rest pointing down; on `FK_*` bones, **X negative swings forward** and **Z positive swings to the character's right**, 1:1 in degrees on both sides (no mirror inversion). Child angles are relative to the parent.

**Why FK over IK:** Roblox `KeyframeSequence` is a tree of per-joint rotations (one per `Motor6D`). Position-only IK leaves limb roll free, causing blocky parts to snap faces between frames and solvers to branch-hop. Use `target`/`aim` IK only when hitting an exact world point (see traps 12–15 in [traps.md](traps.md)).

## 2. Spec Schema & Authoring Rules

Key fields in the JSON spec:
- Timing & framing: `fps` (default `30`), `duration`, `w`, `h`, `margin` (default `1.10`), `views`, `plain` (`true` for plain-grey dummy readability), `preview` (`true` for fast 1-view 320x240 passes), `report` (`true` to print joint world positions at each beat).
- Export fields: `rbx_name`, `priority` (default `Action`), `loop`, `markers`.
- Animation data: `properties` (IK/FK switches keyed at frame 0), `keyframes[]` of `{t, ease, bones: {Bone: {rot|loc|target|aim}}}`.

Use `rot` for almost all joints, `loc` for root controls (`ROOT`). Combat moves typically run **0.3–0.7 s at 30 FPS** across five beats: idle, anticipation, contact, follow-through, recovery. Set `"ease": "in"` accelerating into strikes and `"ease": "out"` to settle; fixed smoothstep decelerates into contact and feels mushy.

Three FK pitfalls to avoid:
1. **Compounding parent + child angles:** Keep shoulder + elbow under ~110–120° total for a guard, or the forearm flips above the shoulder.
2. **`UpTorso` vs `TORSO`:** Put lean and twist on `UpTorso` (upper body only). `TORSO` tips the legs and slides the planted foot. Remember rigs amplify lean (e.g., `X = +15` swings the head ~23°).
3. **Counter-rotate the support ankle:** `FK_Foot.X ≈ -(FK_UpperLeg.X + FK_LowerLeg.X)` so grounded feet stay level.

When matching a reference photo/drawing, match **angles, never distances** (human leg ~43% of height vs R15 ~34%). Start from [pose-recipes.md](pose-recipes.md), check silhouette/extension with [readability.md](readability.md), and inspect examples:
- [example-fk-punch.json](example-fk-punch.json) (0.5 s cross)
- [example-fk-roundhouse.json](example-fk-roundhouse.json) (0.8 s kick)
- [example-fk-wave.json](example-fk-wave.json)
- [example-uppercut.json](example-uppercut.json)

## 3. Prop / Weapon Hold Research (Before Keying!)

Before authoring any weapon/tool clip, verify how that object is actually held in real manuals or photos (never infer from concept art or matrices alone — a wrong authored grip passes every downstream numeric check). Write a one-sentence `_intent` field into the spec and judge the contact sheet against it.

| Weapon class | At rest | In a swing |
|---|---|---|
| polearm, glaive, naginata, spear | **head UP** — shouldered, planted butt-down, or chest-height guard; never hanging at feet | head leads the arc; shaft crosses in front of body |
| sword | angled up and forward (~+35°) from a **lowered** hand; straight down looks dropped | edge leads; whole arm carries the arc (wrist is not a hinge) |
| axe, hammer | head up or shouldered, weight high | head arrives last and hardest |
| fist weapon, gauntlet | worn brawler's guard, both fists up | hips drive it, not the shoulder |

## 4. Measured Local Loop Timing & Rendering

| Stage | Typical time | Notes |
|---|---|---|
| Blender loads rig | ~0.7 s | Startup is not the bottleneck |
| Numeric FK probe | ~0.1 s | Use numbers before rendering |
| Preview render (`"preview": true`) | 4–6.5 s | 1 view, 320x240, 1 sample |
| Full render (2 views @ 640x560) | 9–17 s | Run once locally, or use Colab A100 Cycles QA |
| GIF encode | ~0.3 s | |
| `to_roblox.py` → Luau | ~0.1 s | |

Render and build contact sheet + GIF (for GPU Cycles QA gates, use [colab-a100-motion-pipelines.md](colab-a100-motion-pipelines.md)):

```bash
blender --background <rig>.blend --enable-autoexec --python ../scripts/anim_render.py -- spec.json out/
ffmpeg -start_number 0 -i "out/side_%03d.png" -vf "scale=240:-1,tile=6x6" sheet.png
ffmpeg -framerate 30 -start_number 0 -i "out/side_%03d.png" -framerate 30 -start_number 0 -i "out/tq_%03d.png" \
  -filter_complex "[0]scale=420:-1[a];[1]scale=420:-1[b];[a][b]hstack=2,split[s0][s1];[s0]palettegen=stats_mode=diff[p];[s1][p]paletteuse=dither=bayer:bayer_scale=3" \
  -loop 0 anim.gif
ffmpeg -i anim.gif -vf "select='not(mod(n,2))',tile=4x3" -vsync 0 verify.png
```

**Verification non-negotiables:**
- Never trust exit code 0 alone; `anim_render.py` asserts rig integrity per frame and output presence.
- Read the contact sheet **once**, sized down to what you need (re-opening large images repeatedly wastes context). Use numeric checks (`"report": true`) for exact bone angles, hand attachment, and overlap.
- Inspect the encoded **GIF itself** (`verify.png`), never only the source PNGs, and build side-by-side comparisons when matching a reference.
- Judge final playback on **Roblox's actual R6/R15 rig in Studio** — never a fake box replica. Record review takes with **one fixed camera** (player behind/over-shoulder looking at target); never orbit or cut mid-move. Second angles require a separate fixed take.

## 5. Smear Frames, Priority Masking & Runtime

- **Smear frames (R6 only, optional anime polish):** Hide the limb for 1/30 s on the fastest frame using ViewportFrame strip stacks fired from a `Smear` marker. Thrusts use streaks (`SmearFX.prepare`), sweeps use ghosts + arcs (`SmearFX.stack` `"ghost"` + `SmearFX.arcs`), post-hit frames use teeth (`"teeth"`). Default `ink = 0`; pass `cover` if outlined. Three Studio traps: `ViewportFrame` in a world `SurfaceGui` draws nothing (use `PlayerGui` + `Adornee`), screenshot tools often omit GUIs, and 1-frame smears must be frozen on their marker to inspect. Full guide: [smear-frames.md](smear-frames.md) and [SmearFX.luau](SmearFX.luau) (`SmearCombo.client.luau`, `SmearRun.client.luau`).
- **Priority masking vs default `Animate`:** Roblox plays idle/walk/run/jump/fall/climb at **`Core`**. Playing a full-body idle at `Idle` or above freezes the legs while walking. Fix by either (a) authoring the idle at `Core`, (b) omitting leg poses so default locomotion drives them, or (c) authoring walk/run at `Movement`. Playtest stand, walk, run, jump, land and watch the legs.
- **Runtime playback:** Read [runtime.md](runtime.md) (load once per `Animator`, 256-track limit, priority blending, 0.1 s fade, replication, LOD, markers, hit-stop).

## 6. Rigged GLB Clips & Custom Playable Characters

- **Existing GLB clips (e.g., Meshy Walking/Running):** Open Cloud `Model` uploads drop clips. Extract them directly instead of re-authoring:
  ```bash
  python ../scripts/glb_clips.py <rig.glb> --part <MeshPart> --root-pose <root part> \
    --prefix <Name> --folder <path> --dump-json dump.json
  python ../scripts/upload_animation.py --dump dump.json --out <dir> --build --upload --folder <path>
  ```
  Keep `--pos-scale 1` (`Model:ScaleTo` scales bone positions automatically). Set playback rate = ground speed / stance hoof speed (clamped) to stop skating. Assumes identity rest rotations.
- **New sparse clips for that GLB rig:** Use [../scripts/bone_clip.py](../scripts/bone_clip.py) (measures the rig's true forward axis from GLB bones; key only spine/neck/head/tail so `Movement` clips keep legs; prune unkeyed bones before upload).
- **Custom playable animals/avatars:** Read traps 44–48 in [traps.md](traps.md) (Roblox replaces `Animate` at spawn; write `Bone.Transform` in `PreSimulation`; check arms vs real mesh; thumb/hand rules; Studio display). Match `Animate` run rate: `1.25 * (speed / 16) / (HipHeight / 2)`.

## 7. R15 vs R6, Motor6D C0/C1 & Real-Rig Rule

- **Prefer R15** for new games (dedicated elbow/knee joints map 1:1 to FK). Keep R6 when the project is already R6.
- **Custom-mesh R6 with probed `Motor6D` C0/C1 (no `.blend`):** Author joint-space clips with [../scripts/r6_clip.py](../scripts/r6_clip.py) (numeric checks: foot y, stance slip, limb overlaps), emit Luau with [../scripts/r6_luau.py](../scripts/r6_luau.py), and convert via [../scripts/r6_joint.py](../scripts/r6_joint.py) (traps 39–40).
- **Real-rig rule:** Animate, verify, and showcase on Roblox's real dummy from `Players:CreateHumanoidModelFromDescription(desc, Enum.HumanoidRigType.R6 | R15)` or Rig Builder — never a box replica.
- **R6 combat posture:** Read [r6-force.md](r6-force.md) before keying any R6 move. `Pose.CFrame` position slides limbs out of their sockets as R6's elbow/knee/shoulder blade (arm up to ~1.0 stud, leg ~1.5, head ~0; `pos` field on any joint in `r6_joint.py`). Straight punch: torso turn 40°+, fist 2.8+ studs ahead of root, pelvis takes ~35% of torso turn so legs never cross. Reference engine: [r6show/Engine.luau](r6show/Engine.luau) (`Showcase.luau`, `ShowPlayer.client.luau`, `RunCompare.client.luau`).
- **Community style baseline:** Before keying any R6 move, measure 3+ free Creator Store R6 clips on the real rig (numbers only; delete scripts; never ship their assets) and compare side by side.
- **Walks and runs (any rig):** Read [locomotion.md](locomotion.md) (run bounce vs walk vault, breaking twin/stick-frame stiffness, community-measured R6 run recipe & R15 translation, 4 numeric checks).

## 8. Studio Export & Publishing Pipeline

```bash
# 1. Build Luau KeyframeSequence installer
python ../scripts/to_roblox.py kick.json punch.json wave.json > build.lua
# Optional yield-free summary mode: --folder ReplicatedStorage.X.Y --no-verify

# 2. Prove export rotation parity before Studio (traps 35–37)
blender --background <rig>.blend --enable-autoexec --python ../scripts/rbx_axis_check.py -- spec.json --mid
```

3. Run `build.lua` in Studio (`execute_luau`). It populates `ReplicatedStorage.CustomAnims` and asserts every loaded clip matches its authored duration.
4. Wire [studio-binder.lua](studio-binder.lua) into a LocalScript in `StarterPlayer.StarterPlayerScripts` and edit `BINDS` for quick key-triggered testing (with respawn handling and optional dummy mirror).
5. **Session-local testing (no upload):** `KeyframeSequenceProvider:RegisterKeyframeSequence(seq)` returns a bare ContentId string assignable to `Animation.AnimationId` (`hash://` and `rbxasset://` fail).
6. **Publishing (headless Open Cloud upload):** Dump sequences with [../scripts/luau/dump_kfs.luau](../scripts/luau/dump_kfs.luau), then run [../scripts/upload_animation.py](../scripts/upload_animation.py) (builds `.rbxm` via Rojo, uploads `assetType=Animation`, polls, emits `apply_ids.luau`). For group-owned games, use [../scripts/anim_group_upload.py](../scripts/anim_group_upload.py) with `--group <id>` or `ROBLOX_GROUP_ID` (never double-uploads recorded clips).
7. **Known export caveats:**
   - [../scripts/r15_export.py](../scripts/r15_export.py) is **not self-contained** — it requires per-key `_lt_world` annotations not shipped here. Prefer `to_roblox.py` → dump → `upload_animation.py`.
   - Modern rigs may use **`AnimationConstraint`** (15 constraints, zero `Motor6D`); animations still bind by part name.
   - `Enum.PoseEasingStyle` has **no `Quad`** (use Linear, Constant, Cubic, Elastic, Bounce).
   - Cannot preview poses by setting `.Transform` in edit mode (Animator-only).
   - Coordinates differ: **Roblox = +Y up / −Z forward**, **Blender = +Z up / −Y forward**.
   - Make runtime scripts self-diagnose on screen when play-mode output or 3D viewport capture is unavailable.
   - **Free library fallback:** If authoring stalls, Creator Store free R15 animations provide pre-licensed `Animation` IDs without upload quota.
