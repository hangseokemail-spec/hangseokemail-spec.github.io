import * as T from 'three';import {load} from './joy.js';
import {Actor,Painter} from '/home/user/hangseokemail-spec.github.io/workroom/motion/actor.js';
import {Doer,ACT,mindOf,feel} from '/home/user/hangseokemail-spec.github.io/workroom/motion/mind.js';
import B0 from '/home/user/hangseokemail-spec.github.io/workroom/motion/body/claude_a.json';
const J={hips:[0,.196,0],chest:[0,.226,0],head:[0,.541,-.01],ua:[.165,.496,-.01],fa:[.2325,.456,-.01],ha:[.30,.416,-.01],th:[.12,.166,0],ft:[.12,.035,0],t0:[.08,.255,-.13],t1:[.14,.127,-.26],t2:[.26,.06,-.32],ear:[.17,.856,-.03]};
const V=(...a)=>new T.Vector3(...a);
async function make(){const M=mindOf('claude_a'),A=new Actor({...B0,joint:J,hand:[.30,.40,.02]},M),c=await load('cat.glb');
 for(const k in A.body)A.body[k].visible=false;A.quality=()=>{};A.fg.visible=false;
 c.root.position.set(0,0,-.13);A.sq.add(c.root);
 const r0={};for(const S of'LR')r0[S]=c.P0['hand'+S].clone();
 A.fit=()=>{const b=A.bone,m=c.B,H=b.hips;m.hip.position.copy(H.position).add(V(0,0,.13));m.hip.quaternion.copy(H.quaternion);
  m.body.quaternion.copy(b.chest.quaternion);m.head.quaternion.copy(b.head.quaternion);m.earL.quaternion.copy(b.earL.quaternion);m.earR.quaternion.copy(b.earR.quaternion);
  for(const S of'LR'){const d=b['ha'+S].position.clone().sub(b['ua'+S].position),k=d.length()/r0[S].length();m['arm'+S].quaternion.setFromUnitVectors(r0[S].clone().normalize(),d.normalize());m['hand'+S].position.copy(r0[S]).multiplyScalar(k);
   H.updateMatrix();const iq=H.quaternion.clone().invert(),L=m['leg'+S],th=b['th'+S],p=th.position.clone().sub(H.position).applyQuaternion(iq);L.position.copy(p);L.quaternion.copy(iq).multiply(th.quaternion);L.scale.copy(th.scale)}
  m.tail0.quaternion.copy(b.t0.quaternion);m.tail1.quaternion.copy(b.t1.quaternion);m.tail2.quaternion.copy(b.t2.quaternion)};
 return A}
window.go=async()=>{const x=document.getElementById('c').getContext('2d'),P=new Painter(400),L=[['calm',null,1,0],['jump','jump',.45,0],['think','think',1.4,0],['yawn','yawn',1.2,0],['sip','sip',1.4,0],['write','write',1.2,0],['groom','groom',1.2,0],['stretch','stretch',1.2,0],['walk',null,1.2,.7,1],['side',null,1,1.57],['back',null,1,3.14],['wave','wave',.8,0]];
 let i=0;for(const [n,a,t,yaw,w] of L){const A=await make();A.yaw=yaw;A.flat=1;let k=0;const f=a&&ACT[a];for(let s=0;s<t+.6;s+=1/60){if(w){A.vx=40;A.vy=20}Object.assign(A.T,A.rest);if(f&&s>.6)f.f(A,s-.6,A.T);A.step(1/60)}A.blinkT=2;A.fit();x.drawImage(P.draw(A),i%6*340-30,(i/6|0)*400);x.font='20px sans-serif';x.fillText(n+(a&&!f?' 없음':''),i%6*340+120,(i/6|0)*400+390);i++}document.title='ok'}
