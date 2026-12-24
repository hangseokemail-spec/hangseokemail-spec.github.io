// 길동무: 친구가 된 졸개가 따라온다. 항아리를 깨 주고 하트와 별을 물어 온다. 때리지는 않아서 점수는 그대로다
import * as THREE from 'three';
import {G,X,V,rnd,dirTo,fit,later} from './state.js';import {S} from './sound.js';import {skin} from './actor.js';import {ST,cx} from './level.js';import {KIND,jarHit} from './mobs.js';import {num} from './combat.js';import {T} from './fx.js';import {STAGES} from './stages/index.js';
const blob=()=>{const m=new THREE.Mesh(new THREE.CircleGeometry(.5,16).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({map:T.dot,color:0x120a1a,transparent:true,opacity:.5,depthWrite:false}));m.position.y=.04;return m};
const list=()=>STAGES.find(s=>s.no==ST.no)?.pals||ST.kinds.slice(0,4).map(k=>[k,'친구']);
class Pal{constructor(kind,name,p){const K=KIND[kind],src=X.M[K.m]?.scene||(K.src||=K.mk());if(!src.userData.fit){fit(src,1);src.userData.fit=1}this.g=new THREE.Group;this.b=new THREE.Group;const m=src.clone(true);this.b.add(m);this.g.add(this.b,blob());m.traverse(o=>{if(o.isMesh){o.material=skin(o.material);if(K.tint)o.material.color.set(K.tint)}});this.g.scale.setScalar(.62);this.pos=this.g.position;this.pos.copy(p);this.name=name;this.fly=K.fly?.9:0;this.y=0;this.vy=0;this.sq=this.sqv=0;this.t=rnd(0,.4);this.ph=rnd(0,6);X.scene.add(this.g)}
 to(p,sp,dt){const d=Math.hypot(p.x-this.pos.x,p.z-this.pos.z);if(this.y<=0){this.t-=dt;if(this.t<=0){this.vy=d>.5?4.2:rnd(2.4,3.6);this.sqv=5;this.t=d>.5?.02:rnd(.4,1.3);this.mv=d>.3}}if(d>.3){this.yaw=dirTo(this.pos,p);if(this.y>0||this.fly){const k=Math.min(1,dt*sp/d);this.pos.x+=(p.x-this.pos.x)*k;this.pos.z+=(p.z-this.pos.z)*k}}return d}
 upd(dt){if(this.y>0||this.vy>0){this.vy-=19*dt;this.y+=this.vy*dt;if(this.y<=0){this.y=0;this.vy=0;this.sqv-=5}}this.sqv+=(-this.sq*300-this.sqv*13)*dt;this.sq=Math.max(-.4,Math.min(.4,this.sq+this.sqv*dt));this.b.scale.set(1-this.sq*.5,1+this.sq,1-this.sq*.5);this.b.position.y=this.y+(this.fly?this.fly+Math.sin(G.t*6+this.ph)*.15:0);let d=(this.yaw||0)-this.g.rotation.y;d=Math.atan2(Math.sin(d),Math.cos(d));this.g.rotation.y+=d*Math.min(1,dt*9)}
 gone(){X.scene.remove(this.g);this.g.traverse(o=>o.isMesh&&o.material.dispose())}}
let P=[];export function palsClear(){for(const p of P)p.gone();P=[]}
export const pals=()=>P;
// 첫 화면 마당: 이 스테이지를 깬 적이 있으면 친구 넷이 나와 논다
export function yard(on){palsClear();if(on)list().forEach(([k,n],i)=>{const p=new Pal(k,n,V([.72,.3,1.35,-.35][i],0,[-.9,-3,-4.6,-5.4][i]));p.yaw=0;P.push(p)})}
export function palIn(i,say=true){if(P.length>=(G.maxPal||1))P.shift().gone();const l=list()[i%4],m=X.me;if(!l)return;const p=new Pal(l[0],l[1],V(m.pos.x+rnd(-1,1),0,m.pos.z+1.6));p.vy=7;p.y=.1;P.push(p);X.fx.star(V(p.pos.x,1,p.pos.z),2.4,'#ffd84d',.2);if(say){S.jar();num(V(p.pos.x,2,p.pos.z),p.name+' 친구!','#ffd84d',1.3)}}
export function palsUpd(dt){const m=X.me;P.forEach((p,i)=>{if(!m){p.t-=0;p.to(p.pos,0,dt);p.yaw=Math.sin(G.t*.5+p.ph)*.5}
  else{const fight=G.phase=='fight'||G.phase=='boss',a=m.yaw+Math.PI+(i%2?1.25:-1.25)*(1-(i>>1)*.2),r=1.7+(i>>1)*.8+(fight?1.2:0);let q=V(m.pos.x+Math.sin(a)*r,0,m.pos.z+Math.cos(a)*r),sp=7.5;
   if(!p.job||p.job.dead){p.job=null;const near=(l,g)=>l.filter(o=>Math.hypot(g(o).x-m.pos.x,g(o).z-m.pos.z)<6.5&&!P.some(z=>z!==p&&z.job===o))[0];p.job=(!fight&&near(X.jars,j=>j.p))||near(X.drops,d=>d.m.position)||null}
   if(p.job){const o=p.job,jar=!!o.g;if(!(jar?X.jars:X.drops).includes(o))p.job=null;else{const t=jar?o.p:o.m.position;q=V(t.x,0,t.z);if(Math.hypot(t.x-p.pos.x,t.z-p.pos.z)<.75){if(jar){p.vy=6;p.y=.1;jarHit(o.p,.3)}else{t.x+=(m.pos.x-t.x)*Math.min(1,dt*7);t.z+=(m.pos.z-t.z)*Math.min(1,dt*7);q=V(m.pos.x,0,m.pos.z)}}}}
   if(Math.hypot(p.pos.x-m.pos.x,p.pos.z-m.pos.z)>9)p.pos.set(m.pos.x+Math.sin(a)*3,0,m.pos.z+Math.cos(a)*3);
   if(p.to(q,sp,dt)<.4&&!p.job)p.yaw=m.yaw}
  p.upd(dt)})}
