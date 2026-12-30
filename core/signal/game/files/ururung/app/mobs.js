// 졸개들. 크기와 움직임이 서로 달라 때리는 맛도 다르다
// 도톨이(폴짝), 구르는 도톨이, 밤톨이(가시 쏘기), 박쥐(내리꽂기), 두꺼비바위(앞이 단단함), 왕도톨이
import * as THREE from 'three';
import {G,X,ENV,DIFF,V,rnd,clamp,dirTo,fwd,angd,fit,later,S16} from './state.js';import {S} from './sound.js';import {skin} from './actor.js';import {ST,lim,cx,hw} from './level.js';import {num,stop,shake,boom,hurt,say,slowmo,hit} from './combat.js';
// 수정 끝은 연한 보라로 밝다. 둘레와 밝기가 같은 곳에서도 보이게
const tipGlow=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying float vTip;').replace('#include <begin_vertex>','#include <begin_vertex>\nvTip=uv.y;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying float vTip;').replace('#include <opaque_fragment>','outgoingLight=mix(outgoingLight,vec3(.72,.55,1.),smoothstep(.55,.8,vTip)*.9);\n#include <opaque_fragment>')};
// 다섯 조각을 한 덩어리로 묶어 한 번에 그린다
let crG;const cryG=()=>{if(crG)return crG;const P=[],U=[];for(const[x,z,h,a]of[[0,0,1.5,0],[.32,.1,1,-.45],[-.3,.14,.95,.5],[.05,-.3,.85,0],[.1,.34,.7,0]]){const c=new THREE.Object3D;c.position.set(x*.6,0,z*.6);c.rotation.set(z*1.2,0,a);c.updateMatrix();const g=new THREE.CylinderGeometry(.02,.2,h,5).translate(0,h/2,0).applyMatrix4(c.matrix).toNonIndexed();P.push(...g.attributes.position.array);U.push(...g.attributes.uv.array)}crG=new THREE.BufferGeometry;crG.setAttribute('position',new THREE.Float32BufferAttribute(P,3));crG.setAttribute('uv',new THREE.Float32BufferAttribute(U,2));crG.computeVertexNormals();return crG};
function gemMat(){const m=new THREE.MeshStandardMaterial({color:0x7a35ff,emissive:0x6a1cff,emissiveIntensity:.75,roughness:.2,flatShading:true,
 stencilWrite:true,stencilRef:4,stencilWriteMask:4,stencilZPass:THREE.ReplaceStencilOp});
 m.onBeforeCompile=tipGlow;return m}
const gemRoot=s=>{const g=new THREE.Group();g.scale.setScalar(s);return g};
// 보스 수정은 따로 빛나고 깨진다
export function crystal(s){const g=gemRoot(s),m=gemMat(),mesh=new THREE.Mesh(cryG(),m);mesh.renderOrder=9;g.add(mesh);g.userData.m=m;return g}
export const KIND={mob:{m:'mob',hp:32,tint:'#c4a8a0'},roll:{m:'mob',hp:36,tint:'#e0a58a'},run:{m:'mob',hp:9,tint:'#e0a58a'},king:{m:'mob',hp:540,tint:'#d8b0a0',big:1,drop:15},burr:{m:'burr',hp:42,tint:'#e8e2d8'},bat:{m:'bat',hp:25,tint:'#ffffff',fly:1.35},toad:{m:'toad',hp:170,tint:'#f2efe8',heavy:1}};
// 스테이지마다 새 졸개를 더한다. 쓰는 법은 STAGES.md
export const reg=(k,d)=>{KIND[k]=d};
// 판마다 고른 그늘빛은 각자 두고, 발밑 타원은 한 번에 그린다
const blobG=new THREE.PlaneGeometry(2,2).rotateX(-Math.PI/2),blobM=new THREE.MeshBasicMaterial({color:0x14191b,opacity:.83});
let batch;
const capacity=64;
class MobBatch extends THREE.Object3D{
 constructor(){
  super();this.mx=new THREE.Matrix4();this.land=[];this.falling=[];
  const mat=new THREE.MeshBasicMaterial({transparent:true,depthWrite:false});
  mat.onBeforeCompile=s=>{
   s.vertexShader='varying vec2 foot;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfoot=position.xz;');
   s.fragmentShader='varying vec2 foot;\n'+s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\ndiffuseColor.a*=1.-smoothstep(.08,1.,dot(foot,foot));')
  };
  this.feet=this.batch(mat,1);
  // 영웅(10) 직전에 깊이를 통과한 수정만 표시한다
  this.gems=new THREE.InstancedMesh(cryG(),gemMat(),capacity);
  this.gems.instanceMatrix.setUsage(THREE.DynamicDrawUsage);this.gems.renderOrder=9;this.gems.count=0;this.add(this.gems)
 }
 batch(mat,order){
  const n=capacity,g=blobG.clone(),ink=new THREE.InstancedBufferAttribute(new Float32Array(n*4),4);
  g.setAttribute('color',ink.setUsage(THREE.DynamicDrawUsage));mat.vertexColors=true;
  const b=new THREE.InstancedMesh(g,mat,n);b.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  b.renderOrder=order;b.count=0;this.add(b);return b
 }
 put(b,mx,mat,k=1){
  const i=b.count++,c=mat.color;
  b.setMatrixAt(i,mx);b.geometry.attributes.color.setXYZW(i,c.r,c.g,c.b,mat.opacity*k)
 }
 // 숲 입구에 아홉이 함께 떨어진다. 낙엽과 그늘은 원래 시간표대로 모은다
 drop(marks){
  for(const [i,e] of marks.entries()){
   const m=e.m;
   if(!this.land[i]){
    const mat=m.material.clone();mat.color.set(0xffffff);mat.opacity=1;
    this.land[i]=this.batch(mat,m.renderOrder)
   }
   m.visible=false;this.falling.push({e,b:this.land[i]})
  }
 }
 // 모두 움직인 뒤에 모아야 밀려난 자리와 사라진 자리도 맞는다
 updateMatrixWorld(force){
  for(const b of this.children)b.count=0;
  for(const m of X.foes){
   if(!m.bl||!m.g.visible||!m.g.parent)continue;
   if(m.cr?.parent&&m.cr.visible){
    m.cr.updateWorldMatrix(true,false);this.gems.setMatrixAt(this.gems.count++,m.cr.matrixWorld)
   }
   if(!m.bl.visible)continue;
   const k=1/(1+Math.max(0,m.b.position.y)*.8),r=m.bl.scale.x*(.6+.4*k);
   this.mx.makeScale(r,1,r*.8).setPosition(m.pos.x,m.pos.y+.05,m.pos.z);
   this.put(this.feet,this.mx,m.bl.material,k)
  }
  for(let i=this.falling.length-1;i>=0;i--){
   const {e,b}=this.falling[i];
   if(e.kill||e.t>=1||!e.m.parent){this.falling.splice(i,1);continue}
   e.m.updateMatrix();this.put(b,e.m.matrix,e.m.material)
  }
  for(const b of this.children){
   b.visible=b.count>0;
   if(!b.visible)continue;
   b.instanceMatrix.needsUpdate=true;b.computeBoundingSphere();
   if(b!==this.gems)b.geometry.attributes.color.needsUpdate=true
  }
  super.updateMatrixWorld(force)
 }
}
// 지금 겨누는 상대 수. balance.js 의 calm 만큼 더해 한꺼번에 덤비는 수를 줄인다
export const aiming=()=>X.foes.filter(o=>o.st=='aim').length+(ST.bal?.calm||0);
export class Mob{
 constructor(x,z,kind,sz=1,drop=0){const K=this.K=KIND[kind],src=X.M[K.m]?.scene||(K.src||=K.mk());
  if(!src.userData.fit){
   const size=fit(src,1).getSize(V());src.userData.fit=1;
   // 긴 귀와 펼친 날개 때문에 그늘이 너무 작거나 커지지 않게
   src.userData.foot=clamp(.96*size.x/size.y,.5,.98)
  }
  const m=src.clone(true);this.mts=[];this.g=new THREE.Group();this.b=new THREE.Group();this.g.add(this.b);this.b.add(m);m.traverse(o=>{if(o.isMesh){o.material=skin(o.material,{edge:X.fx.leafy?1.12:1});this.mts.push(o.material);if(K.tint)o.material.color.set(K.tint)}});
  if(K.cr){this.cr=gemRoot(K.cr[0]);this.cr.position.set(K.cr[1],K.cr[2],K.cr[3]);this.b.add(this.cr)}else if(kind!='run'&&K.cr!==0){this.cr=gemRoot(kind=='toad'?.36:.28);this.cr.position.set(kind=='bat'?0:.26,kind=='bat'?.86:.72,kind=='bat'?-.05:.05);this.cr.rotation.z=kind=='bat'?0:-.5;this.b.add(this.cr)}
  if(!batch)X.scene.add(batch=new MobBatch());
  this.bl=new THREE.Mesh(blobG,blobM);this.bl.scale.setScalar((src.userData.foot??.74)*sz);
  this.pos=this.g.position;this.pos.set(x,0,z);this.kind=kind;this.sz=sz;this.h=sz;this.r=(K.r||(kind=='bat'?.5:.52))*sz;this.big=!!K.big;this.hvy=!!K.heavy;this.hp=K.hp*(kind=='mob'&&sz<.9?.38:1)*DIFF[G.df].hp*(ST.bal?.mob||1);this.max=this.hp;this.v=V();this.vy=0;this.fly=K.fly||0;this.y=drop||this.fly;this.on=true;this.t=rnd(.7,1.9);this.st='go';this.ph=rnd(0,6);this.sq=this.sqv=this.flash=this.shake=this.roll=this.yaw=this.pitch=this.spin=0;this.g.scale.setScalar(sz);X.scene.add(this.g);K.init?.(this);
  if(drop){
   const marks=X.fx.warn('circle',this.pos.clone(),0,this.r+.5,0,Math.sqrt(drop/10),'#bfeaff',true);
   if(ST.no===1)batch.drop(marks)
  }else X.fx.dust(this.pos,6,.4)}
 punch(v){this.sqv+=v*1.6}
 guard(from,big,up){return this.K.guard?this.K.guard(this,from,big,up):this.kind=='toad'&&this.st!='rest'&&!this.flip&&!big&&up<7&&Math.abs(angd(dirTo(this.pos,from),this.yaw))<1.15}
 take(dmg,yaw,kb,up,auto){if(this.K.take&&(dmg=this.K.take(this,dmg,yaw,kb,up))===false)return;this.hp-=dmg;const w=ENV.kb*(this.big?.2:this.hvy?.35:this.sz<.9?1.35:1);this.v.set(Math.sin(yaw)*kb*w,0,Math.cos(yaw)*kb*w);if(up)this.vy=Math.max(this.vy,up*(this.big?.3:this.hvy?.6:this.sz<.9?1.15:1));if(up||kb>3||dmg>6){if(!this.big&&!this.hvy&&this.st=='aim'){this.st='go';this.t=rnd(.6,1.2);this.unwarn()}this.dz=Math.max(this.dz||0,.35)}
  // 가벼운 한 대에도 잠깐 움찔한다. 0.4초에 한 번이라 붙들어 두지는 못한다
  if(!auto&&!this.big&&!this.hvy&&this.st!='roll'&&this.st!='swoop'&&G.t-(this.fT??-9)>.4){this.fT=G.t;this.dz=Math.max(this.dz||0,.12)}
  if(this.kind=='king'&&this.hp>0&&this.hp<this.max*.6&&!this.called){this.called=1;X.onKing?.(this)}
  if(this.kind=='toad'&&up>=7&&!this.flip){this.flip=2.6;this.unwarn();this.st='go';this.t=1;num(V(this.pos.x,2.4,this.pos.z),'벌러덩!','#ffe36b',1.5);S.jar()}
  if(this.hp<=0)this.free()}
 unwarn(){if(this.w){for(const e of this.w)e.kill=1;this.w=null}}
 free(){ // 수정이 깨지면 제정신이 들어 신나게 날아간다
  if(!this.on)return;this.on=false;this.st='calm';this.cT=0;this.unwarn();if(this.cr)this.b.remove(this.cr);this.K.free?.(this);const fx=X.fx,p=V(this.pos.x,this.y+this.sz*.6,this.pos.z);S.pop(G.kills%8);fx.burst(p,this.big?46:14,[this.cr?'#b48cff':'#a1a1a1','#fff'],{sp:this.big?14:9,size:.36*Math.max(.8,this.sz)});
  // 수정 파편만 보라로 두고, 큰 별은 같은 밝기의 무채색으로 그린다.
  fx.star(p,3*this.sz,'#c6c6c6',.2);G.kills++;G.left--;
  const a=dirTo(X.me.pos,this.pos)+rnd(-.4,.4),q=this.big||this.hvy?5:rnd(9,16);this.vy=this.big||this.hvy?9:rnd(8,13);this.v.set(Math.sin(a)*q,0,Math.cos(a)*q);this.tum=rnd(10,20);
  if(G.left<=0&&G.phase=='fight'){this.last=1;this.v.set((X.me.pos.x-this.pos.x)*.7,0,13);this.vy=12}
  if(this.big){S.crack();shake(.8);stop(170);slowmo(.3,.6);fx.ring(this.pos,7,'#ffe36b',.5);fx.ball(p,3,'#ffe36b',.35)}
  if(Math.random()<(this.big?1:.16))X.drops.push(mkDrop(this.pos,this.big||Math.random()<.35?'heart':'star'))}
 remove(){this.K.gone?.(this);X.scene.remove(this.g);this.dead=true}
 upd(dt,rdt){const me=X.me,fx=X.fx;this.t-=dt*(this.st=='go'?ST.bal?.pace||1:1);this.flash=Math.max(0,this.flash-rdt*9);for(const q of this.mts)q.userData.u.fl.value=this.flash;this.shake=Math.max(0,this.shake-rdt*2.5);if(this.dz)this.dz=Math.max(0,this.dz-dt);if(this.open>0)this.open-=dt;if(this.flip)this.flip=Math.max(0,this.flip-dt);
  const base=this.on?this.fly*(this.dive??1):0,air=this.y>base+.02||this.vy>0;
  if(air){this.vy-=(this.st=='calm'?17:21*ENV.grav)*dt;this.y+=this.vy*dt;if(this.y<=base){const hard=this.vy<-11;this.y=base;this.vy=0;if(!this.fly){this.sqv-=hard?9:5;fx.dust(this.pos,5,.3*this.sz)}if(this.big&&hard){boom(this.pos.clone(),2.6,1);if(!this.landed){this.landed=1;S.roar();say('왕도톨이가 나타났다!',1.6)}}}}
  else if(this.fly)this.y+=(base-this.y)*Math.min(1,dt*8);
  this.pos.addScaledVector(this.v,dt);this.v.multiplyScalar(Math.exp(-(air?1.3:7*ENV.drag)*dt));
  if(this.st=='calm'){this.cT+=dt;if(this.y>0&&this.cT<1.3)this.roll+=dt*(this.tum||8);else this.roll=0;if(this.y<=0){this.vy=5;this.v.set(Math.sign(this.pos.x-cx(this.pos.z)||1)*6,0,rnd(-1,1))}if(this.cT>1.9){fx.dust(this.pos,8);this.remove()}}
  else if(!air&&!this.dz&&!this.flip)if(this.K.think)this.K.think(this,dt,me.pos.distanceTo(this.pos),dirTo(this.pos,me.pos));else this[{king:'hop',mob:'hop',roll:'roll_'}[this.kind]||this.kind](dt,me.pos.distanceTo(this.pos),dirTo(this.pos,me.pos));
  // 너무 멀리 있으면 제 버릇과 상관없이 다가온다. 화면 밖 구석에 혼자 남아 길이 안 열리는 일이 없게
  if(this.on&&!air&&!this.dz&&this.st=='go'&&G.phase=='fight'&&me.pos.distanceTo(this.pos)>10)this.v.lerp(V(me.pos.x-this.pos.x,0,me.pos.z-this.pos.z).setLength(3),Math.min(1,dt*5));
  if(this.on&&this.kind!='run'&&this.st!='roll')lim(this.pos,this.r);
  if(this.on)for(const o of X.foes)if(o!==this&&o.on&&o.sz&&!!o.fly==!!this.fly){const dx=this.pos.x-o.pos.x,dz=this.pos.z-o.pos.z,l2=Math.hypot(dx,dz),m=this.r+o.r;if(l2<m&&l2>.01){const k=(m-l2)*.3*(o.big||o.hvy?1:.5);this.pos.x+=dx/l2*k;this.pos.z+=dz/l2*k}}
  this.sqv+=(-this.sq*300-this.sqv*13)*rdt;this.sq=clamp(this.sq+this.sqv*rdt,-.45,.5);this.b.scale.set(1-this.sq*.55,1+this.sq,1-this.sq*.55);this.b.position.set(Math.sin(performance.now()*.1)*this.shake*.2,this.y/this.sz,0);
  const sp=this.st=='roll'?30:this.st=='aim'&&this.kind!='toad'&&this.kind!='burr'&&this.kind!='bat'?14:0;this.spin+=(sp-this.spin)*Math.min(1,dt*6);this.sa=(this.sa||0)+this.spin*dt;if(this.spin<1)this.sa*=Math.exp(-dt*9);this.g.rotation.y=this.yaw+this.sa%6.283;
  const wb=this.st=='calm'?0:this.st=='roll'?.32:this.hvy?.03:.1;this.b.rotation.order='YXZ';this.b.rotation.x=(this.st=='calm'||this.kind=='run'?this.roll:air&&!this.big&&!this.hvy?this.roll+=dt*9:(this.roll=0))+this.pitch+Math.sin(G.t*5+this.ph)*wb;this.b.rotation.z=(this.flip?Math.PI*Math.min(1,(2.6-this.flip)*7,this.flip*6)+Math.sin(G.t*20)*.08:0)+Math.cos(G.t*4.3+this.ph)*wb;if(this.flip)this.b.position.y+=.75*Math.min(1,(2.6-this.flip)*7,this.flip*6);
  if(this.fly&&this.on){const f=Math.sin(G.t*17+this.ph);this.b.scale.x*=1+f*.13;this.b.scale.y*=1-f*.07;this.b.position.y+=f*.08}if(this.jy&&this.st=='jump')this.b.position.y+=this.jy;this.K.tick?.(this,dt,rdt)}
 // 폴짝폴짝 다가와 몸을 부풀렸다가 쾅
 hop(dt,d,a){const wr=this.big?3.1:1.45*Math.max(.8,this.sz);this.yaw=this.st=='aim'?this.yaw:a;if(this.st=='go'&&this.t<=0){if(d<(this.big?5:2.5)&&(this.big||aiming()<Math.min(3,ST.cap||3))){this.st='aim';this.t=this.big?1:.82;this.w=fx1('circle',this.pos.clone(),0,wr,0,this.t);if(this.big)S.warn()}else{this.vy=this.big?7:5;const q=Math.min(5.2,d*2);this.v.set(Math.sin(a)*q,0,Math.cos(a)*q);this.sqv+=4;this.t=rnd(.4,.95)}}
  else if(this.st=='aim'){this.sqv-=dt*12;if(this.t<=0){this.w=null;this.st='go';this.t=1.1;this.sqv+=9;if(this.big)boom(this.pos.clone(),3,1);else{this.vy=4;X.fx.ring(this.pos,wr*1.2,'#fff1ab',.3)}if(d<wr+.3)hurt(this.pos)}}}
 // 가시를 부풀렸다가 세 갈래로 쏜다. 가시는 쳐서 되돌려 보낼 수 있다
 burr(dt,d,a){this.yaw+=angd(a,this.yaw)*Math.min(1,dt*8);if(this.st=='go'&&this.t<=0){if(d<7.5&&d>1.8&&aiming()<Math.min(4,ST.cap||4)){this.st='aim';this.t=.8;this.dir=a}else{const q=d<3?a+Math.PI+rnd(-.6,.6):a+rnd(-.7,.7);this.vy=5.5;this.v.set(Math.sin(q)*4.6,0,Math.cos(q)*4.6);this.sqv+=4;this.t=rnd(.5,.9)}}
  else if(this.st=='aim'){this.sqv+=dt*16;this.dir=a;this.b.position.x+=Math.sin(G.t*60)*.04;if(Math.random()<.4)X.fx.p(this.pos.x+rnd(-.6,.6),rnd(.3,1.1),this.pos.z+rnd(-.6,.6),0,1,0,.3,.3,'#ffb04a');if(this.t<=0){this.st='go';this.t=rnd(1.5,2.3);this.sqv-=9;S.shoot();for(const k of[-.32,0,.32])shoot(V(this.pos.x,.7,this.pos.z),this.dir+k)}}}
 // 하늘에서 맴돌다가 줄을 따라 내리꽂는다
 bat(dt,d,a){if(this.st=='go'){const w=a+Math.sin(G.t*.9+this.ph)*1.3,q=d>5?4.4:d<3?-3.4:1.4;this.yaw=a;this.v.lerp(fwd(w,q),Math.min(1,dt*3));if(this.t<=0&&d<8&&aiming()<Math.min(3,ST.cap||3)){this.st='aim';this.t=.8;this.dir=a;this.w=fx1('line',this.pos.clone(),a,.95,8,.8);S.flap()}}
  else if(this.st=='aim'){this.yaw=this.dir;this.pitch=-.5;this.v.multiplyScalar(.8);this.dive=1.25;if(this.t<=0){this.w=null;this.st='swoop';this.t=.5;S.dodge()}}
  else{this.pitch=.55;this.dive=.42;this.v.copy(fwd(this.dir,16));if(Math.random()<.7)X.fx.p(this.pos.x,this.y+.4,this.pos.z,0,0,0,.25,.5,'#368fc1');if(d<1.05)hurt(this.pos);if(this.t<=0){this.st='go';this.open=.65;this.t=rnd(1.3,2.4);this.pitch=0;this.dive=1;this.v.multiplyScalar(.2)}}}
 // 앞이 바위라 단단하다. 뛰어올라 내려찍은 뒤가 빈틈
 toad(dt,d,a){if(this.st!='jump')this.yaw+=angd(a,this.yaw)*Math.min(1,dt*(this.st=='rest'?0:1.7));if(this.st=='rest'){if(this.t<=0){this.st='go';this.t=rnd(.5,1)}}
  else if(this.st=='go'&&this.t<=0&&aiming()<Math.min(4,ST.cap||4)){this.st='aim';this.t=.95;const q=Math.min(d,6);this.to=V(this.pos.x+Math.sin(a)*q,0,this.pos.z+Math.cos(a)*q);lim(this.to,1);this.w=fx1('circle',this.to.clone(),0,2.2,0,1.4);S.warn()}
  else if(this.st=='aim'){this.sqv-=dt*10;if(this.t<=0){this.st='jump';this.t=.45;this.fr=this.pos.clone();this.w=null;this.sqv+=8;S.whoosh()}}
  else if(this.st=='jump'){const u=clamp(1-this.t/.45,0,1);this.pos.lerpVectors(this.fr,this.to,u);this.jy=Math.sin(u*Math.PI)*2.6;if(this.t<=0){this.jy=0;this.st='rest';this.t=this.open=1.5;this.sqv-=10;boom(this.pos.clone(),2.1,.6);if(X.me.pos.distanceTo(this.pos)<2.5)hurt(this.pos)}}}
 // 내리막에서 굴러 내려온다. 치면 도로 굴러간다
 run(dt,d){this.st='roll';this.yaw=0;this.roll+=dt*13;this.v.set((cx(this.pos.z+1)+this.lane-this.pos.x)*3,0,this.spd);if(Math.random()<.4)X.fx.dust(this.pos,1,.2);if(d<.95)hurt(this.pos);if(this.pos.z>X.me.pos.z+9){this.on=false;this.remove()}}
}
// 구르는 도톨이의 움직임(상태 이름이 roll 이라 따로 붙인다)
const fx1=(...a)=>X.fx.warn(...a);
Mob.prototype.roll_=function(dt,d,a){if(this.st=='go'){this.yaw=a;if(this.t<=0){if(aiming()>=3)this.t=.4;else{this.st='aim';this.t=.9;this.dir=a;this.w=fx1('line',this.pos.clone(),a,1.1,11,.9)}}}else if(this.st=='aim'){this.sqv-=dt*9;if(this.t<=0){this.w=null;this.st='roll';this.t=.8;S.dodge()}}else{this.v.copy(fwd(this.dir,15));if(Math.random()<.5)X.fx.dust(this.pos,2,.2);if(d<1.1)hurt(this.pos);if(lim(this.pos,this.r)||this.t<=0){this.st='go';this.t=rnd(.6,1.4);this.v.multiplyScalar(.2)}}};
// ---------- 날아오는 가시 ----------
const spG=new THREE.ConeGeometry(.16,.75,6).rotateX(Math.PI/2),spM=new THREE.MeshBasicMaterial({color:0xffe08a}),spO=new THREE.MeshBasicMaterial({color:0xff6a1a,side:THREE.BackSide});
// o: sp 빠르기, mk 제 모양(3D를 돌려주는 함수), life 몇 초, dmg 되받아쳤을 때 피해, back(s) 되받을 때, onFoe(f,s) 되받은 것이 맞을 때, on(s) 영웅에게 닿을 때(참이면 다치지 않음)
export function shoot(p,yaw,o={}){const m=new THREE.Group();if(o.mk)m.add(o.mk());else{m.add(new THREE.Mesh(spG,spM));const b=new THREE.Mesh(spG,spO);b.scale.set(1.9,1.9,1.35);m.add(b)}m.position.copy(p);m.rotation.y=yaw;X.scene.add(m);const s={m,p:m.position,v:fwd(yaw,o.sp||6.6),t:0,mine:o.mine||0,dmg:o.dmg||8,o};X.shots.push(s);return s}
export function shotsUpd(dt){const me=X.me;for(let i=X.shots.length-1;i>=0;i--){const s=X.shots[i];s.t+=dt;s.p.addScaledVector(s.v,dt);s.m.rotation.z+=dt*12;if(Math.random()<.35)X.fx.p(s.p.x,s.p.y,s.p.z,0,0,0,.25,.35,s.mine?'#7ff5ea':'#ff8a2a');let gone=s.t>(s.o.life||2.4)||lim(s.p.clone(),-.4,true);if(!gone&&s.mine){const f=X.foes.find(f=>f.on&&Math.hypot(f.pos.x-s.p.x,f.pos.z-s.p.z)<f.r+.4);if(f){hit(f,s.dmg,{stopMs:34,kb:4,up:4,color:'#7ff5ea',size:1.7,from:s.p.clone().addScaledVector(s.v,-.1)});s.o.onFoe?.(f,s);gone=1}}else if(!gone&&Math.hypot(me.pos.x-s.p.x,me.pos.z-s.p.z)<.52&&(me.y||0)<1.3){if(s.o.on?.(s))gone=1;else if(me.inv>0||me.hurtT<=0){hurt(s.p);gone=me.inv<=0}}if(gone){X.scene.remove(s.m);X.shots.splice(i,1)}}}
// 가까운 가시를 쳐서 되돌린다
export function parry(p,r){for(const s of X.shots)if(!s.mine&&Math.hypot(s.p.x-p.x,s.p.z-p.z)<r){s.mine=1;const f=X.foes.filter(f=>f.on).sort((a,b)=>a.pos.distanceTo(s.p)-b.pos.distanceTo(s.p))[0],a=f?dirTo(s.p,f.pos):X.me.yaw;s.v.copy(fwd(a,17));s.m.rotation.y=a;s.t=0;s.dmg=s.o.dmg||14;s.o.back?.(s);G.reflect++;S.jar();num(s.p.clone(),'받아치기!','#7ff5ea',1.25);X.fx.star(s.p,2.2,'#7ff5ea',.18)}}
// ---------- 떨어진 것 줍기: 하트와 별 조각 ----------
// 하트 반쪽과 별 한 귀퉁이를 둥글게 빚는다
function dropShape(heart){
 const path=new THREE.Path();
 if(heart)path.moveTo(0,.136).bezierCurveTo(-.06,.136,-.072,.275,-.167,.275)
  .bezierCurveTo(-.26,.275,-.326,.195,-.326,.067)
  .bezierCurveTo(-.326,-.071,-.205,-.19,-.083,-.305)
  .quadraticCurveTo(-.033,-.356,0,-.356);
 else path.moveTo(0,.386).bezierCurveTo(-.094,.386,-.08,.2,-.127,.175);
 const half=path.getPoints(heart?4:5),back=half.slice(1).reverse().map(p=>new THREE.Vector2(-p.x,p.y));
 if(heart)return half.concat(back.slice(1));
 half.pop();
 const edge=[],o=new THREE.Vector2();
 for(let i=0;i<5;i++){
  for(const p of half)edge.push(p.clone().rotateAround(o,i*Math.PI*2/5));
  for(const p of back)edge.push(p.clone().rotateAround(o,(i+1)*Math.PI*2/5))
 }
 for(const p of edge)if(p.y<0)p.y*=.95;
 return edge
}
// 가운데와 앞뒤 고리를 잇는다
function dropGeo(heart){
 const edge=dropShape(heart),n=edge.length,z=heart?.18:.136,y=heart?-.055:0,pos=[],idx=[];
 for(const p of edge)pos.push(p.x,p.y,0);
 for(const s of[1,-1]){
  const tri=(a,b,c)=>s>0?idx.push(a,b,c):idx.push(a,c,b);
  let base=0;
  for(const [r,h] of [[.93,.52],[.7,.88]]){
   const next=pos.length/3;
   for(const [i,p] of edge.entries()){
    const j=(i+1)%n;
    pos.push(p.x*r,y+(p.y-y)*r,z*h*s);
    tri(base+i,base+j,next+j);tri(base+i,next+j,next+i)
   }
   base=next
  }
  const tip=pos.length/3;pos.push(0,y,z*s);
  for(let i=0;i<n;i++)tri(base+i,base+(i+1)%n,tip)
 }
 const g=new THREE.BufferGeometry(),count=pos.length/3,xyz=new Float32Array(pos.length*2);
 xyz.set(pos);g.setAttribute('position',new THREE.BufferAttribute(xyz,3));g.setIndex(idx);g.computeVertexNormals();
 // 바깥 껍질은 뒤집어 한 번에 그린다. 기울기가 0인 곳이 먹선
 const normal=g.attributes.normal.array;
 for(let i=0;i<pos.length;i++)xyz[pos.length+i]=pos[i]+normal[i]*.034;
 for(let i=idx.length-1;i>=0;i--)idx.push(idx[i]+count);
 g.setIndex(idx);return g
}
// 세 단으로 밝히고 왼쪽 위에 흰 빛 한 점만 맺는다
function dropMat(lo,mid,hi){
 const m=new THREE.MeshBasicMaterial({color:mid});
 m.onBeforeCompile=s=>{
  for(const [k,v] of Object.entries({ink:0x2b2230,low:lo,high:hi}))s.uniforms[k]={value:new THREE.Color(v)};
  const vary='varying vec3 dropN; varying vec2 dropP;\n';
  s.vertexShader=vary+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
dropN=normalMatrix*normal;
vec3 offset=mat3(modelViewMatrix)*position,center=modelViewMatrix[3].xyz;
float scale=length(modelViewMatrix[0].xyz);
dropP=(offset.xy-center.xy*(offset.z/center.z))/scale;
dropP-=vec2(-.105,.087)*(.54+.46*abs(modelViewMatrix[0].x)/scale);`);
  s.fragmentShader=vary+'uniform vec3 ink,low,high;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
if(dot(dropN,dropN)<.0001)diffuseColor.rgb=ink;
else{
 float l=dot(normalize(dropN),vec3(-.42,.8,.43));
 vec3 c=mix(low,diffuseColor.rgb,smoothstep(.02,.065,l));
 c=mix(c,high,smoothstep(.72,.765,l));
 float d=length(vec2(dropP.x+dropP.y,(dropP.x-dropP.y)*1.65));
 diffuseColor.rgb=mix(vec3(1.),c,smoothstep(.071,.085,d));
}`)
 };
 return m
}
const dG={heart:dropGeo(true),star:dropGeo(false)},dM={heart:dropMat(0xcb1642,0xff365c,0xff8797),star:dropMat(0xe6af10,0xffdf24,0xfff68a)};
export function mkDrop(p,k){const m=new THREE.Mesh(dG[k],dM[k]);m.position.set(p.x,.7,p.z);X.scene.add(m);return{m,k,t:0,vy:6,y:.7}}
// ---------- 항아리: 치면 깨지고 가끔 하트가 나온다 ----------
export function mkJar(u,off){const src=X.M.jar.scene;if(!src.userData.fit){fit(src,1);src.userData.fit=1}const m=src.clone(true),g=new THREE.Group();g.add(m);m.traverse(o=>{if(o.isMesh){o.material=new THREE.MeshLambertMaterial({map:o.material.map,color:X.fx.leafy?0x9c9088:0xffffff});o.castShadow=true}});g.position.set(cx(-u)+off*(hw(-u)-.6),0,-u);g.rotation.y=rnd(-.6,.6);g.scale.setScalar(rnd(.85,1.1));X.scene.add(g);X.jars.push({g,p:g.position})}
// 스테이지가 놓는 물건: {p 자리, r 크기, on 켜짐, strike(어디서 맞았나)}. 영웅이 휘두르면 strike 를 부른다. 한 번에 여러 번 부르지 않게 0.25초 쉰다
export function smash(p,r){for(const o of[...X.props])if(o.on!==false&&G.t-(o.sT??-9)>.25&&Math.hypot(o.p.x-p.x,o.p.z-p.z)<r+(o.r||.5)){o.sT=G.t;o.strike?.(p)}
 ST.swing?.(p,r);jarHit(p,r)}
export function jarHit(p,r){for(let i=X.jars.length-1;i>=0;i--){const j=X.jars[i];if(Math.hypot(j.p.x-p.x,j.p.z-p.z)>r+.45)continue;X.jars.splice(i,1);X.scene.remove(j.g);G.jars++;S.jar();shake(.12);X.fx.rocks(j.p,12,'#8a4a34',6,.2);X.fx.burst(V(j.p.x,.6,j.p.z),10,['#ffd84d','#fff'],{sp:6});G.ult=Math.min(1,G.ult+.03);X.drops.push(mkDrop(j.p,X.me.hp<5&&Math.random()<.45?'heart':'star'))}}
