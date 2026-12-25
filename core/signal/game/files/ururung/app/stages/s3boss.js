// 보스 쇠먹이: 숨을 들이마실 때 불똥이를 먹이면 갑옷이 터진다. 못 먹이면 불을 뿜는다
import * as THREE from 'three';
import {G,X,V,rnd,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {MOVES} from '../moves.js';import {BC,BR} from '../level.js';
import {shake,boom,hurt,say} from '../combat.js';import {Guard,late,lateRun,keep,off,rockFall} from '../boss.js';import {Mob} from '../mobs.js';import {blastSoon,lineSoon} from '../brains.js';import {flame} from './s3fire.js';import {flame as spew} from '../hazards.js';
const B=MOVES.boss,CR=[{k:'L',n:'왼 어깨 갑옷',ang:1.25,add:'lines'},{k:'R',n:'오른 어깨 갑옷',ang:-1.25,add:'charge'},{k:'H',n:'이마 뿔',ang:0,add:'rain'}];
// 자리 o 에서 yaw 쪽으로 방 벽까지 몇 미터
const wall=(o,yaw,m=1)=>{const f=fwd(yaw),x=o.x-BC.x,z=o.z-BC.z,b=x*f.x+z*f.z,R=BR-m;return Math.max(1,-b+Math.sqrt(Math.max(0,b*b-x*x-z*z+R*R)))};
const lump=()=>{const m=new THREE.Mesh(new THREE.DodecahedronGeometry(.6,0),new THREE.MeshLambertMaterial({color:0x5a3038,emissive:0xff4a10,emissiveIntensity:.55,flatShading:true}));return m};
export class Boss extends Guard{
 constructor(){const g=X.M.bulga;if(!g.fit){fit(g.scene,5);g.fit=1}super({model:g.scene,clips:g.animations,h:5,r:1.8,parts:CR,hp:1033,pats:['sweep','spit','gulp'],hard:'wheel',easy:'lines'});for(const m of this.mats)m.userData.u.rim.value.setRGB(1.25,.6,.3); // 어두운 다리가 바닥에 묻히지 않게 주황 테두리
  this.go=4.6;this.play('roar',B.roar)}
 pts(){const f=fwd(this.yaw),s=V(f.z,0,-f.x);for(const c of this.cr){if(!c.on)continue;const p=c.m.position;this.bone(B.bones[c.k],p);const o=B.off[c.k];p.addScaledVector(s,o[0]).addScaledVector(f,o[2]);p.y+=o[1];this.gem(c,c.k=='L'?-.6:c.k=='R'?.6:0)}}
 faint(){this.gulp=0;this.play('slam',B.down,{fade:.08})}
 calmDown(){super.calmDown();this.gulp=0}
 joy(){this.cycle('joy',.9,.3);later(1.7,()=>this.cycle('idle',.7,.35))}
 egg(c){const m=new Mob(c.x,c.z,'ember',.95);m.vy=5;m.y=.1;m.t=rnd(1.2,1.8);X.foes.push(m);return m}
 // 불똥이가 입으로 들어왔다
 eat(){this.gulp=0;for(const e of this.w||[])e.kill=1;this.w=null;const p=V(this.pos.x,2.4,this.pos.z);X.fx.ball(p,4,'#ffb04a',.4);X.fx.rocks(this.pos,26,'#8f97a8',10,.3);X.fx.burst(p,40,['#ffd84d','#ff6a2a','#fff'],{sp:13,size:.5});this.stun('꺼억! 갑옷이 펑!',3.2)}
 broken(c,left){this.nn=2;this.pat=left==2?['sweep',c.add,'gulp','spit']:[c.add,'gulp',this.add1,'sweep','gulp'];this.add1=c.add;this.fresh=c.add;this.i=0;this.call(left==2?[['ember',4,.85]]:[['mole',2,.95],['ember',3,.85]]);if(c.add!=this.easyK)say({lines:'불줄기가 사방으로 뻗어요! 사이로 피해요',charge:'화가 났어요! 이제 달려듭니다',rain:'불덩이가 떨어져요! 빈 곳으로 뛰어요'}[c.add],2.8)}
 breath(a){this.tyaw=a;this.t=2.1;this.play('roar',B.roar);this.w=X.fx.warn('fan',this.pos.clone(),a,7.5,0,1.05);late(1.05,()=>{const p=this.pos;S.roar();S.fire(2);shake(.5);for(let i=0;i<9;i++)flame(p.clone().add(fwd(a+rnd(-.9,.9),rnd(2.4,7))),1.3);if(p.distanceTo(X.me.pos)<7.6&&Math.abs(angd(dirTo(p,X.me.pos),a))<1.05)hurt(p)})}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos;
  if(k=='sweep'){this.tyaw=a;this.t=2.3;this.play('sweep',B.sweep);this.w=fx.warn('fan',p.clone(),a,5.5,0,1.3);late(1.3,()=>{fx.slash(p,a,{r:5.8,color:'#ff9a4a',ang:2.4,y:.8,life:.28});S.heavy(.8);shake(.5);fx.dust(p,14,2.6);if(p.distanceTo(me.pos)<5.6&&Math.abs(angd(dirTo(p,me.pos),a))<1.08)hurt(p)})}
  if(k=='spit'){this.tyaw=a;this.t=2;this.play('roar',B.roar);S.roar();for(let i=0;i<3;i++){const q=dirTo(me.pos,p)+(i-1)*1.1,c=me.pos.clone().add(fwd(q,i==1?3.4:2.6));keep(c,1.5);late(.2+i*.204,()=>blastSoon(c,1.6,1.1,{k:.4,on:()=>{flame(c);if(this.on)this.egg(c)}}))}}
  if(k=='gulp'){this.t=9;this.gulp=1;this.tyaw=a;this.play('roar',[[1.6,3.4,3.2]]);S.wind(2);S.warn();say('숨을 들이마셔요! 불똥이를 쳐요',2.4);const n=3-X.foes.filter(f=>f.on&&f.kind=='ember').length;for(let i=0;i<n;i++){const c=me.pos.clone().add(fwd(dirTo(me.pos,p)+(i-(n-1)/2)*.9,2.2));keep(c,1.5);this.egg(c)}
   let t=0;lateRun(9,dt=>{t+=dt;if(!this.gulp)return true;const q=dirTo(p,me.pos);this.tyaw=q;if(me.st!='skill'&&me.st!='ult'&&p.distanceTo(me.pos)>3.4)me.pos.addScaledVector(fwd(q+Math.PI),dt*1.5);for(let i=0;i<2;i++){const w=q+rnd(-.8,.8),r=rnd(3,8),c=p.clone().add(fwd(w,r));X.fx.p(c.x,rnd(.4,2.6),c.z,-Math.sin(w)*9,.6,-Math.cos(w)*9,.4,.45,'#ffe0b0',0)}if(t<3.2)return false;this.gulp=0;this.breath(dirTo(p,me.pos));return true})}
  if(k=='lines'){this.t=3.3;this.play('stomp',B.stomp);for(let v=0;v<2;v++)late(v*.816,()=>{const o=dirTo(p,me.pos)+(v?.63:0);for(let i=0;i<5;i++)lineSoon(p.clone().add(fwd(o+i*1.2566,1.6)),o+i*1.2566,11,1.7,1.2,{n:4,draw:c=>flame(c,1.2)})})}
  // 상: 불 바람개비. 앞뒤 두 줄기 불이 한 칸씩 돌아간다. 불이 도는 쪽으로 함께 돌면 된다
  if(k=='wheel'){if(this.i)this.i--;this.t=5.6;const s=Math.random()<.5?-1:1,w0=a+Math.PI/2+.25*s,n=8;this.play('stomp',B.stomp);S.roar();if(!this.told3){this.told3=1;say('불이 돌아가요! 같이 돌아요',2)};this.tyaw=w0;for(let i=0;i<n;i++)late(.05+i*.51,()=>{const w=w0+i*.32*s;for(const q of[w,w+Math.PI]){const o=p.clone().add(fwd(q,1.7));spew(o,q,{len:Math.min(7,wall(o,q,.4)),w:1.7,T:1.05,life:.46,foes:8,y:1})}late(.95,()=>{this.tyaw=w;this.punch(-2);if(i==0)this.play('roar',B.roar);if(i==4)this.play('roar',B.roar);fx.ring(p,3,'#ffb04a',.3)})})}
  if(k=='charge'){this.tyaw=a;this.t=2.6;this.play('charge',B.charge);this.w=fx.warn('line',p.clone(),a,3.3,16,1.1);let on=0,h=0;late(1.1,()=>{on=1;S.roar()});this.fn=dt=>{if(!on||this.t<=.5)return;p.addScaledVector(fwd(a),dt*20);if(Math.random()<.5)flame(p.clone().add(fwd(a,-1.5)),.8);if(!h&&p.distanceTo(me.pos)<2.5){h=1;hurt(p)}for(const f of X.foes)if(f!==this&&f.on&&f.pos.distanceTo(p)<2.4)f.take(12,dirTo(p,f.pos),7,7);if(off(p)>BR-1.8){on=0;boom(p.clone(),2.4,1);this.t=1.3}}}
  if(k=='rain'){this.t=2.7;this.play('roar',B.roar);S.roar();for(let i=0;i<8;i++){const c=i?V(me.pos.x+rnd(-5,5),0,me.pos.z+rnd(-5,5)):me.pos.clone();if(off(c)<BR-1)late(.2+i*.153,()=>rockFall(c,1.5,1.1,lump,'#ff8a4a'));if(i==3||i==6)late(1.4+i*.153,()=>off(c)<BR-1&&this.on&&this.egg(c))}}
 }}
