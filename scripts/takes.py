#!/usr/bin/env python3
"""Compare two local renders or restore a run in a new folder. Run inside the shot."""
import argparse
import hashlib
import json
import re
import shutil
import subprocess as sp
import sys
from pathlib import Path


def take(name):
    if not re.fullmatch(r"(preview|final)-[0-9]+", name):
        raise ValueError("Use a run identifier such as preview-01")
    directory = Path("checks") / name
    run = json.loads((directory / "run.json").read_text())
    recipe = directory / "recipe"
    video = Path("previews" if name.startswith("preview") else "output") / (name + ".mp4")
    return run, recipe, video


def compare(first, second):
    a, ra, va = take(first)
    b, rb, vb = take(second)
    for key in ("width","height","frames","fps","mode"):
        if a[key] != b[key]:
            raise ValueError(f"Cannot synchronize runs with different {key}")
    def camera(r):
        return json.loads((r / "config/camera.json").read_text())
    ah, bh = a["inputs_sha256"], b["inputs_sha256"]
    differences = sorted(k for k in set(ah) | set(bh) if ah.get(k) != bh.get(k))
    direction = "vstack" if a["width"] >= a["height"] else "hstack"
    video = Path("checks") / f"{first}-vs-{second}.mp4"
    report = {"order": [first,second], "layout":direction,"engine":[a["engine"],b["engine"]],
              "quality":[r.get("quality", "standard" if r["engine"]=="metal-mesh-v2" else None) for r in (a,b)],
              "camera_changed":camera(ra)!=camera(rb), "changed_inputs":differences,
              "render_seconds":[a["render_seconds"],b["render_seconds"]]}
    if not video.exists():
        tmp = video.with_suffix(".partial.mp4")
        try:
            sp.run(["ffmpeg","-nostdin","-v","error","-y","-i",str(va),"-i",str(vb),
                    "-filter_complex",f"[0:v][1:v]{direction}=inputs=2:shortest=1[v]",
                    "-map","[v]","-an","-c:v","libx264","-crf","15","-preset","fast",
                    "-movflags","+faststart",str(tmp)],check=True)
            tmp.rename(video)
        finally:
            tmp.unlink(missing_ok=True)
    video.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n")
    print(video, json.dumps(report,ensure_ascii=False))


def restore(name, target):
    run, recipe, _ = take(name)
    target = target.expanduser().resolve()
    if target.exists() or target.is_relative_to(recipe.resolve()):
        raise ValueError("Use a fresh directory outside the recipe")
    inputs = []
    for key, digest in run["inputs_sha256"].items():
        p = Path(key)
        if not p.resolve().is_relative_to(Path("assets").resolve()) or p.is_absolute() or ".." in p.parts:
            raise ValueError(f"Unexpected asset location: {key}")
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest()!=digest:
            raise ValueError(f"Missing or changed input. Recover original before replay: {key}")
        inputs.append(p)
    shutil.copytree(recipe,target)
    for p in inputs:
        (target/p).parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(p,target/p)
    print(f"Restored {name} to {target}")


if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    sub=ap.add_subparsers(dest="action",required=True)
    comp=sub.add_parser("compare")
    comp.add_argument("first")
    comp.add_argument("second")
    back=sub.add_parser("restore")
    back.add_argument("name")
    back.add_argument("target",type=Path)
    args=ap.parse_args()
    try:
        if args.action=="compare":
            compare(args.first,args.second)
        else:
            restore(args.name,args.target)
    except (OSError,ValueError,KeyError,sp.CalledProcessError) as exc:
        sys.exit(f"cinefilm: {exc}")
