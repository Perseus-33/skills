# Director's brief and handoff

Record source URL or local file, access status, dimensions, first video timestamp, usable range, audio availability and named frame files. Maintain separate source seconds, proposed scene seconds and target clip frame numbers. Use this example only as an original design exercise.

| Evidence to record | Interpretation to test | Proposed action and acceptance check |
|---|---|---|
| Two frames with eye and hilt positions as fractions of width/height, horizon angle and background parallax | Truck, pan or lens change? FOV cannot be measured from subject size alone | Keep fighters on the same screen sides, tighten 50°→42°, then widen on release. Check the hand clears the jaw in portrait. |
| First and last frames with the same limb spacing, moving rain, leading diagonal | Body pause vs. editorial repeat | Hold marks across contact, advance clip at 2%, slow rain independently. Verify no rewind on release. |
| Darkest background, midtone steel and brightest core swatches, slash width as % of height | Value separation vs. glow | Test the ink edge with bloom disabled. Keep a clear outline on the victim. |
| Hand centers, elbows, head angle and feet relative to floor | Two-handed grip or perspective overlap | Choose a second angle. Require wrist-to-socket distances and a head direction check in FK. |
| Audible onset and decay relative to contact | Separate anticipatory swish, impact and later ring | Schedule event offsets once. Check that no long tail masks the next click. |

For each row include frame IDs, interval, confidence and what remains unknown. Normalize time around the contact anchor. For example, if 0.20 s of source anticipation maps to 0.30 s of scene windup, multiply offsets within that interval by 1.5. Retain a separate release anchor. Convert to `round(30 * clipSeconds)` only after mapping into the target clip. For a moving segment use the scene's own clip keys. Never quantize all camera times to 30 Hz.

## Astra prompt

Choose matching frames from the sheet and inspect the clean PNGs. When an authorized Codex Astra session is available, use its configured model or profile. Confirm local flags with `codex exec --help`. This example requests a read-only brief. Run it only when invocation and sharing those images are in scope.

```sh
codex exec --sandbox read-only -i "$WINDUP" -i "$HIT" -i "$HOLD" -- \
  "Use images 1, 2 and 3 for silhouette, slash direction and final staging respectively. Design an original fixed-mark R15 duel. Deliver a 6.0 s five-shot table in seconds with eye/look offsets in studs, FOV and roll in degrees, pose contacts, lighting envelope, slash layers and sound onsets. Keep the camera on +X. Test a -24 degree ink slash against the torso, retain a white hairline without bloom and keep the face clear. Lock the winner from 4.25 to 6.0 with only postPose breathing, fade to Daylight at 5.45. Standard finisher, verified combat SFX only, no beds or explosions. Budget for GTX 1650 Level02–Level04. Flag assumptions and supply portrait and landscape checks. No file changes."
```

Adapt the role of each image, measured constraints and timing. For VFX alone request layer widths, start/peak/decay and silhouette tests. For poses request contacts, root trajectory and front/side checks. Review the answer against the named frames and AGENTS.md. Reject invented evidence and exact scene or asset copying.
