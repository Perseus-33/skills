# Combat bank and transient mix

Read `animations/vfx/cutscenes/SwordCutsceneKit.luau` for `Kit.SFX`. These are the Creator Store IDs marked verified in source. Use the fields directly. Numeric IDs below take the `rbxassetid://` prefix.

| Field | ID | Intended role |
|---|---|---|
| unsheath | 9119742466 | Draw clang or softened slide |
| whoosh | 9125648149 | Fast approach |
| windSlash | 140180249061198 | Air cut |
| katanaSlash | 132229200249172 | Main blade transient |
| bladeSlice | 99190005176058 | Secondary edge |
| steelRing | 9119742967 | Metallic tail |
| sheath | 93359309770990 | Seat click |
| latch | 9116542106 | Short metal lock |
| shatter | 9114855870 | Ice fracture |
| collapse | 9113480915 | Body fall |
| rain | 9112852668 | Drizzle bed, signature only |
| rainDrops | 9114184211 | Drips, signature only |

`skid` uses the bundled `rbxasset://sounds/action_footsteps_plastic.mp3`. Keep that distinction in asset reports. Reject bomb and explosion samples including `impact_explosion_03.mp3`. A weather visual or Tier 3 label grants no audio exception. `VictorySwordPlantCutscene.luau` currently plays two rain beds contrary to the signature-finisher restriction. Flag that discrepancy during review and keep standard work SFX-only.

## Mix against a real event list

`SwordSheathCutscene.luau` gives a standard finisher reference. Values are scene seconds and authored controls. Life limits playback and says nothing about the measured recording length.

| Event | Host | Field | Pitch / volume / life |
|---|---|---|---|
| Unlock 0.62 | Saya mouth | unsheath | 1.18 / 0.60 / 0.62 |
| Drive 1.18 | Attacker root | whoosh | 1.14 / 0.72 / 0.42 |
| Hit 1.42 | Victim UpperTorso | katanaSlash | 1.00 / 0.90 / 1.05 |
| Same Hit | Same torso | bladeSlice | 1.05 / 0.80 / 0.80 |
| Same Hit | Same torso | steelRing | 1.30 / 0.42 / 0.90 |
| Slide 3.05 | Mouth | unsheath with swell | 0.78 / 0.36 / 0.45 |
| Sheath 3.55 | Mouth | sheath + latch | 1.05 / 0.90 / 0.75 and 1.62 / 0.54 / 0.25 |
| Shatter 3.92 | Torso | shatter | 1.12 / 0.78 / 1.05 |
| Collapse 4.46 | Torso | collapse | 0.92 / 0.84 / 0.85 |

Start with just the lead and the loudest transient. Add a softer edge only if contact stays distinct. For an unarmed move use a proven slap or crack at contact and a quieter energy or material tail. Clear room before the mechanical click or landing. Short turns can drop the extra layers. Listen from the actual camera and check overlapping peaks at the loudest hit. Lower competing layers before increasing the master.

## Bank changes

- Hand brand-new unverified IDs to `roblox-sfx` for toolbox search and Studio duration proof. Record role, creator, URI, target experience access, `Sound.IsLoaded` and positive measured `Sound.TimeLength`. Never infer duration from toolbox metadata or a successful preload call.
- Bound the load check outside the shot clock. With a positive playback speed, estimate remaining wall time as `(TimeLength - startOffset) / PlaybackSpeed`. Check the attack and tail against life and scene end. Skip unavailable samples without blocking the next cue.
- Recheck the active bank after changes. `SwordIaidoCutscene.luau` has a separate `IAIDO_SFX` table and preload path. Shared kit edits do not propagate there. Prefer the shared bank for standard scenes.
