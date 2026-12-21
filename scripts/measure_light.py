#!/usr/bin/env python3
"""Sample a projected light in a decoded local movie. Brightness is not proof of visibility."""
import argparse
import csv
import itertools
import json
from pathlib import Path
import subprocess as sp


def intervals(states):
    groups = itertools.groupby(range(len(states)), key=states.__getitem__)
    for state, group in groups:
        frames = list(group)
        yield [frames[0], frames[-1], state]


def measure(opts):
    meta = sp.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height", "-of", "json", str(opts.video)])
    stream = json.loads(meta)["streams"][0]
    width, height = stream["width"], stream["height"]
    run = opts.motion.with_name("run.json")
    if run.is_file():
        take = json.loads(run.read_text())
        if (take["width"], take["height"]) != (width, height):
            raise ValueError("Use a track from the same render and resolution as the video")
    xcol, ycol = opts.xy or ("x_px", "y_px")
    points = []
    with opts.motion.open(newline="") as f:
        for row in csv.DictReader(f):
            if opts.layer is not None and row["id"] != opts.layer:
                continue
            if int(row["frame"]) != len(points):
                raise ValueError("Expected one point per frame starting at frame 0")
            points.append((round(float(row[xcol])), round(float(row[ycol]))))
    if not 0 <= opts.start_frame < len(points):
        raise ValueError("Missing track or start frame outside the track")
    r = opts.radius
    if not 0 <= 2*r < min(width, height) or not 0 <= opts.threshold <= 255:
        raise ValueError("Check pixel radius and 8-bit threshold")
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-noautorotate", "-i", str(opts.video),
           "-map", "0:v:0", "-fps_mode", "passthrough", "-pix_fmt", "gray", "-f", "rawvideo", "-"]
    states = []
    with sp.Popen(cmd, stdout=sp.PIPE) as decoder:
        for i, (x, y) in enumerate(points):
            buf = decoder.stdout.read(width*height)
            if len(buf) != width*height:
                raise ValueError(f"Video ended before track at frame {i}")
            if not (r <= x < width-r and r <= y < height-r):
                states.append("outside")
                continue
            total = sum(sum(buf[k*width+x-r:k*width+x+r+1]) for k in range(y-r, y+r+1))
            states.append("bright" if total >= opts.threshold*(2*r+1)**2 else "dim")
        if decoder.stdout.read(1) or decoder.wait():
            raise ValueError("Decode failed or track is shorter than video")
    window = states[opts.start_frame:]
    return dict(width=width, height=height, frames=len(states), radius=r, threshold=opts.threshold,
                intervals_inclusive=list(intervals(states)), start_frame=opts.start_frame,
                counts_from_start={s: window.count(s) for s in ("bright", "dim", "outside")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("motion", type=Path)
    pick = parser.add_mutually_exclusive_group(required=True)
    pick.add_argument("--layer", help="Layer id in a matching motion.csv")
    pick.add_argument("--xy", nargs=2, help="Custom x and y column names in a per-frame CSV")
    parser.add_argument("--radius", type=int, required=True, help="Integer radius in this video's pixels")
    parser.add_argument("--threshold", type=float, required=True, help="Minimum mean 8-bit gray level")
    parser.add_argument("--start-frame", type=int, default=0, help="First frame for counts (zero based)")
    args = parser.parse_args()
    try:
        print(json.dumps(measure(args), indent=2))
    except (ValueError, OSError, KeyError, IndexError, OverflowError, sp.CalledProcessError) as exc:
        parser.error(str(exc))
