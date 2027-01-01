/* Used by the static gallery and the offline text exporter. No web requests. */
function production(style, key, options={}) {
  const repo='https://github.com/maraljinmendee-netizen/motion-engine';
  const {genre='auto',mood='neutral',ratio='16:9',quality='720p',duration='full',concept=''}=options;
  const [w,h]={'720p':[1280,720],'1080p':[1920,1080],'draft':[640,360]}[quality];
  const [width,height]=ratio==='9:16'?[h,w]:ratio==='1:1'?[h,h]:[w,h];
  const time=duration==='full'?'':' --seconds '+duration;
  const rate=quality==='draft'?12:24;
  const intent=style?
  `Use ${style.name} (${key}). ${style.description}
Direction — ${style.direction}
Open examples/previews/${key}.json and site/previews/${key}.mp4. Reuse its renderer and adapt the framing, phase, speed, lighting, hue and effects to my track.`:
  'Review the twelve visual studies with python -m motion styles and site/previews/. Select one lead style that serves the song. Default to night-platform if no other choice is stronger. In the commands below substitute your chosen style ID. Use examples/previews/<style-id>.json as a visual reference.';
  return `MOTION ENGINE 0.3 / OPTIONAL VISUAL PRODUCTION
Act as my director, technical artist, editor and QA operator. Execute the production in a free cloud workspace. Return the actual video and editable files. This brief stands alone. No prior chat, account or API key is required by the engine.

SOURCE
${repo}
Gallery https://maraljinmendee-netizen.github.io/motion-engine/site/
Download ${repo}/archive/refs/heads/main.zip
Documentation ${repo}/blob/main/docs/ENGINE.md
Use a clean checkout of main, or my portable ZIP. Record the commit or backup version. Read README.md, AGENTS.md, docs/ENGINE.md and docs/RESEARCH.md. Inspect the source before executing. If checkout fails, try the archive or attached source. Ask for the ZIP only if necessary.

INPUT AND RIGHTS
Use my attached authorized song as the master. Work on a private copy. Never retrieve protected music, synthesize a replacement, publish my inputs or upload them to third-party APIs. If the song is missing, request it. The bundled examples/demo/original-score.wav is only for a self-test. Use authorized images and footage. Preserve the track's pitch, timing and arrangement. Use my timed SRT when supplied. Never guess lyrics.
Zero spending. No heavy processing on my laptop. Use a cloud shell with Python 3.12, NumPy 2.3.5, Pillow 13.0.0, opencv-python-headless 4.13.0.92, fonttools 4.61.1, FFmpeg and ffprobe with H.264/libx264 and AAC. No GPU required. Check disk and free runtime limits first. If blocked, name the exact action I must take and continue safe independent work.
Tools https://github.com/FFmpeg/FFmpeg | https://github.com/numpy/numpy | https://github.com/python-pillow/Pillow
Optional trusted 3D scenes https://github.com/blender/blender

BRIEF
${intent}
Genre ${genre}. Mood ${mood}. Format ${ratio}, ${width}x${height}, ${rate} fps, ${quality}. Duration ${duration==='full'?'full attached song':duration+' seconds from the beginning, capped at the song length'}.
Creative note (art direction only) — ${concept.trim()||'Find a visual motif in the music. Establish it, transform it at the strongest phrase and resolve it in a distinct ending.'}

EXECUTION
From the repository root use a fresh environment. On Linux run these commands after verifying dependencies. Replace the example SONG path with the actual input. Omit --seconds if the song is shorter. Keep outputs in a fresh work directory.
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m motion doctor
python -m unittest discover -s tests -v
SONG="/absolute/path/to/attached-song.wav"
python -m motion analyze "$SONG"${time} -o work/analysis.json
python -m motion plan --audio "$SONG" --style ${key||'night-platform'} --genre ${genre} --mood ${mood} --width ${width} --height ${height} --fps ${rate} --seed 42${time} -o work/project.json

Inspect the waveform, BPM confidence, onsets, band energy and suggested sections. Verify against the recording. Use manual cue points if tempo is ambiguous. Write work/storyboard.md with time ranges, dramatic purpose, framing, action and transition for each shot. Edit work/project.json accordingly. Treat plan as a rough cut. Make the subject evolve. Vary camera scale, depth, shot length and action across phrases. Track a focal point with keyframes, motivate transitions and protect text margins. For graphic typography use only approved words. Avoid repeated loops, random flashing and mechanical cuts on every beat.
Render a short representative excerpt first by trimming a copy of the timeline, including camera times and audio offset. Check actual frames, movement and synchronization. Fix and repeat. Then run:
python -m motion validate work/project.json
python -m motion render work/project.json --draft -o work/review.mp4
python -m motion render work/project.json --crf ${quality==='draft'?22:17} -o work/final.mp4
python -m motion qc work/final.mp4 -o work/qc.json
python -m motion bundle work/project.json -o work/private-project

DELIVERY
Review the exported film, especially opening, transitions and ending. Confirm playback, duration, correct aspect, audio level, sync, no unplanned black/static frames, unintended edge exposure, cropping or clipped text. Report any unresolved defects and untested items. Deliver the MP4, private project bundle, analysis, storyboard, QC and any custom source with rerun instructions. Keep private files out of GitHub. Never claim a render, upload or verification you did not perform.`;
}
if(typeof module!=='undefined')module.exports=production;
