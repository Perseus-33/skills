# Cutscene DSL, VFX Kits, Install & QA Reference

Companion reference for [SKILL.md](../SKILL.md). Read alongside `references/traps.md`, `references/shot-grammar.md`, and `references/engine.md`.

## 1. Signature VFX Kits (`roblox-vfx-headless`)

Signature moves (beams, energy orbs, slams, summons, domains) can run as whole Studio kits built with **`roblox-vfx-headless`** (own Blender meshes, procedural/Cycles textures, polish pass, RULE ZERO with no stand-ins, references-first + storyboard-first gates, and the caster's own move animation).

Export or reuse kits:
```bash
node <roblox-vfx-headless>/sim/studio_kit.js sim/effects/<e>.json <project>/kits
python <roblox-cutscene>/scripts/kits.py list --from <src>
python <roblox-cutscene>/scripts/kits.py add --from <src> --to <project> my_beam my_ground_slam
python <roblox-cutscene>/scripts/kits.py check --to <project>   # verify every asset id
```

In `build/timeline.py`:
- Call `sc.load_kits(kits_dir)`, then `k = sc.fxkit(t, kit, caster=H, target=R)` (or `at=`, `face=`, `yaw=` when casterless).
- Align target `ragdoll`, `impact` flips, `shake`, and signature SFX to `k["hits"]`. The cutscene keeps the camera (`screen=false`).
- Kits with a caster play the move's own body animation for `DURATION + 0.7 s`; hand the body back on a cut.
- **Flipbook kits (100+ textures):** pass `neutral_grade=True` so cutscene grading does not shift drawn colors; ensure preload (up to 20 s) and warm pass run; upload every frame with user approval. Use `turn=` if the kit fires sideways along X.
- **World dimming:** kits may dim `Lighting.ExposureCompensation` relatively (`k["dims"]` gives times; when a kit has no hit events, time target reaction to the darkest dim). Pass `dim=False` for already-dark scenes; `bloom=False` keeps the place's bloom instead of the kit's.
- **Stage fights in the timeline, not the kit:** wide side shots at `22–30` studs; close-ups with big aura/hair at `8–12` studs.

**Small recipe bursts (`VFXKit`):** for layer dust, poofs, and sparks (never the hero move), author/curate with `roblox-vfx-headless` (`find_vfx.py` → `audition.py` → `curate.py` → `emit_luau.py --lib vfx/recipes --nocheck runtime/VFXKit.lua`). Scale via `scale = target/7 * printed`. Keep `DustCloud`/`DustRing`/`HitShards`/`Poof` toon smoke at `LightEmission = 0` so smoke does not bloom white.

## 2. Sound Bank, Overlays & Destruction

- **SFX (`roblox-sfx`):** spec → find → probe → report → pick. Read picked **titles** (the picker scores listings, not audio) and override bad picks via `sc.load_sounds(..., override={role: id})`. Budget `40–60` roles/minute with signature sounds per move and variant cyclers (`sc.sfx_var`) for `Scene.HITS`, `BOOMS`, `COLLAPSES`, `GLASS`, `RUBBLE`, `ground_slam`, `ground_slam_b`.
- **Shared bank:** `sc.load_bank()` loads `<roblox-cutscene>/assets/sfx/bank.json` (or `load_bank(path=...)`), built incrementally with `roblox-sfx`.
- **Speed lines:** `python <roblox-cutscene>/scripts/make_lines.py lines`, upload with `upload_images.py lines lines/ids.txt --prefix <Proj>_lines_`, then `sc.load_lines("lines/ids.txt")`.
- **Fractured destruction (physics, never tweened):**
  ```bash
  python <roblox-cutscene>/scripts/fracture/fracture.py --kit "<building GLB folder>" --assets name:N,... --out fractures
  ```
  Run `install_fractures.lua` (BASE set) in Studio. In timeline: `sc.gravity(t, 70)`, `sc.fracture(t, asset, near, at=<facade point>, dir=<flight dir>, power, radius, slump=16, loosen=0.6)`, `sc.physics_prop(...)` for vehicles/signs. Tune numbers in a live client first (`references/traps.md` 40–44).

## 3. Timeline DSL & Staging Rules (`scripts/cutscene/dsl.py`)

Key helpers:
- **Physics:** `gravity`, `fracture`, `physics_prop`, `ragdoll(t, actor, vel)` at contact, `unragdoll(t, actor)` on a later cut.
- **Impact kit:** `slam(t, at)`, `contact(t, at)`, `dust_cloud(t, at)`, `sfx_var(t, roles)`.
- **Crowds:** `"Hero#3"` clones the `Hero` rig.
- **Continuity:** `sc.match_cuts(dur, max_deg)` (collocate cuts), `sc.whip_cut(t, dir)` (hide large angle jumps), `sc.nomatch(name)` (deliberate jolts).
- **Powers:** `sc.flare(t, image, at=, px=)` (preloaded teleport sparkle).
- **Pacing:** `sc.gap(at, dur)` opens connective beats; `scripts/cutscene/retime.py` slows passages or inserts follow-through shots.
- **Poses:** `scripts/cutscene/poses_r6.py` (use `mirror=True` for paired moves).

Staging rules:
- Camera `RightVector` sets screen sides (looking `+Z`, `+X` is screen **left**).
- Put signature moves on the camera-side limb.
- Head-local eye close-ups use `sc.ecu` with `sc.cam_side` per actor (never on a ragdolled actor).
- Name every shot with size/angle/move and beat purpose. Action shots: `1–1.8 s`; establish/standoff/aftermath: `2–5 s`; never `< 0.25 s`.
- Hit-stop: `0.08–0.2 s`. Impact frames: `0.1–0.24 s`, rationed to `3–4` key hits/minute.
- After `ragdoll`, keys are ignored: aim shots at `A(actor, ...)`, never the old position.
- **Limb audit:** elbows/knees `0–150°` human range, no self-intersection through head/torso/limbs. Add an audit in `build/timeline.py` that refuses to emit failing timelines.
- **Faces:** draw original anime faces with `faces.py faces/spec.json faces/out` (`1024 px`), upload via `upload_images.py`, or cut user-supplied grids with `scripts/cut_sheet.py`. Lift hats/masks slightly on their weld `C0` rather than redrawing faces.

## 4. Install, Bundle Fallback & Preview Audits

**Localhost mode:** serve project root (`python -m http.server <port> --bind 127.0.0.1`), copy `scripts/luau/install.lua` and `preview.lua` to `work/` with `NAME` and `BASE` set, and run via `execute_luau` (plus `install_kits.lua` when using kits, reading `runtime/kits.json`).

**Bundle fallback (when Studio MCP blocks `127.0.0.1` HTTP):**
```bash
python <roblox-cutscene>/scripts/make_bundle.py <project> --upload
```
Ask user first (needs `ROBLOX_API_KEY`, `ROBLOX_USER_ID`, Lune). Installs a private `Model` via `scripts/luau/install_bundle.lua` with `NAME` and `BUNDLE` id. Re-bundle after every timeline/kit edit.

Preview & audit commands:
- `_G.CSF(t)`: position preview at `t` right before `screen_capture` (audits move the rig to their last sample).
- `_G.CSO()`: lists shots with scenery blocking the camera.
- `_G.CSA()`: lists shots where an actor crowds the lens or blocks the subject.
- `scripts/luau/cut_audit.lua` (after `_G.CSR()`): measures per-cut subject jump (non-whip target mean `< 0.05`, flag `> 0.2`).
- `python <roblox-cutscene>/scripts/facing_audit.py build/cutscene.json`: fails on backwards walks.
- **`_G.CSX()` before every Play** so preview actors never persist as frozen ghosts.

**Camera controller hand-off:** in games with a `RenderStepped` camera script, pause it before `player:play` and resume in its `done` callback.

**Reset Edit camera after Studio work:** `screen_capture` and previews leave `CurrentCamera.CameraType = Scriptable`. Reset to `Enum.CameraType.Fixed` (FOV `70`) inside a `task.delay(1.5, ...)` in `execute_luau`, then verify with a separate read-only check.

## 5. Review Gates, Recording & Final Delivery

Run all probes before sharing any take (`references/traps.md` "Review gates"):
- **No teleports:** project every actor's root & visibility per step; flag on-screen speed `> ~40` studs/s outside smears, pop-in/out, and cut breaks.
- **No interpenetration / jitter:** contact probe actors & touched props (flag `> 0.1` stud), per-joint reversal check; strikes terminate on surfaces.
- **Color match:** compare take mean RGB vs approved edit-mode stills and inspect 10 fps strips of fast moves.

Review recording (silent, Windows gdigrab; **ask before foregrounding Studio**):
```bash
python <roblox-cutscene>/scripts/record.py --title "<Place> - Roblox Studio" --seconds <dur+15> --out work/rec/takeN.mp4
python <roblox-cutscene>/scripts/sheet.py work/rec/takeN.mp4 --times 4.2,15.02,... --out work/rec/sheetN.jpg
```
Requires `ffmpeg` on PATH; keep a black fade-in at `t=0` so `sheet.py` detects start time. Inspect 400 px contact tiles **and** full-size frames of key beats. For physics/visual bugs, probe the live `Client` datamodel during Play instead of guessing.

**Final delivery (with OBS, only with user permission):** capture Studio window (cursor off) + Application Audio Capture (desktop audio muted), set `workspace:SetAttribute("CutsceneCapture", true)` to hide `SKIP`, trim with `ffmpeg` (crop menu strip, cinema bars 1080p60, `loudnorm -14 LUFS / -1 dBTP`), restore OBS afterwards, send videos + storyboard-vs-build comparison sheet. Never publish without permission.
