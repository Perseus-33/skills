# CutscenePlayer contract

Read the exported types and sampleClip in `animations/vfx/CutscenePlayer.luau` for drift. Use dot calls. `Player.Play(def, ctx)` cancels any active run and returns a no-argument cancel function. All times and clip positions are seconds. Camera positions and look targets are points in studs relative to the standing origin. Angles are degrees.

## Data shape

| Record | Fields |
|---|---|
| Context | originCFrame CFrame, attacker Model, victim Model?, loadTrack(Model, string) → AnimationTrack?, burst?(Vector3, number), onFinish?(completed boolean) |
| Definition | duration number, shots array, roots array, clips array, events array, setup?(Scene) → Hooks, ground boolean?, stripAttackerTravel boolean? |
| Shot | startTime, endTime, hold?, fromFov, toFov, fromRoll, toRoll numbers. fromPos, toPos, fromLook, toLook Vector3. ease required, fovEase optional |
| RootKey | time number, attackerPos Vector3, attackerYaw number, victimPos Vector3?, victimYaw number?, ease optional |
| Clip | actor "attacker" or "victim", id string, keys array of {time number, position number, hitStop boolean?}, fade number? |
| Event | time number, name string |
| Scene | ctx Context, quality number, folder Folder, defer(cleanup), impact(), speedLines(life, Color3), screenSlash(angleDeg?, duration?, accent?) |
| Hooks | onEvent?(name), update?(t, dt), postPose?(t, dt). Callbacks return nothing and must never yield. |

Shot and root eases are `linear`, `quadOut`, `quadInOut`, `cubicOut`, `snap`. Start shots and roots at zero. Sort them and events. Cover duration with adjacent positive-length shots. Keep 0 ≤ hold < shot length. Alpha reaches one at endTime−hold and stays there. Pose holds require clip keys independently. Camera uses origin × lookAt(eye, look) × local Z roll with Focus at the look point. FOV uses fovEase or ease. Snap = 1−max(0,1−3u)³, complete in the first third. Avoid eye equal to look and straight-up singularities.

Root interpolation uses the outgoing key's ease (default linear), with numeric yaw interpolation. Unwrap yaw. Repeat both actor marks through contact to stop stage travel. The last root persists. Use matching victim positions/yaws throughout paired shots. Omit victim and its clips for solo. `ground=true` corrects the lowest posed part against HipHeight + half root height. Only then does stripAttackerTravel discard attacker hip X/Z before grounding. Victim hip travel remains. Budget for both clip and mark displacement. Stage intentional vertical flight via root Y when grounding.

## Playback order

- Supply loadable IDs. Each clip has at least two strictly increasing keys and is active on [first,last). Avoid overlaps on one actor. The incoming fade controls outgoing Stop and incoming Play. The player forces Looped while seeking and clamps position to Length−0.001 when loaded. Keep a plateau across the last sampled frames.
- Normal rate = Δposition/Δtime. A key with hitStop=true forces 0.02 speed until the next key. For contact position P, set the release key to P + 0.02 × (RELEASE−HIT). Equal positions without hitStop freeze exactly. Never pause the clock or sleep inside a hook.
- At Camera priority + 5 the player evaluates roots, clips and camera, runs update(t,dt), dispatches **all** due events in order, then draws overlays. Advance sound envelopes in update before triggering one-shots in onEvent. A late frame may cross multiple events. Don't test t for equality. Avoid important cues exactly at duration because teardown runs in the same step.
- Separately, PreSimulation grounds after Animator and then calls postPose with the latest scene time. Use Kit.gazeJoint to avoid accumulating Transform on repeated frames. Keep transient objects under scene.folder and immediately register external state restoration with scene.defer (reverse order).

## Tier 3 setup fragment

From a module in cutscenes, use `local Player = require("../CutscenePlayer")` and `local Kit = require("./SwordCutsceneKit")`. The fragment assumes local VICTORY and END_TIME constants. Include the returned callbacks alongside the scene's lighting and event hooks.

```luau
local function setup(scene: Player.Scene): Player.Hooks
    local neck = Kit.gazeJoint(scene, "Neck", 6, 12)
    local waist = Kit.gazeJoint(scene, "Waist", 2, 0)
    local function postPose(t: number, _dt: number)
        local w = Kit.smooth(t, VICTORY - 0.35, VICTORY)
        local breath = math.sin((t - VICTORY) * 1.8) * 0.03
        neck(w * (1 + breath))
        waist(w * (1 + breath * 1.4))
    end
    return { postPose = postPose }
end
```

Use matching `{time = VICTORY, position = finalPose}` and `{time = END_TIME, position = finalPose}` on the winner's clip, keep its root fixed and leave the track active to the end. Adapt pitch to the pose. Positive lifts the gaze, negative deepens a bow.
