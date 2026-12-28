# Trigger and own each voice

Paths are relative to `animations/vfx/`. Use the existing client modules and keep Luau `--!strict`.

## CutscenePlayer events

In a module under `cutscenes/`, require `./SwordCutsceneKit` as Kit. Call `Kit.preload()` early when possible. Its once-only guard starts a task that creates temporary Sounds for the bank, calls `ContentProvider:PreloadAsync(list)` under `pcall` and destroys the list's objects. The guard records the attempt even if loading fails. Never wait in setup or hooks.

In setup, with a paired victim and an existing sorted `Hit` event, merge this fragment into the returned hooks.

```luau
local torso = Kit.part(assert(scene.ctx.victim), "UpperTorso")
local play, mix = Kit.soundRig(scene)
return {
    update = function(t: number, _dt: number)
        mix(t)
    end,
    onEvent = function(name: string)
        if name == "Hit" then
            play("Slash", torso, Kit.SFX.katanaSlash, 1.00, 0.90, 1.05, false, 1.7)
            play("Ring", torso, Kit.SFX.steelRing, 1.30, 0.42, 0.90, false, 2.0)
        end
    end,
}
```

- `CutscenePlayer` samples tracks, calls update, then drains due events in array order. Use scene seconds after retiming. Iaido's source Hit is frame 17 at 30 Hz but its scene Hit is 2.38 s. Schedule later cues as separate events. Avoid parallel marker bindings or delayed tasks.
- `Kit.soundRig(scene)` calls preload. Its `play(name, host, soundId, pitch, volume, life, swell?, reverbDecay?)` uses `AudioSync.PlayAt` with identical pitch endpoints. Use a live BasePart. The katana mouth is off-stage without a saya. For solo scenes use the attacker.
- Call `mix(t)` every update. With positive life and normalized age u, gain follows `volume * attack * min(1, (1-u)*4.5)` until stop. Swell ramps over 0.10 s. Slash, Slice, Ring and Click receive EQ gains −8/+2/+4. Positive reverb decay adds wet −9 and dry 0. Volumes are authored. For optional variation choose bounded gain once per onset, never per frame.
- Voices are non-looped, stopped at life and registered for destruction with `scene.defer`. Effects parented to the voice follow it. Player cleanup runs in reverse order on completion, death, replacement or the UI's R cancel. Never depend on a final update for cleanup.

## Marker route

`AudioSync.luau` creates or reuses `SoundService.SlapSFX` (initial volume 0.85 when created). `SetMasterVolume(volume)` clamps to 0–2. Preserve the player's setting.

| Call | Behavior and ownership |
|---|---|
| `AudioSync.PreloadAll()` | Explicit, potentially yielding. Preloads configured marker Sounds under pcall and destroys temporaries. Skips empty and zero IDs. Run off the scene clock. |
| `PlayAt(markerName, originPart, spec)` | Starts a spatial `SFX_` Sound on the part and returns it to the caller. Supply `soundId`, `volume`, optional `pitchRange = {lo, hi}` and `rollOffMax` (default 80). PlaybackSpeed is sampled once uniformly. Volume has no automatic jitter. Validate IDs yourself. |
| `PlayMarkerAt(markerName, originPart)` | Skips missing, empty or zero entries and destroys on `Ended:Once`. Returns no handle. |
| `BindTrack(track, originPart, markerNames)` | Connects marker signals and returns an idempotent unbind, also called by Stopped. Unbinding disconnects future triggers only. |

`MarkerSounds` ships with `rbxassetid://0` for Hit, Charge, Nova, Shatter and Lock. `VFXRouter.BindImpact` passes catalog markers for batches ≥12, otherwise Hit, Charge and Nova. A subscription alone can be silent. For immediate cancellation, retain every `PlayAt` handle and register Stop/Destroy in the scene or owning unbind, even if the sound never loads. Do not rely on Ended or on disconnecting listeners to silence live voices.

## Signature-only beds

`Kit.ambientBed(scene, name, soundId, pitch, looped)` starts a zero-volume Sound under SoundService, uses SlapSFX when present and defers Stop/Destroy. Envelope the returned Sound in update. Iaido uses local helpers with different signatures. Its koto, river and rain duck around the slash and sheath, flute exits early, and the remaining beds fade from 7.55 to 8.20 s. Preserve authorized material and test interruption at full gain. Inspect both SoundService and actor parts after exit for surviving `IaidoBed_`, `SwordBed_` or `SFX_` voices.
