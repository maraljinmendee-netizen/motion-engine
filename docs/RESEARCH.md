# Technical research and dependency selection
Upstream license files and hosting documentation checked 2027-01-01 (client date). License summaries are technical guidance, not legal advice; verify the exact version/build before redistribution. This project invokes installed dependencies rather than bundling their binaries or source.

| repository / source | license as documented | decision |
|---|---|---|
| [FFmpeg](https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md) | Mainly LGPL-2.1-or-later; GPL-2-or-later optional parts alter the build | Required executable: decode, trim, scale, H.264/AAC MP4, probe, QC. Do not assume every binary has the same license; libx264 builds often enable GPL. |
| [NumPy](https://github.com/numpy/numpy/blob/main/doc/source/license.rst) | BSD-3-Clause, vendored components may differ | Required: FFT, audio features, field rendering, shader calculations. |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | MIT-CMU/PIL permissive terms | Required: compositing, image drawing, text, transforms and filters. |
| [Blender](https://github.com/blender/blender/blob/main/README.md) | GPL v3 for Blender as a whole, individual components differ | Optional real 3D: scenes, animation, camera, lighting. Adapter invokes installed Blender. |
| [librosa](https://github.com/librosa/librosa/blob/main/LICENSE.md) | ISC | Good mature audio features and beat tracking; optional future upgrade. Not installed or called in 0.2. FFT/onset baseline implemented directly to avoid dependency stack. |
| [ModernGL](https://github.com/moderngl/moderngl/blob/main/LICENSE) | MIT | Excellent GL shader candidate; GPU/context availability varies. Not required or integrated in 0.2. CPU raster shaders instead. |
| [Whisper](https://github.com/openai/whisper) | MIT code and weights | Optional supplied-audio speech transcription; local-checkpoint adapter included, no live transcription test. Singing accuracy/compute uncertain. |
| [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/LICENSE.txt) | Apache 2.0 | Useful for interchange with editors. Does not render; defer adapter. JSON is intentionally simpler and AI-editable. |

## Free compute and hosting
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions): standard hosted runners are free for public repositories and Pages. Larger runners cost money; private repositories have allowances and possible billing. Use CI for tests, not a promise of unlimited renders.
- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits): free for eligible public repos, recommended source size and published size limit 1 GB, soft 100 GB/month bandwidth and specified build quotas. Our compact static catalog of original studies is suited to a project gallery, not a commercial SaaS/store. Public publication exposes the code and included videos; keep client projects private.
- [Colab FAQ](https://research.google.com/colaboratory/faq.html): free notebook compute is dynamically limited and GPU availability isn't guaranteed. If allowed by the service, use an interactive notebook CPU runtime (install requirements, upload authorized audio and ZIP, invoke CLI). No multi-account quota circumvention, no paid runtime. Checkpoint files externally before runtime expiry.
- A tool-capable cloud Codex/ChatGPT session is an excellent orchestrator when available. No prompt can transfer account permissions or subscription features. This engine is deliberately independent of any proprietary API.
- A static local/offline gallery does not require a hosting service at all. No heavy rendering happens in the browser.

## Decision
Choose CPU-first Python + FFmpeg as the minimum viable production pipeline. Integrate actual installed Blender as optional 3D renderer, not a mandatory heavy install. Use a simple timeline JSON because it is portable, auditable and easy for AI to edit. This avoids requiring GPU, model weights, paid inference, video generation APIs, large package chains and external network calls. As quality requirements rise, use verified optional visual tools only when available and authorized.

## Compatibility and release activity, 1 January 2027

A release page is evidence of published work, not a guarantee of support. The engine pins the two Python libraries actually installed together in an isolated Linux CPython 3.12 environment. Production does not fetch models, run package installers or redistribute upstream binaries.

| Tool | Evidence and practical limits |
|---|---|
| FFmpeg / ffprobe | [Official branch releases](https://ffmpeg.org/download.html) include 9.1 in November 2026. Tested Debian 7.1.6 with libx264 and native AAC. Verify the local binary using ffmpeg -buildconf and -encoders. See [license guide](https://ffmpeg.org/legal.html). |
| NumPy / Pillow | [NumPy 2.3.5](https://pypi.org/project/numpy/2.3.5/) and [Pillow 13.0.0](https://pypi.org/project/pillow/13.0.0/) have published wheels. Both installed on x86-64 Linux here. Choose CPython 3.12 for parity. Different font builds may change text metrics. |
| Blender | [Release archive](https://www.blender.org/download/releases/) and [license](https://www.blender.org/about/license/). The exact 4.3.2 CPU build was exercised with a 12-frame Cycles animation. External binary with its own Python, no bpy wheel in the project environment. Render times depend strongly on samples and scene complexity. |
| librosa | [Package releases](https://pypi.org/project/librosa/) include December 2026. pip install librosa brings a broader scientific stack. Better candidate for complex tracking than a single constant beat grid. Verify dependencies in a separate environment before adopting. |
| ModernGL | [Package releases](https://pypi.org/project/moderngl/) include October 2026. pip install moderngl still requires a compatible GL context and driver, often EGL headlessly. CPU fallback is the current shader implementation. |
| OpenTimelineIO | [Package history](https://pypi.org/project/opentimelineio/) shows 0.18.1 from November 2025. Install opentimelineio and appropriate adapter plugins for interchange. Editorial cuts translate more easily than procedural shaders. No export adapter ships here. |
| Whisper | [Upstream releases](https://github.com/openai/whisper/releases) and [setup](https://github.com/openai/whisper#setup). Use a separate compatible environment with openai-whisper, PyTorch, FFmpeg and an authorized local checkpoint. Model size and singing accuracy limit use. SRT import works without Whisper. |
| ComfyUI | [GPL-3.0 source](https://github.com/Comfy-Org/ComfyUI/blob/master/LICENSE) and [release history](https://github.com/Comfy-Org/ComfyUI/releases) show an evolving workflow application. A separate compatible PyTorch environment, model weights and often substantial accelerator memory are needed. Models and custom nodes have separate terms. Import authorized rendered output through normal image/video tracks. No server integration, bundled weights or live generation test. |

The minimal pipeline uses direct FFmpeg subprocesses over streaming pipes, Pillow for typography, mattes and compositing, and NumPy for camera-space geometry, lighting and frequency analysis. This keeps the dependency surface small. It trades automatic rigging and semantic music understanding for inspectable JSON and predictable CPU execution. The static website needs no JavaScript framework or network service for prompt composition.

## Editing release 0.3 · 1 January 2027

The baseline had a streaming renderer, spectral analysis, a JSON timeline and subtitle cues. Its decoder advanced in one direction, text was rasterized once, and neighboring clips lacked a general transition stage. The new pass adds source time maps, clip-local effect curves, state for temporal filters, grouped layers, a transition compositor and per-frame text animation. A large in-memory video array would scale poorly for full songs. The reverse cache instead caps each active stream at 36 frames or approximately 48 MB of RGB data, with at least two frames. The decoder seeks on a cache miss. Multiple simultaneous clips still add their own buffers.

### Implementation references

- [FFmpeg filters](https://ffmpeg.org/ffmpeg-filters.html) and [xfade source](https://github.com/FFmpeg/FFmpeg/blob/master/libavfilter/vf_xfade.c) illustrate progress-based image mixing and spatial selection. Here transitions mix already composed layers on one output clock. A luma reveal needs a textured image to expose its moving boundary. A solid color changes everywhere at once.
- [OpenCV geometry](https://docs.opencv.org/4.x/da/d54/group__imgproc__transform.html) informed inverse sampling with reflected borders. See motion/filters.py for coordinate fields, masked sorts, channel offsets, exposure blends and feedback. Temporal state is per shot. The tracker in motion/composite.py follows one point and rejects high error, drift on the reverse pass or frame exit.
- [Adobe text animation](https://helpx.adobe.com/after-effects/desktop/animating-text/text-animation/animating-text.html), [Pillow font metrics](https://pillow.readthedocs.io/en/stable/reference/ImageFont.html) and [ASS timing semantics](https://aegisub.org/docs/latest/ass_tags/) informed separate word, glyph and line animation. We measure the rendered font, use local cue starts and keep timing in JSON. SRT remains the interchange layer. Individual glyph effects can change kerning.
- [Straight Outta Ulaanbaatar](https://www.jamesleeduffy.com/work/straight-outta-ulaanbaatar) and [Sairtai Ulaanbaatar](https://synth.mn/projects/sairtai-ulaanbaatar) provided local creative context. No source footage, music or branding was taken. Our choices pair winter street details with an intimate cassette motif. A glitch on a consonant or a kick works best against stable shots. The drill and trap studies use a hold or reverse before a hard landing. The print and Y2K studies use opposing materials such as rough ink and polished chrome. In the quiet section, spaced serif captions allow a longer reading interval.

### Additional license and runtime review

| Tool and upstream source | Terms checked | Use and tradeoff |
|---|---|---|
| [OpenCV](https://github.com/opencv/opencv) and [Python wheels](https://github.com/opencv/opencv-python) | Apache 2.0 upstream in this line, packaging and included third-party components have their own notices | Required headless wheel for image transforms, tracking and preview checking. The attempted 4.12.0.88 pin conflicted with NumPy 2.3.5 on Python 3.12. Version 4.13.0.92 installed and passed tests. The external FFmpeg executable handles final encoding. |
| [fontTools](https://github.com/fonttools/fonttools) | MIT | Required 4.61.1 for Unicode cmap checks. A visible fallback box is not proof of coverage. |
| [DejaVu](https://github.com/dejavu-fonts/dejavu-fonts/blob/master/LICENSE) | Bitstream Vera terms and public-domain DejaVu additions | Four unmodified font files shipped with [notices](../motion/fonts/NOTICE.txt). Check any added font before use. |
| [FreeType](https://freetype.org/license.html) and [HarfBuzz](https://github.com/harfbuzz/harfbuzz/blob/main/COPYING) | FreeType License or GPL alternative, HarfBuzz permissive MIT-style terms with component notices | Pillow uses FreeType. Complex shaping depends on the Pillow build and optional layout stack. No direct HarfBuzz requirement. |
| [libass](https://github.com/libass/libass/blob/master/COPYING) | ISC | Mature ASS rendering option. Requires compatible font discovery and an enabled renderer. Per-glyph plate distortion is easier within the current compositor. |
| [SciPy](https://github.com/scipy/scipy) | BSD-3-Clause with bundled library notices | FFT and interpolation are already covered. No added scientific runtime. |
| [MLT](https://github.com/mltframework/mlt) | LGPL 2.1 core, modules differ | Useful native timeline with plugins. More environment dependencies than the current CLI. |
| [VapourSynth](https://github.com/vapoursynth/vapoursynth) | LGPL 2.1 or later, plugins separate | Powerful frame serving. Native plugins and Python compatibility need their own deployment. |
| [GStreamer](https://gstreamer.freedesktop.org/documentation/frequently-asked-questions/licensing.html) | LGPL framework, check linked libraries and codecs | Better suited to continuous playback graphs. Avoid extra plugin discovery for offline renders. |
| [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and [WhisperX](https://github.com/m-bain/whisperX/blob/main/LICENSE) | MIT and BSD-2-Clause respectively, weights and alignment models separate | CTranslate2 and optional alignment models need additional resources. No verified Mongolian singing accuracy or compatible alignment model here. |
| [Remotion](https://www.remotion.dev/docs/license) | Custom terms by use and eligibility | No runtime dependency on browser rendering or organizational licensing conditions. |
| [ModernGL](https://github.com/moderngl/moderngl) and GLSL | MIT for the wrapper, driver stack separate | Headless GPU context and shader portability vary. These effects use CPU arrays. No GPU shader or driver assumption. |

The deployed path was verified by clean dependency resolution, a full render and regressions on the pinned versions. Project source and documentation were reviewed for the optional tools. Their latest release dates, future support and interoperability as one environment were not independently tested. Pin and retest each before adding it. Third-party binaries other than the fonts are installed by the operator. Development-only Chromium, Playwright, Node and code formatting packages are excluded from the distributed runtime.
