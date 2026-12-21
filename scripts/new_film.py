#!/usr/bin/env python3
"""Create a local, self-contained, non-overwriting film project. No network calls."""
import argparse
import json
import math
import re
import shutil
import sys
from pathlib import Path


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def plan_shots(source, scene, seconds):
    raw = sys.stdin.read() if source == "-" else Path(source).expanduser().read_text(encoding="utf-8")
    plan = json.loads(raw)
    if not isinstance(plan, dict) or not isinstance(plan.get("world"), str) or not plan["world"].strip():
        raise ValueError("Describe the shared world in 'world'")
    shots = plan.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("Expected a non-empty shots list")
    fps = scene["fps"]
    start, ids = 0, set()
    for shot in shots:
        if not isinstance(shot, dict):
            raise ValueError("Each shot must be an object")
        key = shot.get("id")
        if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", key) or key.lower() in ids:
            raise ValueError(f"Unsafe or duplicate shot id: {key}")
        ids.add(key.lower())
        for field in ("action", "camera"):
            if not isinstance(shot.get(field), str) or not shot[field].strip():
                raise ValueError(f"{key} needs a {field} description")
        end = shot.get("end")
        if type(end) not in (int, float) or not math.isfinite(end * fps):
            raise ValueError(f"{key} needs a finite end time in seconds")
        # Round cumulative cuts once so adjacent shots share the exact same boundary.
        stop = round(end * fps)
        if stop - start < 2:
            raise ValueError(f"{key} ends too early. Use increasing cuts with at least two frames per shot")
        points = shot.get("review_seconds", [])
        if not isinstance(points, list) or any(type(t) not in (int, float)
                or not 0 <= t <= (stop - start) / fps for t in points):
            raise ValueError(f"{key} review_seconds must be local to this shot")
        shot.update(start_frame=start, frames=stop - start)
        start = stop
    if seconds is not None and start != scene["frames"]:
        raise ValueError("The last cut must agree with --seconds")
    plan.update(fps=fps, frames=start, width=scene["width"], height=scene["height"])
    return plan


def create_shot(root, template, scene, brief, shot=None, world=None):
    shutil.copytree(template, root, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"))
    for folder in ("assets/original", "assets/layers", "assets/depth", "assets/geometry",
                   "prompts", "checks", "previews", "output"):
        (root / folder).mkdir(parents=True, exist_ok=True)
    if shot is not None:
        scene = dict(scene, frames=shot["frames"], review_seconds=shot.get("review_seconds", []))
        write_json(root / "config/direction.json", {"world": world, "shot": shot})
    write_json(root / "config/scene.json", scene)
    (root / "brief.md").write_text(brief, encoding="utf-8")


def shot_notes(shot):
    first = shot["start_frame"]
    notes = [f"## {shot['id']} · 全片第 {first}–{first + shot['frames'] - 1} 帧",
             shot["action"], "机位与运动　" + shot["camera"]]
    if shot.get("risk"):
        notes.append("试拍先查　" + str(shot["risk"]))
    return "\n\n".join(notes) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("directory", type=Path)
    ap.add_argument("--idea", required=True)
    ap.add_argument("--size", help="e.g. 1080x1920")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--fps", type=int)
    ap.add_argument("--plan", help="Director's JSON plan, or - for stdin. One shot keeps the single-shot layout.")
    ap.add_argument("--quality", choices=("standard", "high"),
                    help="Metal rendering for this project (default: standard)")
    args = ap.parse_args()
    template = Path(__file__).resolve().parents[1] / "assets" / "starter"
    scene = json.loads((template / "config/scene.json").read_text(encoding="utf-8"))
    if args.quality:
        scene["quality"] = args.quality
    if args.size:
        if not re.fullmatch(r"\d+[xX]\d+", args.size):
            ap.error("Expected WIDTHxHEIGHT")
        w, h = map(int, args.size.lower().split("x"))
        if min(w, h) < 16 or w % 2 or h % 2:
            ap.error("Use even dimensions of at least 16 px")
        scene.update(width=w, height=h)
    fps = args.fps if args.fps is not None else scene["fps"]
    seconds = args.seconds if args.seconds is not None else scene["frames"] / scene["fps"]
    if not (fps >= 1 and 2 <= seconds * fps < float("inf")):
        ap.error("Use a positive frame rate and at least two frames")
    scene.update(fps=fps, frames=round(fps * seconds))
    root = args.directory.expanduser().resolve()
    brief = "# 创意原文\n\n" + args.idea.strip() + "\n"
    try:
        if not args.plan:
            create_shot(root, template, scene, brief)
        else:
            plan = plan_shots(args.plan, scene, args.seconds)
            plan["idea"] = args.idea.strip()
            brief += "\n## 共同场景与连续性\n\n" + plan["world"] + "\n\n"
            multi = len(plan["shots"]) > 1
            if multi:
                root.mkdir(parents=True, exist_ok=False)
                write_json(root / "plan.json", plan)
                (root / "brief.md").write_text(brief + "\n".join(map(shot_notes, plan["shots"])),
                                             encoding="utf-8")
                shutil.copy2(template.parent / "assemble.py", root / "assemble.py")
                (root / "config").mkdir()
                for helper in ("delivery.py", "ambience.py"):
                    shutil.copy2(template / helper, root / helper)
            for shot in plan["shots"]:
                target = root / "shots" / shot["id"] if multi else root
                create_shot(target, template, scene, brief + shot_notes(shot), shot, plan["world"])
    except FileExistsError:
        ap.error(f"Already exists, resume in place or choose another directory: {root}")
    except (ValueError, OSError, OverflowError) as exc:
        ap.error(str(exc))
    print(root)


if __name__ == "__main__":
    main()
