---
name: roblox-sfx
description: Source, verify and wire the sound for a Roblox game from the Creator Store by asset id - footsteps, gunshots, animal calls, UI clicks, ambience, music - with no upload, no Open Cloud audio quota and no API key. Searches the same unauthenticated toolbox endpoints Studio's own audio tab uses, then PROVES each candidate in Studio (IsLoaded plus a measured Sound.TimeLength) before anything is chosen, because the toolbox's own duration field is wrong often enough to be dangerous. Emits a SoundBank data module (2-3 verified takes per role, rotated with no immediate repeat), a SoundMix of SoundGroup levels with music ducking, an Sfx runtime helper that fails inert, and an install script so the bank can be heard in an open place immediately. Use whenever the user wants sound effects, audio, SFX, music or ambience for a Roblox game, wants sounds found and wired rather than dragged in by hand, is picking audio for a build, or asks why a Sound is silent, has no length, or will not load in their place.
---

# Roblox sound, by id, verified

> **First time on this machine?** Check `LOCAL.md` in this folder. If missing, copy `LOCAL.template.md` to `LOCAL.md` and fill in your local paths and tool locations (never committed/shared).

In this file `<roblox-sfx>` means this skill's folder.

**Core fact:** A free Creator Store audio asset plays by id in an unpublished, unsaved place with no API key, no ownership, and no upload — keeping audio off the Open Cloud import quota (create-only). So the Creator Store library is the **default**, not a fallback (only generate custom audio sheets when the user explicitly asks for custom-made sounds).

```
spec.json  (roles: what the game needs a sound FOR)
  -> find_sfx.py     unauthenticated toolbox search -> candidates.json
  -> emit_probe.py   probe.lua + report.lua
  -> Studio          create the Sounds, then MEASURE them   <- the gate
  -> pick.py         three gates, then score -> manifest.json
  -> emit_bank.py    SoundBank.luau + SoundMix.luau + Sfx.luau + install.lua + tour.lua
```

Search produces **candidates**. Studio produces **facts**. Only facts choose.

## Core rules

1. **A listing is a claim; `Sound.TimeLength` is a measurement.** Never gate on `listed_duration` — toolbox durations are frequently wrong (real 0.5 s sounds listed as `0`).
2. **Two Studio calls, never one.** `execute_luau` drops output if it yields, and a `Sound` needs a beat to resolve. Run `probe.lua` (creates muted sounds, returns immediately), wait a beat, then run `report.lua` (returns `role,id,loaded,length` CSV). If any row shows `loaded=false`, run `report.lua` **once more** before rejecting it.
3. **Three mandatory gates (in order):**
   - `IsLoaded == true`
   - `TimeLength > 0`
   - `min_len <= TimeLength <= max_len`
   Search score only breaks ties. An unfilled role is a **failure** (`emit_bank.py` refuses unless `--allow-holes` is passed).
4. **Never ship one take for a frequent one-shot.** Default to `takes = 3` (`1` for `Music`/`looped`); `Sfx.play` rotates with no immediate repeat plus small pitch/volume wobble (`vary = 0.06` default).
5. **Nothing outside `SoundBank.luau` names an asset id**, and every `Sfx` entry point is `pcall`-isolated so missing audio never breaks gameplay.

## Quick start

From `<roblox-sfx>`:

```bash
python scripts/find_sfx.py spec examples/spec.example.json --out work/candidates.json --per-role 6
python scripts/emit_probe.py work/candidates.json --out work
# execute_luau work/probe.lua   -> "created N sounds across M roles"
# execute_luau work/report.lua  -> save verbatim output to work/report.txt
python scripts/pick.py work/candidates.json work/report.txt --out work/manifest.json
# execute_luau work/cleanup.lua -> removes SoundService.SFXProbe BEFORE saving
python scripts/emit_bank.py work/manifest.json --out work
# execute_luau work/install.lua -> SoundService.SFX + Master/<group> SoundGroups
# execute_luau work/tour.lua    -> plays every take in order for human ear check
```

One-off search without a spec:

```bash
python scripts/find_sfx.py search --query "wolf howl" --kind SoundEffect --limit 20
```

## Minimal `spec.json`

```json
{
  "name": "farm",
  "mix": {
    "levels": { "Master": 1, "Music": 0.7, "SFX": 1, "UI": 0.9, "Ambience": 0.8, "Voice": 1 },
    "duck":   { "db": -12, "attack": 0.08, "release": 0.4 }
  },
  "roles": [
    { "name": "sheep_bleat", "query": "sheep bleat", "kind": "SoundEffect",
      "min_len": 0.3, "max_len": 4.0, "volume": 0.5 },
    { "name": "ambience", "query": "countryside ambience", "kind": "Music",
      "min_len": 20, "max_len": 300, "volume": 0.2, "looped": true }
  ]
}
```

## Key caveats

- Because `assetdelivery` returns 401 without a cookie, there is no waveform or loudness analysis here; run `tour.lua` so a human judges taste.
- Do not search audio via third-party MCP search tools (HTTP 403); `find_sfx.py` calls the unauthenticated toolbox endpoints directly.
- Creator id 1 (Roblox stock, `91207…`) gets a scoring bonus for long-term reliability.
- `Sfx` explicitly computes child `SoundGroup.Volume = master² * slider²` (× duck for `Music`) rather than relying on nested group multiplication.
- Remove `SoundService.SFXProbe` via `cleanup.lua` before saving the place.

## References

- [references/probe-and-bank.md](references/probe-and-bank.md): Live measurement table, full `spec.json` role/mix schema, script flags, generated file specs (`SoundBank`, `SoundMix`, `Sfx`, `install.lua`, `tour.lua`), SoundGroup internals, custom audio-sheet override, and traps.
- `examples/spec.example.json`: 8-role starter spec proven in Studio.
- `scripts/`: `find_sfx.py`, `emit_probe.py`, `pick.py`, `emit_bank.py`.
