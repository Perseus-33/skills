# Select decisive frames

Use Python 3 and a recent FFmpeg with showinfo, passthrough timing, scale reset_sar and tile. Run from the repo root with a local file and fresh working directories outside the game. Check available disk space before extracting large sources.

```sh
ffprobe -v error -show_entries stream=index,codec_type,width,height,avg_frame_rate,r_frame_rate,start_time,duration:format=duration -of json "$VIDEO"
python3 skills/anime-ref-director/scripts/frames.py "$VIDEO" "$WORK/overview" 0 8 --step 0.25
python3 skills/anime-ref-director/scripts/frames.py "$VIDEO" "$WORK/contact" 2.20 2.80 --step 0
```

Replace the sample intervals with the actual shot. Time starts at the first decoded video frame. Start is inclusive, end exclusive. Step is a minimum separation between selected source frames. Zero selects every decoded frame. A run outside 1–48 frames fails and can leave partial PNGs. Use a narrower window and fresh output folder. No network input, frame interpolation or audio extraction.

- Inspect sheet.png in row-major order using frames.csv (one-based row and column, filename, presentation seconds). Inspect original-resolution frame_NNN.png for details. The padded sheet is for navigation. Select one sharp frame per informative change plus the frames immediately before and after contact. Preserve original credits and composition. Ignore platform UI when estimating scene bounds.
- Mark cuts, windup apex, first contact, ignition, last near-static body frame, release, secondary consequence and final readable pose. A smear can explain direction while a clean neighbor explains geometry. Check the full-rate pass for one-frame inserts missed in the overview.
- Use successive presentation timestamps for durations. Never divide a sampled sheet index by frame rate. Check for duplicate frames and edits. Compare shoulder/hand separation against background motion to distinguish a paused actor from a frozen edit. Report bounds when frames are missing.
- If audio is available and permitted, listen at speed and inspect transient starts on a synchronized timeline. Account for different stream start times. Record attack offsets relative to visible contact and the end of each tail. A muted repost supplies no audio evidence.
