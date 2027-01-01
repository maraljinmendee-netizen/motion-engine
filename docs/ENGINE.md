# Engine contract
`python -m motion <command> --help` lists the command options. JSON files are the AI control interface, not a GUI. All times are seconds (end-exclusive), dimensions even pixels, fps integers 1–60. Project duration is rounded up to an encoded frame boundary. Audio paths resolve relative to the project JSON; absolute paths also work. The tool only accepts local files. Validate before rendering.
## Commands
| command | result |
|---|---|
| doctor | installed required/optional tools |
| styles | style metadata |
| analyze AUDIO -o analysis.json [--offset N] [--seconds N] | duration, estimated BPM/confidence, onsets, beat grid, normalized RMS and frequency-band features |
| plan --audio AUDIO --style STYLE --width W --height H --fps F [--seconds N] -o project.json | editable starting timeline |
| plan --style STYLE --seconds N -o project.json | silent visual timeline |
| validate PROJECT | schema/path checks |
| render PROJECT -o final.mp4 [--crf 18] | H.264 MP4; optional AAC source audio |
| qc VIDEO -o qc.json | full decode + metadata + 2fps black/static sampling |
| blender-render SCENE.blend --start 1 --end 24 --fps 24 --percent 50 -o clip.mp4 | optional Blender animation to MP4 for media import |

## JSON example
```json
{
  "width": 1280, "height": 720, "fps": 24, "duration": 6,
  "audio": "../authorized-song.wav", "audio_offset": 0,
  "background": "#08090e",
  "clips": [
    {"start":0,"end":3.3,"style":"liquid-chrome","seed":42,
     "camera":[{"time":0,"zoom":1.04},{"time":3.3,"zoom":1.15,"pan_x":0.02}],
     "effects":[{"type":"vignette","amount":0.2}]},
    {"start":3,"end":6,"style":"gravity-field","layer":1,"fade_in":0.3,
     "camera":[{"time":0,"zoom":1.25},{"time":3,"zoom":1.04}]},
    {"kind":"text","text":"Authorized lyric","position":"bottom","size":0.05,
     "start":3.7,"end":5.4,"layer":2,"fade_in":0.15,"fade_out":0.15}
  ]
}
```
- Visual clips: kind defaults to `visual`; use one of the six style IDs. Seed generates repeatable patterns. Optional `params`: `speed` 0.1–4, `reactivity` 0–2, `hue` -180–180 degrees, and custom `title`/`subtitle` text (Broken Signal only, up to 40 characters; empty strings hide text). Local scene clocks loop at 8 seconds; prefer multiple intentional shots for long videos.
- Video clips: `kind:"video"`, `source:"local.mp4"`, `source_start:0`, `start`, `end`, optional layer/fades/effects. FFmpeg trims and cover-crops to canvas. Short video sources hold the last decoded frame; plan explicitly to avoid unintentional freezes. Original clip audio is not mixed; the provided song is the only output audio.
- Image clips: `kind:"image"`, `source:"local.png"`, cover crop, preserves alpha for transparent PNG.
- Text: `kind:"text"`, `text`, `position:"top"|"center"|"bottom"`, optional CSS/Pillow color, size fraction of canvas height. Text auto-shrinks to fit width; manually break lines and inspect long captions. Non-Latin fonts depend on the execution environment.
- Layers: ascending order (higher layers on top); opacity 0–1; overlapping fade-in of a higher layer gives a crossfade. Nonoverlapping clips cut. Transparent margins can expose background; zoom enough to cover pan/rotation if desired.
- Camera keyframes are clip-local seconds, with smoothstep interpolation, zoom 0.25–5, pan_x/pan_y -1 to 1 (canvas fractions), rotation -360 to 360. Zoom/rotation are raster camera transforms; architectural and orbital presets also project 3D coordinates internally.
- Effects in order: grade, grain, vignette, bloom, chromatic, glitch (onset), scanlines, wave (bass). Each accepts amount 0–1. Built-in visual shader-like functions are Python/NumPy raster math, not GLSL. Custom visual presets can be registered in motion/presets.py and motion/visuals.py.
- Audio: original user audio is trimmed at audio_offset, not remixed; shorter input is padded to video duration and should be reported. No vocals or music synthesis.
- QC checks decode, metadata, basic black/static samples. Artistic defects, beat alignment and caption correctness require actual human/AI review.

## Resource strategy
Preview at 640×360/12 or 24 fps, then 1280×720. Test higher canvas settings only after confirming resources. CPU shader internal source max dimension is 640. Imported video clips are decoded to temporary raw files (W×H×3 bytes/frame), so trim clips and keep disk headroom. Rendering uses ffmpeg pipe and atomically replaces output. Re-render from timeline if interrupted; checkpoint shot-level exports yourself. For long audio use sections/offsets: FFT arrays grow with duration and RAM.

## Optional expansion
Blender adapter can turn external/AI-authored scenes into footage. It disables embedded file auto-execution but still use only trusted .blend inputs. The provided scene builder is an original sample. ModernGL, librosa, Whisper and OTIO were evaluated but not included in mandatory stack; don't claim the engine invokes them. Full animation rigs, lyrics alignment, scene graph editing and GPU shaders are future development, not implemented here.
