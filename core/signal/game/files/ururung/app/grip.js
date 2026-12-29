// 무거운 망치를 드는 법. 쉴 때와 달릴 때는 어깨에 메고, 휘두를 때는 머리가 땅 위에서 멈춘다.
// 동작 자료는 그대로 두고, 매 장면 동작이 정해진 뒤에 오른팔과 손목만 고쳐 쓴다. 맞는 때와 길이는 바뀌지 않는다.
import * as THREE from 'three';import {G} from './state.js';
const V=()=>new THREE.Vector3(),Q=()=>new THREE.Quaternion(),UP=new THREE.Vector3(0,1,0);
const REST={idle:1,joy:1,run:1};           // 어깨에 메는 동작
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
 return dt=>{for(const f of fx)f.begin();hand.quaternion.multiply(back);a.g.updateMatrixWorld(true);
  const want=carry&&REST[a.cur]?1:0;k+=(want-k)*(1-Math.exp(-(want?11:34)*dt));if(k<.004)k=0;
  if(k){arm.getWorldPosition(p0);fore.getWorldPosition(p1);hand.getWorldPosition(p2);const l1=p0.distanceTo(p1),l2=p1.distanceTo(p2),run=a.cur=='run';
   t.copy(p0).add(local(d,...CARRY.hand));                      // 손이 갈 곳
   d.copy(t).sub(p0);const L=Math.min(d.length(),(l1+l2)*.98);d.normalize();t.copy(p0).addScaledVector(d,L);
   const A=(l1*l1+L*L-l2*l2)/(2*L),H=Math.sqrt(Math.max(0,l1*l1-A*A));local(e,...CARRY.elbow);e.addScaledVector(d,-e.dot(d)).normalize();
   e.multiplyScalar(H).addScaledVector(d,A);turn(arm,q.setFromUnitVectors(p1.sub(p0).normalize(),e.normalize()),k);
   fore.getWorldPosition(p1);hand.getWorldPosition(p2);turn(fore,q.setFromUnitVectors(p2.sub(p1).normalize(),t.sub(p1).normalize()),k);
   // 자루는 어깨 너머 뒤로, 머리의 때리는 면은 앞뒤로
   local(y,...(G.mode=='title'?CARRY.show:CARRY.dir)).normalize();local(x,0,0,1);x.addScaledVector(y,-x.dot(y)).normalize();z.crossVectors(x,y);wq.setFromRotationMatrix(m.makeBasis(x,y,z));
   hand.getWorldQuaternion(hq);w.getWorldQuaternion(rel);q.copy(wq).multiply(rel.invert());turn(hand,q,k)}
  // 땅에 닿으면 자루를 눕혀 머리가 땅 위에 놓이게 한다
  w.updateWorldMatrix(true,false);m.copy(w.matrixWorld);hand.getWorldPosition(h);q.identity();
  if(low(q)<FLOOR){d.set(0,1,0).transformDirection(m);e.set(d.x,0,d.z);e.add(local(x,-.12,0,.3));e.normalize();e.y=1.7;e.normalize();wq.setFromUnitVectors(d,e);let lo=0,hi=1;for(let i=0;i<9;i++){const s=(lo+hi)/2;q.identity().slerp(wq,s);low(q)<FLOOR?lo=s:hi=s}q.identity().slerp(wq,hi);turn(hand,q)}
  for(const f of fx)f.end()}}
export const CARRY={hand:[-.16,-.2,.26],elbow:[-.6,-1,.1],dir:[-.26,.8,-.55],show:[-.12,.42,-.9]};
