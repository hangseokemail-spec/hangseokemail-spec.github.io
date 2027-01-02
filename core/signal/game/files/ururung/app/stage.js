// 어느 스테이지나 같은 흐름: 길 → 싸움터 넷 → 약수터 → 보스방. 무리를 다 잡으면 길이 열린다
import {G,X,ENV,envReset,V,rnd,clamp,$,later} from './state.js';import {S} from './sound.js';import {ST,ZONES,SPRING,DOOR,END,cx,hw,balance} from './level.js';
import {say,shout,shake,heal,flash,num} from './combat.js';import {Mob,mkJar,KIND} from './mobs.js';import {ui} from './ui.js';import {HERO} from './moves.js';import {heapsReset,heapsTick} from './heaps.js';import {hazReset,hazClear,hazTick} from './hazards.js';
// 부적: 싸움터 둘째와 넷째 뒤에 셋 중 하나를 고른다. sk 가 있는 것은 그 스킬을 끼웠을 때만 나온다
const svg=p=>`<svg viewBox="0 0 64 64" fill="#fff6e2" stroke="#2a2230" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">${p}</svg>`;
export const CH=[{k:'thunder',h:'',n:'천둥 발걸음',d:'스무 번 연속으로 맞힐 때마다 가까운 넷에게 번개가 내려쳐요',c:'#ffd84d',s:svg('<path d="M36 5 14 36h15l-5 23 26-33H34z"/>')},{k:'bell',h:'',n:'은방울',d:'아슬아슬하게 피하면 둘레의 몬스터가 붕 떠올라요',c:'#a9d6ff',s:svg('<path d="M32 9c12 0 15 10 15 20 0 9 6 13 6 17H11c0-4 6-8 6-17 0-10 3-20 15-20z"/><circle cx="32" cy="53" r="5"/>')},{k:'decoy',h:'',n:'그림자 발',d:'피한 자리에 그림자가 남아 펑 터져요',c:'#b9a8ff',s:svg('<path d="M23 9c8 0 11 9 9 18-1 6-13 6-15 0C15 18 16 9 23 9zM18 34h14c0 8-14 8-14 0zM43 21c7 0 10 8 8 16-1 5-12 5-13 0-2-8-1-16 5-16zM38 44h12c0 8-12 8-12 0z"/>')},
 {k:'cake',lv:2,h:'',n:'든든한 떡',d:'바로 하트 둘, 싸움터를 지날 때마다 하트 하나가 차요',c:'#ffb3c7',s:svg('<path d="M10 40c0-16 10-27 22-27s22 11 22 27z"/><path d="M8 40h48v9H8z"/><circle cx="32" cy="27" r="4"/>')},{k:'drum',lv:6,h:'',n:'메아리 북',d:'3단 연속기를 다 이으면 북소리가 둘레를 쿵 띄워요',c:'#ff9a5a',s:svg('<ellipse cx="32" cy="20" rx="21" ry="9"/><path d="M11 20v22c0 5 9 10 21 10s21-5 21-10V20c0 5-9 9-21 9s-21-4-21-9zM20 29v21M32 30v22M44 29v21"/>')},{k:'sock',lv:14,h:'',n:'빠른 버선',d:'연속기가 훨씬 빨리 돌아와요',c:'#8fe0ff',s:svg('<path d="M22 9h17v24c8 5 15 6 15 13 0 5-4 8-10 8-13 0-24-4-24-15z"/><path d="M22 19h17"/>')},{k:'pouch',lv:22,h:'',n:'별주머니',d:'열 번 연속으로 맞힐 때마다 필살기가 더 차요',c:'#ffe36b',s:svg('<path d="M20 17h24c-2 6 11 14 11 25 0 9-9 13-23 13S9 51 9 42c0-11 13-19 11-25z"/><path d="m32 27 4 7 8 1-6 6 1 8-7-4-7 4 1-8-6-6 8-1z"/>')},
 {k:'twister',h:'gaon',n:'회오리 칼끝',d:'베기 다섯 번째마다 회오리가 앞으로 나아가요',i:1},{k:'feather',sk:0,h:'gaon',n:'제비 깃털',d:'하늘 가르기 끝에 깃털 여섯 개가 쫓아가 맞혀요',i:0},{k:'quake',h:'woong',n:'땅울림 망치',d:'힘을 모아 내려치면 돌기둥이 앞으로 솟아 나가요',i:1},{k:'magma',sk:0,h:'woong',n:'불뿜는 산',d:'산 내려찍기 끝에 불기둥이 한 번 더 솟아요',i:0},{k:'foxfire',h:'cho',n:'여우불',d:'불씨가 터질 때마다 작은 불이 튀어 다시 쫓아가요',i:0},{k:'lantern',sk:1,h:'cho',n:'다섯 등불',d:'등불 띄우기의 등불이 셋에서 다섯으로 늘어요',i:1}];
let q=[],fz=[],seen={};
export function resetStage(){balance();G.nx=G.plus=0;q=[];fz=[];seen={};hazReset();envReset();for(const[u,s]of ST.jars)mkJar(u,s);heapsReset();ST.reset?.()}
const once=(k,f)=>{if(!seen[k]){seen[k]=1;f()}};
// 무리가 서는 모양: n 가운데 i 번째의 [앞으로 몇 미터, 옆으로 -1에서 1]
const FORM={blob:(i,n)=>{const r=.42*Math.sqrt(i),a=i*2.4;return[4.8+Math.cos(a)*r*1.9,Math.sin(a)*r*.6]},
 front:(i,n)=>[3.6+(i%2)*.7,n>1?i/(n-1)*1.7-.85:0],back:(i,n)=>[7.6,n>1?i/(n-1)*1.3-.65:0],
 left:(i,n)=>[3.8+(i>>1)*1.25,-.82+(i%2)*.32],right:(i,n)=>[3.8+(i>>1)*1.25,.82-(i%2)*.32],
 lanes:(i,n)=>[3+(i>>1)*1.35,i%2?.42:-.42],sides:(i,n)=>[5,i%2?.8:-.8],ring:(i,n)=>[4.5+Math.cos(i/n*6.283)*3,Math.sin(i/n*6.283)*.8]};
function spawn(w,z){const u=-X.me.pos.z,d=u+8.4>z.b-1.2?-1:1;let i=0;for(const[k,n,sz,f,t=0]of w)for(let j=0;j<n;j++,i++){const[a,b]=FORM[f](j,n),uu=clamp(u+d*a,z.a+1.2,z.b-1.2),h=KIND[k].fly?0:KIND[k].drop||5+i*.4,go=()=>{if(G.phase!='fight'&&G.phase!='boss')return;X.foes.push(new Mob(cx(-uu)+b*(hw(-uu)-1),-uu,k,sz,h))};G.left++;t?later(t,go):go()}}
X.onKing=m=>ZONES[G.zone]&&ST.king?.(l=>spawn(l,ZONES[G.zone]),m);
function enter(i){const z=ZONES[i];G.zone=i;G.phase='fight';G.left=0;q=((G.df==2?z.hard:G.df==0?z.easy:0)||z.waves).slice();if(G.seen&&i==special()){const b=q[q.length-1],k=ST.kinds.find(k=>KIND[k].big)||ST.kinds.find(k=>KIND[k].heavy);if(k){q[q.length-1]=[...b,[k,1,KIND[k].big?2.1:1.9,'blob',.8]];G.plus=10}later(1.7,()=>{if(G.mode=='fight')shout('이번 주 큰 무리','#ff9ad0')})}X.taste?.(i);G.hi=-(z.a-.2);G.lo=-(z.b+.6);for(const f of[...X.foes])if(f.kind=='run'){f.on=false;f.remove()}fz=[X.world.fence(z.a-.9),X.world.fence(z.b+1.3)];S.heat(2);S.open();shout(z.n,'#ffd84d');ST.enter?.(i);$('#fwd').classList.remove('on');later(.45,()=>next(z))}
function next(z){if(G.mode!='fight'||!q.length)return;spawn(q.shift(),z);G.wave++}
function clear(){const z=ZONES[G.zone];G.phase='walk';G.lo=-999;hazClear();for(const f of fz)X.world.openFence(f);S.heat(1);later(.75,()=>{if(G.mode!='fight')return;S.open();X.palIn?.(G.zone);if(G.charms.has('cake'))heal(1);if(z.gift)X.onCharm();else $('#fwd').classList.add('on')})}
export function pick(){const k=X.me.k,l=CH.filter(c=>!G.charms.has(c.k)&&(c.lv||0)<=(G.lv||1)&&(c.sk==null||(G.eq||[0,1]).includes(c.sk))),own=l.filter(c=>c.h==k).sort(()=>Math.random()-.5),com=l.filter(c=>!c.h).sort(()=>Math.random()-.5),r=[own[0],...com];return r.filter(Boolean).slice(0,G.nCh||3)}
let fwU=0,fwT=0;
export function stageUpd(dt){const me=X.me,u=-me.pos.z;S.cave(ST.look.b?.form=='wall'?X.world.k:ST.look.a.form=='wall'?1:0);ST.upd?.(dt,u,once);heapsTick();
 if(G.phase=='fight'){if(G.left>0&&G.wave>0)hazTick(dt);if(q.length&&G.left<=2&&G.wave>0&&!G.nx){G.nx=1;later(.35,()=>{G.nx=0;next(ZONES[G.zone])})}else if(!q.length&&G.left<=0&&!G.nx&&G.wave>0){G.wave=0;clear()}return}
 if(G.phase!='walk')return;
 const z=ZONES[G.zone+1];if(z&&u>z.a+1.6)return enter(G.zone+1);if(z&&u>z.a-6)$('#fwd').classList.remove('on');
 {const f=$('#fwd');if(Math.abs(u-fwU)>1.5){fwU=u;fwT=0}else if((fwT+=dt)>4&&f.classList.contains('on')){fwT=0;f.classList.remove('on');void f.offsetWidth;f.classList.add('on')}}
 ST.walk?.(u,dt,once);
 if(!X.world.spring.used&&Math.hypot(u-SPRING,me.pos.x-cx(-SPRING))<1.7){X.world.spring.used=true;me.hp=4;heal(1);G.ult=Math.min(1,G.ult+.35);say('약수를 마셨어요. 하트가 가득 찼어요',2.4);X.fx.ring(me.pos,4,'#7ff5ea',.6)}
 if(u>DOOR+2.6)bossIn()}
// 한 번 깬 스테이지에는 매주 다른 싸움터에 우두머리가 하나 더 나온다
const special=()=>(Math.floor((Date.now()+9*36e5)/864e5+3)/7+ST.no|0)%4;
export function bossIn(){if(G.full&&X.me.hp<5){X.me.hp=4;heal(1)}G.phase='boss';G.zone=ZONES.length;G.hi=-(DOOR+2.4);G.lo=-(END-.5);$('#fwd').classList.remove('on');X.world.fence(DOOR+1.6);G.mode='intro';S.heat(3);X.me.v.set(0,0,0);X.me.sk=X.me.buf=null;X.me.armor=0;X.me.st='idle';X.me.y=0;$('#ui').classList.add('cine');$('#say').classList.remove('on');const b=X.boss=ST.boss();$('#name').innerHTML=`<small>${ST.bossName[0]}</small><b class="h">${ST.bossName[1]}</b>`;X.foes.push(b);b.far=1;
 later(.35,()=>{S.roar();shake(.9);flash('#bfeaff');X.fx.ring(b.pos,11,'#bfeaff',.8);X.fx.rocks(b.pos,26,'#8d8a82',9,.3);$('#name').classList.remove('fly');void $('#name').offsetWidth;$('#name').classList.add('fly')});
 later(2.3,()=>{if(G.mode=='intro'){G.mode='fight';$('#ui').classList.remove('cine');later(.5,()=>{$('#name').classList.remove('fly');say(ST.bossSay,3.4)});ST.bossOn?.(b)}});ui()}
