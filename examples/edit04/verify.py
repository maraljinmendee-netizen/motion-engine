import subprocess, json, hashlib
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
root=Path(__file__).resolve().parents[2]
def check(path):
    probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-count_frames','-of','json',str(path)]))
    stream=next(s for s in probe['streams'] if s['codec_type']=='video')
    assert stream['codec_name']=='h264' and stream['pix_fmt']=='yuv420p',path
    assert int(stream['nb_read_frames'])==144,path
    assert abs(float(stream['duration'])-6)<.045,path
    sound=[s for s in probe['streams'] if s['codec_type']=='audio']
    assert bool(sound)==path.stem.endswith('-demo'),path
    if sound:assert abs(float(sound[0]['duration'])-6)<.06,path
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','2','-i',str(path),'-f','null','-'],check=True,stdout=subprocess.DEVNULL)
    return dict(file=path.relative_to(root).as_posix(),frames=144,duration=float(stream['duration']),width=stream['width'],height=stream['height'],audio=bool(sound),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),decode='pass')
if __name__=='__main__':
    media=sorted((root/'site/typography').glob('*.mp4'))
    assert len(media)==60
    with ThreadPoolExecutor(max_workers=3) as ex: results=list(ex.map(check,media))
    (root/'examples/qa/type04-media.json').write_text(json.dumps(results,indent=2)+'\n')
    print(f'{len(media)} MP4s full-decoded: {sum(r["frames"] for r in results)} frames')
