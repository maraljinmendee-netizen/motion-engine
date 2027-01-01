# Technical research and dependency selection
Upstream license files and hosting documentation checked 2026-12-31 (client date). License summaries are technical guidance, not legal advice; verify the exact version/build before redistribution. This project invokes installed dependencies rather than bundling their binaries or source.

| repository / source | license as documented | decision |
|---|---|---|
| [FFmpeg](https://github.com/FFmpeg/FFmpeg/blob/master/LICENSE.md) | Mainly LGPL-2.1-or-later; GPL-2-or-later optional parts alter the build | Required executable: decode, trim, scale, H.264/AAC MP4, probe, QC. Do not assume every binary has the same license; libx264 builds often enable GPL. |
| [NumPy](https://github.com/numpy/numpy/blob/main/doc/source/license.rst) | BSD-3-Clause, vendored components may differ | Required: FFT, audio features, field rendering, shader calculations. |
| [Pillow](https://github.com/python-pillow/Pillow/blob/main/LICENSE) | MIT-CMU/PIL permissive terms | Required: compositing, image drawing, text, transforms and filters. |
| [Blender](https://github.com/blender/blender/blob/main/README.md) | GPL v3 for Blender as a whole, individual components differ | Optional real 3D: scenes, animation, camera, lighting. Adapter invokes installed Blender. |
| [librosa](https://github.com/librosa/librosa/blob/main/LICENSE.md) | ISC | Good mature audio features and beat tracking; optional future upgrade. Not installed or called in 0.1. FFT/onset baseline implemented directly to avoid dependency stack. |
| [ModernGL](https://github.com/moderngl/moderngl/blob/main/LICENSE) | MIT | Excellent GL shader candidate; GPU/context availability varies. Not required or integrated in 0.1. CPU raster shaders instead. |
| [Whisper](https://github.com/openai/whisper) | MIT code and weights | Optional supplied-audio speech transcription; not installed or called. Singing accuracy/compute uncertain. |
| [OpenTimelineIO](https://github.com/AcademySoftwareFoundation/OpenTimelineIO/blob/main/LICENSE.txt) | Apache 2.0 | Useful for interchange with editors. Does not render; defer adapter. JSON is intentionally simpler and AI-editable. |

## Free compute and hosting
- [GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions): standard hosted runners are free for public repositories and Pages. Larger runners cost money; private repositories have allowances and possible billing. Use CI for tests, not a promise of unlimited renders.
- [GitHub Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits): free for eligible public repos, recommended source size and published size limit 1 GB, soft 100 GB/month bandwidth and specified build quotas. Our compact static catalog of original studies is suited to a project gallery, not a commercial SaaS/store. Public publication exposes the code and included videos; owner must choose.
- [Colab FAQ](https://research.google.com/colaboratory/faq.html): free notebook compute is dynamically limited and GPU availability isn't guaranteed. If allowed by the service, use an interactive notebook CPU runtime (install requirements, upload authorized audio and ZIP, invoke CLI). No multi-account quota circumvention, no paid runtime. Checkpoint files externally before runtime expiry.
- A tool-capable cloud Codex/ChatGPT session is an excellent orchestrator when available. No prompt can transfer account permissions or subscription features. This engine is deliberately independent of any proprietary API.
- A static local/offline gallery does not require a hosting service at all. No heavy rendering happens in the browser.

## Decision
Choose CPU-first Python + FFmpeg as the minimum viable production pipeline. Integrate actual installed Blender as optional 3D renderer, not a mandatory heavy install. Use a simple timeline JSON because it is portable, auditable and easy for AI to edit. This avoids requiring GPU, model weights, paid inference, video generation APIs, large package chains and external network calls. As quality requirements rise, use verified optional visual tools only when available and authorized.
