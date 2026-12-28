# Build, transfer and test

## Read-only baseline

From the project root run `lune run skills/roblox-slap-playtest/scripts/check_arena.luau` with Lune 0.11.2 or a compatible runtime. The check loads the trusted MoveCatalog and deserializes the existing place. It compares packed scripts and exported clips, checks counts, enabled UI, clock and baked bloom, matches literal router sets to catalog finishers and victories, checks finisher atlas presence and verifies declared markers for batches ≥12.

The check assumes the current literal batch table format. It cannot prove new unpacked modules were included, atlas pixels match source, handlers fire, or Studio teardown works. A missing or stale place is a finding during a read-only audit. Leave it intact.

## Authorized game edits

After every game edit run the builder from the repository root. It **writes the place before all assertions finish**. Require exit zero and the final Verified line before transfer. A failed build can leave an invalid file at the expected path.

```sh
lune run animations/scripts/build_playtest_rbxl.luau
```

| Invariant | What to check |
|---|---|
| 61 clips | EXPECTED_CLIPS before and after serialization. One named KeyframeSequence per RBXM. Packed clips compare byte-for-byte after normalized serialization. |
| 27 impact atlases | 10 shared legacy stems plus 17 catalog finisher IDs. Verify saved chunk values and steel_slash. |
| 28 VFX modules | Six named root modules, seven cutscenes/kit modules, ten legacy modules and five batch modules. Enabled PlaytestArenaUI is a separate LocalScript. Verify copied sources and relative requires. |
| 14:00 daylight | ClockTime 14, TimeOfDay 14:00:00, Brightness 2, GlobalShadows on, Ambient #919191, OutdoorAmbient #AFAFAF. Zero baked BloomEffect. |
| Scene and markers | Both R15 rigs with 15 joints, Duel Arena, camera and spawn. Strong/Crit Stagger frames 10/13. Iaido Charge/Dash/Hit/Brake/Sheath frames 10/14/17/22/31 at 30 Hz. |

For atlas inputs use non-interlaced 1024×1024 RGBA8 PNGs in a 4×4 grid. Legacy directories scan `*VFX.luau` and `*_flipbook_4x4.png`. For each catalog Finisher the builder strips `SlapFinisher_`, prefixes each capital with an underscore, drops the first character and lowercases. For example, `SlapFinisher_CtrlZDelete` requires `animations/vfx/batch15/ctrl_z_delete_flipbook_4x4.png`. The packed key remains the full ID. Extra batch overview sheets do not count.

**Changing the baseline** requires an explicitly authorized expansion of the project invariants. Inventory added, reused and removed inputs per category first. A new clip and a new top-level scene module each add one to their own total. A new catalog finisher also requires its own atlas even on a direct route. A metadata edit alone adds no module. If scope permits the change, update EXPECTED_CLIPS, the savedAtlases and modules assertions as applicable, the project baseline, this check and affected guidance together. Preserve independent expected totals, require checks, marker tests and lighting rules. Never derive passing expectations from the build output or remove unrelated assets to hit a count.

Run strict Luau diagnostics separately. After verification push the exact artifact to the configured host and check scp's exit status.

```sh
scp roblox-slap-playtest.rbxl windows:C:/Users/studio/Desktop/roblox-slap-playtest.rbxl
```

For Tailscale, SSH, Duo or Moonlight setup use `remote-windows-studio` where installed. Report blocked transfer or unavailable Studio access explicitly.

## Mandatory Studio QA

1. Open the transferred place on the GTX 1650. Keep Studio Edit Quality Level within Level02–Level04. Start Play and confirm the ready count matches the clip total. Capture Output warnings and test the move from All and its batch tab when applicable. Try applicable reaction tiers. Check 1–4 moods and F quick KO independently.
2. Watch full speed and frame-step windup, impact, hit-stop, release and recovery. Check hand contact, grounding, prop alignment, screen edges, textures, audio sync and readability without bloom. Compare cold start and repeats. Tiers 1–2 recover promptly. Tier 3 holds the heroic final frame for 1.5–2.2 s through END_TIME with only breath or gaze. No DuelIdle snap. Mood fades only in the last 0.5–0.7 s.
3. Run separate passes for normal finish, R mid-shot, R mid-hit-stop, R during the victory hold, death of each participating character, character removal and replacement playback. For Iaido try R between Hit 2.38 and Release 2.60 s. Check immediate replay after every interruption.
4. On CutscenePlayer exits expect one onFinish (true on completion, false on cancel). Verify camera CFrame and Focus restored, Custom and FOV 70, 14:00 Daylight, original sky, no lingering grade, bloom, audio, props, highlights, IK or sprites. Check actor roots, anchoring, AutoRotate, touched joints, stopped tracks, restored speed/loop, dummy home and HUD state. Confirm no R15Cutscene binding, PreSimulation callbacks, CutsceneFX or CutsceneImpact remain.
5. For legacy previews use R to release PlaytestDuel, restore the saved FOV and unanchor the player. Arena.Reset finishes the selected mood. Inspect RouterPolishFX, batch folders and late callbacks. Allow particle counters to expire, then check for baseline recovery and no growth or duplicate triggers across repeats. Record the move, quality, interruption time, result and any checks still unobserved.
