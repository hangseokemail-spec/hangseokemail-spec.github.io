// 보스 우르소리: 보랏빛 수정 셋을 아무 차례로나 깬다. 먼저 깬 수정이 바닥에 남기는 흔적이 다음 공격의 답이 된다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {MOVES} from '../moves.js';import {BC,BR} from '../level.js';
import {shake,boom,hurt,say} from '../combat.js';import {Guard,late,lateRun,keep,off,saved,rockFall} from '../boss.js';import {roll} from '../hazards.js';import {merge} from './s2ice.js';
export const RULE={'charge>ring':'돌진이 판 고랑에 들어가면 땅울림이 머리 위로 지나가요','charge>sweep':'돌진이 판 고랑에 들어가면 휘두르기가 머리 위로 지나가요','ring>charge':'솟은 돌기둥 뒤에 서서 들이받게 하면 우르소리가 어질어질해져요','ring>sweep':'솟은 돌기둥 뒤에 숨으면 휘두르기를 막아 줘요','sweep>ring':'바람 자리에 올라타면 몸이 떠서 땅울림을 넘어요','sweep>charge':'바람 자리로 꾀어내면 달려들던 우르소리가 미끄러져요'};
const SPOT={furrow:()=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(2.3,1).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0x2a2036,transparent:true,opacity:.75,depthWrite:false}));m.renderOrder=1;return m},
 pillar:()=>{const m=new THREE.Mesh(new THREE.CylinderGeometry(.55,.85,2.6,6),new THREE.MeshLambertMaterial({color:0xb9b0a4,flatShading:true}));m.castShadow=true;return m},
 gust:()=>new THREE.Mesh(new THREE.TorusGeometry(1.35,.07,6,40).rotateX(Math.PI/2),new THREE.MeshBasicMaterial({color:0xe9fff8,transparent:true,opacity:.9}))};
export function leave(k,p,yaw=0,len=1){const o={k,p:p.clone(),yaw,len,r:k=='pillar'?.85:1.5,m:SPOT[k](),t:0};if(k!='furrow')keep(o.p,1.5);X.scene.add(o.m);X.land.push(o);while(X.land.length>4)drop(X.land[0]);if(k=='pillar'){X.fx.rocks(o.p,8,'#a59b90',5,.2);X.fx.dust(o.p,10,.8)}return o}
export function drop(o){X.scene.remove(o.m);const i=X.land.indexOf(o);if(i>=0)X.land.splice(i,1)}
const inLand=(k,p)=>X.land.find(o=>{if(o.k!=k)return false;if(k!='furrow')return Math.hypot(o.p.x-p.x,o.p.z-p.z)<o.r;const dx=p.x-o.p.x,dz=p.z-o.p.z,al=dx*Math.sin(o.yaw)+dz*Math.cos(o.yaw),ac=dx*Math.cos(o.yaw)-dz*Math.sin(o.yaw);return al>-.4&&al<o.len+.4&&Math.abs(ac)<1.25});
const behind=(o,from,p)=>from.distanceTo(p)>from.distanceTo(o.p)-.2&&Math.abs(angd(dirTo(from,p),dirTo(from,o.p)))<.42;
export function landUpd(dt){const me=X.me,fx=X.fx;for(const o of X.land){o.t+=dt;const u=Math.min(1,o.t*5);if(o.k=='pillar')o.m.position.set(o.p.x,-1.3+2.5*u,o.p.z);else if(o.k=='furrow'){o.m.position.set(o.p.x+Math.sin(o.yaw)*o.len/2,.045,o.p.z+Math.cos(o.yaw)*o.len/2);o.m.rotation.y=o.yaw;o.m.scale.set(1,1,Math.max(.1,o.len))}else{o.m.position.set(o.p.x,.25+Math.sin(o.t*4)*.12,o.p.z);o.m.scale.setScalar(u*(1+Math.sin(o.t*4)*.06));if(Math.random()<.4){const a=rnd(0,6.28);fx.p(o.p.x+Math.cos(a)*1.2,.1,o.p.z+Math.sin(a)*1.2,-Math.sin(a)*2,3,Math.cos(a)*2,.5,.3,'#dffff4')}}
  if(o.k=='pillar'){const d=Math.hypot(me.pos.x-o.p.x,me.pos.z-o.p.z);if(d<1.05&&d>0&&me.st!='skill'&&me.st!='ult'){me.pos.x=o.p.x+(me.pos.x-o.p.x)/d*1.05;me.pos.z=o.p.z+(me.pos.z-o.p.z)/d*1.05}}}
 if(me.st!='skill'&&me.st!='ult'){const ty=inLand('gust',me.pos)?1.25:inLand('furrow',me.pos)?-.22:0;me.y+=(ty-me.y)*Math.min(1,dt*11)}}
// 자리 o 에서 yaw 쪽으로 방 벽까지 몇 미터
const wall=(o,yaw,m=1)=>{const f=fwd(yaw),x=o.x-BC.x,z=o.z-BC.z,b=x*f.x+z*f.z,R=BR-m;return Math.max(1,-b+Math.sqrt(Math.max(0,b*b-x*x-z*z+R*R)))};
// 큰 밤송이. 반지름 1
const burG=new THREE.IcosahedronGeometry(.74,2),burM=new THREE.MeshLambertMaterial({color:0x8a5a2c}),thG=merge([...Array(64)].map((_,i)=>{const y=1-(i+.5)/32,r=Math.sqrt(1-y*y),a=i*2.4,d=new THREE.Vector3(Math.cos(a)*r,y,Math.sin(a)*r);return new THREE.ConeGeometry(.11,.5,5).translate(0,.84,0).applyQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),d))})),thM=new THREE.MeshLambertMaterial({color:0xa9b84a,flatShading:true}),bigBur=()=>{const g=new THREE.Group();g.add(new THREE.Mesh(burG,burM),new THREE.Mesh(thG,thM));return g},WARM=bigBur();WARM.visible=false;
const CR=[{k:'L',n:'왼 어깨',ang:1.25,add:'charge'},{k:'R',n:'오른 어깨',ang:-1.25,add:'ring'},{k:'H',n:'이마',ang:0,add:'sweep'}];
const B=MOVES.boss;
export class Boss extends Guard{
 constructor(){const g=X.M.boss;if(!g.fit){fit(g.scene,5.4);g.fit=1}super({model:g.scene,clips:g.animations,h:5.4,parts:CR,hp:840,pats:['slam','rocks'],hard:'burs',easy:'rocks'});this.ez=this.easyK;this.easyK=0;this.g.add(WARM);for(const b of['LeftHand','RightHand'])this.bones[b].scale.setScalar(1.6);this.bones.Head.scale.setScalar(1.15);this.play('roar',B.roar)}
 pts(){const f=fwd(this.yaw),s=V(f.z,0,-f.x);for(const c of this.cr){if(!c.on)continue;const p=c.m.position;this.bone(B.bones[c.k],p);const o=B.off[c.k];p.addScaledVector(s,o[0]).addScaledVector(f,o[2]);p.y+=o[1];this.gem(c,c.k=='L'?-.6:c.k=='R'?.6:0)}}
 faint(){this.play('slam',B.down,{fade:.08})}
 last(){for(const o of[...X.land])drop(o)}
 joy(){this.cycle('joy',.9,.3);later(1.7,()=>this.cycle('idle',.7,.35))}
 floor(dt){landUpd(dt)}
 gone(){this.last();super.gone()}
 // 수정이 하나 깨질 때마다 공격이 하나 늘고, 놀란 도톨이들이 뛰어든다
 // 하에서는 수정이 깨진 뒤부터 바위 비를 뺀다. 새로 얻는 셋은 서로의 답이라 하나도 뺄 수 없다
 broken(c,left){this.nn=2;this.easyK=this.ez;if(!this.first)this.first=c.add;else{this.second=c.add;G.rule=this.first+'>'+this.second;G.rules.add(G.rule)}this.pat.push(c.add);this.fresh=c.add;this.i=0;this.call(left==2?[['mob',4,.72]]:[['burr',2,1],['mob',3,.72]]);
  say({charge:'수정의 힘이 다리로! 이제 달려듭니다',ring:'수정의 힘이 발로! 땅울림이 퍼집니다',sweep:'수정의 힘이 팔로! 크게 휘두릅니다'}[c.add],2.6);if(this.second)later(2.7,()=>G.mode=='fight'&&say(RULE[G.rule],4.2))}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos;
  if(k=='slam'){const c=p.clone().add(fwd(a,Math.min(d,4.6)));this.tyaw=a;this.t=2;this.play('slam',B.slam);this.w=fx.warn('circle',c,0,2.9,0,1.05);late(1.05,()=>{boom(c,2.9,1);if(me.pos.distanceTo(c)<3)hurt(c)})}
  if(k=='rocks'){this.t=2.4;this.play('roar',B.roar);S.roar();for(let i=0;i<6;i++){const c=i?V(me.pos.x+rnd(-4.5,4.5),0,me.pos.z+rnd(-4.5,4.5)):me.pos.clone();c.y=0;late(.3+i*.153,()=>rockFall(c,1.5))}}
  if(k=='charge'){this.tyaw=a;this.t=2.3;this.play('charge',B.charge);this.w=fx.warn('line',p.clone(),a,3.2,16,1);let on=0,h=0;late(1,()=>{if(this.st!='act')return;on=1;S.roar();if(this.first=='charge')this.fur=leave('furrow',p,a,.5)});this.fn=dt=>{if(!on||this.t<=.5)return;p.addScaledVector(fwd(a),dt*20);if(Math.random()<.6)fx.dust(p,4,1.3);const br=X.land.find(o=>o.k!='furrow'&&o.t>.3&&p.distanceTo(o.p)<o.r+1.5);if(br){on=0;if(br.k=='pillar'){boom(br.p,2.6,1);fx.rocks(br.p,22,'#b9b0a4',9,.3)}drop(br);this.stun(br.k=='pillar'?'쿵! 어질어질':'미끌! 어질어질');return}if(this.first=='charge'&&this.fur)this.fur.len=p.distanceTo(this.fur.p);if(!h&&p.distanceTo(me.pos)<2.5){h=1;hurt(p)}if(off(p)>BR-1.8){on=0;boom(p.clone(),2.4,1);this.t=1}}}
  if(k=='ring'){this.t=2.8;this.play('stomp',B.stomp);for(let i=0;i<2;i++)late(1+i*.612,()=>{const c=p.clone();boom(c,1.8,.7);if(this.first=='ring'&&i==0)for(const q of[a+.75,a-.75])leave('pillar',p.clone().add(fwd(q,4.8)));let r=1.5,h=0;const e=fx.mesh('rg2',()=>new THREE.TorusGeometry(1,.022,6,64).rotateX(Math.PI/2),null,'#ff8a3a',9,m=>{m.position.set(c.x,.18,c.z);m.scale.setScalar(r);m.material.opacity=1-(r/15)**2});e.sim=true;lateRun(9,dt=>{r+=dt*8.5;fx.p(c.x+Math.cos(r*9)*r,.3,c.z+Math.sin(r*9)*r,0,2,0,.3,.6,'#ffb45a');if(!h&&Math.abs(me.pos.distanceTo(c)-r)<.5){h=1;if(inLand('furrow',me.pos))saved('고랑에 쏙!');else if(inLand('gust',me.pos))saved('붕 떴어!');else if(me.y<1)hurt(c)}if(r>14){e.kill=1;return true}},()=>{e.kill=1})})}
  if(k=='sweep'){this.tyaw=a;this.t=2.2;this.play('sweep',B.sweep);this.w=fx.warn('fan',p.clone(),a,6.4,0,1.05);late(1.05,()=>{fx.slash(p,a,{r:6.6,color:'#ffb45a',ang:2.4,y:.8,life:.28});S.heavy(.8);shake(.5);fx.dust(p,16,3);if(p.distanceTo(me.pos)<6.5&&Math.abs(angd(dirTo(p,me.pos),a))<1.1){const w=X.land.find(o=>o.k=='pillar'&&behind(o,p,me.pos));if(w){saved('돌기둥이 막았어!');fx.rocks(w.p,16,'#b9b0a4',8,.25);drop(w)}else if(inLand('furrow',me.pos))saved('고랑에 쏙!');else hurt(p)}if(this.first=='sweep')leave('gust',p.clone().add(fwd(a+.5,4.6)))})}
  // 상의 새 공격이 가로챈 차례는 this.i-- 로 돌려준다. 늘 같은 공격만 빠지지 않게
  // 상: 땅을 쳐서 큰 밤송이를 굴린다. 셋, 그다음 둘이 그 사이로. 치면 되굴러간다
  if(k=='burs'){if(this.i)this.i--;this.t=4.5;for(let v=0;v<2;v++)late(v*1.85,()=>{const q=v?dirTo(p,me.pos):a;this.tyaw=q;this.play('slam',B.slam);S.rock(v);for(const i of v?[-.5,.5]:[-1,0,1]){const w=q+i*.8,o=p.clone().add(fwd(w,2.3));roll(o,w,{len:wall(o,w,.2),w:1.9,sp:10,T:1.1,look:bigBur,col:'#a9b84a',foes:14})}late(1.1,()=>{boom(p.clone().add(fwd(q,1.9)),1.9,.5);fx.rocks(p,8,'#8a5a2c',7,.2)})});if(!this.told){this.told=1;late(.6,()=>say('밤송이를 쳐서 되굴려요!',2))}}
 }}
