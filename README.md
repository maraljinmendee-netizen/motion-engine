# MOTION Engine 0.1
MOTION is a portable, CPU-first, AI-controlled music-video production toolkit. It includes a custom Python timeline/compositor/render pipeline, six original procedural motion studies, a static gallery/prompt builder, reproducible example projects, and a test suite. It is not a full nonlinear editor GUI or a character-animation model.

## Start from a fresh AI
1. Extract this repository/ZIP into an available **cloud** execution environment. Read `AGENTS.md` and `docs/ENGINE.md`.
2. Open `site/index.html` and choose one of the studies. Its six actual silent MP4s are included. Copy the generated prompt, or use `START_HERE.txt`.
3. Paste the prompt into your tool-capable ChatGPT/Codex session. Attach this source ZIP (or GitHub URL), and attach the actual authorized song.
4. Ask the AI to execute analysis, timeline creation, rendering and inspection. A prompt cannot grant tools, filesystem access, free compute, or a paid model.

## Cloud installation
Tested on Linux Python 3.12.16, FFmpeg/ffprobe 7.1.6, NumPy 2.3.5 and Pillow 13.0.0. Blender 4.3.2 is optional. Install dependencies only in an authorized cloud environment.
```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
# Install system ffmpeg + ffprobe through your environment's package manager if absent.
python -m motion doctor
python -m unittest discover -s tests -v
```
If already installed, do not reinstall. An optional system DejaVu Sans font improves text consistency. No downloads or API requests occur during the core render.

## First video
```bash
mkdir -p work
python -m motion analyze /path/to/song.wav -o work/analysis.json
python -m motion plan --audio /path/to/song.wav --style liquid-chrome --seconds 30 --width 1280 --height 720 --fps 24 -o work/project.json
# Review and edit the timeline JSON before rendering.
python -m motion validate work/project.json
python -m motion render work/project.json -o work/music-video.mp4
python -m motion qc work/music-video.mp4 -o work/qc.json
```
Omit `--seconds` to use the decoded song duration; no music is generated or fetched by this engine. For a silent test, omit `--audio` and specify `--seconds`. The plan command creates a starting timeline, not a complete creative concept. Beat/tempo are estimates, not guaranteed song structure. Supply authorized lyric text manually and set timed text clips to verified timestamps. Graphics are fully original; no external visual assets are fetched.

## Gallery
Open `site/index.html`; all files work together as a static site (no backend, analytics, login, or uploads). For serving it in your cloud session:
```bash
python -m http.server 8000 --directory site
```
The site has a downloadable/copyable prompt and an optional verified GitHub URL field. Source and rendered previews ship in this ZIP. It is ready to host, not necessarily publicly deployed. See `docs/PUBLISH.md` for the user's repository and Pages steps.

## Reproduce previews and optional Blender scene
```bash
python -m motion render examples/previews/liquid-chrome.json -o work/liquid-chrome.mp4
python -m motion qc work/liquid-chrome.mp4
blender -b --factory-startup --python examples/make_blender_scene.py -- "$PWD/work/sculpture.blend"
python -m motion blender-render work/sculpture.blend --start 1 --end 12 --fps 12 --percent 50 -o work/sculpture.mp4
```
Render individual styles or use `python examples/render_previews.py`. Subject motion is procedural, 2D/2.5D; the Blender adapter can ingest an AI-authored or user-supplied 3D scene. The baseline six styles do NOT require Blender or GPU.

## What is included
- `motion/`: original engine code; JSON timeline, camera, layers, media import, fades, effects, CPU shaders, FFmpeg encoder and optional Blender scene adapter.
- `examples/previews/`: six exact timelines matching the included motion studies.
- `site/`: separate static visual gallery and prompt builder.
- `tests/`: deterministic renderer, timeline, audio and end-to-end regression tests.
- `docs/`: commands/schema, upstream links and license review, publishing and QA notes.
- `START_HERE.txt`: portable default prompt.
- `docs/workflows/ci.yml`: public standard CI candidate; no paid compute requested.

## Current limitations
This is a working v0.1, not a mature professional-grade editor. It does not perform automatic semantic scene generation, speech/lyrics transcription, lip-sync, rigged acting, AI image/video generation, GPU shaders or perfect beat/phrase detection. It cannot make unavailable free compute appear. The CPU renderer draws a medium-resolution procedural image and upscales it; 1080p export does not make the source equivalent to native 1080p photoreal footage. Some effects are artistic raster transforms, not physically accurate simulations. Long videos take time and imported video frames require temporary disk space. Plan to split long projects into sequences or use short source trims. No account-specific dependencies or secrets are stored.
