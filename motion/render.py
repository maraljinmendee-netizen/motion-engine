"""Compositor + FFmpeg streaming encoder. No shell commands or network dependencies."""
import json, math, os, subprocess, tempfile, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import audio
from .visuals import RENDERERS, grid, font, im, noise

def easing(u):return u*u*(3-2*u)
def camera_at(keys,t):
    default=dict(zoom=1.,pan_x=0.,pan_y=0.,rotation=0.)
    if not keys:return default
    vals=[];cur=default.copy()
    for k in keys:
        cur={**cur,**{n:k[n] for n in default if n in k}};vals.append((k["time"],cur))
    if t<=vals[0][0]:return vals[0][1]
    for (a,x),(b,y) in zip(vals,vals[1:]):
        if a<=t<=b:
            u=easing((t-a)/(b-a));return {k:x[k]+(y[k]-x[k])*u for k in default}
    return vals[-1][1]

def camera_transform(img,c):
    w,h=img.size;z=c['zoom'];a=math.radians(c['rotation']);ca,sa=math.cos(a)/z,math.sin(a)/z
    dx,dy=c['pan_x']*w,c['pan_y']*h
    if z==1 and a==0 and dx==dy==0:return img
    return img.transform((w,h),Image.Transform.AFFINE,(ca,sa,w/2-ca*(w/2+dx)-sa*(h/2+dy),-sa,ca,h/2+sa*(w/2+dx)-ca*(h/2+dy)),Image.Resampling.BICUBIC)

def apply_effect(img,e,t,f,seed):
    amount=e.get("amount",.3);kind=e["type"]; w,h=img.size; a=np.asarray(img.convert("RGB")).astype(np.float32)
    alpha=img.getchannel("A") if img.mode=="RGBA" else None
    x,y=grid(w,h)
    if kind=="grade":
        a=(a-128)*(1+amount*.38)+128+np.array([18,3,-12])*amount
    elif kind=="grain":a+=noise(w,h,(seed+int(t*24))%100000)[...,None]*amount*12
    elif kind=="vignette":a*=1-np.minimum(1,(x*x+y*y)*.34)[...,None]*amount
    elif kind=="bloom":
        bright=np.maximum(0,a-130)*1.6
        a+=np.asarray(im(bright).filter(ImageFilter.GaussianBlur(max(2,h*.018))))*amount
    elif kind=="chromatic":
        d=int(w*.008*amount*(1+f["onset"]));a[:,:,0]=np.roll(a[:,:,0],d,axis=1);a[:,:,2]=np.roll(a[:,:,2],-d,axis=1)
    elif kind=="glitch":
        for j in range(6):
            y0=int((.11+j*.13)*h);z=int(h*.013+2)
            a[y0:y0+z]=np.roll(a[y0:y0+z],int(w*.04*amount*f["onset"]*((j%2)*2-1)),axis=1)
    elif kind=="scanlines":a*=1-(np.arange(h)%3==0)[:,None,None]*amount*.12
    elif kind=="wave":
        rows=np.arange(h);shift=(np.sin(rows*.045+t*3)*w*.018*amount*(.3+f["bass"])).astype(int)
        a=a[rows[:,None],(np.arange(w)[None,:]+shift[:,None])%w]
    result=im(a)
    if alpha is not None:result.putalpha(alpha)
    return result

def text_img(w,h,c):
    img=Image.new("RGBA",(w,h));d=ImageDraw.Draw(img);text=c["text"]
    size=int(h*c.get("size",.065)); F=font(max(10,size)); limit=w*.86
    while d.multiline_textbbox((0,0),text,font=F,align="center")[2]>limit and size>10:
        size-=2;F=font(size)
    bound=d.multiline_textbbox((0,0),text,font=F,align="center");tw=bound[2]-bound[0];th=bound[3]-bound[1]
    yy={"top":h*.10,"center":h*.50,"bottom":h*.82}[c.get("position","bottom")]
    d.multiline_text(((w-tw)/2,yy-th/2),text,font=F,fill=c.get("color","white"),align="center",stroke_width=max(1,size//30),stroke_fill=(0,0,0,190))
    return img

def media_frames(c,root,w,h,fps,temp,index):
    source=root/c["source"]
    vf=f"fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h}"
    out=Path(temp)/f"media-{index}.rgb"
    duration=c["end"]-c["start"]+1/fps
    cmd=["ffmpeg","-v","error","-nostdin","-threads","2","-ss",str(c.get("source_start",0)),"-i",str(source),"-t",str(duration),"-an","-filter_threads","2","-vf",vf,"-pix_fmt","rgb24","-f","rawvideo","-y",str(out)]
    subprocess.run(cmd,check=True)
    frames=out.stat().st_size//(w*h*3)
    if not frames:raise ValueError(f"No decoded frames: {source}")
    return np.memmap(out,dtype=np.uint8,mode="r",shape=(frames,h,w,3))

def prepare(p,root,temp):
    cache={}
    for i,c in enumerate(p["clips"]):
        kind=c.get("kind","visual")
        if kind=="video":cache[i]=media_frames(c,root,p["width"],p["height"],p["fps"],temp,i)
        elif kind=="image":
            img=Image.open(root/c["source"]).convert("RGBA");w,h=p["width"],p["height"];scale=max(w/img.width,h/img.height);img=img.resize((round(img.width*scale),round(img.height*scale)),Image.Resampling.LANCZOS);x=(img.width-w)//2;y=(img.height-h)//2;cache[i]=img.crop((x,y,x+w,y+h))
        elif kind=="text":cache[i]=text_img(p["width"],p["height"],c)
    return cache

def frame(p,t,analysis,cache):
    w,h=p["width"],p["height"]; result=Image.new("RGBA",(w,h),p.get("background","#08090e"));f=audio.at(analysis,t)
    for i,c in sorted(enumerate(p["clips"]),key=lambda item:(item[1].get("layer",0),item[0])):
        if not c["start"]<=t<c["end"]:continue
        local=t-c["start"];kind=c.get("kind","visual")
        if kind=="visual":
            # Scene clocks loop at 8 seconds by default for repeatable choreographic motion.
            params=c.get("params",{}); strength=params.get("reactivity",1.)
            features={k:min(1,v*strength) for k,v in f.items()};features["params"]=params
            img=RENDERERS[c["style"]](w,h,(local*params.get("speed",1.))%8,c.get("seed",42),features)
            if params.get("hue"):
                arr=np.asarray(img.convert("HSV")).copy();arr[:,:,0]=(arr[:,:,0].astype(np.int16)+round(params["hue"]*255/360))%256;img=Image.fromarray(arr,"HSV").convert("RGB")
        elif kind=="video":
            arr=cache[i];n=min(len(arr)-1,int(local*p["fps"]+1e-6));img=Image.fromarray(np.asarray(arr[n]),"RGB")
        else:img=cache[i].copy()
        img=camera_transform(img.convert("RGBA"),camera_at(c.get("camera",[]),local))
        for e in c.get("effects",[]):img=apply_effect(img,e,local,f,c.get("seed",42))
        alpha=c.get("opacity",1.)
        if c.get("fade_in"):alpha*=min(1,local/c["fade_in"])
        if c.get("fade_out"):alpha*=min(1,(c["end"]-t)/c["fade_out"])
        img.putalpha(img.getchannel("A").point(lambda x:int(x*alpha)))
        result=Image.alpha_composite(result,img)
    return result.convert("RGB")

def render(p,root,out,crf=18,progress=True):
    out=Path(out).resolve();out.parent.mkdir(parents=True,exist_ok=True)
    if out.suffix.lower()!=".mp4":raise ValueError("Output must be .mp4")
    w,h,fps=p["width"],p["height"],p["fps"];n=math.ceil(p["duration"]*fps-1e-9);duration=n/fps
    analysis=audio.analyze(root/p["audio"],p.get("audio_offset",0),duration) if p.get("audio") else None
    started=time.monotonic()
    with tempfile.TemporaryDirectory(prefix="motion-") as temp:
        cache=prepare(p,root,temp); silent=Path(temp)/"video.mp4"
        cmd=["ffmpeg","-v","error","-nostdin","-f","rawvideo","-pix_fmt","rgb24","-s",f"{w}x{h}","-r",str(fps),"-i","pipe:0","-an","-c:v","libx264","-threads","3","-preset","fast","-crf",str(crf),"-pix_fmt","yuv420p","-movflags","+faststart","-y",str(silent)]
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for i in range(n):
                proc.stdin.write(frame(p,i/fps,analysis,cache).tobytes())
                if progress and (i%max(1,fps*2)==0 or i==n-1):print(f"{i+1}/{n} frames",flush=True)
            proc.stdin.close()
            if proc.wait()!=0:raise RuntimeError("FFmpeg video encoding failed")
        except BaseException:
            proc.kill();proc.wait();raise
        final=out.with_name(out.stem+".partial.mp4")
        if p.get("audio"):
            # Preserve supplied song; audio is only trimmed, padded if needed, and AAC encoded.
            subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(silent),"-ss",str(p.get("audio_offset",0)),"-i",str(root/p["audio"]),"-map","0:v:0","-map","1:a:0","-af","apad","-t",str(duration),"-c:v","copy","-c:a","aac","-b:a","192k","-movflags","+faststart","-y",str(final)],check=True)
        else:
            import shutil
            shutil.copy2(silent,final)
        os.replace(final,out)
    return {"output":str(out),"frames":n,"duration":duration,"elapsed_seconds":round(time.monotonic()-started,2),"bpm_estimate":analysis.get("bpm_estimate") if analysis else None,"decoded_audio_duration":analysis["duration"] if analysis else None,"audio_was_padded":bool(analysis and analysis["duration"]+1/22050<duration)}
