# Studio Calibrations, Pro-Pack Metrics & Silent Traps

## 1. Studio Calibrations (Sim vs Real Roblox Studio)

Trust these measured facts over older assumptions:

- **`ParticleEmitter.Size` = HALF the drawn width** (`Size = 4` draws `8` studs). Builders author visible width; `sim/effects/roblox_units.py` (`to_roblox_units()`) halves `Size` on write (`sizeConvention: "roblox"`).
- **HDR Tone-Mapped `Brightness` (96-cell grid, rms 15.5/255):**
  - `display = T(alpha * colourLinear * Brightness * 0.637 + ...)`, where `T(x) = 1 - exp(-x^1.314)`.
  - **`Brightness = 1` is DIM**, `5` is mid, **`10` is full saturated colour**, `25–40` is pastel-bright without flat clipping.
  - **Negative `LightEmission` is real** (down to `-10`): subtracts background on pale stages for dark flame edges, burns, and halftone shading.
  - Enable `"brightness": "studio"` in effect `stage` to match Studio HDR and negative `LightEmission`. Author real Studio values: body layers `LightEmission = 0`, `Brightness = 8–16`; additive lines `4–6`; soft glows `2.5`; dark twins `~3.5`.
  - Remaining sim gap: sim adds overlapping bright layers in display space (slightly larger white core than Studio); `Neon` meshes are outside this option.
  - Re-calibrate with `scripts/offline/calib_brightness.luau` + `sim/effects/calib_brightness_studio.json` + `calib_measure.py` + `calib_fit3.py`.
- **`SurfaceAppearance` emissive saturates, never blooms:** white-hot comes from `Neon` or `LightEmission` particles. Emission colour = surface colour × `EmissiveTint`.
- **`PointLight`s light surfaces in Studio** (sim only shows them under `"lighting": "future"`): fade lights out so they don't paint bands on nearby meshes.
- **No mesh UV scroll in Roblox:** animate meshes with `Size`, `CFrame`, `Transparency`, or `SurfaceAppearance.Color`.

## 2. Measured Pro-Pack Patterns (22 Open-Source Packs)

Summary of 2,955 emitters, 182 beams, 330 VFX meshes (full study & licence table in [os_pack_study.md](os_pack_study.md)):

- **Colour via `Brightness`, not additive stacking:** median `10`, p90 `40` (`>1` on 74%); `LightEmission = 0` on 50%; `LightInfluence = 0` on 94%; negative `LightEmission` on 10%.
- **Black backing pairs:** same texture, dark, `LightEmission = 0`, `1.0–1.25×` size behind bright strokes (53 pairs).
- **Few particles, many layers:** `EmitCount = 1` on 57% (`≤3` on 82%); big hit ≈ 25–30 layers, ~230 particles, `2 s`; staggered `EmitDelay` (p50 `0.4 s`).
- **Flipbooks & orientation:** 50% flipbooks (mostly `4x4`, `OneShot`, hard-edged, lifetime median `0.4 s`). Non-billboard: `VelocityParallel` 31%, `VelocityPerpendicular` 26%; animated `Squash` 34%; `ZOffset` 63% (`-5..40`); `Drag` 38% (median `5`).
- **Meshes:** `Start → End` tweens (`0.45–0.7 s`, size `×1.9` median, `90°` turn), `Neon` 68% (hemisphere dome, bowl, annulus, frustum, cylinder, shard ring, spike crown).
- **Slashes:** 2–5 curved flat beams (60% non-camera-facing, width `8` studs, `20` segments) with drawn ribbon textures, faded via transparency scaling `1 → 2`.
- **Curling embers:** off-centre dot texture + `RotSpeed = 250`.

## 3. Silent Studio & Sim Traps

### Meshes, Orientation & Assets
- **OBJ → FBX flips 180° around Y:** always convert via `sim/mesh/obj_to_fbx.py` or `scripts/offline/obj2fbx.py`.
- **`SurfaceAppearance` only on `MeshPart`:** parenting to a plain `Part` breaks the whole kit (`sa_parent_check.py` / `build_check.luau` catch it).
- **Preload `SurfaceAppearance` maps by ID**—never pass bare `MeshId` strings to `PreloadAsync` (loads as image, throws asset type error); pass the `MeshPart`.
- **"Asset content representation is being generated"** can persist for 30+ min on fresh uploads and sticks for the session; retry Play a few minutes later or restart Studio. Hide textured meshes under the floor at `t = 0` to prevent 1 s untextured flash.
- **Small creature meshes blur at giant boss scale:** build jointed block rigs driven by FK `CFrame` tweens instead.
- **Ball `Part` insides are culled:** use an inverted/self-lit `Neon` mesh sphere for sky domes.
- **Streak particles on spinning parts become vertical sticks:** attach a `Trail` to a non-spinning carrier riding the same path.

### Lighting, Blend, Cameras & Highlights
- **Additive white stacks into blown-out discs on large orbs:** shrink core glow, tint swirls, place a non-`Neon` body under a spinning textured shell.
- **Stacked additive glow washes cel colour white:** keep flat cel body (`LightEmission = 0`) and put glow on a dedicated soft additive layer behind it.
- **Darken night shots with Lighting, not `ColorCorrectionEffect`:** a lingering grade tints every effect.
- **A `CFrame` tween takes the short path** (260° turns −100°, 720° doesn't spin): use `{"do": "spin", target, axis, rate, time}`.
- **Camera cut lost during running tween in Roblox:** kits must cancel running camera tweens on every camera event.
- **Close-up lens clipping:** allow for hats/6.8-stud cloaks (keep end close-ups 4–5 studs, look away from sun, cut `linger` smoke on non-ultimates).
- **Wide shots & ground z-fighting:** check camera vs scene buildings; place ground decals at `y ≥ 0.2–0.3` (sim floor z-fights at `0.03`).
- **`Highlight` gotchas:** does not fill when camera is inside a mesh; switches 1 frame before parts show; outline is a `1.06×` back-face copy (turns translucent parts solid white—use opaque); on extreme close-ups use solid colour frames instead of two-tone silhouette impact frames. Sim draws `Highlight` only with an explicit `Adornee` (`{"Ref": "..."}`).
- **Two stacked greyscale `ColorCorrection`s** clamped now; `TL.flash()` resets `Brightness` to `0`—put flashes on their own `grade() | {"name": "Flash"}`.
- **Glass refraction & DOF:** Glass hides particles behind it and fails on mobile (`"device": "mobile"` previews without it)—always add non-glass fallback. DOF treats particles/beams/transparent meshes as zero-depth—use pre-blurred textures for near bokeh.

### Timelines, Characters & Physics
- **Luau 200-local cap per function:** `studio_kit.js` stores template instances in table `I[n]`.
- **200,000-char script Source cap:** `execute_luau` / install scripts cannot assign `.Source > 200k`. Rojo sync has no cap (or upload as `ModuleScript`s in a private Model via `LoadAsset`). Real budget is cast cost (~10 ms / 1,000 timeline events).
- **Emitter under `Attachment` ignores `Shape`:** put shaped emitters directly on the `Part`.
- **`path` overwrites initial rotation:** put tilts in `offset`, not starting `CFrame`.
- **Anchored ropes (whips/tendrils):** pin root and animate points independently—never `path + lag`.
- **`timescale = 0` freezes newly emitted flares:** emit only sparks/bursts in stopped time or clear flares first.
- **`Enum.EasingStyle["Constant"]` throws in Roblox:** treat as step key with fallback.
- **Vanish/appear fade keys need `snap: 0`** or mid-fade frames turn black; toggle hair/ink outlines with body.
- **Live character joints:** `{game = true}` keeps root under game physics and drives `Motor6D.Transform` on `Stepped` (Animator overwrites `RenderStepped`). Use `{screen = false}` for other players' moves so their grades/flashes never blank local players' screens.
- **Two fighters:** place rig + actor (`"@target"`) at `[0,0,0]` in world space; track positions programmatically (`dummy` faces `-Z` at yaw `0`).

### Video Capture & Subprocess Notes
- Browser `app.captureFrame(t, 1920, 1080, q)` POSTs data URL strings (~3–4 fps in fronted tab, throttled in background). Start loop un-awaited, poll progress externally, retry failed POSTs, and resume on crash. Wait in hidden tabs with `MessageChannel`, not `setTimeout`.
- Call `ffmpeg` from Python with `-nostdin`, `stdin=DEVNULL`, `capture_output=True` (on Windows add `creationflags=0x08000000`).
- Always run `scripts/offline/take_frames.py` in order (MP4 index seeking drifts up to `0.15 s`); align takes with the `0.07 s` white corner square at `t = 0`.
- Capture Studio **focused and un-minimized**; hide tutorial cards.

## 4. Performance & Profiling

- Prefer one-shot `:Emit(n)` over continuous `Rate`; keep aura lifetimes `< 1 s` to limit mobile overdraw.
- `LightEmission` is free brightness; real `PointLight`s cost every frame (use one pulsed `~0.3 s` light on typical impacts).
- Profile real cost in Studio with `rbx-perf-profiling` and `rbx-scene-analysis` skills—measure frame cost rather than guessing.

## 5. `CALIBRATE` Items (Inferred in `sim/`, Verify in Studio)

Before relying on fine detail, compare sim JSON against phase-frozen Studio captures for:
`Drag` (halvings/s), `Squash` exponent, Disc `ShapePartial`, flipbook frame order, `Beam` texture `V` orientation, `VelocityPerpendicular` in-plane axes, bloom threshold scale, and `FF_FRAG` ForceField fresnel rim (`"FFRim"`).
