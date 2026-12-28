// 맞히기, 멈춤, 흔들림, 숫자, 내가 맞거나 아슬아슬하게 피할 때
import {G,X,V,rnd,clamp,$,dirTo,angd,later,calm} from './state.js';import {S} from './sound.js';import {MOVES,HERO} from './moves.js';import {ui} from './ui.js';import {ST} from './level.js';
export const near=(p,r)=>X.foes.filter(f=>f.on&&Math.hypot(f.pos.x-p.x,f.pos.z-p.z)<r+f.r);
// 길쭉한 자리 안의 상대: p에서 yaw 쪽으로 len, 반폭 w
export const along=(p,yaw,len,w)=>X.foes.filter(f=>{if(!f.on)return false;const dx=f.pos.x-p.x,dz=f.pos.z-p.z,s=Math.sin(yaw),c=Math.cos(yaw),al=dx*s+dz*c,ac=dx*c-dz*s;return al>-f.r&&al<len+f.r&&Math.abs(ac)<w+f.r});
export function target(max=8){let b=null,d=max;for(const f of X.foes){if(!f.on)continue;const q=f.pos.distanceTo(X.me.pos)-f.r+(f.far||0);if(q<d){d=q;b=f}}return b}
// 가장 많이 모인 곳
export function crowd(max=9,r=2.6){let b=null,n=0;for(const f of X.foes){if(!f.on||f.pos.distanceTo(X.me.pos)-f.r>max)continue;const k=near(f.pos,r).length+(f===X.boss?5:0)-f.pos.distanceTo(X.me.pos)*.05;if(k>n){n=k;b=f}}return b}
let numI=0;const nums=[...Array(22)].map(()=>{const d=document.createElement('b');d.className='num';$('#nums').append(d);return d}),pv=V();
// 같은 말이 한꺼번에 여럿 뜨면 하나만 띄운다(숫자는 모두 띄운다)
const said={};let hardT=-9;
// 막 뜬 글들의 자리. 새 글은 겹치지 않는 가까운 빈자리에 뜨고, 자리가 없으면 제자리에 뜬다
const spots=[],TRY=[];for(let b=-1;b<6;b++)for(let a=-2;a<3;a++)TRY.push([a,b]);TRY.sort((p,q)=>Math.hypot(p[0]*1.6,p[1])-Math.hypot(q[0]*1.6,q[1]));
// 안내 말풍선과 연속 수의 자리. 뜨는 글이 여기를 비킨다. 자리를 재는 일은 0.15초에 한 번만 한다
let hudT=-9,hudL=[],shoutT=-9;const hud=()=>{if(G.t-hudT>.15||G.t<hudT){hudT=G.t;hudL=['#say','#combo','#link'].map($).filter(e=>e.id=='link'?G.t>=shoutT&&G.t-shoutT<.9:e.classList.contains('on')).flatMap(e=>e.id=='link'?[...e.children]:e).map(e=>({x:e.offsetLeft+e.offsetWidth/2,y:e.offsetTop+e.offsetHeight/2+(e.parentNode.id=='link'?$('#link').offsetTop:0),w:(e.tagName=='B'?Math.min(e.offsetWidth,[...e.textContent].length*parseFloat(getComputedStyle(e).fontSize)*.95):e.offsetWidth)/2+3,h:e.offsetHeight/2+(e.parentNode.id=='link'?9:3)}))}return hudL};
export function num(p,t,c,s=1){if(isNaN(t)){const q=said[t];if(q&&G.t>=q[0]&&G.t-q[0]<.45&&Math.hypot(p.x-q[1],p.z-q[2])<4)return;said[t]=[G.t,p.x,p.z]}const d=nums[numI=(numI+1)%nums.length];pv.copy(p).project(X.cam);if(pv.z>1||Math.abs(pv.x)>1.05||pv.y>.86||pv.y<-1)return;const say=isNaN(t),top=X.W<700?200:130,w=[...String(t)].length*(say?9:6)*s+5,h=11*s+3,x0=(pv.x*.5+.5)*X.W+rnd(-26,26),y0=(-pv.y*.5+.5)*X.H+rnd(-20,12)-(say?46:0);let x,y;
 while(spots[0]&&(G.t-spots[0].t>.55||G.t<spots[0].t))spots.shift();
 for(const[a,b]of TRY){const u=clamp(x0+a*(w+22),40,X.W-40),v=clamp(y0,top,X.H-60)+(b<0?Math.max(top-clamp(y0,top,X.H-60),b*h*2):b*h*2);if(x===undefined){x=u;y=v}if(!spots.some(q=>Math.abs(q.x-u)<q.w+w&&Math.abs(q.y-v)<q.h+h)&&!hud().some(q=>Math.abs(q.x-u)<q.w+w&&Math.abs(q.y-h*1.4-v+h)<q.h+h*1.4)){x=u;y=v;break}}
 spots.push({x,y,w,h,t:G.t});if(spots.length>14)spots.shift();
 d.textContent=t;d.style.cssText=`left:${x}px;top:${y}px;color:${c};font-size:${18*s}px`;d.getAnimations().forEach(a=>a.cancel());d.animate(s>1.3?[{opacity:1,transform:'translate(-50%,-50%) scale(2.3)'},{transform:'translate(-50%,-60%) scale(1)',offset:.16},{opacity:1,transform:'translate(-50%,-70%) scale(1)',offset:.7},{opacity:0,transform:'translate(-50%,-190%) scale(.9)'}]:[{opacity:1,transform:'translate(-50%,-50%) scale(1.7)'},{transform:'translate(-50%,-70%) scale(1)',offset:.2},{opacity:1,offset:.65},{opacity:0,transform:'translate(-50%,-190%) scale(.9)'}],s>1.3?850:560)}
let bigT=-9,bigN=0,lastStop=-9,lastMs=0;
// 짧은 멈춤: 0.1초 안에는 가장 센 것 하나만
export function stop(ms){if(G.t-lastStop<.1&&ms<=lastMs)return;lastStop=G.t;lastMs=ms;G.stop=Math.max(G.stop,ms/1000)}
export function shake(v){if(!calm.on)G.shake=Math.min(1,G.shake+v)}
let lastFlash=-9;export function flash(c,o=.26,ms=240){if(calm.on||G.t-lastFlash<.5)return;lastFlash=G.t;const f=$('#flash');f.style.background=c;f.animate([{opacity:o},{opacity:0}],{duration:ms})}
export function slowmo(k,t){G.slow=k;G.slowT=Math.max(G.slowT,t)}
export function hit(f,dmg,{stopMs=26,kb=2,up=0,color='#fff',size=1.6,sh=.1,from=X.me.pos,big=false,ult=false,snd=true,quiet=false,auto=false}={}){
 if(!f.on)return 0;const fx=X.fx,yaw=dirTo(from,f.pos),p=V(f.pos.x,(f.y||0)+f.h*.5,f.pos.z);if(f===X.boss)p.set(f.pos.x-Math.sin(yaw)*f.r*.8,rnd(1.2,2.8),f.pos.z-Math.cos(yaw)*f.r*.8);
 if(G.fin>G.t){G.fin=0;G.chains++;if(G.charms.has('drum'))later(.15,()=>{const p=X.me.pos;S.heavy(.7);for(const i of[0,1,2])later(i*.06,()=>X.fx.ring(p,5+i*1.6,'#ffc27a',.4));for(const q of near(p,4.6))hit(q,10,{up:7,kb:3,color:'#ffc27a',stopMs:30,quiet:true})})} // 셋째 기술이 실제로 맞아야 연속기 완성
 const guard=f.guard?.(from,big,up),open=!guard&&f.open>0;if(guard)dmg*=.15;if(open){dmg*=1.5;if(G.t-(f.oT??-9)>.7){f.oT=G.t;num(p.clone().setY(p.y+1),'빈틈!','#ffe36b',1.2)}}
 f.flash=f===X.boss?(big?.32:.12):.95;f.shake=.5+Math.min(.5,dmg/40);f.punch?.(big?-6:-3);
 // 한꺼번에 여럿이 맞으면 큰 빛은 둘까지만. 겹치면 영웅과 몬스터가 빛에 묻힌다
 if(big){if(Math.abs(G.t-bigT)>.05){bigT=G.t;bigN=0}bigN++}const lit=big&&bigN<=2;
 fx.star(p,size*(lit?1.8:quiet?.8:1.05),guard?'#cfd6e6':color);if(!quiet)fx.burst(p,lit?18:big?9:6,[color,'#ffffff'],{sp:big?12:7,size:big?.5:.3});if(lit){fx.ball(p,size*.9,color,.22);if(!calm.on)fx.cut(p,rnd(-1,1),size*3.4,.34,color,.16)}
 stop(stopMs);shake(sh);if(big)G.fk=Math.max(G.fk,.8);
 const up1=G.time-(G.ct??-1)>=.07||G.time<(G.ct??0);if(!auto||G.combo)G.comboT=2.6;if((up1&&!auto)||ult){G.ct=G.time;G.combo++;if(G.combo>G.best)G.best=G.combo;comboUi()} // 한 번 휘둘러 여럿을 맞혀도 하나로 센다
 if(!ult&&!auto)G.ult=Math.min(1,G.ult+(f===X.boss?.0075:.0062)*(big?2:1));if(!auto&&(up1||ult)&&G.combo%20==0&&G.charms.has('thunder'))thunder();if(!auto&&(up1||ult)&&G.combo%10==0&&G.charms.has('pouch'))G.ult=Math.min(1,G.ult+.05);
 if(snd)big?S.heavy(.5):S.hit(Math.min(8,G.combo>>3),guard?.5:1);
 if(guard){if(X.me.st!='ult'&&(G.t<hardT||G.t-hardT>2.2)){hardT=G.t;num(p.clone().setY(p.y+.6),'단단해요! 뒤로 돌거나 띄워요','#e6ecff',1.05)}}
 else if(dmg>.05&&(!quiet||G.combo%3==0))num(p.clone().setY(p.y+.5),Math.round(dmg*rnd(9,11)),big?'#ffe36b':'#fff',big?1.75:1);
 if(f===X.boss){X.boss.hit(dmg,from,big);return dmg}
 f.take(dmg,yaw,kb,up,auto);return dmg}
let cT=0;function comboUi(){const c=$('#combo'),b=c.firstElementChild,n=G.combo;b.textContent=n;c.classList.add('on');c.dataset.lv=n>=100?3:n>=60?2:n>=30?1:0;if(G.t-cT>.05){cT=G.t;b.animate([{transform:'scale(1.55) rotate(-4deg)'},{transform:'scale(1)'}],{duration:130})}
 const w={30:'신난다!',60:'멈출 수 없어!',100:'우르릉!!',150:'전설이야!!'}[n];if(w){S.chain(n>=100?2:1);const e=$('#praise');e.textContent=w;e.classList.remove('fly');void e.offsetWidth;e.classList.add('fly')}}
// 새 판의 시계는 0부터라 앞 판의 멈춤, 번쩍임 때를 지운다
export function resetCombat(){lastStop=lastFlash=bigT=-9;lastMs=0;cT=-9}
export function dropCombo(){G.combo=0;$('#combo').classList.remove('on')}
export function shout(t,c='#ffd84d',sub=''){const e=$('#link');e.innerHTML=`<b>${t}</b>${sub?`<span>${sub}</span>`:''}`;e.style.setProperty('--k',c);e.style.setProperty('--fs',Math.min(1,7/[...t].length));shoutT=G.t;hudT=-9;$('#fwd').animate([{opacity:0},{opacity:0}],{duration:1000});e.classList.remove('fly');void e.offsetWidth;e.classList.add('fly')}
function thunder(){const l=X.foes.filter(f=>f.on&&f.pos.distanceTo(X.me.pos)<10).sort(()=>Math.random()-.5).slice(0,4);l.forEach((f,i)=>later(i*.1,()=>{if(!f.on)return;X.fx.bolt(f.pos,9,'#ffe36b');hit(f,9,{stopMs:30,up:6,color:'#ffe36b',size:2,from:f.pos})}))}
export function boom(p,r,k){const fx=X.fx;S.heavy(.55+.4*k);shake(.3+.3*k);fx.ring(p,r*1.5,'#ffd08a',.45);fx.ring(p,r,'#fff',.25);fx.crack(p,r*1.1,'#ffb45a',1.3);fx.rocks(p,8+k*12,ST?.rock||'#9a8f86',5+k*4,.24);fx.dust(p,14,r*.6)}
export function hurt(from,o={}){const me=X.me;if(G.mode!='fight'||me.hurtT>0||me.st=='ult')return;if(me.st=='dodge'&&me.inv>0){perfect();return}if(me.grd&&X.onGuard?.(from))return;if(me.inv>0){perfect();return}
 me.hp-=1;me.hurtT=1.2;G.hurt++;S.hurt();me.flash=1;me.shake=.6;shake(.45);stop(80);flash('#ff6a4a');const a=dirTo(from,me.pos);me.v.set(Math.sin(a)*9,0,Math.cos(a)*9);if(!me.armor){me.st='hurt';me.sT=.3;me.sk=null;me.y=0;me.play('hurt',me.H.mv.hurt)}dropCombo();
 if(me.hp<=0){me.hp=5;G.falls++;X.onFall?.();say(me.H.n+(me.k=='woong'?'가':'이')+' 숨을 고르고 다시 일어났어요',2.2);X.fx.pillar(me.pos,1.4,6,'#7ff5ea',.9);X.fx.ring(me.pos,6,'#7ff5ea',.5);me.hurtT=2.6;for(const f of near(me.pos,4))if(f!==X.boss)f.take(0,dirTo(me.pos,f.pos),9,6)}ui()}
export function perfect(){const me=X.me;if(me.pf)return;me.pf=1;G.perfects++;G.ult=Math.min(1,G.ult+.08);slowmo(.28,.7);S.perfect();X.fx.ring(me.pos,4,'#7ff5ea',.5);num(V(me.pos.x,2.4,me.pos.z),'아슬아슬!','#7ff5ea',1.4);for(const s of me.sl)s.cd=Math.max(0,s.cd-2);document.body.classList.add('pf');setTimeout(()=>document.body.classList.remove('pf'),700);
 if(G.charms.has('bell')){X.fx.pillar(me.pos,2.6,5,'#cfe8ff',.5);for(const f of near(me.pos,4.5))hit(f,8,{up:8,kb:3,color:'#cfe8ff',stopMs:40})}}
let sayT;export function say(t,s=2){const e=$('#say');e.textContent=t;e.classList.add('on');clearTimeout(sayT);sayT=setTimeout(()=>e.classList.remove('on'),s*1000)}
export function heal(n=1){const me=X.me;if(me.hp<5){me.hp=Math.min(5,me.hp+n);ui()}S.heal();X.fx.pillar(me.pos,.9,4,'#8dffb0',.6);X.fx.burst(V(me.pos.x,1,me.pos.z),12,['#8dffb0','#fff'],{sp:4,grav:-2})}
