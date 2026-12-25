// 4번 스테이지 「달빛 갯벌」: 달이 뜬 모래톱 → 갯바위 굴 → 여덟발이의 물웅덩이. 6초마다 드는 밀물에 맞춰 높이 띄운다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,smooth} from '../state.js';import {S} from '../sound.js';import {ST,cx,hw,lim,BC} from '../level.js';import {say,shout,num,boom,hurt,shake} from '../combat.js';import {Mob,reg,aiming,shoot} from '../mobs.js';import {swipe} from '../brains.js';import {lateRun} from '../boss.js';import {T} from '../fx.js';
import {zoned,breath,geyser} from './zones.js';import {more} from './more.js';import * as P from './props.js';import {Boss} from './s4boss.js';
const WC=new THREE.Color; // 싸움터마다 다른 물빛
// ---------- 밀물 ----------
const CYC=6,HIGH=2.4;let tc=0,lv=0,seen=0,last=0; // tc 밀물 시계, lv 물이 찬 정도 0~1
export const tide=()=>tc<HIGH;
const splash=(p,n=10,s=1)=>{X.fx.ring(p,1.7*s,'#bff4ff',.35);for(let i=0;i<n;i++){const a=rnd(0,6.28),q=rnd(1,3.4)*s;X.fx.p(p.x+Math.cos(a)*.3*s,.2,p.z+Math.sin(a)*.3*s,Math.cos(a)*q,rnd(4,8)*s,Math.sin(a)*q,rnd(.4,.7),rnd(.25,.5)*s,i%3?'#8fe6f5':'#f2fdff',14)}};
// 밀물 동안 띄우면 1.2배로 솟는다(위로 최대 15)
const lift=(m,up)=>{if(up<3||!tide())return;const k=m.big?.3:m.hvy?.6:m.sz<.9?1.15:1;m.vy=Math.max(m.vy,Math.min(15,up*1.2*k));if(G.t-(m.spT??-9)>.4){m.spT=G.t;splash(m.pos,9,1);if(up>=7&&G.t-last>.7){last=G.t;num(V(m.pos.x,2.6,m.pos.z),'둥실!','#9ff2ff',1.3)}}};
const wet=(m,d,yaw,kb,up)=>{lift(m,up);return tide()&&m.y>1&&!(m.open>0)?d*1.25:d};
// ---------- 졸개 ----------
// 단단하다는 글은 여럿이 막아도 1.5초에 한 번만
let hardT=-9;const hard=m=>{if(G.t<hardT)hardT=-9;if(G.t-hardT<1.5)m.gT=G.t;else hardT=G.t;return true};
// 앞은 큰 집게로 막는다. 세 번 막으면 팔이 풀리고, 후린 뒤에도 빈틈. 옆걸음으로 돈다
const nip=swipe({reach:2.3,r:2.1,T:.85,rest:1.2,sp:2.6,color:'#ff9a7a'});
reg('crab',{m:'crab',hp:48,tint:'#ffffff',cr:[.24,-.1,.92,-.12],init(m){m.bk=0;m.sd=Math.random()<.5?-1:1},
 guard(m,from,big,up){if(m.st!='go'||m.open>0||m.y>.1||big||up>=6||Math.abs(angd(dirTo(m.pos,from),m.yaw))>.85)return false;if(G.t-(m.bT??-9)>.12){m.bT=G.t;if(++m.bk>=3){m.bk=0;m.open=1.6;m.t=Math.max(m.t,1);S.jar();num(V(m.pos.x,1.9,m.pos.z),'집게가 번쩍!','#ffe36b',1.15);return false}}return hard(m)},
 take:wet,think(m,dt,d,a){const y=m.yaw;nip(m,dt,d,a);if(m.st=='go'){m.yaw=y+angd(a,y)*Math.min(1,dt*2.6);if(Math.random()<dt*.5)m.sd*=-1;if(d<5)m.v.lerp(fwd(a+Math.PI/2*m.sd,3.4),Math.min(1,dt*4))}},
 tick(m){if(m.st=='go'&&m.on&&m.y<.1){m.b.rotation.z+=Math.sin(G.t*22+m.ph)*.07;m.b.position.y+=Math.abs(Math.sin(G.t*22+m.ph))*.05}}});
// 떠다니다가 앞으로 길게 찌릿
reg('jelly',{m:'jelly',hp:34,tint:'#ffffff',fly:.75,cr:[.22,.16,.82,-.14],take:wet,
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*5);m.v.lerp(fwd(a+Math.sin(G.t*.8+m.ph)*1.4,d>4.6?3.4:d<2.6?-2.6:.9),Math.min(1,dt*3));if(m.t<=0)if(d<5.6&&aiming()<Math.min(3,ST.cap)){m.st='aim';m.t=1.1;m.dir=a;m.w=X.fx.warn('line',m.pos.clone(),a,1.4,6,1.1)}else m.t=.35}
  else if(m.st=='aim'){m.yaw=m.dir;m.v.multiplyScalar(.85);m.sqv+=dt*9;if(Math.random()<.5)X.fx.p(m.pos.x+rnd(-.5,.5),m.y+rnd(.1,.9),m.pos.z+rnd(-.5,.5),0,.6,0,.2,.3,'#fff27a');if(m.t<=0){m.w=null;m.st='go';m.t=1.7*rnd(.85,1.15);m.open=.7;m.sqv-=11;S.shoot();const b=m.pos.clone().add(fwd(m.dir,6));X.fx.streak(m.pos,b,1.5,'#fff27a',.26,.6);X.fx.streak(m.pos,b,.6,'#ffffff',.2,.9);for(let i=1;i<7;i++){const q=m.pos.clone().add(fwd(m.dir,i));X.fx.p(q.x+rnd(-.5,.5),rnd(.2,1.2),q.z+rnd(-.5,.5),0,2,0,.3,.5,'#fff27a')}
   const dx=X.me.pos.x-m.pos.x,dz=X.me.pos.z-m.pos.z,al=dx*Math.sin(m.dir)+dz*Math.cos(m.dir),ac=dx*Math.cos(m.dir)-dz*Math.sin(m.dir);if(al>-.2&&al<6.2&&Math.abs(ac)<.9)hurt(m.pos)}}},
 tick(m){if(m.on){m.b.rotation.x*=.4;m.b.scale.y*=1+Math.sin(G.t*4+m.ph)*.07;m.b.position.y+=Math.sin(G.t*2.2+m.ph)*.12}}});
// 먹물 방울을 동그라미에 떨어뜨린다. 날아오는 동안 치면 되돌아간다
const inkG=new THREE.IcosahedronGeometry(.3,1),inkM=new THREE.MeshLambertMaterial({color:0x2c3566,emissive:0x151a40,flatShading:true}),inkO=new THREE.MeshBasicMaterial({color:0x8fdcff,side:THREE.BackSide});
export const ink=(r=1)=>()=>{const g=new THREE.Group(),b=new THREE.Mesh(inkG,inkO);b.scale.setScalar(1.28);g.add(new THREE.Mesh(inkG,inkM),b);g.scale.setScalar(r);return g};
export function spit(from,c,wait,{r=1.8,size=1,dmg=16,sp=9,w0}={}){const L=Math.max(.6,from.distanceTo(c)),fl=L/sp,w=w0||X.fx.warn('circle',c,0,r,0,wait+fl);let t=0,s=null;const off=()=>{for(const e of w)e.kill=1},cut=()=>{off();if(s&&!s.mine&&X.shots.includes(s)){X.scene.remove(s.m);X.shots.splice(X.shots.indexOf(s),1)}};
 lateRun(9,dt=>{t+=dt;if(!s){if(t<wait)return false;S.shoot();s=shoot(V(from.x,.9,from.z),dirTo(from,c),{mk:ink(size),sp,life:fl+1,dmg,on:()=>s.t<fl-.12,onFoe:f=>splash(f.pos,6)});return false}
  if(s.mine||!X.shots.includes(s)){off();return true}s.p.y=.8+Math.sin(clamp(s.t/fl,0,1)*Math.PI)*.9;if(s.t<fl)return false;X.scene.remove(s.m);X.shots.splice(X.shots.indexOf(s),1);S.jar();X.fx.rocks(c,9,'#39437a',6,.2);X.fx.ring(c,r*1.2,'#7f9ae0',.35);X.fx.burst(V(c.x,.3,c.z),10,['#5a6ab8','#8fdcff'],{sp:6});if(X.me.pos.distanceTo(c)<r+.1)hurt(c);return true},cut)}
reg('inky',{m:'inky',hp:42,tint:'#ffffff',cr:[.22,.22,.7,-.16],take:wet,
 think(m,dt,d,a){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*8);if(m.st=='go'&&m.t<=0){if(d<8&&d>1.7&&aiming()<Math.min(3,ST.cap)){m.st='aim';m.t=.62;m.c=X.me.pos.clone();m.c.y=0;m.fl=Math.max(.6,m.pos.distanceTo(m.c))/9;m.w=X.fx.warn('circle',m.c,0,1.8,0,.62+m.fl)}else{const q=d<3?a+Math.PI+rnd(-.6,.6):a+rnd(-.8,.8);m.vy=5.2;m.v.copy(fwd(q,4.4));m.sqv+=4;m.t=rnd(.5,.9)}}
  else if(m.st=='aim'){m.sqv+=dt*17;m.b.position.x+=Math.sin(G.t*60)*.04;if(m.t<=0){const w0=m.w;m.w=null;m.st='go';m.t=1.6*rnd(.85,1.2);m.sqv-=11;spit(m.pos.clone(),m.c,0,{w0})}}}});
// 닫히면 단단하다. 센 공격이나 밀물 띄우기로 연다. 스스로 덥석 문 뒤에도 열려 있다
const gape=m=>{if(m.gp>0)return;m.gp=2.6;m.open=2.6;m.unwarn();m.st='go';m.t=2;S.crack();num(V(m.pos.x,2.2,m.pos.z),'활짝!','#ffe36b',1.35);splash(m.pos,8)};
reg('clam',{m:'clam',hp:88,tint:'#ffffff',heavy:1,cr:[.24,.3,.8,-.1],init(m){m.gp=0;m.lid=0},
 guard:(m,from,big,up)=>!(m.gp>0)&&m.y<=.05&&!big&&!(up>=6)&&!(tide()&&up>=3)&&hard(m),
 take(m,d,yaw,kb,up){if(up>=6||d>=11||tide()&&up>=3)gape(m);lift(m,up);return d},
 think(m,dt,d,a){if(m.gp>0)return;if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*3);if(m.t<=0){if(d<2.7&&aiming()<Math.min(3,ST.cap)){m.st='aim';m.t=1.2;m.w=X.fx.warn('circle',m.pos.clone(),0,2.3,0,1.2)}else{m.vy=4.6;m.v.copy(fwd(a,Math.min(4.4,d*1.6)));m.t=rnd(.7,1.1)}}}
  else if(m.st=='aim'&&m.t<=0){m.w=null;m.st='go';m.t=2;m.sqv-=12;boom(m.pos.clone(),2,.45);if(d<2.5)hurt(m.pos);m.gp=m.open=1.9}},
 tick(m,dt){if(m.gp>0)m.gp-=dt;const o=m.gp>0?1:m.st=='aim'?.3:0;m.lid+=(o-m.lid)*Math.min(1,dt*12);m.b.scale.y*=.74+.34*m.lid;for(const q of m.mts)q.color.setScalar(.72+.28*m.lid);if(m.gp>0&&Math.random()<.2)X.fx.p(m.pos.x+rnd(-.3,.3),m.sz*.6,m.pos.z+rnd(-.3,.3),0,1.4,0,.5,.3,'#fff4d8',-1)}});
// 파도를 타고 미끄러져 오는 집게게. 길에서만 나온다
reg('surf',{m:'crab',hp:9,tint:'#ffffff',cr:0,think(m,dt,d){m.yaw=0;m.v.set((cx(m.pos.z+1)+m.lane-m.pos.x)*3,0,m.spd);if(Math.random()<.5)X.fx.p(m.pos.x+rnd(-.5,.5),.1,m.pos.z-.4,rnd(-1,1),rnd(1,3),-1,.4,.4,'#eafcff',6);if(d<.95)hurt(m.pos);if(m.pos.z>X.me.pos.z+8){m.on=false;m.remove()}},tick(m){if(m.on&&m.y<.1){m.b.position.y+=.34;m.b.rotation.z+=Math.sin(G.t*9+m.ph)*.22}}});
// ---------- 파도 등 ----------
let crestG;const crestM=new THREE.MeshLambertMaterial({vertexColors:true,emissive:0x1f6a90,emissiveIntensity:.5,transparent:true,opacity:.9});
const crest=()=>{if(!crestG){const P=[[-2.1,.0,'#1d6fa0'],[-1.3,.16,'#2a8fb8'],[-.6,.4,'#3fb4cc'],[-.1,.6,'#8fe4ea'],[.2,.62,'#ffffff'],[.42,.46,'#ffffff'],[.4,.2,'#58c4d8'],[.75,.05,'#e4fbff'],[1.05,.0,'#ffffff']],N=40,p=[],c=[],ix=[],k=new THREE.Color;for(let i=0;i<=N;i++){const e=Math.min(1,Math.min(i,N-i)/3),w=.84+.16*Math.sin(i*.9)+.08*Math.sin(i*2.3);P.forEach(([a,b,q],j)=>{p.push(a+Math.sin(i*.45)*.2+(j>6?Math.sin(i*.8)*.14:0),Math.max(.02,b*w*e),(i/N-.5));k.set(q);c.push(k.r,k.g,k.b,Math.min(1,Math.min(i,N-i)/7));if(i<N&&j<P.length-1){const o=i*P.length+j;ix.push(o,o+P.length,o+1,o+1,o+P.length,o+P.length+1)}})}
 crestG=new THREE.BufferGeometry();crestG.setAttribute('position',new THREE.Float32BufferAttribute(p,3));crestG.setAttribute('color',new THREE.Float32BufferAttribute(c,4));crestG.setIndex(ix);crestG.computeVertexNormals();crestM.side=2}return new THREE.Mesh(crestG,crestM)};
// 밀려오는 파도 한 줄. yaw 쪽으로 가며 닿은 영웅과 졸개를 함께 민다. 다치지는 않는다
function wave(p,yaw,len,sp,life,push=5.2){const m=crest();m.position.copy(p);m.rotation.y=yaw-Math.PI/2;m.scale.set(1.25,1.15,len);X.scene.add(m);S.whoosh();let t=0;const f=fwd(yaw);X.haz.push({t:life+1,run(dt){t+=dt;m.position.addScaledVector(f,sp*dt);if(!f.x)m.position.x=cx(m.position.z);m.scale.y=1.15*Math.min(1,t*4,(life-t)*3+.01);const q=m.position;
   for(let i=0;i<2;i++){const s=rnd(-.5,.5)*len;X.fx.p(q.x+f.z*s,.5,q.z-f.x*s,f.x*3,rnd(1,3),f.z*3,.4,.4,'#eafcff',7)}
   for(const o of[X.me,...X.foes]){if(!o?.pos||o===X.boss||o.kind=='surf')continue;const dx=o.pos.x-q.x,dz=o.pos.z-q.z,al=dx*f.x+dz*f.z,ac=dx*f.z-dz*f.x;if(Math.abs(ac)<len/2&&al>-.7&&al<.9&&!(o===X.me&&(o.st=='skill'||o.st=='ult'||o.st=='dodge'))){o.pos.addScaledVector(f,push*dt);if(o===X.me&&!m.hit){m.hit=1;S.wind(0);splash(o.pos,8,.8)}}}
   if(t<life)return false;X.scene.remove(m);return true},kill(){X.scene.remove(m)}})}
// 밀물 1초 전: 영웅 둘레로 하늘빛 고리가 오므라든다
const late1=()=>{const e=X.fx.mesh('tide',()=>new THREE.RingGeometry(.9,1,48).rotateX(-Math.PI/2),null,'#9ff2ff',1,(m,u)=>{const p=X.me.pos;m.position.set(p.x,.09,p.z);m.scale.setScalar(4.6-3.6*u);m.material.opacity=.35+.6*u})};
const SIDE=[64,84],SURF=[108,123];let wT=0,sT=0,wd=1;
// 갯바위와 따개비 소품
const lamb=(c,o)=>new THREE.MeshLambertMaterial({color:c,flatShading:true,...o});
const shellG=()=>{const s=new THREE.Shape();s.moveTo(0,0);for(let i=0;i<=10;i++){const a=Math.PI*(.12+.76*i/10),r=1*(i%2?.93:1);s.lineTo(-Math.cos(a)*r,Math.sin(a)*r)}s.lineTo(0,0);return new THREE.Mesh(new THREE.ExtrudeGeometry(s,{depth:.12,bevelSize:.05,bevelThickness:.05,bevelSegments:1}).rotateX(-.5),lamb(0xffe2c8,{emissive:0x5a3a34,emissiveIntensity:.5}))};
const boat=()=>{const s=new THREE.Shape();s.moveTo(-1.6,.55);s.quadraticCurveTo(-1.1,-.05,0,-.05);s.quadraticCurveTo(1.1,-.05,1.6,.55);s.lineTo(1.25,.5);s.quadraticCurveTo(.8,.2,0,.2);s.quadraticCurveTo(-.8,.2,-1.25,.5);return new THREE.Mesh(new THREE.ExtrudeGeometry(s,{depth:.9,bevelSize:.04,bevelThickness:.04,bevelSegments:1}).translate(0,.05,-.45),lamb(0x8a5a3c))};
more(4);
export default zoned({no:4,name:'달빛 갯벌',bgm:'bgm4',files:['crab','jelly','inky','clam','octo','tent','rock','jar','gate'],par:300,cap:3,
 curve:u=>2.6*Math.sin(u/16+2)+.8*Math.sin(u/7),door:155.5,spring:149,mid:88,springColor:0x8ff7ff,
 zones:[
 {a:13,b:28,w:5.3,n:'달빛 모래톱',waves:[[['crab',5,.95,'front']],[['crab',5,.95,'blob'],['jelly',4,.95,'back']],[['jelly',4,.95,'sides'],['crab',3,.95,'front'],['inky',2,1,'back']]],
  haz:[[geyser({n:2,r:1.3}),{gap:5.5}]]},
 {a:46,b:62,w:5.8,n:'물 빠진 갯벌',wc:[2.4,1.02,.66],
  fl:{tex:'night',tint:0xb0f0c0,cover:.55},md:{top:0x0a2030,mid:0x1f5a68,bot:0x6fb8a8,fog:0x2a6470,sun:0xe0fff0,si:2.9,hs:0xa0f0e0,hg:0x5a8a6a},waves:[[['inky',4,1,'back'],['crab',5,.95,'front']],[['jpair',2,.95,'sides'],['crab',5,.95,'front']],[['clam',1,1.5,'blob'],['inky',3,1,'back'],['crab',4,.95,'front']]],
  hard:[[['inky',4,1,'back'],['bub',3,.95,'front']],[['jpair',4,.95,'ring'],['crab',4,.95,'front']],[['clam',2,1.5,'sides'],['inky',4,1,'back']]],
  haz:[['ooze',{gap:5.5,n:2,r:1.6,T:1.25,life:4}]],gift:1},
 {a:92,b:107,w:5.7,n:'갯바위 굴',wc:[.7,.72,.95],
  fl:{tex:'cave',tint:0xa0b0c8,cover:.72},md:{fog:0x122a40},waves:[[['bub',4,.95,'back'],['jelly',4,.95,'front']],[['clam',2,1.5,'sides'],['bub',4,.95,'back']],[['inky',3,1,'back'],['bub',3,.95,'sides'],['jelly',3,.95,'front']]],
  hard:[[['bub',5,.95,'ring'],['jelly',3,.95,'back']],[['clam',2,1.5,'sides'],['inky',4,1,'back']],[['jpair',2,.95,'sides'],['bub',3,.95,'back'],['clam',1,1.5,'blob']]],
  haz:[['fall',{gap:5,n:2,look:P.boulder(1.4,'#a8d0d0'),r:1.4,T:1.15}]],deco:P.edge(P.coralG,1.35,3.8,{off:.15})},
 {a:127,b:143,w:6,n:'밀물 웅덩이',wc:[6.5,1.02,1.02],
  fl:{tex:'sea',tint:0x70a8c0,cover:.5},md:{top:0x0a0a2c,mid:0x2a2468,bot:0x5a4aa0,fog:0x2c2a66,sun:0xd8d0ff,si:2.6,hs:0xb0b0ff,hg:0x3a6a8a},waves:[[['jpair',2,.95,'sides'],['crab',5,.95,'lanes']],[['clam',2,1.55,'sides'],['jpair',2,.95,'back'],['crab',3,.95,'front']],[['clam',2,1.55,'back'],['inky',3,1,'ring'],['jpair',2,.95,'sides'],['crab',2,.95,'front']]],
  hard:[[['jpair',4,.95,'ring'],['crab',4,.95,'front']],[['clam',2,1.55,'sides'],['bub',4,.95,'back']],[['clam',2,1.55,'back'],['jpair',2,.95,'sides'],['bub',2,.95,'ring'],['crab',3,.95,'front']]],
  haz:[['roll',{gap:6,look:P.conch,w:1.7,sp:8.5,T:1.15,from:'side',col:'#fff0d8'}],['ooze',{gap:8,r:1.6,T:1.25,life:3.5}]],gift:1}],
 jars:[[8,1],[32,-1],[34,1],[40,1],[66,-1],[80,1],[89,1],[110,-1],[118,1],[146,-1],[152,1],[152.6,-1]],
 look:{a:{floor:'sand',side:'sea',form:'shore',mist:'foam',top:0x081338,mid:0x1c3f78,bot:0x4f8cc0,fog:0x234f80,sun:0xe6eeff,si:3,hs:0xa9c4ff,hg:0x8a7a5a,hi:1.9,near:19,far:50,floorTint:new THREE.Color(.5,.74,1.55),sideTint:0x6aa0d8},
  b:{floor:'sand',side:'cave',form:'wall',mist:'foam',top:0x061022,mid:0x0d2c40,bot:0x155062,fog:0x0f3546,sun:0xc6ecff,si:2.3,hs:0x8fdcff,hg:0x4a6a5a,hi:1.7,near:16,far:42,lamp:16,floorTint:new THREE.Color(.5,.66,1.3),sideTint:0x8fd8d8}},
 dress(W){const rk=[],sh=[],bt=[],gl=[];
  W.rows(-14,this.mid-4,3.3,(i,u,sd,a,b)=>{rk.push({u:u+b,x:cx(-u)+sd*(hw(-u)+1.7+a*1.3),y:-.75,s:.45+b*.55,r:a*6});if(i%3==1)rk.push({u:u+a,x:cx(-u)+sd*(hw(-u)+5+b*4),y:-1.1,s:1+a*1.1,r:b*6});if(i%4==2)sh.push({u,x:cx(-u)+sd*(hw(-u)+.1),y:0,s:.7+b*.6,r:a*6});if(i%9==4)bt.push({u,x:cx(-u)+sd*(hw(-u)+3.1),y:-.55,s:1,r:a*6})});
  W.rows(this.mid-3,180,2.7,(i,u,sd,a,b)=>{if(u>152.5&&u<158.5)return;const x=cx(-u)+sd*(hw(-u)+.8+a*.7);rk.push({u:u+b,x,y:-.15,s:.5+b*.7,r:a*6.28});if(i%2==0)gl.push([x-sd*.55,.5+a*.8,-(u+b)]);if(i%5==2)sh.push({u,x:cx(-u)+sd*(hw(-u)+.1),y:0,s:.8+b*.5,r:a*6})});
  W.round(16,(i,u,x,a,b)=>rk.push({u,x,y:-.1,s:.75+a*.7,r:b*6.28}));
  W.put('rock',2.6,rk,{color:0x8fb0b8});W.put(shellG(),.42,sh);W.put(boat(),.95,bt);W.glow(gl,0x4fffe6);
  // 큰 달과 바다에 비친 달빛
  const mk=(r,map,o,c)=>{const m=new THREE.Sprite(new THREE.SpriteMaterial({map,color:c,transparent:true,opacity:o,depthWrite:false,fog:false,blending:map?THREE.AdditiveBlending:THREE.NormalBlending}));m.scale.setScalar(r);m.renderOrder=-1;W.s.add(m);return m};
  this.glow=mk(46,T.dot,.5,0x9fc4ff);this.moon=new THREE.Mesh(new THREE.CircleGeometry(6,48),new THREE.ShaderMaterial({transparent:true,depthWrite:false,fog:false,uniforms:{o:{value:1}},vertexShader:'varying vec2 v;void main(){v=position.xy/6.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform float o;varying vec2 v;float c(vec2 p,float r){return smoothstep(r,r*.6,length(v-p));}void main(){float k=c(vec2(-.3,.25),.34)+c(vec2(.32,.1),.24)+c(vec2(.05,-.42),.3)+c(vec2(-.5,-.3),.16);vec3 q=mix(vec3(1.,.97,.84),vec3(.86,.83,.74),min(1.,k*.7));gl_FragColor=vec4(q,o*smoothstep(1.,.97,length(v)));}'}));this.moon.renderOrder=-1;W.s.add(this.moon);
  // 밀물: 길을 덮는 물 한 겹. e 는 가운데 0, 가장자리 1
  const K=[-1.35,-1.1,-1,-.8,-.55,-.28,0,.28,.55,.8,1,1.1,1.35],p=[],e=[],ix=[];let r=0;for(let u=-12;u<=179;u+=1,r++){const z=-u,w=Math.max(.02,hw(z)),c=cx(z);K.forEach((k,j)=>{p.push(c+k*w,0,z);e.push(Math.abs(k));if(u<179&&j<K.length-1){const a=r*K.length+j;ix.push(a,a+1,a+K.length,a+1,a+K.length+1,a+K.length)}})}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('e',new THREE.Float32BufferAttribute(e,1));g.setIndex(ix);
  this.wt=new THREE.Mesh(g,new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:{value:0},l:{value:0},f:{value:new THREE.Color},d:{value:1},m:{value:new THREE.Vector2},tn:{value:new THREE.Color(1,1,1)}},vertexShader:'attribute float e;varying float v,z;varying vec2 w;void main(){v=e;w=position.xz;vec4 q=modelViewMatrix*vec4(position,1.);z=-q.z;gl_Position=projectionMatrix*q;}',fragmentShader:'uniform float t,l,d;uniform vec2 m;uniform vec3 f,tn;varying float v,z;varying vec2 w;void main(){float n=sin(w.y*1.3+t*1.6)*.05+sin(w.y*3.1-t*2.3+w.x)*.03;float g=1.16-l*1.25;float pd=sin(w.x*.8+sin(w.y*.31)*2.)*sin(w.y*.47+1.)+sin(w.y*1.1+w.x*1.7)*.12-.62;float a=max(v+n-g,min(.4,pd*.5)*step(v,1.));if(a<0.)discard;float fo=smoothstep(.1,.0,a)*mix(.35,1.,step(.02,l));float b=smoothstep(.75,1.,sin(w.x*2.1+sin(w.y*1.4+t)*1.6)*sin(w.y*2.3+t*1.1+sin(w.x*1.7-t)*1.3));vec3 c=mix(vec3(.07,.5,.62),vec3(.62,.97,1.),b*.7)*tn;vec2 q=w-m;q.x+=sin(w.y*3.4+t*2.2)*.09+sin(w.y*7.-t*3.1)*.035;float mo=smoothstep(1.25,1.05,length(q*vec2(1.,.62)))+.35*smoothstep(.55,.0,abs(q.x))*smoothstep(6.,1.,abs(q.y));c=mix(c,vec3(1.,.96,.78),min(1.,mo)*.62*(1.-fo));float al=mix(.4+.3*b,.95,fo)*smoothstep(1.36,1.1,v);al=max(al,min(1.,mo)*.5);gl_FragColor=vec4(mix(c*d,f,smoothstep(24.,48.,z)),al);\n#include <colorspace_fragment>\n}'}));this.wt.position.y=.052;this.wt.renderOrder=1;this.wt.frustumCulled=false;W.s.add(this.wt)},
 tick(W,dt,t){const p=W.sky.position,k=W.k;this.moon.position.set(p.x+7,24,p.z-62);this.moon.lookAt(X.cam.position);this.glow.position.set(p.x+7,24,p.z-63);this.moon.material.uniforms.o.value=1-k;this.glow.material.opacity=.5*(1-k)*(1-G.dk);this.moon.visible=this.glow.visible=k<.98;const u=this.wt.material.uniforms;u.t.value=t;u.l.value=lv;u.f.value.copy(W.top.fog.color);u.d.value=1-.6*G.dk;u.m.value.set(p.x+1.7,p.z-7.5);u.tn.value.setRGB(1,1,1);const d=X.me?-X.me.pos.z:0;for(const z of this.zones)if(z.wc)u.tn.value.lerp(WC.setRGB(...z.wc),smooth(z.a-9,z.a-1,d)*(1-smooth(z.b+1,z.b+9,d)))},
 kinds:['crab','jelly','inky','clam','bub','jpair'],
 boss:()=>new Boss,bossName:['물웅덩이에 갇힌 큰 문어','여덟발이'],wonSay:'여덟발이가 친구가 됐어요',bossSay:'바닥에 박힌 다리 둘을 잇따라 쳐서 엉키게 해요',
 reset(){tc=HIGH+.4;lv=0;seen=0;last=-9;wT=.3;sT=.5},
 enter(i){for(const f of[...X.foes])if(f.kind=='surf'||f.kind=='side'){f.on=false;f.remove()}if(i==0){tc=CYC-1.6;say('물이 찰 때 띄우면 훨씬 높이 떠올라요',3.4)}if(i==1)say('조개는 세게 치거나 물이 찰 때 띄워서 열어요',2.8)},
 upd(dt){const was=tc;tc+=dt;if(was<CYC-1&&tc>=CYC-1){S.whoosh();if(X.me.st!='ult')late1()}if(tc>=CYC){tc-=CYC;S.wind(1);if(seen++<2)shout('밀물이다!','#8ff2ff')}
  // 1초 전에는 가장자리에서 물결이 찰랑이고, 들면 가운데까지 덮는다
  const q=tc<HIGH?1:tc>CYC-1?.34+.1*Math.sin(tc*12):0;lv+=(q-lv)*Math.min(1,dt*(q==1?5:3.2));
  if(tc<HIGH&&X.me.st!='skill'&&Math.hypot(X.me.v.x,X.me.v.z)>3&&Math.random()<.3)X.fx.p(X.me.pos.x+rnd(-.3,.3),.1,X.me.pos.z+rnd(-.3,.3),rnd(-1,1),rnd(1.5,3),rnd(-1,1),.35,.3,'#d8fbff',9);
  if(tc<HIGH)for(const m of X.foes)if(m.on&&m.sz&&!m.fly&&m.y<.1&&Math.random()<.05)X.fx.ring(m.pos,.9,'#cdf6ff',.4)},
 warm(){wave(V(0,0,-6),0,4,0,.1);spit(V(1,0,-5),V(1,0,-6),0);splash(V(0,0,-5))},
 walk(u,dt,once){const me=X.me;
  if(u>SIDE[0]-3&&u<SIDE[1]){once('side',()=>say('옆에서 파도가 와요! 다치진 않지만 밀려나요',3));if((wT-=dt)<=0){wT=1.7;wd*=-1;const z=me.pos.z-3.2,w=hw(z)+2;wave(V(cx(z)-wd*w,0,z),wd*Math.PI/2,9,6.4,2*w/6.4);if(X.foes.length<8)for(let i=0;i<2;i++){const zz=me.pos.z-7-i*2.2,m=new Mob(cx(zz)-wd*(hw(zz)-.6),zz,'crab',.8);m.hp=m.max=16;m.kind='side';m.K={...m.K,guard:null};m.t=.6;X.foes.push(m)}}}
  if(u>SURF[0]-2&&u<SURF[1]){once('surf',()=>say('집게게가 파도를 타고 와요! 쳐서 날려요',3));if((sT-=dt)<=0){sT=1.5;const z=me.pos.z-16,g=(Math.random()*3|0)-1;wave(V(cx(z),0,z),0,hw(z)*2+1,8,2.5,2.4);for(const L of[-1,0,1])if(L!=g){const m=new Mob(cx(z)+L*1.6,z+.3,'surf',.95);m.lane=L*1.6;m.spd=8;X.fx.warn('line',V(cx(z+7)+L*1.6,0,z+7),dirTo(V(cx(z+7),0,z+7),V(cx(z+16),0,z+16)),1.2,9,1);X.foes.push(m)}}}
  if(u>this.mid+2)once('cave',()=>shout('갯바위 굴로','#7ff5ea'))}});
