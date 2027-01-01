"""Validated timeline format; all time values in seconds, camera offsets normalized."""
from pathlib import Path
import json, math
from .presets import STYLES

def finite(v,label,lo=None,hi=None):
    if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v):raise ValueError(f"{label} must be a finite number")
    if lo is not None and v<lo or hi is not None and v>hi:raise ValueError(f"{label} out of range")
    return v
def validate(p, root=None):
    if not isinstance(p,dict):raise ValueError("Project must be a JSON object")
    for k in ("width","height","fps","duration","clips"):
        if k not in p:raise ValueError(f"Missing project.{k}")
    for k in ("width","height"):
        if type(p[k])!=int or p[k]%2 or not 64<=p[k]<=4096:raise ValueError(f"{k} must be an even integer 64..4096")
    if type(p["fps"])!=int or not 1<=p["fps"]<=60:raise ValueError("fps must be an integer 1..60")
    duration=finite(p["duration"],"duration",1/p["fps"],3600)
    if not isinstance(p["clips"],list) or not p["clips"]:raise ValueError("At least one clip is required")
    def local(path):
        if not isinstance(path,str) or "://" in path:raise ValueError("Media must be a local file path")
        if root is not None and not (Path(root)/path).is_file():raise ValueError(f"Missing media: {path}")
    if p.get("audio"):local(p["audio"]);finite(p.get("audio_offset",0),"audio_offset",0)
    for c in p["clips"]:
        if not isinstance(c,dict):raise ValueError("Clip must be an object")
        a=finite(c.get("start"),"start",0,duration);b=finite(c.get("end"),"end",0,duration)
        if b<=a:raise ValueError("Clip end must follow start")
        kind=c.get("kind","visual")
        if kind=="visual" and c.get("style") not in STYLES:raise ValueError(f"Unknown style: {c.get('style')}")
        elif kind in ("video","image"):local(c.get("source"));finite(c.get("source_start",0),"source_start",0)
        elif kind=="text":
            if not isinstance(c.get("text"),str) or not c["text"]:raise ValueError("Text clip needs text")
            if c.get("position","bottom") not in ("top","center","bottom"):raise ValueError("Unknown text position")
        elif kind not in ("visual","video","image","text"):raise ValueError(f"Unknown clip kind: {kind}")
        finite(c.get("layer",0),"layer",-100,100);finite(c.get("opacity",1),"opacity",0,1)
        for key in ("fade_in","fade_out"):finite(c.get(key,0),key,0,b-a)
        if not isinstance(c.get("seed",0),int):raise ValueError("seed must be integer")
        params=c.get("params",{})
        if not isinstance(params,dict):raise ValueError("params must be a JSON object")
        for key,lo,hi in [("speed",.1,4),("reactivity",0,2),("hue",-180,180)]:
            if key in params:finite(params[key],key,lo,hi)
        for key in ("title","subtitle"):
            if key in params and (not isinstance(params[key],str) or len(params[key])>40):raise ValueError(f"{key} must be text up to 40 characters")
        frames=c.get("camera",[])
        last=-1
        for key in frames:
            ts=finite(key.get("time"),"camera.time",0,b-a)
            if ts<=last:raise ValueError("Camera keyframes must be strictly ascending")
            last=ts
            for name,lo,hi in [("zoom",.25,5),("pan_x",-1,1),("pan_y",-1,1),("rotation",-360,360)]:
                if name in key:finite(key[name],name,lo,hi)
        for e in c.get("effects",[]):
            if e.get("type") not in ("grade","grain","vignette","bloom","chromatic","glitch","scanlines","wave"):raise ValueError(f"Unknown effect {e.get('type')}")
            finite(e.get("amount",.3),"effect.amount",0,1)
    return p
def read(path):
    path=Path(path).resolve();return validate(json.loads(path.read_text()),path.parent),path.parent
def plan(analysis,style="liquid-chrome",width=1280,height=720,fps=24,seconds=None,seed=42):
    if style not in STYLES:raise ValueError("Unknown style")
    duration=seconds if seconds is not None else analysis["duration"]
    beats=analysis.get("beats",[]) if analysis else []
    # Four-beat phrase cuts; fallback three-second shots with no fabricated beats.
    cuts=[0.]+[round(b,3) for i,b in enumerate(beats) if i%4==0 and .8<b<duration-.8]+[duration]
    if len(cuts)==2 and duration>4:
        cuts=[0.]+[i for i in range(3,math.ceil(duration),3) if i<duration-.5]+[duration]
    clips=[]
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])):
        clips.append(dict(start=a,end=b,style=style,seed=seed+i,camera=[
            dict(time=0,zoom=1.02 if i%2==0 else 1.16,pan_x=0,pan_y=0,rotation=0),
            dict(time=b-a,zoom=1.16 if i%2==0 else 1.02,pan_x=.04*(-1)**i,pan_y=-.018,rotation=0)],
            effects=[dict(type="vignette",amount=.22)]))
    return dict(width=width,height=height,fps=fps,duration=duration,clips=clips)
