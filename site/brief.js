function brief(rows, selected=[], options={}) {
  const repo='https://github.com/maraljinmendee-netizen/motion-engine'
  const {template='ub-rap',language='both',genre='Hip-hop',mood='Nocturnal',ratio='16:9',quality='720p',duration=0,media='My footage if supplied',notes='',intensity=80}=options
  const base=rows.find(r=>r.id===template)
  const h=parseInt(quality),w=Math.round(h*16/9)
  const [width,height]=ratio==='9:16'?[h,w]:ratio==='1:1'?[h,h]:[w,h]
  const recipe={template,genre,mood,language,intensity:Number(intensity)/100,accent:options.accent||base.accent,width,height,fps:24,duration:Number(duration),seed:57}
  const groups=['Effects','Motion','Typography','Transitions','Grades']
  for(const group of groups){
    const keys=selected.filter(k=>rows.some(r=>r.id===k && r.category===group))
    recipe[group.toLowerCase()]=keys.length?keys:base[group.toLowerCase()]
  }
  const refs=selected.map(k=>rows.find(r=>r.id===k)).filter(r=>r && r.category!=='Templates')
  return `MOTION EDIT / Execute this private music video project in a cloud workspace.
I want a real edited MP4 and an editable package. No paid services or local laptop rendering. Never publish my inputs or outputs. No prior conversation, account memory or GitHub write access is needed.
Use the attached authorized song. Ask for the file if missing. Use any authorized footage and lyrics I supply. Do not download music or invent lyrics. If you cannot execute Python, FFmpeg or get the public code, explain the exact blocker and give me the free notebook link below. Do not claim unrun commands succeeded.

SOURCE
${repo}
${repo}/archive/refs/heads/main.zip
https://maraljinmendee-netizen.github.io/motion-engine/site/
https://colab.research.google.com/github/maraljinmendee-netizen/motion-engine/blob/main/MOTION.ipynb
Get the public main branch via git clone --depth 1 ${repo}.git or extract the ZIP or my attached backup. Record the revision. Work inside the extracted repository. Read AGENTS.md and docs/EDIT.md, including font and audio limitations. Check SHA256SUMS.txt before edits. Use a clean cloud Linux environment, Python 3.12 and https://ffmpeg.org with ffprobe, libx264 and AAC. Install requirements.txt in a fresh venv (NumPy, Pillow, opencv-python-headless, fonttools). Never disable TLS verification. Keep my inputs and outputs in a private work folder. Use a separate copy for every revision.

DIRECTION
${base.title} — ${base.description}
${genre} / ${mood}. ${media}. ${language==='none'?'No captions.':language==='mn'?'Use Mongolian Cyrillic.':language==='en'?'Use English.':'Use Mongolian Cyrillic and English, preserving supplied code-switching.'}
${notes||'Create an opening motif and develop it through a breakdown, a peak and a decisive ending.'}
Reference clip https://maraljinmendee-netizen.github.io/motion-engine/site/edit/${base.id}.mp4
${refs.map(r=>r.title+' — '+r.description+' https://maraljinmendee-netizen.github.io/motion-engine/site/edit/'+r.id+'.mp4').join('\n')}
Use the template as a starting point. Honor all selected styles where the material allows. With no footage, discuss an original shot plan and use authorized original assets where available. The bundled demo plates are a disclosed fallback for a proof. Never present them as newly filmed performance footage. Time remaps need moving clips.

Save this exact JSON as work/recipe.json
${JSON.stringify(recipe,null,2)}

EXECUTE
Run python -m motion doctor and python -m motion catalog. Replace SONG and FILE below with quoted real file paths. Pass --media FILE once per clip or image in story order. Omit it entirely for the bundled proof. Add --srt FILE for timed lyrics or --lyrics FILE for plain text. Omit both without lyrics. Language is a direction for you, not automatic translation. Zero duration means full song.
python -m motion analyze SONG -o work/analysis.json
python -m motion edit --audio SONG --recipe work/recipe.json --media FILE -o work/edit.json
Inspect tempo, bass, onsets and sections against the audio. Review shot choices, source_start, time_map, cut frames, overlaps, masks and local effect curves. Revise the JSON to match the actual hook, line meanings and mood. Place decisive hits deliberately and leave space between bursts. Avoid rapid flashes. Keep faces clear. Check Ө ө Ү ү Ё ё, line breaks, readable holds and safe margins. Verify word_times manually against the recording. Plain lyric timestamps are estimates. Flag uncertainty. Never claim singing recognition was validated.
python -m motion validate work/edit.json
python -m motion render work/edit.json --draft -o work/draft.mp4
Inspect actual moving footage and audio, revise and recheck. If resources are tight, time a short excerpt before committing to the requested length. Do not silently shorten it.
python -m motion render work/edit.json --crf 17 -o work/final.mp4
python -m motion qc work/final.mp4 -o work/qc.json
python -m motion export-srt work/edit.json -o work/captions.srt
python -m motion bundle work/edit.json -o work/editable
Check video and audio streams, sync, duration, resolution, black frames, freezes, clipping, cuts and type. Fix issues and repeat checks. Return the private MP4, editable folder ZIP with referenced assets, recipe, analysis, nonempty SRT if applicable and QC report. Report any untested or missing result, including unavailable cloud time.`
}
if(typeof module!=='undefined')module.exports=brief
