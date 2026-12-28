#!/usr/bin/env python3
"""Extract a bounded, timestamped contact sheet and clean source frames from a local video."""
import argparse
import csv
import math
from pathlib import Path
import re
import subprocess


def extract(source, out, start, end, step):
    if not source.is_file():
        raise ValueError("Expected a local video file")
    if not (0 <= start < end < math.inf and 0 <= step < math.inf):
        raise ValueError("Expected finite 0 <= start < end and step >= 0")
    out.mkdir(parents=True, exist_ok=False)
    # Preserve real presentation intervals even for variable-rate video.
    filters = ["setpts=PTS-STARTPTS", f"trim=start={start}:end={end}"]
    if step:
        filters.append(f"select='isnan(prev_selected_t)+gte(t-prev_selected_t,{step}-0.000001)'")
    filters.append("showinfo")
    ffmpeg = ["ffmpeg", "-nostdin", "-hide_banner", "-nostats", "-n"]
    result = subprocess.run(ffmpeg + [
        "-protocol_whitelist", "file", "-i", str(source.resolve()), "-map", "0:v:0",
        "-vf", ",".join(filters), "-fps_mode", "passthrough", "-frames:v", "49",
        "-threads", "1", "frame_%03d.png"
    ], cwd=out, stderr=subprocess.PIPE, text=True)
    if result.returncode:
        raise RuntimeError(result.stderr[-1500:])
    images = sorted(out.glob("frame_*.png"))
    if not images or len(images) > 48:
        raise ValueError("Expected 1–48 frames. Adjust the interval or step and use a new output path.")
    times = re.findall(r"Parsed_showinfo_.*?\bn:\s*\d+\s+pts:\s*-?\d+\s+pts_time:\s*(\S+)", result.stderr)
    if len(times) != len(images) or any(float(b) <= float(a) for a, b in zip(times, times[1:])):
        raise ValueError("Ambiguous timestamps. Inspect the source timebase and FFmpeg showinfo.")
    cols = min(4, len(images))
    rows = math.ceil(len(images) / cols)
    tile = (f"scale=320:240:force_original_aspect_ratio=decrease:reset_sar=1,"
            f"pad=320:240:(ow-iw)/2:(oh-ih)/2,tile={cols}x{rows}:padding=4:margin=4")
    subprocess.run(ffmpeg + ["-loglevel", "error", "-start_number", "1", "-i", "frame_%03d.png",
                             "-vf", tile, "-frames:v", "1", "sheet.png"], cwd=out, check=True)
    with (out / "frames.csv").open("x", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["row", "column", "file", "seconds_from_first_video_frame"])
        for i, (frame, t) in enumerate(zip(images, times)):
            writer.writerow([i//cols+1, i%cols+1, frame.name, t])
    print(f"{len(images)} frames, {times[0]}–{times[-1]} s, sheet and CSV in {out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("out", type=Path, help="New directory")
    parser.add_argument("start", type=float, help="Inclusive seconds from first video frame")
    parser.add_argument("end", type=float, help="Exclusive seconds")
    parser.add_argument("--step", type=float, default=0.25, help="Minimum seconds apart, 0 for every frame")
    args = parser.parse_args()
    extract(args.video, args.out, args.start, args.end, args.step)
