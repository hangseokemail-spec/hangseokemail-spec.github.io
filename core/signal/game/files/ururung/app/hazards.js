// 피할 것 넷: 떨어지는 것, 굴러오는 것, 스며 나오는 독, 뿜는 불. 주황 예고, 판정, 물체, 소리가 한 묶음이다(쓰는 법 약속-v07.md)
// 모두 상대의 시계로 가고, 보스 공격이 끊기거나 싸움터가 끝나면 함께 치워진다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd} from './state.js';import {S} from './sound.js';import {ST,ZONES,cx,hw,lim} from './level.js';import {hurt,boom,hit,shake,num} from './combat.js';
let own=0; // 싸움터가 저절로 낸 것인지
const put=(run,kill,hot)=>{const h={t:99,foe:1,hz:own,run,kill(){kill?.()},hot};X.haz.push(h);return h};
const gone=w=>{for(const e of w)e.kill=1},hitMe=(p)=>hurt(p);
const inLine=(p,o,yaw,a,b,w)=>{const dx=p.x-o.x,dz=p.z-o.z,s=Math.sin(yaw),c=Math.cos(yaw),l=dx*s+dz*c;return l>a&&l<b&&Math.abs(dx*c-dz*s)<w};
const foesIn=(f,dmg,from,up=7)=>{for(const m of X.foes)if(m.on&&m!==X.boss&&m.take&&f(m.pos,m.r))m.take(dmg,dirTo(from,m.pos),4,up)};
const rkG=new THREE.DodecahedronGeometry(1,1),rkM=new THREE.MeshLambertMaterial({color:0x9c90a4,flatShading:true});{const p=rkG.attributes.position;for(let i=0;i<p.count;i++){const k=1+.1*Math.sin(p.getX(i)*7+p.getY(i)*11+p.getZ(i)*5);p.setXYZ(i,p.getX(i)*k,p.getY(i)*k,p.getZ(i)*k)}rkG.computeVertexNormals()}
const rock=()=>new THREE.Mesh(rkG,rkM),shade=m=>m.traverse(o=>{if(o.isMesh)o.castShadow=true});
// 위에서 떨어진다
export function fall(c,{r=1.4,T=1,look,col='#9c90a4',foes=10,on}={}){c=V(c.x,0,c.z);const w=X.fx.warn('circle',c,0,r,0,T),m=new THREE.Group(),q=look?look():rock();if(!look)q.scale.setScalar(.75);m.add(q);shade(m);m.visible=false;X.scene.add(m);let t=0;
 return put(dt=>{t+=dt;const u=clamp((t-T+.34)/.34,0,1);m.visible=u>0;m.position.set(c.x,9*(1-u*u)+.5,c.z);m.rotation.set(t*5,t*3,0);if(t<T)return false;X.scene.remove(m);boom(c,r,.4);X.fx.rocks(c,8,col,6,.24);if(X.me.pos.distanceTo(c)<r+.1)hitMe(c);if(foes)foesIn((p,k)=>p.distanceTo(c)<r+k,foes,c);on?.(c);return true},()=>{X.scene.remove(m);gone(w)})}
// 줄을 따라 굴러온다. 영웅이 치면 되굴러가 몬스터를 맞힌다
export function roll(o,yaw,{len=14,w=1.7,sp=8,T=1,look,col='#9c90a4',foes=14,on}={}){o=V(o.x,0,o.z);const W=X.fx.warn('line',o,yaw,w,len,T),g=new THREE.Group(),b=new THREE.Group(),r=w/2,q=look?look():rock();b.add(q);g.add(b);g.scale.setScalar(r);g.rotation.y=yaw;shade(g);X.scene.add(g);let t=0,l=0,back=0,done=new Set;
 const pr={p:g.position,r,m:g,on:false,strike(){if(back)return;back=1;pr.on=false;S.jar();shake(.25);num(V(g.position.x,2,g.position.z),'받아 굴렸다!','#7ff5ea',1.25);X.fx.star(V(g.position.x,r,g.position.z),2.4,'#7ff5ea',.18);G.ult=Math.min(1,G.ult+.02)}};X.props.push(pr);
 const bye=()=>{X.scene.remove(g);const i=X.props.indexOf(pr);if(i>=0)X.props.splice(i,1)};g.position.set(o.x,r,o.z);
 return put(dt=>{t+=dt;if(t<T){g.position.y=r*(1+.12*Math.abs(Math.sin(t*22))*(t/T));b.rotation.x=Math.sin(t*26)*.08;return false}if(!pr.go){pr.go=1;pr.on=true;S.rock(0)}
  const v=back?-sp*2.2:sp;l+=v*dt;b.rotation.x+=v*dt/r;g.position.copy(o).add(fwd(yaw,l)).setY(r);if(Math.random()<.5)X.fx.dust(g.position,2,r*.6);const p=X.me.pos;
  if(!back){if(Math.hypot(p.x-g.position.x,p.z-g.position.z)<r+.32&&(X.me.y||0)<r*1.6)hitMe(g.position)}
  else for(const f of X.foes)if(f.on&&!done.has(f)&&Math.hypot(f.pos.x-g.position.x,f.pos.z-g.position.z)<r+f.r+.2){done.add(f);hit(f,foes*1.5,{stopMs:44,kb:5,up:7,color:'#7ff5ea',size:2,big:true,from:g.position.clone()})}
  if(!back&&foes)foesIn((q,k)=>Math.hypot(q.x-g.position.x,q.z-g.position.z)<r+k*.6&&!done.has(q)&&done.add(q),foes*.6,o,5);
  if(l<len&&l>-6)return false;X.fx.rocks(g.position,12,col,6,.24);X.fx.dust(g.position,10,r);S.rock(1);bye();on?.();return true},()=>{bye();gone(W)},(p,s)=>!back&&inLine(p,o,yaw,Math.max(-.5,l-.6),Math.min(len,l+1+sp*(s+.5)),r+.45))}
// 바닥에서 스며 나와 웅덩이로 남는다
let oozT;const oozTex=()=>{if(oozT)return oozT;const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');g.translate(128,128);const blob=(R,k,ph)=>{g.beginPath();for(let i=0;i<=72;i++){const a=i/72*6.283,q=R*(1+k*Math.sin(a*5+ph)+k*.6*Math.sin(a*9+ph*2));i?g.lineTo(Math.cos(a)*q,Math.sin(a)*q):g.moveTo(q,0)}g.closePath()};
 blob(114,.045,0);g.fillStyle='rgba(120,130,110,.95)';g.fill();blob(104,.05,.2);const r=g.createRadialGradient(0,0,10,0,0,112);r.addColorStop(0,'rgba(190,190,190,.94)');r.addColorStop(.75,'rgba(235,235,235,.94)');r.addColorStop(1,'rgba(255,255,255,.96)');g.fillStyle=r;g.fill();for(let i=0;i<16;i++){const a=i*2.4,d=16+i*5.2,s=5+(i*7%11);g.beginPath();g.arc(Math.cos(a)*d,Math.sin(a)*d,s,0,7);g.fillStyle='rgba(120,130,110,.35)';g.fill();g.beginPath();g.arc(Math.cos(a)*d-s*.25,Math.sin(a)*d-s*.3,s*.55,0,7);g.fillStyle='rgba(255,255,255,.75)';g.fill()}
 oozT=new THREE.CanvasTexture(c);oozT.colorSpace=THREE.SRGBColorSpace;return oozT};
export function ooze(c,{r=1.6,T=1,life=4,col='#a6e04a',foes=0,on}={}){c=V(c.x,0,c.z);const w=X.fx.warn('circle',c,0,r,0,T);let t=0,e=null,bT=0;const a0=rnd(0,6);
 return put(dt=>{t+=dt;if(t<T){if(Math.random()<.35){const a=rnd(0,6.283),q=rnd(0,r*t/T);X.fx.p(c.x+Math.cos(a)*q,.1,c.z+Math.sin(a)*q,0,rnd(.6,1.6),0,.45,.3,col,0)}return false}
  if(!e){S.pop(1);X.fx.ring(c,r*1.3,col,.35);e=X.fx.mesh('ooze',()=>new THREE.CircleGeometry(1,40).rotateX(-Math.PI/2),oozTex(),col,life,(m,u)=>{const s=u*life,g=Math.min(1,.3+s*2.6);m.position.set(c.x,.035,c.z);m.rotation.y=a0+s*.12;m.scale.set(r*g*(1+.025*Math.sin(s*5)),1,r*g*(1+.025*Math.cos(s*4.3)));m.material.opacity=Math.min(1,(life-s)*2)},{blending:THREE.NormalBlending});e.sim=e.foe=true;if(foes)foesIn((p,k)=>p.distanceTo(c)<r+k,foes,c);on?.(c)}
  if((bT-=dt)<=0){bT=.16;const a=rnd(0,6.283),q=Math.sqrt(Math.random())*r*.85;X.fx.p(c.x+Math.cos(a)*q,.1,c.z+Math.sin(a)*q,0,rnd(.8,2),0,.6,.32,Math.random()<.4?'#f2ffd0':col,0)}
  if(t>T+.2&&t<T+life-.35&&X.me.pos.distanceTo(c)<r*.9&&(X.me.y||0)<.5)hitMe(c);return t>=T+life},()=>{gone(w);if(e)e.kill=1},(p,s)=>t>T-.01&&t<T+life-.3&&p.distanceTo(c)<r+.25)}
// 줄 안으로 불을 뿜는다. col 은 [심지, 불꽃]
export function flame(o,yaw,{len=6,w=1.6,T=1,life=.9,foes=8,col=['#fff0a0','#ff6a1a'],y=.7,on}={}){o=V(o.x,0,o.z);const W=X.fx.warn('line',o,yaw,w,len,T);let t=0,fired=0,done=new Set;
 return put(dt=>{t+=dt;if(t<T){if(Math.random()<.6){const a=rnd(0,6.283);X.fx.p(o.x+Math.cos(a)*.9,y+rnd(-.3,.5),o.z+Math.sin(a)*.9,-Math.cos(a)*3,0,-Math.sin(a)*3,.28,.35*(.5+t/T),col[1],0)}return false}
  if(!fired){fired=1;S.fire(2);S.whoosh();shake(.18)}const s=t-T,L=len*Math.min(1,s/.18),out=s>life-.15;
  if(!out)for(let i=0;i<6;i++){const sp=rnd(.75,1.1)*len/.42,sd=rnd(-1,1)*w*1.1;X.fx.p(o.x,y+rnd(-.2,.2),o.z,Math.sin(yaw)*sp+Math.cos(yaw)*sd,rnd(-.4,1.4),Math.cos(yaw)*sp-Math.sin(yaw)*sd,rnd(.3,.44),rnd(.7,1.25),i%3?col[1]:col[0],0,.6)}
  const inn=(p,k)=>inLine(p,o,yaw,-.3,L+k*.5,w/2+k*.6);if(!out&&inn(X.me.pos,.3)&&(X.me.y||0)<1.6)hitMe(o);if(foes)foesIn((p,k)=>!done.has(p)&&inn(p,k)&&done.add(p),foes,o,5);if(s<life)return false;on?.();return true},()=>gone(W),(p,s)=>t>T-.01&&inLine(p,o,yaw,-.4,len+.3,w/2+.35))}
// ---------- 안전한 자리 재기 ----------
// 주황 표시가 켜진 곳과 지금 뜨거운 곳. soon 초 안에 터질 것만 보려면 soon 을 넣는다
export function danger(p,soon=9){for(const e of X.fx.live){const k=e.wk;if(!k||e.kill||(1-e.t)*e.life>soon)continue;const d=Math.hypot(p.x-k.pos.x,p.z-k.pos.z);if(k.kind=='circle'?d<k.a+.25:k.kind=='line'?inLine(p,k.pos,k.yaw,-.4,k.b+.4,k.a/2+.35):d<k.a+.25&&Math.abs(Math.atan2(Math.sin(dirTo(k.pos,p)-k.yaw),Math.cos(dirTo(k.pos,p)-k.yaw)))<1.12)return true}
 for(const h of X.haz)if(h.hot?.(p,Math.min(soon,1)))return true;return false}
export function safe(p,r=3.5,also){let n=0,ok=0;for(let i=0;i<25;i++){const a=i*2.4,d=r*Math.sqrt(i/24),q=V(p.x+Math.cos(a)*d,0,p.z+Math.sin(a)*d);if(lim(q.clone(),.35))continue;n++;if(!danger(q)&&!also?.(q))ok++}return n?ok/n:1}
// ---------- 싸움터에서 때마다 저절로 나오기 ----------
const FN={fall,roll,ooze,flame};let tm=[],zi=-1;
export const hazReset=()=>{tm=[];zi=-1};
// 싸움터가 끝나면 저절로 낸 것을 치운다
export function hazClear(){for(const h of[...X.haz])if(h.hz){h.kill();const i=X.haz.indexOf(h);if(i>=0)X.haz.splice(i,1)}}
export function hazTick(dt){const l=ZONES[G.zone]?.haz;if(!l||X.boss)return;if(zi!=G.zone){zi=G.zone;tm=l.map(([,o],i)=>(o.first??2.6)+i*1.7)}
 l.forEach(([k,o],i)=>{if(G.df==0&&i||o.hard&&G.df!=2)return;if((tm[i]-=dt)>0)return;const me=X.me,gap=(o.gap||5)*[1.5,1,.8][G.df]/(ST.bal?.pace||1);
  const shots=[],n=G.df==0?Math.ceil((o.n||1)/2):o.n||1,{gap:_,n:__,first,from,hard,...q}=o,side=k=='roll'||k=='flame';let bad=0;const areas=[];
  for(let j=0;j<n;j++){if(side){const s=Math.random()<.5?-1:1,z=clamp(me.pos.z+(j?rnd(-3.4,3.4):rnd(-1,1)),-ZONES[zi].b+1,-ZONES[zi].a-1),front=(from||'side')=='front',c=front?V(clamp(me.pos.x+(j?rnd(-3,3):rnd(-.7,.7)),cx(z)-hw(z)+1,cx(z)+hw(z)-1),0,Math.max(me.pos.z-9.5,-ZONES[zi].b-.6)):V(cx(z)+s*(hw(z)+.2),0,z),y=front?rnd(-.12,.12):-s*Math.PI/2+rnd(-.14,.14),len=q.len??(front?14:k=='roll'?hw(z)*2+.4:Math.min(6.5,hw(z)*1.35)),w=q.w??(k=='roll'?1.7:1.6);shots.push([c,y,{...q,len,w}]);areas.push(p=>inLine(p,c,y,-.4,len+.4,w/2+.35))}
   else{const a=rnd(0,6.283),d=j?rnd(1.8,4.2):rnd(0,1.1),c=V(me.pos.x+Math.cos(a)*d,0,me.pos.z+Math.sin(a)*d);lim(c,.8);shots.push([c,q]);areas.push(p=>p.distanceTo(c)<(q.r||1.5)+.25)}}
  if(safe(me.pos,3.5,p=>areas.some(f=>f(p)))<.45)bad=1;if(bad){tm[i]=.7;return}tm[i]=gap*rnd(.85,1.15);own=1;try{for(const s of shots)(FN[k]||k)(...s)}finally{own=0}})}
// 처음 나올 때 멈칫하지 않게 미리 한 번씩 꺼낸다
export function hazWarm(){const p=X.me.pos;for(const z of ST.zones)for(const[k,{gap,n,first,from,hard,...q}]of z.haz||[])try{const c=V(p.x+rnd(-2,2),0,p.z-4);k=='roll'||k=='flame'?FN[k](c,0,{...q,T:.05}):(FN[k]||k)(c,{...q,T:.05})}catch(e){console.warn('미리 준비(피할 것)',e)}}
