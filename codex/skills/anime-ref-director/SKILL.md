---
name: anime-ref-director
description: >-
  Extracts contact sheets and turns anime or Roblox reference clips and stills
  into timed director briefs or image-backed Codex Astra prompts for camera,
  VFX and pose work. Excludes implementation, roblox-cutscene (R6),
  roblox-animation (Blender or Colab A100), roblox-sharp-vfx (general VFX)
  and roblox-sfx (audio sourcing).
---

# Reference direction

1. Record the source, access status and what was actually seen or heard. Use public pages and search metadata or supplied media. Stop at robots restrictions, login, CAPTCHA and anti-bot gates. Keep titles separate from frame observations. Never assign an unlabeled local still to a URL by resemblance.
2. For an authorized local clip, use the [frame sampler](scripts/frames.py) and [capture procedure](references/capture.md). For stills, preserve filenames, ordering evidence and aspect ratio. Mark unobservable motion or audio unknown.
3. Produce a [director's brief and image prompt](references/brief.md). Separate measurements, interpretations and proposed original direction. Use the actual clean frames with `-i` for every Astra visual/VFX prompt. With no frames, deliver the evidence available and identify the missing shot. Leave the image prompt unsent.
4. Check every timestamp against its frame, each cue against one visible event and each constraint against the target project. For Roblox Slap, read `AGENTS.md`, route scene timing to `roblox-slap-cutscene` and FK contacts to `r15-lune-poser`. Keep the brief independent of game edits.
