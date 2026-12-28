# Verify an authorized game edit

1. Check `--!strict` diagnostics against the project types. Check track IDs, sorted events, adjacent shot intervals, increasing key times, continuous release positions, mark spacing and final pose plateaus. Use `PlaytestArenaUI.client.luau` for wiring. The finisher entries use 6.5 studs, SwordSlash.Build uses 6.0, and solo Victory_SwordPlant sets solo=true, spacing=0 and victim=nil. Its caller restores the hidden dummy.
2. Check scope before adding files. The builder collects every RBXM in animations/exports/rbxm and every Luau file under the cutscenes folder directly. Preserve the counts and require paths. Do not silently relax assertions, remove unrelated clips or insert extra modules. For a requested expansion beyond the budget, surface the conflict.
3. After each game edit, run from the repository root. Only deliver a successful build.

```sh
lune run animations/scripts/build_playtest_rbxl.luau &&
  scp roblox-slap-playtest.rbxl windows:C:/Users/studio/Desktop/roblox-slap-playtest.rbxl
```

Expect 61 clips, 27 impact atlases, 28 VFX modules, both R15 rigs, enabled PlaytestArenaUI, Duel Arena, 14:00 daylight and zero baked BloomEffect. Confirm scp exit status separately from Studio playback. A build checks packaging and selected markers. Run a separate strict analysis and motion review.

4. Keep GTX 1650 Studio Edit Quality Level at Level02–Level04. The player's separate SavedQualityLevel mapping is 1–4 → 0.38, 5–7 → 0.7, higher → 1, Auto/error → 0.55. Scale counts with scene.quality. Kit rain uses round(30+34q) streaks and round(10+10q) ripples. Keep the primary silhouette and contact timing at every tier. Inspect first play and repeats for allocation spikes.
5. Record windup, impact, release, exit and any victory beat at normal speed and frame-step. Check wide and portrait framing, bloom-off readability, audio loading, hand placement, ground contact and seam. On tiers 1–2 both marks recover. On tier 3 the winner stays still through END_TIME with the signature mood until the last 0.5–0.7 s.
6. Test completion, either actor dying, R during setup/impact/hold, replacement play and actor removal. R is wired by the UI's reset through the returned cancel. Expect onFinish once (true on completion, false on cancel), no R15Cutscene binding, PreSimulation connection, sounds, IK, highlights, CutsceneFX folder, CutsceneImpact GUI or extra lighting. Verify root CFrames, anchoring, AutoRotate, touched Transform values, track speed/loop and UI restoration. The player restores camera CFrame/Focus and sets Custom/70, resets CombatFeel and resets arena lighting. Check the next run for accumulated sway, stale cues or duplicate debris.
