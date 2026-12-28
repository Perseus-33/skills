# Register and dispatch a move

Paths below start at `animations/vfx/`. Inspect `play(id)` in `PlaytestArenaUI.client.luau` before changing a router. The UI checks direct cutscenes first. Register each effect on the path that actually plays.

## 1. Clip and catalog

- Match the exact ID across the single KeyframeSequence, `animations/exports/rbxm/<id>.rbxm`, scene clip keys and UI dispatch. The HUD registers packed sequences with KeyframeSequenceProvider, sorts their names and builds All from them. A catalog row alone creates no button. Track loading caches per Animator, uses Action4 and loops DuelIdle by default.
- For catalog moves add a unique `MoveCatalog.Moves` row with `id, displayName, category, batch, rarity, pointsCost, damageMult, primaryColor, accentColor, markers, assetId`. Optional fields are `description, palette, defenderReaction, robuxPrice`. Categories are Core, Special, Finisher and Victory. Studio preview uses local clips even with `rbxassetid://0`. `GetMove` indexes only Moves. Legacy IDs can remain outside the catalog.
- `GetDefenderReaction` uses explicit policy first. Catalog defaults are None for Victory, Reaction_FlybackSkid for Finisher and HitReaction otherwise. Legacy IDs check LEGACY_REACTIONS before prefix/name defaults. Verify any named reaction clip exists. The HUD tier override applies only to HitReaction, HitReaction_Strong and HitReaction_Crit. Knockdown and Reaction_* use the knockdownTrack slot. None and Custom load neither.
- Inspect the real KeyframeMarkers. Batch 11 metadata differs from the exports. SwordPlant has Draw/Plant/Rune, GravityFlip has Lift/Invert/Land and ChampionStatue has Pose/Petrify/Crown. SupernovaClap also has Compress. Do not infer event timing from metadata.

## 2. Direct CutscenePlayer route for new moves

1. Require the definition in the UI from `./cutscenes/<Module>`. Top-level Luau files there are packed automatically. Check the module count before adding one. Use a matching `CutsceneEntry` with def, spacing, label and optional solo. The existing table is named `SWORD_CUTSCENES`. Extend or generalize dispatch before ordinary track loading and return after `playCutscene(entry, character)`.
2. Match spacing to authored marks. Four sword finishers use 6.5. SwordSlash has a separate earlier branch calling `SwordSlashCutscene.Build(tier)` with spacing 6.0 and Strong on Auto. Victory_SwordPlant uses spacing 0 and solo=true. It hides the dummy, passes nil victim and restores the dummy on finish or cancel.
3. `playCutscene` currently asserts the steel_slash folder exists before protected decode. For another family select its packed key explicitly or skip an unnecessary atlas. Keep the optional burst callback safe on decode failure. Clear the sprite, restore panel state and clear inCutscene in onFinish. Store the returned cancel in cleanups.
4. Do not also equip the legacy prop, start another track, bind the router or install PlaytestDuel for this invocation. Victory_SwordPlant illustrates a catalog ID with an earlier direct route. Maintain batch membership if the catalog also exposes a batch path.

## 3. Batch and legacy paths

- In `VFXRouter.luau` keep `BATCH11_VICTORIES` and `BATCH11_FINISHERS` through `BATCH15_FINISHERS` aligned with catalog category and batch. Match the exact ID in the corresponding `batchN/BatchNVFX.luau` PlayVictory or PlayFinisher handler. A new batch needs its require, dispatch branch, particle counter, builder inclusion and UI tab/filter mapping. Missing membership can fall through to plain track playback.
- The UI calls `PlayVictory(id, track, character)` for catalog Victory-prefixed IDs. For catalog attacks it calls `PlayFinisher(id, track, targetPart, character, defenderTrack, knockdownTrack, nil)`. This already calls BindImpact. Batch handlers start playback. Save returned unbinds in cleanups. Core and Special catalog attacks need explicit dispatch to avoid the generic finisher and atlas path.
- Align the batch marker listener, `CombatFeel` preset, router `ANIME_IMPACT_CUES`, optional `POLISH_PROFILES` and UI `bindAtlas`. Default contact is Head on Hit. OneInchShock uses Burst for the delayed impact and AstralSoulSlap targets UpperTorso. Router audio listens to catalog markers for batches ≥12 and Hit/Charge/Nova otherwise. `IMPACT_TINTS` applies to fallback Hit flashes.
- Legacy attacks use `playLegacyAttack` with one `BindImpact` and the family handler. Map the shared sheet stem explicitly, including batch7Sheets or batch8Sheets where appropriate. Legacy victories use `playLegacyVictory`. Reaction previews, Knockdown, DuelIdle, SlapWindUp and bare Victory have their own plain track branch.
- Verify All and the correct batch filter. The first four tabs map to batches 12–15, the fifth to 11, the sixth to All. Labels infer Victory and Finisher from ID spelling.

## 4. Keep the harness separate

`PlaytestHarness.client.luau` is a standalone diagnostic HUD. The builder installs only PlaytestArenaUI as a LocalScript. No move registration belongs in the harness. When testing it separately, 1–4 select Daylight, WarmAfternoon, Overcast and Sunset. F calls FlashImpact with trauma and FOV punch. R only calls CombatFeel.Reset. Use the arena HUD for actual cancellation. Avoid installing duplicate hotkey listeners.
