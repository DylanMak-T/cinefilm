#!/usr/bin/env python3
"""Join explicitly selected silent cinefilm takes and inspect both sides of every cut."""
import argparse
from fractions import Fraction
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess as sp
import tempfile


def verify(path, width, height, fps, frames):
    info = json.loads(sp.check_output([
        "ffprobe", "-v", "error", "-show_streams", "-show_frames", "-show_entries",
        "stream=codec_name,width,height,pix_fmt,avg_frame_rate,color_space,color_transfer,"
        "color_primaries,time_base:frame=best_effort_timestamp", "-of", "json", str(path)]))
    streams = info["streams"]
    expected = dict(codec_name="h264", width=width, height=height, pix_fmt="yuv420p",
                    color_space="bt709", color_transfer="bt709", color_primaries="bt709")
    if len(streams) != 1 or any(streams[0].get(k) != v for k, v in expected.items()):
        raise ValueError(f"Expected one silent H.264 Rec.709 video at {width}x{height}: {path}")
    stream = streams[0]
    decoded = info.get("frames", [])
    if len(decoded) != frames or Fraction(stream["avg_frame_rate"]) != fps:
        raise ValueError(f"Duration, frame count or frame rate mismatch: {path}")
    step = Fraction(stream["time_base"]) * fps
    if any(abs(int(frame["best_effort_timestamp"]) * step - i) > Fraction(1, 100)
           for i, frame in enumerate(decoded)):
        raise ValueError(f"Irregular frame timing: {path}")
    return stream["time_base"]


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for data in iter(lambda: f.read(1024 * 1024), b""):
            h.update(data)
    return h.hexdigest()


def select(plan, mode, takes):
    shots = plan["shots"]
    keys = [s["id"] for s in shots]
    if len(shots) < 2 or len(set(keys)) != len(keys) or any(
            not re.fullmatch("[A-Za-z0-9][A-Za-z0-9_-]*", k) for k in keys):
        raise ValueError("Expected distinct shot IDs in plan.json")
    chosen = {}
    for item in takes:
        key, _, take = item.partition("=")
        if key in chosen or not re.fullmatch(mode + r"-[0-9]+", take):
            raise ValueError(f"Invalid or duplicate selection: {item}")
        chosen[key] = take
    if set(chosen) != set(keys):
        raise ValueError("Select one take for each shot: " + ", ".join(keys))
    w, h, fps = plan["width"], plan["height"], plan["fps"]
    if mode == "preview":
        w, h = w // 4 * 2, h // 4 * 2
    folder = "previews" if mode == "preview" else "output"
    entries, starts, timebases = [], set(), set()
    start = 0
    for shot in shots:
        key, n = shot["id"], shot["frames"]
        take = chosen[key]
        root = Path("shots") / key
        path = root / folder / (take + ".mp4")
        run = json.loads((root / "checks" / take / "run.json").read_text())
        if (shot["start_frame"] != start or n < 2 or run["mode"] != mode or
                (run["frames"], run["fps"], run["width"], run["height"]) != (n, fps, w, h)):
            raise ValueError(f"{key} does not match the timeline")
        timebases.add(verify(path, w, h, fps, n))
        starts.update((start, start + n // 2, start + n - 1))
        entries.append(dict(id=key, take=take, video=str(path), sha256=digest(path),
                            start_frame=start, frames=n, quality=run.get("quality")))
        start += n
    if start != plan["frames"] or len(timebases) != 1:
        raise ValueError("Inconsistent total length or input time bases")
    return Path(folder), w, h, entries, sorted(starts)


def assemble(mode, takes):
    plan = json.loads(Path("plan.json").read_text())
    dest, w, h, entries, indices = select(plan, mode, takes)
    fps = plan["fps"]
    dest.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        tmp = Path(tmp)
        # File names contain only validated shot and take IDs. Cut on exact frame durations.
        listing = tmp / "inputs.txt"
        listing.write_text("".join(f"file '../{e['video']}'\nduration {e['frames']/fps:.12f}\n"
                                   for e in entries))
        video = tmp / "cut.mp4"
        sp.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-f", "concat", "-safe", "0",
                "-i", str(listing), "-map", "0:v:0", "-an", "-c:v", "copy",
                "-movflags", "+faststart", str(video)], check=True)
        verify(video, w, h, fps, plan["frames"])
        cols = 3 if w >= h else 6
        size = "400:-2" if w >= h else "-2:340"
        pick = "+".join(f"eq(n\\,{n})" for n in indices)
        sp.run(["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-i", str(video), "-an",
                "-vf", f"select={pick},scale={size},tile={cols}x{math.ceil(len(indices)/cols)}:padding=3",
                "-frames:v", "1", "-update", "1", str(tmp / "contact.jpg")], check=True)
        number = 0
        while True:
            number += 1
            stem = f"cut-{mode}-{number:02d}"
            target, report = dest / (stem + ".mp4"), Path("checks") / stem
            if target.exists():
                continue
            try:
                report.mkdir(parents=True)
                break
            except FileExistsError:
                continue
        manifest = dict(video=str(target), sha256=digest(video), frames=plan["frames"], fps=fps,
                        width=w, height=h, selections=entries, contact_frames=indices)
        for name, data in (("edit", manifest), ("plan", plan)):
            (report / (name + ".json")).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
        (tmp / "contact.jpg").rename(report / "contact.jpg")
        video.rename(target)
        print(f"Verified {target} | {plan['frames']} frames | {fps} fps | {report}/contact.jpg")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preview", "final"))
    parser.add_argument("takes", nargs="+", metavar="SHOT=TAKE")
    args = parser.parse_args()
    os.chdir(Path(__file__).resolve().parent)
    try:
        assemble(args.mode, args.takes)
    except (OSError, TypeError, ValueError, KeyError, ZeroDivisionError, sp.CalledProcessError) as err:
        parser.error(str(err))
