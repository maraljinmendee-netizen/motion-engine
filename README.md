# MOTION EDIT v0.4 — Type Lab

[Open the live typography lab](https://maraljinmendee-netizen.github.io/motion-engine/site/) · [Footage-first guide](docs/EDIT04.md) · [Master prompt](START_HERE.txt) · [Registry](site/typography/registry.json) · [Real footage provenance](examples/edit04/PROVENANCE.md)

25 new designs with bilingual renders; optional recurrent alpha video matting; existing editing features retained. This is a partial milestone toward the 100-design goal, not completion of that target. See the guide for limitations and execution.

## Prior releases

# MOTION EDIT 0.3

[Open the editing library](https://maraljinmendee-netizen.github.io/motion-engine/site/) · [Copy the master brief](START_HERE.txt) · [Install and edit](docs/EDIT.md) · [Download ZIP](https://github.com/maraljinmendee-netizen/motion-engine/archive/refs/heads/main.zip) · [Cloud notebook](https://colab.research.google.com/github/maraljinmendee-netizen/motion-engine/blob/main/MOTION.ipynb)

[![Night Shift — bilingual music video](examples/edit/source/still0.jpg)](https://maraljinmendee-netizen.github.io/motion-engine/site/edit/night-shift.mp4)

**Night Shift / Үүр цайтал** · 2 minutes · [Play film](https://maraljinmendee-netizen.github.io/motion-engine/site/edit/night-shift.mp4) · [Watch 48-second reel](https://maraljinmendee-netizen.github.io/motion-engine/site/edit/showcase.mp4) · [Edit timeline](examples/edit/night-shift.json) · [Media credits](examples/edit/PROVENANCE.md)

Choose a cut in the gallery, mix treatments and select **Build prompt → Copy prompt**. Give a cloud-capable agent the prompt and an authorized song. Supply performance clips, stills and timed lyrics for personal results. With only a song, the default proof uses the included fictional artist. A connected GitHub account is unnecessary for a public download. Keep your media in a private runtime.

This interim release includes 20 editing templates, 40 image effects, 28 bilingual type styles, 20 transitions, 25 grades and 15 velocity or camera treatments. All have playable examples. The CPU editor can layer them independently. Its JSON is the editable source of truth. The site assembles briefs and performs no uploads or rendering. An agent directs the cut. No hosted AI model, speech service or paid runtime is required by the renderer.

Start with [the 12-second edit](docs/EDIT.md), [20 template briefs](prompts/edit), [verification](docs/EDIT-QA.md) or [research and licenses](docs/RESEARCH.md).

## Optional procedural visuals

The [original twelve studies](https://maraljinmendee-netizen.github.io/motion-engine/site/visuals.html) and the earlier workflow remain available below.

[![A train crossing a bridge at sunset](site/previews/departure.jpg)](https://maraljinmendee-netizen.github.io/motion-engine/site/previews/departure.mp4)

**Departure** is an 18-second, 720p film with a stereo original score. Follow the traveler from the station through a shifting doorway and onto the open sea. [Timeline](examples/demo/departure.json) · [Score provenance](examples/demo/PROVENANCE.md) · [Web encode QC](examples/qa/departure.json) · [Portrait reproduction](https://maraljinmendee-netizen.github.io/motion-engine/site/previews/portrait.mp4)

## From a new account

1. Open the gallery, watch a study and choose the genre, mood, format, duration and output quality. Copy the production prompt. Each [plain text brief](prompts) also works offline.
2. Paste into a new cloud session with a shell. Attach your authorized track and optional artwork, footage and SRT. If Git access fails, attach the source ZIP. No access to an earlier session is needed.
3. Have the agent review the storyboard and first draft before rendering. Collect the MP4, analysis, project assets and QC from the cloud before disconnecting. Keep all song and client files private.
4. With no AI tools, use a free hosted Python runtime such as [Colab](https://colab.research.google.com/github/maraljinmendee-netizen/motion-engine/blob/main/MOTION.ipynb) and edit JSON yourself. Use only available free capacity. Availability, GPU access, persistent storage and completion of long jobs are never guaranteed.

## Reproduce in an isolated cloud shell

Use CPython 3.12 on Linux, FFmpeg with ffprobe, libx264 and AAC, and DejaVu Sans. The tested runtime is listed in [QA](docs/QA.md). On Debian with package installation permitted, use `apt-get install ffmpeg fonts-dejavu-core python3-venv`. Start at the repository root.

```sh
git clone https://github.com/maraljinmendee-netizen/motion-engine.git
cd motion-engine
sha256sum -c SHA256SUMS.txt
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m motion doctor
python -m unittest discover -s tests -v
python -m motion render examples/demo/departure.json -o work/departure.mp4 --crf 17
python -m motion qc work/departure.mp4 -o work/qc.json
```

To direct an independent edit, substitute your own input in the following example. Work inside a new private directory. Review the confidence, pulse, onsets, energy regions and shot cues. Adjust the generated JSON to follow a motif, build, climax and ending.

```sh
song=examples/demo/original-score.wav
python -m motion analyze "$song" -o work/analysis.json
python -m motion plan --audio "$song" --genre cinematic --mood dreamy --style night-platform --also afterlight-express --also tidal-archive --seed 73 -o work/edit.json
python -m motion validate work/edit.json
python -m motion render work/edit.json --draft -o work/draft.mp4
python -m motion render work/edit.json --crf 17 -o work/master.mp4
python -m motion qc work/master.mp4 -o work/report.json
python -m motion bundle work/edit.json -o work/private-project
```

## Project guide

- [Editing, time, effects, audio, text and 3D](docs/ENGINE.md)
- [Upstream tools, licenses and compute limits](docs/RESEARCH.md)
- [Tests, visual review and limitations](docs/QA.md)
- [Publishing and maintaining the site](docs/PUBLISH.md)
- [Agent instructions](AGENTS.md) and [twelve editable studies](examples/previews)

Use `python examples/render_previews.py` to regenerate the twelve silent clips and posters. `python examples/export_prompts.py` regenerates the style catalog and text prompts with Node. The static site runs from site/index.html. The archived v0.1 reel reflects the earlier renderers. For exact historical source see [v0.1 snapshot](https://github.com/maraljinmendee-netizen/motion-engine/tree/b7725399fbc35badfb2b2e2f3f369c19d43ef2ac). Reproducibility depends on assets, seeds, fonts and tool builds. Video bitstreams may vary between machines.

## Rights

No license has been selected for the original source or artwork. Publication does not grant a general redistribution license. Third-party components retain their own terms. Only attach material you have permission to process. The gallery does not upload files.
