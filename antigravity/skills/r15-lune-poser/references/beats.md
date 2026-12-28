# Author from the seam

Run from the repository root. Use the actual `DUEL_IDLE_POSE` dictionary from either exporter. Check against `animations/specs/DuelIdle.json` key zero. Its ROOT is [0, 0, −0.0611]. An empty override at f00 resolves all sixteen entries. Every subsequent override also starts from idle, so repeat a complete target to hold it. Validate bone names before sampling because unknown overrides can disappear silently.

```python
import sys
sys.path.insert(0, "animations/scripts")
from export_hit_reactions import sample_beats, DUEL_IDLE_POSE

# Original recovery study, in memory. Replace the simple head test with full-body beats.
beats = [(0, "linear", {}), (3, "snap", {"HEAD": [18, -15, -6]}),
         (8, "out", {"HEAD": [8, -6, -2]}), (12, "in", {"HEAD": [-12, 4, 0]}),
         (30, "smooth", {})]
assert all(a[0] < b[0] for a, b in zip(beats, beats[1:]))
assert all(set(p) <= DUEL_IDLE_POSE.keys() for _, _, p in beats)
spec = dict(rbx_name="RecoveryStudy", priority="Action", loop=False, fps=30,
            duration=30/30, markers={"Catch": 12/30}, keyframes=sample_beats(31, beats))
```

| Shipped example | Frames at 30 Hz | Authored beats and purpose |
|---|---|---|
| Strong | 0–33 (34) | Snap 3, skid 7, Stagger 10, crouch 15, push 21, guard 27, idle 33 |
| Crit | 0–44 (45) | Snap 3, launch 4–10, land 11, Stagger 13, catch 19, recover 25/31/38, idle 44 |
| Victory_SwordPlant | 0–78 (79) | Draw 10, drive 18, Plant 26, Rune 34, deepen bow 56, same pose 78 |

Duration is last frame / 30. A 2.60 s victory clip can drive a longer Tier 3 scene. Repeat the final heroic clip position through END_TIME, preserve the 1.5–2.2 s victory beat and apply breathing or gaze via postPose. Keep recovery seams for turns.

## Two easing stages

`sample_beats` takes the **destination** beat's curve. For clamped segment progress u it interpolates each Euler/translation channel, rounds to five decimals and emits `t=f/30`, `ease="linear"`. Unwrap rotations across ±180° before interpolating.

| Beat | Python ease_val | Use |
|---|---|---|
| snap | 1−(1−u)^3.2 | Front-loaded recoil |
| out | 1−(1−u)^2.4 | Brake |
| in | u^2.2 | Accelerate into contact |
| smooth | u²(3−2u) | Load or settle |
| linear | u | Even travel |

The separate `to_roblox.EASE` map reads each serialized key. Its legacy Cubic directions are reversed relative to TweenService. Spec `in` → Cubic/Out, `out` → Cubic/In, `smooth` → Cubic/InOut (default), `linear` → Linear/In. Never send `snap` to convert. Both dense exporters write Linear/In, avoiding double easing. Keep this mapping scoped to this converter. Roblox distinguishes [legacy Cubic from CubicV2](https://create.roblox.com/docs/reference/engine/enums/PoseEasingStyle).

## Degrees in spec space

Use `skills/roblox-animation/scripts/to_roblox.py` via the repo or the Antigravity link. Keep legacy axes off. Roblox faces −Z, up +Y, right +X.

| Channel | Roblox destination | Mapping |
|---|---|---|
| BODY rotations TORSO, UpTorso, HEAD | LowerTorso, UpperTorso, Head | (bx, by, bz) |
| LIMB rotations UpperArm, LowerArm, Hand, UpperLeg, LowerLeg, Foot (each prefixed FK_ and suffixed .R or .L) | Right or Left + segment | (−bx, −by, bz) |
| ROOT.loc in studs | LowerTorso.p, combined with TORSO rotation | (x, z, −y) |

Compose `T * Rz * Ry * Rx` using separate CFrame.Angles calls in radians. Signs below describe local changes. Parent rotations alter the world result.

| Intent | Spec input |
|---|---|
| Bow head or trunk / recoil back | Negative / positive BODY X |
| Raise arm forward or bend elbow | Negative upper-arm / lower-arm X |
| Lift thigh forward, fold shin back, point toes back in seiza | Upper leg −X, lower leg +X, foot +X. At f78 the right triples are [−22,0,7], [124,0,0], [42,0,−7]. Mirror Z on left. |
| Reach inward with raised arms | For this grip use right upper arm [−84,−34,−14], left [−74,34,14], elbows −40 and −36 X. Right −Z and left +Z help cross from a hanging stance. |

The sword-plant comment reverses the upper-arm Y cues for this raised pose. With the actual f78 values, evalRig gives hand X ≈ +0.555 and −0.429. Swapping only Y signs gives +2.382 and −2.335. Measure both hands against the hilt. A centered midpoint alone can hide a wide grip.
