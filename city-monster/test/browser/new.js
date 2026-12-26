// 새로 넣은 것: 점수판 켜기, 때 맞춘 콤보, 전장 물건, 보스 세 막
const L=require('./lib');let ok=0,bad=0;const T=(n,c,x)=>{c?ok++:bad++;console.log(c?'통과':'실패',n,x===undefined?'':JSON.stringify(x))};
const old=()=>{if(!localStorage.getItem('hf-cur')){localStorage.setItem('hf-profiles','["점검","둘째"]');localStorage.setItem('hf-cur','"점검"');localStorage.setItem('hf-tut-dodge-점검','1');localStorage.setItem('hf-rank','[{"name":"점검","score":9999,"kills":9,"field":"forest","room":"","diff":"easy","date":"x"}]');localStorage.setItem('hf-rankq','[{"name":"점검","score":100,"kills":1,"field":"forest","room":"","diff":"easy"},{"name":"둘째","score":200,"kills":1,"field":"forest","room":"","diff":"easy"}]')}};
(async()=>{const b=await L.launch(),api={posts:[]};let s=await L.open(b,{init:old,api}),{ev,w,p}=s;
T('켜기 전에는 옛 대기 점수도 안 보냄',api.posts.length===0);
const fin=async()=>{await ev(()=>__cm.play('forest'));await w(400);await ev(()=>{G.score=500;G.kills=2;die(1)});await w(700)};
await fin();T('첫 점수 뒤 묻기',await ev(()=>$('shA').classList.contains('on')&&!$('nmA').classList.contains('on')));T('묻는 동안 안 보냄',api.posts.length===0);console.log(JSON.stringify(await s.measure()));await s.shot('n-share-ask');
await p.tap('#shA .ghost');await w(200);await p.tap('#toLobby');await fin();T('끄면 다시 안 묻고 안 보냄',await ev(()=>!$('shA').classList.contains('on'))&&api.posts.length===0);T('이 폰 기록은 남음',await ev(()=>ranks.length===3&&ranks[0].score===9999));
await p.tap('#toLobby');await w(200);await p.tap('#hmMore');await w(200);await p.tap('#rankB');await w(400);await s.shot('n-rank');console.log(JSON.stringify(await s.measure()));await p.tap('#shT');await w(500);T('랭킹에서 켜도 그동안의 기록은 안 보냄, 다른 사람 것은 남음',api.posts.length===0&&await ev(()=>ld('hf-rankq',[]).length===1&&ld('hf-rankq',[])[0].name==='둘째'),api.posts.length);
await ev(()=>openHome());const n0=api.posts.length;await fin();await w(200);T('켠 뒤 새 점수 보냄',api.posts.length===n0+1);await ev(()=>endGame());
// 때 맞춘 콤보
await ev(()=>__cm.play('forest'));await w(1300);T('그만한 뒤 새 판이 어둡지 않음',await ev(()=>getComputedStyle($('world')).filter)==='none');const quiet=()=>ev(()=>{G.nextSpawn=1e13;mons.slice().forEach(m=>m.el.remove());mons=[]});await quiet();
const mk=()=>ev(()=>{spawn(byId(1),{kind:'dir',az:camH(),el:beta-90});const e=mons.at(-1);window._e=e;e.nextMove=e.nextAtk=1e15;e.hp=e.max=1e5;e.adv=1;e.advR=0;e.tx=e.ty=e.ox=e.oy=0});
await mk();await ev(()=>{combos={};G.big=0;_e.wet=gnow()+4000;damage(_e,'ice',99)});T('처음 찾은 콤보는 크게',await ev(()=>G.big)===1);await w(1500);
await ev(()=>{_e.wet=gnow()+4000;_e.cbT=0;damage(_e,'ice',99)});T('난타 콤보는 큰 칭찬 없음',await ev(()=>G.big===1&&G.med.combo===2));await w(1500);
await ev(()=>{_e.wet=gnow()+700;_e.frozen=0;_e.cbT=0});await w(120);T('고리가 노랗게',await ev(()=>_e.el.classList.contains('late')));await s.shot('n-late');await ev(()=>damage(_e,'ice',99));T('때 맞추면 딱!',await ev(()=>G.big)===2);await w(800);await s.shot('n-just');
// 레이저
await quiet();await mk();await ev(()=>{_e.anc.el=-13});await w(150);const h=await ev(()=>{const a=_e.hp;G.hitStop=0;shoot('laser');return[a,_e.hp]});await w(150);await s.shot('n-laser');await w(400);T('레이저는 모았다 쏨',h[0]===h[1]&&await ev(()=>_e.hp<1e5));
// 회오리
await quiet();await mk();await ev(()=>{_e.anc.az=(camH()+14)%360});await w(100);await ev(()=>{G.hitStop=0;impact('tornado',innerWidth/2,innerHeight/2)});await w(800);T('회오리가 조준점으로 끌어옴',Math.abs(await ev(()=>_e.sx-innerWidth/2))<30,await ev(()=>_e.sx));
// 보스 막
await quiet();await ev(()=>{G.kills=G.goal;spawnBoss()});await w(500);await p.tap('#bSkip');await w(1200);const b1=await ev(()=>{const B=G.boss;G.hp=50;B.ghost=1;enemyShot(B,0,{T:3000});damage(B,'bomb',99);loseHp(B,5000);return[B.hp/B.max]});await w(450);await s.shot('n-stagger');T('한 번에 한 막까지만, 비틀 + 탄 사라짐 + 회복',Math.abs(b1[0]-2/3)<.01&&await ev(()=>G.boss.actN===1&&eshots.length===0&&G.hp>=60&&G.boss.stun>0),b1);
await ev(()=>endGame());
// 물건 전부
for(const f of['castle','forest','space','volcano','cave','snow','sky']){await ev(f=>__cm.play(f),f);await w(700);await ev(()=>{G.nextSpawn=1e13;G.hp=1e9;const W=innerWidth,H=innerHeight;if(G.field==='sky'){let i=0;for(const y of[30,0,-30]){F3.py=y;missFx('fire',W*(.2+.3*i),H*(.3+.2*i));i++}}else{missFx('fire',W*.22,H*.3);missFx('fire',W*.5,H*.5);missFx('fire',W*.8,H*.68)}});await ev(()=>$('toast').style.display='none');await w(560);await s.shot('prop-'+f);await ev(()=>endGame())}
T('물건 21가지 기억',await ev(()=>Object.keys(ld('hf-prop-점검',{})).length)===21);await w(1500);T('업적',await ev(()=>!!achGot.prop5));
await p.tap('#hmMore');await w(200);await p.tap('#armB');await w(300);await s.shot('n-arm');console.log(JSON.stringify(await s.measure()));
T('오류 0',s.errs.length===0,s.errs);await b.close();console.log('합계',ok,'통과',bad,'실패')})().catch(e=>{console.log('FAIL',e);process.exit(1)})
