# From FK keys to a verified model

## Stage and convert

Reuse the existing exporter's job format and `find_lune()`. Keep a new candidate in a unique scratch directory until it passes. A stray RBXM in `animations/exports/rbxm/` changes the build count. For trusted specs with Python 3 and Lune, start from the in-memory `spec` in the beat guide.

```python
import json, sys
from pathlib import Path
from tempfile import TemporaryDirectory
sys.path.insert(0, "skills/roblox-animation/scripts")
import to_roblox as TR

with TemporaryDirectory() as tmp:
    path = Path(tmp) / (spec["rbx_name"] + ".json")
    path.write_text(json.dumps(spec, allow_nan=False))
    clip = TR.convert(str(path))
    assert len(clip["posed"]) == 15
```

`convert` returns clip data. The standalone converter CLI prints a Studio builder. Check strict time increase from zero, `duration` = last key, unique marker names and marker seconds on actual keys (difference < 1e−6). `pose_only` uses Roblox joint names. The dense export path expects every joint. Partial overlays need the converter's ancestor/weight rules.

The embedded `LUNE_SOLVE_AND_EXPORT` in the plant exporter expects one JSON job with `name, clip, rbxm_out`. Reactions take a list of jobs, each adding `airborne` with string frame keys. Pass JSON paths as `process_input_path` and `process_output_path` locals as in main, then use `subprocess.run([find_lune(), "run", "-"], input=script, text=True, check=True)`. Adapt clip-specific checks before using a different length or intent. Plant hardcodes frame 79 in one-based indexing.

## Solve on the actual dummy

Reuse PARTS, JOINTS, poseCFrame and evalRig from the plant exporter. Cross-check `rig` in `animations/scripts/build_playtest_rbxl.luau`. PARTS holds unposed root-space center and size for 16 parts. JOINTS has 15 parent-first shared pivots. STAND_HEIGHT = HipHeight 1.9 + root height 2/2 = 2.9 studs.

1. Start HumanoidRootPart at identity. For each joint, compute C0 and C1 as translations from parent and child centers to its pivot. Child frame F = parent × C0 × poseCFrame × C1⁻¹.
2. The oriented box's vertical half-extent is `(abs(F.RightVector.Y)*size.X + abs(F.UpVector.Y)*size.Y + abs(F.LookVector.Y)*size.Z)/2`. Take the smallest child center Y minus half-extent across **all** children. evalRig returns that bottom plus STAND_HEIGHT, then the root-space frames. evalBottomY returns only the scalar.
3. Measure baseFloor from f00 (about −0.019413 for this seam). Leave f00 untouched. Preserve the last idle seam on reactions. Solve through the final frame on victories. Crit uses absolute floor targets f4–10 of 0.05, 0.16, 0.26, 0.30, 0.24, 0.13, 0.04 studs.
4. Run the following inside the solver before writing any model. Supply `airborne` as an empty table on grounded clips and `returnsToIdle` per intent.

```luau
local baseFloor = evalRig(clip.keyframes[1].poses)
local adjustedZ = {}
for i, k in clip.keyframes do
    local f = i - 1
    local target = airborne[tostring(f)] or baseFloor
    if f > 0 and not (returnsToIdle and i == #clip.keyframes) then
        local curY = evalRig(k.poses)
        k.poses.LowerTorso.p[2] += target - curY
    end
    local y, frames = evalRig(k.poses)
    assert(math.abs(y - target) < 1e-4, "floor mismatch at " .. f)
    adjustedZ[i] = k.poses.LowerTorso.p[2]
    if clip.name == "Victory_SwordPlant" and f == 78 then
        assert(frames.Head.LookVector.Y < -0.60)
        assert(STAND_HEIGHT + frames.LowerTorso.Y < 1.55)
    end
end
```

**Require anatomy assertions for every new clip.** Replace the example guard with measured constraints at its contact, apex and settle. For an upright stage, world height above the floor is STAND_HEIGHT + frame.Y. For scene geometry multiply by the staged root CFrame, including yaw and translation. Compute knee or wrist pivots as parent frame × C0. Check both knee heights, intended foot contacts, hand distance to each grip socket and head look direction. Compare horizontal foot drift across planted frames. A correct minimum floor can still mean the wrong body part is touching.

### Locked grip check

In VictorySwordPlantCutscene the hilt locks X/Z on the first update with positive lock weight near PLANT−0.06. Record that midpoint in origin space. At each held frame use the actual vertical handle CFrame and transform each hand's grip point with `handleCF:PointToObjectSpace(gripWorld)`. Check the radial miss `math.sqrt(p.X^2 + p.Y^2)` against the intended socket tolerance and longitudinal offset `math.abs(p.Z)` against the handle half-length (0.54 here). Include the hand's own local grip offset. The hand center is only a diagnostic. The checker prints centers and tests the static bow and hip. Verify actual fingerless hand volumes, lock timing and postPose in Studio before claiming contact.

## Serialize, reopen, reconcile

- Build a nonlooping Action KeyframeSequence named exactly like the clip. Parent one identity HumanoidRootPart Pose and 15 JOINTS poses per Keyframe in hierarchy, Weight 1, Linear/In. Set each Keyframe.Time to k.t and parent each matching KeyframeMarker directly to that key.
- Run `local raw = roblox.serializeModel({seq})` and validate `roblox.deserializeModel(raw)` before saving. Reopen staged bytes with `roblox.deserializeModel(fs.readFile(job.rbxm_out))`. Expect one sequence, matching name, class, Loop, Priority, count, sorted times, pose tree and transforms. Check markers both ways for duplicates, extras, omissions and timing. The shipped reaction exporter prints markers, so add the equality check.
- Return adjustedZ as JSON (array for plant, by clip name for reactions). Assert equal lengths. For each zero-based Python index i set `spec["keyframes"][i]["bones"]["ROOT"]["loc"][2] = round(float(zs[i]), 5)`. Save the solved spec, reconvert and compare with the reopened model. Preserve ROOT x/y. Commit the matched pair to `animations/specs/<Clip>.json` and `animations/exports/rbxm/<Clip>.rbxm` only within authorized scope.
- Run the skill's checker and build checks. Strong/Crit require Stagger on f10/f13. Iaido requires Charge/Dash/Hit/Brake/Sheath on f10/14/17/22/31. Check retimed scene events separately. Runtime ground correction removes clip lift, so stage intentional flight in root keys when grounding is enabled.
