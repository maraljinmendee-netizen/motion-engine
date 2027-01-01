# MOTION 0.2 verification

Release review on 1 January 2027 in a cloud workspace. The four v0.1 artifacts were recovered. All seven baseline tests passed before changes. All six old films decoded to 144 frames each and the archived reel decoded to 432. A frame sequence review identified limited shot variation and abrupt clock resets. Source review found whole-song spectral matrices, raw video temp files scaling with clip length and missing output-directory creation for analysis. Version 0.2 batches the FFT, streams active video inputs, creates the analysis directory, removes the clock wrap and varies phrasing by energy and direction.

## Measured results

- Debian 13 x86-64, Python 3.12.16, FFmpeg 7.1.6, NumPy 2.3.5, Pillow 13.0.0. Clean venv, requirements installed with pip. No new physical VM or separate user account.
- [13 test cases](../examples/qa/unit-tests.txt). Coverage includes impulse tempo, silence, optional layers, curves, square and portrait stills, deterministic motion, masks, audio mixing, SRT timing, text bounds and moving a project with its media.
- [Per-file reports](../examples/qa). All twelve silent previews were rendered at 960×540, 24 fps for six seconds. Every frame was decoded. Zero black frames under the mean-luma threshold of 3 and zero adjacent changes below 0.15 in downscaled grayscale. These thresholds identify suspicious frames and do not certify artistic quality.
- Departure was rendered at 1280×720, 432 frames, 24 fps, H.264 yuv420p and 48 kHz stereo AAC. The source was the provided original 18-second demonstration track. BPM estimate 120.19, correlation score 0.845. Five shot starts were within 20.8 ms of the estimated grid. The decoded mono source and export have 0.99839 zero-lag waveform correlation at 22,050 Hz over the song duration. Audio and video stream deltas are 0 ms at start and duration. Decoded peak 0.64847 with zero full-scale samples. This is a measured signal check, without a human listening pass.
- Production master CRF 17. The website copy transcodes the master using `ffmpeg -i master.mp4 -c:v libx264 -crf 23 -preset medium -threads 4 -c:a copy -movflags +faststart departure.mp4`. Both encodes passed decode checks. Cuts at frames 72 and 215 explain the two large changes. The other transitions use a wipe, iris and dissolve. The archival reel was inspected separately.
- Blender 4.3.2 rendered a 320×180, 12-frame CPU sample matching the archived MP4. Actual settings and commands are in [ENGINE](ENGINE.md).

## Visual review of decoded sequences

| Study | Motion, framing and review note |
|---|---|
| Afterlight Express | The headlight advances across layered ridges. Hold the trestle silhouette against the sunset. |
| Night Platform | Rain, reflection and a windblown scarf animate the still traveler. The umbrella remains readable. |
| Prism Engine | Changing shaded faces and a projected tunnel frame the gem. Thin lines need bitrate. |
| Tidal Archive | The sail moves through engraved waves. The sun remains a strong background anchor. |
| Velvet Bloom | Filament petals expand and recede. The bright center is intentional, with a high bitrate cost. |
| Umbra Gate | Door panels and stair edges frame the eclipse. This is the most restrained movement. |
| Liquid Chrome | The aperture deforms and highlights travel across the rim. |
| Concrete Dreams | Pylons pass at different speeds and the small walking figure establishes scale. |
| Broken Signal | The eye shifts over print textures. The second crop was reduced to protect the labels. |
| Thermal Ghost | The moving contours keep a legible spectral silhouette. The body is deliberately abstract. |
| Paper Universe | The folded boat now pitches and scales with the image. Foreground layers separate clearly. |
| Gravity Field | Projected rings precess and particles scale with depth. The core remains clear. |

Review used sampled frame sequences plus all-frame automated change metrics. Long music videos, premium GPU hardware, every font, automatic singing transcription, third-party generative services and independent accounts have not been tested. A 1080p canvas does not guarantee native detail in all layers. Inspect each requested aspect ratio and timing before delivery.
