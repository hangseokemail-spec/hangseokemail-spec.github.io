// 보스의 바탕. 스테이지의 보스는 Guard 를 이어받아 공격과 움직임만 더한다(쓰는 법 STAGES.md)
import * as THREE from 'three';import {shardGeo} from './fx.js';
import {G,X,DIFF,V,rnd,clamp,dirTo,fwd,angd,later,cutHaz} from './state.js';import {S} from './sound.js';import {Actor} from './actor.js';import {BC,BR,ST,veil} from './level.js';
import {num,stop,shake,flash,boom,hurt,say,slowmo} from './combat.js';import {crystal,Mob} from './mobs.js';import {ui} from './ui.js';
export const HP=980;
// 상대가 낸 예약. 상대만 느려지는 기술을 함께 받고, 수정이 깨지면 함께 거둔다
export const late=(t,f)=>X.haz.push({t,f,foe:1}),lateRun=(t,run,kill)=>X.haz.push({t,run,kill,foe:1});
export const off=p=>Math.hypot(p.x-BC.x,p.z-BC.z);
// 보스방 안으로. 벽에서 m 미터 안쪽. 넘으면 참
export function keep(p,m){const d=off(p);if(d>BR-m){p.x=BC.x+(p.x-BC.x)/d*(BR-m);p.z=BC.z+(p.z-BC.z)/d*(BR-m);return true}}
// 보스의 규칙을 알아맞혔을 때: 글, 소리, 점수
export function saved(t){num(V(X.me.pos.x,2.6,X.me.pos.z),t,'#ffe36b',1.35);S.perfect();X.fx.ring(X.me.pos,2.6,'#ffe36b',.35);G.answers++}
export class Guard extends Actor{
 // {model 3D, clips 동작들, h 키, r 몸 반지름, turn 도는 빠르기, parts 수정 [{n 이름, ang 몸 앞에서 몇 라디안 쪽, at [옆,위,앞] 자리}], hp, size 수정 크기}
 constructor({model,clips=[],h=5.4,r=1.75,turn=2.8,parts=[],hp=HP,size=1.05,pats=[],hard,easy}){hp*=DIFF[G.df].hp*(ST.bal?.boss||1);super(model,Object.fromEntries(clips.map(c=>[c.name,c])),h);this.mats.forEach(veil);this.turn=turn;this.v=V();this.on=true;this.r=r;this.y=0;this.pos.set(BC.x,0,BC.z-3.2);this.pat=pats.slice();this.i=0;this.hardK=G.df==2&&hard;this.easyK=G.df==0&&easy;this.nn=0;this.t=2.3;this.st='intro';this.fresh=null;X.scene.add(this.g);
  this.cr=parts.map(c=>{const m=crystal(size),q=new THREE.Group();q.add(m);m.traverse(o=>o.isMesh&&veil(o.material));X.scene.add(q);return{ang:0,...c,m:q,hp,max:hp,on:true}})}
 // 수정을 몸의 제자리에 붙인다. 뼈를 따라가게 하려면 다시 쓴다
 pts(){const f=fwd(this.yaw),s=V(f.z,0,-f.x);for(const c of this.cr)if(c.on){c.m.position.copy(this.pos).addScaledVector(s,c.at[0]).addScaledVector(f,c.at[2]);c.m.position.y=this.y+c.at[1];this.gem(c)}}
 gem(c,tilt=0){const t=this.aim===c&&this.on,k=c.m.children[0];c.m.rotation.set(0,this.yaw,0);k.scale.set(1,.72,1).multiplyScalar(1.05*(1+(t?Math.sin(G.t*9)*.09:0))*(.65+.35*c.hp/c.max));k.rotation.z=tilt;k.userData.m.emissiveIntensity=(t?1.2:.6)+this.flash}
 // 이겨 냈을 때의 빈틈. 수정이 1.4배로 깨진다
 stun(t,sec=3.4){S.crack();stop(150);shake(.8);num(V(this.pos.x,5,this.pos.z),t,'#ffe36b',1.7);this.st='down';this.t=sec;this.fn=null;this.faint();G.answers++}
 faint(){}                                              // 쓰러지는 몸짓
 calmDown(){cutHaz();for(const e of this.w||[])e.kill=1;this.w=null}
 pick(from){const a=angd(dirTo(this.pos,from),this.yaw);let b=null,d=9;for(const c of this.cr){if(!c.on)continue;const q=Math.abs(angd(a,c.ang));if(q<d){d=q;b=c}}return b}
 hit(dmg,from,big){const c=this.pick(from);if(!c||this.st=='tame')return;c.hp-=dmg*(this.st=='down'?1.4:1);X.fx.burst(c.m.position,big?10:2,'#b48cff',{sp:7,size:.35});ui();if(c.hp<=0)this.brk(c)}
 brk(c){const fx=X.fx;c.on=false;X.scene.remove(c.m);S.crack();S.roar();stop(190);const left=this.cr.filter(q=>q.on).length;slowmo(.35,.6);shake(.9);flash('#d9b8ff');G.ult=Math.min(1,G.ult+.25);fx.ball(c.m.position,3.2,'#b48cff',.5);fx.star(c.m.position,5.5,'#fff',.22);fx.rocks(c.m.position,26,'#8a4dff',9,.2);fx.burst(c.m.position,50,['#b48cff','#fff','#7a35ff'],{sp:14,size:.5,life:.9});fx.ring(this.pos,9,'#bfeaff',.6);
  this.calmDown();G.order.push(c.n);this.fn=null;this.st='down';this.t=2.6;this.faint();if(!left){this.last?.();this.tame();return}this.broken?.(c,left);ui()}
 // 놀란 졸개들이 영웅 둘레로 뛰어든다. list 는 [[누구, 몇, 크기]]
 call(list,wait=1.2){later(wait,()=>{if(G.mode!='fight')return;const L=list.flatMap(([k,n,sz])=>Array(n).fill([k,sz]));L.forEach(([k,sz],i)=>{const a=i/L.length*6.283+.4,p=V(X.me.pos.x+Math.sin(a)*4,0,X.me.pos.z+Math.cos(a)*4);keep(p,1.5);const m=new Mob(p.x,p.z,k,sz,7+i);X.foes.push(m);m.far=1.5})})}
 tame(){this.st='tame';this.on=false;this.t=9;G.mode='tame';document.querySelector('#ui').classList.add('cine');this.calmDown();for(const f of X.foes)if(f!==this&&f.on)f.free();slowmo(.2,1.1);S.heat(0);later(1.5,()=>{S.friend();this.joy?.();for(let i=0;i<5;i++)later(i*.204,()=>{X.fx.pillar(V(this.pos.x+rnd(-3,3),0,this.pos.z+rnd(-3,3)),.9,6,['#ffe36b','#7ff5ea','#ff9bc8'][i%3],.9);X.fx.flower(V(this.pos.x+rnd(-2.6,2.6),rnd(3.5,5.5),this.pos.z+rnd(-1,2)),2.4,['#ffe36b','#ff9bc8','#7ff5ea'][i%3],.9)})});later(4.1,()=>X.onWin?.())}
 // 걷다가 때가 되면 공격한다. go 는 얼마나 가까이 오는지, sp 는 빠르기
 walk(dt,d,a){this.tyaw=a;if(d>(this.go||4.2)){this.cycle('walk',1.1);this.pos.addScaledVector(fwd(this.yaw),dt*(this.sp||2.6))}else this.cycle('idle',1);if(this.t<=0)this.attack(this.next(),d,a)}
 // 상은 둘째 차례부터 세 번에 한 번 새 공격(hard)을 끼워 쓰고(원래 차례는 그대로 다음에 온다), 하는 한 공격(easy)을 건너뛴다
 next(){let k;if(this.hardK&&!this.fresh&&this.nn++%3==1)k=this.hardK;else{k=this.fresh||this.pat[this.i++%this.pat.length];this.fresh=null}for(let n=0;this.easyK&&k==this.easyK&&n<9;n++)k=this.pat[this.i++%this.pat.length];this.st='act';S.warn();return k}
 upd(dt,rdt){const me=X.me,P=me.pos,p=this.pos,d=p.distanceTo(P),a=dirTo(p,P);this.t-=dt;this.aim=this.pick(P);
  if(this.st=='intro'){this.tyaw=0;if(this.t<=0){this.st='walk';this.t=.5}}
  else if(this.st=='down'){if(this.t<=0){this.st='walk';this.t=.5}}
  else if(this.st=='walk')this.walk(dt,d,a);
  else if(this.st=='act'){this.fn?.(dt);if(this.t<=0){this.st='walk';this.t=Math.max(.2,rnd(.45,.85)+2.2*(1/(ST.bal?.pace||1)-1));this.fn=null}}
  if(this.st!='tame'&&!this.ghost){const m=this.r+.45;if(d<m)P.addScaledVector(V(Math.sin(a),0,Math.cos(a)),m-d)}
  if(!this.free)keep(p,1.5);this.update(dt,rdt);this.pose?.(dt,rdt);this.pts()}
 gone(){for(const c of this.cr)X.scene.remove(c.m);X.scene.remove(this.g)}
}
// 천장에서 떨어지는 바위: 굴 길과 보스가 함께 쓴다
const rkG=shardGeo(.7,1),rkM=new THREE.MeshLambertMaterial({color:0xa5958a,flatShading:true});
export function rockFall(c,r=1.5,T=1,look,col=look?'#bfe6ff':'#a5958a'){const w=X.fx.warn('circle',c,0,r,0,T);const m=look?look():new THREE.Mesh(rkG,rkM);m.castShadow=true;m.visible=false;m.userData.see=.28;X.scene.add(look?m:X.fx.stones.track(m));m.position.y=-50;let t=0;lateRun(9,dt=>{t+=dt;const u=clamp((t-T+.34)/.34,0,1);if(look)m.visible=u>0;m.position.set(c.x,u>0?9*(1-u*u)+.5:-50,c.z);m.rotation.set(t*5,t*3,0);if(t<T)return false;X.scene.remove(m);boom(c,r,.4);X.fx.rocks(c,8,col,6,.24);if(X.me.pos.distanceTo(c)<r+.1)hurt(c);for(const f of X.foes)if(f.on&&f!==X.boss&&f.pos.distanceTo(c)<r+f.r)f.take(10,dirTo(c,f.pos),4,7);return true},()=>{X.scene.remove(m);for(const e of w||[])e.kill=1})}
