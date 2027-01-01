"use strict";
const repo="https://github.com/maraljinmendee-netizen/motion-engine", base="typography/";
const $=id=>document.getElementById(id);
let registry={},data=[],language="mn",selected=new Set(),showFav=false,current=null,original=false;
let favorites=new Set();try{favorites=new Set(JSON.parse(localStorage.getItem("motion04-favorites")||"[]"))}catch{}
const escapeText=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
function toggle(id){selected.has(id)?selected.delete(id):selected.add(id);$("selected").textContent=selected.size;draw();document.querySelectorAll("#featured-cards [data-select]").forEach(b=>{b.textContent=selected.has(b.dataset.select)?"✓":"+";b.setAttribute("aria-pressed",selected.has(b.dataset.select))});if($("builder").open)makePrompt();if(current)$("add").textContent=selected.has(current.id)?"Remove from brief":"Add to brief"}
function fav(id){favorites.has(id)?favorites.delete(id):favorites.add(id);try{localStorage.setItem("motion04-favorites",JSON.stringify([...favorites]))}catch{}draw()}
function draw(){
 const q=$("search").value.toLowerCase();const family=$("family").value;
 const visible=data.filter(r=>(!family||r.family===family)&&(!showFav||favorites.has(r.id))&&[r.title,r.family,r.id,r.purpose,...r.genres].join(" ").toLowerCase().includes(q));
 $("status").textContent=visible.length+" of "+data.length+" animated designs · "+(language==="mn"?"Mongolian":"English")+" previews";
 $("cards").innerHTML=visible.map(r=>`<article class="card ${selected.has(r.id)?"selected":""}"><button class="thumb" data-watch="${r.id}" aria-label="Play ${escapeText(r.title)}"><img loading="lazy" src="${base+r.id+"-"+language}.jpg" alt="${escapeText(r.title)}"><span class="play">▶</span></button><div class="card-body"><div><div class="title">${escapeText(r.title)}</div><div class="family">${escapeText(r.family)}</div></div><div class="buttons"><button class="mini" aria-label="Favorite ${escapeText(r.title)}" data-fav="${r.id}" aria-pressed="${favorites.has(r.id)}">${favorites.has(r.id)?"★":"☆"}</button><button class="mini" aria-label="Select ${escapeText(r.title)}" data-select="${r.id}" aria-pressed="${selected.has(r.id)}">${selected.has(r.id)?"✓":"+"}</button></div></div></article>`).join("")||"<p>No matching designs.</p>";
}
function play(path){const v=$("video");v.src=path;v.play().catch(()=>{})}
function view(id,demo=false){
 current=registry[id];original=false;current={...current,path:base+id+(demo?"-demo":"-"+language)+".mp4"};
 $("title").textContent=current.title;$("description").textContent=current.purpose;$("details").textContent=current.composition_rule+" "+current.limitations;
 $("before").hidden=false;$("before").textContent="Before / after";$("add").hidden=false;$("add").textContent=selected.has(id)?"Remove from brief":"Add to brief";
 $("preview").showModal();play(current.path);
}
function matte(src){
 current={id:"matte-"+src,footage:src,path:base+"matte-"+src+".mp4"};original=false;$("title").textContent="Matting · "+src;$("description").textContent="Original footage / MediaPipe / RVM recurrent alpha";$("details").textContent="Inspect the hair, moving hands and props. The third panel uses the RVM prediction with the original RGB pixels."; $("add").hidden=true;$("before").hidden=true;$("before").textContent="Before / after";$("preview").showModal();play(current.path);
}
function makePrompt(){
 const choice=selected.size?[...selected]:["wall-monument","architectural-slice","depth-counter","cutout-passage","negative-space"];
 const resolution=$("quality").value==="1080"?1080:720,[w,h]=$("ratio").value==="9:16"?[resolution,Math.round(resolution*16/9/2)*2]:$("ratio").value==="1:1"?[resolution,resolution]:[Math.round(resolution*16/9/2)*2,resolution];
 const r={template:"ub-rap",footage_only:true,typography_auto:true,typography:choice,genre:$("genre").value,mood:$("mood").value,width:w,height:h,fps:24,duration:Number($("duration").value),language:$("language").value,intensity:.56};
 $("chosen").textContent="Selected: "+choice.map(id=>registry[id]?.title||id).join(" · ");
 $("prompt").value=`MOTION EDIT v0.4 — independent real-footage production brief
Repository: ${repo}
Guide: ${repo}/blob/main/docs/EDIT04.md
Registry: ${repo}/blob/main/site/typography/registry.json
Gallery: https://maraljinmendee-netizen.github.io/motion-engine/site/
FFmpeg: https://ffmpeg.org/ | RVM: https://github.com/PeterL1n/RobustVideoMatting | MediaPipe: https://github.com/google-ai-edge/mediapipe
Use cloud execution only, no paid services. Inspect attached clips and authorized song; do not generate a substitute performer, change identity, fetch protected music, or invent lyrics. Ask for missing footage, song, exact SRT/text, and needed execution permissions. No automatic assertion of Mongolian singing transcription.
Direction: ${$("notes").value||"Spatial underground: integrate large Cyrillic words behind and around the subject, preserve face and silhouette, combine restrained effects with phrase-specific hierarchy."}
Selected design specs:
${choice.map(id=>{const s=registry[id];return id+": "+(s?s.purpose+" / "+s.layout+" / "+s.motion+" / "+s.composition_rule:"")}).join("\n")}
Save JSON to work/recipe.json
${JSON.stringify(r,null,2)}
EXECUTE:
1. Clone the public repository or extract the attached source ZIP. Verify revision and read AGENTS.md, START_HERE.txt and docs/EDIT04.md. Use Python 3.12, FFmpeg/ffprobe and libx264, pip install -r requirements.txt, python -m motion doctor, and python -m motion typography-registry.
2. Stage private media in work. Analyze: python -m motion analyze work/song.wav -o work/analysis.json. Use exact supplied SRT or verified cues; if there are no lyrics omit the lyric flag, do not fabricate any.
3. Make editable cut: python -m motion edit --audio work/song.wav --media work/clip.mp4 --srt work/lyrics.srt --recipe work/recipe.json -o work/edit.json. Repeat --media for each uploaded clip. Assess energy and beat confidence, choose meaningful cuts and no repeated random effects.
4. For text behind subjects, follow docs/EDIT04.md to create aligned RVM or MediaPipe alpha video and set matte_source on cloned foreground layers. Match source_start, crop, time_map and camera exactly. Use tracked boxes, track_keys, individual phrase layouts and actual reviewed lyric/word timings. Correct contrast, frame safety, face overlap, temporal matte defects manually.
5. python -m motion validate work/edit.json; python -m motion render work/edit.json --draft -o work/check.mp4. Inspect representative frames and playback before final render. ${$("quality").value==="draft"?"Deliver draft and note draft quality.":"python -m motion render work/edit.json --crf 17 -o work/final.mp4."}
6. python -m motion qc work/${$("quality").value==="draft"?"check":"final"}.mp4 -o work/qc.json. Deliver final video, editable timeline, analysis, caption export, QC and private portable bundle (python -m motion bundle work/edit.json -o work/portable). Never claim completion without actual render and inspection. No private footage or song publication.`;
}
document.addEventListener("click",e=>{let b=e.target.closest("button");if(!b)return;const d=b.dataset;if(d.watch)view(d.watch);else if(d.demo)view(d.demo,true);else if(d.fav)fav(d.fav);else if(d.select)toggle(d.select);else if(d.matte)matte(d.matte);else if(d.lang){language=d.lang;document.querySelectorAll("[data-lang]").forEach(el=>el.setAttribute("aria-pressed",el.dataset.lang===language));$("language").value=language;draw()}else if(b.classList.contains("close"))b.closest("dialog").close()});
$("search").oninput=draw;$("family").onchange=draw;
$("favorites").onclick=()=>{showFav=!showFav;$("favorites").setAttribute("aria-pressed",showFav);draw()};$("clear").onclick=()=>{selected.clear();$("selected").textContent=0;document.querySelectorAll("#featured-cards [data-select]").forEach(b=>{b.textContent="+";b.setAttribute("aria-pressed","false")});draw()};
$("before").onclick=()=>{if(!current)return;original=!original;play(original?base+"matte-"+current.footage+".mp4":current.path);$("before").textContent=original?"Show edited preview":"Before / after"};
$("full").onclick=()=>{if($("video").requestFullscreen)$("video").requestFullscreen().catch(()=>{})};$("add").onclick=()=>toggle(current.id);
$("preview").addEventListener("close",()=>{$("video").pause();$("video").removeAttribute("src");$("video").load()});
$("open").onclick=()=>{makePrompt();$("builder").showModal()};["ratio","genre","mood","duration","quality","language","notes"].forEach(k=>$(k).addEventListener("input",makePrompt));
$("copy").onclick=async()=>{try{await navigator.clipboard.writeText($("prompt").value);$("copied").textContent="Copied"}catch{$("prompt").focus();$("prompt").select();$("copied").textContent="Select and copy the text manually"}};
async function init(){try{let res=await fetch(base+"registry.json");if(!res.ok)throw Error("registry unavailable");registry=await res.json();data=Object.values(registry);for(const name of [...new Set(data.map(r=>r.family))]){const op=document.createElement("option");op.value=op.textContent=name;$("family").append(op)}draw();
$("featured-cards").innerHTML=["wall-monument","floor-inscription","silk-entry","mercury","signal-drop"].map(id=>`<article class="card"><button class="thumb" data-demo="${id}"><img loading="lazy" src="${base+id}-demo.jpg" alt="${escapeText(registry[id].title)}"><span class="play">▶</span></button><div class="card-body"><div class="title">${escapeText(registry[id].title)}</div><button class="mini" data-select="${id}" aria-label="Select ${escapeText(registry[id].title)}">+</button></div></article>`).join("");
$("matte-cards").innerHTML=["room","stairs","green","neon","shadow"].map(src=>`<article class="card"><button class="thumb" data-matte="${src}"><img loading="lazy" src="${base}matte-${src}.jpg" alt="Matte comparison ${src}"><span class="play">▶</span></button><div class="card-body"><div class="title">${src.charAt(0).toUpperCase()+src.slice(1)} / comparison</div></div></article>`).join("")}catch(e){$("status").textContent="Could not load the preset registry. Reload or use the GitHub guide."}}
init();
