#!/usr/bin/env python3
"""Read-only cross-check for the dense 30 Hz duel FK format. Run against a trusted checkout."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "animations/scripts"), str(ROOT / "skills/roblox-animation/scripts")]
import export_hit_reactions as reactions
import export_victory_sword_plant as plant
import to_roblox

REQUIRED_FRAMES = {
    "HitReaction_Strong": {"Stagger": 10},
    "HitReaction_Crit": {"Stagger": 13},
    "Victory_SwordPlant": {"Draw": 10, "Plant": 26, "Rune": 34},
}

CHECK = r'''
local clip = job.clip
local baseFloor = evalRig(clip.keyframes[1].poses)
local models = roblox.deserializeModel(fs.readFile(job.model))
assert(#models == 1)
local seq = models[1]
assert(seq.ClassName == "KeyframeSequence" and seq.Name == clip.name, "wrong sequence")
assert(not seq.Loop and seq.Priority == Enum.AnimationPriority.Action, "Loop or Priority")
local keys = seq:GetChildren()
table.sort(keys, function(a, b) return a.Time < b.Time end)
assert(#keys == #clip.keyframes, "keyframe count")
local seen = {}
local parents = {}
for _, joint in JOINTS do parents[joint.child] = joint.parent end
for i, k in clip.keyframes do
    local key, f = keys[i], i-1
    local tag = string.format("f%02d ", f)
    assert(key.ClassName == "Keyframe" and math.abs(key.Time-k.t) < 1e-6, tag.."time")
    local y, frames = evalRig(k.poses)
    local target = job.air[tostring(f)] or baseFloor
    assert(math.abs(y-target) < 1e-4, tag.."floor "..y.." expected "..target)
    if f == #keys-1 and clip.name == "Victory_SwordPlant" then
        assert(frames.Head.LookVector.Y < -0.60 and STAND_HEIGHT + frames.LowerTorso.Y < 1.55, "seiza")
        print("f78 hand centers (root space)", frames.RightHand.Position, frames.LeftHand.Position)
    end
    local used, count = {}, 0
    for _, item in key:GetDescendants() do
        local name = item.Name
        if item.ClassName == "KeyframeMarker" then
            local mt = clip.markers[name]
            assert(mt and not seen[name] and item.Parent == key and math.abs(mt-key.Time)<1e-6, tag..name)
            seen[name] = true
        else
            local label = tag..name
            assert(item.ClassName == "Pose" and not used[name], label)
            used[name], count = true, count+1
            local root = name == "HumanoidRootPart"
            assert(if root then item.Parent == key else parents[name] == item.Parent.Name, label.." parent")
            assert(item.Weight == 1 and item.EasingStyle == Enum.PoseEasingStyle.Linear
                and item.EasingDirection == Enum.PoseEasingDirection.In, label.." easing/weight")
            local expected = if root then CF.identity else poseCFrame(assert(k.poses[name]))
            local actual = item.CFrame
            assert((actual.Position-expected.Position).Magnitude < 1e-4
                and (actual.RightVector-expected.RightVector).Magnitude < 1e-4
                and (actual.UpVector-expected.UpVector).Magnitude < 1e-4, label.." transform")
        end
    end
    assert(count == 16, tag.."pose count")
end
for name in clip.markers do assert(seen[name], "missing marker "..name) end
print(string.format("%s passed (%d keys, baseFloor %.6f)", clip.name, #keys, baseFloor))
'''


def check(name, air):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
        raise ValueError("Pass a clip name without path or extension")
    spec_path = ROOT / "animations/specs" / (name + ".json")
    spec = json.loads(spec_path.read_text())
    keys = spec["keyframes"]
    if spec["fps"] != 30 or keys[0]["bones"] != plant.DUEL_IDLE_POSE:
        raise ValueError("Expected 30 fps and exact f00 DuelIdle seam")
    if name.startswith("HitReaction") and keys[-1]["bones"] != keys[0]["bones"]:
        raise ValueError("Reaction does not return to idle")
    for i, key in enumerate(keys):
        if (abs(key["t"] - i/30) >= 1e-6 or key.get("ease") != "linear"
                or key["bones"].keys() != plant.DUEL_IDLE_POSE.keys()):
            raise ValueError(f"Expected dense full-body linear key at f{i}")
    clip = to_roblox.convert(str(spec_path))
    if clip["name"] != name or clip["loop"] or clip["priority"] != "Action":
        raise ValueError("Expected matching name, non-looping Action")
    for marker, frame in REQUIRED_FRAMES.get(name, {}).items():
        if abs(clip["markers"].get(marker, -1) - frame / 30) >= 1e-6:
            raise ValueError(f"Expected {marker} at f{frame}")
    if air is None:
        air = reactions.build_crit_spec()[1] if name == "HitReaction_Crit" else {}
    if not isinstance(air, dict) or set(map(str, air)) - set(map(str, range(len(keys)))):
        raise ValueError("Air target outside clip")
    job = dict(clip=clip, air=air, model=str(ROOT / "animations/exports/rbxm" / (name + ".rbxm")))
    # Reuse only the rig definitions through evalRig. Never run the exporter's file-writing body.
    prefix, marker, _ = plant.LUNE_SOLVE_AND_EXPORT.partition("local job = serde.decode")
    if not marker or "local function evalRig" not in prefix or "fs.write" in prefix:
        raise RuntimeError("Inspect changed exporter before reusing its rig")
    data = json.dumps(job, allow_nan=False, ensure_ascii=False)
    delimiter = "="
    while f"]{delimiter}]" in data:
        delimiter += "="
    source = prefix + f'local job = serde.decode("json", [{delimiter}[{data}]{delimiter}])\n' + CHECK
    subprocess.run([plant.find_lune(), "run", "-"], text=True, input=source, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip")
    parser.add_argument("--air", type=json.loads, help='Absolute floor targets by frame, e.g. \'{"7":0.30}\'')
    args = parser.parse_args()
    check(args.clip, args.air)
