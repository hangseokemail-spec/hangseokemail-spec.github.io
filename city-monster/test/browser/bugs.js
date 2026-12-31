const L=require('./lib');const old=()=>{if(!localStorage.getItem('hf-cur')){localStorage.setItem('hf-profiles','["점검"]');localStorage.setItem('hf-cur','"점검"');localStorage.setItem('hf-tut-dodge-점검','1');localStorage.setItem('hf-share-점검','1');localStorage.setItem('hf-dex-점검',JSON.stringify({1:{n:3,first:'2026. 12. 5.',t:{easy:3}},101:{n:1,first:'2026. 12. 5.'}}));localStorage.setItem('hf-clear-점검','{"forest":2}');localStorage.setItem('hf-load-점검','["bomb","ice","arrow"]');
 localStorage.setItem('hf-rankq',JSON.stringify([1,2,3,4,5].map(i=>({name:'점검',score:i*100,kills:1,field:'forest',room:'',diff:'easy'}))))}};
let ok=0,bad=0;const T=(n,c,x)=>{c?ok++:bad++;console.log(c?'통과':'실패',n,x===undefined?'':JSON.stringify(x))};
(async()=>{const b=await L.launch();const api={posts:[],failAt:3};let s=await L.open(b,{init:old,api}),{ev,w,p}=s;
const quiet=()=>ev(()=>{const G=__cm.g();G.nextSpawn=1e13;__cm.mons().slice().forEach(m=>{m.el.remove()});__cm.mons().length=0});
const mk=(id=1,hp=1e5)=>ev(([id,hp])=>{__cm.spawn(id,__cm.sens().h);const e=__cm.mons().at(-1);window._e=e;e.nextMove=e.nextAtk=1e15;e.hp=e.max=hp;e.adv=1;e.advR=0;e.anc.el=__cm.sens().b-90;e.tx=e.ty=e.ox=e.oy=0;e.appr=1;e.apT=0;e.hop=0},[id,hp]);
T('옛 기록 유지',await ev(()=>__cm.prof()==='점검'&&__cm.load().join()==='bomb,ice,arrow,water'),await ev(()=>localStorage.getItem('hf-clear-점검')));
T('못 보낸 점수: 셋째에서 실패하면 3개 남음',await ev(()=>JSON.parse(localStorage.getItem('hf-rankq')).length)===3);
await ev(()=>flushRankQ());await w(300);T('다시 보내면 0개',await ev(()=>JSON.parse(localStorage.getItem('hf-rankq')).length)===0);
await ev(()=>__cm.play('castle'));let first=null;for(let i=0;i<20&&!first;i++){await w(60);first=await ev(()=>{const m=__cm.mons()[0];return m?{d:((m.anc.az-__cm.sens().h+540)%360)-180,t:+(__cm.clock()-__cm.g().start).toFixed(0)}:null})}T('첫 몬스터 20도 안',first&&Math.abs(first.d)<=20,first);
let sec=null;for(let i=0;i<60&&!sec;i++){await w(80);sec=await ev(()=>{const m=__cm.mons()[1];return m?{d:Math.abs(((m.anc.az-__cm.sens().h+540)%360)-180)}:null})}T('둘째는 화면 바로 밖',sec&&sec.d>30&&sec.d<46,sec);
await quiet();
// 끌기
let h0=await ev(()=>__cm.sens().h);await s.drag(300,400,100,400,12);let h1=await ev(()=>__cm.sens().h);T('200px 끌기',((h1-h0+540)%360)-180>30,+(((h1-h0+540)%360)-180).toFixed(1));
const arm=await ev(()=>{const r=document.querySelector('#w0').getBoundingClientRect();return[r.x+40,r.y+40]});
await s.touch('touchStart',[[250,400,1]]);await s.touch('touchMove',[[220,400,1]]);h0=await ev(()=>__cm.sens().h);await s.touch('touchStart',[[220,400,1],[...arm,2]]);await w(60);await s.touch('touchEnd',[[220,400,1]]);await w(40);await s.touch('touchMove',[[180,400,1]]);await s.touch('touchMove',[[130,400,1]]);h1=await ev(()=>__cm.sens().h);await s.touch('touchEnd',[]);T('끌면서 쏴도 계속 돔',((h1-h0+540)%360)-180>9,+(((h1-h0+540)%360)-180).toFixed(1));
await w(900);
await quiet();await mk();await w(200);await ev(()=>__cm.shot(0,{T:6000}));await w(500);const a=await ev(()=>[eshots[0].age,__cm.g().hp]);await p.tap('#pauseB');await w(4000);await p.tap('#resume');await w(300);const a2=await ev(()=>[eshots[0]&&eshots[0].age,__cm.g().hp]);T('멈춘 동안 탄이 안 옴',a2[0]!=null&&a2[0]-a[0]<700&&a2[1]===a[1],[a,a2]);
await ev(()=>clearShots());
// 타격
await quiet();await mk();await w(300);const f=await ev(()=>new Promise(r=>{const o=[];let n=0;__cm.skill('sword');const t=__cm.clock(),hs=__cm.g().hitStop-t;const im=_e.bw;const q=()=>{o.push(getComputedStyle(im).transform);n++<4?requestAnimationFrame(q):r({hs:Math.round(hs),o})};requestAnimationFrame(q)}));T('맞은 순간 멈춤·찌그러짐',f.hs>50&&f.o.some(x=>x!=='none'),f);await s.w(700);
// 급랭 4초 / 독 3배
await quiet();await mk();await w(200);const fz=await ev(()=>{const n=__cm.clock();_e.wet=n+4000;damage(_e,'ice',99);return Math.round(_e.frozen-n)});T('급랭 4초',fz>=3990,fz);
await quiet();await mk();const po=await ev(()=>{_e.sleep=1;_e.sleepT=__cm.clock()+4000;damage(_e,'poison',99);const a=_e.poisonMul;_e.cbT=0;_e.sleep=0;damage(_e,'poison',99);return[a,_e.poisonMul]});T('독 3배는 악몽 때만',po[0]===3&&po[1]===1,po);
// 찾은 콤보 단추
await quiet();await mk();await ev(()=>{combos.flash=1;for(const k in cool)delete cool[k];_e.wet=__cm.clock()+9000;_e.cbT=0});await w(250);T('다음 콤보 단추 빛남',await ev(()=>document.querySelector('#w1').classList.contains('nx')&&!document.querySelector('#k2').classList.contains('nx')));await s.shot('t-nx');
// 빗맞은 불
await quiet();await ev(()=>{for(const k in cool)delete cool[k];__cm.g().hitStop=0;shoot('fire')});await w(560);T('빗맞은 불덩이 반응',await ev(()=>document.querySelectorAll('.scar').length===1&&document.querySelectorAll('.bit').length>5));await s.shot('t-miss');
// 정중앙
await quiet();await mk();await w(300);await ev(()=>{for(const k in cool)delete cool[k];damage(_e,'arrow',1)});await w(90);await s.shot('t-crit');T('정중앙 마름모',await ev(()=>document.querySelectorAll('.dia').length>0));
// 멈춤 중 보스 예약
await quiet();await ev(()=>{const G=__cm.g();G.kills=G.goal-1});await mk(1,1);await w(200);await ev(()=>{delete cool.sword;__cm.skill('sword')});await w(120);await s.shot('t-kill');await p.tap('#pauseB');await w(2500);T('멈춤 중엔 보스 영상이 안 나옴',await ev(()=>!__cm.g().introOn&&__cm.paused()));await p.tap('#resume');await w(1900);T('풀면 보스 영상',await ev(()=>!!__cm.g().introOn));await p.tap('#bSkip');await w(400);T('건너뛰면 보스',await ev(()=>!!__cm.g().boss&&!__cm.paused()));
// 보스 잡고 맞기
await ev(()=>{const B=__cm.g().boss;__cm.g().hp=5;B.actN=2;B.tg=1;B.actT=__cm.clock();B.hp=1;B.ghost=1;__cm.shot(0,{T:500});damage(B,'sword',99);__cm.hurt(50)});await w(600);await s.shot('t-bosskill');await w(1700);T('보스를 잡으면 이김',await ev(()=>!__cm.g().dead&&document.querySelector('#clear').style.display==='flex'));await w(900);await s.shot('t-clear');console.log(JSON.stringify(await s.measure()));
// 재시작 대기시간
await ev(()=>{cool.bolt=1e15;__cm.play('castle')});await w(500);T('새 판에 대기시간 없음',await ev(()=>!__cm.cool().bolt));
// 그만하기
await ev(()=>{__cm.g().score=500});await p.tap('#pauseB');await w(200);await p.tap('#quit');await w(600);T('그만하기는 여기까지!',await ev(()=>document.querySelector('#ovH').textContent==='여기까지!'&&!document.querySelector('#game').classList.contains('dead')));await s.shot('t-quit');await p.tap('#toLobby');await w(300);
// 0점 고급
await ev(()=>{__cm.diff('volcano','hard')});await ev(()=>__cm.play('volcano'));await w(500);T('고급 단추 4',await ev(()=>document.querySelectorAll('#arms .w').length)===4);await ev(()=>{__cm.g().score=0;die()});await w(1700);T('고급 0점 결과창',await ev(()=>document.querySelector('#over').style.display)==='flex');await s.shot('t-zero');await p.tap('#toLobby');await w(300);
await ev(()=>{openLobby();document.querySelector('[data-rec=volcano]').click()});await ev(()=>__cm.play('volcano'));await w(500);T('추천 조합 뒤에도 4칸',await ev(()=>document.querySelectorAll('#arms .w').length)===4);await s.shot('t-hard');console.log(JSON.stringify(await s.measure()));
await ev(()=>endGame());
// 잠긴 무기
await ev(()=>{openLobby();document.querySelector('#armB').click();lab.a='tornado';lab.b='fire';runLab();document.querySelector('#labEq').click()});T('잠긴 무기 못 끼움',await ev(()=>!__cm.load().includes('tornado')));await ev(()=>openHome());
await ev(()=>{window._l=[];for(const t of ['pointerdown','pointerup','pointercancel'])addEventListener(t,e=>_l.push(t+e.pointerId+(e.target.id||e.target.className)),true)});
await ev(()=>__cm.play('sky'));await w(900);const ar=await ev(()=>{const r=document.querySelector('#w0').getBoundingClientRect();return[r.x+40,r.y+40]});await s.touch('touchStart',[[200,400,1]]);await s.touch('touchMove',[[250,400,1]]);await s.touch('touchStart',[[250,400,1],[...ar,2]]);await s.touch('touchEnd',[[...ar,2]]);await w(60);T('비행: 쏴도 조종 유지',await ev(()=>!!joy&&joy.dx>.5),await ev(()=>[joy,!!G,_l,sensorOK,paused]));await s.touch('touchEnd',[]);T('비행: 떼면 멈춤',await ev(()=>joy===null));await w(500);await s.shot('t-sky');await ev(()=>endGame());
// 점프 높이 주사율: 60/120 비교
T('콤보·보스 뒤 오류 0',s.errs.length===0,s.errs);await s.c.close();
// 센서 기기
s=await L.open(b);({ev,w,p}=s);await p.tap('#hmGo');await w(1000);T('처음 온 아이: 누르기 한 번에 시작',await ev(()=>!!__cm.g()&&__cm.prof()==='~guest'));
await ev(async()=>{for(let i=0;i<30;i++){dispatchEvent(new DeviceOrientationEvent('deviceorientation',{alpha:360-i*2,beta:90,gamma:0}));await new Promise(r=>setTimeout(r,10))}});h0=await ev(()=>[__cm.sens().h,sensorOK]);await s.drag(300,400,100,400);h1=await ev(()=>__cm.sens().h);T('센서로 돌고 끌기는 무시',h0[1]&&h0[0]>20&&Math.abs(h1-h0[0])<.01,h0);
await ev(()=>{__cm.g().score=700;__cm.g().kills=3;die()});await w(1700);T('이름 묻기',await ev(()=>document.querySelector('#nmA').classList.contains('on')));T('이름 전에는 점수 안 보냄',s.api.posts.length===0);await s.shot('t-name');
await p.fill('#nmA input','별이');await p.tap('#nmA button');await w(500);await p.tap('#shA .btn');await w(400);T('이름 정하면 기록·점수 옮김',await ev(()=>__cm.prof()==='별이'&&!Object.keys(localStorage).some(k=>k.includes('~guest'))&&JSON.parse(localStorage.getItem('hf-rank'))[0].name==='별이')&&s.api.posts.length===1&&s.api.posts[0].name==='별이',s.api.posts);await s.shot('t-named');
T('오류 0',s.errs.length===0,s.errs);await b.close();console.log('합계',ok,'통과',bad,'실패')})().catch(e=>{console.log('FAIL',e);process.exit(1)})
