// 보스 하얀깃: 날아올라 내리꽂는다. 내리꽂은 자리에 남은 얼음덩이를 쳐서 보내면 어질어질
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {BC,BR} from '../level.js';import {shake,boom,hurt,say,num} from '../combat.js';
import {Guard,late,lateRun,keep,off,rockFall} from '../boss.js';import {shoot} from '../mobs.js';import {blastSoon} from '../brains.js';import {chunk,blade,icicle,merge} from './s2ice.js';
// 자리 o 에서 yaw 쪽으로 방 벽까지 몇 미터
const wall=(o,yaw,m=1)=>{const f=fwd(yaw),x=o.x-BC.x,z=o.z-BC.z,b=x*f.x+z*f.z,R=BR-m;return Math.max(1,-b+Math.sqrt(Math.max(0,b*b-x*x-z*z+R*R)))};
// 되돌아오는 얼음 깃: 날 셋이 도는 바람개비
const ftG=merge([0,1,2].map(i=>new THREE.OctahedronGeometry(.5,0).scale(.72,.36,2).rotateY(.5).translate(.12,0,.62).rotateY(i*2.0944))),ftM=new THREE.MeshStandardMaterial({color:0xbfeaff,emissive:0x2a8fd0,emissiveIntensity:.5,roughness:.15,flatShading:true}),feather=()=>new THREE.Mesh(ftG,ftM),WARM=feather();WARM.visible=false;
const PARTS=[{n:'왼 날개',ang:1.25,at:[1.2,3.5,-.15],lean:-.5,add:'gust'},{n:'오른 날개',ang:-1.25,at:[-1.2,3.5,-.15],lean:.5,add:'hail'},{n:'얼음 왕관',ang:0,at:[0,3.9,.3],lean:0,add:'twin'}];
export class Boss extends Guard{
 constructor(){const g=X.M.owl.scene;if(!g.userData.fit){fit(g,4.6);g.userData.fit=1}super({model:g,h:4.6,r:1.6,turn:3.2,parts:PARTS,hp:820,size:1,pats:['blades','dive','blades','dive'],hard:'back',easy:'hail'});this.g.add(WARM);this.go=5;this.sp=2.8;this.fl=0;this.alt=.35;this.w1=.5;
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
 calmDown(){super.calmDown();this.ghost=0;this.alt=.35;this.fold=null;this.sweep=this.tilt=this.fall=this.bk=0}
 stun(t,sec){if(this.bk)this.calmDown();super.stun(t,sec)} // 깃이 나는 동안 얼음에 맞으면 깃도 함께 걷힌다
 broken(c,left){this.nn=2;this.pat=left==2?['dive','blades',c.add,'dive']:['dive',c.add,'blades',this.add1,'dive'];this.add1=c.add;this.fresh=c.add;this.i=0;this.call(left==2?[['rabbit',4,.82]]:[['penguin',3,1],['rabbit',2,.82]]);if(c.add!=this.easyK)say({gust:'날개바람이 세졌어요! 부채꼴 밖으로 나가요',hail:'고드름 비가 내려요! 빈 곳으로 뛰어요',twin:'이제 두 번 잇따라 내리꽂아요!'}[c.add],2.8)}
 swoop(T,then){const me=X.me,p=this.pos,a=dirTo(p,me.pos),len=Math.min(12,p.distanceTo(me.pos)+3.5),from=p.clone(),to=p.clone().add(fwd(a,len));keep(to,1.9);const L=from.distanceTo(to);this.tyaw=a;this.ghost=1;this.alt=3.2;this.tilt=-.3;this.w=X.fx.warn('line',from,a,3,L+.6,T);S.wind(1);
  late(T-.28,()=>{this.tilt=.55;this.fold=-.35;this.sweep=.8;this.fall=1;this.alt=.15});
  late(T,()=>{S.whoosh();S.roar();let t=0,h=0;lateRun(9,dt=>{t+=dt;const u=clamp(t/.36,0,1);p.lerpVectors(from,to,u*u*(3-2*u));X.fx.dust(p,3,1.2);X.fx.p(p.x+rnd(-1,1),rnd(.3,2),p.z+rnd(-1,1),0,1,0,.5,.6,'#e6f6ff');if(!h&&Math.hypot(me.pos.x-p.x,me.pos.z-p.z)<1.95){h=1;hurt(p)}if(u<1)return false;boom(p.clone(),2.4,.9);X.fx.rocks(p,18,'#bfe9ff',9,.26);this.tilt=0;this.fold=null;this.sweep=0;this.fall=0;this.ghost=0;this.alt=.35;const c=p.clone().add(fwd(dirTo(p,me.pos),2.7));keep(c,1);this.leave(c);then?.();return true})})}
 // 얼음 깃 하나: 줄을 따라 나갔다가 벽 앞에서 옆으로 비켜 서고, 새 줄로 되돌아온다
 loop(w,T,sg){const fx=X.fx,p=this.pos,o=p.clone().add(fwd(w,2.1)),L=wall(o,w,1.3),W=1.5,m=new THREE.Group(),b=feather(),me=X.me,q=m.position,A=V(),D=V(),tail=c=>{fx.p(q.x+rnd(-.5,.5),q.y,q.z+rnd(-.5,.5),0,rnd(.3,1.5),0,.4,.45,c,2)};o.y=0;m.add(b);m.rotation.x=.55;b.castShadow=true;X.scene.add(m);let t=0,k=0,h=0,e=fx.warn('line',o.clone(),w,W,L+1,T),y2=0,L2=1;const end=o.clone().add(fwd(w,L)),to=p.clone().add(fwd(w+.45*sg,1.5+L));keep(to,1.3);y2=dirTo(to,p);L2=Math.max(2,to.distanceTo(p)-1.2);
  const near=()=>{if(!h&&Math.hypot(me.pos.x-q.x,me.pos.z-q.z)<W/2+.3&&(me.y||0)<1.6){h=1;hurt(q.clone())}},on=(c,a,y,l)=>{const x=c.x-a.x,z=c.z-a.z,s=x*Math.sin(y)+z*Math.cos(y);return s>-1.2&&s<l+1.2&&Math.abs(x*Math.cos(y)-z*Math.sin(y))<W/2+.35};
  X.haz.push({t:99,foe:1,run:dt=>{t+=dt;b.rotation.y+=dt*(k==1||k==3?24:9);if(k==0){const u=Math.min(1,t/T);q.set(o.x,.3+u*.6,o.z);m.scale.setScalar(.2+.8*u);tail('#dff6ff');if(u<1)return false;k=1;t=0;S.whoosh();shake(.12)}
   else if(k==1){const u=Math.min(1,t/.62);q.lerpVectors(o,end,1-(1-u)**2).setY(.9);tail('#e6f6ff');near();if(u<1)return false;k=2;t=0;S.jar();fx.ring(end,2,'#bfe9ff',.35);e=fx.warn('line',to.clone().add(fwd(y2,-1)),y2,W,L2+1,1.3)}
   else if(k==2){const u=clamp(t/.3,0,1);q.lerpVectors(end,to,u*(2-u)).setY(.9);if(t>1)q.y+=Math.sin(t*50)*.05;if(Math.random()<.5)tail('#bfe9ff');if(t<1.3)return false;k=3;t=0;h=0;S.wind(1);A.copy(q);D.copy(to).add(fwd(y2,L2)).setY(.9)}
   else{const u=Math.min(1,t/.5);q.lerpVectors(A,D,u*u);tail('#ffffff');near();if(u<1)return false;X.scene.remove(m);fx.star(q,2.4,'#dff6ff',.18);fx.rocks(q,5,'#bfe9ff',5,.16);return true}return false},
   kill(){X.scene.remove(m);for(const q of e)q.kill=1},hot:(c,s)=>k==1?on(c,o,w,L):k==3||k==2&&t>1.3-s?on(c,to,y2,L2):false})}
 leave(c){const l=X.props.filter(o=>o.ice);if(l.length>2)l[0].end();const o=chunk(c,{s:1.15,onBoss:()=>{if(this.on&&this.st!='down')this.stun('얼음에 꽝! 어질어질',3)}});o.ice=1;X.fx.ring(c,2,'#9fe6ff',.5);if(!this.told){this.told=1;say('지금이에요! 얼음덩이를 쳐요',2.4)}}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos;this.tyaw=a;
  if(k=='blades'){this.t=2.2;this.alt=1;this.fold=.8;this.w=fx.warn('fan',p.clone(),a,3.4,0,1.05);for(let v=0;v<2;v++)late(1.05+v*.51,()=>{this.fold=v?null:-.5;S.wind(v);const b=dirTo(p,me.pos);if(!v&&p.distanceTo(me.pos)<3.4&&Math.abs(angd(b,a))<1.05)hurt(p);for(let i=-2;i<=2;i++)if(!(v&&i==0))shoot(V(p.x,.8,p.z).add(fwd(b+i*.26,1.4)),b+i*(v?.36:.26),{mk:blade,sp:v?8.4:7.2,dmg:18,life:2.4});if(!v)later(.3,()=>{if(this.st=='act')this.fold=.8})});late(2,()=>{this.alt=.35;this.fold=null})}
  if(k=='dive'){this.t=2.75;this.swoop(1.2)}
  if(k=='twin'){this.t=4.7;this.swoop(1.2,()=>late(.35,()=>this.swoop(1.05)))}
  // 상: 얼음 깃 셋을 날린다. 벽 앞에서 비켜 섰다가 되돌아온다
  if(k=='back'){if(this.i)this.i--;this.t=4.3;this.bk=1;this.alt=1.1;this.fold=.95;this.sweep=-.5;S.wind(0);S.charge(1);const sg=Math.random()<.5?-1:1;for(const i of[-1,0,1])this.loop(a+i*.9,1.15,sg);late(1.15,()=>{this.fold=-.6;this.sweep=.9;S.wind(2);shake(.3);fx.slash(p,a,{r:4.5,color:'#cfeeff',ang:2.1,y:.9,life:.28})});late(1.8,()=>{this.fold=null;this.sweep=0;if(!this.told2){this.told2=1;say('깃이 되돌아와요!',1.8)}});late(3.95,()=>{this.alt=.35;this.bk=0;this.punch(-5)})}
  if(k=='gust'){this.t=2.6;this.fold=.95;this.sweep=-.6;this.w=fx.warn('fan',p.clone(),a,8.5,0,1.2);late(1.2,()=>{this.fold=-.7;this.sweep=.9;S.wind(2);S.whoosh();shake(.4);fx.slash(p,a,{r:8,color:'#cfeeff',ang:2.1,y:.8,life:.32});for(let i=0;i<40;i++){const q=a+rnd(-1,1);fx.p(p.x+Math.sin(q)*rnd(1,3),rnd(.2,1.6),p.z+Math.cos(q)*rnd(1,3),Math.sin(q)*18,1,Math.cos(q)*18,.55,.55,'#eaf6ff')}if(p.distanceTo(me.pos)<8.6&&Math.abs(angd(dirTo(p,me.pos),a))<1.05)hurt(p);for(const o of X.props)if(o.ice&&!o.go&&o.p.distanceTo(p)<8)o.p.addScaledVector(fwd(a),1.6);later(.45,()=>{this.fold=null;this.sweep=0})})}
  if(k=='hail'){this.t=2.9;this.alt=1.4;S.roar();const c0=me.pos.clone();for(let i=0;i<9;i++){const q=i/8*6.283,c=i?V(c0.x+Math.sin(q)*(i%2?3.1:5.2),0,c0.z+Math.cos(q)*(i%2?3.1:5.2)):c0.clone();if(off(c)<BR-1)late(.15+i*.102,()=>rockFall(c,1.35,1.05,icicle))}late(2.2,()=>{this.alt=.35})}
 }}
