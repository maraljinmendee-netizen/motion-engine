"""FFmpeg PCM decoding + deterministic spectral features. BPM is an estimate."""
from pathlib import Path
import json, subprocess
import numpy as np

SR = 22050
HOP = 256
NFFT = 1024

def decode(path, offset=0., duration=None):
    cmd = ["ffmpeg","-v","error","-nostdin","-ss",str(offset),"-i",str(path)]
    if duration is not None:
        cmd += ["-t",str(duration)]
    cmd += ["-vn","-ac","1","-ar",str(SR),"-f","f32le","pipe:1"]
    return np.frombuffer(subprocess.check_output(cmd), dtype="<f4").copy()

def analyze(path, offset=0., duration=None):
    y = decode(path, offset, duration)
    if not len(y): raise ValueError("No decoded audio")
    padded = np.pad(y, (NFFT//2,NFFT//2))
    frames = np.lib.stride_tricks.sliding_window_view(padded,NFFT)[::HOP]
    power = np.abs(np.fft.rfft(frames * np.hanning(NFFT)))**2
    rms = np.sqrt(np.mean(frames**2,axis=1))
    freqs = np.fft.rfftfreq(NFFT,1/SR)
    bands = []
    for lo,hi in [(20,180),(180,2000),(2000,10000)]:
        val = np.sqrt(np.mean(power[:,(freqs>=lo)&(freqs<hi)],axis=1))
        bands.append(val)
    def norm(a):
        ceiling = np.percentile(a,98)
        return np.clip(a / max(float(ceiling),float(np.max(a))*.1,1e-7),0,1)
    log = np.log1p(power)
    flux = np.maximum(0,np.diff(log,axis=0,prepend=log[:1])).mean(axis=1)
    onset = norm(flux)
    # Peak picking with separation; beats use repeated tempo and phase, not every onset.
    peaks = []
    for i in range(1,len(onset)-1):
        if onset[i] > .22 and onset[i] >= onset[i-1] and onset[i]>onset[i+1]:
            if not peaks or (i-peaks[-1])*HOP/SR>=.09: peaks.append(i)
            elif onset[i]>onset[peaks[-1]]: peaks[-1]=i
    bpm, confidence, beats = None,0.,[]
    if len(peaks)>=4:
        signal = np.zeros(len(onset))
        signal[peaks] = onset[peaks]
        minlag,maxlag = int(SR/HOP*60/190),int(SR/HOP*60/60)
        candidates=[]
        for lag in range(minlag,min(maxlag,len(signal)-1)+1):
            den=np.linalg.norm(signal[:-lag])*np.linalg.norm(signal[lag:])
            corr=float(np.dot(signal[:-lag],signal[lag:])/max(1e-8,den))
            # Soft preference for common tactus range, not a hard assumption.
            candidates.append((corr*(1-.06*abs(60*SR/HOP/lag-110)/100),lag,corr))
        if candidates:
            _,lag,confidence=max(candidates)
            if confidence>=.12:
                bpm=60*SR/HOP/lag
                phase=max(range(lag),key=lambda j:sum(signal[j::lag]))
                grid=np.arange(phase,len(signal),lag)
                beats=(grid*HOP/SR).round(4).tolist()
    times=(np.arange(len(rms))*HOP/SR)
    return {"duration":round(len(y)/SR,5),"offset":offset,"hop_seconds":HOP/SR,
            "bpm_estimate":round(bpm,2) if bpm else None,"confidence":round(confidence,3),
            "beats":beats,"onsets":(np.array(peaks)*HOP/SR).round(4).tolist(),
            "features":{"rms":norm(rms).round(4).tolist(),"bass":norm(bands[0]).round(4).tolist(),
            "mid":norm(bands[1]).round(4).tolist(),"high":norm(bands[2]).round(4).tolist(),
            "onset":onset.round(4).tolist()}}

def at(analysis,t):
    if not analysis: return dict(rms=0,bass=0,mid=0,high=0,onset=0,beat=0)
    pos=max(0,t/analysis["hop_seconds"])
    result={}
    for k,v in analysis["features"].items():
        i=min(int(pos),len(v)-1); j=min(i+1,len(v)-1)
        result[k]=float(v[i]+(v[j]-v[i])*min(1,pos-i))
    previous=[b for b in analysis["beats"] if b<=t]
    result["beat"]=float(np.exp(-12*(t-previous[-1]))) if previous else 0.
    return result

def write_analysis(path, out, offset=0.,duration=None):
    a=analyze(path,offset,duration)
    Path(out).write_text(json.dumps(a,indent=2))
    return a
