See [MOTION EDIT 0.3](EDIT.md) for the editing CLI, animation curves, remapping, transitions and bilingual typography. The visual generator commands below remain available.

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
| qc VIDEO -o qc.json | full decode + metadata + all-frame black/static screening |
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
- Visual clips: kind defaults to `visual`; use one of the twelve style IDs. Seed generates repeatable patterns. Optional `params`: `speed` 0.1–4, `reactivity` 0–2, `hue` -180–180 degrees, and custom `title`/`subtitle` text (Broken Signal only, up to 40 characters; empty strings hide text). Scene time is phase + local seconds × speed. Plan 2–6 second shots. Objects can travel outside the frame during long shots.
- Video clips: `kind:"video"`, `source:"local.mp4"`, `source_start:0`, `start`, `end`, optional layer/fades/effects. FFmpeg trims and cover-crops to canvas. Short video sources hold the last decoded frame; plan explicitly to avoid unintentional freezes. Video sound is ignored unless explicitly added to audio_tracks.
- Image clips: `kind:"image"`, `source:"local.png"`, cover crop, preserves alpha for transparent PNG.
- Text: `kind:"text"`, `text`, `position:"top"|"center"|"bottom"`, optional CSS/Pillow color, size fraction of canvas height. Text auto-shrinks to fit width; manually break lines and inspect long captions. Unstyled text depends on system fonts. The typography field activates bundled fonts and Unicode checks.
- Layers: ascending order (higher layers on top); opacity 0–1; overlapping fade-in of a higher layer gives a crossfade. Nonoverlapping clips cut. Transparent margins can expose background; zoom enough to cover pan/rotation if desired.
- Camera keyframes are clip-local seconds, with smoothstep interpolation, zoom 0.25–5, pan_x/pan_y -1 to 1 (canvas fractions), rotation -360 to 360. Zoom/rotation are raster camera transforms; architectural and orbital presets also project 3D coordinates internally.
- Effects in order: grade, grain, vignette, bloom, chromatic, glitch (onset), scanlines, wave (bass). Each accepts amount 0–1. Built-in visual shader-like functions are Python/NumPy raster math, not GLSL. Custom visual presets can be registered in motion/presets.py and motion/visuals.py.
- Audio: the default master is trimmed at audio_offset and encoded to AAC. A shorter input is padded to video duration and should be reported. No vocals or music synthesis.
- QC checks decode, metadata, basic black/static samples. Artistic defects, beat alignment and caption correctness require actual human/AI review.

## Edit controls in 0.2

- `plan` takes repeatable `--also STYLE` entries, `--genre`, `--mood`, a seed and optionally `--srt captions.srt`. The planner groups detected beats by local energy and snaps cut times to frames. It uses timed fallback shots on silent or low-confidence inputs. Ambient, ballad and cinematic edits linger. Dance, electronic, hip-hop and rock cut sooner. Bright, dreamy, dark and intense adjust light. The generated cue and energy fields are editorial notes. Refine each shot by hand or with a directing agent.
- Analysis stores a min/max waveform envelope at about 20 Hz, absolute peak, three power bands, RMS, onsets and a constant-tempo estimate. Beat confidence is a correlation score. The three section states quiet, lift and peak are coarse two-second energy regions. They cannot reliably identify verses or tempo changes. Listen to confirm.
- Parameters in each visual clip also accept `light` 0–2, `phase` in seconds and `shader_limit` 64–4096 for the six original raster scenes. The latter defaults to 960 px on the long edge. Use 1920 for a full-resolution HD shader pass after a benchmark. The other six scenes draw at canvas resolution. Zero reactivity disables the music inputs. Each renderer chooses which audio features to use.
- On the arriving camera key choose `ease` from smooth, linear, in, out or hold. Track a moving object by placing clip-local pan keys opposite its movement. This is artist-directed tracking. Set project `samples` to 2–4 for temporal accumulation over part of a frame. Cost increases with samples. Draft mode caps the long edge at 640 and frame rate at 12 and uses one sample.
- Overlap a top layer with an underlying shot and add `"mask":"wipe","reveal":0.25` for a horizontal reveal, iris for an expanding aperture, or circle for a static cutout. Fade-in controls transparency independently. Keep the outgoing layer alive during the transition. See [Departure](../examples/demo/departure.json).
- Add project `audio_tracks` as a list of objects such as `{"source":"foley.wav","source_start":0.1,"start":1,"end":3,"gain":0.35,"fade_in":0.05,"fade_out":0.2}`. With extra tracks the mixer resamples to 48 kHz stereo with a peak limiter. Only the master drives the analysis. Always inspect output peaks and timing.
- `python -m motion transcribe song.wav --model trusted.pt -o work/cues.srt` uses separately installed openai-whisper and a trusted local checkpoint. It exports SRT and word estimates, with no automatic weight download. Singing accuracy varies. Check the text and timings, then use --srt with plan. Supplied SRT timestamps are relative to the original recording. Offset and duration trim the cues. Split long lines that exceed the safe area. This adapter is optional and unverified with live weights.
- `python -m motion bundle work/edit.json -o work/private-project` copies only referenced local assets, deduplicates by hash and rewrites paths. Use a fresh folder. Review paths first, especially when opening a project from someone else. Do not publish private bundles.
- QC decodes every video frame, compares consecutive 96×54 luminance maps, reports black and low-change counts, frame numbers for large changes, audio peak, RMS, full-scale sample count and stream time deltas. Artistic cuts and dark scenes can trigger flags. QC returns a report for review and fails on decode errors.

## Working with 3D and external assets

Run this optional CPU test from the repository root with Blender. The supplied scene contains a keyframed sculpture, moving camera, reflective floor and three area lights. Use trusted files only. Import the output as a video clip. For a character, animate the rig in a trusted Blender scene, render it with the same adapter and composite the plate. Night Platform demonstrates a procedural traveler and moving scarf. The core timeline does not auto-rig characters or infer poses.

```sh
mkdir -p work
blender --factory-startup -b -P examples/make_blender_scene.py -- "$PWD/work/orbit.blend"
python -m motion blender-render work/orbit.blend --percent 50 --fps 12 --end 12 -o work/orbit.mp4
```

External artwork, including authorized output from a separate generative workflow, can be imported as local PNGs or MP4s. No hosted tool or generation server is called. NumPy performs image shading on CPU. The renderer uses a streaming encoder and keeps a current frame for linear playback and a bounded reverse cache per remapped video. FFT scratch memory is batched. Decoded audio, features and image layers still consume memory. Check disk, CPU and RAM, benchmark a short sample and checkpoint by shot for long work. The CLI validates and reads local project files. Treat untrusted scripts, models, scene files and paths as unsafe until reviewed.
