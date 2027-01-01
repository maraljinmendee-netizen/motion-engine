import subprocess,json
from pathlib import Path
import numpy as np

def probe(path):
    command=["ffprobe","-v","error","-show_format","-show_streams","-of","json",str(path)]
    d=json.loads(subprocess.check_output(command));v=next(s for s in d["streams"] if s["codec_type"]=="video")
    a=next((s for s in d["streams"] if s["codec_type"]=="audio"),None)
    return {"width":v["width"],"height":v["height"],"fps":v["avg_frame_rate"],"frames":int(v.get("nb_frames",0)),"duration":float(d["format"]["duration"]),"video_codec":v["codec_name"],"audio_codec":a["codec_name"] if a else None,"bytes":Path(path).stat().st_size}
def verify(path):
    report=probe(path)
    subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(path),"-f","null","-"],check=True)
    # Sample all frames at 2 fps to identify black/static render failures, not aesthetic quality.
    data=subprocess.check_output(["ffmpeg","-v","error","-i",str(path),"-vf","fps=2,scale=96:54","-an","-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
    frames=np.frombuffer(data,dtype=np.uint8).reshape(-1,54,96,3).astype(float)
    if not len(frames):raise ValueError("No sample frames")
    diffs=np.mean(np.abs(np.diff(frames,axis=0)),axis=(1,2,3)) if len(frames)>1 else []
    report.update(decoded=True,sampled=len(frames),min_luma=round(float(frames.mean(axis=(1,2,3)).min()),2),
                  black_samples=int(np.sum(frames.mean(axis=(1,2,3))<3)),
                  avg_frame_change=round(float(np.mean(diffs)),3) if len(diffs) else 0,
                  static_samples=int(np.sum(np.asarray(diffs)<.15)))
    return report
