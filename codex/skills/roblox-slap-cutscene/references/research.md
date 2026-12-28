# Reference evidence and practical translation

## Access log

Each direct TikTok page was inaccessible to the web reader. TikTok domain search reported a robots.txt block. Exact ID plus handle searches returned no matches. No per-video login or CAPTCHA screen was verifiable. Stop at the restriction. There is no reliable title, audio, timing or frame evidence for any row.

| Requested page | Status |
|---|---|
| [1 · @oddblockstudios · 7713031158514191629](https://www.tiktok.com/@oddblockstudios/video/7713031158514191629) | Inaccessible |
| [2 · @avuzo · 7724113428956204318](https://www.tiktok.com/@avuzo/video/7724113428956204318) | Inaccessible |
| [3 · @the.forgotten.uni · 7709518775690857750](https://www.tiktok.com/@the.forgotten.uni/video/7709518775690857750) | Inaccessible |
| [4 · @oddblockstudios · 7711006201764416781](https://www.tiktok.com/@oddblockstudios/video/7711006201764416781) | Inaccessible |
| [5 · @luxite7 · 7714262402837073166](https://www.tiktok.com/@luxite7/video/7714262402837073166) | Inaccessible |
| [6 · @luxite7 · 7719666119916719374](https://www.tiktok.com/@luxite7/video/7719666119916719374) | Inaccessible |

If the user supplies clips later, use anime-ref-director to replace each unknown with time-coded observations. Keep the following sources separate. YouTube evidence is from public descriptions and chapter lists. Numeric shot recipes in this skill come from local modules or explicitly labeled proposals.

## Research to implementation

- [Roblox camera control](https://create.roblox.com/docs/workspace/camera) describes Scriptable camera ownership and Focus updates. [Moon Animator camera chapters](https://www.youtube.com/watch?v=cSryx9Xz9ZY) separate FOV at 4:04, rotation at 5:06 and markers at 10:12. [A battlegrounds workflow](https://devforum.roblox.com/t/how-would-i-make-an-in-game-cutscene-with-vfx-and-parts/3102983) uses a character root reference. Translate camera moves into origin-relative points. Time roll with the follow-through and set fovEase independently from the dolly.
- [Storyboard camera notation](https://www.artsandjustice.org/wp-content/uploads/anatomy_and_basics_of_a_storyboard.pdf) distinguishes Dutch angles and fast pans. [A Roblox camera implementation](https://devforum.roblox.com/t/cutscene-engine-dev-log-1/3890278) pairs camera distance with FOV. For an approximately fixed subject height compare distance × tan(FOV/2) across endpoints. For a punch, deliberately change that product and verify the target stays visible.
- [Battlegrounds combat feedback](https://devforum.roblox.com/t/help-with-combat/3844625) identifies a short slowdown at contact. [Impact frame tutorial chapters](https://www.youtube.com/watch?v=pS6UkQJYvKI) cover multiple frames at 9:09 and stars at 10:05. [The Strongest Battlegrounds compilation index](https://www.youtube.com/watch?v=YitcWhy7oyw) distinguishes drawn inserts from highlights. Use a short pose stop, a separate graphic burst and a longer rim silhouette. Avoid inferring engine speed from an edited video.
- [Impact-frame discussion](https://devforum.roblox.com/t/advanced-impact-frames/2468478) describes planning frame counts and alternating values. [Roblox post-processing](https://create.roblox.com/docs/environment/post-processing-effects) documents bloom and color correction. [Vignette discussion](https://devforum.roblox.com/t/vignette-post-process/2952893) illustrates an edge mask. Preserve contrast with an ink edge and an occluded Highlight. Test optional screen treatments independently of the weather grade.
- [Slash breakdown](https://devforum.roblox.com/t/how-would-i-be-able-to-do-this-vfx/1557739) associates arc appearance with the hand swing and a rotating fade. [Debris performance discussion](https://devforum.roblox.com/t/optimization-for-heavy-vfxparts-fighting-games/3824000) identifies part churn as a possible bottleneck. Sweep the ribbon first, then reuse bounded shards and scale counts locally. Profile before increasing density.
- [Animation events](https://create.roblox.com/docs/animation/events) connect named markers with visible actions. [Berklee's transient staging description](https://www.youtube.com/watch?v=yfZ8Cg-Sv28) explains separating layers in time. Map markers through clip retiming into the player's event queue. Preserve one distinct onset for each decisive action and audition tails against the next cue.
