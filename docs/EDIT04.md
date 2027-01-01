# MOTION EDIT v0.4 · footage-first typography

The new [Type Lab](https://maraljinmendee-netizen.github.io/motion-engine/site/) is a library, not a browser editor. It contains 25 new designed presets (50 actual six-second MN/EN videos), five featured edits with the existing original instrumental, and five paired segmentation comparisons. Earlier engine features and the [classic library](../site/classic.html) remain available. The goal of 100 new designs is **not complete**: do not treat legacy captions or unbuilt variants as new designs.

## Installation and a reproducible proof

In a zero-cost, tool-capable Linux cloud shell (Python 3.12, FFmpeg/ffprobe, libx264, AAC):
```sh
git clone https://github.com/maraljinmendee-netizen/motion-engine.git
cd motion-engine
sha256sum -c SHA256SUMS.txt
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
# Required for reproducing the stock examples from the public repo, not for own footage:
pip install onnxruntime==1.32.0
bash examples/edit04/recover_inputs.sh
python -m motion doctor
python -m unittest discover -s tests -v
python -m motion typography-registry
mkdir -p work
python -m motion render examples/edit04/wall-monument-demo.json -o work/spatial.mp4 --crf 20
python -m motion qc work/spatial.mp4 -o work/spatial-qc.json
```
All preview timeline JSON files under examples/edit04 are editable. `python examples/edit04/build.py --id wall-monument` re-renders both languages; `--demo` rebuilds the featured previews. Public GitHub deliberately excludes raw stock source clips and extracted matte videos. Retrieve source footage from the original provider and generate the masks using the recovery script above. The private backup already contains these inputs. No generator or paid API is necessary. The original code is not given a new license.

## Work on uploaded footage

Create a private workspace, put the authorized audio, footage and timed SRT there. Copy the gallery brief; execute its commands. Use the `footage_only: true` recipe field to require provided footage, and `typography_auto: true` with a list of new IDs. The director scores eligible styles by word count, local audio RMS, emotional mood, supplied subject rectangles, and recent appearance. It does not understand the semantics of every Mongolian line, infer scene geometry, or detect a chorus by language. The operator must review the cut and every supplied word; untimed `--lyrics` is **estimated**, not verified. No text without input. For custom per-word timing, edit each text clip's local `word_times` array; one increasing time per whitespace-separated word, in seconds. Proper spelling and punctuation are retained, Unicode NFC is used for drawing. Four bundled DejaVu faces cover Ө ө Ү ү Ё ё and Latin. The brush designs use serif letters and hand-drawn graphic strokes, not a true handwritten Mongolian font.

Registry JSON: [site/typography/registry.json](../site/typography/registry.json). Each ID specifies family, layout, material, motion, intended genres, reference shot, editable parameters, and limits. A text clip may specify `anchor: [0.72,0.42]` (normalized center), `plate_width`, `plate_height`, `rotation` (degrees), `perspective` (-.65 to .65), `depth` (extrusion size at 540p), `keyword_index`, `color`, `accent`, `font`, `entrance`, `opacity`, and `track_keys: [[0,0,0],[1,.02,-.01]]` (local time plus normalized relative offsets). Tracking may be derived from `python -m motion track`; convert absolute tracked x/y to offsets relative to first key, review forward/backward tracking loss. Homography is a 2.5D perspective approximation, not automatic camera solve or true 3D lettering. The compositor uses direction-dependent sampled blur for fast entries and premultiplied warping, preserve original video pixels where foreground alpha is 1.

Supply manually reviewed subject rectangles in recipe `subject_boxes: [{"start":0,"end":3,"bbox":[.32,.20,.65,.97]}]` to influence style scoring. The director does not automatically extract these from user video; examine source previews and optional matte JSON. Use a shorter phrase if word layout becomes dense. Prefer an anchor away from faces; never rely on a particular preset's stock footage layout.

## Matting (optional, CPU compatible)

Use the independently tested RVM FP32 MobileNetV3 ONNX model downloaded from [upstream releases](https://github.com/PeterL1n/RobustVideoMatting/releases/tag/v1.0.0) into your private runtime. Review the upstream [GPL-3.0 license and weight terms](https://github.com/PeterL1n/RobustVideoMatting); the repo does not redistribute model code or weights. ONNX Runtime 1.32.0 tested.
```sh
pip install onnxruntime==1.32.0
curl -fL --retry 2 https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx -o work/rvm.onnx
python scripts/matte.py work/clip.mp4 work/alpha.mkv --width 960 --height 540 --fps 24 --seconds 6 --rvm-onnx work/rvm.onnx --stabilize 0
```
This creates lossless grayscale FFV1 and a per-frame area/softness/bbox JSON report. Use the source duration, same output aspect/crop and fps as the edit, and create masks on the **original untrimmed source** or trim the source and mask together. For portrait or square choose target dimensions and generate masks for the actual crop. Review frame-by-frame. No green screen needed. RVM retains temporal state across frames; use independent state on different shots. The RGB prediction is intentionally not used: original footage RGB is preserved.

Fallback: separate environment to avoid NumPy 1 vs 2 conflicts:
```sh
python -m venv .matte
.matte/bin/pip install -r requirements-matte.txt
.matte/bin/python scripts/matte.py work/clip.mp4 work/alpha-fast.mkv --width 960 --height 540 --fps 24 --seconds 6
```
MediaPipe's segmentation is refined with an edge-guided filter and optical flow weighted temporal stabilization. It is not an accurate fine-hair matting model. RVM looked cleaner on room, green and stairs examples; chair/rail leaks and dark shadows are still present. The five actual comparison MP4s show the original, MediaPipe composite and RVM composite against the same solid background. See [provenance](../examples/edit04/PROVENANCE.md). No ground-truth alpha, so no claimed IoU or percentage accuracy.

**Behind the person**: copy the original video layer above the typography, set `matte_source` to the aligned FFV1, and keep the exact source trim/time map/camera/effects/crop matching the lower layer. A typical layer order is background video 0, type 20, masked duplicate video 40. Use `matte_sources` recipe mapping of absolute original source paths to absolute alpha paths for eligible single-shot occlusion, but manually resolve overlaps/crossfades (automatic layer insertion skips overlapping shots). For subject-only grade, use the matte layer directly; if camera/velocity effects transform alpha, check alignment. For background replacement, put a still or new video layer below the masked original; turn off the unmasked original. For transparency export, pre-crop both streams identically then:
```sh
ffmpeg -i work/clip.mp4 -i work/alpha.mkv -filter_complex "[0:v]fps=24,scale=960:540:force_original_aspect_ratio=increase,crop=960:540[v];[1:v]format=gray[m];[v][m]alphamerge" -an -shortest -c:v qtrle work/cutout.mov
```
Keep export private. MOV alpha is not H.264. Inspect actual pixels; neither model promises clean edges under arbitrary conditions.

## Research and dependency choices
- FFmpeg (LGPL/GPL build dependent); Pillow (HPND), NumPy (BSD), OpenCV (Apache-2.0), fontTools (MIT), bundled DejaVu notice in motion/fonts. Existing effects/time-map, transition, tracking, grading and compositing operators retained.
- [RVM](https://github.com/PeterL1n/RobustVideoMatting): GPL-3.0 upstream, recurrent temporal alpha; CPU ONNX tested, not a renderer dependency. Upstream 2022-era weights; no promise of current active maintenance.
- [MediaPipe](https://github.com/google-ai-edge/mediapipe): Apache-2.0 upstream, legacy 0.10.21 package with included model; legacy API has version constraints. [ONNX Runtime](https://github.com/microsoft/onnxruntime) MIT.
- [BiRefNet](https://github.com/ZhengPeng7/BiRefNet): MIT code; per-image high-resolution disentanglement; temporal consistency and weight licenses must be verified. Not installed/tested here. [SAM 2](https://github.com/facebookresearch/sam2): Apache-2.0 code/models per upstream; promptable video object masks, not automatically fractional hair alpha; GPU/runtime heavier. Not installed/tested. External models can export aligned grayscale matte clips.
- Blender remains optional for true 3D assets. No new GPU assumption. Local cloud proof uses CPU. Free cloud limits can prevent full-length render; chunk the timeline with handles and mux the original soundtrack once, do not promise free compute.
- User supplied YouTube tutorial was inaccessible via web retrieval; Higgsfield video analysis was rejected by trial. No claim to have watched it. One authorized 1.5-credit quoted Higgsfield image-generation experiment completed (Seedream 5.5, job 15b3319a4dec). It was an original visual-reference board, not real footage: its tunnel wall perspective and contrasting metallic letters were useful as art direction. Generated text was not trusted; no generated image was used in the actual feature footage or new previews. No purchase or mandatory Higgsfield dependence.

See [legacy edit guide](EDIT.md) for the effects, tracking, grading, timing and timeline interfaces. Keep source, user media, words, masks, analysis and QC together in a private bundle. Do not publish client footage or music.
