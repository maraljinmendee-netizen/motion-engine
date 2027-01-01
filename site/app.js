"use strict";
const $ = id => document.getElementById(id);
let current="liquid-chrome";
const tools = [
 "FFmpeg: https://github.com/FFmpeg/FFmpeg (required, invoke installed executable)",
 "NumPy: https://github.com/numpy/numpy and Pillow: https://github.com/python-pillow/Pillow (required)",
 "Blender: https://github.com/blender/blender (optional 3D scenes via blender-render)",
 "librosa: https://github.com/librosa/librosa (optional deeper analysis, not bundled)",
 "Whisper: https://github.com/openai/whisper (optional transcription, only supplied audio, not bundled)"
];
function validRepo(value){try{const u=new URL(value);return u.protocol==="https:"&&u.hostname==="github.com"&&/^\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+\/?$/.test(u.pathname)&&!u.search&&!u.hash}catch{return false}}
function promptFor(){
 const s=STYLES[current],repo=$("repo").value.trim(),format=$("format").value,length=$("length").value,concept=$("concept").value.trim();
 const settings={"16:9":[1280,720],"9:16":[720,1280],"1:1":[864,864]}[format], seconds=length==="full"?"the full authorized song":length+" seconds";
 const source=validRepo(repo)?"Engine source: "+repo+" (verify access and contents; do not assume it is installed).":"Engine source: the attached MOTION-Engine-v0.1.zip package. Extract it first. If it is not attached, ask me for the package or a verified repository URL; do not invent a source.";
 const sample=length==="full"?"":" --seconds "+length;
 return `You are my autonomous music video director, editor and engineering operator. Produce a finished video with MOTION Engine v0.1, not just a plan. Do not rely on any previous account, chat or memory.

SOURCE & ENVIRONMENT
${source}
Read README.md, AGENTS.md, docs/ENGINE.md and docs/RESEARCH.md before running. Work in an available cloud execution environment; never use my laptop for heavy work. Never purchase compute, assets or software without explicit approval. Verify actual files, shell and dependencies with python -m motion doctor; install requirements.txt only if needed and permitted. If you cannot access a tool or the audio file, stop and explain the exact action required.

INPUT
I will attach an authorized song. Use only my supplied audio and other authorized assets. Do not fetch, reconstruct or replace a copyrighted track. If no song is attached, ask me for it. Render a silent preview for visual approval if helpful. Do not infer unavailable lyrics: transcribe only the provided audio when a tool is available or ask me for authorized text.
Target: ${seconds}, ${format}, ${settings[0]}×${settings[1]}, 24 fps. Optional user concept: ${concept||"Develop an original concept from the sound and mood."}

VISUAL DIRECTION
Study: ${s.name} (${current})
${s.description}
${s.direction}
Reference actual render: site/previews/${current}.mp4. Use it as a visual baseline, not a requirement to repeat the same shot. Invent a coherent shot progression, vary scale and camera, align visual energy to phrases, and preserve focal clarity. Avoid seizure-like flashing, filler, random transitions and unreadable lyrics.

EXECUTION
1. Inspect the song duration and constraints. Run: python -m motion analyze INPUT_AUDIO -o work/analysis.json
2. Generate a first editable timeline: python -m motion plan --audio INPUT_AUDIO --style ${current} --width ${settings[0]} --height ${settings[1]} --fps 24${sample} -o work/project.json
3. Read the analysis; tempo and beat confidence are estimates. Do not invent beats when analysis is uncertain. Edit work/project.json: shot order, starts/ends, cameras, layers, fades, effects, and authorized media or text where needed. Use beat accents and phrase transitions selectively. Add original Blender scenes if feasible (not required). Prefer short preview tests to expensive full renders.
4. Run python -m motion validate work/project.json; python -m motion render work/project.json -o work/final.mp4; python -m motion qc work/final.mp4 -o work/qc.json
5. Inspect actual decoded frames at multiple positions and playback if possible. Fix clipping, bad cuts, poor composition, desynchronization, black frames or other defects. Repeat checks. Do not claim quality you did not inspect.
6. Deliver MP4, editable project JSON, analysis, assets/source files, QC report and concise limitations. Preserve the supplied song except for authorized trim and encoding; clearly report missing/short audio.

TOOLS
${tools.join("\n")}
Use the engine's verified CPU baseline unless another tool is genuinely available. Optional tools are not verified installed by the prompt. Tell me immediately whenever my action is required. Never fabricate completion or promise unlimited free compute.`;
}
function update(){
 const s=STYLES[current];$("selected-name").textContent=s.name;$("selected-category").textContent=s.category;
 $("selected-image").src="previews/"+current+".jpg";$("selected-image").alt=s.name+" rendered preview";
 $("prompt").value=promptFor();$("word-count").textContent=$("prompt").value.trim().split(/\s+/).length+" words";
 const repo=$("repo").value.trim();
 $("repo-status").textContent=validRepo(repo)?"Repository link included. The receiving AI must verify access.":repo?"Enter a complete GitHub repository link; otherwise attach the ZIP.":"No repository URL selected. Attach the source ZIP to your receiving AI.";
 document.querySelectorAll(".study").forEach(el=>{const on=el.dataset.style===current;el.classList.toggle("active",on);el.querySelector(".choose").setAttribute("aria-pressed",String(on));el.querySelector(".choose").textContent=on?"Selected":"Use this style";});
}
Object.entries(STYLES).forEach(([id,s],index)=>{
 const article=document.createElement("article");article.className="study";article.dataset.style=id;
 article.innerHTML=`<video controls muted playsinline loop preload="none" poster="previews/${id}.jpg" src="previews/${id}.mp4" aria-label="${s.name} rendered video"></video><div class="study-body"><div class="study-top"><div><div class="category">${s.category}</div><h3>${s.name}</h3></div></div><p>${s.description}</p><button type="button" class="choose">Use this style</button></div>`;
 article.querySelector(".choose").addEventListener("click",()=>{current=id;update();$("status").textContent=s.name+" selected.";if(matchMedia("(max-width:840px)").matches)$("builder").scrollIntoView({behavior:"smooth"});});
 $("gallery").append(article);
});
["repo","format","length","concept"].forEach(id=>$(id).addEventListener("input",update));
$("copy").addEventListener("click",async()=>{try{if(navigator.clipboard&&window.isSecureContext)await navigator.clipboard.writeText($("prompt").value);else{$("prompt").focus();$("prompt").select();if(!document.execCommand("copy"))throw Error("Clipboard unavailable")} $("status").textContent="Prompt copied.";}catch(e){$("prompt").focus();$("prompt").select();$("status").textContent="Select and copy the highlighted prompt manually."}});
$("download").addEventListener("click",()=>{const a=document.createElement("a"),url=URL.createObjectURL(new Blob([$("prompt").value],{type:"text/plain"}));a.href=url;a.download="MOTION-"+current+"-prompt.txt";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);$("status").textContent="Prompt file requested."});
if(matchMedia("(prefers-reduced-motion:reduce)").matches){$("hero-video").pause();$("hero-video").removeAttribute("autoplay");}
update();
