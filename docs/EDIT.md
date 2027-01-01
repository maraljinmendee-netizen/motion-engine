# MOTION EDIT 0.3 · operator guide

Use a private, zero-cost Linux cloud shell with CPython 3.12, FFmpeg and ffprobe. No GitHub authorization is needed to read the public source. Check free-runtime limits before a long export. A prompt cannot grant a chat file access, a shell or rendering time.

## First cut

Open the [editing library](https://maraljinmendee-netizen.github.io/motion-engine/site/). Watch examples. Use + to choose one template and any number of effects, type styles, transitions, grades and motion treatments. In **Build prompt**, select language, length, intensity and output format. Your selections override each category of the base template. Copy the prompt into a tool-capable cloud session with your song and optional footage. To work manually, use the JSON block from that prompt as work/recipe.json.

From the downloaded repository root, try this complete 12-second proof with the supplied assets and timed title cards.

~~~sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m motion doctor
mkdir -p work
python -m motion catalog > work/catalog.json
cp examples/edit/recipe.json work/recipe.json
song=examples/edit/source/nightshift.m4a
python -m motion analyze "$song" -o work/analysis.json
python -m motion edit --audio "$song" --recipe work/recipe.json --srt examples/edit/night-shift.srt -o work/edit.json
python -m motion validate work/edit.json
python -m motion render work/edit.json --draft -o work/check.mp4
python -m motion render work/edit.json --crf 17 -o work/video.mp4
python -m motion qc work/video.mp4 -o work/qc.json
python -m motion export-srt work/edit.json -o work/captions.srt
python -m motion bundle work/edit.json -o work/portable
~~~

Use a new output folder for each bundle. Inspect the draft before committing to the full render. Output bundles include referenced media, including audio. Store them privately. Keep the source revision with the bundle. Use only trusted project files and assets.

## Own song and footage

Set duration to 0 for the whole song. Use seconds for duration and offset. Add repeated --media arguments in story order. A clip can be a local MP4, JPEG, PNG or WebP. Use a trusted constant-frame-rate transcode for reliable frame boundaries. A single video can be reused at different source trims. The automatic crop fills the frame. Review faces, vertical crops and source endings. Leave out --media for a proof with the included artist and tunnel. With no lyrics, omit --srt and --lyrics. No words will be invented.

~~~sh
python -m motion edit --audio work/song.wav --media work/verse.mp4 --media work/portrait.jpg --recipe work/recipe.json --lyrics work/lines.txt -o work/rough.json
python -m motion track work/verse.mp4 --x .42 --y .32 --seconds 3 -o work/points.json
~~~

The analyzer estimates pulse, onsets, RMS, low/mid/high bands and coarse energy sections. It does not identify a chorus by meaning. The initial cut adjusts shot lengths to local energy and the template pace in beats, snaps to nearby transients and favors nearby section edges. An explicit bpm overrides automatic snapping. Optional beats holds ordered interior beat numbers from zero for a custom grid. Shot starts are rounded to frames. A final fractional frame can introduce less than one frame of tail padding.

The director is a deterministic starting edit. It cycles selected effects across shots. Template choice, shot order and the measured audio drive this pass. Genre, mood, language, lyric meaning and free text are instructions for the directing agent. They require editorial decisions. Check that every requested treatment is actually used, especially on short cuts. Combine several on a single clip by editing effects. Keep a repeated motif, reserve high-intensity effects for selected events and review rapid brightness changes. Intensity scales effect and motion amounts. Grade mix and transition lengths remain independent. Camera repositioning uses a raster transform. Motion tracking returns normalized source positions with a forward/backward consistency check. It can lose a point and does not automatically attach or rotoscope an object.

## Timeline contract

See [the film](../examples/edit/night-shift.json) and [core controls](ENGINE.md). Top-level width and height are even pixels. Clips are visible from start inclusive to end exclusive. For the frame at index N use N/fps. Equal layers composite in list order. Media paths are relative to the JSON. A group contains children with group-local times. A project can define stacks keyed by name. Each clip's stack precedes its own effects. A stage on kind adjustment treats the pixels below. A text layer above the adjustment stays clean.

~~~json
{
  "kind":"video", "source":"drive.mp4", "start":2, "end":5,
  "source_start":0.3, "transition":"glitch-cut", "transition_time":0.25,
  "time_map":[[0,0],[1,0.25,"smooth"],[2,2.1,"smooth"],[2.5,2.1],[3,1.6]],
  "effects":[
    {"type":"steel","amount":0.65},
    {"type":"tear","start":0,"end":0.42,"curve":[[0,0.92],[0.42,0,"smooth"]]},
    {"type":"rgb-split","amount":0.7,"beat":0.5}
  ]
}
~~~

Overlap the outgoing shot until at least 2.25 s. Curve points hold local time, value and optionally incoming easing (linear, smooth or hold). A curve replaces amount. Strength is 0 to 1. beat modulates by the estimated grid. time_map values are source seconds relative to source_start. Negative slopes rewind, flat lines freeze. Remaps use frame sampling without synthesized intermediate frames. Keep positions inside media. EOF holds the last decoded frame. Large reverse jumps cost extra seeks. Grades use display RGB, with no HDR or calibrated color management. Distortion simulates packet faults in pixels. No codec bitstream corruption is used.

Set mask to wipe, iris or circle, plus feather from 0 to 0.5 and reveal in seconds. Blend choices include normal, multiply, screen, add, difference, lighten, darken and overlay. Use opacity or fades to bring a second shot through. Add audio_tracks for optional timed layers and gain, as described in ENGINE. Only master audio drives analysis.

## Монгол + English

Use UTF-8. Normalize to NFC and preserve Ө ө Ү ү Ё ё, punctuation, intentional line breaks and code-switching. The renderer checks the full line against bundled font maps, tries fallback faces and rejects missing glyphs. Supported writing systems here are Mongolian Cyrillic and English. Traditional vertical Mongolian is outside this release.

~~~json
{"kind":"text","layer":90,"start":3.2,"end":5.8,"typography":"karaoke","text":"Үүр цайтал / Until dawn","word_times":[0,0.55,1.1,1.28,1.86],"position":"bottom","align":"center","font":"bold","accent":"#ceff32","color":"#fff9ef","tracking":0.01,"leading":1.2}
~~~

Use one local start per whitespace token including isolated punctuation. Position can be top, center or bottom. Font choices are bold, speed, mono and serif. Adjust size as a fraction of the short side and inspect the result. Oversized lines wrap or shrink. Split long cues for legibility. SRT import uses full-song times and trims at offset. SRT export uses project time and drops styling and word metadata. Untimed text gives an approximate duration-weighted distribution near onsets, with even word starts. Correct start, end and word_times manually. The optional transcribe command needs a separately installed compatible Whisper runtime and a trusted local checkpoint. Its word sidecar requires review. No Mongolian singing benchmark, translation model or forced alignment is included.

## Reproduction

~~~sh
python -m unittest discover -s tests -v
python tests/check_gallery.py
python tests/edit_gallery.py
python -m motion render examples/edit/night-shift.json --crf 18 -o work/night-shift.mp4
python examples/edit/build.py
python examples/edit/demos.py
python examples/edit/reel.py
python examples/edit/catalog.py
node examples/edit/prompts.js
python examples/edit/verify.py
~~~

The first two catalog renderers reuse existing MP4s. In a disposable copy move affected clips out of site/edit before rebuilding. Use the film argument to demos.py to regenerate the authored timeline and master. The web film uses a two-pass H.264 640×360 encode at 396 kb/s with 112 kb/s AAC. The separate master retains 720p. Optional tests/edit_browser.py and tests/site_smoke.py require Playwright, Node where applicable and Chromium with H.264 support on PATH. Run the static site from the repository root so its font and image references resolve.
