# Harvester Route & `VFXKit` Luau Emission

The harvester is a **reference and prototype tool**—it ships tooling only and **no harvested effects**. Keep your extracted library strictly **outside** this skill folder (configured via `ROBLOX_VFX_LIB` in `LOCAL.md` or `--lib <dir>`):

```text
<ROBLOX_VFX_LIB>/
  harvested/        # raw intake (never write straight to recipes/)
  recipes/*.json    # curated portable JSON recipes
  compositions/     # optional timelines over your recipes
  index.json        # built by classify_lib.py
  .cache/           # regenerable texture thumbnails & tag caches
```

> **Licensing:** Read the licence of every pack you inspect ([os_pack_study.md](os_pack_study.md) section 10). Never redistribute extracted third-party packs or ship harvested textures/recipes as your own pack.

## 1. Two Intake Paths

### Path A: Offline `.rbxl` / `.rbxm` Files (No Studio, No Ownership)

Reads binary/XML files directly with pinned Lune 0.8.9—handles zstd chunks, `Tags` properties, and `FlipbookLayout = Custom` (`FlipbookSizeX/Y`, `ShapePartial`). Executes **no scripts** from untrusted files:

```bash
python -P scripts/offline/harvest_files.py --work <empty dir> <file.rbxl> <file.rbxm> ...
python -P scripts/offline/os_to_sim.py <work>/.../effects/<pack>/<effect>.json   # replay in sim
```

Produces full effect trees with timelines, recipes carrying recorded `EmitCount`/`EmitDelay`/`EmitDuration`, asset catalogue, preview sheets, and statistics.

### Path B: Creator Store / Studio Harvest (Owned Free Packs Only)

1. **Discover packs without auth** (`search_assets` returns 403 without Creator Store scope):
   ```bash
   curl "https://apis.roblox.com/toolbox-service/v1/marketplace/10?limit=20&keyword=vfx%20pack&sortType=3"
   curl "https://apis.roblox.com/toolbox-service/v1/items/details?assetIds=ID1,ID2"
   ```
   Sort by `capabilities.shouldSandbox`. Free assets with `shouldSandbox: true` **must be claimed manually** in your Roblox account (`Get` / `Add to Inventory`) before `InsertService:LoadAsset` succeeds. Exception: Roblox's own Particle Effects pack (`228304820`) loads without claiming.
2. **Drag pack into Studio Workspace** and start the localhost sink (port `48752` by default):
   ```bash
   python scripts/recipe_server.py                     # writes to <ROBLOX_VFX_LIB>/harvested
   python scripts/payload.py harvest --root Workspace.SomePack --out work/h.lua
   ```
3. **Verify bridge & run via `loadstring` over localhost** (official Studio MCP: `list_roblox_studios`, trivial `execute_luau`, `screen_capture`):
   ```lua
   local src = game:GetService("HttpService"):GetAsync("http://127.0.0.1:48752/payload/h.lua")
   local fn, err = loadstring(src)
   if not fn then print("COMPILE_ERROR " .. tostring(err)) return end
   return fn()
   ```
   - **Check `HARVEST_SCRIPTS` first!** `harvest.lua` flags backdoors (`require(<id>)`, `loadstring`, `getfenv`, `HttpService`, `InsertService`, `MarketplaceService`, `TeleportService`, escaped code) as `SCRIPT_FLAG`. If flagged, **do not press Play** until read/removed.
   - Expect `HARVEST_POSTED recipes=N len=M` (counts what reached disk, posted in batches of ~40).
   - **Always use `execute_luau` + `harvest.lua`**, never `inspect_instance` (which returns only 6 of 31 `ParticleEmitter` properties).

## 2. Verify, Classify, Search & Audition

```bash
python scripts/verify_vfx.py --lib "<ROBLOX_VFX_LIB>/harvested" --quiet
python scripts/verify_vfx.py --self-test            # proves defect checks can fail
python scripts/classify_lib.py --lib "<ROBLOX_VFX_LIB>"
python scripts/classify_lib.py --lib "<ROBLOX_VFX_LIB>" --sheet ring   # audit sprite tags!
python scripts/find_vfx.py --lib "<ROBLOX_VFX_LIB>" ice ring --layered
```

- **3 classification signals:** Values (100%: motion/timing), Sprite pixels cropped to 1 flipbook frame (97%: shape), Artist Name (29%: outranks both) → **98% coverage**.
- **Inferred emit counts:** When packs omit emit attributes, `harvest.lua` guesses `count = clamp(round(Rate * 0.1), 1, 250)` and flags `inferred: true` + `harvested_rate`. Review these visually—bad counts are the #1 reason harvested FX look wrong.
- **Preview one recipe (phase-frozen in edit mode):**
  ```bash
  python scripts/payload.py build --recipe "<lib>/recipes/X.json" --target "Workspace.__VFXTarget" --out work/b.lua
  ```
  Run via `loadstring`, reset `TimeScale = 1; :Clear()`, emit `EmitCount`, `task.wait(t)`, freeze `TimeScale = 0`, then capture early/mid/late over **both light and dark** backdrops.
- **Compare candidates:** `scripts/audition.py --at x,y,z` lays normalized candidates side by side without running `stage.lua`.
- **Texture portability:** `texture_portable: true` only checks for `rbxasset://` prefix—not existence. **5 valid stock paths:** `textures/particles/sparkles_main.dds`, `fire_main.dds`, `smoke_main.dds`, `textures/explosion.png`, `textures/sparkle.png`. **Dead paths (invisible):** `textures/smoke.png`, `textures/fire.png`, `textures/particle.png`, and other `textures/particles/*` files.

## 3. Curate & Emit `VFXKit` Luau Module

Harvest wide, ship narrow—never inline an entire 1,800-recipe library (~4.7 MB of Luau).

1. **Curate subset by role** (use `@burst`/`@loop` to lock emit mode because `emit()` fires burst layers and `setEnabled()` toggles continuous layers):
   ```bash
   python scripts/curate.py ...   # NAME=STEM|layers*countmul@burst|@loop
   ```
2. **Emit `VFXKit`** (`--compact`, plus `--data-dir` to split JSON strings into child ModuleScripts once nearing Roblox's **200,000-char Source cap**):
   ```bash
   python scripts/emit_luau.py --lib <game>/vfx/recipes --compact
   ```
   For multi-pack placeholder kits from a JSON spec (with automatic validation): `python scripts/assemble_kit.py --lib DIR --spec kit_spec.json --out <game>/work/vfx --names <game>/design/vfx.json` (`--self-test` verifies gates).
3. **Runtime usage** (drop `VFXKit` in `ReplicatedStorage`; see [CharacterVFX.server.lua](CharacterVFX.server.lua)):
   ```lua
   local VFXKit = require(game.ReplicatedStorage.VFXKit)
   local aura = VFXKit.build("MyAura", rootPart, { tint = Color3.fromRGB(255, 120, 40) })
   aura.setEnabled(true)
   local hit = VFXKit.build("MyImpact", rootPart, { offset = Vector3.new(0, -3, 0) })
   hit.emit(1.3)   -- opts: scale, tint, lifetime_mul, rate_mul, offset, suffix
   -- handle: emit(mult), setEnabled(bool), destroy()
   ```
   `tint` preserves the luminance ramp and replaces hue only (note: baked-colour textures tint murky; greyscale/alpha twins tint cleanly; black colour cannot be tinted).

## 4. Optional Compositions (`compose.py` / `emit_scenes.py`)

Compositions sequence harvested recipes via JSON timelines (`elements` + `timeline` + edit-mode `camera`):
- **Element kinds:** `recipe`, `beam` (harvested Beam between `from`/`to` or moving parts), `chain` (recipe strung along jittered points), `ring`, `part`, `light`, `group`, `bolt`, `trail`, `clone`/`model`.
- **Cue acts:** `emit`, `enable`, `show`, `hide`, `destroy`, `regen`, `warp`, `scale`, `radius`, `fade`, `light`, `spin`, `fly`, `spiral`, `burst`, `stagger`, `move`.
- **Anchors:** `A_Ground`, `A_Feet`, `A_Waist`, `A_Chest`, `A_Head`, `A_Air`, `A_Sky`, `A_Hand`, `A_Far`, or literal `[x, y, z]`.
- **Preview & ship:** `compose.py my_fx.json --lib <lib> --freeze 0.45 --out work/s.lua` (`stage.lua` moves Baseplate/spawn—scratch place only); `emit_scenes.py` outputs `VFXScenes` + `VFXDemo`.
- **Anti-pattern:** building visible shapes from Neon rings/parts instead of harvested recipes violates the retrieval principle. Use parts only as invisible carriers; size ring segments `24 + 2.4 * radius` (cap 64) and re-cue instead of rebuilding.

## 5. Portable Recipe JSON Schema

```jsonc
{
  "name": "MyImpact",
  "duration": 1.9,
  "texture_portable": true,
  "texture_refs": ["rbxasset://textures/particles/fire_main.dds"],
  "layers": [{
    "name": "Fire",
    "class": "ParticleEmitter",     // or Beam, Trail, PointLight
    "offset": [0, 0, 0],
    "parent_class": "Model",        // harvested provenance only
    "renders_in_place": false,      // true if parented under BasePart/Attachment
    "emit": {
      "mode": "burst", "count": 16, // burst | continuous | pulse | constant
      "inferred": true, "burst_window": 0.1, "harvested_rate": 160
    },
    "props": { /* typed Rojo-style values: NumberSequence, ColorSequence, NumberRange, Vector3, Enum */ }
  }]
}
```

## 6. Critical Harvester Traps

| Trap | Fix |
|---|---|
| `inspect_instance` reads 6/31 emitter props | Always harvest with `execute_luau` + `scripts/luau/harvest.lua`. |
| `GetFullName()` collides on sibling `Part`s | Key groups by instance ref; disambiguate paths with `#n`. |
| `PostAsync` fails on large packs (~2 MB) | Batch POSTs (~40 recipes); report saved count, never scanned count. |
| Generic names (`Part`, `Model`, `78`) | Climb to named ancestor (stop before root); single-layer falls back to layer name / asset ID. |
| `Attachment` under `Model`/`Folder` | Always parent to a `BasePart` (or emitters spawn at world origin). |
| `Model`-parented emitters draw nothing | Expected in packs (`renders_in_place: false`); judge only after rebuild. |
| Burst layer with `Rate > 0` streams forever | `VFXKit.build` zeroes `Rate` on burst layers; `verify_vfx.py` fails it. |
| `LightEmission = 1` washes pale arenas | Cut to `0.35–0.55` on bright maps; measure `% pixels > 250`; cap pulse lights ≤ `4`. |
| Harvested layer offsets displace embers | Use zero-offset twin or set `"centred": true` on composition element. |
| `execute_luau` drops prints if it yields | Run yielding work inside `task.spawn`, store status in a `StringValue`, read in next call. |
| Edit-mode `CurrentCamera.CFrame` snaps back | Always write `cam.Focus = CFrame.new(at)` alongside `cam.CFrame = CFrame.lookAt(eye, at)`. |
| `screen_capture` fails / times out | Maximize AND foreground Studio window; keep sky/ground in frame. |
| Third-party `robloxstudio-mcp` hangs | Dual servers on `48741`/`48742`: kill wrong one, TCP-forward `48741`, `POST /ready`. (Official MCP has no ports.) |
