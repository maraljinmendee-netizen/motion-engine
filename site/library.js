const $=id=>document.getElementById(id)
const repo='https://github.com/maraljinmendee-netizen/motion-engine'
const selected=new Set()
const find=id=>catalog.find(r=>r.id===id)
let category='All',current
function node(tag,text,attrs={}){
  const n=document.createElement(tag)
  n.textContent=text
  Object.assign(n,attrs)
  return n
}
for(const box of document.querySelectorAll('.resources')){
  for(const [label,href] of [['GitHub',repo],['Dependencies',repo+'/blob/main/requirements.txt'],['Guide',repo+'/blob/main/docs/EDIT.md'],['FFmpeg','https://ffmpeg.org'],['Notebook','https://colab.research.google.com/github/maraljinmendee-netizen/motion-engine/blob/main/MOTION.ipynb']])
    box.append(node('a',label+' ↗',{href,target:'_blank',rel:'noopener'}))
}
for(const row of catalog.filter(r=>r.category==='Templates'))$('template').add(new Option(row.title,row.id))
function picked(r){return selected.has(r.id)}
function update(){
  $('count').textContent=selected.size
  $('tray').replaceChildren()
  for(const k of selected){
    const r=find(k)
    $('tray').append(node('button',r.title+'  ×',{onclick:()=>toggle(r)}))
  }
  for(const b of document.querySelectorAll('.toggle')){
    const p=selected.has(b.dataset.key)
    b.textContent=p?'✓':'+'
    b.classList.toggle('selected',p)
    b.setAttribute('aria-pressed',String(p))
  }
  const opts=Object.fromEntries([...$('options').querySelectorAll('input,select,textarea')].map(el=>[el.id,el.value]))
  $('amount').value=opts.intensity+'%'
  $('prompt').value=brief(catalog,[...selected],opts)
  $('status').textContent=''
  if(current)$('add').textContent=picked(current)?'Remove from prompt':'Add to prompt'
}
function selectTemplate(r){
  for(const key of selected)if(find(key).category==='Templates')selected.delete(key)
  if(r)selected.add(r.id)
  $('template').value=r?r.id:'ub-rap'
  $('accent').value=find($('template').value).accent
  update()
}
function toggle(r){
  if(r.category==='Templates')return selectTemplate(picked(r)?null:r)
  if(!selected.delete(r.id))selected.add(r.id)
  update()
}
function build(){
  if($('preview').open)$('preview').close()
  update()
  $('builder').showModal()
}
function preview(r){
  current=r
  $('type').textContent=r.category+'   /   MN + EN'
  $('title').textContent=r.title
  $('desc').textContent=r.description
  $('params').textContent=r.effects?['effects','motion','typography','transitions','grades'].map(k=>r[k].join(' + ')).join('   /   '):({
    Effects:'Clean → treated   /   Amount, local time, curve, beat, seed',
    Grades:'Clean → graded   /   Mix, local time, animation curve',
    Typography:'Монгол → English   /   Font, size, accent, tracking, word timing, position',
    Motion:'Clean → motion   /   Camera intensity or video time map',
    Transitions:'Two overlapping shots   /   Cut position, overlap duration, seed'
  }[r.category]||'Original instrumental • fictional artist • animated stills + tunnel sequence')
  $('clip').src=$('download').href='edit/'+r.id+'.mp4'
  $('clip').loop=r.category!=='Film'
  $('preview').showModal()
  $('clip').play().catch(()=>{})
  $('add').hidden=$('configure').hidden=r.category==='Film'
  update()
}
const tags={Typography:'captions lyrics words text mongolian english үг монгол',Motion:'camera velocity speed movement',Grades:'color grading',Templates:'editing music video'}
function draw(){
  const q=$('search').value.trim().toLowerCase()
  $('grid').replaceChildren()
  const rows=catalog.filter(r=>(category==='All'||category===r.category)&&[r.id,r.title,r.description,r.category,tags[r.category],...(r.effects||[]),...(r.typography||[])].join(' ').toLowerCase().includes(q))
  $('total').textContent=rows.length
  $('empty').hidden=!!rows.length
  for(const row of rows){
    const tile=node('article','')
    const play=node('button','',{className:'frame',onclick:()=>preview(row)})
    play.setAttribute('aria-label','Preview '+row.title)
    play.append(node('img','',{loading:'lazy',alt:'',src:'edit/'+row.id+'.jpg'}),node('span','▶'))
    const line=node('div','',{className:'line'})
    const label=node('div','')
    label.append(node('div',row.category,{className:'meta'}),node('strong',row.title))
    const b=node('button','+',{className:'toggle',onclick:()=>toggle(row)})
    b.dataset.key=row.id
    b.setAttribute('aria-label','Select '+row.title)
    line.append(label,b);tile.append(play,line)
    $('grid').append(tile)
  }
  for(const b of $('filters').children){
    const enabled=b.dataset.category===category
    b.classList.toggle('active',enabled)
    b.setAttribute('aria-pressed',enabled)
  }
  update()
}
for(const k of ['All','Templates','Effects','Typography','Transitions','Grades','Motion']){
  const b=node('button',({Typography:'Typography & captions',Grades:'Color grades',Motion:'Velocity & camera'}[k]||k),{onclick:()=>{category=k;draw()}})
  b.dataset.category=k
  $('filters').append(b)
}
$('watch').onclick=()=>preview({id:'night-shift',title:'Night Shift',category:'Film',description:'From a tape recorder at 02:14 to the first bus at dawn. A two-minute bilingual edit.'})
$('reel').onclick=()=>preview({id:'showcase',title:'Type & effects',category:'Film',description:'32 short cuts from the library. Contains quick changes in color and brightness.'})
$('add').onclick=()=>toggle(current)
$('configure').onclick=()=>{if(!picked(current))toggle(current);build()}
$('open').onclick=build
$('template').onchange=()=>selectTemplate(find($('template').value))
$('options').oninput=update
$('options').onsubmit=e=>e.preventDefault()
$('search').oninput=draw
$('reset').onclick=()=>{category='All';$('search').value='';draw()}
$('preview').onclose=()=>{$('clip').pause();$('clip').removeAttribute('src');$('clip').load()}
$('full').onclick=async()=>{
  const v=$('clip')
  try{if(v.requestFullscreen)await v.requestFullscreen();else v.webkitEnterFullscreen()}
  catch{$('download').click()}
}
for(const x of document.querySelectorAll('.x'))x.onclick=()=>x.closest('dialog').close()
$('more').onclick=()=>{$('builder').close();$('library').scrollIntoView()}
$('copy').onclick=async()=>{
  try{await navigator.clipboard.writeText($('prompt').value);$('status').textContent='Copied ✓'}
  catch{document.querySelector('details').open=true;$('prompt').select();$('status').textContent='Select Copy or press Ctrl/Cmd+C.'}
}
draw()
