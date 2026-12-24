// 1번 스테이지의 흐름: 길 → 싸움터 넷 → 약수터 → 보스방. 무리를 다 잡으면 길이 열린다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,$,later,fwd} from './state.js';import {S} from './sound.js';import {ZONES,ROLLS,FALLS,CAVE,SPRING,DOOR,BU,BC,cx,hw,lim} from './level.js';
import {say,shout,shake,heal,flash,num} from './combat.js';import {Mob,mkJar} from './mobs.js';import {Boss,rockFall} from './boss.js';import {ui} from './ui.js';import {HERO} from './moves.js';
// 부적: 싸움터 둘째와 넷째 뒤에 셋 중 하나를 고른다
const svg=p=>`<svg viewBox="0 0 64 64" fill="#fff6e2" stroke="#2a2230" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">${p}</svg>`;
export const CH=[{k:'thunder',h:'',n:'천둥 발걸음',d:'스무 번 연속으로 맞힐 때마다 가까운 넷에게 번개가 내려쳐요',c:'#ffd84d',s:svg('<path d="M36 5 14 36h15l-5 23 26-33H34z"/>')},{k:'bell',h:'',n:'은방울',d:'아슬아슬하게 피하면 둘레의 몬스터가 붕 떠올라요',c:'#a9d6ff',s:svg('<path d="M32 9c12 0 15 10 15 20 0 9 6 13 6 17H11c0-4 6-8 6-17 0-10 3-20 15-20z"/><circle cx="32" cy="53" r="5"/>')},{k:'decoy',h:'',n:'그림자 발',d:'피한 자리에 그림자가 남아 펑 터져요',c:'#b9a8ff',s:svg('<path d="M23 9c8 0 11 9 9 18-1 6-13 6-15 0C15 18 16 9 23 9zM18 34h14c0 8-14 8-14 0zM43 21c7 0 10 8 8 16-1 5-12 5-13 0-2-8-1-16 5-16zM38 44h12c0 8-12 8-12 0z"/>')},
 {k:'twister',h:'gaon',n:'회오리 칼끝',d:'베기 다섯 번째마다 회오리가 앞으로 나아가요',i:1},{k:'feather',h:'gaon',n:'제비 깃털',d:'하늘 가르기 끝에 깃털 여섯 개가 쫓아가 맞혀요',i:0},{k:'quake',h:'woong',n:'땅울림 망치',d:'힘을 모아 내려치면 돌기둥이 앞으로 솟아 나가요',i:1},{k:'magma',h:'woong',n:'불뿜는 산',d:'산 내려찍기 끝에 불기둥이 한 번 더 솟아요',i:0},{k:'foxfire',h:'cho',n:'여우불',d:'불씨가 터질 때마다 작은 불이 튀어 다시 쫓아가요',i:0},{k:'lantern',h:'cho',n:'다섯 등불',d:'등불 띄우기의 등불이 셋에서 다섯으로 늘어요',i:1}];
let jar0=[[8,-1],[31,1],[33,-1],[40,1],[67,-1],[86,1],[111,1],[119,-1],[146,1],[152,1],[152.6,-1]];
let q=[],fz=[],rollT=0,fallT=0,seen={};
export function resetStage(){q=[];fz=[];rollT=0;fallT=.8;seen={};for(const[u,s]of jar0)mkJar(u,s)}
const once=(k,f)=>{if(!seen[k]){seen[k]=1;f()}};
// 무리가 서는 모양: n 가운데 i 번째의 [앞으로 몇 미터, 옆으로 -1에서 1]
const FORM={blob:(i,n)=>{const r=.42*Math.sqrt(i),a=i*2.4;return[4.8+Math.cos(a)*r*1.9,Math.sin(a)*r*.6]},
 front:(i,n)=>[3.6+(i%2)*.7,n>1?i/(n-1)*1.7-.85:0],back:(i,n)=>[7.6,n>1?i/(n-1)*1.3-.65:0],
 left:(i,n)=>[3.8+(i>>1)*1.25,-.82+(i%2)*.32],right:(i,n)=>[3.8+(i>>1)*1.25,.82-(i%2)*.32],
 lanes:(i,n)=>[3+(i>>1)*1.35,i%2?.42:-.42],sides:(i,n)=>[5,i%2?.8:-.8],ring:(i,n)=>[4.5+Math.cos(i/n*6.283)*3,Math.sin(i/n*6.283)*.8]};
function spawn(w,z){const u=-X.me.pos.z,d=u+8.4>z.b-1.2?-1:1;let i=0;for(const[k,n,sz,f,t=0]of w)for(let j=0;j<n;j++,i++){const[a,b]=FORM[f](j,n),uu=clamp(u+d*a,z.a+1.2,z.b-1.2),h=k=='bat'?0:k=='king'?15:5+i*.4,go=()=>{if(G.phase!='fight'&&G.phase!='boss')return;X.foes.push(new Mob(cx(-uu)+b*(hw(-uu)-1),-uu,k,sz,h))};G.left++;t?later(t,go):go()}}
X.onKing=()=>{S.roar();say('왕도톨이가 친구들을 불러요!',2);spawn([['mob',10,.72,'ring']],ZONES[3])};
function enter(i){const z=ZONES[i];G.zone=i;G.phase='fight';G.left=0;q=z.waves.slice();G.hi=-(z.a-.2);G.lo=-(z.b+.6);for(const f of[...X.foes])if(f.kind=='run'){f.on=false;f.remove()}fz=[X.world.fence(z.a-.9),X.world.fence(z.b+1.3)];S.heat(2);S.open();shout(z.n,'#ffd84d');$('#fwd').classList.remove('on');later(.45,()=>next(z))}
function next(z){if(G.mode!='fight'||!q.length)return;spawn(q.shift(),z);G.wave++}
function clear(){const z=ZONES[G.zone];G.phase='walk';G.lo=-999;for(const f of fz)X.world.openFence(f);S.heat(1);later(.75,()=>{if(G.mode!='fight')return;S.open();if(z.gift)X.onCharm();else $('#fwd').classList.add('on')})}
export function pick(){const k=X.me.k,l=CH.filter(c=>!G.charms.has(c.k)),own=l.filter(c=>c.h==k).sort(()=>Math.random()-.5),com=l.filter(c=>!c.h).sort(()=>Math.random()-.5),r=[own[0],...com];return r.filter(Boolean).slice(0,3)}
export function stageUpd(dt){const me=X.me,u=-me.pos.z;S.cave(X.world.k);
 if(G.phase=='fight'){if(q.length&&G.left<=2&&G.wave>0&&!G.nx){G.nx=1;later(.35,()=>{G.nx=0;next(ZONES[G.zone])})}else if(!q.length&&G.left<=0&&!G.nx&&G.wave>0){G.wave=0;clear()}return}
 if(G.phase!='walk')return;
 const z=ZONES[G.zone+1];if(z&&u>z.a+1.6)return enter(G.zone+1);if(z&&u>z.a-6)$('#fwd').classList.remove('on');
 // 내리막에서 굴러 내려오는 도톨이들
 if(u>ROLLS[0]-5&&u<ROLLS[1]-3){once('roll',()=>say('도톨이가 굴러와요! 줄에서 비키거나 쳐서 되돌려요',3));if((rollT-=dt)<=0){rollT=1.22;const lane=clamp(me.pos.x-cx(me.pos.z)+rnd(-1.4,1.4),-2.3,2.3),n=Math.random()<.4?2:1;for(let i=0;i<n;i++){const L=n>1?(i?1.7:-1.7):lane,zz=me.pos.z-17-i*2;X.fx.warn('line',V(cx(me.pos.z-9)+L,0,me.pos.z-10),0,1.15,12,1);const m=new Mob(cx(zz)+L,zz,'run',1.05);m.lane=L;m.spd=10.5;X.foes.push(m)}}}
 if(u>FALLS[0]-3&&u<FALLS[1]+1){once('fall',()=>say('천장에서 바위가 떨어져요! 동그라미에서 벗어나요',3));if((fallT-=dt)<=0){fallT=.62;const c=V(me.pos.x+me.v.x*.75+rnd(-1.6,1.6),0,me.pos.z+me.v.z*.75+rnd(-1.8,1.2));lim(c,.6,true);rockFall(c,1.35)}}
 if(u>CAVE+2)once('cave',()=>shout('굴 속으로','#7ff5ea'));
 if(!X.world.spring.used&&Math.hypot(u-SPRING,me.pos.x-cx(-SPRING))<1.7){X.world.spring.used=true;me.hp=4;heal(1);G.ult=Math.min(1,G.ult+.35);say('약수를 마셨어요. 하트가 가득 찼어요',2.4);X.fx.ring(me.pos,4,'#7ff5ea',.6)}
 if(u>DOOR+2.6)bossIn()}
export function bossIn(){G.phase='boss';G.zone=4;G.hi=-(DOOR+2.4);G.lo=-999;$('#fwd').classList.remove('on');X.world.fence(DOOR+1.6);G.mode='intro';S.heat(3);X.me.v.set(0,0,0);X.me.sk=null;X.me.st='idle';X.me.y=0;$('#ui').classList.add('cine');$('#say').classList.remove('on');const b=X.boss=new Boss;X.foes.push(b);b.far=1;
 later(.35,()=>{S.roar();shake(.9);flash('#b48cff');X.fx.ring(b.pos,11,'#b48cff',.8);X.fx.rocks(b.pos,26,'#8d8a82',9,.3);$('#name').classList.remove('fly');void $('#name').offsetWidth;$('#name').classList.add('fly')});
 later(2.3,()=>{if(G.mode=='intro'){G.mode='fight';$('#ui').classList.remove('cine');say('보랏빛 수정 셋을 깨요. 어디부터 깰까요?',3.4)}});ui()}
