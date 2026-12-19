// 가짜 '사진으로 찾은 여행' 68개 + 원래 여행 3개로 여행 지도 화면 시험 (2026-12-19 B 실행기). 실제 사진·장소·날짜 없음.
const {chromium}=require('playwright');const fs=require('fs');
const APP=process.env.APP||__dirname+'/../../../../travel/app';
const OUT=process.env.OUT||__dirname+'/shots';fs.mkdirSync(OUT,{recursive:true});
const N=+(process.env.N||68);
// 한국 곳곳 가짜 기준점(실제 집·장소 아님) — 한 곳(가상 중부 도시)에 많이 몰리게
const HUBS=[[37.34,127.92,30],[37.55,127.0,8],[35.16,129.06,6],[33.45,126.55,6],[35.82,127.14,5],[36.35,127.38,5],[37.75,128.9,4],[34.8,126.4,4]];
const KINDS=['공원','식당','카페','박물관','해변','시장','숙소',''];
let r=7;const rnd=()=>(r=(r*1103515245+12345)%2147483648)/2147483648;
const pad=n=>String(n).padStart(2,'0');
const W='일월화수목금토';
const trips=[];let hi=0,cnt=0;
for(let hk=0,j=0,guard=0;trips.length<N&&guard<999;guard++){const [la,lo,k]=HUBS[hk];if(++j>=k){j=0;hk=(hk+1)%HUBS.length}
  const y=2019+Math.floor(rnd()*7),m=1+Math.floor(rnd()*12),d=1+Math.floor(rnd()*26),nights=rnd()<.45?0:Math.floor(rnd()*3)+1;
  const start=`${y}-${pad(m)}-${pad(d)}`,dt=new Date(start+'T00:00:00Z');
  const id='auto'+start.replace(/-/g,'')+(j%3?'':'b');if(trips.some(t=>t.id===id))continue;
  const days=[];let total=0;
  for(let n=1;n<=nights+1;n++){const dd=new Date(+dt+(n-1)*864e5);const date=dd.toISOString().slice(0,10);
    const stops=Array.from({length:1+Math.floor(rnd()*4)},(_,q)=>{const c=1+Math.floor(rnd()*40);total+=c;const nm=rnd()<.15?'이름 찾는 중':'가짜 장소 '+(++hi);
      const ph=process.env.PH?Array.from({length:Math.min(6,c)},(_,z)=>`/at/${id}_${n}${q}${z}.webp`):[];
      return {id:`${id}-${n}-${q}`,name:nm,kind:KINDS[hi%KINDS.length],ll:[+(la+(rnd()-.5)*.25).toFixed(5),+(lo+(rnd()-.5)*.3).toFixed(5)],time:`${pad(9+q*2)}:${pad(Math.floor(rnd()*60))}`,ph,n:c,rv:`사진 ${c}장`}});
    days.push({n,date,w:W[dd.getUTCDay()],title:[...new Set(stops.map(s=>s.name))].join(' · ').slice(0,40),stops})}
  const reg=['가상 중부','가상 서울','가상 부산','가상 제주','가상 전주','가상 대전','가상 강릉','가상 목포'][HUBS.findIndex(h=>h[0]===la)];
  const span=nights?`${nights}박 ${nights+1}일`:'당일';const end=days[days.length-1].date;
  trips.push({id,auto:true,album:`https://album.seoks.app/#trip=${id}&from=${start}&to=${end}`,start,end,nights,anchor:[la,lo],count:total,days,
    region:reg,country:'한국',title:`${reg} ${span}`,tag:`${y}.${m} ${reg} ${span}`,season:m<3||m==12?'겨울':m<6?'봄':m<9?'여름':'가을',
    intro:`성장 앨범의 사진 ${total}장으로 찾은 여행입니다. 사진은 같은 서버에 두 번 두지 않으려고 앨범에만 있고, 위 '앨범에서 사진 보기'로 봅니다.`})}
const normal=[0,1,2].map(i=>({id:'fake'+i,start:`2023-0${i+4}-10`,end:`2023-0${i+4}-12`,nights:2,anchor:[[33.38,126.5],[35.1,129.0],[37.7,128.6]][i],region:['가상 섬','가상 항구','가상 산'][i],country:'한국',
  title:['가상 섬 바다 여행','가상 항구 먹거리 여행','가상 산 단풍 여행'][i],tag:['가상섬 2박','가상항구 2박','가상산 2박'][i],season:'봄',intro:'원래 적어 둔 가짜 여행입니다.',cover:`https://img.test/${i+1}.svg`,
  days:[1,2,3].map(n=>({n,date:`2023-0${i+4}-${9+n}`,w:'토',title:'가짜 하루',stops:[0,1].map(q=>({id:`f${i}-${n}-${q}`,name:`원래 장소 ${i}-${n}-${q}`,ll:[[33.38,126.5],[35.1,129.0],[37.7,128.6]][i].map((v,z)=>v+(n*.02+q*.01)*(z?1:-1)),ph:[`https://img.test/${i*9+n*3+q}.svg`]}))}))}));
if(process.env.PH)trips.forEach(t=>{const f=t.days[0].stops[0].ph[0];if(f)t.cover=f});
const SEED=[...normal,...trips];
const BAD=id=>/_\d\d[05]\.webp$/.test(id)||id.includes(trips[5].id);   // 가짜 404: 장소마다 첫·여섯째 장 + 6번째 여행 전부
fs.writeFileSync(OUT+'/../fake-seed.json',JSON.stringify({auto:trips.length,normal:normal.length,stops:SEED.reduce((s,t)=>s+t.days.reduce((a,d)=>a+d.stops.length,0),0)}));
const svg=n=>{const h=(n*47)%360;return `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300"><rect width="400" height="300" fill="hsl(${h},60%,60%)"/></svg>`};
(async()=>{
 const b=await chromium.launch();
 const sizes=JSON.parse(process.env.SIZES||'[["ipadL",1366,1024],["ipadP",1024,1366],["phone",390,844]]');
 for(const [nm,w,h] of sizes){
  const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:1,hasTouch:nm==='phone'});
  const pg=await ctx.newPage();const errs=[];const atBad=[];let atOk=0;pg.on('pageerror',e=>errs.push('pageerror '+e.message));pg.on('console',m=>{if(m.type()==='error'&&!/404|Failed to load/.test(m.text()))errs.push('console '+m.text())});
  await pg.route('**/*',async rq=>{const u=new URL(rq.request().url());
   if(u.hostname==='dapi.kakao.com')return rq.fulfill({contentType:'application/javascript',body:fs.readFileSync(__dirname+'/fakekakao.js')});
   if(u.hostname==='img.test')return rq.fulfill({contentType:'image/svg+xml',body:svg(+u.pathname.replace(/\D/g,'')||1)});
   if(u.hostname!=='travel.test')return rq.fulfill({status:404,body:''});
   if(u.pathname.startsWith('/at/')){if(BAD(u.pathname)){atBad.push(u.pathname);return rq.fulfill({status:404,body:'{}'})}atOk++;return rq.fulfill({contentType:'image/svg+xml',body:svg(u.pathname.length*7)})}
   if(u.pathname==='/'){let x=fs.readFileSync(APP+'/index.html','utf8').replace(/__V__/g,'t').replace('MEMO_MS=20000','MEMO_MS='+(process.env.MEMO_MS||20000)).replace('<script src="https://dapi',`<script>window.__T0=performance.now();window.__TRAVEL__=${JSON.stringify({authed:true,seed:SEED})}</script><script src="https://dapi`);return rq.fulfill({contentType:'text/html',body:x})}
   if(u.pathname.startsWith('/app/'))return rq.fulfill({path:APP+u.pathname.slice(4)});
   if(u.pathname==='/api/store'&&rq.request().method()==='GET')return rq.fulfill({contentType:'application/json',body:'{"docs":{}}'});
   return rq.fulfill({contentType:'application/json',body:'{}'})});
  const t0=Date.now();await pg.goto('http://travel.test/');
  await pg.waitForFunction(()=>document.querySelectorAll('.tp,.cl').length>0,{timeout:15000}).catch(()=>{});const first0=Date.now()-t0;
  let memo=null;if(process.env.PH){const seen=[];for(let k=0;k<14;k++){await pg.waitForTimeout(+(process.env.MEMO_MS||20000)/2);seen.push(await pg.evaluate(()=>{const m=document.querySelector('#memo'),im=m.querySelector('img');return {on:m.classList.contains('on'),src:im.getAttribute('src')||'',ok:im.complete&&im.naturalWidth>0,p:m.querySelector('p').textContent.slice(0,40),vis:getComputedStyle(m).display!=='none'}}))}
    const srcs=seen.filter(x=>x.on&&x.src).map(x=>x.src);const ch=srcs.filter((x,i)=>i&&x!==srcs[i-1]).length;
    memo={visible:seen[seen.length-1].vis,samples:seen.length,shown:srcs.length,changes:ch,distinct:new Set(srcs).size,brokenShown:seen.filter(x=>x.on&&x.src&&!x.ok).length,badShown:srcs.filter(x=>BAD(x)).length,first:seen.find(x=>x.on)};
    await pg.screenshot({path:`${OUT}/${nm}-0-memo.png`})}
  await pg.waitForFunction(()=>document.querySelectorAll('.tp,.cl').length>0,{timeout:15000}).catch(()=>{});
  const first=first0;await pg.waitForTimeout(800);
  const pins=await pg.evaluate(()=>({tp:document.querySelectorAll('.tp').length,cl:document.querySelectorAll('.cl').length,clsum:[...document.querySelectorAll('.cl')].reduce((s,e)=>s+(+e.textContent||0),0),
    maxDelay:Math.max(0,...[...document.querySelectorAll('.tp')].map(e=>parseFloat(e.style.getPropertyValue('--dl'))||0))}));
  // 이름표 겹침(보이는 .tp span끼리)
  const ov=async()=>pg.evaluate(()=>{const R=[...document.querySelectorAll('.tp span,.pl')].filter(e=>e.offsetParent&&getComputedStyle(e).display!=='none').map(e=>e.getBoundingClientRect()).filter(r=>r.width);let o=0;
    for(let i=0;i<R.length;i++)for(let j=i+1;j<R.length;j++){const a=R[i],c=R[j];if(a.left<c.right-2&&c.left<a.right-2&&a.top<c.bottom-2&&c.top<a.bottom-2)o++}return {labels:R.length,overlaps:o}});
  const o1=await ov();await pg.screenshot({path:`${OUT}/${nm}-1-map.png`});
  // 확대(가상 중부 도시)
  const zoom=[];for(let z=0;z<3;z++){const big=await pg.evaluateHandle(()=>[...document.querySelectorAll('.cl')].sort((a,b)=>b.textContent-a.textContent)[0]);const el=big.asElement();if(!el)break;
    const t1=Date.now();await el.click().catch(()=>{});await pg.waitForTimeout(1500);
    const crowd=await pg.evaluate(()=>document.body.classList.contains('sheet')?document.querySelectorAll('#sbody .wl').length:0);
    zoom.push({step:z+1,crowdSheetRows:crowd,ms:Date.now()-t1,tp:await pg.$$eval('.tp',e=>e.length),cl:await pg.$$eval('.cl',e=>e.length),pl:await pg.$$eval('.pl',e=>e.filter(x=>x.style.display!=='none'&&x.offsetParent).length),...(await ov())});
    await pg.screenshot({path:`${OUT}/${nm}-1-zoom${z+1}.png`});if(crowd){await pg.click('#sheet .x2');await pg.waitForTimeout(600);break}}
  // 다녀온 여행 목록
  await pg.click('#tools .tb[data-act="trips"]');await pg.waitForTimeout(900);
  const list=await pg.evaluate(()=>{const sb=document.querySelector('#sbody');return {rows:sb.querySelectorAll('.wl').length,hscroll:sb.scrollWidth>sb.clientWidth+1,h:sb.scrollHeight}});
  await pg.screenshot({path:`${OUT}/${nm}-2-list.png`});
  // 사진 없는 자동 여행 열기
  const aid=trips[process.env.PH?6:5].id;await pg.click(`#sbody [data-open="${aid}"]`);await pg.waitForTimeout(1600);
  const card=await pg.evaluate(()=>{const W=[...document.querySelectorAll('#tabbody .wall img')];return {wallImgs:W.length,wallLoaded:W.filter(i=>i.complete&&i.naturalWidth>0).length,wallBroken:W.filter(i=>i.complete&&!i.naturalWidth&&i.style.display!=='none').length,wallHidden:W.filter(i=>i.style.display==='none').length,heroImg:!!document.querySelector('.hero img'),heroOk:!!(document.querySelector('.hero img')||{}).naturalWidth,...(()=>{const a=document.querySelector('#tabbody a.btn[href*="album.seoks.app"]');const hero=document.querySelector('.hero');const ps=document.querySelector('#pscroll');
    const ar=a&&a.getBoundingClientRect();return {albumBtn:!!a,text:a&&a.textContent,href:a&&a.getAttribute('href'),target:a&&a.target,btnTop:ar&&Math.round(ar.top),viewH:innerHeight,inView:!!ar&&ar.top>=0&&ar.bottom<=innerHeight,
      heroH:hero&&hero.offsetHeight,heroImg:!!(hero&&hero.querySelector('img')),wall:!!document.querySelector('#tabbody .wall'),hscroll:ps&&ps.scrollWidth>ps.clientWidth+1,
      tacks:document.querySelectorAll('.tack').length,dimmed:document.querySelectorAll('.dim').length,photoNote:[...document.querySelectorAll('#tabbody .note')].map(e=>e.textContent).join(' | ').slice(0,200)}})()}});
  await pg.screenshot({path:`${OUT}/${nm}-3-trip.png`});
  const badTrip=await pg.evaluate(async id=>{return id},trips[5].id);
  // 날짜별 탭
  await pg.click('.tabs button[data-tab="days"]').catch(()=>{});await pg.waitForTimeout(700);
  const days=await pg.evaluate(()=>{const b=document.querySelector('#tabbody');const I=[...b.querySelectorAll('.stop .ph img')];return {phLoaded:I.filter(i=>i.complete&&i.naturalWidth>0).length,phBroken:I.filter(i=>i.complete&&!i.naturalWidth&&i.style.display!=='none').length,phHidden:I.filter(i=>i.style.display==='none').length,stops:b.querySelectorAll('.stop').length,ph:b.querySelectorAll('.stop .ph img').length,hscroll:b.scrollWidth>b.clientWidth+1,finding:b.textContent.includes('이름 찾는 중')}});
  await pg.screenshot({path:`${OUT}/${nm}-4-days.png`});
  // 확대 후 이름표 겹침
  await pg.evaluate(()=>{document.querySelector('#panel .x')&&document.querySelector('#panel .x').click()});await pg.waitForTimeout(600);
  const tz=Date.now();await pg.evaluate(()=>{const m=window.__map;});
  console.log(JSON.stringify({size:nm,memo,at:{ok:atOk,bad:atBad.length},firstPinsMs:first,pins,labels0:o1,zoom,list,card,days,errors:errs.slice(0,8)}));
  await ctx.close()}
 await b.close()})();
