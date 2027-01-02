// 레벨에 따라 달라지는 것: 갈래, 부적, 칼바람 빛깔, 발자국, 길동무. 때리는 힘은 레벨로 오르지 않는다(순위가 공평하게)
import * as THREE from 'three';
import {G,X,V,rnd,later} from './state.js';import {S} from './sound.js';import {TEAM,LEARN,knows,blank,apply,level} from './xp.js';import {LS,Net} from './net.js';import {PATHS} from './paths.js';import {ST} from './level.js';import {say,shout} from './combat.js';import {HERO} from './moves.js';
export const BR=[4,8,12,16];
export const COL=[[1,'처음 빛깔',null],[3,'살구','#ffb27a'],[9,'연두','#c8ff5a'],[17,'하늘','#7ab8ff'],[23,'장미','#ff6fa0'],[29,'무지개','rain']];
export const FOOT=[[1,'없음',null],[5,'꽃잎',['#ff9fc4','#ffe3ef']],[11,'별',['#ffd84d','#fff']],[19,'눈송이',['#bfe9ff','#fff']],[26,'불꽃',['#ff7a2a','#ffd84d']]];
// 레벨마다 하나씩. [그림, 글]
export const GIFT={2:['부적','새 부적 「든든한 떡」'],3:['빛깔','새 칼바람 빛깔 「살구」'],4:['갈래','첫 스킬의 마지막을 바꿔요'],5:['발자국','꽃잎 발자국'],6:['부적','새 부적 「메아리 북」'],7:['길동무','길동무가 둘까지 따라와요'],8:['갈래','둘째 스킬의 마지막을 바꿔요'],9:['빛깔','새 칼바람 빛깔 「연두」'],10:['부적','부적 하나를 골라 들고 시작해요'],11:['발자국','별 발자국'],12:['갈래','기본 공격 끝을 바꿔요'],13:['길동무','길동무가 셋까지 따라와요'],14:['부적','새 부적 「빠른 버선」'],15:['부적','부적 넷 중 하나를 골라요'],16:['갈래','새 필살기'],17:['빛깔','새 칼바람 빛깔 「하늘」'],18:['길동무','길동무가 넷까지 따라와요'],19:['발자국','눈송이 발자국'],20:['갈래','첫 스킬이 더 넓어져요'],21:['하트','보스 앞에서 하트가 가득 차요'],22:['부적','새 부적 「별주머니」'],23:['빛깔','새 칼바람 빛깔 「장미」'],24:['갈래','둘째 스킬이 더 넓어져요'],25:['부적','부적 둘을 골라 들고 시작해요'],26:['발자국','불꽃 발자국'],27:['길동무','길동무가 다섯까지 따라와요'],28:['필살기','필살기를 반쯤 채우고 시작해요'],29:['빛깔','새 칼바람 빛깔 「무지개」'],30:['으뜸','이름 옆에 으뜸 사냥꾼 별이 떠요']};
// ---------- 저장 ----------
const uid=()=>Net.cur?.uid||0;
export function state(){const u=uid();if(!u){let s=LS.get('grow0',null);if(!s){s=blank();for(const h of TEAM)for(const r of LS.get('runs',{})[h]||[])apply(s,{...r,stage:r.stage||1});LS.set('grow0',s)}return s}
 const s=Object.assign(blank(),structuredClone(LS.get('srv'+u,null)||blank()));for(const r of LS.get('wait',[]))if(!r.uid||r.uid==u)apply(s,r);return s}
export const lvOf=(h,s=state())=>level(s.xp[h]);
export const opened=(n,s=state())=>n==1||TEAM.some(h=>s.clr[h][n-1]);
export const cleared=(n,s=state())=>TEAM.some(h=>s.clr[h][n]);
export function picks(h){return LS.get('pick'+uid(),{})[h]||{}}
export function choose(h,k,v){const P=LS.get('pick'+uid(),{});(P[h]||={})[k]=v;LS.set('pick'+uid(),P);if(Net.cur){LS.set('pdirty',uid());Net.pick(P)}}
// ---------- 한 판을 시작할 때 ----------
let taste=null,rain=0;const rc=new THREE.Color;
// 끼운 스킬 둘. 아직 배우지 않은 것이 섞여 있으면 처음 스킬 둘로 돌아간다
export const eqOf=(h,s=state())=>{const e=picks(h).eq;return Array.isArray(e)&&e.length==2&&e[0]!=e[1]&&e.every(i=>i>=0&&i<6&&knows(s,i))?e.slice():[0,1]};
X.grow=h=>{const s=state(),l=lvOf(h,s).lv,p=picks(h);G.lv=l;G.eq=eqOf(h,s);for(const b of BR)G.pt[b]=l>=b?p[b]||0:0;G.gr={4:l>=20,8:l>=24};G.maxPal=[18,13,7].reduce((n,q)=>n+(l>=q?1:0),1)+(l>=27?1:0);G.nCh=l>=15?4:3;G.pre=l>=25?2:l>=10?1:0;if(l>=28)G.ult=.5;G.full=l>=21;G.seen=cleared(ST.no,s);
 const c=COL.find((_,i)=>i==(p.col||0)&&l>=COL[i][0])?.[2];rain=c=='rain';G.tint=c;X.trails?.[h]?.m.material.color.set(rain?'#fff':c||HERO[h].c);G.foot=FOOT.find((_,i)=>i==(p.foot||0)&&l>=FOOT[i][0])?.[2];
 const nx=BR.find(b=>b>l&&(b>8||G.eq.includes(b/4-1)));taste=nx&&nx-l<=3?nx:null;if(G.pre)later(1.1,()=>{if(G.mode=='fight'&&G.phase=='walk')X.onCharm()})};
// 곧 열릴 갈래를 셋째 싸움터부터 미리 써 본다
X.taste=i=>{if(!taste||i<2)return;const w=1+(i&1);G.pt[taste]=w;const n=PATHS[X.me.k][taste][w][0];later(1.5,()=>{if(G.mode=='fight')say(`맛보기: ${taste}레벨에 배울 「${n}」${taste==16?', 필살기로 써 봐요':taste==12?', 기본 공격을 해 봐요':`, ${G.eq.indexOf(taste/4-1)?'둘째':'첫'} 단추를 세 번 눌러요`}`,4)})};
export function growTick(dt){const m=X.me;if(!m)return;if(rain){
  // 무지개 궤적의 파랑과 빨강 사이를 같은 휘도의 은빛으로 잇는다.
  rc.setHSL(G.t*.5%1,.9,.62);
  const g=Math.min(rc.r,rc.b);
  if(rc.g<g){
   const y=.2126*rc.r+.7152*rc.g+.0722*rc.b,k=y/(y+.7152*(g-rc.g));
   rc.g=g;rc.multiplyScalar(k)
  }
  X.trails[m.k].m.material.color.copy(rc)
 }
 if(G.foot&&m.st=='idle'&&Math.hypot(m.v.x,m.v.z)>2&&(G.fT=(G.fT||0)-dt)<=0){G.fT=.09;X.fx.p(m.pos.x+rnd(-.25,.25),.12,m.pos.z+rnd(-.25,.25),rnd(-.4,.4),rnd(.3,.9),rnd(-.4,.4),.75,.34,G.foot[Math.random()*2|0],0)}}
export {TEAM,LEARN,knows,apply,level};
