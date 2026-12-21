"""Local non-musical Foley. Frame indices refer to the locked picture, including cuts."""
from array import array
import math
import random
import wave

RATE = 48000
# Low/high filter corners (Hz), gain compensation, transient duration in seconds.
BANDS = {"wind": (45, 630, 5, 0), "waves": (90, 3200, 2.7, 0),
         "train": (32, 350, 6, 0), "footstep": (70, 950, 5, .22),
         "rail_joint": (120, 3400, 3, .16), "splash": (220, 6200, 2, .61),
         "bird": (1900, 6300, 2, .24)}


def limits(value, low, high):
    values = value if isinstance(value,list) else [value,value]
    if len(values)!=2 or any(type(v) not in (int,float) or not low<=v<=high for v in values):
        raise ValueError(f"Expected a value or pair in [{low},{high}]")
    return values


def bounds(start, stop, frames):
    if type(start)!=int or type(stop)!=int or not 0<=start<stop<=frames:
        raise ValueError(f"Invalid frame interval [{start}, {stop}) for {frames} frames")


def noise(track, rng, duration, start):
    effect = track["effect"]
    lo, hi, scale, transient = BANDS[effect]
    low = band = slow = bright = 0.
    a, b = (1-math.exp(-math.tau*h/RATE) for h in (lo,hi))
    attack = .004 if transient else .20
    flutter = rng.uniform(.88,1.12)
    for i in range(duration):
        t = i / RATE
        age = (i+start) / RATE
        value = rng.uniform(-1,1)
        low += a*(value-low)
        band += b*(value-band)
        x = (band-low)*scale
        if effect=="bird":
            # A brief sweep of resonant filtered air, with an irregular tail.
            f = 2650*flutter+1450*math.sin(12*t)
            slow += (2*math.sin(math.pi*f/RATE))*bright
            bright += (2*math.sin(math.pi*f/RATE))*(value-slow-.19*bright)
            x = .38*bright*math.sin(math.pi*i/duration)**2
        elif transient:
            x *= math.exp(-5*t*flutter/transient)
            if effect=="footstep":
                x += .21*value*math.exp(-65*t)
            elif effect=="rail_joint":
                x += .38*value*math.exp(-82*abs(t-.049))
        elif effect=="wind":
            x *= .65+.22*math.sin(age*1.41)+.13*math.sin(age*3.83)
        elif effect=="waves":
            x *= .12+.84*(.5+.5*math.sin(age*1.65+.46*math.sin(age*.87)))**2
        elif effect=="train":
            x += .15*value*(.6+.35*math.sin(11*age))
        yield x*min(1.,i/(RATE*attack),(duration-i)/(RATE*attack))


def mix(config, timeline, output):
    frames, fps = timeline["frames"], timeline["fps"]
    spans = {s["id"]:(s["start_frame"],s["frames"]) for s in timeline.get("selections",[])}
    sample = lambda f: round(f*RATE/fps)
    size = sample(frames)
    audio = array("f",[0.])* (size*2)
    tracks = config["tracks"]
    if not isinstance(tracks,list) or not tracks:
        raise ValueError("Supply at least one ambience track")
    rng = random.Random(config.get("seed",0))
    for track in tracks:
        kind = track["effect"]
        if kind not in BANDS:
            raise ValueError(f"Unknown effect {kind}")
        offset, length = spans[track["shot"]] if "shot" in track else (0,frames)
        first, stop = track.get("start",0), track.get("stop",length)
        bounds(first,stop,length)
        left, right = sample(first+offset), sample(stop+offset)
        transient = BANDS[kind][3]
        events = track.get("events") if transient else [first]
        if not isinstance(events,list) or not events or (not transient and "events" in track):
            raise ValueError("Use a non-empty events array for discrete sounds only")
        pan0,pan1 = limits(track.get("pan",0),-1,1)
        d0,d1 = limits(track.get("distance_m",1),.01,1e6)
        gain = track.get("gain_db",-18)
        if type(gain) not in (int,float) or not -100<=gain<=0:
            raise ValueError("Use gain_db in [-100,0]")
        level = 10**(gain/20)
        for frame in events:
            if type(frame)!=int or not first<=frame<stop:
                raise ValueError(f"Out-of-range {kind} event {frame}")
            start = sample(frame+offset)
            count = min(right-start,round(transient*RATE)) if transient else right-start
            for i,x in enumerate(noise(track,rng,count,start),start):
                if (i-start)%128==0:
                    t = (i-left)/(right-left)
                    angle = (1+pan0+(pan1-pan0)*t)*math.pi/4
                    gain = level/max(1,d0+(d1-d0)*t)
                    l,r = gain*math.cos(angle),gain*math.sin(angle)
                audio[2*i] += l*x
                audio[2*i+1] += r*x

    last=0
    for first,stop in config.get("tunnels",[]):
        bounds(first,stop,frames)
        if first<last:
            raise ValueError("Use ordered, disjoint tunnel intervals")
        last=stop
        a,b=sample(first),sample(stop)
        for ch,ms in enumerate((57,79)):
            delay=round(RATE*ms/1000)
            low=0.
            for i in range(a,b):
                j=2*i+ch
                wet=min(1.,(i-a)/(.15*RATE),(b-i)/(.15*RATE))
                low+=.17*(audio[j]-low)
                echo=audio[j-2*delay] if i-a>=delay else 0.
                audio[j]+=wet*(.76*low+.33*echo-audio[j])
    peak=max(map(abs,audio))
    if peak<1e-6:
        raise ValueError("No audible effect in timeline")
    mult=32767*min(1.,.82/peak)
    with wave.open(str(output),"wb") as wav:
        wav.setparams((2,2,RATE,size,"NONE","not compressed"))
        for j in range(0,len(audio),RATE*2):
            wav.writeframesraw(array("h",(round(x*mult) for x in audio[j:j+RATE*2])))
    return {"sample_rate":RATE, "samples_per_channel":size, "peak_before_limit":peak}
