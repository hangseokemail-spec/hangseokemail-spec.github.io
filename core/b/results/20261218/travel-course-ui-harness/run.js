const {chromium}=require('playwright');const fs=require('fs'),path=require('path');
const APP=process.env.APP||'/home/user/hangseokemail-spec.github.io/core/travel/app';
const OUT=process.env.OUT||__dirname+'/shots';fs.mkdirSync(OUT,{recursive:true});
const NAMES=['가상 해수욕장','달빛 바다 전망대','몽돌 체험 마을','하늘 정원 수목원','바람개비 언덕','조개 줍기 갯벌','작은 섬 출렁다리','별빛 천문대','파도 소리 카페 거리','옛 성곽 둘레길','아기 펭귄 아쿠아리움','유채꽃 들판','등대 산책로','공룡 발자국 박물관','시장 먹거리 골목','가상 케이블카','숲속 놀이터','해녀 체험장','노을 방파제','도자기 만들기 공방'];
const TITLES=['바다랑 노는 2박 3일','공룡 따라 떠나는 배움 여행','숲과 별을 보는 쉼표 코스','맛있는 시장 한 바퀴와 케이블카','섬과 등대를 잇는 아주 긴 이름의 바닷길 드라이브 코스'];
const AREAS=['가상군 동쪽','가상시 서부','가상군 산골','가상시 구도심','가상 섬 일대'];
let ni=0;const pts={};
const courses=TITLES.map((t,ci)=>{const bl=34.75+ci*0.06,bg=127.85+ci*0.09;
  return {title:t,area:AREAS[ci],why:'아이들이 바다와 모래를 실컷 만지고, 어른은 노을을 보며 쉬는 코스입니다. 이동은 한 번에 40분 안으로 짧게 묶었습니다. 셋째 줄까지 넘어가는지 보려고 조금 길게 씁니다.',tip:'둘째 날은 물때를 보고 갯벌 시간을 정하세요.',cond:{nights:2},
   days:[1,2,3].map(d=>({day:d,title:['도착하고 바다로','하루 종일 놀기','천천히 돌아오기'][d-1],stops:Array.from({length:d===2?4:3},(_,k)=>{const nm=NAMES[(ni++)%NAMES.length]+(ci?' '+(ci+1):'');const la=bl+d*0.025+k*0.012,lo=bg+k*0.03-d*0.01;pts[nm]=[la,lo];
     return {name:nm,note:k===1?'아이가 좋아할 만한 체험이 있고 주차가 쉽습니다. 설명이 길어지면 세 줄에서 잘립니다. 네 번째 줄은 숨겨져야 합니다.':'잠깐 들러 사진 찍기 좋은 곳',lat:la+0.004,lng:lo-0.003}})}))}});
const SET={id:'fake1',region:'가상 남쪽 바다',nights:2,at:Date.now(),courses};
const svg=(n,dark)=>{const h=(n*47)%360;return `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="300"><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="hsl(${h},70%,${dark?35:72}%)"/><stop offset="1" stop-color="hsl(${(h+40)%360},60%,${dark?20:45}%)"/></linearGradient></defs><rect width="400" height="300" fill="url(#g)"/><circle cx="${80+n*13%240}" cy="80" r="34" fill="#fff8" /><path d="M0 220 Q100 ${170+n%40} 200 215 T400 205 V300 H0z" fill="hsl(${(h+180)%360},45%,30%)" opacity=".7"/></svg>`};
(async()=>{
 const b=await chromium.launch();const mode=process.env.MODE||'light';
 const sizes=JSON.parse(process.env.SIZES||'[["ipadL",1366,1024],["ipadP",1024,1366],["phone",390,844]]');
 for(const [nm,w,h] of sizes){
  const ctx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:1,colorScheme:mode==='dark'?'dark':'light',hasTouch:nm==='phone'});
  const pg=await ctx.newPage();const errs=[];pg.on('pageerror',e=>errs.push('pageerror '+e.message));pg.on('console',m=>{if(m.type()==='error')errs.push('console '+m.text())});
  await pg.route('**/*',async r=>{const u=new URL(r.request().url());
   if(u.hostname==='dapi.kakao.com')return r.fulfill({contentType:'application/javascript',body:fs.readFileSync(__dirname+'/fakekakao.js')});
   if(u.hostname==='img.test')return r.fulfill({contentType:'image/svg+xml',body:svg(+u.pathname.replace(/\D/g,'')||1,u.pathname.includes('s'))});
   if(u.hostname!=='travel.test')return r.fulfill({status:404,body:''});
   if(u.pathname==='/'){let x=fs.readFileSync(APP+'/index.html','utf8').replace(/__V__/g,'t').replace('<script src="https://dapi','<script>window.__TRAVEL__={authed:true}</script><script src="https://dapi');return r.fulfill({contentType:'text/html',body:x})}
   if(u.pathname.startsWith('/app/'))return r.fulfill({path:APP+u.pathname.slice(4)});
   if(u.pathname==='/api/store'&&r.request().method()==='GET')return r.fulfill({contentType:'application/json',body:JSON.stringify({docs:{crs_fake1:{json:JSON.stringify(SET)}}})});
   if(u.pathname.startsWith('/api/store'))return r.fulfill({contentType:'application/json',body:'{}'});
   if(u.pathname.startsWith('/api/tool/')){const tool=u.pathname.split('/').pop();const inp=JSON.parse(r.request().postData()||'{}');let j={items:[]};
     await new Promise(z=>setTimeout(z,60));
     if(tool==='kakao_place'){const p=pts[inp.query];j={items:p?[{lat:p[0],lng:p[1],addr:'가상도 가상군'}]:[]}}
     if(tool==='tour_search'){const p=pts[inp.keyword];j={items:p?[{image:'https://img.test/'+(Object.keys(pts).indexOf(inp.keyword)+1)+'.svg',lat:p[0],lng:p[1]}]:[]}}
     if(tool==='kakao_route'){const all=[inp.origin,...(inp.waypoints||[]),inp.destination];const legs=[],paths=[];
       for(let i=0;i<all.length-1;i++){const a=all[i],c=all[i+1];const km=Math.round(Math.hypot(a.lat-c.lat,a.lng-c.lng)*110*1.3*10)/10;legs.push({minutes:Math.round(km*1.6)+4+i*20,km});
         const q=[];for(let s=0;s<=10;s++){const t=s/10;q.push([a.lat+(c.lat-a.lat)*t+Math.sin(t*Math.PI)*0.004,a.lng+(c.lng-a.lng)*t])}paths.push(q)}
       j={legs,paths,minutes:legs.reduce((s,l)=>s+l.minutes,0),km:legs.reduce((s,l)=>s+l.km,0)}}
     if(tool==='tour_near'){j={items:Array.from({length:7},(_,i)=>({id:'s'+i,name:['가상 바다 리조트','솔숲 펜션','달빛 글램핑','한옥 스테이 가람','가상 호텔','파도 풀빌라','별 캠핑장'][i]+' '+Math.round(inp.lat*100%10),lat:inp.lat+0.01*(i-3),lng:inp.lng+0.008*i,image:i%3?'https://img.test/s'+(i+30)+'.svg':'',addr:'가상도 가상군 바닷길 '+i,dist_m:1200*i+500}))}}
     if(tool==='lodging_status'){j={items:[{status:'영업/정상',open:true}]}}
     return r.fulfill({contentType:'application/json',body:JSON.stringify(j)})}
   return r.fulfill({status:404,body:'{}'})});
  await pg.goto('http://travel.test/');await pg.waitForTimeout(800);
  await pg.click('#tools .tb[data-act="rec"]');await pg.waitForTimeout(700);
  await pg.click('#rsaved .chip');await pg.waitForTimeout(2500);
  const chk=async tag=>{await pg.evaluate(()=>{const o=document.querySelector('#rout');o&&o.scrollIntoView({block:'start'})});await pg.waitForTimeout(300);const r=await pg.evaluate(()=>{const o=[];const sb=document.querySelector('#sbody');const W=sb.getBoundingClientRect();
     for(const e of document.querySelectorAll('#rout *')){const r=e.getBoundingClientRect();if(!r.width)continue;
       if(e.scrollWidth>e.clientWidth+1&&getComputedStyle(e).overflowX==='visible'&&!['SPAN','svg'].includes(e.tagName))o.push('넘침 '+e.className+' '+e.scrollWidth+'>'+e.clientWidth)}
     if(sb.scrollWidth>sb.clientWidth+1)o.push('시트 가로 넘침 '+sb.scrollWidth+'>'+sb.clientWidth);return o});console.log(nm,mode,tag,JSON.stringify(r))};
  await chk('course1');if(process.env.INS){await (await pg.$('.cpill[data-ci="1"]')).screenshot({path:OUT+'/pill.png'});console.log(await pg.evaluate(()=>{const e=document.querySelector('.cpill[data-ci="1"] b');const c=getComputedStyle(e);let a=e,q=[];while(a){if(a.style&&a.style.textAlignLast)q.push(a.id||a.className||a.tagName);a=a.parentElement}return q.join(',')+' :: '+[c.letterSpacing,c.textIndent,c.wordSpacing,c.textAlignLast,c.fontFamily,e.getBoundingClientRect().width].join(' ; ')}))}if(0)console.log(await pg.evaluate(()=>[...document.querySelectorAll('.cpill b,.fc .no')].slice(0,3).map(e=>{const c=getComputedStyle(e);return [e.outerHTML.slice(0,120),c.display,c.textAlign,c.width,c.lineHeight,c.padding,c.fontSize].join(' / ')}).join('\n')));
  await pg.screenshot({path:`${OUT}/${nm}-${mode}-course.png`});
  await pg.click('.cpill.all');await pg.waitForTimeout(2000);await chk('all');
  await pg.screenshot({path:`${OUT}/${nm}-${mode}-all.png`});
  await pg.click('.cpill[data-ci="4"]');await pg.waitForTimeout(1800);
  const alt=await pg.$('[data-alt]');if(alt){await alt.click();await pg.waitForTimeout(1500)}
  await chk('alt');await pg.screenshot({path:`${OUT}/${nm}-${mode}-alt.png`});
  const use=await pg.$('[data-use]');if(use){await use.click();await pg.waitForTimeout(1500)}
  await chk('afteruse');
  console.log(nm,'errors',JSON.stringify(errs.slice(0,8)));
  await ctx.close()}
 await b.close()})();
