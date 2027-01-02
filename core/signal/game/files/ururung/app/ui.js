// 화면 위의 글과 단추
import {G,X,$,clamp,dirTo} from './state.js';import {ZONES,DOOR,END} from './level.js';import {CD,hot} from './heroes.js';import {ic} from './moves.js';
export const tm=t=>`${Math.floor(t/60)}:${String(Math.floor(t%60)).padStart(2,'0')}`;
export function buildHud(){$('#hp').innerHTML='<i></i>'.repeat(5);$('#road').innerHTML='<u></u>'+ZONES.map(z=>`<i style="left:${(z.a+z.b)/2/END*100}%"></i>`).join('')+`<i class="bs" style="left:${DOOR/END*100}%"></i><b></b>`;
 document.querySelectorAll('.sk').forEach(b=>{b.innerHTML='<s></s><em>'+(b.dataset.i<2?'<i></i><i></i><i></i>':'')+'</em>'})}
export function heroHud(){const m=X.me;$('#who').textContent=m.H.n;document.body.style.setProperty('--me',m.H.c);document.querySelectorAll('.sk').forEach(b=>b.style.setProperty('--ic',ic(m.k,b.dataset.i==2?'u':m.sl[b.dataset.i].id)));$('#atk span').textContent={gaon:'베기',woong:'쾅',cho:'불씨'}[m.k]}
export function ui(){const m=X.me;if(!m)return;[...$('#hp').children].forEach((e,i)=>e.className=i<m.hp?'':'x');$('#hp').classList.toggle('low',m.hp<=1);
 const b=X.boss;$('#boss').hidden=!b;$('#road').hidden=!!b;if(b){if($('#cr').childElementCount!=b.cr.length||$('#cr').textContent!=b.cr.map(c=>c.n).join(''))$('#cr').innerHTML=b.cr.map(c=>`<span><i></i><b>${c.n}</b></span>`).join('');b.cr.forEach((c,i)=>{const e=$('#cr').children[i];e.className=c.on?'':'x';e.firstChild.style.width=Math.max(0,c.hp/c.max*100)+'%'})}}
let las='',tS=-1;
export function uiTick(){const m=X.me,b=X.boss,u=-m.pos.z;const s=Math.floor(G.time);if(s!=tS){tS=s;$('#time').textContent=tm(G.time)}
 if(!b){$('#road b').style.left=clamp(u/END*100,0,100)+'%';$('#road u').style.width=clamp(u/END*100,0,100)+'%';const z=G.phase=='fight'?G.zone:G.zone+1;[...$('#road').querySelectorAll('i')].forEach((e,i)=>e.classList.toggle('done',i<z))}else{b.cr.forEach((c,i)=>$('#cr').children[i]?.classList.toggle('a',b.aim===c&&c.on))}
 m.sl.forEach((q,i)=>{const e=$('#s'+(i+1));e.style.setProperty('--cd',clamp(q.cd/CD[i],0,1));e.classList.toggle('go2',q.win>0);e.classList.toggle('now',hot(m,i));e.classList.toggle('off',q.cd>0);const n=q.win>0?q.i:q.cd>0?0:0;if(e.dataset.n!=n){e.dataset.n=n;[...e.querySelectorAll('em i')].forEach((d,j)=>d.classList.toggle('on',j<n))}});
 const U=$('#ult');U.style.setProperty('--cd',1-G.ult);U.classList.toggle('rdy',G.ult>=1);
 let l=m.k=='woong'?(m.st=='chg'?['모으기','하나','둘','지금!'][m.lv]:'쾅'):m.k=='cho'?(X.seeds.length>=4?'펑!':'불씨'):'베기';if(l!=las){las=l;$('#atk span').textContent=l;$('#atk').classList.toggle('hot',l=='펑!'||l=='지금!')}}
