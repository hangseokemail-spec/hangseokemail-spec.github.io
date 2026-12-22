#!/usr/bin/env node
// 위아래 잘림·말줄임·머리 흐림 재기 (12/22 석스님 "모든 앱들 레이아웃 조정해서 위 아래 잘리지 않게")
// 쓰는 법: node core/tools/clip_audit.js <앱,…|all|https://주소,…> [L1000,L905,M660]
//   LIVE=1 실제 주소(seoks.app)로 잰다 · SA=1 홈 화면 앱처럼 · SHOT=1 화면 사진 · DARK=1 · MAX=탭 수 · N=줄 수 · OUT=결과 폴더(기본 /tmp/clip_audit)
//   FILL=1 빈자리도 심한 순서로 보인다(12/23 석스님 "화면을 충분히 쓰는 건 모든 앱 동일") — 큰 빈 네모가 10%를 넘으면 사진으로 본다
//   앱 목록은 옆의 clip_apps.json. LIVE 없이 재면 이 저장소를 그 자리에서 띄운다(다른 저장소 앱은 허브 옆 폴더에 있을 때만).
// 기준 화면: L1000 = 아이패드 프로 13형 가로 홈 화면 앱, L905 = 사파리 주소줄이 있을 때, M660 = 휴대폰.
// 읽는 법: 아래잘림·위잘림·말줄임·화면아래·고정칸·막대밑은 고칠 것. 안쪽스크롤은 긴 목록이면 괜찮다.
//   머리흐림 = 화면 맨 위에 폭 90%·높이 10px 넘는 불투명한 fixed/sticky 막대가 없음 → 아이패드 홈 화면 앱에서 iOS가 위쪽을 흐리게 덮는다.
const {chromium}=require('playwright'),fs=require('fs'),path=require('path'),http=require('http');
const HUB=process.env.HUB||path.resolve(__dirname,'../..'),SIDE=path.dirname(HUB),OUT=process.env.OUT||'/tmp/clip_audit',W=process.env.ASSETS||OUT,F=W+'/fonts',LIVE=!!process.env.LIVE;fs.mkdirSync(OUT,{recursive:true});
const VP={L1024:[1366,1024],L1000:[1376,1000],L905:[1366,905],L820:[1180,745],M660:[393,660],M793:[393,793]};
const APPS=JSON.parse(fs.readFileSync(__dirname+'/clip_apps.json'));
const ty={html:'text/html; charset=utf-8',js:'text/javascript',mjs:'text/javascript',css:'text/css',json:'application/json',svg:'image/svg+xml',png:'image/png',webp:'image/webp',jpg:'image/jpeg',woff2:'font/woff2',webmanifest:'application/json'};
const ROOTS={guru13f:1,gyeol:1,nova:1,omok:1,'bioinfo-manual':1,'ai-manual':1,mongle:1,gugutop:1,art:1,beat:1};
const srv=http.createServer((q,r)=>{let p=decodeURIComponent(q.url.split('?')[0]),s=p.split('/')[1];let base=ROOTS[s]?SIDE:HUB;let f=path.join(base,p);if(!f.startsWith(base)){r.writeHead(403);return r.end()}
 try{if(fs.statSync(f).isDirectory())f=path.join(f,'index.html');const b=fs.readFileSync(f);r.writeHead(200,{'content-type':ty[f.split('.').pop()]||'application/octet-stream'});r.end(b)}catch(e){r.writeHead(404);r.end()}});
const cache={};
async function route(rt){let u=rt.request().url();{const m=u.match(/^http:\/\/localhost:\d+\/(seoks|top100)\/([^?]*)/);if(m){u='https://raw.githubusercontent.com/hangseokemail-spec/'+m[1]+'/main/'+(m[2]||'index.html');try{const c=cache[u]||(cache[u]=await rt.fetch({url:u}).then(async x=>({status:x.status(),contentType:ty[u.split('.').pop()]||'text/plain',body:await x.body()})));return rt.fulfill(c)}catch(e){return rt.abort()}}}if(u.startsWith('http://localhost:'))return rt.continue();
 let m;if(m=u.match(/pretendard@v?[\d.]+\/(.+?)(\?.*)?$/)){let f=F+'/x-pretendard-1.3.9.tgz/package/'+m[1];if(!fs.existsSync(f))f=f.replace('.min.css','.css');if(fs.existsSync(f))return rt.fulfill({body:fs.readFileSync(f),contentType:ty[f.split('.').pop()],headers:{'access-control-allow-origin':'*'}})}
 if(m=u.match(/^https:\/\/(?:cdn.jsdelivr.net\/npm|unpkg.com)\/([^?]+)/)){const f=W+'/npm/'+m[1];if(fs.existsSync(f))return rt.fulfill({body:fs.readFileSync(f),contentType:ty[f.split('.').pop()]||'text/plain',headers:{'access-control-allow-origin':'*'}})}
 if(m=u.match(/^https:\/\/cdnjs\.cloudflare\.com\/([^?]+)/)){const f=W+'/npm/cdnjs/'+m[1];if(fs.existsSync(f))return rt.fulfill({body:fs.readFileSync(f),contentType:ty[f.split('.').pop()]||'text/plain',headers:{'access-control-allow-origin':'*'}})}
 if(m=u.match(/^https:\/\/(?:seoks\.app|hangseokemail-spec\.github\.io)\/(.*)$/)){return rt.fulfill({status:302,headers:{location:'http://localhost:'+PORT+'/'+m[1],'access-control-allow-origin':'*'}})}
 if(/fonts\.(googleapis|gstatic)\.com|raw\.githubusercontent\.com\/hangseokemail-spec/.test(u)){try{const c=cache[u]||(cache[u]=await rt.fetch().then(async x=>({status:x.status(),headers:x.headers(),body:await x.body()})));return rt.fulfill(c)}catch(e){}}
 miss.add(u.slice(0,110));return rt.abort()}
const miss=new Set();let PORT;
const measure=()=>{
 const vh=innerHeight,vw=innerWidth,out=[],seen=new Set();const cs=e=>getComputedStyle(e);
 const nm=e=>e.tagName.toLowerCase()+(e.id?'#'+e.id:'')+(typeof e.className==='string'&&e.className.trim()?'.'+e.className.trim().split(/\s+/).slice(0,2).join('.'):'');
 const se=document.scrollingElement,ho=cs(document.documentElement).overflowY,bodyLocked=/hidden|clip/.test(ho==='visible'?cs(document.body).overflowY:ho)&&!document.querySelector('.w1-ov.on,.hx-ov,dialog[open]');
 const push=(k,e,px,t)=>{const id=k+nm(e)+Math.round(e.getBoundingClientRect().top);if(seen.has(id))return;seen.add(id);out.push({k,el:nm(e),px:Math.round(px),t:(t||'').trim().slice(0,40)})};
 const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;const R=document.createRange();
 const done=new Map();
 while(n=w.nextNode()){const s=n.data.trim();if(!s)continue;const p=n.parentElement;if(!p||/^(SCRIPT|STYLE|NOSCRIPT|TEMPLATE|OPTION|TITLE)$/i.test(p.tagName))continue;
  if(p.closest('.folded'))continue; // '모두 보기' 단추가 온전한 줄까지만 보이게 덮는 칸(brief/fold.js)
  if(!p.checkVisibility({opacityProperty:true,visibilityProperty:true}))continue;
  R.selectNodeContents(n);const rs=[...R.getClientRects()].filter(r=>r.width>1&&r.height>1);if(!rs.length)continue;
  const fs_=parseFloat(cs(p).fontSize);let top=Math.min(...rs.map(r=>r.top)),bot=Math.max(...rs.map(r=>r.bottom));
  const pad=Math.max(2,((rs[0].height-fs_)/2));top+=pad;bot-=pad;
  let a=p,pos=null,reach=false,fixed=false,sr=false;
  for(;a&&a!==document.documentElement;a=a.parentElement){const c=cs(a),r=a.getBoundingClientRect();
   if(r.width<=2||r.height<=2&&/hidden|clip/.test(c.overflowY)||c.clip!=='auto'||c.clipPath.includes('inset(50%')||c.clipPath.includes('inset(100%')){sr=true;break}
   if(a!==document.body){if(/auto|scroll/.test(c.overflowY)){ // 위로 못 닿음
     if(top+a.scrollTop<r.top-3)push('위못닿음',a,r.top-top-a.scrollTop,s);reach=true;break}
    if(/hidden|clip/.test(c.overflowY)&&!(pos==='fixed')){const b=r.bottom-parseFloat(c.borderBottomWidth),tt=r.top+parseFloat(c.borderTopWidth);
     if(c.webkitLineClamp!=='none'){if(a.scrollHeight>a.clientHeight+3)push('말줄임',a,a.scrollHeight-a.clientHeight,s);if(bot>b+2)break}
     else if(bot>b+2)push('아래잘림',a,bot-b,s);if(top<tt-2)push('위잘림',a,tt-top,s)}}
   if(c.position==='fixed'){fixed=true;break}
  }
  if(sr||reach)continue;
  if(fixed){if(bot>vh+2)push('고정칸아래',a,bot-vh,s);if(top<-2)push('고정칸위',a,-top,s)}
  else{if(bodyLocked&&bot>vh+2)push('화면아래',p,bot-vh,s);if(top+scrollY<-2)push('화면위',p,-top-scrollY,s)}
 }
 // 안쪽 스크롤 칸
 for(const e of document.querySelectorAll('body *')){const c=cs(e);if(/auto|scroll/.test(c.overflowY)&&e.clientHeight>40&&e.scrollHeight>e.clientHeight+4&&e.checkVisibility({visibilityProperty:true})&&e.tagName!=='TEXTAREA'&&e.tagName!=='SELECT')push('안쪽스크롤',e,e.scrollHeight-e.clientHeight,Math.round(e.clientHeight)+'칸')}
 {const pe=document.createElement('style');pe.textContent='*{pointer-events:auto!important}';document.head.append(pe);let e=document.elementFromPoint(vw/2,4),ok=0;pe.remove();for(;e&&e!==document.documentElement;e=e.parentElement){const c=cs(e),r=e.getBoundingClientRect();if(/fixed|sticky/.test(c.position)&&r.width>=vw*.9-8&&r.height>10){const m=c.backgroundColor.match(/[\d.]+/g)||[];ok=c.backgroundColor.startsWith('rgba')?+m[3]>=.75:!/transparent/.test(c.backgroundColor);break}}if(!ok)out.push({k:'머리흐림',el:'맨 위',px:0,t:''})}
 return {out,page:se.scrollHeight-vh,locked:bodyLocked,title:document.title}};
const under=()=>{ // 끝까지 내렸을 때 고정 막대에 덮이는 글
 const o=[];scrollTo(0,1e7);const bars=[...document.querySelectorAll('body *')].filter(e=>{const c=getComputedStyle(e),r=e.getBoundingClientRect();return c.position==='fixed'&&r.width>innerWidth*.5&&r.height>20&&r.height<innerHeight*.4&&e.checkVisibility({visibilityProperty:true,opacityProperty:true})&&r.bottom>innerHeight-30&&r.top<innerHeight});
 for(const b of bars){const t=b.getBoundingClientRect().top;const w=document.createTreeWalker(document.body,4);let n,R=document.createRange();while(n=w.nextNode()){if(!n.data.trim()||b.contains(n)||!n.parentElement.checkVisibility({visibilityProperty:true})||/SCRIPT|STYLE/.test(n.parentElement.tagName))continue;R.selectNodeContents(n);const r=R.getBoundingClientRect();if(r.width>1&&r.bottom>t+6&&r.top<innerHeight){let a=n.parentElement,f=0;for(;a;a=a.parentElement)if(getComputedStyle(a).position==='fixed')f=1;if(!f){o.push({k:'막대밑',el:b.className||b.id||b.tagName,px:Math.round(r.bottom-t),t:n.data.trim().slice(0,40)});break}}}}
 scrollTo(0,0);return o};
const empty=()=>{ // 빈자리: 글·그림·단추가 닿지 않는 가장 큰 네모(16px 칸)와 맨 아래 빈 높이. 칸 안이 비어도 빈자리로 친다
 const G=16,vw=innerWidth,vh=innerHeight,W=Math.floor(vw/G),H=Math.floor(vh/G),m=new Uint8Array(W*H);let bot=0;
 const put=(r,p)=>{if(r.width<2||r.height<2||r.bottom<=0||r.top>=vh||r.right<=0||r.left>=vw)return;bot=Math.max(bot,Math.min(vh,r.bottom));
  for(let y=Math.max(0,Math.floor((r.top-p)/G));y<Math.min(H,Math.ceil((r.bottom+p)/G));y++)for(let x=Math.max(0,Math.floor((r.left-p)/G));x<Math.min(W,Math.ceil((r.right+p)/G));x++)m[y*W+x]=1};
 const vis=e=>e.checkVisibility({opacityProperty:true,visibilityProperty:true});
 const w=document.createTreeWalker(document.body,4),R=document.createRange();let n;
 while(n=w.nextNode()){if(!n.data.trim()||/SCRIPT|STYLE|TEMPLATE|NOSCRIPT/.test(n.parentElement.tagName)||!vis(n.parentElement))continue;R.selectNodeContents(n);for(const r of R.getClientRects())put(r,10)}
 for(const e of document.querySelectorAll('img,canvas,video,iframe,input,select,textarea,button,svg')){if(!vis(e))continue;const r=e.getBoundingClientRect();if(e.tagName==='IMG'||r.width*r.height<vw*vh*.6)put(r,6)}
 for(const e of document.querySelectorAll('body *')){const c=getComputedStyle(e);if(/url\(/.test(c.backgroundImage)&&vis(e)){const r=e.getBoundingClientRect();if(r.width*r.height<vw*vh*.6)put(r,0)}}
 const h=new Int32Array(W);let B={a:0};
 for(let y=0;y<H;y++){for(let x=0;x<W;x++)h[x]=m[y*W+x]?0:h[x]+1;const st=[];for(let x=0;x<=W;x++){const v=x<W?h[x]:0;let s0=x;while(st.length&&st[st.length-1][1]>=v){const [sx,sh]=st.pop();const a=sh*(x-sx);if(a>B.a)B={a,x:sx*G,y:(y-sh+1)*G,w:(x-sx)*G,h:sh*G};s0=sx}st.push([s0,v])}}
 const full=m.reduce((a,b)=>a+b,0)/m.length;
 return {pct:Math.round(B.a*100/(W*H)),x:B.x,y:B.y,w:B.w,h:B.h,bot:Math.round(vh-bot),ink:Math.round(full*100)}};
const TABS='nav a[href^="#"],nav button,[role=tab],.tabs button,.tabs a[href^="#"],[data-tab]';
const lab=()=>{const T='nav a[href^="#"],nav button,[role=tab],.tabs button,.tabs a[href^="#"],[data-tab]';return [...document.querySelectorAll(T)].filter(e=>e.checkVisibility({visibilityProperty:true})&&!e.disabled&&e.getBoundingClientRect().width>5).map(e=>(e.id||e.dataset.v||e.dataset.tab||e.dataset.p||'')+'|'+e.textContent.trim().replace(/\s+/g,' ').slice(0,22))};
(async()=>{await new Promise(r=>srv.listen(0,r));PORT=srv.address().port;
 const names=process.argv[2]==='all'?Object.keys(APPS):process.argv[2].split(','),vps=(process.argv[3]||'L1024,L905,M660').split(',');
 for(const x of names)if(/^https?:/.test(x))APPS[x]=[x];
 const br=await chromium.launch();const jobs=[];for(const a of names)for(const u of APPS[a])for(const v of vps)jobs.push([a,u,v]);const res=[];
 const work=async()=>{let j;while(j=jobs.shift()){const [a,u,v]=j;const m=v[0]==='M';const cx=await br.newContext({viewport:{width:VP[v][0],height:VP[v][1]},isMobile:m,hasTouch:true,deviceScaleFactor:1,colorScheme:process.env.DARK?'dark':'light',locale:'ko-KR',timezoneId:'Asia/Seoul',serviceWorkers:'block'});if(process.env.SA)await cx.addInitScript(()=>Object.defineProperty(navigator,'standalone',{value:true}));const pg=await cx.newPage();const errs=[];pg.on('pageerror',e=>errs.push(e.message.slice(0,120)));if(!LIVE&&!u.startsWith('http'))await pg.route('**/*',route);
  try{await pg.goto(u.startsWith('http')?u:(LIVE?'https://seoks.app':'http://localhost:'+PORT)+u,{waitUntil:'load',timeout:30000}).catch(()=>{});await pg.waitForTimeout(1800);
   const st=async(name)=>{const r=await pg.evaluate(measure);r.out.push(...await pg.evaluate(under));r.fill=await pg.evaluate(empty);res.push({a,u,v,s:name,...r});if(process.env.SHOT)await pg.screenshot({path:`${OUT}/${a.replace(/\W+/g,'_')}${u.replace(/\W+/g,'_')}-${v}-${name.replace(/[^\w가-힣]+/g,'_')}.png`})};
   await st('첫화면');const seen=new Set();let n=0;const max=+(process.env.MAX||14);
   for(let d=0;d<max*2&&n<max;d++){const L=await pg.evaluate(lab);const t=L.findLastIndex(x=>!seen.has(x));if(t<0)break;seen.add(L[t]);const key=L[t];
    const ok=await pg.evaluate(k=>{const T='nav a[href^="#"],nav button,[role=tab],.tabs button,.tabs a[href^="#"],[data-tab]';const e=[...document.querySelectorAll(T)].find(e=>e.checkVisibility({visibilityProperty:true})&&(e.id||e.dataset.v||e.dataset.tab||e.dataset.p||'')+'|'+e.textContent.trim().replace(/\s+/g,' ').slice(0,22)===k);if(!e)return 0;e.click();return 1},key).catch(()=>0);if(!ok)continue;n++;await pg.waitForTimeout(+(process.env.WAIT||700));await st(key)}
  }catch(e){res.push({a,u,v,s:'오류',out:[],err:e.message.slice(0,200)})}
  if(errs.length)res.push({a,u,v,s:'JS오류',out:[],err:[...new Set(errs)].join(' / ')});await cx.close()}};
 await Promise.all([1,2,3,4,5,6].map(work));await br.close();srv.close();
 fs.writeFileSync(OUT+'/res-'+names[0].replace(/\W+/g,'_')+(names.length>1?'+':'')+'.json',JSON.stringify(res));
 for(const a of names){console.log('\n### '+a);for(const r of res.filter(r=>r.a===a)){if(r.err){console.log(' ',r.u,r.v,r.s,r.err);continue}
  if(!process.env.Q||r.out.length)console.log(' ',r.u,r.v,'['+r.s+']','쪽+'+r.page+(r.locked?' 잠김':''),r.out.length?'':'깨끗');for(const o of r.out.slice(0,+(process.env.N||8)))console.log('      ',o.k,o.el,o.px+'px',o.t)}}
 if(process.env.FILL){console.log('\n빈자리 심한 순서 (가장 큰 빈 네모 %, 자리, 맨 아래 빈 높이, 찬 비율)');for(const r of res.filter(r=>r.fill).sort((a,b)=>b.fill.pct-a.fill.pct)){const f=r.fill;console.log(String(f.pct).padStart(3)+'%',r.a,r.u,r.v,'['+r.s+']',`${f.w}×${f.h} @${f.x},${f.y}`,'아래 '+f.bot,'참 '+f.ink+'%')}}
 console.log('\n못 받은 것',[...miss].slice(0,25).join('\n'));process.exit(0)})();
