// 여행 패널(핀 누른 화면) 가짜 자료 시험 — 12/20 B. 가족 자료 없음: 이름·사진·날짜 모두 가짜.
const {chromium}=require('playwright');const fs=require('fs');
const R=require('path').resolve(__dirname,'../../../../..'),H=R+'/core/b/results/20261218/travel-course-ui-harness';
const APP=process.env.APP||R+'/core/travel/app';
const OUT=process.env.OUT||__dirname+'/shots';fs.mkdirSync(OUT,{recursive:true});
const img=n=>'https://img.test/'+n+'.svg';
const st=(id,name,kind,ll,o={})=>({id,name,kind,ll,...o});
const blog={id:'f1',title:'바다랑 노는 2박 3일',tag:'여름 바다',stamp:'여름',start:'2025-07-20',end:'2025-07-22',nights:2,region:'가상군 동쪽',anchor:[34.8,127.9],
 intro:'아이들이 바다와 모래를 실컷 만지고, 어른은 노을을 보며 쉬었다. 이동은 한 번에 40분 안으로 짧게 묶었다. 둘째 날은 물때가 맞아 갯벌에서 조개를 한 바구니 주웠다. 셋째 줄까지 넘어가는지 보려고 조금 길게 쓴다.',
 kidTop:['a2','b3','c1'],regret:'케이블카 줄이 길어 노을을 놓쳤다.',lessons:['물때 먼저 보기','오전에 케이블카'],
 days:[{n:1,date:'2025-07-20',w:'일',title:'도착하고 바다로',stops:[st('a1','가상 해수욕장','바다',[34.80,127.90],{time:'11:00',stars:4.5,rv:'모래가 고와 아이들이 한참 놀았다.',ph:[img(1),img(2),img(3)],tips:['파라솔 대여']}),st('a2','달빛 바다 전망대','전망',[34.81,127.93],{drive:15,ph:[img(4),img(5)]}),st('a3','파도 소리 펜션','숙소',[34.82,127.95],{drive:10,ph:[img(6)]})]},
  {n:2,date:'2025-07-21',w:'월',title:'하루 종일 놀기',stops:[st('b1','조개 줍기 갯벌','체험',[34.84,127.97],{drive:20,stars:5,rv:'물 빠진 갯벌이 끝없이 넓었다.',ph:[img(7),img(8),img(9),img(10)]}),st('b2','시장 먹거리 골목','먹거리',[34.85,128.0],{drive:25,ph:[img(11)]}),st('b3','아기 펭귄 아쿠아리움','실내',[34.86,128.02],{drive:12,ph:[img(12),img(13)]}),st('b4','노을 방파제','바다',[34.87,128.03],{drive:8,ph:[img(14)]})]},
  {n:3,date:'2025-07-22',w:'화',title:'천천히 돌아오기',stops:[st('c1','가상 케이블카','전망',[34.88,128.05],{drive:18,ph:[img(15),img(16)]}),st('c2','공룡 발자국 박물관','실내',[34.9,128.08],{drive:30,ph:[img(17)]})]}]};
const album={id:'albX',auto:true,album:'https://album.test/#t=x',title:'가상시 1박 2일',start:'2025-10-03',end:'2025-10-04',nights:1,region:'가상시 서부',anchor:[35.1,128.4],count:48,
 intro:'성장 앨범의 사진 48장으로 찾은 여행입니다.',cover:img(21),
 days:[{n:1,date:'2025-10-03',w:'금',title:'',stops:[st('b1_0','','',[35.1,128.4],{time:'10:12',ph:[img(21),img(22),img(23),img(24)]}),st('b1_1','','',[35.11,128.43],{time:'14:40',ph:[img(25),img(26),img(27)]})]},
  {n:2,date:'2025-10-04',w:'토',title:'',stops:[st('b2_0','','',[35.12,128.45],{time:'09:30',ph:[img(28),img(29),img(30),img(31)]}),st('b2_1','','',[35.13,128.47],{time:'13:05',ph:[img(32),img(33)]})]}]};
/* 사진 0·1·2·3·4장, 긴 이름, 빈 소개 — TRIPS=p0,p1,p2,p3,p4 */
const few=[0,1,2,3,4].map(k=>({id:'p'+k,title:k===4?'아주 길게 이름 붙인 가상의 가족 여행 이야기':'가상 나들이 '+k,start:'2025-05-0'+(k+1),end:'2025-05-0'+(k+1),nights:0,region:'가상군',anchor:[36+k/5,127],intro:k%2?'짧은 소개 한 줄.':'',
 days:[{n:1,date:'2025-05-0'+(k+1),w:'목',title:'',stops:[st('p'+k+'a','가상 공원','',[36+k/5,127],{ph:k?[img(40+k)]:[]}),st('p'+k+'b','이름이 아주 긴 가상 어린이 과학 체험 전시관','실내',[36.05+k/5,127.05],{ph:[...Array(Math.max(0,k-1))].map((_,i)=>img(50+k*4+i))})]}]}));
const svg=n=>{const h=(n*47)%360;return `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="${n%3?300:500}"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="hsl(${h},70%,72%)"/><stop offset="1" stop-color="hsl(${(h+40)%360},60%,45%)"/></linearGradient></defs><rect width="400" height="500" fill="url(#g)"/><circle cx="${80+n*13%240}" cy="80" r="34" fill="#fff8"/><path d="M0 220 Q100 ${170+n%40} 200 215 T400 205 V500 H0z" fill="hsl(${(h+180)%360},45%,30%)" opacity=".7"/></svg>`};
(async()=>{const b=await chromium.launch();
 const sizes=JSON.parse(process.env.SIZES||'[["ipadL",1366,1024],["ipadP",1024,1366],["phone",390,844]]');
 const trips=(process.env.TRIPS||'f1,albX').split(',');
 for(const [nm,w,h] of sizes){const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:1,colorScheme:process.env.DARK?'dark':'light',hasTouch:nm==='phone'});
  const pg=await ctx.newPage();const errs=[];pg.on('pageerror',e=>errs.push('pageerror '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('console '+m.text())});
  await pg.route('**/*',async r=>{const u=new URL(r.request().url());
   if(u.hostname==='dapi.kakao.com')return r.fulfill({contentType:'application/javascript',body:fs.readFileSync(H+'/fakekakao.js')});
   if(u.hostname==='img.test')return r.fulfill({contentType:'image/svg+xml',body:svg(+u.pathname.replace(/\D/g,'')||1)});
   if(u.hostname!=='travel.test')return r.fulfill({status:404,body:''});
   if(u.pathname==='/'){let x=fs.readFileSync(APP+'/index.html','utf8').replace(/__V__/g,'t').replace('function openTrip(','window.__ot=openTrip;function openTrip(').replace('<script src="https://dapi','<script>window.__TRAVEL__={authed:true,seed:'+JSON.stringify([blog,album,...few])+'}</script><script src="https://dapi');return r.fulfill({contentType:'text/html',body:x})}
   if(u.pathname.startsWith('/app/'))return r.fulfill({path:APP+u.pathname.slice(4)});
   if(u.pathname.startsWith('/api/store')&&r.request().method()==='GET')return r.fulfill({contentType:'application/json',body:'{"docs":{}}'});
   return r.fulfill({contentType:'application/json',body:'{}'})});
  await pg.goto('http://travel.test/');await pg.waitForTimeout(900);if(process.env.DBG)console.log(errs);
  for(const id of trips){for(const tab of (process.env.TABS||'over,days').split(',')){
   await pg.evaluate(([id,tab])=>__ot(id,tab),[id,tab]);await pg.waitForTimeout(1300);
   const o=await pg.evaluate(()=>{const p=document.querySelector('#pscroll');const out=[];if(p.scrollWidth>p.clientWidth+1)out.push('가로 넘침 '+p.scrollWidth+'>'+p.clientWidth);
     const nos=[...document.querySelectorAll('#pscroll .no')].map(e=>e.textContent.trim());if(nos.length&&new Set(nos).size!==nos.length)out.push('번호 겹침 '+nos.join(','));
     if(/비용/.test(p.innerText))out.push('비용 글자 남음');
     const ss=[...p.querySelectorAll('.mo img,.allph img')].map(i=>i.src);if(new Set(ss).size!==ss.length)out.push('사진 반복');
     const sm=[...p.querySelectorAll('button,a,summary,input,h5[data-fly]')].filter(e=>{const r=e.getBoundingClientRect();return r.width&&(r.width<43.5||r.height<43.5)&&getComputedStyle(e).pointerEvents!=='none'}).map(e=>(e.className||e.tagName)+Math.round(e.getBoundingClientRect().width)+'x'+Math.round(e.getBoundingClientRect().height));if(sm.length)out.push('44px 미만 '+[...new Set(sm)].join(' '));
     const xb=document.querySelector('#panel .x').getBoundingClientRect(),hit=[...p.querySelectorAll('.ptx *,.stamp,.tabs button')].some(e=>{const r=e.tagName==='H2'||e.tagName==='P'||e.tagName==='SMALL'?(()=>{const g=document.createRange();g.selectNodeContents(e);return g.getBoundingClientRect()})():e.getBoundingClientRect();return r.width&&r.right>xb.left&&r.left<xb.right&&r.bottom>xb.top&&r.top<xb.bottom});if(hit)out.push('닫기와 겹침');
     const bad=[...document.querySelectorAll('#pscroll img')].filter(i=>i.complete&&!i.naturalWidth&&i.offsetParent).length;if(bad)out.push('깨진 그림 '+bad);
     return {out,nos:nos.join(',')}});
   console.log(nm,id,tab,JSON.stringify(o));
   await pg.screenshot({path:`${OUT}/${nm}-${id}-${tab}.png`});
   if(process.env.FULL){await pg.evaluate(()=>document.querySelector('#pscroll').scrollTo(0,1e5));await pg.waitForTimeout(300);await pg.screenshot({path:`${OUT}/${nm}-${id}-${tab}-end.png`})}
  }}
  /* CLICK=1 — 눌러 보는 시험(확대·전부·접기·별점·순서→날짜별·더보기·닫기) */
  if(process.env.CLICK){const q=f=>pg.evaluate(f),w=n=>pg.waitForTimeout(n),C=[];
   await q(()=>__ot('f1','over'));await w(1300);
   await pg.click('#panel .m0');C.push('확대 '+await q(()=>document.querySelector('#lb').classList.contains('on')));await pg.click('#lb');
   await pg.click('.m3more');await w(200);C.push('전부 '+await q(()=>document.querySelectorAll('.mo img,.allph img').length)+'장');
   await pg.screenshot({path:`${OUT}/${nm}-click-all.png`});await pg.click('[data-allph]');C.push('접기 '+await q(()=>!document.querySelector('.allph')));
   await pg.click('.fam .who b');await w(100);await pg.click('.fm.open [data-star$=":dad"][data-v="4"]');C.push('별 '+await q(()=>document.querySelectorAll('.fm.open .stars .on').length));
   await pg.screenshot({path:`${OUT}/${nm}-click-fam.png`});
   await pg.click('.rs[data-go="b1"]');await w(1600);C.push('순서→ '+await q(()=>{const e=document.querySelector('.stop.sel'),h=document.querySelector('.phead').getBoundingClientRect();return document.querySelector('.tabs .on').textContent+' '+e.id+' 머리 아래 '+Math.round(e.getBoundingClientRect().top-h.bottom)}));
   await pg.click('.stop.sel .more3 summary');await w(200);await pg.screenshot({path:`${OUT}/${nm}-click-go.png`});
   await pg.click('#panel .x');C.push('닫힘 '+await q(()=>!document.body.classList.contains('open')));console.log(nm,'누르기',C.join(' · '))}
  const pinNos=await pg.evaluate(()=>[...document.querySelectorAll('.tack b')].map(e=>e.textContent).join(','));console.log(nm,'지도 핀',pinNos);
  console.log(nm,'errors',JSON.stringify(errs.slice(0,6)));await ctx.close()}
 await b.close()})();
