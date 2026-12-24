// 우리 집: 가짜 카메라 + 가짜 물건 인식으로 카메라·숨은 몬스터·센서·흔들기 길 확인
const L=require('./lib');const {chromium}=require('playwright');let ok=0,bad=0;const T=(n,c,x)=>{c?ok++:bad++;console.log(c?'통과':'실패',n,x===undefined?'':JSON.stringify(x))};
(async()=>{const b=await chromium.launch({args:['--use-fake-device-for-media-stream','--use-fake-ui-for-media-stream','--autoplay-policy=no-user-gesture-required']});
const s=await L.open(b,{init:()=>{window.tf={ready:async()=>{},setBackend:async()=>{}};window.cocoSsd={load:async()=>({detect:async v=>[{class:'tv',score:.9,bbox:[v.videoWidth*.3,v.videoHeight*.35,v.videoWidth*.4,v.videoHeight*.25]}]})}}}),{ev,w,p}=s;
await p.route('**/cdn.jsdelivr.net/**',r=>r.fulfill({body:'',contentType:'text/javascript'}));await s.c.grantPermissions(['camera']);await p.tap('[data-f=home].f');await w(200);await p.tap('#hmGo');await w(2500);
T('카메라 화면',await ev(()=>$('cam').videoWidth>0&&getComputedStyle($('cam')).display!=='none'));T('물건 인식 켜짐',await ev(()=>!!model&&detOn),await ev(()=>$('hint').textContent));
let pk=null;for(let i=0;i<40&&!pk;i++){await w(250);pk=await ev(()=>G.peek?G.peek.m.name:mons[0]?'나옴:'+mons[0].m.name:null)}T('TV에서 몬스터가 숨어 나옴',!!pk,pk);await s.shot('home-peek');
await w(4500);T('몬스터가 튀어나옴',await ev(()=>mons.length>0));
await ev(async()=>{for(let i=0;i<30;i++){dispatchEvent(new DeviceOrientationEvent('deviceorientation',{alpha:360-i,beta:90,gamma:0}));await new Promise(r=>setTimeout(r,12))}});T('센서로 방향이 돈다',await ev(()=>sensorOK&&heading>10),await ev(()=>heading));
await ev(()=>{for(const k in cool)delete cool[k];window._n=cool.sword;const e=new Event('devicemotion');Object.assign(e,{});Object.defineProperty(e,'rotationRate',{value:{alpha:400,beta:0,gamma:0}});Object.defineProperty(e,'acceleration',{value:{x:0,y:0,z:0}});dispatchEvent(e)});T('휘두르면 검',await ev(()=>cool.sword>gnow()-100));
await ev(async()=>{for(let i=0;i<6;i++){const e=new Event('devicemotion');Object.defineProperty(e,'rotationRate',{value:{}});Object.defineProperty(e,'acceleration',{value:{x:i%2?18:-18,y:0,z:0}});dispatchEvent(e);await new Promise(r=>setTimeout(r,i?60:600))}});await w(100);
T('흔들면 방패',await ev(()=>G.shield>gnow()),await ev(()=>[G.shield,gnow()]));
await p.tap('#pauseB');const t0=await ev(()=>[G.nextWave-gnow(),$('waveT').textContent]);await w(2500);await p.tap('#resume');const t1=await ev(()=>G.nextWave-gnow());T('멈춘 동안 웨이브 시계도 섬',Math.abs(t0[0]-t1)<300,[t0,t1]);
await ev(()=>{mons.slice().forEach(m=>m.el.remove());mons=[];missFx('fire',200,400)});await w(500);await s.shot('home-prop');T('집에서도 물건 반응',await ev(()=>!!document.querySelector('.prop')));
await ev(()=>{G.kills=G.goal;spawnBoss()});await w(600);await p.tap('#bSkip');await w(800);T('집 보스',await ev(()=>G.boss&&G.boss.max===780));await s.shot('home-boss');await ev(()=>endGame());T('끝나면 카메라 꺼짐',await ev(()=>!stream&&!detOn));T('오류 0',s.errs.length===0,s.errs);await b.close();console.log('합계',ok,'통과',bad,'실패')})().catch(e=>{console.log('FAIL',e);process.exit(1)})
