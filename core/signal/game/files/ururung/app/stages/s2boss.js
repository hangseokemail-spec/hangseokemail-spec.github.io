// 보스 하얀깃: 날아올라 내리꽂는다. 내리꽂은 자리에 남은 얼음덩이를 쳐서 보내면 어질어질
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {BC,BR} from '../level.js';import {shake,boom,hurt,say,num} from '../combat.js';
import {Guard,late,lateRun,keep,off,rockFall} from '../boss.js';import {shoot} from '../mobs.js';import {blastSoon} from '../brains.js';import {chunk,blade,icicle} from './s2ice.js';
const PARTS=[{n:'왼 날개',ang:1.25,at:[1.2,3.5,-.15],lean:-.5,add:'gust'},{n:'오른 날개',ang:-1.25,at:[-1.2,3.5,-.15],lean:.5,add:'hail'},{n:'얼음 왕관',ang:0,at:[0,3.9,.3],lean:0,add:'twin'}];
export class Boss extends Guard{
 constructor(){const g=X.M.owl.scene;if(!g.userData.fit){fit(g,4.6);g.userData.fit=1}super({model:g,h:4.6,r:1.6,turn:3.2,parts:PARTS,hp:820,size:1,pats:['blades','dive','blades','dive']});this.go=5;this.sp=2.8;this.fl=0;this.alt=.35;this.w1=.5;
  // 뼈 없이 날개를 접고 편다: 몸통에서 먼 점일수록 크게 돈다
  this.un={a:{value:0},b:{value:0}};for(const m of this.mats){const f=m.onBeforeCompile;m.onBeforeCompile=s=>{f(s);s.uniforms.wa=this.un.a;s.uniforms.wb=this.un.b;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nuniform float wa,wb;').replace('#include <begin_vertex>','vec3 transformed=vec3(position);float ww=max(0.,abs(position.x)-WX);float sg=sign(position.x);transformed.y+=sin(wa)*ww;transformed.x-=sg*(1.-cos(wa))*ww;transformed.z-=wb*ww;'.replaceAll('WX',this.wx().toFixed(4)))};m.customProgramCacheKey=()=>'owl'}}
 wx(){let w=1;X.M.owl.scene.traverse(o=>{if(o.isMesh){o.geometry.computeBoundingBox();w=o.geometry.boundingBox.max.x}});return w*.34}
 // 수정은 어깨와 이마에 박혀 있다. 몸이 기울면 함께 기울고, 날개 뿌리는 날갯짓을 조금 따라간다
 pts(){const b=this.body,a=this.un.a.value;b.updateWorldMatrix(true,false);for(const c of this.cr)if(c.on){this.gem(c,c.lean+Math.sign(c.at[0])*a*.35);const p=c.m.position.set(...c.at);p.y+=c.at[0]?Math.sin(a)*.2:0;b.localToWorld(p);c.m.quaternion.setFromRotationMatrix(b.matrixWorld)}}
 faint(){this.alt=0;this.ghost=0}
 // 날갯짓, 떠 있는 높이, 기울기
 pose(dt){const st=this.st,down=st=='down',air=this.alt>1;this.y+=(this.alt+(down?0:Math.sin(G.t*2.6)*.16)-this.y)*Math.min(1,dt*(down?7:this.fall?16:5));const q=down?0:st=='tame'?1:air?1.25:.55;this.fl+=dt*(down?1:st=='tame'?15:air?17:7);
  const a=down?-.75+Math.sin(G.t*3)*.05:this.fold!=null?this.fold:Math.sin(this.fl)*q;this.un.a.value+=(a-this.un.a.value)*Math.min(1,dt*18);this.un.b.value+=((this.sweep||0)-this.un.b.value)*Math.min(1,dt*12);
  const tx=down?.28:(this.tilt||0);this.body.rotation.x+=(tx-this.body.rotation.x)*Math.min(1,dt*9);this.body.rotation.z=down?Math.sin(G.t*2.4)*.07:0;if(air&&Math.random()<.35)X.fx.p(this.pos.x+rnd(-2,2),this.y+2,this.pos.z+rnd(-1,1),0,-1,0,.9,.35,'#f4f8ff',1)}
 joy(){this.alt=.9;this.fold=null;this.sweep=this.tilt=0}
 calmDown(){super.calmDown();this.ghost=0;this.alt=.35;this.fold=null;this.sweep=this.tilt=this.fall=0}
 broken(c,left){this.pat=left==2?['dive','blades',c.add,'dive']:['dive',c.add,'blades',this.add1,'dive'];this.add1=c.add;this.fresh=c.add;this.i=0;this.call(left==2?[['rabbit',4,.82]]:[['penguin',3,1],['rabbit',2,.82]]);say({gust:'날개바람이 세졌어요! 부채꼴 밖으로 나가요',hail:'고드름 비가 내려요! 빈 곳으로 뛰어요',twin:'이제 두 번 잇따라 내리꽂아요!'}[c.add],2.8)}
 swoop(T,then){const me=X.me,p=this.pos,a=dirTo(p,me.pos),len=Math.min(12,p.distanceTo(me.pos)+3.5),from=p.clone(),to=p.clone().add(fwd(a,len));keep(to,1.9);const L=from.distanceTo(to);this.tyaw=a;this.ghost=1;this.alt=3.2;this.tilt=-.3;this.w=X.fx.warn('line',from,a,3,L+.6,T);S.wind(1);
  late(T-.28,()=>{this.tilt=.55;this.fold=-.35;this.sweep=.8;this.fall=1;this.alt=.15});
  late(T,()=>{S.whoosh();S.roar();let t=0,h=0;lateRun(9,dt=>{t+=dt;const u=clamp(t/.36,0,1);p.lerpVectors(from,to,u*u*(3-2*u));X.fx.dust(p,3,1.2);X.fx.p(p.x+rnd(-1,1),rnd(.3,2),p.z+rnd(-1,1),0,1,0,.5,.6,'#e6f6ff');if(!h&&Math.hypot(me.pos.x-p.x,me.pos.z-p.z)<1.95){h=1;hurt(p)}if(u<1)return false;boom(p.clone(),2.4,.9);X.fx.rocks(p,18,'#bfe9ff',9,.26);this.tilt=0;this.fold=null;this.sweep=0;this.fall=0;this.ghost=0;this.alt=.35;const c=p.clone().add(fwd(dirTo(p,me.pos),2.7));keep(c,1);this.leave(c);then?.();return true})})}
 leave(c){const l=X.props.filter(o=>o.ice);if(l.length>2)l[0].end();const o=chunk(c,{s:1.15,onBoss:()=>{if(this.on&&this.st!='down')this.stun('얼음에 꽝! 어질어질',3)}});o.ice=1;X.fx.ring(c,2,'#9fe6ff',.5);if(!this.told){this.told=1;say('지금이에요! 얼음덩이를 쳐요',2.4)}}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos;this.tyaw=a;
  if(k=='blades'){this.t=2.2;this.alt=1;this.fold=.8;this.w=fx.warn('fan',p.clone(),a,3.4,0,1.05);for(let v=0;v<2;v++)late(1.05+v*.51,()=>{this.fold=v?null:-.5;S.wind(v);const b=dirTo(p,me.pos);if(!v&&p.distanceTo(me.pos)<3.4&&Math.abs(angd(b,a))<1.05)hurt(p);for(let i=-2;i<=2;i++)if(!(v&&i==0))shoot(V(p.x,.8,p.z).add(fwd(b+i*.26,1.4)),b+i*(v?.36:.26),{mk:blade,sp:v?8.4:7.2,dmg:18,life:2.4});if(!v)later(.3,()=>{if(this.st=='act')this.fold=.8})});late(2,()=>{this.alt=.35;this.fold=null})}
  if(k=='dive'){this.t=2.75;this.swoop(1.2)}
  if(k=='twin'){this.t=4.7;this.swoop(1.2,()=>late(.35,()=>this.swoop(1.05)))}
  if(k=='gust'){this.t=2.6;this.fold=.95;this.sweep=-.6;this.w=fx.warn('fan',p.clone(),a,8.5,0,1.2);late(1.2,()=>{this.fold=-.7;this.sweep=.9;S.wind(2);S.whoosh();shake(.4);fx.slash(p,a,{r:8,color:'#cfeeff',ang:2.1,y:.8,life:.32});for(let i=0;i<40;i++){const q=a+rnd(-1,1);fx.p(p.x+Math.sin(q)*rnd(1,3),rnd(.2,1.6),p.z+Math.cos(q)*rnd(1,3),Math.sin(q)*18,1,Math.cos(q)*18,.55,.55,'#eaf6ff')}if(p.distanceTo(me.pos)<8.6&&Math.abs(angd(dirTo(p,me.pos),a))<1.05)hurt(p);for(const o of X.props)if(o.ice&&!o.go&&o.p.distanceTo(p)<8)o.p.addScaledVector(fwd(a),1.6);later(.45,()=>{this.fold=null;this.sweep=0})})}
  if(k=='hail'){this.t=2.9;this.alt=1.4;S.roar();const c0=me.pos.clone();for(let i=0;i<9;i++){const q=i/8*6.283,c=i?V(c0.x+Math.sin(q)*(i%2?3.1:5.2),0,c0.z+Math.cos(q)*(i%2?3.1:5.2)):c0.clone();if(off(c)<BR-1)late(.15+i*.102,()=>rockFall(c,1.35,1.05,icicle))}late(2.2,()=>{this.alt=.35})}
 }}
