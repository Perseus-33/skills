# Roblox SFX: Probe, Selection, Mix & Traps

Companion reference for [SKILL.md](../SKILL.md). Holds the live measurement record, spec/mix schema, script workflow, generated module details, and known traps.

## 1. Live measurements (Creator Store toolbox)

Verified against Studio (`placeId 0`, unsaved place):

| Question | Answer |
| --- | --- |
| Does `toolbox-service/v1/marketplace/3` need auth? | **No.** HTTP 200, up to 1000 results (e.g. `footstep`). |
| Does `items/details` need auth? | **No.** Full metadata: `audioType`, artist, votes, `isFree`. |
| Can you download the audio file for waveform analysis? | **No.** `assetdelivery` v1 and v2 both return 401. |
| Does an unowned free audio id load in an unpublished place? | **Yes.** 40 of 40 candidates returned `IsLoaded = true`. |
| Does `Sound:Play()` work in edit mode? | **Yes.** Audible in Studio without a playtest. |
| Is the toolbox `duration` field trustworthy? | **No.** Real 0.500 s sounds list as `0`; 2 of 8 shipped picks disagreed by >25%. |

Because `assetdelivery` is 401, selection relies strictly on **listing metadata + measured Studio `Sound.TimeLength`**. `find_sfx.py` stores the listing duration as `listed_duration` so nothing downstream mistakes it for real data; `pick.py` flags `listing_was_wrong` whenever the two disagree by more than 25%.

## 2. Spec schema, takes, and mix

One entry in `spec.json` per gameplay role (ready-made starter: `examples/spec.example.json`):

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

| Role field | Default | Effect |
| --- | --- | --- |
| `kind` | — | `SoundEffect` or `Music`. Mismatches are scored down heavily so Music tracks never fill a footstep role. |
| `min_len` / `max_len` | — | Required measured `Sound.TimeLength` band in seconds. |
| `volume` / `looped` | — | Passed straight through to `SoundBank.luau` and `install.lua`. |
| `takes` | `3` (one-shots), `1` (`Music` / `looped`) | Gate-passing takes `pick.py` keeps (best score first). Request `--per-role` >= 2× this. |
| `group` | inferred (`ui_*`→UI, `vo_*`→Voice, `Music`→Music, `amb*`/looped→Ambience, else SFX) | Target `SoundGroup`. |
| `ducks` | `false` | Dips `Music` while playing (big hits, stingers, announcer lines). `Voice` always ducks. |
| `vary` | `0.06` (one-shots), `0` (loops/Music/Voice) | Pitch half-range (±6% ≈ ±1 semitone; level wobbles ±1.5 dB). Set `0` for stingers. |
| `pitch` | `1.0` | Base `PlaybackSpeed`. |

Slider levels are **positions**, mapped to gain via `v * v` (so `0.5` ≈ `-12 dB`). Duck defaults (`-12 dB`, `0.08 s` attack, `0.4 s` release) are standard starting values; lengthen `release` if music pumps between lines.

If `pick.py` prints `only N/M takes passed`, raise `--per-role`, widen the query, and re-probe to avoid repetitive playback.

## 3. Command reference

Run from the skill folder (`<roblox-sfx>`):

```bash
# Full spec pipeline
python scripts/find_sfx.py spec examples/spec.example.json --out work/candidates.json --per-role 6
python scripts/emit_probe.py work/candidates.json --out work
# 1) execute_luau work/probe.lua      -> "created N sounds across M roles"
# 2) execute_luau work/report.lua     -> save verbatim CSV output to work/report.txt
#    (if any row is loaded=false, re-run report.lua ONCE before treating it as failed)
python scripts/pick.py work/candidates.json work/report.txt --out work/manifest.json
# 3) execute_luau work/cleanup.lua    -> removes SoundService.SFXProbe BEFORE saving
python scripts/emit_bank.py work/manifest.json --out work
# 4) execute_luau work/install.lua    -> builds SoundService.SFX + SoundGroups
# 5) execute_luau work/tour.lua       -> plays every take in order (task.delay) for ear review

# One-off lookup (no spec needed)
python scripts/find_sfx.py search --query "wolf howl" --kind SoundEffect --limit 20
```

Flags:
- `find_sfx.py spec <file> --out <json> --per-role <N>`: search all roles.
- `emit_bank.py <manifest.json> --out <dir> [--allow-holes]`: refuses unfilled roles unless `--allow-holes` is explicitly passed.

## 4. Shipped files & runtime architecture

| File | Destination | Contents |
| --- | --- | --- |
| `SoundBank.luau` | `src/shared/Config/` | Data only: role → `id`, `length` (take 1), `takes`, `volume`, `looped`, `pitch`, `vary`, `group`, `ducks`, `credit`. |
| `SoundMix.luau` | `src/shared/Config/` | Data only: slider levels per group + duck (`db`, `attack`, `release`). Optional at runtime. |
| `Sfx.luau` | `src/shared/` | `Sfx.play(role, parent, pitchVary)`, `Sfx.preload()`, `Sfx.stop()`, `Sfx.setVolume(group, 0..1)`, `Sfx.getVolume(group)`, `Sfx.duck(seconds)`. |
| `install.lua` | `execute_luau` | Builds `SoundService.SFX/<role>` (`<role>@2`, `@3` for extra takes) and `SoundService.Master/<group>` without Rojo. |
| `tour.lua` | `execute_luau` | Plays every take spaced by real length via `task.delay` (avoids `task.wait` losing MCP output). |

**SoundGroup routing:** `Sfx` creates `SoundService.Master` containing `Music`, `SFX`, `UI`, `Ambience`, and `Voice`, and sets each child group's `Volume` explicitly to `master² * slider²` (× duck for `Music`), keeping `Master.Volume = 1`. Do not rely on undocumented nested SoundGroup multiplication. Overlapping `Sfx.duck(seconds)` calls use a counted tween so music stays dipped until the last duck ends.

**Backward compatibility:** single-`id` manifests still emit cleanly (with repeat-risk warnings). Passing `pitchVary = 0` plays straight; `nil` uses the role's `vary`.

**Runtime invariants:**
- Nothing outside `SoundBank.luau` names an asset id; gameplay calls `Sfx.play("role", parent)`.
- Every entry point in `Sfx.luau` is `pcall`-isolated and returns `nil` on failure so missing audio never breaks gameplay.

## 5. Traps

- **Listing duration is wrong:** never skip the Studio `probe.lua` → `report.lua` round trip.
- **Do not search audio via MCP:** third-party MCP audio search returned HTTP 403; use `find_sfx.py` against the unauthenticated toolbox endpoints directly.
- **Zero ear/waveform visibility:** always run `tour.lua` for human judgment when taste matters; the picker only sees metadata and `TimeLength`.
- **Free packs ≠ free audio:** packs require taking into an account; individual Creator Store audio ids load directly without ownership.
- **`Volume = 0` in `probe.lua` is deliberate** so 40 sounds resolving simultaneously do not blast Studio.
- **Creator id 1 (Roblox stock, `91207...` ids)** receives a scoring bonus for reliability and longevity.
- **Custom generated audio:** only when explicitly requested by the user (overrides the library default). Pack sounds into a few audio sheets with silence gaps to protect monthly upload quotas, play via `TimePosition` + stop timer from an offsets table, check spectrograms & `PlaybackLoudness` via a silent SoundGroup, and deliver WAVs + track list for ear review.
