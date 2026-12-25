// 8번 스테이지 「태엽 궁」: 푸른 새벽의 궁 마당 → 아래로 톱니가 도는 태엽실 → 큰 시계 마당. 바닥의 큰 판이 돌아 적을 실어 나르고, 가운데 태엽을 치면 홱 거꾸로 돈다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,smooth,dirTo,fwd,angd,calm} from '../state.js';import {S} from '../sound.js';import {cx,hw,lim,BC,BR} from '../level.js';import {say,shout,num,boom,hurt,hit,shake,near} from '../combat.js';import {reg,aiming} from '../mobs.js';import {blastSoon,lineSoon} from '../brains.js';import {rockFall,off} from '../boss.js';
import {Boss} from './s8boss.js';
export const DF=()=>G.df??1;                                   // 난이도 0 하, 1 중, 2 상
const clang=(k=1)=>S.clang?S.clang(k):S.count(7+Math.random()*4|0); // 놋쇠 맞는 소리
// ---------- 도우미 ----------
// 구운 물건 하나. 겉그림에 빛과 그늘이 이미 있어 가벼운 재질로 그린다
export const obj=k=>{const s=X.M[k].scene;if(!s.userData.m8){s.traverse(o=>{if(o.isMesh)o.material=new THREE.MeshLambertMaterial({map:o.material.map})});s.userData.m8=1}return s.clone(true)};
const size=k=>{const b=new THREE.Box3().setFromObject(X.M[k].scene);return b.max.y-b.min.y};
const canvas=(n,f)=>{const c=document.createElement('canvas');c.width=c.height=n;f(c.getContext('2d'),n);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t};
const run=(f,kill)=>{const h={t:99,foe:1,run:f,kill};X.haz.push(h);return h},drop=h=>{const i=X.haz.indexOf(h);if(i>=0){X.haz.splice(i,1);h.kill?.()}};
const live=()=>G.mode=='fight'&&(G.phase=='boss'||G.phase=='fight'&&G.left>0);
// ---------- 도는 판 ----------
// {c 가운데, R 반지름, w 지금 빠르기, w0 늘 도는 빠르기, a 각, keys 태엽들}
let D=[],DM,sharp=0;
export const turn={d:null};                                    // 보스방의 판. 보스가 부린다
const keyOn=(d,k)=>d.cd<=0&&k.up>.7;
function flip(d,k,from){if(!keyOn(d,k)||!live())return;const s=d.w>=0?-1:1;d.cd=d.boss?9:2.8;d.sn=1;d.w=s*(d.boss?6:8.5);d.w0=s*Math.abs(d.w0);k.sp=-26*s;S.crack();clang(1.4);shake(.5);G.stop=Math.max(G.stop,.07);
 const p=k.p;X.fx.star(V(p.x,1.3,p.z),4,'#ffe36b',.2);X.fx.burst(V(p.x,1.2,p.z),18,['#ffe08a','#ffffff','#ffb347'],{sp:9});X.fx.ring(d.c,d.R,'#ffe08a',.45);for(let i=0;i<18;i++){const a=i*.349,r=d.R*.95;X.fx.p(d.c.x+Math.sin(a)*r,.2,d.c.z+Math.cos(a)*r,Math.cos(a)*s*7,1.5,-Math.sin(a)*s*7,.5,.5,'#ffe9b0')}
 let n=0;for(const f of X.foes){if(!f.on||f===X.boss||!f.sz||f.pos.distanceTo(d.c)>d.R+f.r)continue;n++;const a=dirTo(d.c,f.pos);hit(f,f.hvy?22:15,{up:f.hvy?5:6.5,kb:1,from:d.c.clone(),color:'#ffe08a',stopMs:40});if(!f.on)continue;const q=f.hvy?.6:1;f.v.set((Math.sin(a)*9+Math.cos(a)*s*9)*q,0,(Math.cos(a)*9-Math.sin(a)*s*9)*q);f.fl8=1.15;f.dz=Math.max(f.dz||0,.7)}
 if(n>=2)num(V(p.x,3,p.z),n+'마리 휙!','#ffe36b',1.5);else num(V(p.x,3,p.z),'거꾸로!','#ffe36b',1.4);d.on?.(d,k)}
// 날아간 적이 벽에 닿으면 쿵
function slam(f,dt){f.fl8-=dt;const c=cx(f.pos.z),w=hw(f.pos.z)-f.r,sd=G.phase=='boss'?off(f.pos)>BR-f.r-.12:Math.abs(f.pos.x-c)>w-.04||f.pos.z>G.hi-.04||f.pos.z<G.lo+.04;if(!sd||f.fl8>1.05)return;f.fl8=0;const p=f.pos.clone();S.heavy(.8);clang(1);shake(.22);X.fx.ring(p,2,'#ffe08a',.3);X.fx.rocks(p,6,'#d8a84a',6,.16);num(V(p.x,2.2,p.z),'쿵!','#ffe36b',1.3);f.v.multiplyScalar(-.35);hit(f,f.hvy?40:32,{up:5,kb:0,color:'#ffe08a',stopMs:45,from:G.phase=='boss'?BC.clone().multiplyScalar(2).sub(p):V(p.x*2-c,0,p.z)})}
function discs(dt){for(const d of D){d.cd=Math.max(0,d.cd-dt);d.w+=(d.w0-d.w)*(1-Math.exp(-(d.sn>0?2.6:4)*dt));d.sn-=dt;const da=d.w*dt;d.a+=da;d.m.rotation.y=d.a;d.m.visible=Math.abs(X.me.pos.z-d.c.z)<48;
  // 위에 선 졸개를 실어 나른다. 영웅은 밀지 않는다
  if(Math.abs(d.w)>.02){const s=Math.sin(da),c=Math.cos(da);for(const f of X.foes)if(f.on&&f!==X.boss&&!f.fly&&f.sz&&f.y<.3&&f.st!='rush'){const x=f.pos.x-d.c.x,z=f.pos.z-d.c.z;if(x*x+z*z<d.R*d.R){f.pos.x=d.c.x+x*c+z*s;f.pos.z=d.c.z+z*c-x*s;lim(f.pos,f.r)}}}
  for(const k of d.keys){k.up+=((k.want?1:0)-k.up)*Math.min(1,dt*7);if(k.r){const a=k.a0+d.a;k.p.set(d.c.x+Math.sin(a)*k.r,0,d.c.z+Math.cos(a)*k.r)}k.sp=(k.sp||0)*Math.exp(-dt*2.2);k.spin+=(k.sp+(d.cd>0?-d.w*.6:d.w*2.4))*dt;k.g.visible=k.up>.03&&d.m.visible;k.g.position.set(k.p.x,(k.up-1)*1.9,k.p.z);k.g.rotation.y=k.spin;const rd=keyOn(d,k)&&live();k.g.scale.setScalar(rd?1+Math.sin(G.t*7)*.045:1);k.o.on=k.up>.7;if(rd&&Math.random()<.35)X.fx.p(k.p.x+rnd(-.7,.7),rnd(.4,1.8),k.p.z+rnd(-.7,.7),0,1.3,0,.5,.32,'#ffe9a0',-1);k.ring.visible=rd;if(rd){k.ring.position.set(k.p.x,.07,k.p.z);k.ring.scale.setScalar(1.15+.14*Math.sin(G.t*7))}}}
 for(const f of X.foes)if(f.fl8>0&&f.on)slam(f,dt)}
// ---------- 피할 것 네 가지. 예고, 판정, 물건이 한 묶음이라 끊기면 함께 사라진다 ----------
// 굴러오는 톱니. 치면 되돌아가 적을 친다
export function cog(p,yaw,len,{T=1.05,sp=11,r=.95,foes=26}={}){const w=X.fx.warn('line',p.clone(),yaw,r*2,len,T),m=obj('k_cog'),f=fwd(yaw),q=p.clone(),o={p:q,r:r+.2,on:false},hs=new Set;let t=0,u=0,back=0,s=1;m.scale.setScalar(r);m.rotation.order='YXZ';m.rotation.y=yaw;X.scene.add(m);X.props.push(o);S.warn();
 o.strike=()=>{if(back)return;back=1;s=-1.35;hs.clear();G.reflect++;S.jar();clang(1.3);num(V(q.x,2.4,q.z),'되받아치기!','#7ff5ea',1.35);X.fx.star(V(q.x,1,q.z),3,'#7ff5ea',.18)};
 const end=()=>{X.scene.remove(m);X.props=X.props.filter(e=>e!==o);for(const e of w)e.kill=1};
 return run(dt=>{t+=dt;const k=clamp(t/T,0,1);if(t<T)q.copy(p).addScaledVector(f,-1.2+k*1.2);else{o.on=true;u+=sp*s*dt;q.copy(p).addScaledVector(f,u);m.rotation.x+=sp*s*dt/r;if(Math.random()<.6)X.fx.p(q.x+rnd(-.3,.3),.15,q.z+rnd(-.3,.3),0,rnd(1,3),0,.35,.35,'#ffd98a',6);
   if(!back&&X.me.pos.distanceTo(q)<r+.32&&(X.me.y||0)<1.5)hurt(q.clone());for(const g of near(q,r))if(g!==X.boss&&!hs.has(g)){hs.add(g);hit(g,back?foes*1.8:foes*.7,{up:7,kb:5,from:q.clone().addScaledVector(f,-s),color:back?'#7ff5ea':'#ffe08a',stopMs:40})}}
  m.position.set(q.x,r*(t<T?Math.min(1,.2+k):1)+Math.abs(Math.sin(u*3))*.05,q.z);if(u<len&&u>-3&&t<9)return false;X.fx.rocks(V(q.x,.6,q.z),9,'#8a8f9a',6,.2);S.jar();end();return true},end)}
// 바닥에서 스며 나오는 녹물. 퍼지기 전에 주황으로 알리고, 퍼진 뒤에는 풀빛
let ooze;const oozeT=()=>ooze||=canvas(128,(g,n)=>{g.translate(n/2,n/2);const blob=(r,c)=>{g.fillStyle=c;g.beginPath();for(let i=0;i<=40;i++){const a=i/40*6.283,q=r*(1+.07*Math.sin(a*5+1)+.05*Math.sin(a*9));g.lineTo(Math.cos(a)*q,Math.sin(a)*q)}g.fill()};blob(56,'rgba(24,92,74,.85)');blob(50,'rgba(62,170,118,.92)');blob(40,'rgba(96,206,140,.95)');g.fillStyle='rgba(220,255,214,.75)';for(const[x,y,r]of[[-18,-16,7],[-8,-24,3.5],[16,12,5],[22,-6,3],[-14,20,4]]){g.beginPath();g.arc(x,y,r,0,7);g.fill()}});
export function seep(c,r=1.9,{T=1.15,life=3.4}={}){c=c.clone().setY(0);const w=X.fx.warn('circle',c,0,r,0,T);let t=0,e;const end=()=>{for(const q of w)q.kill=1;if(e)e.kill=1};return run(dt=>{t+=dt;if(t<T){if(Math.random()<.3)X.fx.p(c.x+rnd(-1,1)*r*.6,.1,c.z+rnd(-1,1)*r*.6,0,rnd(1,2),0,.5,.3,'#7fe0a0',3);return false}
  if(!e){S.pop(3);const a=rnd(0,6);e=X.fx.mesh('ooze',()=>new THREE.PlaneGeometry(2,2).rotateX(-Math.PI/2),oozeT(),'#ffffff',life,(m,k)=>{m.position.set(c.x,.055,c.z);m.rotation.y=a;const q=Math.min(1,k*9)*(1+Math.sin(k*40)*.015);m.scale.setScalar(r*1.12*(.35+.65*(1-(1-q)**2)));m.material.opacity=k>.82?(1-k)/.18:1},{blending:THREE.NormalBlending});e.sim=true;X.fx.burst(V(c.x,.2,c.z),12,['#7fe0a0','#c8ffd0'],{sp:4})}
  const u=t-T;if(Math.random()<.22)X.fx.p(c.x+rnd(-1,1)*r*.7,.1,c.z+rnd(-1,1)*r*.7,0,rnd(.8,1.8),0,.6,.35,'#a8f0b8',1);if(u>.12&&u<life-.45&&X.me.pos.distanceTo(c)<r-.12&&(X.me.y||0)<.5)hurt(c);return u>life},end)}
// 불을 뿜는 놋화로
export function jet(p,yaw,len,{T=1.1,dur=.75,w=1.5,y=.75,foes=16}={}){const e=X.fx.warn('line',p.clone().setY(0),yaw,w,len,T),f=fwd(yaw);let t=0,on=0;const hs=new Set;return run(dt=>{t+=dt;if(t<T){if(Math.random()<.4+t*.5)X.fx.p(p.x+f.x*.5,y,p.z+f.z*.5,f.x*rnd(.5,2),rnd(.3,1.4),f.z*rnd(.5,2),.4,.3+t*.35,'#ffb14a',-1);return false}
  if(!on){on=1;S.fire(1);S.whoosh()}const u=t-T,L=len*Math.min(1,u/.16);for(let i=0;i<5;i++){const s=rnd(.8,1.15)*len/.42;X.fx.p(p.x+f.x*.5+rnd(-.15,.15),y+rnd(-.1,.15),p.z+f.z*.5+rnd(-.15,.15),f.x*s+rnd(-1.6,1.6),rnd(-.4,1.6),f.z*s+rnd(-1.6,1.6),rnd(.32,.5),rnd(.9,1.7),['#fff0b0','#ffc04a','#ff7a2a','#e8482a'][i%4],-2,1.4,.5)}
  const inb=q=>{const x=q.x-p.x,z=q.z-p.z,l=x*f.x+z*f.z;return l>0&&l<L+.2&&Math.abs(x*f.z-z*f.x)<w/2+.1};if(inb(X.me.pos)&&(X.me.y||0)<1.8)hurt(p);for(const g of X.foes)if(g.on&&g!==X.boss&&!hs.has(g)&&inb(g.pos)){hs.add(g);hit(g,foes,{up:6,kb:3,from:p,color:'#ffb14a',quiet:true})}return u>dur},()=>{for(const q of e)q.kill=1})}
// 위에서 떨어지는 놋추
export const weight=(c,r=1.7,T=1.1)=>rockFall(c.clone().setY(0),r,T,()=>{const g=new THREE.Group(),m=obj('k_drop');m.scale.setScalar(1.35);m.position.y=-.6;g.add(m);return g},'#d8a84a');
// ---------- 졸개 ----------
const kid=(m,n)=>m['_'+n]??=m.b.getObjectByName(n);
const stopAll=(m,w)=>{for(const e of m.w8||[])e.kill=1;m.w8=null;if(m.h8){drop(m.h8);m.h8=null}};
// 태엽쥐: 줄 돌진 두 번. 태엽이 다 풀리면 멈춰 서서 스스로 감는다
reg('cmouse',{m:'cmouse',hp:46,tint:'#ffffff',cr:[.25,0,.56,-.42],think(m,dt,d,a){
  if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*8);if(d>3)m.v.lerp(fwd(a+Math.sin(G.t*3+m.ph)*.9,3.4),Math.min(1,dt*5));if(m.t<=0){if(d<8.5&&aiming()<4){m.run8=2;aimM(m,a)}else m.t=.35}}
  else if(m.st=='aim'){m.v.multiplyScalar(.8);m.sqv-=dt*8;m.yaw=m.dir;m.b.position.z-=.12;if(m.t<=0){m.w8=null;m.w=null;m.st='rush';m.t=.52;S.dodge()}}
  else if(m.st=='rush'){m.v.copy(fwd(m.dir,15.5));if(Math.random()<.6)X.fx.p(m.pos.x,.25,m.pos.z,rnd(-1,1),1,rnd(-1,1),.35,.3,'#ffd98a',4);if(d<1.15)hurt(m.pos);if(lim(m.pos,m.r)||m.t<=0){m.v.multiplyScalar(.15);if(--m.run8>0)aimM(m,a,.8);else{m.st='rest';m.t=m.open=1.7;num(V(m.pos.x,2,m.pos.z),'틱… 틱…','#ffe9b0',1);S.count(1)}}}
  else if(m.t<=0){m.st='go';m.t=rnd(.7,1.3)}},
 take(m,d){clang();if(m.st=='rush'){m.st='go';m.t=1}return d},
 tick(m,dt){const k=kid(m,'key');if(k)k.rotateY(dt*(m.st=='rush'?26:m.st=='aim'?-9:m.st=='rest'?(m.t>.7?.6:-14):3));if(m.st=='rest'&&m.on){m.b.rotation.z+=Math.sin(G.t*22)*.05*(m.t>.7?1:.2);m.b.rotation.x+=.14}}});
const aimM=(m,a,T=.85)=>{m.st='aim';m.t=T;m.dir=a;m.w=X.fx.warn('line',m.pos.clone().setY(0),a,1.6,8.6,T)};
// 팽이: 빙글빙글 맴돌다가 들이받는다. 세게 치면 팅 튕겨 나가 다른 적을 맞힌다
reg('ctop',{m:'ctop',hp:58,tint:'#ffffff',cr:[.24,0,.93,.02],think(m,dt,d,a){
  if(m.st=='go'){const q=a+(m.ph>3?1.35:-1.35)*(d<5?1:.35);m.v.lerp(fwd(q,4.6),Math.min(1,dt*4));if(m.t<=0){if(d<8&&aiming()<4){m.st='aim';m.t=.95;m.dir=a;m.w=X.fx.warn('line',m.pos.clone().setY(0),a,1.7,9.5,.95);S.charge(0)}else m.t=.3}}
  else if(m.st=='aim'){m.v.multiplyScalar(.82);if(m.t<=0){m.w=null;m.st='rush';m.t=.68;S.whoosh()}}
  else if(m.st=='rush'){m.v.copy(fwd(m.dir,14));if(Math.random()<.7)X.fx.p(m.pos.x,.1,m.pos.z,rnd(-2,2),rnd(1,2),rnd(-2,2),.3,.35,'#ffe08a',5);if(d<1.2)hurt(m.pos);if(lim(m.pos,m.r)||m.t<=0){m.st='rest';m.t=m.open=1.35;m.v.multiplyScalar(.2)}}
  else if(m.t<=0){m.st='go';m.t=rnd(.9,1.6)}},
 take(m,d,yaw,kb,up){clang();if(m.st=='rush'){m.st='go';m.t=1}if((d>7||up>=6)&&G.t-(m.rcT??-9)>1.1&&m.hp>d){m.rcT=G.t;m.rc=.75;m.rcD=yaw;m.rcH=new Set([m]);S.pop(4)}return d},
 tick(m,dt){if(!m.on)return;const wob=m.st=='rest';m.b.rotation.y+=(m.sp8=(m.sp8||0)+dt*(m.rc>0?34:wob?4:m.st=='go'?13:30))%6.283;m.b.rotation.z+=wob?Math.sin(G.t*9)*.34:Math.sin(G.t*5+m.ph)*.07;m.b.rotation.x+=wob?Math.cos(G.t*9)*.34:0;
  if(m.rc>0){m.rc-=dt;const f=fwd(m.rcD,14*Math.min(1,m.rc*2.4));m.v.x=f.x;m.v.z=f.z;const w=hw(m.pos.z)-m.r-.05,c=cx(m.pos.z);if(Math.abs(m.pos.x-c)>w){m.rcD=-m.rcD;m.pos.x=c+Math.sign(m.pos.x-c)*(w-.05);S.count(6)}if(m.pos.z>G.hi-.1||m.pos.z<G.lo+.1)m.rcD=Math.PI-m.rcD;for(const f of near(m.pos,m.r+.1))if(!m.rcH.has(f)&&f!==X.boss){m.rcH.add(f);clang(1.2);num(V(f.pos.x,2.1,f.pos.z),'탁!','#ffe08a',1.2);hit(f,24,{up:7,kb:6,from:m.pos.clone(),color:'#ffe08a',stopMs:36})}}}});
// 놋종: 제자리에서 종을 친다. 작은 울림 다음에 큰 울림. 세게 치면 저도 울려서 둘레가 어질어질하다
const ring2=m=>{const c=m.pos.clone().setY(0);let t=0,k=0;m.w8=[...X.fx.warn('circle',c,0,2.3,0,1.1)];m.h8=run(dt=>{t+=dt;if(!m.on||m.st!='aim')return true;if(k==0&&t>=1.1){k=1;bong(c,2.3);m.sw=1;m.w8=[...X.fx.warn('circle',c,0,3.9,0,.8)]}if(k==1&&t>=1.9){k=2;bong(c,3.9);m.sw=1;m.w8=null;m.h8=null;m.st='rest';m.t=m.open=1.5;return true}return false},()=>{for(const e of m.w8||[])e.kill=1})};
const bong=(c,r)=>{clang(1.6);S.heavy(.5);shake(.16);for(let i=0;i<2;i++)X.fx.ring(c,r*(1.05+i*.12),i?'#ffffff':'#ffe08a',.4+i*.1);if(X.me.pos.distanceTo(c)<r+.12&&(X.me.y||0)<1.6)hurt(c)};
reg('cbell',{m:'cbell',hp:128,tint:'#ffffff',heavy:1,cr:[.3,.0,.9,-.2],think(m,dt,d,a){if(m.st!='rest')m.yaw+=angd(a,m.yaw)*Math.min(1,dt*3);if(m.st=='go'&&m.t<=0){if(d<4.6&&aiming()<4){m.st='aim';m.t=9;S.warn();ring2(m)}else{m.vy=4.5;m.v.copy(fwd(a,3.2));m.t=rnd(.9,1.3)}}else if(m.st=='rest'&&m.t<=0){m.st='go';m.t=rnd(.8,1.4)}},
 take(m,d,yaw,kb,up){clang(1.2);m.sw=Math.max(m.sw||0,.5);if((d>9||up>=7)&&G.t-(m.bgT??-9)>2.6&&m.hp>d){m.bgT=G.t;m.sw=1;let n=0;for(const f of X.foes)if(f!==m&&f.on&&f.sz&&f!==X.boss&&f.pos.distanceTo(m.pos)<3.6){f.dz=Math.max(f.dz||0,1);if(!f.hvy){f.unwarn();if(f.st!='rest'){f.st='go';f.t=1.1}}n++}X.fx.ring(m.pos,3.6,'#ffe08a',.5);if(n)num(V(m.pos.x,2.8,m.pos.z),'댕~ 어질어질','#ffe9a0',1.2)}return d},
 free(m){stopAll(m)},gone(m){stopAll(m)},tick(m,dt){m.sw=Math.max(0,(m.sw||0)-dt*.8);m.b.rotation.z+=Math.sin(G.t*13)*.24*m.sw;if(m.st=='aim'&&m.on)m.b.rotation.x+=-.1+Math.sin(G.t*24)*.03}});
// 태엽나비: 한 번 꺾어 내리꽂는다. 꺾이는 길까지 바닥에 보인다
reg('cmoth',{m:'cmoth',hp:34,tint:'#ffffff',fly:1.25,cr:[.2,0,.42,-.16],think(m,dt,d,a){
  if(m.st=='go'){const w=a+Math.sin(G.t*1.1+m.ph)*1.35,q=d>5?4.6:d<3?-3.2:1.6;m.yaw+=angd(a,m.yaw)*Math.min(1,dt*7);m.v.lerp(fwd(w,q),Math.min(1,dt*3));m.dive=1;if(m.t<=0){if(d<7.5&&X.foes.filter(f=>f.kind=='cmoth'&&f.st=='aim').length<2&&aiming()<4){m.st='aim';m.t=.95;const s=m.ph>3?1:-1,p=m.pos.clone().setY(0),mid=p.clone().lerp(X.me.pos,.5);mid.y=0;mid.add(fwd(a+s*1.57,2.1));lim(mid,.6);m.d1=dirTo(p,mid);m.l1=p.distanceTo(mid);m.d2=dirTo(mid,X.me.pos);m.l2=Math.max(3.5,mid.distanceTo(X.me.pos)+1.8);m.w=[...X.fx.warn('line',p,m.d1,1.3,m.l1,.95),...X.fx.warn('line',mid,m.d2,1.3,m.l2,1.18)];m.w8=m.w;S.flap()}else m.t=.3}}
  else if(m.st=='aim'){m.yaw=m.d1;m.pitch=-.35;m.v.multiplyScalar(.8);m.dive=1.3;if(m.t<=0){m.w=null;m.st='rush';m.leg=1;m.t=m.l1/17;S.dodge()}}
  else if(m.st=='rush'){const q=m.leg==1?m.d1:m.d2;m.yaw=q;m.pitch=.5;m.dive=.42;m.v.copy(fwd(q,17));X.fx.p(m.pos.x,m.y+.5,m.pos.z,0,0,0,.28,.45,m.leg==1?'#7fe8dc':'#ffd08a');if(d<1.05)hurt(m.pos);if(m.t<=0){if(m.leg==1){m.leg=2;m.t=m.l2/17;S.dodge()}else{m.st='go';m.w8=null;m.pitch=0;m.dive=1;m.open=.8;m.t=rnd(1.5,2.4);m.v.multiplyScalar(.2)}}}},
 take(m,d){clang(.7);return d},free(m){stopAll(m)},gone(m){stopAll(m)},
 tick(m){if(m.st=='rush'&&(m.dz>0||m.y>2)){stopAll(m);m.st='go';m.t=1.1;m.pitch=0;m.dive=1}if(m.w8&&!m.w&&m.st=='go')stopAll(m);const s=m.st=='rush'?.9+Math.sin(G.t*50)*.1:Math.sin(G.t*(m.st=='aim'?34:19)+m.ph)*.62-.1,l=kid(m,'wL'),r=kid(m,'wR');if(l){l.rotation.y=-s;r.rotation.y=s}}});
// ---------- 장소 ----------
const GAP=[110.4,119.6],BM=115,GATE=[67.5,74.5,81.5],BOB=[33,37,41];
let hT=0,hN=0,bA=0,bLock=0,bT=0;
// 싸움터마다의 빛 [자리, 해 빛깔, 해 세기, 하늘빛 세기]
const LIT=[[0,'#cfe0ff',.92,1],[26,'#cfe0ff',.92,1],[44,'#ffd9b0',1.12,.95],[62,'#ffe0b8',1.15,.95],[90,'#ffc98a',.95,.9],[107,'#ffc07a',.95,.92],[125,'#c8dcff',1.05,1.05],[180,'#e2ecff',1.12,1.08]].map(l=>[l[0],new THREE.Color(l[1]),l[2],l[3]]);const LC=new THREE.Color;
// 구운 빛 지도를 길에 입힌다. 끊긴 다리 자리는 비운다
const LM={v:{value:null},on:{value:0}};
const lit=(m,gap)=>{m.onBeforeCompile=s=>{s.uniforms.lm=LM.v;s.uniforms.lo=LM.on;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 w8;').replace('#include <begin_vertex>','#include <begin_vertex>\nw8=(modelMatrix*vec4(position,1.)).xyz;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 w8;uniform sampler2D lm;uniform float lo;').replace('#include <map_fragment>',(gap?`if(w8.z<-${GAP[0].toFixed(2)}&&w8.z>-${GAP[1].toFixed(2)})discard;\n`:'')+'#include <map_fragment>\nif(lo>.5){vec3 l8=texture2D(lm,vec2(w8.x/28.+.5,(w8.z+190.)/205.)).rgb;diffuseColor.rgb*=l8*2.;}')};m.customProgramCacheKey=()=>'k8'+(gap?1:0);m.needsUpdate=true};
// 도는 톱니들: 한 벌로 묶어 그린다. {x,y,z,r 크기,w 빠르기,tx,tz 기울기}
class Cogs{constructor(W,k,l){const src=X.M[k].scene;let o;src.updateMatrixWorld(true);src.traverse(q=>{if(q.isMesh)o=q});this.mx=o.matrixWorld.clone();this.l=l;this.m=new THREE.InstancedMesh(o.geometry,new THREE.MeshLambertMaterial({map:o.material.map}),l.length);this.m.frustumCulled=false;W.s.add(this.m);this.o=new THREE.Object3D;this.o.rotation.order='ZXY';this.t=new THREE.Matrix4}
 upd(t,u){let n=0;const o=this.o;for(const g of this.l){if(g.hide||-g.z<u-(X.boss?22:13)||-g.z>u+(X.boss?40:42))continue;o.position.set(g.x,g.y,g.z);o.rotation.set(g.tx||0,(g.a||0)+t*g.w,g.tz||0);o.scale.setScalar(g.r);o.updateMatrix();this.m.setMatrixAt(n++,this.t.multiplyMatrices(o.matrix,this.mx))}this.m.count=n;this.m.visible=n>0;this.m.instanceMatrix.needsUpdate=true}}
const ALL=['blob','front','back','lanes','ring'];
// 무리 [하, 중, 상]
const WV=[
 [[[['cmouse',4,1.05,'front']],[['cmouse',5,1.05,'blob']],[['cmouse',4,1.05,'ring'],['cmoth',2,1.1,'back']]],
  [[['cmouse',4,1.05,'front']],[['cmoth',4,1.1,'back'],['cmouse',3,1.05,'blob']],[['cmouse',5,1.05,'ring'],['cmoth',4,1.1,'sides']]],
  [[['cmouse',5,1.05,'front']],[['cmoth',5,1.1,'back'],['cmouse',4,1.05,'blob']],[['ctop',2,1.15,'sides'],['cmouse',5,1.05,'ring'],['cmoth',3,1.1,'back']]]],
 [[[['ctop',3,1.15,'front']],[['ctop',4,1.15,'blob'],['cmouse',2,1.05,'back']],[['cbell',1,1.5,'back'],['ctop',4,1.15,'front']]],
  [[['ctop',4,1.15,'front']],[['ctop',4,1.15,'blob'],['cmouse',4,1.05,'back']],[['cbell',1,1.5,'back'],['ctop',5,1.15,'ring']]],
  [[['ctop',5,1.15,'front']],[['ctop',4,1.15,'blob'],['cmoth',4,1.1,'back']],[['cbell',2,1.5,'sides'],['ctop',5,1.15,'ring']]]],
 [[[['cmoth',5,1.1,'front']],[['cbell',1,1.5,'back'],['cmoth',4,1.1,'sides']],[['cmoth',5,1.1,'ring'],['cmouse',3,1.05,'front']]],
  [[['cmoth',6,1.1,'front']],[['cbell',2,1.5,'sides'],['cmoth',4,1.1,'back']],[['cmouse',5,1.05,'front'],['cmoth',5,1.1,'back']]],
  [[['cmoth',6,1.1,'front'],['cbell',1,1.5,'back']],[['cbell',2,1.5,'sides'],['cmoth',6,1.1,'back']],[['cbell',1,1.5,'back'],['cmouse',5,1.05,'front'],['cmoth',5,1.1,'back']]]],
 [[[['ctop',4,1.15,'lanes']],[['cbell',1,1.55,'back'],['cmouse',4,1.05,'front']],[['ctop',4,1.15,'ring'],['cmoth',4,1.1,'back']]],
  [[['ctop',4,1.15,'lanes'],['cmouse',3,1.05,'back']],[['cbell',2,1.55,'back'],['ctop',4,1.15,'front']],[['cbell',1,1.55,'back'],['cmouse',4,1.05,'front'],['cmoth',5,1.1,'ring']]],
  [[['ctop',5,1.15,'lanes'],['cmoth',4,1.1,'back']],[['cbell',2,1.55,'back'],['ctop',5,1.15,'front'],['cmouse',3,1.05,'back']],[['cbell',2,1.55,'sides'],['cmouse',5,1.05,'front'],['cmoth',5,1.1,'ring']]]]];
export default{no:8,name:'태엽 궁',bgm:'bgm3',files:['cmouse','ctop','cbell','cmoth','jjk','k_pillar','k_gear','k_gearb','k_wall','k_tower','k_lamp','k_key','k_bob','k_cog','k_drop','k_fire','k_bridge','jar','gate'],par:300,cap:4,
 curve:u=>2.6*Math.sin(u/19+.6)+.6*Math.sin(u/8.1+1),door:155.5,spring:149,mid:88,midGate:false,springColor:0xffe0a0,
 zones:[{a:13,b:28,w:5.4,n:'새벽 앞마당',waves:WV[0][1]},{a:46,b:62,w:6,n:'해시계 마당',waves:WV[1][1],gift:1},{a:92,b:107,w:5.8,n:'태엽실',waves:WV[2][1]},{a:127,b:143,w:6.4,n:'큰 시계 마당',waves:WV[3][1],gift:1}],
 jars:[[8,1],[31,-1],[35,1],[43.5,-1],[65,1],[78,-1],[86.5,1],[109,-1],[122,1],[146,-1],[146.8,-1],[152,1]],
 look:{a:{heap:['#ffd98a','#d8a84a','#b9c8e6'],floor:'k8a',side:'grass',form:'hill',mist:'spark',top:0x2b4f9a,mid:0x8fa8dc,bot:0xffd2b0,fog:0xa8b8dc,sun:0xffe8d0,si:2.9,hs:0xc4d6ff,hg:0x8f94b4,hi:1.7,near:24,far:60,floorTint:0xd8e0f4,sideTint:0x8fb0c8},
  b:{heap:['#ffd98a','#d8a84a','#8a93a8'],floor:'k8b',side:'k8c',form:'cliff',mist:'ember',top:0x131c42,mid:0x2f4478,bot:0x7d6a78,fog:0x3d4a74,sun:0xfff0d8,si:2.9,hs:0xb8c8ff,hg:0x9a7a68,hi:1.75,near:20,far:56,floorTint:0xc2cae4,sideTint:0xb0b8d8}},
 dress(W){const P={},put=(k,u,x,y,s,r,o)=>(P[k]||=[]).push({u,x,y,s,r,...o}),glow=[];
  const e=(u,sd,d)=>cx(-u)+sd*(hw(-u)+d),yaw=(u,sd)=>Math.atan2(e(u+1,sd,0)-e(u-1,sd,0),-2);
  // 앞마당: 담장, 기둥, 석등, 담 너머 시계 누각
  for(const sd of[-1,1]){for(let u=-13,i=0;u<84;i++){const du=5.95,m=u+du/2,x0=e(u,sd,1.15),x1=e(u+du,sd,1.15),r=Math.atan2(x1-x0,-du)+Math.PI/2;if(!(sd>0&&m>50&&m<57))put('k_wall',m,(x0+x1)/2,-.1,1,r);u+=Math.cos(Math.atan2(x1-x0,du))*du}
   for(let u=2;u<86;u+=8.4)put('k_pillar',u,e(u,sd,.72),0,1,u);
   for(let u=6.2;u<86;u+=8.4){const x=e(u,sd,.62);put('k_lamp',u,x,0,1,0);glow.push([x,1.5,-u])}}
  for(const[u,sd,d,s,r]of[[17,-1,6.2,1,.9],[33,1,6,1.05,-.85],[56,-1,6.6,1.15,1],[53.5,1,3.6,.72,-1.1],[72,1,6,1,-.8],[84,-1,6.5,1.1,.7],[4,1,7,.95,-.7]])put('k_tower',u,e(u,sd,d),.5,s,r);
  // 태엽실: 놋 난간 대신 기둥과 등. 아래는 끝없이 도는 톱니
  for(const sd of[-1,1]){for(let u=90;u<153;u+=6.3)if(u<GAP[0]-.6||u>GAP[1]+.6){put('k_pillar',u,e(u,sd,.42),0,.92,u);}for(let u=93.1;u<153;u+=6.3)if(u<GAP[0]-.6||u>GAP[1]+.6){const x=e(u,sd,.36);put('k_lamp',u,x,0,.95,0);glow.push([x,1.45,-u])}}
  W.round(16,(i,u,x,a,b)=>{put(i%2?'k_lamp':'k_pillar',u,x,0,i%2?1.15:1.12,i);if(i%2)glow.push([x,1.8,-u])});
  for(const[u,x,s,r]of[[100,-15,1.5,.5],[121,15,1.6,-.6],[140,-17,1.7,.6],[184,-11,1.9,.35],[185,11.5,1.9,-.35]])put('k_tower',u,x,-6.5,s,r);
  for(const k in P)W.put(k,size(k),P[k]);W.glow(glow,0xffd08a);
  // 톱니 바다와 벽의 톱니
  const A=[],B=[];for(let u=92,i=0;u<196;u+=4.6,i++)for(const sd of[-1,1]){const w=hw(-u),q=(i*37%11)/11,z=-(u+q*2);(i%2?A:B).push({x:cx(-u)+sd*(w+4.2+q*3),y:-3.2-q*3.4,z,r:3+q*2.2,w:(i%2?1:-1)*sd*(.34-q*.12),a:q*6,tx:sd*0,tz:sd*(.12+q*.2)});(i%2?B:A).push({x:cx(-u)+sd*(w+11+q*6),y:-7-q*4,z:z-1.5,r:5+q*3,w:-sd*.16,a:q})}
  for(let i=0;i<5;i++)(i%2?A:B).push({x:cx(-BM)+(i-2)*2.7,y:-4-(i*3%4),z:-(GAP[0]+1.2+i*1.9),r:2.5+i%3*.6,w:i%2?.45:-.4});
  for(const[u,sd]of[[21,-1],[50,1],[52.6,1],[60,-1]])A.push({x:e(u,sd,sd>0?1.5:.95),y:u==52.6?.9:2.5,z:-u,r:u==52.6?1.1:1.5,w:sd*.6,tz:-sd*Math.PI/2});
  // 맞물려 여닫는 문
  this.gt=GATE.map((u,i)=>{const l=[-1,1].map(s=>{const g={x:0,y:1.55,z:-u-(s>0?.12:-.12),r:2,w:0,a:0,tx:Math.PI/2};A.push(g);return{g,s}});return{u,l,k:0,T:i*1.1,f:0}});
  this.cA=new Cogs(W,'k_gear',A);this.cB=new Cogs(W,'k_gearb',B);
  // 도는 판
  const tx=new THREE.TextureLoader().load('assets/k8disc.webp');tx.colorSpace=THREE.SRGBColorSpace;tx.anisotropy=8;DM=new THREE.MeshLambertMaterial({map:tx,transparent:true,depthWrite:false,color:0xe6e8f2});const dg=new THREE.CircleGeometry(1,64).rotateX(-Math.PI/2),rg=new THREE.RingGeometry(.86,1,36).rotateX(-Math.PI/2),rm=new THREE.MeshBasicMaterial({color:0xffe9a0,transparent:true,opacity:.8,depthWrite:false});
  const disc=(u,R,w,keys=[[0,0]],boss)=>{const m=new THREE.Mesh(dg,DM);m.scale.setScalar(R);m.position.set(boss?0:cx(-u),.03,-u);m.receiveShadow=true;m.renderOrder=1;W.s.add(m);return{u,c:m.position.clone().setY(0),R,w,wi:w,w0:w,a:0,cd:0,sn:0,m,boss,keys:keys.map(([r,a0])=>{const g=obj('k_key');g.traverse(o=>o.castShadow=true);const ring=new THREE.Mesh(rg,rm);ring.renderOrder=3;W.s.add(g,ring);return{r,a0,g,ring,p:V(m.position.x,0,m.position.z),up:1,want:1,spin:0}})}};
  this.D=[disc(20.5,3.8,.42),disc(54,5.1,-.4),disc(95.7,3.3,.5),disc(103,3.3,-.5),disc(135,5.6,.36),disc(167,9.4,.12,[[6.2,0],[6.2,2.094],[6.2,4.189]],1)];
  // 시계추: 문틀 셋
  this.bb=BOB.map((u,i)=>{const x=cx(-u),g=new THREE.Group(),m=obj('k_bob');m.traverse(o=>o.castShadow=true);g.add(m);g.position.set(x,6.05,-u);W.s.add(g);const f=new THREE.Mesh(new THREE.BoxGeometry(hw(-u)*2+2.4,.42,.42),new THREE.MeshLambertMaterial({color:0x9c3a34}));f.position.set(x,6.15,-u);W.s.add(f);const s=new THREE.Mesh(new THREE.PlaneGeometry(hw(-u)*2,1.35).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0xff7a1e,transparent:true,opacity:.3,depthWrite:false}));s.position.set(x,.05,-u);s.renderOrder=3;W.s.add(s);return{u,g,f,s,x,i,ph:i*1.9,hold:0,bx:x}});
  // 도는 다리와 벼랑 끝
  this.br=obj('k_bridge');this.br.position.set(cx(-BM),0,-BM);W.s.add(this.br);const fc=new THREE.Mesh(new THREE.PlaneGeometry(6.4,9),W.mt.b.side.clone());fc.material.vertexColors=false;fc.material.onBeforeCompile=()=>{};fc.position.set(cx(-GAP[1]),-4.5,-GAP[1]);W.s.add(fc);this.lk=obj('k_key');this.lk.scale.setScalar(.85);W.s.add(this.lk);
  // 불 뿜는 화로 넷(태엽실)
  this.fr=[[93.6,-1],[98.6,1],[101.4,-1],[105.6,1]].map(([u,sd])=>{const g=obj('k_fire'),p=V(e(u,sd,-.75),0,-u);g.position.copy(p);g.rotation.y=-sd*Math.PI/2;W.s.add(g);return{p,yaw:-sd*Math.PI/2,len:hw(-u)*2-1.6}});
  lit(W.mt.a.floor);lit(W.mt.a.side);lit(W.mt.b.floor,1);lit(W.mt.b.side,1);LM.on.value=0;new THREE.TextureLoader().load('assets/k8light.webp',t=>{t.colorSpace=THREE.NoColorSpace;LM.v.value=t;LM.on.value=window.__nolm?0:1},undefined,()=>{})},
 tick(W,dt,t){const p=W.sky.position,u=-p.z;let i=0;while(i<LIT.length-2&&u>LIT[i+1][0])i++;const a=LIT[i],b=LIT[i+1],k=clamp((u-a[0])/(b[0]-a[0]),0,1);W.sun.color.multiply(LC.lerpColors(a[1],b[1],k));W.sun.intensity*=a[2]+(b[2]-a[2])*k;W.hem.intensity*=a[3]+(b[3]-a[3])*k;
  this.cA.upd(t,u);this.cB.upd(t,u);
  for(const q of this.bb){q.g.visible=q.f.visible=q.s.visible=Math.abs(u-q.u)<36&&u<q.u+7.5;q.hold=Math.max(0,q.hold-dt);if(!(q.hold>0))q.ph+=dt*2.05;const an=Math.sin(q.ph)*.62;q.g.rotation.z=an;q.bx=q.x+Math.sin(an)*5.2;const c=Math.abs(Math.sin(q.ph));q.s.material.opacity=q.hold>0?.08:.16+.34*(1-c)}
  this.br.rotation.y=bA;this.br.visible=Math.abs(u-BM)<46;if(!X.me)for(const d of this.D){d.m.visible=d.u<46;for(const k of d.keys){k.g.visible=d.u<46&&!d.boss;k.ring.visible=false;k.g.position.set(k.p.x,0,k.p.z)}}},
 kinds:['cmouse','ctop','cbell','cmoth'],
 boss:()=>new Boss,bossName:['천 년을 감은 태엽 거북','째깍'],wonSay:'째깍이 친구가 됐어요',bossSay:'바닥이 돌 때 솟은 태엽을 쳐요',
 reset(){const df=DF();this.zones.forEach((z,i)=>z.waves=WV[i][df]);D=this.D;turn.d=D.at(-1);hT=3;hN=0;bA=1.2;bLock=0;bT=0;for(const d of D){d.w=d.w0=d.wi;d.cd=d.sn=0;d.on=null;for(const k of d.keys){k.want=d.boss?0:1;k.up=k.want;k.sp=0;k.o={p:k.p,r:.75,on:!d.boss,strike:from=>flip(d,k,from)};X.props.push(k.o)}}
  for(const q of this.bb){q.hold=0;X.props.push({p:V(q.x,0,-q.u),r:.7,strike:()=>{if(q.hold>0||Math.abs(q.bx-X.me.pos.x)>2.2)return;q.hold=1.8;clang(1.5);shake(.2);num(V(q.bx,2.4,-q.u),'땡!','#ffe08a',1.3)}})}
  for(const q of this.gt){q.f=0;X.props.push({p:V(cx(-q.u),0,-q.u),r:2,strike:()=>{if(q.k<.35||q.f>0)return;q.f=2.4;clang(1.4);S.rock(1);shake(.25);num(V(cx(-q.u),3,-q.u),'덜컹!','#ffe08a',1.3)}})}
  this.lk.position.set(cx(-108.9)+1.75,0,-108.9);X.props.push({p:this.lk.position,r:.8,strike:()=>this.call()});
  // 끊긴 다리 위의 낙엽 더미는 치운다
  const h=X.world.s.children.findLast(o=>o.isInstancedMesh&&o!==this.cA.m&&o!==this.cB.m);if(h){const m=new THREE.Matrix4,z=new THREE.Matrix4().makeScale(0,0,0);for(let i=0;i<h.count;i++){h.getMatrixAt(i,m);const u=-m.elements[14];if(u>GAP[0]-1&&u<GAP[1]+1)h.setMatrixAt(i,z)}h.instanceMatrix.needsUpdate=true}},
 call(){if(bLock)return;bLock=1;S.rock(2);clang(1.5);shake(.3);num(V(this.lk.position.x,2.6,this.lk.position.z),'드르륵!','#ffe36b',1.5)},
 enter(i){hT=i?3.2:4.5;say(['바닥이 돌아요! 가운데 태엽을 치면 거꾸로 휙','팽이를 세게 치면 팅 튕겨 나가요','화로가 불을 뿜어요! 주황 줄 밖으로','위에서 놋추가 떨어져요! 주황 원을 피해요'][i],3.2)},
 upd(dt,u){discs(dt);const df=DF();
  if(G.phase=='fight'&&G.left>0&&X.foes.some(f=>f.on)&&(hT-=dt)<=0){hN++;const me=X.me.pos,z=this.zones[G.zone],k=[1.5,1,.88][df];
   if(G.zone==0){hT=5.6*k;const s=hN%2?1:-1,w=hw(me.z);cog(V(cx(me.z)-s*(w-.4),0,me.z),s*Math.PI/2,w*2-.8)}
   else if(G.zone==1){hT=4.4*k;const p=me.clone().addScaledVector(X.me.v,.3);lim(p,1);seep(p,1.9);if(df&&hN%2==0){const q=me.clone().add(fwd(rnd(0,6.28),4.2));lim(q,1);seep(q,1.7)}}
   else if(G.zone==2){hT=3.6*k;const l=this.fr,a=l.slice().sort((a,b)=>Math.abs(a.p.z-me.z)-Math.abs(b.p.z-me.z));jet(a[0].p,a[0].yaw,a[0].len);if(df==2)jet(a[3].p,a[3].yaw,a[3].len)}
   else{hT=4.6*k;const n=[2,3,4][df];for(let i=0;i<n;i++)X.haz.push({t:.01+i*.42,foe:1,f(){if(!live())return;const p=X.me.pos.clone().addScaledVector(X.me.v,.25);lim(p,1);weight(p,1.7,1.1)}});if(df==2&&hN%3==0){const w=hw(me.z);cog(V(cx(me.z)-w+.4,0,me.z+2.5),Math.PI/2,w*2-.8,{T:1.5})}}}
  // 다리: 저절로 돌다가 가끔 이어지고, 태엽을 치면 바로 와서 멈춘다
  const near=Math.abs(u-BM)<26;if(near){if(bLock)bA+=(Math.round(bA/Math.PI)*Math.PI-bA)*Math.min(1,dt*7);else{bT+=dt;const c=(bT%6)/6;bA=c<.4?0:smooth(.4,1,c)*Math.PI}this.lk.rotation.y+=dt*(bLock?0:2.2)}},
 walk(u,dt,once){const me=X.me,p=me.pos;
  if(u>BOB[0]-6&&u<BOB[2]+2){once('bob',()=>say('시계추가 지나간 다음에 건너요',2.6));for(const q of this.bb)if(q.hold<=0&&!(DF()==0&&q.i==1)&&Math.abs(u-q.u)<.72&&Math.abs(q.bx-p.x)<.95&&(me.y||0)<1.8)hurt(V(q.bx,0,-q.u));this.bb[1].g.visible&&=DF()>0;this.bb[1].s.visible&&=DF()>0}
  if(u>58&&u<GATE[2]+4){once('gate',()=>say('톱니 문이 열릴 때 지나가요. 쳐도 열려요',2.8));for(const q of this.gt){q.T+=dt;q.f=Math.max(0,q.f-dt);const c=q.T%3.4,w=q.f>0?0:c<1.9?0:1,o=q.k;q.k+=(w-q.k)*Math.min(1,dt*(w?6:9));if(w&&o<.5&&q.k>=.5&&Math.abs(u-q.u)<14)S.jar();const x=cx(-q.u);for(const{g,s}of q.l){g.x=x+s*(1.62+(1-q.k)*3.5);g.a=s*(1-q.k)*3.5/2+(s>0?.14:0);g.w=0}
    if(q.k>.4&&Math.abs(u-q.u)<.85){const d=u<q.u?-1:1;p.z=-(q.u+d*.85);if(Math.abs(me.v.z)>1&&G.t-(q.nT??-9)>.8){q.nT=G.t;num(V(p.x,2.4,p.z),'끼익!','#ffe9b0',1);X.fx.burst(V(p.x,1,-q.u),6,['#ffe08a'],{sp:4})}}}}
  if(u>104&&u<GAP[1]+2){const on=Math.abs(Math.sin(bA))<.09;if(u>GAP[0]-3)once('br',()=>say('태엽을 치면 다리가 돌아와요!',3));if(u>GAP[0]-.35&&u<GAP[1]+.2){if(on||bLock>1){bLock=2}else{p.z=-(GAP[0]-.35);if(me.v.z<0)me.v.z=0}}}
  if(u>this.mid+1)once('in',()=>shout('태엽실로','#ffe08a'))},
 warm(){cog(V(0,0,-6),0,6);seep(V(1,0,-5),1,{T:.01});jet(V(-1,0,-4),0,4);weight(V(0,0,-7));for(const k of['k_cog','k_drop'])obj(k)}};
