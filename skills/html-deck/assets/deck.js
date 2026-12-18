/* html-deck 실행 코드. 넘김, 단계(beat), 발표자 노트, 전체 장 보기, 표지 그림, 영상, 찍기·점검 모드.
   설정은 <script type="application/json" id="deck-data">에서 읽는다.
   장별 동작은 이 코드보다 앞에 들어가는 deck.js(덱 폴더)에서 window.DECK_HOOKS에 넣는다. */
{
const CFG=JSON.parse(document.getElementById('deck-data').textContent||'{}');
const Q=new URLSearchParams(location.search);
const SHOT=Q.has('shot'),AUDIT=Q.has('audit'),STILL=SHOT||AUDIT;
if(STILL)document.body.classList.add('still');
try{window.lucide&&lucide.createIcons({attrs:{'stroke-width':2}})}catch(e){}
const stage=document.getElementById('stage'),deck=document.getElementById('deck');
const slides=[...stage.querySelectorAll('.slide')];
const hud=document.getElementById('hud'),sec=hud.querySelector('.sec'),pg=hud.querySelector('.pg'),pr=hud.querySelector('.pr'),beamEl=document.getElementById('beam'),ringEl=document.getElementById('ring');
const ui=document.getElementById('ui'),notes=ui.querySelector('.notes'),over=ui.querySelector('.over'),help=ui.querySelector('.help'),toast=ui.querySelector('.toast');
const blobs=[...document.querySelectorAll('#bg .b')];
const Y=CFG.sections||{};
const RM=STILL||matchMedia('(prefers-reduced-motion:reduce)').matches;
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const rgb=n=>css(n+'-rgb').split(/\s+/).map(Number);
const DARK='.cover,.deep,.brandbg,.accentbg';

/* 바탕 빛의 자리 여섯 가지. 장의 data-bg 번호로 고른다 */
const BG=[[[20,20,1],[85,75,1],[70,10,.9],[95,95,.8]],[[80,15,1.1],[10,85,1],[40,60,.8],[5,10,.7]],[[50,-5,1.2],[90,60,.9],[15,70,1],[80,100,.8]],[[5,50,1],[75,30,1.1],[55,95,.9],[100,0,.7]],[[65,85,1.1],[25,10,1],[95,40,.9],[0,100,.8]],[[50,50,1.3],[10,10,.9],[90,90,1],[85,10,.9]]];
const setBg=k=>{const p=BG[k%BG.length];blobs.forEach((b,i)=>{const [x,y,s]=p[i];b.style.transform=`translate(calc(${x}vw - 50%),calc(${y}vh - 50%)) scale(${s})`})};

/* 영상: build가 파일을 <script type="application/octet-stream" id="vid-이름">에 넣는다 */
document.querySelectorAll('video[data-vid]').forEach(v=>{const s=document.getElementById('vid-'+v.dataset.vid);if(!s)return;try{const bin=atob(s.textContent.trim()),u=new Uint8Array(bin.length);for(let i=0;i<bin.length;i++)u[i]=bin.charCodeAt(i);v.src=URL.createObjectURL(new Blob([u],{type:s.dataset.type||'video/mp4'}))}catch(e){}});

/* ── 표지 그림 ── data-art="dotwave|converge|orbits". 색은 테마 변수에서 읽는다 */
const ART={
 /* 점 물결: 한 점에서 퍼지는 물결과 몇 개의 밝은 점. 신호·데이터·연결 */
 dotwave(el,sl){const W=el.clientWidth||1160,H=el.clientHeight||1080,DPR=2,cv=document.createElement('canvas');cv.width=W*DPR;cv.height=H*DPR;el.append(cv);const g=cv.getContext('2d');g.scale(DPR,DPR);
  const fx=W*(+el.dataset.fx||.6),fy=H*(+el.dataset.fy||.5),n=+(el.dataset.hot||6),S=30,cols=Math.ceil(W/S)+1,rows=Math.ceil(H/S)+1;
  const A=rgb('--brand'),B=rgb('--tint'),HOT=rgb(el.dataset.hotColor==='accent'?'--accent':'--warn');
  const hot=[];for(let k=0;k<n;k++){const a=k*2.399+.7,r=5+((k*37)%9);hot.push([Math.round(fx/S+Math.cos(a)*r),Math.round(fy/S+Math.sin(a)*r)])}
  const draw=t=>{g.clearRect(0,0,W,H);for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const x=c*S+(r%2?S/2:0),y=r*S,d=Math.hypot(x-fx,(y-fy)*1.15);
    const w=Math.sin(d/46-t*1.6)*.5+.5,fall=Math.max(0,1-d/760),edge=el.classList.contains('full')?1:Math.min(1,x/420),v=Math.pow(w,3)*fall*edge;if(v<.02)continue;
    const m=i=>Math.round(A[i]+(B[i]-A[i])*v);g.beginPath();g.arc(x,y,1.1+v*4.2,0,7);g.fillStyle=`rgba(${m(0)},${m(1)},${m(2)},${(.18+.8*v).toFixed(3)})`;g.fill()}
   hot.forEach(([c,r],k)=>{const x=c*S+(r%2?S/2:0),y=r*S,p=Math.sin(t*2.2+k*1.7)*.5+.5;g.beginPath();g.arc(x,y,5+p*3,0,7);g.fillStyle=`rgba(${HOT},${(.55+.45*p).toFixed(3)})`;g.fill();g.beginPath();g.arc(x,y,8+p*16,0,7);g.strokeStyle=`rgba(${HOT},${(.35*(1-p)).toFixed(3)})`;g.lineWidth=2;g.stroke()});
   g.beginPath();g.arc(fx,fy,9,0,7);g.fillStyle=`rgb(${B})`;g.fill();g.beginPath();g.arc(fx,fy,22+((t*30)%40),0,7);g.strokeStyle=`rgba(${B},${(.5*(1-((t*30)%40)/40)).toFixed(3)})`;g.lineWidth=2;g.stroke()};
  const st=performance.now();const loop=n=>{if(sl.classList.contains('cur'))draw((n-st)/1000);requestAnimationFrame(loop)};draw(1.2);if(!RM)requestAnimationFrame(loop)},
 /* 한 점으로 모이는 선: 여러 갈래가 하나로. 통합·연계·수렴 */
 converge(el){const W=el.clientWidth||1160,H=el.clientHeight||1080,fx=W*(+el.dataset.fx||.62),fy=H*(+el.dataset.fy||.5),n=+(el.dataset.lines||18),id='cv'+Math.random().toString(36).slice(2,7);
  const LC=css('--tint'),AC=css('--accent'),WN=css('--warn'),BR=css('--brand');let h=`<defs><radialGradient id="${id}o"><stop offset="0" stop-color="#fff"/><stop offset=".4" stop-color="${LC}"/><stop offset="1" stop-color="${LC}" stop-opacity="0"/></radialGradient><filter id="${id}g" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="7"/></filter></defs>`;
  for(let i=0;i<n;i++){const y0=-160+i*(H+320)/(n-1),op=(.1+.25*Math.abs(Math.sin(i*1.7))).toFixed(2);h+=`<path d="M0 ${y0.toFixed(0)} C${(fx*.45).toFixed(0)} ${(y0*.7+fy*.3).toFixed(0)} ${(fx-180).toFixed(0)} ${(fy+(y0-fy)*.12).toFixed(0)} ${fx} ${fy}" fill="none" stroke="${LC}" stroke-opacity="${op}" stroke-width="1.6"/>`}
  const main=`M0 ${H*.8} C${W*.35} ${H*.82} ${fx-W*.3} ${fy+40} ${fx} ${fy}`;
  h+=`<path d="${main}" fill="none" stroke="${WN}" stroke-width="16" stroke-opacity=".35" filter="url(#${id}g)"/><path id="${id}m" d="${main}" fill="none" stroke="${AC}" stroke-width="5" stroke-linecap="round"/>`;
  if(!RM)h+=`<circle r="11" fill="url(#${id}o)"><animateMotion dur="3.2s" repeatCount="indefinite"><mpath href="#${id}m"/></animateMotion></circle><circle r="8" fill="url(#${id}o)"><animateMotion dur="3.2s" begin="1.6s" repeatCount="indefinite"><mpath href="#${id}m"/></animateMotion></circle>`;
  h+=`<circle class="pul" cx="${fx}" cy="${fy}" r="22" style="stroke:#fff"/><circle class="pul" cx="${fx}" cy="${fy}" r="22" style="stroke:#fff;animation-delay:1.4s"/><circle cx="${fx}" cy="${fy}" r="44" fill="none" stroke="#fff" stroke-opacity=".3" stroke-width="2"/><circle cx="${fx}" cy="${fy}" r="22" fill="#fff"/>`;
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">${h}</svg>`;const p=el.querySelector('#'+id+'m'),L=p.getTotalLength();let d='';
  [[.3,WN],[.62,BR],[.85,LC]].forEach(([t,c])=>{const q=p.getPointAtLength(L*t);d+=`<circle cx="${q.x.toFixed(1)}" cy="${q.y.toFixed(1)}" r="13" fill="${c}" stroke="#fff" stroke-width="4"/>`});el.firstChild.insertAdjacentHTML('beforeend',d)},
 /* 궤도: 가운데를 도는 고리와 점. 제품군·생태계·여러 주체 */
 orbits(el){const W=el.clientWidth||1160,H=el.clientHeight||1080,fx=W*(+el.dataset.fx||.6),fy=H*(+el.dataset.fy||.5),n=+(el.dataset.rings||5),LC=css('--tint'),BR=css('--brand'),WN=css('--warn');let h='';
  for(let i=0;i<n;i++){const r=110+i*105,dur=18+i*9,a=(i*67)%360;h+=`<g transform="rotate(-18 ${fx} ${fy})"><ellipse cx="${fx}" cy="${fy}" rx="${r}" ry="${(r*.58).toFixed(0)}" fill="none" stroke="${LC}" stroke-opacity="${(.5-i*.07).toFixed(2)}" stroke-width="1.6" ${i%2?'stroke-dasharray="3 10"':''}/><g>${RM?'':`<animateTransform attributeName="transform" type="rotate" from="${a} ${fx} ${fy}" to="${a+(i%2?-360:360)} ${fx} ${fy}" dur="${dur}s" repeatCount="indefinite"/>`}<circle cx="${fx+r}" cy="${fy}" r="${i===1?13:9}" fill="${i===1?WN:i%2?BR:LC}" stroke="#fff" stroke-width="3" transform="${RM?`rotate(${a} ${fx} ${fy})`:''}"/></g></g>`}
  h+=`<circle class="pul" cx="${fx}" cy="${fy}" r="26" style="stroke:${LC}"/><circle cx="${fx}" cy="${fy}" r="54" fill="${BR}" fill-opacity=".25"/><circle cx="${fx}" cy="${fy}" r="26" fill="#fff"/>`;
  el.innerHTML=`<svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid slice">${h}</svg>`}
};
document.querySelectorAll('[data-art]').forEach(el=>{const f=ART[el.dataset.art];if(f)try{f(el,el.closest('.slide'))}catch(e){console.warn('art',e)}});

/* 낱말 단위로 떠오르는 제목 */
const split=el=>{let i=0;[...el.childNodes].forEach(c=>{if(c.nodeType===3){const f=document.createDocumentFragment();c.textContent.split(/(\s+)/).forEach(p=>{if(!p)return;if(/^\s+$/.test(p)){f.append(p);return}const s=document.createElement('span');s.className='w';s.style.setProperty('--i',i++);s.textContent=p;f.append(s)});c.replaceWith(f)}else if(c.nodeType===1&&c.tagName!=='BR'){c.classList.add('w');c.style.setProperty('--i',i++)}})};
document.querySelectorAll('.rise').forEach(split);

/* 연결선: 장의 data-links='[["#a","#b"],…]'를 .lk svg 안에 곡선으로 긋는다 */
const posIn=(el,root)=>{let x=0,y=0,e=el;while(e&&e!==root){x+=e.offsetLeft;y+=e.offsetTop;e=e.offsetParent}return{x,y,w:el.offsetWidth,h:el.offsetHeight}};
const drawLinks=s=>{const L=s.dataset.links;if(!L)return;const svg=s.querySelector('.lk');if(!svg)return;const host=svg.parentElement;let pairs;try{pairs=JSON.parse(L)}catch(e){return}let h='';pairs.forEach(([a,b])=>{const A=s.querySelector(a),B=s.querySelector(b);if(!A||!B)return;const p=posIn(A,host),q=posIn(B,host);const x1=p.x+p.w,y1=p.y+p.h/2,x2=q.x,y2=q.y+q.h/2,m=(x1+x2)/2;const d=`M${x1} ${y1} C${m} ${y1} ${m} ${y2} ${x2} ${y2}`;h+=`<path class="bgp" d="${d}"/><path class="flowl" d="${d}"/>`});svg.innerHTML=h};

/* 숫자 올라가기: <span class="cnt" data-to="24">24</span> */
const runCnt=s=>{s.querySelectorAll('.cnt').forEach(el=>{const host=el.closest('[data-b]');if(host&&!host.classList.contains('in'))return;if(el.dataset.done)return;el.dataset.done=1;const to=+el.dataset.to;if(RM||!isFinite(to)){return}const dec=(String(el.dataset.to).split('.')[1]||'').length;const t0=performance.now(),D=1300;const tick=t=>{const k=Math.min(1,(t-t0)/D),e=1-Math.pow(1-k,3);el.textContent=(to*e).toFixed(dec);if(k<1)requestAnimationFrame(tick)};el.textContent='0';requestAnimationFrame(tick)})};
const resetCnt=s=>s.querySelectorAll('.cnt').forEach(el=>{delete el.dataset.done});

/* 장별 동작. flow는 기본 제공, 나머지는 덱의 deck.js가 window.DECK_HOOKS에 넣는다 */
const hooks=Object.assign({
 flow(s,b){const sts=[...s.querySelectorAll('.s')],tok=s.querySelector('.tok');if(!tok)return;let last=-1;sts.forEach((e,i)=>{if(+e.dataset.b<=b)last=i});if(last<0){tok.style.left='30px';return}const e=sts[last];tok.style.left=(e.offsetLeft+e.offsetWidth/2)+'px'}
},window.DECK_HOOKS||{});

/* 넘김 엔진 */
const maxB=s=>Math.max(+(s.dataset.beats||0),...[...s.querySelectorAll('[data-b]')].map(e=>+e.dataset.b),0);
let cur=0,beat=0,t0=0,busy=null;
const apply=(s,b)=>{s.querySelectorAll('[data-b]').forEach(e=>e.classList.toggle('in',+e.dataset.b<=b));const h=hooks[s.dataset.hook];if(h)try{h(s,b)}catch(e){console.warn('hook',e)}runCnt(s)};
const vidSet=()=>slides.forEach((s,k)=>s.querySelectorAll('video').forEach(v=>{if(STILL)return;if(k===cur){if(v.paused){try{v.currentTime=0}catch(e){}v.play().catch(()=>{})}}else if(!v.paused)v.pause()}));
const hudSet=()=>{vidSet();const s=slides[cur];let y=Y[s.dataset.y];if(typeof y==='string')y=[y,''];sec.style.opacity=y?1:0;if(y){sec.querySelector('span').textContent=y[0];sec.querySelector('.sw').className='sw'+(y[1]?' '+y[1]:'')}hud.classList.toggle('dark',s.matches(DARK));hud.classList.toggle('off',s.dataset.hud==='off');pg.textContent=String(cur+1).padStart(2,'0')+' / '+slides.length;pr.style.width=((cur+1)/slides.length*100)+'%';if(!notes.hidden)noteSet()};
const noteSet=()=>{const s=slides[cur],a=s.querySelector('.nt'),nx=slides[cur+1],m=notes.querySelector('.meta');notes.querySelector('p').textContent=a?a.textContent.trim():'';const el=t0?Math.floor((Date.now()-t0)/1000):0;m.innerHTML='';[`${cur+1} / ${slides.length} · 단계 ${beat}/${maxB(s)}`,`경과 ${Math.floor(el/60)}:${String(el%60).padStart(2,'0')}`,nx?'다음: '+nx.dataset.t:'마지막 장'].forEach(t=>{const d=document.createElement('div');d.textContent=t;m.append(d)})};
setInterval(()=>{if(!notes.hidden)noteSet()},1000);
const CLS=['out','d-in','d-out','i-in','f-out','b-in','back'];
const fx=(el,c)=>{el.classList.remove('go','back');void el.offsetWidth;el.className='go'+(c?' back':'')};
const go=(i,b=0,anim=true)=>{i=Math.max(0,Math.min(slides.length-1,i));if(!t0&&i)t0=Date.now();const prev=slides[cur],next=slides[i],back=i<cur;
 if(i!==cur){slides.forEach(s=>s.classList.remove(...CLS));prev.classList.remove('cur');resetCnt(prev);next.classList.add('cur');setBg(+(next.dataset.bg||i));
  if(anim&&!RM){prev.classList.add('out');const tr=next.dataset.tr||'depth';
   if(tr==='beam'){next.classList.add('b-in');prev.classList.add('f-out');if(back)next.classList.add('back');fx(beamEl,back)}
   else if(tr==='iris'&&!back){next.classList.add('i-in');prev.classList.add('f-out');fx(ringEl,false)}
   else{next.classList.add('d-in');prev.classList.add('d-out');if(back){next.classList.add('back');prev.classList.add('back')}}
   clearTimeout(busy);busy=setTimeout(()=>{prev.classList.remove(...CLS);next.classList.remove(...CLS)},1050)}}
 else next.classList.add('cur');
 cur=i;beat=b;apply(next,b);hudSet();requestAnimationFrame(()=>drawLinks(next));try{history.replaceState(null,'',location.search+'#'+next.id)}catch(e){}};
const nextB=()=>{const s=slides[cur];if(beat<maxB(s)){beat++;apply(s,beat);hudSet()}else if(cur<slides.length-1)go(cur+1,0)};
const prevB=()=>{const s=slides[cur];if(beat>0){beat--;apply(s,beat);hudSet()}else if(cur>0){const p=slides[cur-1];go(cur-1,maxB(p))}};
window.deck={slides,go,next:nextB,prev:prevB,get index(){return cur},get beat(){return beat}};

const showAll=s=>{s.classList.add('all');s.querySelectorAll('[data-b]').forEach(e=>e.classList.add('in'));const h=hooks[s.dataset.hook];if(h)try{h(s,maxB(s))}catch(e){}s.querySelectorAll('.cnt').forEach(e=>e.textContent=e.dataset.to);drawLinks(s)};
const fit=()=>{const k=STILL?1:Math.min(innerWidth/1920,innerHeight/1080);const list=!STILL&&innerWidth<720&&innerHeight>innerWidth;stage.style.transform=list?'none':`translate(-50%,-50%) scale(${k})`;document.body.classList.toggle('list',list);if(list){document.documentElement.style.setProperty('--k',(innerWidth/1920).toFixed(4));if(!document.querySelector('.lnote'))slides.forEach(s=>{const a=s.querySelector('.nt');if(!a)return;const p=document.createElement('p');p.className='lnote';p.textContent=a.textContent.trim();s.after(p)});slides.forEach(showAll)}};
new ResizeObserver(fit).observe(document.documentElement);fit();

/* 전체 장 보기 */
const buildOver=()=>{over.innerHTML='';slides.forEach((s,i)=>{const b=document.createElement('button');b.type='button';if(i===cur)b.setAttribute('aria-current','true');const th=document.createElement('div');th.className='th';const c=s.cloneNode(true);c.removeAttribute('id');c.classList.remove(...CLS,'cur');c.classList.add('all');c.setAttribute('aria-hidden','true');c.querySelectorAll('[id]').forEach(e=>e.removeAttribute('id'));c.querySelectorAll('button,input,a').forEach(e=>e.tabIndex=-1);c.querySelectorAll('video').forEach(v=>{v.removeAttribute('src');v.preload='none'});c.querySelectorAll('[data-b]').forEach(e=>e.classList.add('in'));c.querySelectorAll('.cnt').forEach(e=>e.textContent=e.dataset.to);const oc=[...s.querySelectorAll('canvas')];c.querySelectorAll('canvas').forEach((cv,k)=>{try{cv.getContext('2d').drawImage(oc[k],0,0)}catch(e){}});th.append(c);const sp=document.createElement('span');sp.textContent=(i+1)+'. '+(s.dataset.t||s.id);b.append(th,sp);b.addEventListener('click',()=>{over.hidden=true;go(i,maxB(s),false)});over.append(b)});requestAnimationFrame(()=>{const w=over.querySelector('.th')?.clientWidth||280;over.querySelectorAll('.th>.slide').forEach(c=>{c.style.transform=`scale(${w/1920})`});const a=over.querySelector('[aria-current]');if(a)a.scrollIntoView({block:'center'})})};
new ResizeObserver(()=>{if(over.hidden)return;const w=over.querySelector('.th')?.clientWidth;if(w)over.querySelectorAll('.th>.slide').forEach(c=>c.style.transform=`scale(${w/1920})`)}).observe(over);

/* 입력 */
const say=t=>{toast.textContent=t;toast.style.opacity=1;clearTimeout(say.t);say.t=setTimeout(()=>toast.style.opacity=0,1800)};
setTimeout(()=>toast.style.opacity=0,3200);
const interactive=e=>e.target.closest('button,input,a,select,textarea,[data-live]');
addEventListener('keydown',e=>{if(e.metaKey||e.ctrlKey||e.altKey)return;const k=e.key;
 if(e.target.matches&&e.target.matches('input,textarea,select')&&/Arrow| |Backspace|Home|End|^.$/.test(k))return;
 if(e.target.closest&&e.target.closest('button')&&(k===' '||k==='Enter'))return;
 if(!over.hidden&&!['Escape','g','G','o','O'].includes(k))return;
 if(['ArrowRight','PageDown',' ','Enter'].includes(k)){e.preventDefault();nextB()}
 else if(['ArrowLeft','PageUp','Backspace'].includes(k)){e.preventDefault();prevB()}
 else if(k==='Home')go(0);else if(k==='End')go(slides.length-1,maxB(slides[slides.length-1]));
 else if(k==='n'||k==='N'){notes.hidden=!notes.hidden;if(!notes.hidden)noteSet()}
 else if(k==='g'||k==='G'||k==='o'||k==='O'){over.hidden=!over.hidden;if(!over.hidden)buildOver()}
 else if(k==='?'||k==='h'||k==='H')help.hidden=!help.hidden;
 else if(k==='f'||k==='F'){try{document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen().catch(()=>say('전체 화면을 열 수 없음'))}catch(err){say('전체 화면을 열 수 없음')}}
 else if(k==='Escape'){over.hidden=true;help.hidden=true}});
deck.addEventListener('click',e=>{if(interactive(e)||document.body.classList.contains('list'))return;(e.clientX<innerWidth*.18?prevB:nextB)()});
let tx0=null;deck.addEventListener('touchstart',e=>{tx0=e.touches[0].clientX},{passive:true});deck.addEventListener('touchend',e=>{if(tx0==null)return;const d=e.changedTouches[0].clientX-tx0;if(Math.abs(d)>50)(d<0?nextB:prevB)();tx0=null},{passive:true});
let idle;addEventListener('mousemove',()=>{document.body.classList.remove('idle');clearTimeout(idle);idle=setTimeout(()=>document.body.classList.add('idle'),2600)});
addEventListener('resize',()=>requestAnimationFrame(()=>drawLinks(slides[cur])));
const unscroll=()=>[document.scrollingElement,deck,stage,...slides].forEach(e=>{if(e){e.scrollTop=0;e.scrollLeft=0}});deck.addEventListener('scroll',unscroll,true);

/* 시작 */
const h0=decodeURIComponent(location.hash.slice(1));const i0=Math.max(0,slides.findIndex(s=>s.id===h0));slides[i0].classList.add('cur');cur=i0;setBg(+(slides[i0].dataset.bg||i0));apply(slides[i0],SHOT?maxB(slides[i0]):0);beat=SHOT?maxB(slides[i0]):0;hudSet();requestAnimationFrame(()=>drawLinks(slides[i0]));
addEventListener('hashchange',()=>{unscroll();const id=decodeURIComponent(location.hash.slice(1));const i=slides.findIndex(s=>s.id===id);if(i>=0&&i!==cur)go(i,0)});
if(document.fonts)document.fonts.ready.then(()=>drawLinks(slides[cur]));
if(SHOT)showAll(slides[cur]);
/* 모아 찍기(?shot&grid=쪽): 한 화면에 아홉 장씩 */
const GRID=+Q.get('grid')||0;if(GRID){document.body.classList.add('grid');slides.forEach((s,i)=>{const on=Math.floor(i/9)===GRID-1;s.style.display=on?'':'none';if(on)showAll(s)})}

/* 점검 모드(?audit): 장마다 넘친 요소와 작은 글자를 재서 #deck-audit에 JSON으로 적는다. deck.py audit가 읽는다 */
if(AUDIT){const run=()=>{const out=[];const SAFE={l:0,t:0,r:1920,b:1080},FOOT=1080-64;
 slides.forEach((s,i)=>{showAll(s);const sr=s.getBoundingClientRect();const issues=[];const seen=new Set();
  const lab=e=>{let t=(e.className&&e.className.baseVal!==undefined?e.className.baseVal:e.className||'').toString().trim().split(/\s+/).slice(0,3).join('.');return e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(t?'.'+t:'')+' "'+(e.textContent||'').trim().replace(/\s+/g,' ').slice(0,28)+'"'};
  s.querySelectorAll('*').forEach(e=>{if(e.closest('.nt,.sheet,.art,.lk,svg')||e.matches('.nt,.sheet,.art'))return;const cs=getComputedStyle(e);if(cs.display==='none'||cs.visibility==='collapse')return;const r=e.getBoundingClientRect();if(!r.width||!r.height)return;
   const x1=r.left-sr.left,y1=r.top-sr.top,x2=r.right-sr.left,y2=r.bottom-sr.top;
   const hasText=[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim());
   const leaf=hasText||e.matches('img,video,canvas,table,.gl,.ic,.pill,.st');
   if(leaf){const d=Math.max(SAFE.l-x1,y1<SAFE.t?SAFE.t-y1:0,x2-SAFE.r,y2-SAFE.b);if(d>1.5){if(![...seen].some(p=>p.contains(e))){seen.add(e);issues.push({type:'outside',px:Math.round(d),el:lab(e)})}}
    else if(hasText&&y2>FOOT+1&&!s.matches('.cover')&&s.dataset.hud!=='off'&&!e.closest('.src')){if(![...seen].some(p=>p.contains(e))){seen.add(e);issues.push({type:'footer',px:Math.round(y2-FOOT),el:lab(e)})}}}
   if(hasText){const fs=parseFloat(cs.fontSize);if(fs<(CFG.minFont||18)-.01)issues.push({type:'small',px:Math.round(fs*10)/10,el:lab(e)});
    if((cs.overflow!=='visible'||cs.overflowY!=='visible')&&e.scrollHeight>e.clientHeight+2&&e.clientHeight>0)issues.push({type:'clipped',px:e.scrollHeight-e.clientHeight,el:lab(e)})}
   if(e.matches('.gl,.grow,.qc')){const kids=[...e.children].filter(c=>!c.matches('.lk,.sheet,.stamp,.arrow-flow')&&getComputedStyle(c).position!=='absolute');kids.forEach(c=>{const cr=c.getBoundingClientRect();if(cr.height&&(cr.bottom>r.bottom+2||cr.right>r.right+2)&&![...seen].some(p=>p.contains(c))){seen.add(c);issues.push({type:'overflow',px:Math.round(Math.max(cr.bottom-r.bottom,cr.right-r.right)),el:lab(c)+' in '+lab(e).split(' ')[0]})}})}});
  s.querySelectorAll('i[data-lucide]').forEach(e=>issues.push({type:'icon',px:0,el:e.dataset.lucide}));
  s.querySelectorAll('img').forEach(e=>{if(e.complete&&!e.naturalWidth)issues.push({type:'image',px:0,el:(e.getAttribute('alt')||'')+' '+(e.getAttribute('src')||'').slice(0,40)})});
  out.push({i:i+1,id:s.id,t:s.dataset.t||'',beats:maxB(s),issues})});
 const el=document.createElement('script');el.type='application/json';el.id='deck-audit';el.textContent=JSON.stringify(out);document.body.append(el)};
 const start=()=>setTimeout(run,700);(document.fonts?document.fonts.ready:Promise.resolve()).then(()=>document.readyState==='complete'?start():addEventListener('load',start))}
}
