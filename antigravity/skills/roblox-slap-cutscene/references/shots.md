# Timing and shot design

Anchor the storyboard on what changes at contact. Mark the hand, face and target on each panel. Preserve screen direction by staging on one side of the duel axis. Check the widest FOV for arena edges and the tightest for clipping. Render the silhouette without bloom before adding micro-detail.

## Three usable shot plans

**Tier 1 proposal, 1.45 s.** Start with a three-quarter two-shot from +X. Push 52°→45° during 0–0.46 s, holding the final 0.07 s for the loaded hand. Cut on acceleration. From 0.46–0.92 s move look toward the receiving cheek, widen 48°→62° with snap and roll −4°→3°. Contact at 0.58 s, release at 0.67 s. Repeat marks and ease the clip through the stop. Use one short whoosh and a dry contact. From 0.92–1.45 s level the horizon and return to the marks and guard. Treat these times as starting values for a short matched reaction.

**Tier 2 shipped SwordSlash, Strong.** `SwordSlashCutscene.Build("HitReaction_Strong")` returns a Definition. The module also has Default. Its other arguments are "HitReaction" and "HitReaction_Crit".

| Scene s | Camera | Pose, effects and sound |
|---|---|---|
| 0–0.62 | 50°→42°, roll −3°→−6°, quadOut | Load, Overcast, glint at 0.28, blade accelerates |
| 0.62–1.68 | cubicOut move and snap FOV 48°→66°, roll −5°→4° | Whoosh 0.62, arc 0.66, hit 0.78 at clip f15, release 0.94, ring expands, stagger |
| 1.68–2.65 | Pull out 54°→52°, roll 2°→0° | Daylight, attacker idle transition 2.22, guard restored |

Light/Strong/Crit hit-stop durations are 0.13/0.16/0.20 s. Crit uses 72° and Storm. Compute end as max(2.65, RELEASE + lastReactionFrame/30 + 0.42), with last frames 25/33/44. For precise cues on an advancing segment [a,b], use `a.time + (markerPosition-a.position)*(b.time-a.time)/(b.position-a.position)`. During a plateau author the cue explicitly. The shipped Stagger uses RELEASE + frame/30, an approximation because victim position already equals 0.01 at release.

**Tier 3 shipped SwordIaido, 8.20 s.** Keep camera +X. These are project values, independent of the inaccessible TikToks.

| Scene s | FOV and Dutch roll in degrees | Purpose |
|---|---|---|
| 0–1.35 | 48→42, level | Establish spacing 6.5 and night |
| 1.35–2.15 | 34→27, −5, hold 0.20 | Isolate guard, unlock 1.62, wait for draw |
| 2.15–3.05 | 50→80 snap, −6→5 | Track past contact. Dash 2.22, hit 2.38, release 2.60, brake 3.05 |
| 3.05–3.90 | 55→49, 3→0 | Low stop, reveal separation |
| 3.90–5.30 | 42→40, −13→−15 | Keep moon clear of head. Slide 4.35, click 4.85 |
| 5.30–6.50 | 44→46, level | Shatter then collapse 5.92 |
| 6.50–8.20 | 44→41, −4→−6, camera hold 0.55 | Winner on f41, controlled sky gaze. Dawn 7.55 |

For a whip-pan, keep the eye fixed and sweep the look point across the action with snap, then settle in the next shot. For a tracking pass, change both. Iaido moves eye Z from −0.9 to −12.6 on a linear path during the third shot. The FOV is independent. Contact f17/30 advances only 0.0044 clip seconds during the stop. The victim holds f3 until sheath. Preserve this separation between scene time, clip time and render frames.

## Other starting points

- SwordBlitz uses afterimages across a drive and Storm. SwordExecution staggers two arcs and crossing chest seams with Sunset. SwordSheath times its scabbard guide to a WarmAfternoon slide, click and delayed shatter. All three use five shots and SFX only.
- VictorySwordPlant demonstrates two-hand planting, hero sky and a held pose. Its four shots, extended hold and rain beds differ from the current rules. For new solo victories use 5–7 shots, final 1.5–2.2 s held pose and standard SFX only. Check the actual two-knee export over the older one-knee header.
