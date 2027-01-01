import argparse,json,shutil,sys
from pathlib import Path
from . import __version__,audio,project,render,quality
from .presets import STYLES
def write(path,data):
    Path(path).parent.mkdir(parents=True,exist_ok=True);Path(path).write_text(json.dumps(data,indent=2)+"\n")
def main():
    a=argparse.ArgumentParser(prog="python -m motion",description="MOTION AI video production engine")
    a.add_argument("--version",action="version",version=__version__)
    sub=a.add_subparsers(dest="cmd",required=True)
    sub.add_parser("doctor");sub.add_parser("styles")
    p=sub.add_parser("analyze");p.add_argument("audio");p.add_argument("-o","--out",required=True);p.add_argument("--offset",type=float,default=0);p.add_argument("--seconds",type=float)
    p=sub.add_parser("plan");p.add_argument("-o","--out",required=True);p.add_argument("--audio");p.add_argument("--style",choices=STYLES,default="liquid-chrome");p.add_argument("--seconds",type=float);p.add_argument("--offset",type=float,default=0);p.add_argument("--width",type=int,default=1280);p.add_argument("--height",type=int,default=720);p.add_argument("--fps",type=int,default=24);p.add_argument("--seed",type=int,default=42)
    p=sub.add_parser("validate");p.add_argument("project")
    p=sub.add_parser("render");p.add_argument("project");p.add_argument("-o","--out",required=True);p.add_argument("--crf",type=int,default=18);p.add_argument("--quiet",action="store_true")
    p=sub.add_parser("blender-render");p.add_argument("scene");p.add_argument("-o","--out",required=True);p.add_argument("--start",type=int,default=1);p.add_argument("--end",type=int,default=24);p.add_argument("--fps",type=int,default=24);p.add_argument("--percent",type=int,default=100)
    p=sub.add_parser("qc");p.add_argument("video");p.add_argument("-o","--out")
    q=a.parse_args()
    if q.cmd=="doctor":
        import numpy,PIL
        d={"engine":__version__,"python":sys.version.split()[0],"numpy":numpy.__version__,"pillow":PIL.__version__,"ffmpeg":shutil.which("ffmpeg"),"ffprobe":shutil.which("ffprobe"),"blender_optional":shutil.which("blender")}
        print(json.dumps(d,indent=2));return 0 if d["ffmpeg"] and d["ffprobe"] else 1
    if q.cmd=="styles":print(json.dumps(STYLES,indent=2))
    elif q.cmd=="analyze":
        d=audio.write_analysis(q.audio,q.out,q.offset,q.seconds);print(json.dumps({k:v for k,v in d.items() if k!="features"},indent=2))
    elif q.cmd=="plan":
        if not q.audio and q.seconds is None:a.error("provide --audio or --seconds")
        analysis=audio.analyze(q.audio,q.offset,q.seconds) if q.audio else None
        d=project.plan(analysis,q.style,q.width,q.height,q.fps,q.seconds,q.seed)
        if q.audio:
            import os
            d["audio"]=os.path.relpath(Path(q.audio).resolve(),Path(q.out).resolve().parent);d["audio_offset"]=q.offset
        project.validate(d);write(q.out,d);print(q.out)
    elif q.cmd=="validate":project.read(q.project);print("Valid timeline")
    elif q.cmd=="render":
        p,root=project.read(q.project);print(json.dumps(render.render(p,root,q.out,q.crf,not q.quiet),indent=2))
    elif q.cmd=="blender-render":
        from .blender import render_blend
        print(render_blend(q.scene,q.out,q.start,q.end,q.fps,q.percent))
    elif q.cmd=="qc":
        result=quality.verify(q.video)
        if q.out:write(q.out,result)
        print(json.dumps(result,indent=2))
    return 0
if __name__=="__main__":
    try:sys.exit(main())
    except (ValueError,OSError,RuntimeError) as exc:print(f"Error: {exc}",file=sys.stderr);sys.exit(2)
