// 스킬 고르는 화면. 위의 두 단추 자리 가운데 바꿀 것을 고르고 스킬을 누르면 바로 끼워지고, 영웅이 직접 보여 준다
import {G,X,$} from './state.js';import {S} from './sound.js';import {ic} from './moves.js';import {INFO} from './skills2.js';import {state,eqOf,choose,LEARN,knows} from './grow.js';import {LS} from './net.js';
// 처음 스킬 둘과 필살기
export const SK={gaon:[['질풍 3연속','적을 베고 돌아와서, 공중에 띄워 한 번 더 베어요'],['회오리 3연속','모으고, 칼바람 셋, 제비 떼를 날려요'],['천 번 베기','사라졌다가 한꺼번에 베어요']],woong:[['산 3연속','들이받고, 띄우고, 하늘에서 내려찍어요'],['돌기둥 3연속','솟게 하고, 터뜨리고, 망치로 돌아요'],['산 무너뜨리기','산만 한 망치가 떨어져요']],cho:[['꽃불 3연속','반딧불, 등불 휘두르기, 큰 꽃불이에요'],['등불 3연속','등불을 띄우고, 불꽃 물결, 줄줄이 펑'],['반딧불 은하','빛이 모여들었다가 활짝 터져요']]};
export const info=(h,id)=>id<2?SK[h][id]:INFO[h][id-2];
let A,h='gaon',cur=0,slot=0,done=()=>{};const el=$('#skp'),lock='<svg viewBox="0 0 20 20"><path d="M5 9V6a5 5 0 0 1 10 0v3h1v9H4V9zm3 0h4V6a2 2 0 0 0-4 0z"/></svg>';
function draw(){const s=state(),e=eqOf(h,s),ok=knows(s,cur),seen=LS.get('sknew',[]);
 $('#skd').innerHTML=`<b class="h">${info(h,cur)[0]}</b><span>${ok?info(h,cur)[1]:`구경만 해요. ${LEARN[cur]}번을 깨면 배워요`}</span>`;
 $('#skt').innerHTML=[0,1].map(i=>`<button data-t="${i}" aria-pressed="${i==slot}"><i class="ic" style="--ic:${ic(h,e[i])}"></i><span>${i?'둘째':'첫째'} 단추<b>${info(h,e[i])[0]}</b></span></button>`).join('');
 $('#skg').innerHTML=[0,1,2,3,4,5].map(i=>{const k=knows(s,i),n=e.indexOf(i);return`<button data-i="${i}" class="${k?n>=0?'in':'':'lk'} ${i==cur?'cur':''}" aria-label="${info(h,i)[0]}${k?n>=0?', 끼웠음':'':', 잠김'}"><i class="ic" style="--ic:${ic(h,i)}"></i>${k?'':lock}<b>${k?info(h,i)[0]:`${LEARN[i]}번 깨면 열려요`}</b>${n>=0?`<u>${n?'둘째':'첫째'}</u>`:k&&i>1&&!seen.includes(h+i)?'<u class="nw">새로</u>':''}</button>`}).join('')}
// 보여 주기만 한다. put 이면 고른 단추 자리에 끼운다. 이미 다른 자리에 있던 것이면 그 자리로 옮겨 간다
function show(i,put){cur=i;const s=state(),l=LS.get('sknew',[]);if(knows(s,i)){if(i>1&&!l.includes(h+i))LS.set('sknew',[...l,h+i]);const q=eqOf(h,s),o=q.indexOf(i);if(o>=0)slot=o;else if(put){q[slot]=i;choose(h,'eq',q);S.chain(1)}}A.demo(h,i);draw()}
export function openSk(hero,id){h=hero;slot=id==null?0:1;$('#title').hidden=true;el.hidden=false;show(id??eqOf(h)[0],id!=null)}
export function initSk(a,f){A=a;done=f;
 $('#skg').onclick=e=>{const b=e.target.closest('button');if(!b)return;S.ui();show(+b.dataset.i,true)};
 $('#skt').onclick=e=>{const b=e.target.closest('button');if(!b)return;S.ui();slot=+b.dataset.t;show(eqOf(h)[slot])};
 $('#skx').onclick=()=>{S.ui();el.hidden=true;done(h)}}
