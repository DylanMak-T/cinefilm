"""Inspect a silent take or add frame-synchronous ambience to a separate copy."""
import argparse
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess as sp


def write(path, obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")


def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda:source.read(1048576),b""):
            h.update(block)
    return h.hexdigest()


def streams(video):
    return json.loads(sp.check_output(["ffprobe","-v","error","-count_frames","-show_streams",
                                       "-of","json",str(video)]))["streams"]


def verify(video, data, audible=False):
    info=streams(video)
    v=[s for s in info if s["codec_type"]=="video"]
    a=[s for s in info if s["codec_type"]=="audio"]
    if len(v)!=1 or len(a)!=int(audible) or len(info)!=1+int(audible):
        raise ValueError(f"Unexpected streams in {video}")
    s=v[0]
    n,fps=data["frames"],data["fps"]
    if (s["codec_name"]!="h264" or int(s["nb_read_frames"])!=n or Fraction(s["avg_frame_rate"])!=fps
            or (s["width"],s["height"])!=(data["width"],data["height"])
            or abs(float(s["duration"])-n/fps)>.5/fps):
        raise ValueError(f"Picture does not match the selected timeline in {video}")
    if audible and (a[0]["codec_name"]!="aac" or a[0]["channels"]!=2 or int(a[0]["sample_rate"])!=48000
                    or abs(float(a[0]["duration"])-n/fps)>1025/48000
                    or abs(float(a[0].get("start_time",0))-float(s.get("start_time",0)))>1025/48000):
        raise ValueError("Unexpected AAC format, start time or duration")
    return info


def reserve(action, take, dest):
    i=1
    while True:
        stem=f"{action}-{take}-{i:02d}"
        folder=Path("checks")/stem
        target=dest/(stem+".mp4")
        if not target.exists():
            try:
                folder.mkdir(parents=True)
                return folder,target
            except FileExistsError:
                pass
        i+=1


def review(video, data, folder, extra):
    fps,n=data["fps"],data["frames"]
    if any(not 0<=i<n for i in extra):
        raise ValueError("Inspection frame outside picture")
    raw=sp.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_frames",
                         "-show_entries","frame=best_effort_timestamp_time","-of","json",str(video)])
    ts=json.loads(raw)["frames"]
    if len(ts)!=n:
        raise ValueError("Incomplete decode")
    timing=[i for i,s in enumerate(ts) if abs(float(s["best_effort_timestamp_time"])*fps-i)>.02]
    filters="scale=320:-2,blackdetect=d=0.08:pix_th=0.05,freezedetect=n=-55dB:d=0.35"
    run=sp.run(["ffmpeg","-nostdin","-hide_banner","-nostats","-xerror","-i",str(video),"-an",
                "-vf",filters,"-f","null","-"],stderr=sp.PIPE,text=True,check=True)
    alerts=[line for line in run.stderr.splitlines() if "black_start:" in line or "freeze_" in line]
    focus={0,n//2,n-1,*extra,*timing}
    focus.update(s["start_frame"] for s in data.get("selections",[]))
    for line in alerts:
        for value in re.findall(r"(?:black|freeze)_(?:start|end)\s*:\s*([0-9.]+)",line):
            focus.add(min(n-1,round(float(value)*fps)))
    # A short strip on both sides of the actual event, independent of motion.csv.
    frames=sorted({i+d for i in focus for d in (-2,-1,0,1,2) if 0<=i+d<n})
    groups={}
    for start in range(0,len(frames),20):
        block=frames[start:start+20]
        pick="+".join(f"eq(n\\,{i})" for i in block)
        name=f"neighbors-{start//20+1:02d}.jpg"
        filt=f"select={pick},scale=320:320:force_original_aspect_ratio=decrease,tile=5x4:padding=3"
        sp.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(video),"-an","-vf",filt,
                "-frames:v","1","-q:v","2","-update","1",str(folder/name)],check=True)
        groups[name]=block
    return dict(irregular_timestamps=timing,possible_black_or_freeze=alerts,frames_by_sheet=groups)


def sound(video, data, folder, target, config):
    import ambience
    settings=json.loads(config.read_text(encoding="utf-8"))
    write(folder/"sound.json",settings)
    for script in ("ambience.py","delivery.py"):
        shutil.copy2(script,folder/script)
    wav=folder/"ambience.wav"
    details=ambience.mix(settings,data,wav)
    tmp=folder/"mux.mp4"
    sp.run(["ffmpeg","-nostdin","-v","error","-xerror","-i",str(video),"-i",str(wav),
            "-map","0:v:0","-map","1:a:0","-c:v","copy","-c:a","aac","-b:a","192k",
            "-ar","48000","-ac","2","-movflags","+faststart",str(tmp)],check=True)
    info=verify(tmp,data,True)
    write(folder/"probe.json",info)
    tmp.rename(target)
    return dict(video=str(target),sha256=digest(target),**details)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("review","sound"))
    parser.add_argument("take",help="preview-01, final-01, cut-preview-01 or cut-final-01")
    parser.add_argument("--frames",nargs="+",type=int,default=[],help="Extra frames for review")
    parser.add_argument("--config",type=Path,default=Path("config/sound.json"))
    args=parser.parse_args()
    os.chdir(Path(__file__).resolve().parent)
    m=re.fullmatch(r"(cut-)?(preview|final)-[0-9]+",args.take)
    if not m:
        parser.error("Choose an existing numbered silent take")
    dest=Path("previews" if m[2]=="preview" else "output")
    video=dest/(args.take+".mp4")
    source=Path("checks")/args.take
    try:
        data=json.loads((source/("edit.json" if m[1] else "run.json")).read_text())
        verify(video,data)
        checksum=digest(video)
        if data.get("sha256",checksum)!=checksum:
            raise ValueError("Selected video changed since assembly")
        folder,target=reserve(args.action,args.take,dest)
        if args.action=="sound":
            report=sound(video,data,folder,target,args.config)
        else:
            focus=list(args.frames)
            cfg=source/"recipe/config/scene.json"
            if cfg.exists():
                scene=json.loads(cfg.read_text())
                focus.extend(min(data["frames"]-1,round(t*data["fps"])) for t in scene.get("review_seconds",[]))
            report=review(video,data,folder,focus)
        report.update(source_video=str(video), source_sha256=checksum, frames=data["frames"], fps=data["fps"])
        write(folder/(args.action+"-report.json"),report)
        print(folder,report.get("video",""))
    except (OSError,TypeError,ValueError,KeyError,sp.CalledProcessError) as err:
        parser.error(str(err))


if __name__=="__main__":
    main()
