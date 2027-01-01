'use strict';
const $=s=>document.querySelector(s);
const groups={
  'Cinema':['afterlight-express','night-platform','concrete-dreams'],
  'Illustration':['tidal-archive','paper-universe','broken-signal'],
  'Sculpture':['liquid-chrome','umbra-gate','prism-engine'],
  'Abstract':['velvet-bloom','thermal-ghost','gravity-field']
};
const order=['night-platform','liquid-chrome','tidal-archive','broken-signal','umbra-gate','gravity-field','afterlight-express','prism-engine','velvet-bloom','concrete-dreams','paper-universe','thermal-ghost'];
let current,group='All',timer;
const clip=$('#clip'),studio=$('#studio'),screening=$('#screen');
function message(t){
  (document.querySelector('dialog[open]')||document.body).append($('#status'));
  clearTimeout(timer);$('#status').hidden=false;$('#status').textContent=t;
  timer=setTimeout(()=>$('#status').hidden=true,2500);
}
async function copy(target){
  const el=$(target);
  try {await navigator.clipboard.writeText(el.value);message('Prompt copied');}
  catch(err){el.parentNode.open=true;el.focus();el.select();message('Select Copy from the text menu');}
}
function compose(){
  const args={};
  for(const k of ['genre','mood','ratio','quality','duration','concept'])args[k]=$('#'+k).value;
  $('#prompt').value=production(STYLES[current],current,args);
}
function show(key){
  const item=STYLES[key];current=key;
  $('#style').textContent=item.name;
  $('#category').textContent=item.category+'   /   00:06';
  $('#intro').textContent=item.description;$('#direction').textContent=item.direction;
  $('#preset').href='https://github.com/maraljinmendee-netizen/motion-engine/blob/main/examples/previews/'+key+'.json';
  $('#show').open=false;compose();studio.showModal();studio.scrollTop=0;
  clip.poster='previews/'+key+'.jpg';clip.src='previews/'+key+'.mp4';
  clip.play().catch(()=>{});
}
function filter(){
  const term=$('#search').value.trim().toLowerCase();
  let count=0;
  for(const b of $('#grid').children){
    const k=b.dataset.style,s=STYLES[k];
    b.hidden=!(group==='All'||groups[group].includes(k))||![s.name,s.category,s.description,k].join(' ').toLowerCase().includes(term);
    if(!b.hidden)count++;
  }
  for(const b of $('#categories').children)b.setAttribute('aria-pressed',String(b.textContent===group));
  $('#count').textContent=String(count).padStart(2,'0');$('#empty').hidden=!!count;
}
for(const name of ['All',...Object.keys(groups)]){
  const b=document.createElement('button');b.textContent=name;b.onclick=()=>{group=name;filter()};$('#categories').append(b);
}
for(const k of order){
  const s=STYLES[k],b=document.createElement('button');b.className='study';b.dataset.style=k;
  b.innerHTML='<span class="still"><img loading="lazy" alt="" width="960" height="540" src="previews/'+k+'.jpg"><span class="play"><span class="triangle"></span></span></span><span class="line"><strong>'+s.name+'</strong><small>00:06</small></span><span class="type">'+s.category+'</span>';
  b.onclick=()=>show(k);$('#grid').append(b);
}
$('#search').oninput=filter;$('#clear').onclick=()=>{group='All';$('#search').value='';filter()};filter();
$('form').oninput=compose;$('form').onsubmit=e=>e.preventDefault();
$('#mastertext').value=production();$('#master').onclick=()=>copy('#mastertext');$('#copy').onclick=()=>copy('#prompt');
$('#watch').onclick=()=>{screening.showModal();const v=$('#screen video');v.currentTime=0;v.play().catch(()=>{})};
for(const d of [screening,studio]){
  d.querySelector('.close').onclick=()=>d.close();d.onclose=()=>d.querySelector('video').pause();
  d.onclick=e=>{if(e.target===d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}};
}
// Keep a full-tab viewer available in embedded browsers without the Fullscreen API.
for(const d of [screening,studio]){
  const expand=d.querySelector('.expand'),v=d.querySelector('video');
  function wide(on){
    d.classList.toggle('wide',on);
    expand.textContent=on?'Exit fullscreen':'Fullscreen';
    d.scrollTop=0;
  }
  expand.onclick=async()=>{
    if(d.classList.contains('wide')){wide(false);return}
    if(v.requestFullscreen&&document.fullscreenEnabled){
      try{await v.requestFullscreen();return}catch(e){/* use full-tab mode */}
    }else if(v.webkitEnterFullscreen){
      try{v.webkitEnterFullscreen();return}catch(e){/* use full-tab mode */}
    }
    wide(true);
  };
  d.addEventListener('close',()=>wide(false));
  d.addEventListener('cancel',e=>{
    if(d.classList.contains('wide')){e.preventDefault();wide(false)}
  });
}
