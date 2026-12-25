// 태엽 거북 째깍: 마당이 돌기 시작하면 바닥에서 태엽 셋이 솟는다. 하나를 치면 바닥이 홱 거꾸로 돌고, 가운데 있던 째깍이 발라당 뒤집힌다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit} from '../state.js';import {S} from '../sound.js';import {BC,BR} from '../level.js';import {shake,boom,hurt,say,num} from '../combat.js';
import {Guard,late,lateRun,keep} from '../boss.js';import {shoot} from '../mobs.js';import {blastSoon} from '../brains.js';import {fall,roll,flame} from '../hazards.js';import {turn,cogLook,dropLook,clang,gong} from './s8.js';
const rim=(n,ang)=>({n,ang,at:[Math.sin(ang)*1.62,2.12,Math.cos(ang)*1.62]});
const PARTS=[rim('앞 태엽',0),rim('왼쪽 태엽',2.1),rim('오른쪽 태엽',-2.1)];
const haloG=new THREE.CylinderGeometry(1.28,1.28,.5,20).rotateX(Math.PI/2),haloM=new THREE.MeshBasicMaterial({color:0xff6a1a,side:THREE.BackSide});
const small=()=>{const m=cogLook(),g=new THREE.Group();m.rotation.y=Math.PI/2;g.add(m);g.scale.setScalar(.42);const h=new THREE.Mesh(haloG,haloM);g.add(h);return g};
const beamG=new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2).translate(0,0,.5);
export class Boss extends Guard{
 constructor(){const g=X.M.jjk.scene;if(!g.userData.fit){fit(g,3.5);g.userData.fit=1}super({model:g,h:3.5,r:2.1,turn:2.6,parts:PARTS,hp:1200,size:1.05,pats:['spin','shots','stomp','steam'],hard:'cogs',easy:'rain'});this.go=4.6;this.sp=2;this.n={};for(const k of['head','bkey','tail','l0','l1','l2','l3']){const o=g.getObjectByName(k);this.n[k]=o;o.userData.p??=o.position.clone();o.userData.r??=o.rotation.clone();o.scale.setScalar(1);o.position.copy(o.userData.p);o.rotation.copy(o.userData.r)}this.in=0;this.tk=0;this.ov=0;this.sw=0;this.kw=0;this.step_=0;turn.d.on=()=>this.tip()}
 // 거꾸로 돌면 뒤집힌다
 tip(){if(!this.on||this.st=='tame')return;this.calmDown();gong(1.2);S.rock(2);X.fx.dust(this.pos,18,1);this.over=1;this.vh=9;this.stun('발라당!',3.1);this.over=1}
 faint(){this.over=0}
 calmDown(){super.calmDown();for(const s of X.shots)if(!s.mine)s.t=99;X.props=X.props.filter(o=>!o.jjk);this.tuck=0;this.spin=0;this.ghost=0;this.lift=0;this.floorOff()}
 floorOff(){const d=turn.d;d.w0=Math.sign(d.w0||1)*.12;for(const k of d.keys)k.want=0}
 joy(){this.glad=1;this.over=0}
 last(){this.over=0}
 // 눈앞에 보이는 수정이 맞는다. 뒤집히거나 도는 동안에도 같다
 pick(from){let b=null,d=1e9;for(const c of this.cr)if(c.on){const q=Math.hypot(c.m.position.x-from.x,c.m.position.z-from.z);if(q<d){d=q;b=c}}return b}
 gone(){turn.d.on=null;super.gone()}
 pts(){super.pts();this.g.updateMatrixWorld(true);for(const c of this.cr)if(c.on){c.m.position.copy(this.body.localToWorld(V(...c.at)));if(this.ov>.3)c.m.position.y=Math.max(.75,c.m.position.y);const k=c.m.children[0];k.rotation.x=(Math.cos(c.ang)*.5);k.rotation.z=-Math.sin(c.ang)*.5}}
 // 머리와 다리는 등딱지 속으로 들어갔다 나온다. 걸을 때는 다리를 번갈아 든다
 pose(dt){const n=this.n,down=this.st=='down',e=Math.min(1,dt*9);this.in+=((this.tuck?1:0)-this.in)*e;this.ov+=((down&&this.over?1:0)-this.ov)*Math.min(1,dt*(this.over?11:6));this.vh=Math.max(-9,(this.vh||0)-24*dt);this.hy=Math.max(0,(this.hy||0)+this.vh*dt);if(this.hy==0&&this.vh<0)this.vh=0;
  this.tk+=dt*(this.spin?16:0);if(!this.spin)this.tk*=Math.exp(-dt*7);const walk=this.st=='walk'&&X.me.pos.distanceTo(this.pos)>this.go;if(walk)this.step_+=dt*5.4;const s=1-this.in*.96;
  for(let i=0;i<4;i++){const l=n['l'+i],q=this.step_+(i==0||i==3?0:Math.PI);l.position.copy(l.userData.p).multiplyScalar(1-this.in*.45);l.position.y=l.userData.p.y+(walk?Math.max(0,Math.sin(q))*.22:0)+(this.lift&&i<2?this.lift*.75:0);l.rotation.copy(l.userData.r);l.rotation.x+=walk?Math.cos(q)*.28:0;if(this.ov>.3){l.rotation.x+=Math.sin(G.t*14+i*1.9)*.55;l.rotation.z+=Math.cos(G.t*12+i)*.35}l.scale.setScalar(Math.max(.02,s))}
  const h=n.head;h.position.copy(h.userData.p);h.position.z-=this.in*1.5;h.position.z+=(this.neck||0);h.rotation.copy(h.userData.r);h.rotation.x+=(this.nod||0)+(down&&!this.over?.45:0);h.rotation.z+=down?Math.sin(G.t*8)*.3:Math.sin(G.t*2.1)*.07;h.scale.setScalar(Math.max(.02,1.22-this.in*1.2));n.tail.scale.setScalar(Math.max(.02,s));
  this.kw+=dt*(this.spin?20:down?-5:1.6);n.bkey.rotation.copy(n.bkey.userData.r);n.bkey.rotateY(this.kw%6.283);
  const b=this.body.rotation;b.order='YXZ';b.y=this.tk%6.283;b.z=this.ov*Math.PI+(this.ov>.8?Math.sin(G.t*9)*.13:0)+(this.glad?Math.sin(G.t*7)*.1:0);b.x=(this.lift||0)*-.28;this.y=this.hy+this.ov*2.55+(this.glad?Math.abs(Math.sin(G.t*5))*.4:0);if(down&&this.over&&Math.random()<.3)X.fx.p(this.pos.x+rnd(-1.4,1.4),3.1,this.pos.z+rnd(-1.4,1.4),0,.6,0,.5,.4,'#ffe36b')}
 // 수정이 깨질 때마다 도는 차례가 바뀐다: 한 방향, 가운데서 한 번, 두 번
 broken(c,left){this.i=0;if(left==2){this.pat=['roll','spin','rain','steam','shots'];this.fresh='roll';this.call([['cmouse',3,1.25],['ctop',1,1.32]]);say('이번엔 도는 방향이 바뀌어요!',2.8)}else{this.pat=['spin','roll','stomp','rain','shots'];this.fresh='spin';this.call([['ctop',2,1.32],['cmoth',2,1.28]]);say('방향이 두 번 바뀌어요! 태엽을 노려요',2.8)}}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos,act=3-this.cr.filter(c=>c.on).length;this.tyaw=a;
  // 마당 돌리기: 가운데로 가서 껍데기에 들어가 돈다. 뜨거운 김 줄기가 바닥과 함께 돈다
  if(k=='spin'){const T=7.2,D=turn.d,flips=act==0?[]:act==1?[3.9]:[3.1,5.1];this.t=T+1.2;S.roar();this.tuck=1;if(!this.told){this.told=1;say('바닥의 태엽을 쳐요! 거꾸로 돌면 뒤집혀요',3)}const s=p.clone();let t=0,dir=Math.random()<.5?1:-1,fi=0,hold=1.8,m=[],on=0;D.w0=D.w=dir*.12;
   const mk=()=>{for(let i=0;i<nb;i++){const q=new THREE.Mesh(beamG,new THREE.MeshBasicMaterial({color:0xff7a1e,transparent:true,opacity:.35,depthWrite:false}));q.renderOrder=3;q.scale.set(1.7,1,BR-1.2);X.scene.add(q);m.push(q)}},end=()=>{for(const q of m){X.scene.remove(q);q.material.dispose()}},nb=act?3:2,an=i=>D.a+1.047+i*2.094;
   // 태엽은 0, 120, 240도에 있고 김 줄기는 그 사이에서 함께 돈다. 태엽 곁에서 같이 걸으면 언제나 안전하다
   X.haz.push({t:99,foe:1,kill:end,hot:(q)=>{if(t<.6)return false;const x=q.x-p.x,z=q.z-p.z,l=Math.hypot(x,z);if(l<1)return false;for(let i=0;i<nb;i++){const f=fwd(an(i)),u=x*f.x+z*f.z;if(u>0&&Math.abs(x*f.z-z*f.x)<1.2)return true}return false},run:dt=>{t+=dt;const u=clamp(t/.7,0,1);p.lerpVectors(s,V(BC.x,0,BC.z),u*u*(3-2*u));if(t<.7)return false;if(!m.length){mk();for(const q of D.keys)q.want=1;S.rock(1)}
    if(flips[fi]!=null&&t>flips[fi]){fi++;dir=-dir;hold=t+1.15;on=0;D.w0=dir*.05;S.warn();num(V(p.x,4.4,p.z),dir>0?'반대로!':'다시 반대로!','#ffb04a',1.4)}
    if(!on&&t>hold){on=1;D.w0=dir*[.4,.46,.52][act];this.spin=1;S.whoosh();S.wind?.(1);clang(1.5)}if(!on)this.spin=0;
    const L=BR-1.2;for(let i=0;i<nb;i++){const y=an(i),f=fwd(y);m[i].position.set(p.x,.06,p.z);m[i].rotation.y=y;m[i].material.opacity=on?.42:.22+.16*Math.sin(t*16);if(on){for(let j=0;j<3;j++){const q=rnd(1.8,L);fx.p(p.x+f.x*q+rnd(-.5,.5),rnd(.2,1.1),p.z+f.z*q+rnd(-.5,.5),f.x*5,rnd(.4,1.6),f.z*5,rnd(.3,.5),rnd(.7,1.3),j?'#fff2dc':'#ffb45a',-1)}const x=me.pos.x-p.x,z=me.pos.z-p.z,e=x*f.x+z*f.z;if(e>1&&e<L&&Math.abs(x*f.z-z*f.x)<.95&&(me.y||0)<1.5)hurt(p)}else if(Math.random()<.5)fx.p(p.x+f.x*2,1,p.z+f.z*2,f.x*3,1,f.z*3,.4,.5,'#fff2dc',-1)}
    if(t<T)return false;end();this.floorOff();this.spin=0;this.tuck=0;this.t=1.3;num(V(p.x,4,p.z),'어지러워…','#d8c8ff',1.1);return true}})}
  // 껍데기 미끄러지기: 벽에 부딪혀 꺾인다. 줄을 비키거나, 오는 껍데기를 쳐서 되받는다
  if(k=='roll'){this.t=9;this.ghost=1;this.tuck=1;const N=[2,2,3][G.df];const go=v=>{const s=p.clone(),b=dirTo(p,me.pos),f=fwd(b),R=BR-2.1,ox=s.x-BC.x,oz=s.z-BC.z,q=ox*f.x+oz*f.z,L=Math.max(1,-q+Math.sqrt(Math.max(0,q*q-ox*ox-oz*oz+R*R))),to=s.clone().addScaledVector(f,L),W=fx.warn('line',s,b,3.7,L+1.8,v?1.05:1.3);const T=v?1.05:1.3,Tm=L/17;S.warn();let t=0,h=0,o=null;
    lateRun(99,dt=>{t+=dt;this.spin=t>T*.35;if(t<T)return false;if(!o){o={jjk:1,p,r:1.9,strike:()=>{if(h)return;h=2;G.reflect++;gong(1);S.jar();S.perfect();num(V(me.pos.x,2.6,me.pos.z),'되받았다!','#7ff5ea',1.5);fx.star(V(p.x,1.4,p.z),4,'#7ff5ea',.2);shake(.5);this.flash=1}};X.props.push(o);S.whoosh()}
     const u=clamp((t-T)/Tm,0,1);p.lerpVectors(s,to,u);for(let i=0;i<2;i++)fx.p(p.x+rnd(-1.6,1.6),.2,p.z+rnd(-1.6,1.6),rnd(-2,2),rnd(1,3),rnd(-2,2),.35,.4,'#ffe08a',6);if(!h&&p.distanceTo(me.pos)<1.85&&(me.y||0)<1.6){const n=G.hurt;hurt(p);if(G.hurt>n)h=1}
     if(u<1)return false;X.props=X.props.filter(e=>e!==o);shake(.4);gong(1.4);fx.ring(p,3,'#ffe08a',.35);fx.rocks(p,8,'#d8a84a',7,.2);if(v+1<N)late(.2,()=>go(v+1));else{this.t=2.1;this.ghost=0;this.tuck=0;this.spin=0}return true},()=>{for(const e of W)e.kill=1;X.props=X.props.filter(e=>e!==o)})};late(.35,()=>go(0))}
  // 앞발 구르기: 둘레 원, 이어서 바깥 추 셋
  if(k=='stomp'){this.t=3.5;let t=0;lateRun(99,dt=>{t+=dt;this.lift=t<1.05?Math.min(1,t*1.6):0;return t>1.2},()=>{this.lift=0});blastSoon(p.clone().setY(0),3.9,1.15,{k:1,on:()=>{S.slam(2);shake(.6);fx.crack?.(p.clone(),4.2,'#ffd08a',.9)}});late(1.35,()=>{for(let i=0;i<[1,2,3][G.df];i++)late(i*.45,()=>{const c=me.pos.clone().addScaledVector(me.v,.2);keep(c,1.2);fall(c,{r:1.7,T:1.1,look:dropLook,col:'#d8a84a'})})})}
  // 김 뿜기: 세 갈래, 다음은 그 사이 두 갈래
  if(k=='steam'){this.t=3.9;S.roar();const f=v=>{const b=dirTo(p,me.pos);this.tyaw=b;this.nod=-.3;for(const q of v?[-.33,.33]:[-.66,0,.66])flame(p.clone().add(fwd(b+q,1.7)),b+q,{len:8,w:1.9,T:1.15,life:.75,col:['#fffdf2','#ffc890'],foes:14,y:.6});late(1.15,()=>{this.nod=.15;late(.7,()=>this.nod=0)})};f(0);late(1.95,()=>f(1))}
  // 톱니 던지기: 쳐서 되돌릴 수 있다
  if(k=='shots'){this.t=3.5;for(let v=0;v<2;v++)late(v*1.15,()=>{const b=dirTo(p,me.pos),n=v?4:5;this.tyaw=b;this.nod=-.3;(this.w||=[]).push(...fx.warn('fan',p.clone(),b,3.9,0,1.1));late(1.1,()=>{S.shoot();clang(.8);this.nod=.2;late(.3,()=>this.nod=0);for(let i=0;i<n;i++){const w=b+(i-(n-1)/2)*.36;shoot(V(p.x,.9,p.z).add(fwd(w,2.4)),w,{mk:small,sp:7.4,life:2.6,dmg:24,back:()=>clang(1)})}})})}
  // 추 비
  if(k=='rain'){this.t=4.1;S.roar();this.nod=-.5;late(1.2,()=>this.nod=0);for(let i=0;i<6;i++)late(.2+i*.42,()=>{const c=i%2?V(BC.x,0,BC.z).add(fwd(rnd(0,6.283),rnd(2,BR-2.5))):me.pos.clone().addScaledVector(me.v,.25);keep(c,1.2);fall(c.setY(0),{r:1.8,T:1.1,look:dropLook,col:'#d8a84a'})})}
  // 상의 새 공격: 벽 세 곳에서 큰 톱니가 차례로 굴러온다
  if(k=='cogs'){this.t=4.6;S.roar();const b0=rnd(0,6.283);say('톱니를 쳐서 되굴려요!',1.8);for(let i=0;i<4;i++)late(i*.62,()=>{const b=b0+i*2.1,c=V(BC.x,0,BC.z).add(fwd(b,BR-1.1));const y=dirTo(c,me.pos);roll(c,y,{len:BR*2-3,w:2.1,sp:10,T:1.15,look:cogLook,col:'#d8a84a',foes:22})})}
 }}
