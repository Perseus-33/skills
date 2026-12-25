---
name: roblox-cutscene
description: Make cinematic in-engine Roblox cutscenes - anime fight scenes, story intros, boss reveals, transformations, character moments - with film grammar (shot sizes, angles, 180 line, cut on action, beats with a value change) and anime impact (hit-stop, impact frames, speed lines, beams, auras, hair transformations, physics destruction, ragdolls, layered sound). Starts every cutscene from an approved low-fidelity storyboard (a shot table with camera, action, effects and sound per shot, plus sketched panels and a pre-build check for rig, eyelines, canon and engine reach). Writes the cutscene as a Python timeline played by a data-driven client engine that poses R6 rigs, drives the camera, swaps faces and can change the whole environment mid-scene; any frame previews in edit mode and motion is judged on recorded playtests. Signature moves can play as whole Studio kits built with roblox-vfx-headless (own meshes, textures, debris and the caster's move animation), with the kit's hit times handed back to the timeline. Uses roblox-sfx for sound and draws custom anime faces. Use whenever the user wants a cutscene, cinematic, storyboard or shot list, intro, fight scene, boss intro, story scene or anime moment in Roblox, wants characters from a game to act out a scene, or asks how to make Roblox camera work look like film or anime - even if they never say "cutscene".
---

# Roblox cutscenes

> **First time on this machine?** Check `LOCAL.md` in this folder. If missing, copy `LOCAL.template.md` to `LOCAL.md` and fill in your local paths and tool locations (never shared).

In this file `<roblox-cutscene>` means this skill's folder.

Roblox is deterministic, so the previs **is** the cutscene:

```
design/cutscene.md (story, value change, beats)
  -> design/storyboard.md + sketched panels (approved before any timeline)
  -> build/timeline.py (Python DSL, screen time)  -> runtime/CutsceneData.lua
  -> CutscenePlayer.lua (client engine: R6 Motor6D.C0, camera, faces, VFX/SFX, env swaps)
  -> verify: edit-mode frames at chosen t  +  recorded playtest video & review gates
```

Every visual state is a pure function of `t` so `evaluate(t)` in edit mode shows the exact frame. Simulation (VFX, SFX, debris, physics destruction, ragdolls) fires as events and is judged on recorded playtests. Read `references/traps.md` before staging.

## Quality bar

- **Story, not montage:** define a value change (e.g., arrogant → humbled); camera angle carries power (low = dominant, high = losing, crane = reversal).
- **Film grammar:** respect the 180 line, 30° rule, cut mid-motion, mediums for exchanges, ECUs for decisions, wides for geography (`references/shot-grammar.md`).
- **Collocated cuts:** open each cut with the subject where the viewer's eye already is; hide big angle changes inside a whip pan (`cut_audit.lua` non-whip mean jump `< 0.05` screen widths).
- **Anime impact & pacing:** ration hit-stop, impact frames, speed lines, and flashes to `3–4` key hits/minute. Contrast fast blocks (`0.25–0.7 s` cuts) with held beats (`1.5–3 s` readable beats), while keeping actual motion snappy (`0.08–0.22 s` with anticipation).
- **Connective tissue:** use `sc.gap(at, dur)` between KOs and vary the beat (wind-up, reaction turn, environment, look, body on floor).
- **Faces & physical contact:** 4–5 drawn expressions per actor (`1024 px`), eyes/mouth unobstructed. Strikes are measured to touch surfaces; hits trigger physics fracture/ragdoll or authored tumble.
- **Audio variety:** `40–60` sound roles/minute via `roblox-sfx`, signature sound per move, variant cyclers with pitch jitter for generic hits.

## Workflow

### 0. Intent (`design/cutscene.md`)
Record why these characters, the value change, staging geography (screen-left/right, camera zone), and the beat table. Prefer clear rivals and plain rigs (capes/armor fight poses).

### 0b. Storyboard (approve before any timeline)
Read `references/storyboard.md`. Produce:
- A shot table in `design/storyboard.md` (number, time, camera, action, effects, sound + global rules).
- One sketched panel per shot via `scripts/storyboard/sketch.py` → `python <roblox-cutscene>/scripts/storyboard/render.py design/storyboard` (inspect `sheet.png`; red = camera, blue = effects).
- Pre-build check: rig limits, facing/eyelines, canon, engine reach, mobile-heaviest shot, shared template shots.
- Wait for user approval before writing keyframes.

### 1. Scaffold
```bash
python <roblox-cutscene>/scripts/new_project.py "<projects>/<Name>" --name "<Title>"
```
Creates `design/`, `build/timeline.py`, `faces/spec.json`, and copies the engine (`--update-engine` refreshes it).

### 2. Set
Build or prepare the ground set (move obstructing props to `ServerStorage`, never delete), offset secondary sets beside existing ones, raycast ground height for `ORIGIN`, use env presets (`sc.env_preset` + `sc.set_env`) for mid-scene shifts, and take one wide edit-mode frame first.

### 3. Cast & faces
Clone real Roblox rigs (never hand-built replicas; summoned humanoids are rigs too) into `ReplicatedStorage.CutsceneActors/<Name>` (`HumanoidRootPart` anchored, rest unanchored, `CanCollide` off, name display off, broken welds removed, `hair` in hair part names). Draw original faces with `faces.py faces/spec.json faces/out` (`1024 px`) or slice user-supplied sheets with `scripts/cut_sheet.py`, upload with `upload_images.py` (needs `ROBLOX_API_KEY` and `ROBLOX_USER_ID`), and verify on real heads (hats/masks may need a small weld `C0` lift).

### 4. Effects, sound & destruction
- **Signature move kits:** build or reuse with **`roblox-vfx-headless`** (`kits.py list/add/check`), load with `sc.load_kits`, play via `sc.fxkit(t, kit, caster=, target=)` and align reactions to `k["hits"]` (or darkest `k["dims"]`).
- **Small bursts (`VFXKit`):** Dust/Poof/HitShards layers via `roblox-vfx-headless` (`LightEmission = 0` for toon smoke).
- **SFX:** `roblox-sfx` spec/find/probe/report/pick; verify titles and cycle variants via `sc.sfx_var`. Shared bank lives at `<roblox-cutscene>/assets/sfx/bank.json`.
- **Speed lines & fracture:** `make_lines.py` for overlays; `scripts/fracture/fracture.py` (Voronoi GLB → Model) for physics building destruction. Details in [references/cutscene-dsl-and-qa.md](references/cutscene-dsl-and-qa.md).

### 5. Timeline (`build/timeline.py`)
Author beat-by-beat using `scripts/cutscene/dsl.py` and `scripts/cutscene/poses_r6.py`. Include a limb-range/self-intersection audit that fails the build on invalid poses. Run `python build/timeline.py` to print the shot table and verify zero gaps.

### 6. Install & preview frames
Serve the project on `127.0.0.1:<port>` and run `install.lua`, `preview.lua` (and `install_kits.lua` if using kits) via `execute_luau` — or use `make_bundle.py <project> --upload` + `install_bundle.lua` when Studio MCP blocks localhost HTTP. Check numbers first (`_G.CSO()`, `_G.CSA()`, `cut_audit.lua`, `facing_audit.py`), call `_G.CSF(t)` before each `screen_capture`, and clear preview ghosts with **`_G.CSX()` before every Play**. Reset `CurrentCamera.CameraType` to `Fixed` (FOV `70`) via `task.delay(1.5, ...)` after Studio work.

### 7. Playtest, record & review
A review is a **recorded video** of the whole cutscene (not just stills). Run all review gates (no teleports, no interpenetration/jitter, color match vs stills, 10 fps strips of fast moves), probe the live `Client` datamodel when debugging, and never bring Studio to the front unasked. Full commands and OBS final delivery rules live in [references/cutscene-dsl-and-qa.md](references/cutscene-dsl-and-qa.md).

## References

| File | Read when |
| --- | --- |
| [references/cutscene-dsl-and-qa.md](references/cutscene-dsl-and-qa.md) | VFX kit wiring, SFX/fracture setup, DSL & staging rules, install/bundle fallback, review gates, OBS delivery |
| [references/storyboard.md](references/storyboard.md) | Step 0b: shot table, sketch conventions, pre-build check, approval |
| [references/shot-grammar.md](references/shot-grammar.md) | Shot sizes/FOV/distances, angles, moves, cutting, continuity, readability |
| [references/traps.md](references/traps.md) | Before staging and whenever anything looks wrong |
| [references/engine.md](references/engine.md) | Data tracks, events, physics, target specs, runtime layout |
| [references/faces.md](references/faces.md) | Authoring `faces/spec.json` |
| `scripts/cutscene/dsl.py` / `poses_r6.py` | Authoring API and R6 pose conventions |
