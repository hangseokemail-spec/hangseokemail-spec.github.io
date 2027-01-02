// 무거운 망치를 드는 법. 쉴 때와 달릴 때는 어깨에 메고, 휘두를 때는 머리가 땅 위에서 멈춘다.
// 동작 자료는 그대로 두고, 매 장면 동작이 정해진 뒤에 오른팔과 손목만 고쳐 쓴다. 맞는 때와 길이는 바뀌지 않는다.
import * as THREE from 'three';import {G} from './state.js';
const V=()=>new THREE.Vector3(),Q=()=>new THREE.Quaternion(),UP=new THREE.Vector3(0,1,0);
const REST={idle:1,joy:1,run:1},DOWN={hammer:1,slam:1};           // 어깨에 메는 동작
const FLOOR=-.035;                         // 머리가 흙에 살짝 묻히는 깊이(미터)
// 원래 값을 기억해 둔다. 멈춘 동작에서는 뼈가 다시 쓰이지 않아 고친 값이 쌓이기 때문이다
class Fix{constructor(b){this.b=b;this.raw=b.quaternion.clone();this.set=Q().set(9,9,9,9)}begin(){if(this.b.quaternion.equals(this.set))this.b.quaternion.copy(this.raw);else this.raw.copy(this.b.quaternion)}end(){this.set.copy(this.b.quaternion)}}
// 펴진 손을 자루 둘레로 오므린다. 손가락 뼈가 없으므로 처음 한 번 살의 자리를 말아 둔다
// kn 손가락이 접히는 곳, R 자루 가운데까지, tilt 자루가 손바닥을 비스듬히 지나는 각
const KN=.15,R=.1,TILT=.5;
export function curl(a,bone='RightHand'){let sm;a.model.traverse(o=>{if(o.isSkinnedMesh)sm=o});const sk=sm.skeleton,i=sk.bones.findIndex(b=>b.name==bone),g=sm.geometry=sm.geometry.clone(),P=g.attributes.position,N=g.attributes.normal,I=g.attributes.skinIndex,W=g.attributes.skinWeight,s=V();
 a.g.updateMatrixWorld(true);a.bones[bone].getWorldScale(s);const M=new THREE.Matrix4().makeScale(s.x,s.y,s.z).multiply(sk.boneInverses[i]).multiply(sm.bindMatrix),MI=M.clone().invert(),np=new Float32Array(P.count*3),nn=new Float32Array(P.count*3),v=V(),n=V(),u=new THREE.Vector3(0,Math.cos(TILT),-Math.sin(TILT)),ax=new THREE.Vector3(0,Math.sin(TILT),Math.cos(TILT));
 for(let j=0;j<P.count;j++){v.fromBufferAttribute(P,j);n.fromBufferAttribute(N,j);let k=0;for(let c=0;c<4;c++)if(I.getComponent(j,c)==i)k+=W.getComponent(j,c);
  if(k>.5){v.applyMatrix4(M);n.transformDirection(M);
   if(v.x<-.065&&v.y<.24&&v.z>.02){const f=Math.min(1,(-.065-v.x)/.04);v.y+=(.03+v.y*.3-v.y)*f}                  // 엄지는 자루 아래로 돌려 감는다
   else{const q=v.dot(u)-KN*u.y,h=v.dot(ax);if(q>0){const t=q/R,r=R+v.x;v.set(-R+r*Math.cos(t),0,0).addScaledVector(u,KN*u.y+r*Math.sin(t)).addScaledVector(ax,h);n.applyAxisAngle(ax,t)}}
   v.applyMatrix4(MI);n.transformDirection(MI)}
  v.toArray(np,j*3);n.toArray(nn,j*3)}
 g.setAttribute('position',new THREE.BufferAttribute(np,3));g.setAttribute('normal',new THREE.BufferAttribute(nn,3))}
// 자루를 오므린 손가락 고리 안에 놓는다
export function seat(w){w.position.set(-R,0,0).addScaledVector(new THREE.Vector3(0,Math.cos(TILT),-Math.sin(TILT)),KN*Math.cos(TILT));w.rotation.set(Math.PI/2-TILT,0,0)}
export function heavyGrip(a,w,box,carry=true){
 const B=a.bones,arm=B.RightArm,fore=B.RightForeArm,hand=B.RightHand,fx=[arm,fore,hand].map(b=>new Fix(b));
 const p0=V(),p1=V(),p2=V(),t=V(),d=V(),e=V(),ax=V(),h=V(),c=V(),q=Q(),pq=Q(),wq=Q(),rel=Q(),q0=Q(),q1=Q(),hq=Q(),m=new THREE.Matrix4(),x=V(),y=V(),z=V(),back=carry?w.quaternion.clone().invert():Q();let k=carry?1:0;   // back: 휘두를 때 자루가 원래 동작의 방향을 따르게
 // 뼈를 세계 방향으로 돌린다
 const turn=(b,dq,amt=1)=>{b.getWorldQuaternion(q0);q1.copy(dq).multiply(q0);b.parent.getWorldQuaternion(pq).invert();q1.premultiply(pq);b.quaternion.slerp(q1,amt);b.updateMatrixWorld(true)};
 const local=(v,X,Y,Z)=>v.set(X,Y,Z).applyAxisAngle(UP,a.yaw);
 const low=dq=>{let n=9;for(const s of box){c.copy(s).applyMatrix4(m).sub(h).applyQuaternion(dq);n=Math.min(n,c.y+h.y)}return n};
 // 손을 t 자리로 옮긴다. e 는 팔꿈치가 향할 쪽
 const reach=amt=>{const l1=p0.distanceTo(p1),l2=p1.distanceTo(p2);d.copy(t).sub(p0);const L=Math.min(d.length(),(l1+l2)*.98);d.normalize();t.copy(p0).addScaledVector(d,L);
   const A=(l1*l1+L*L-l2*l2)/(2*L),H=Math.sqrt(Math.max(0,l1*l1-A*A));e.addScaledVector(d,-e.dot(d)).normalize();
   e.multiplyScalar(H).addScaledVector(d,A);turn(arm,q.setFromUnitVectors(p1.sub(p0).normalize(),e.normalize()),amt);
   fore.getWorldPosition(p1);hand.getWorldPosition(p2);turn(fore,q.setFromUnitVectors(p2.sub(p1).normalize(),t.sub(p1).normalize()),amt)};
 const joints=()=>{arm.getWorldPosition(p0);fore.getWorldPosition(p1);hand.getWorldPosition(p2)};
 // 망치의 때리는 면은 머리의 양 끝(x). 자루를 손안에서 돌려(roll) 휘두르는 쪽으로 늘 그 면이 앞서게 한다
 const seatQ=w.quaternion.clone(),HEAD=V().set(0,(box[0].y+box.at(-1).y)/2,0),FACE=Math.abs(box[0].x),old=V(),vel=V();let roll=0;
 const near=(v,go)=>{const c=Math.atan2(-v.z,v.x)-roll;roll+=(c-Math.PI*Math.round(c/Math.PI))*go},spin=()=>{w.quaternion.setFromAxisAngle(UP,roll).premultiply(seatQ);w.updateMatrixWorld(true)};
 const lead=dt=>{w.quaternion.copy(seatQ);w.updateWorldMatrix(true,false);c.copy(HEAD).applyMatrix4(w.matrixWorld).sub(a.pos);vel.copy(c).sub(old);old.copy(c);w.getWorldQuaternion(wq).invert();
  const v=vel.length();if(k<.5&&v>Math.max(.015,1.2*dt)&&v<2){vel.divideScalar(v).applyQuaternion(wq);if(Math.hypot(vel.x,vel.z)>.5)near(vel,1-Math.exp(-45*dt))}
  roll+=(Math.PI*Math.round(roll/Math.PI)-roll)*k;spin()};
 // 내려칠 때는 팔을 낮추고 자루를 눕혀 때리는 면이 땅에 반듯하게 닿게 한다
 const strike=()=>{m.copy(w.matrixWorld);const s=x.setFromMatrixColumn(m,0).length(),hy=FACE*s+FLOOR,up=Math.abs(x.y/s),y0=c.copy(HEAD).applyMatrix4(m).y;
  const g=(DOWN[a.cur]||0)*(1-k)*THREE.MathUtils.smoothstep(up,.3,.65)*(1-THREE.MathUtils.smoothstep(y0,hy*1.4,hy*1.4+.5));a.land=g;if(g<.01)return;
  joints();t.copy(p2);t.y=Math.max(hy,p2.y-.5);e.copy(p1).sub(p0);reach(g);hand.getWorldPosition(h);
  y.setFromMatrixColumn(m.copy(w.matrixWorld),1).normalize();const sn=THREE.MathUtils.clamp((h.y-hy)/(HEAD.y*s),-.25,.8);z.set(y.x,0,y.z).normalize().multiplyScalar(Math.sqrt(1-sn*sn));z.y=-sn;turn(hand,q.setFromUnitVectors(y,z),g);
  w.quaternion.copy(seatQ);w.updateWorldMatrix(true,false);w.getWorldQuaternion(wq).invert();near(vel.copy(UP).applyQuaternion(wq),g);spin()};
 return dt=>{for(const f of fx)f.begin();hand.quaternion.multiply(back);a.g.updateMatrixWorld(true);
  const want=carry&&REST[a.cur]?1:0;k+=(want-k)*(1-Math.exp(-(want?11:34)*dt));if(k<.004)k=0;
  if(carry)lead(dt);
  if(k){joints();t.copy(p0).add(local(d,...CARRY.hand));local(e,...CARRY.elbow);reach(k);
   // 자루는 어깨 너머 뒤로, 머리의 때리는 면은 앞뒤로
   local(y,...(G.mode=='title'?CARRY.show:CARRY.dir)).normalize();local(x,0,0,1);x.addScaledVector(y,-x.dot(y)).normalize();z.crossVectors(x,y);wq.setFromRotationMatrix(m.makeBasis(x,y,z));
   hand.getWorldQuaternion(hq);w.quaternion.copy(seatQ);w.updateMatrixWorld(true);w.getWorldQuaternion(rel);q.copy(wq).multiply(rel.invert());turn(hand,q,k);spin()}
  if(carry)strike();
  // 그래도 땅에 묻히면 자루를 들어 머리가 땅 위에 놓이게 한다
  w.updateWorldMatrix(true,false);m.copy(w.matrixWorld);hand.getWorldPosition(h);q.identity();
  if(low(q)<FLOOR){d.set(0,1,0).transformDirection(m);e.set(d.x,0,d.z);e.add(local(x,-.12,0,.3));e.normalize();e.y=1.7;e.normalize();wq.setFromUnitVectors(d,e);let lo=0,hi=1;for(let i=0;i<9;i++){const s=(lo+hi)/2;q.identity().slerp(wq,s);low(q)<FLOOR?lo=s:hi=s}q.identity().slerp(wq,hi);turn(hand,q)}
  for(const f of fx)f.end()}}
export const CARRY={hand:[-.16,-.2,.26],elbow:[-.6,-1,.1],dir:[-.26,.8,-.55],show:[-.12,.42,-.9]};
