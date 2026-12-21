#!/usr/bin/env python3
"""Build, profile or render a shot. Usage: python3 film.py preview | profile | final"""
import argparse
import hashlib
import json
import math
import os
import shutil
import subprocess as sp
import sys
import tempfile
import time
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ENGINE = "metal-mesh-v2"
QUALITIES = ("standard", "high")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_vector(v, n):
    require(isinstance(v, list) and len(v) == n and all(
        type(x) in (int, float) and math.isfinite(x) for x in v), f"Expected {n} numbers, got {v}")


def check_lighting(scene):
    lighting = scene.get("lighting", {})
    require(isinstance(lighting, dict), "Expected a lighting object")
    if "key_direction" in lighting:
        direction = lighting["key_direction"]
        check_vector(direction, 3)
        require(1e-6 < math.hypot(*direction) < 1e6, "Use a nonzero key_direction")
    points = lighting.get("points", [])
    require(isinstance(points, list), "Expected a list of point lights")
    for point in points:
        require(isinstance(point, dict), "Expected a point light object")
        check_vector(point["position"], 3)
        color = point.get("color", [1,1,1])
        check_vector(color, 3)
        check_vector([point["power"], point["radius"]], 2)
        require(min(color) >= 0 and point["power"] >= 0 and point["radius"] > 0,
                "Point lights need nonnegative color and power, and positive radius")
    for layer in scene["layers"]:
        require(type(layer.get("unlit", False)) is bool, "unlit must be true or false")
        if "roughness" in layer:
            check_vector([layer["roughness"]], 1)
            require(.1 <= layer["roughness"] <= 1, "roughness must be in [0.1, 1]")


def check_world(scene):
    env = scene.get("environment", {})
    require(isinstance(env, dict), "environment must be an object")
    for key, length in (("wind", 2), ("sky", 3), ("vessel", 4)):
        if key in env:
            check_vector(env[key], length)
    check_vector([env.get(k, 0) for k in ("phase", "water_y", "amplitude_m", "wavelength_m",
                                          "wake_m", "haze_per_m")], 6)
    require(env.get("wavelength_m", 5) > 0 and min(env.get("sky", [1])) >= 0 and
            all(env.get(k, 0) >= 0 for k in ("amplitude_m", "wake_m", "haze_per_m")),
            "Invalid wavelength, amplitude, sky or haze")
    if env.get("wake_m"):
        require("vessel" in env and any(env["vessel"][2:]), "Wake requires a moving vessel")
    require(isinstance(scene.get("sample_ranges", []),list), "Expected a list of sampling intervals")
    end = 0
    for span in scene.get("sample_ranges", []):
        require(isinstance(span, list) and len(span)==3 and all(type(i) is int for i in span)
                and end <= span[0] < span[1] <= scene["frames"] and span[2] >= 1,
                "Expected ordered, non-overlapping [first, stop, samples] intervals")
        end = span[1]


def check_geometry(layer, scene, name):
    effect = layer.get("effect", "none")
    require(effect in ("none","water","float","sway","drift"), f"Unknown effect for {name}")
    mesh = "mesh" in layer
    if mesh or effect != "none":
        require(layer.get("space","world")=="world", f"Use world coordinates for {name}")
    if effect != "none":
        require("environment" in scene, f"Add scene.environment for {name}")
    if effect == "float":
        require("vessel" in scene["environment"], f"Set vessel origin and velocity for {name}")
    if "response" in layer:
        check_vector([layer["response"]], 1)
        require(effect in ("sway","drift") and layer["response"]>=0, f"Invalid wind response for {name}")
    if mesh or effect=="water":
        require(not any(k in layer for k in ("map","rect","slope","inverse_slope")),
                f"{name} has explicit geometry, remove projection settings")
    else:
        check_vector(layer["rect"], 4)
        require(min(layer["rect"][2:]) > 0, f"Empty rectangle for {name}")
    if mesh:
        require(effect!="water" and "track_uv" not in layer and str(layer["mesh"]).lower().endswith(".obj"),
                f"Use a UV-mapped OBJ and track_xyz for {name}")
        check_vector(layer["track_xyz"], 3)
    if effect=="water":
        check_vector(layer["surface"], 4)
        require(min(layer["surface"][2:])>0, f"Invalid water extent for {name}")
        grid = layer.get("grid",128)
        require(type(grid) is int and 2<=grid<=2048, f"Use a water grid between 2 and 2048 for {name}")
    else:
        require(not any(k in layer for k in ("surface","reflection","grid")), f"Water settings on {name}")


def shot(override=None):
    scene, camera = [json.loads(Path(f"config/{k}.json").read_text()) for k in ("scene", "camera")]
    scene["quality"] = override if override is not None else scene.get("quality", "standard")
    require(scene["quality"] in QUALITIES, "quality must be standard or high")
    if scene["quality"] == "high":
        check_lighting(scene)
    for k in ("width", "height", "frames", "fps", "supersampling", "time_samples"):
        require(type(scene[k]) is int and scene[k] > 0, f"Invalid {k}")
    check_world(scene)
    w, h = scene["width"], scene["height"]
    require(min(w,h) >= 16 and w % 2 == h % 2 == 0, "Use even dimensions of at least 16 px")
    require(scene["frames"] >= 2 and scene["supersampling"] in (1, 2), "Use at least 2 frames and 1x or 2x sampling")
    check_vector([scene[k] for k in ("bloom","grain","vignette","exposure")], 4)
    check_vector([camera[k] for k in ("focal_mm","focus_m","defocus","ease","anchor","shutter_degrees")], 6)
    require(camera["focus_m"] > 0 and camera["focal_mm"] > 0 and camera["defocus"] >= 0, "Invalid lens")
    require(0 <= camera["ease"] <= 1 and 0 <= camera["anchor"] <= 1 and
            0 <= camera["shutter_degrees"] <= 360, "Invalid camera timing")
    for name in ("keys", "vehicle_keys"):
        if name == "vehicle_keys" and name not in camera:
            continue
        ts = [k["t"] for k in camera[name]]
        check_vector(ts, len(ts))
        require(len(ts) >= 2 and ts[0] == 0 and ts[-1] == 1 and
                all(a < b for a,b in zip(ts, ts[1:])), f"{name} must increase from 0 to 1")
        for key in camera[name]:
            check_vector(key["position"], 3)
            check_vector(key["rotation"], 3)
    times = scene.get("review_seconds", [])
    check_vector(times, len(times))
    require(all(0 <= t <= scene["frames"]/scene["fps"] for t in times), "review_seconds outside shot")
    assets, ids, depths = set(), set(), set()
    for layer in scene["layers"]:
        name = layer["id"]
        require(isinstance(name, str) and name and not any(c in name for c in ",\n\r") and name not in ids,
                f"Missing, unsafe or repeated layer id: {name}")
        ids.add(name)
        check_geometry(layer, scene, name)
        space = layer.get("space", "world")
        require(space in ("screen", "world", "vehicle"), f"Unknown space for {name}")
        if space == "vehicle":
            require("vehicle_keys" in camera, f"Set camera.vehicle_keys for {name}")
        if space != "screen":
            require(0.05 < layer["z"] < 100000, f"Invalid depth for {name}")
            if space == "world" and (layer.get("opacity", 1) or layer.get("end_opacity", 0)):
                depths.add(layer["z"])
        for key in ("opacity", "end_opacity", "at"):
            require(0 <= layer.get(key, 1) <= 1, f"Invalid {key} for {name}")
        check_vector(layer.get("tint", [1,1,1]), 3)
        check_vector(layer.get("slope", [0,0]), 2)
        if "inverse_slope" in layer:
            inv = layer["inverse_slope"]
            check_vector(inv, 2)
            require(space != "screen" and "slope" not in layer and "map" not in layer,
                    f"Use inverse_slope alone on a projected plane for {name}")
            require(sum(map(abs, inv)) < 2, f"Inverse depth crosses the horizon on {name}")
        if "track_uv" in layer:
            check_vector(layer["track_uv"], 2)
            require(all(0 <= v <= 1 for v in layer["track_uv"]), f"track_uv outside texture for {name}")
        if "fade" in layer:
            check_vector(layer["fade"], 2)
            require(0 <= layer["fade"][0] < layer["fade"][1] <= 1, f"Invalid fade for {name}")
        if "map" in layer:
            check_vector([layer["relief"]], 1)
        for key in ("file", "map", "mesh", "reflection"):
            if key!="file" and key not in layer:
                continue
            path = Path(layer[key])
            require(not path.is_absolute() and ".." not in path.parts and
                    (Path("assets")/path).resolve().is_relative_to(Path("assets").resolve()),
                    f"Expected a path under assets/ for {name}")
            assets.add(Path("assets") / path)
    require(len(depths) >= 2, "The layered renderer needs distinct world depths")
    missing = sorted(str(f) for f in assets if not f.is_file())
    require(not missing, "Missing assets: " + ", ".join(missing))
    return scene, sorted(assets)


def build():
    for binary in ("clang++", "ffmpeg", "ffprobe"):
        require(shutil.which(binary), f"Missing {binary}")
    sources = sorted(str(p) for p in Path("src").iterdir() if p.suffix in (".mm", ".cpp"))
    Path("build").mkdir(exist_ok=True)
    exe = Path("build/render")
    if not exe.exists() or any(p.stat().st_mtime_ns > exe.stat().st_mtime_ns for p in Path("src").iterdir()):
        sp.run(["clang++","-O3","-std=c++20","-fobjc-arc","-Wall","-Wextra",*sources,
                "-framework","Foundation","-framework","CoreGraphics","-framework","Metal",
                "-framework","ImageIO","-o",str(exe)], check=True)


def encode(mode, folder, target, w, h, fps, quality):
    cmd = ["ffmpeg","-nostdin","-v","error","-f","rawvideo","-pixel_format","rgba",
           "-video_size",f"{w}x{h}","-framerate",str(fps),"-i","pipe:0","-an",
           "-vf","scale=iw:ih:in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,"
                 "format=yuv420p,setparams=range=tv:color_primaries=bt709:color_trc=bt709:colorspace=bt709",
           "-c:v","libx264","-threads","6","-x264-params","lookahead-threads=1",
           "-preset","fast" if mode=="preview" else "medium","-crf","17",
           "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv",
           "-movflags","+faststart",str(target)]
    log = folder / "render.log"
    with log.open("w") as err, sp.Popen(["build/render", mode, str(folder/"motion.csv"), quality],
                                        stdout=sp.PIPE, stderr=err) as renderer:
        try:
            encoder = sp.run(cmd, stdin=renderer.stdout)
        finally:
            renderer.stdout.close()
        status = renderer.wait()
    if status or encoder.returncode:
        raise RuntimeError(log.read_text()[-1500:] + f"\nRender or encode failed. See {log}")
    print(log.read_text().strip())


def verify(file, folder, w, h, fps, frames, review_seconds):
    raw = sp.check_output(["ffprobe","-v","error","-count_frames","-show_streams","-of","json",str(file)])
    streams = json.loads(raw)["streams"]
    require(len(streams)==1, "Expected exactly one silent video stream")
    s = streams[0]
    expected = dict(codec_name="h264",width=w,height=h,pix_fmt="yuv420p",color_space="bt709",
                    color_primaries="bt709",color_transfer="bt709",nb_read_frames=str(frames))
    for k,v in expected.items():
        require(s.get(k)==v, f"{k}: expected {v}, got {s.get(k)}")
    require(Fraction(s["avg_frame_rate"])==fps and abs(float(s["duration"])-frames/fps)<0.5/fps,
            "Duration or frame rate mismatch")
    indices = {round(i*(frames-1)/11) for i in range(12)}
    indices.update(min(frames-1, int(t*fps+.5)) for t in review_seconds)
    indices = sorted(indices)
    cols = 4 if w>=h else 6
    rows = math.ceil(len(indices)/cols)
    size = "400:-2" if w>=h else "-2:340"
    pick = "+".join(f"eq(n\\,{n})" for n in indices)
    sp.run(["ffmpeg","-v","error","-xerror","-i",str(file),"-an","-vf",
            f"select={pick},scale={size}:flags=lanczos,tile={cols}x{rows}:padding=3",
            "-frames:v","1","-update","1",str(folder/"contact.jpg")],check=True)
    (folder/"probe.json").write_bytes(raw)
    return indices


def snapshot(folder, assets, metadata):
    # Archive the small recipe. Assets stay in this project and are identified by digest.
    recipe = folder / "recipe"
    recipe.mkdir()
    for name in ("config","src","shaders","prompts"):
        if Path(name).is_dir():
            shutil.copytree(name, recipe/name)
    # A temporary override must reproduce on restore without changing the live project.
    cfg = recipe/"config/scene.json"
    scene = json.loads(cfg.read_text())
    if scene.get("quality") != metadata["quality"]:
        scene["quality"] = metadata["quality"]
        cfg.write_text(json.dumps(scene, ensure_ascii=False, indent=2)+"\n")
    for name in ("film.py","brief.md","delivery.py","ambience.py"):
        if Path(name).is_file():
            shutil.copy2(name, recipe/name)
    metadata["inputs_sha256"] = {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in assets}
    (folder/"run.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+"\n")


def profile(scene):
    n, fps = scene["frames"], scene["fps"]
    frames = {0, n//2, n-1}
    frames.update(min(n-1, round(t*fps)) for t in scene.get("review_seconds", []))
    # Weight each interval by its duration. A brief fast foreground should not
    # dominate the forecast simply because it has many inspection frames.
    boundaries={0,n}
    for a,b,_ in scene.get("sample_ranges", []):
        boundaries.update((a,b))
    cuts=sorted(boundaries)
    spans=list(zip(cuts,cuts[1:]))
    frames.update((a+b)//2 for a,b in spans)
    result = sp.check_output(["build/render", "profile", ",".join(map(str,sorted(frames))), scene["quality"]])
    stats = json.loads(result)
    estimate=stats["setup_s"]
    for a,b in spans:
        times=[s["wall_s"] for s in stats["samples"] if a<=s["frame"]<b]
        estimate+=(b-a)*sum(times)/len(times)
    scale = scene["supersampling"]
    stats.update(quality=scene["quality"], frames=n, time_samples=scene["time_samples"],
                 sample_ranges=scene.get("sample_ranges", []),
                 internal=[scene["width"]*scale,scene["height"]*scale],
                 estimated_render_s=round(estimate,3))
    stats["working_set_fraction"] = (round(stats["allocated_bytes"]/stats["working_set_bytes"],3)
                                     if stats["working_set_bytes"] else None)
    folder = Path("checks")/f"profile-{time.time_ns()}"
    folder.mkdir(parents=True)
    (folder/"profile.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2)+"\n")
    (folder/"scene.json").write_text(json.dumps(scene,ensure_ascii=False,indent=2)+"\n")
    shutil.copy2("config/camera.json",folder/"camera.json")
    print(f"{folder}/profile.json | {stats['device']} | estimated render {stats['estimated_render_s']}s excluding encode")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=("preview","profile","final"))
    ap.add_argument("--quality", choices=QUALITIES, help="Override this run only (default: project setting)")
    args = ap.parse_args()
    mode = args.mode
    os.chdir(ROOT)
    scene, assets = shot(args.quality)
    quality = scene["quality"]
    engine = ENGINE if quality == "standard" else ENGINE + "-high"
    w,h,fps,frames = (scene[k] for k in ("width","height","fps","frames"))
    if mode=="preview":
        w,h = w//4*2,h//4*2
    build()
    if mode=="profile":
        profile(scene)
        return
    dest = Path("previews" if mode=="preview" else "output")
    dest.mkdir(exist_ok=True)
    version = 1
    while True:
        stem=f"{mode}-{version:02d}"
        folder=Path("checks")/stem
        file=dest/(stem+".mp4")
        if not file.exists():
            try:
                folder.mkdir(parents=True)
                break
            except FileExistsError:
                pass
        version+=1
    start = time.monotonic()
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        partial=Path(tmp)/"encoding.mp4"
        encode(mode,folder,partial,w,h,fps,quality)
        render_s=round(time.monotonic()-start,3)
        indices=verify(partial,folder,w,h,fps,frames,scene.get("review_seconds", []))
        snapshot(folder,assets,dict(engine=engine, quality=quality, mode=mode, render_seconds=render_s, width=w,height=h,
                    fps=fps,frames=frames,contact_frames=indices,video=str(file),audio=False))
        partial.rename(file)
    print(f"Verified {file} | {quality} | {w}x{h} | {frames} frames | {fps} fps | {folder}/contact.jpg")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, TypeError, OSError, RuntimeError, KeyError, sp.CalledProcessError) as exc:
        sys.exit(f"cinefilm: {exc}")
