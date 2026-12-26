// 졸개의 버릇 모음. 새 졸개는 대부분 여기 있는 버릇에 수치만 넣어 만든다. 쓰는 법은 STAGES.md
// think(m,dt,d,a): m 졸개, d 영웅까지 거리, a 영웅 쪽 방향. m.st 는 go(쉬며 움직임) → aim(예고) → 저마다의 상태 → go
import {G,X,V,rnd,clamp,dirTo,fwd,angd} from './state.js';import {S} from './sound.js';import {ST,lim} from './level.js';import {hurt,boom,hit,near,shake} from './combat.js';import {aiming,shoot} from './mobs.js';
const turn=(m,a,k,dt)=>{m.yaw+=angd(a,m.yaw)*Math.min(1,dt*k)},free=()=>aiming()<(ST.cap||3);
const aim=(m,T,w)=>{m.st='aim';m.t=T;m.w=w},done=(m,rest)=>{m.w=null;m.st='go';m.t=rest*rnd(.85,1.15)};
// 폴짝거리며 다가가 제 둘레를 친다. reach 이만큼 가까우면 준비, r 범위, T 예고, rest 쉼
export const hop=({reach=2.5,r=1.5,T=.82,rest=1.1,jump=5,sp=5.2,on}={})=>(m,dt,d,a)=>{if(m.st!='aim')m.yaw=a;if(m.st=='go'&&m.t<=0){if(d<reach&&free())aim(m,T,X.fx.warn('circle',m.pos.clone(),0,r,0,T));else{const q=Math.min(sp,d*2);m.vy=jump;m.v.set(Math.sin(a)*q,0,Math.cos(a)*q);m.sqv+=4;m.t=rnd(.4,.95)}}
 else if(m.st=='aim'){m.sqv-=dt*12;if(m.t<=0){done(m,rest);m.sqv+=9;if(r>2.1)boom(m.pos.clone(),r*.85,.5);else{m.vy=4;X.fx.ring(m.pos,r*1.2,'#ff9a5a',.3)}if(d<r+.2)hurt(m.pos);on?.(m)}}};
// 줄을 따라 돌진한다. len 길이, w 폭, T 예고, sp 빠르기. 끝나면 open 초 동안 빈틈
export const dash=({reach=8,len=8,w=1.6,T=.9,sp=15,rest=1.4,open=.5,on,wall}={})=>(m,dt,d,a)=>{if(m.st=='go'){turn(m,a,8,dt);if(!m.fly&&m.t>.3&&d>3)m.v.lerp(fwd(a,2.4),Math.min(1,dt*4));if(m.fly){const q=d>5?4.4:d<3?-3.4:1.4;m.v.lerp(fwd(a+Math.sin(G.t*.9+m.ph)*1.3,q),Math.min(1,dt*3))}if(m.t<=0){if(d<reach&&free()){m.dir=a;aim(m,T,X.fx.warn('line',m.pos.clone(),a,w,len,T))}else m.t=.4}}
 else if(m.st=='aim'){m.yaw=m.dir;m.sqv-=dt*9;m.v.multiplyScalar(.8);if(m.t<=0){m.w=null;m.st='rush';m.t=len/sp;S.dodge()}}
 else{m.v.copy(fwd(m.dir,sp));if(m.fly)m.dive=.42;else if(Math.random()<.5)X.fx.dust(m.pos,2,.2);if(d<w*.5+.35)hurt(m.pos);const b=lim(m.pos,m.r);if(b)wall?.(m);if(b||m.t<=0){done(m,rest);m.open=open;m.dive=1;m.v.multiplyScalar(.2);on?.(m)}}};
// 자리를 잡고 쏜다. n 몇 발, gap 발 사이 각, shot shoot() 에 넘길 것
export const gun=({reach=7.5,flee=1.8,T=.8,n=3,gap=.32,rest=1.9,shot={},fire}={})=>(m,dt,d,a)=>{turn(m,a,8,dt);if(m.st=='go'&&m.t<=0){if(d<reach&&d>flee&&free())aim(m,T,null);else{const q=d<3?a+Math.PI+rnd(-.6,.6):a+rnd(-.7,.7);m.vy=5.5;m.v.copy(fwd(q,4.6));m.sqv+=4;m.t=rnd(.5,.9)}}
 else if(m.st=='aim'){m.sqv+=dt*16;m.b.position.x+=Math.sin(G.t*60)*.04;if(Math.random()<.4)X.fx.p(m.pos.x+rnd(-.6,.6),rnd(.3,1.1),m.pos.z+rnd(-.6,.6),0,1,0,.3,.3,'#ffb04a');if(m.t<=0){done(m,rest);m.sqv-=9;S.shoot();if(fire)fire(m,a);else for(let i=0;i<n;i++)shoot(V(m.pos.x,.7,m.pos.z),a+(i-(n-1)/2)*gap,shot)}}};
// 뛰어올라 자리를 찍는다. 내려앉은 뒤 rest 초가 빈틈
export const leap=({far=6,T=.95,air=.45,h=2.6,r=2.2,rest=1.5,on}={})=>(m,dt,d,a)=>{if(m.st!='jump'&&m.st!='rest')turn(m,a,1.7,dt);if(m.st=='rest'){if(m.t<=0)done(m,.75)}
 else if(m.st=='go'&&m.t<=0){const q=Math.min(d,far);m.to=V(m.pos.x+Math.sin(a)*q,0,m.pos.z+Math.cos(a)*q);lim(m.to,1);aim(m,T,X.fx.warn('circle',m.to.clone(),0,r,0,T+air));S.warn()}
 else if(m.st=='aim'){m.sqv-=dt*10;if(m.t<=0){m.st='jump';m.t=air;m.fr=m.pos.clone();m.w=null;m.sqv+=8;S.whoosh()}}
 else if(m.st=='jump'){const u=clamp(1-m.t/air,0,1);m.pos.lerpVectors(m.fr,m.to,u);m.y=Math.sin(u*Math.PI)*h;if(m.t<=0){m.y=0;m.vy=0;m.st='rest';m.t=m.open=rest;m.sqv-=10;boom(m.pos.clone(),r*.95,.6);if(X.me.pos.distanceTo(m.pos)<r+.2)hurt(m.pos);on?.(m)}}};
// 앞을 부채꼴로 후린다
export const swipe=({reach=2.6,r=3.3,T=1,rest=1.5,sp=2.2,color='#ffb45a',on}={})=>(m,dt,d,a)=>{if(m.st=='go'){turn(m,a,5,dt);if(d>reach*.8)m.v.lerp(fwd(a,sp),Math.min(1,dt*5));if(m.t<=0&&d<reach&&free()){m.dir=a;aim(m,T,X.fx.warn('fan',m.pos.clone(),a,r,0,T))}}
 else if(m.st=='aim'){m.yaw=m.dir;m.sqv-=dt*8;if(m.t<=0){done(m,rest);m.open=rest*.5;m.sqv+=9;X.fx.slash(m.pos,m.dir,{r,color,ang:2.1,y:.6});S.whoosh();if(d<r+.2&&Math.abs(angd(a,m.dir))<1.05)hurt(m.pos);on?.(m)}}};
// ---------- 졸개와 보스가 함께 쓰는 공격. 예고와 판정이 한 묶음이라 취소하면 함께 사라진다 ----------
// 바닥 원. 다 차면 터진다. foes 는 몬스터에게 주는 피해(0이면 영웅만)
export function blastSoon(c,r,T,{foes=0,k=.6,on,hero=true}={}){const w=X.fx.warn('circle',c,0,r,0,T);X.haz.push({t:T,foe:1,f(){boom(c,r*.85,k);if(hero&&X.me.pos.distanceTo(c)<r+.15&&(X.me.y||0)<1.6)hurt(c);if(foes)blast(c,r,foes,{fx:false});on?.()},kill(){for(const e of w)e.kill=1}});return w}
// 길쭉한 줄. n 번으로 나눠 앞으로 나아가며 솟는다
export function lineSoon(p,yaw,len,w,T,{n=1,gap=.102,foes=0,draw,on}={}){const e=X.fx.warn('line',p.clone(),yaw,w,len,T);for(let i=0;i<n;i++)X.haz.push({t:T+i*gap,foe:1,f(){const a=len*i/n,b=len*(i+1)/n,c=p.clone().add(fwd(yaw,(a+b)/2)),me=X.me,dx=me.pos.x-p.x,dz=me.pos.z-p.z,al=dx*Math.sin(yaw)+dz*Math.cos(yaw),ac=dx*Math.cos(yaw)-dz*Math.sin(yaw);if(draw)draw(c,i);else{X.fx.ring(c,w,'#ffb45a',.3);X.fx.dust(c,8,w*.4)}if(i==0)S.heavy(.6);if(al>a-.3&&al<b+.3&&Math.abs(ac)<w/2+.2&&(me.y||0)<1.6)hurt(c);if(foes)for(const f of X.foes)if(f.on&&f!==X.boss){const fx=f.pos.x-p.x,fz=f.pos.z-p.z,l=fx*Math.sin(yaw)+fz*Math.cos(yaw),q=fx*Math.cos(yaw)-fz*Math.sin(yaw);if(l>a&&l<b&&Math.abs(q)<w/2+f.r)hit(f,foes,{up:8,kb:3,from:p,color:'#ffe36b'})}if(i==n-1)on?.()},kill(){for(const q of e)q.kill=1}});return e}
// 우리 편 폭발: 몬스터만 다친다. 장치를 되돌려 썼을 때
export function blast(c,r,dmg,{up=8,kb=5,color='#ffe36b',fx=true,big=true}={}){let n=0;for(const f of near(c,r)){hit(f,dmg,{up,kb,color,big,from:c,size:1.8,stopMs:60});n++}if(fx){X.fx.ring(c,r*1.4,color,.4);X.fx.ball(V(c.x,.8,c.z),r*.8,color,.3);X.fx.rocks(c,8,'#9a8f86',6,.2);S.heavy(.7);shake(.3)}return n}
