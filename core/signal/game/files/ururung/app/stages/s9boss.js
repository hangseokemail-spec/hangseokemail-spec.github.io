// 보스 꿀꺽: 버섯을 삼키면 몸빛과 공격이 바뀐다. 주홍은 불, 하늘빛은 구르기. 통통버섯을 입에 쳐 넣으면 둥실 떠서 어질어질
// 새 하마 모형이 오면 MD 만 바꾼다. 지금은 3번 보스 모형을 세워 두었다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {MOVES} from '../moves.js';import {BC,BR} from '../level.js';import {shake,boom,hurt,say,num,shout} from '../combat.js';
import {Guard,late,lateRun,keep,off} from '../boss.js';import {Mob,shoot} from '../mobs.js';import {blastSoon} from '../brains.js';import {DF,snd,puffFire,breath,ooze,dry,icePath} from './s9kit.js';
const B=MOVES.boss,lv=(a,b,c)=>[a,b,c][DF()];
const MD={m:'bulga',h:5,bone:B.bones.H,at:{L:[1.15,-1.35,.95],R:[-1.15,-1.35,.95],H:[0,.35,.2]},act:{roar:B.roar,slam:B.slam,down:B.down,stomp:B.stomp},tint:0xffffff};
const COL={'':new THREE.Color(1,1,1),fmush:new THREE.Color(1.5,.68,.45),imush:new THREE.Color(.55,1.05,1.7),bmush:new THREE.Color(1.6,.95,1.15)};
const bubG=new THREE.SphereGeometry(.36,14,10),bubM=new THREE.MeshBasicMaterial({color:0xc8f08a,transparent:true,opacity:.85}),bubO=new THREE.MeshBasicMaterial({color:0x4f8a2a,side:THREE.BackSide}),bubW=new THREE.MeshBasicMaterial({color:0xffffff}),bub=()=>{const g=new THREE.Group(),o=new THREE.Mesh(bubG,bubO),w=new THREE.Mesh(bubG,bubW);o.scale.setScalar(1.22);w.scale.setScalar(.28);w.position.set(-.12,.16,.22);g.add(new THREE.Mesh(bubG,bubM),o,w);return g};
// 입 앞의 크림빛 부채: 여기로 버섯을 날린다. 주황이 아니라 다치지 않는 자리라는 뜻
let mG,mM;const mouthMark=()=>{mG||=new THREE.RingGeometry(1.2,4.6,28,1,Math.PI/2-.75,1.5).rotateX(-Math.PI/2).rotateY(Math.PI);mM||=new THREE.MeshBasicMaterial({color:0xfff2c0,transparent:true,opacity:.4,depthWrite:false});const m=new THREE.Mesh(mG,mM);m.renderOrder=2;m.position.y=.07;return m};
export class Boss extends Guard{
 constructor(){const g=X.M[MD.m];if(!g.fit){fit(g.scene,MD.h);g.fit=1}super({model:g.scene,clips:g.animations,h:MD.h,r:1.8,parts:[{n:'왼볼',ang:1.2},{n:'오른볼',ang:-1.2},{n:'이마',ang:0}],hp:1160,pats:['spit','gulp','wave','gulp'],hard:'belly',easy:'ooze'});this.go=4.6;this.sp=2.8;this.fed='';this.col=new THREE.Color(1,1,1);this.up=0;this.big=1;this.lean=0;this.play('roar',MD.act.roar)}
 pts(){const f=fwd(this.yaw),s=V(f.z,0,-f.x),k=['L','R','H'];this.g.updateMatrixWorld(true);this.cr.forEach((c,i)=>{if(!c.on)return;const p=c.m.position,o=MD.at[k[i]];this.bone(MD.bone,p);p.addScaledVector(s,o[0]).addScaledVector(f,o[2]);p.y+=o[1];this.gem(c,[-.6,.6,0][i])})}
 mouth(){return V(this.pos.x,2.1+this.up,this.pos.z).add(fwd(this.yaw,1.5))}
 faint(){this.shut();this.play('slam',MD.act.down,{fade:.08})}
 shut(){this.gape=this.gl=0;if(this.mk){X.scene.remove(this.mk);this.mk=null}}
 calmDown(){super.calmDown();this.shut();this.floaty=0;this.ghost=0;this.rise=0;this.lean=0;X.props=X.props.filter(o=>!o.gul);for(const s of X.shots)if(!s.mine)s.t=99}
 gone(){this.shut();super.gone()}
 joy(){this.fed='';this.cycle('joy',.9,.3);later(1.7,()=>this.cycle('idle',.7,.35));for(let i=0;i<8;i++)later(.2+i*.16,()=>{const p=this.mouth();X.fx.burst(p,10,[['#ff8a4a','#9fe6ff','#ffb0cc'][i%3],'#fff'],{sp:8});snd.poong(i)})}
 pose(dt,rdt){const y=this.rise||0;this.up+=(y-this.up)*Math.min(1,dt*(this.fast||5));this.y=this.up+(this.floaty?Math.sin(G.t*3)*.18:0);const k=(this.fed?1.07:1)*(this.floaty?1.16:1);this.big+=(k-this.big)*Math.min(1,dt*7);this.body.scale.multiplyScalar(this.big);this.body.rotation.x+=(this.lean-this.body.rotation.x)*Math.min(1,dt*9);this.body.rotation.z=this.floaty?Math.sin(G.t*2.4)*.24:0;
  // 구를 때는 발끝이 아니라 몸 가운데를 축으로 돈다. 그칠 때는 돌던 쪽으로 마저 돌아 선다
  if(this.spin&&!this.rolling){const n=Math.ceil(this.spin/6.283)*6.283;this.spin+=dt*17;if(this.spin>=n){this.spin=0;this.body.rotation.x=0}}if(this.spin){this.body.rotation.x=this.spin;this.body.position.y+=2.1*(1-Math.cos(this.spin));this.body.position.z-=2.1*Math.sin(this.spin);this.spun=1}else if(this.spun){this.spun=0;this.body.position.z=0}
  this.col.lerp(COL[this.floaty?'bmush':this.fed],Math.min(1,dt*6));for(const m of this.mats)m.color.copy(this.col);if(this.st!='down'&&this.floaty){this.floaty=0;this.rise=0;boom(this.pos.clone(),3,.7);snd.poong(0)}
  if(this.fed&&Math.random()<.4)X.fx.p(this.pos.x+rnd(-1.4,1.4),rnd(.5,4),this.pos.z+rnd(-1.4,1.4),0,this.fed=='fmush'?3:-1,0,.5,.45,this.fed=='fmush'?'#ff8a3a':'#c8f4ff');if(this.mk){this.mk.position.set(this.pos.x,.07,this.pos.z);this.mk.rotation.y=this.yaw;mM.opacity=.28+.16*Math.sin(G.t*9)}}
 broken(c,left){this.fed='';this.i=0;this.pat=left==2?['belly','gulp','ooze','gulp','spit']:['ooze','gulp','belly','gulp','wave','gulp'];this.fresh='belly';say(left==2?'배로 쿵 찍어요! 그림자를 보고 피해요':'배가 고파서 더 자주 삼켜요!',2.8)}
 // ---------- 먹이기 ----------
 grow(k,c){keep(c,1.6);const m=new Mob(c.x,c.z,k,1.15);m.y=.1;m.vy=6;m.t=rnd(1.4,2);m.food=1;X.foes.push(m);X.fx.rocks(c,6,'#6a5038',4,.18);snd.poong(3);return m}
 foods(){return X.foes.filter(f=>f!==this&&f.on&&f.food)}
 // 영웅이 친 버섯이 벌린 입으로 날아든다. 통통버섯이면 성공
 toss(m){if(!this.gape||m.tos||this.st=='tame'||m.pos.distanceTo(this.pos)>9)return;m.tos=1;const a=m.pos.clone();a.y=m.y+.6;let t=0;m.dz=1;m.unwarn();S.whoosh();lateRun(9,dt=>{t+=dt;if(!m.on||!this.gape){m.tos=0;return true}const k=Math.min(1,t/.36),q=this.mouth();m.pos.set(a.x+(q.x-a.x)*k,0,a.z+(q.z-a.z)*k);m.y=a.y+(q.y-a.y)*k+Math.sin(k*Math.PI)*1.6;m.vy=0;m.dz=.3;X.fx.p(m.pos.x,m.y,m.pos.z,0,0,0,.3,.5,'#fff2b0');if(k<1)return false;const kind=m.kind;m.on=false;m.remove();this.eat(kind,true);return true},()=>{m.tos=0})}
 eat(k,mine){this.shut();const p=this.mouth();snd.gulp();X.fx.burst(p,24,[{fmush:'#ff7a2a',imush:'#9fe6ff',bmush:'#ff9bc0'}[k],'#fff'],{sp:9});this.punch(6);
  if(k=='bmush'){this.fed='';this.calmDown();snd.boing(6);this.stun('둥실둥실!',lv(3.6,3.2,3));this.floaty=1;this.rise=1.5;return}
  this.fed=k;num(V(this.pos.x,5,this.pos.z),k=='fmush'?'불버섯 꿀꺽!':'얼음버섯 꿀꺽!',k=='fmush'?'#ffb04a':'#9fe6ff',1.6);this.t=9;this.fn=null;late(.55,()=>this.attack(k=='fmush'?'fire':'roll'))}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos;a??=dirTo(p,me.pos);this.tyaw=a;
  // 앞발로 진흙을 내려친다: 둘레와 앞쪽 둘
  if(k=='wave'){this.t=2.5;this.play('slam',MD.act.slam);const c=p.clone().add(fwd(a,1.4));blastSoon(c,3.3,1.25,{k:.8});for(const s of[-.55,.55]){const q=p.clone().add(fwd(a+s,5.6));if(off(q)<BR-1)late(.35,()=>blastSoon(q,1.7,1.25,{k:.4,on:()=>fx.rocks(q,8,'#6a5038',6,.24)}))}}
  // 늪 방울 뱉기: 쳐서 되돌린다
  if(k=='spit'){this.t=3.1;this.play('roar',MD.act.roar);this.lean=-.2;let aim=a;const n=lv(3,4,5);(this.w=fx.warn('fan',p.clone(),a,5,0,1.05));for(let v=0;v<2;v++)late(1.05*(v+1),()=>{this.lean=v?0:.2;snd.burp();const b=aim,q=n-v;if(!v){aim=this.tyaw=dirTo(p,me.pos);this.lean=-.2;this.w=fx.warn('fan',p.clone(),aim,5,0,1.05)}for(let i=0;i<q;i++){const w=b+(i-(q-1)/2)*.34;shoot(V(p.x,.9,p.z).add(fwd(w,1.9)),w,{mk:bub,sp:7.2,life:2.6,dmg:24})}})}
  // 독이 스며 나온다
  if(k=='ooze'){this.t=2.6;this.play('stomp',MD.act.stomp);const n=lv(3,4,5);for(let i=0;i<n;i++)late(.2+i*.2,()=>{const c=i?me.pos.clone().add(fwd(rnd(0,6.28),rnd(3.6,5.6))):me.pos.clone();keep(c,1.2);if(dry(c,1.9))ooze(c,1.9,1.25,lv(3.5,4.6,5.5))})}
  // 배로 찍기: 솟구쳤다가 그림자 자리로 떨어진다
  if(k=='belly'){this.t=4.6;this.lean=-.3;S.warn();this.punch(-6);const c=p.clone();let t=0,w=null,h=0;late(.55,()=>{this.ghost=1;this.fast=9;this.rise=9;this.lean=0;S.whoosh();boom(p.clone(),2,.4)});lateRun(9,dt=>{t+=dt;if(t<1.1)return false;if(t<1.75){c.lerp(me.pos,1-Math.exp(-7*dt));c.y=0;keep(c,2);p.x+=(c.x-p.x)*Math.min(1,dt*8);p.z+=(c.z-p.z)*Math.min(1,dt*8);return false}if(!w){w=fx.warn('circle',c.clone(),0,3.5,0,1.1);S.warn()}p.x+=(c.x-p.x)*Math.min(1,dt*12);p.z+=(c.z-p.z)*Math.min(1,dt*12);if(t>2.6&&!h){h=1;this.fast=22;this.rise=0;this.lean=.5}if(t<2.85)return false;this.fast=0;this.lean=0;this.ghost=0;this.up=0;boom(c.clone(),3.5,1);S.slam(2);this.punch(-9);if(me.pos.distanceTo(c)<3.6)hurt(c);for(const f of this.foods())if(f.pos.distanceTo(c)<4)f.vy=9;return true},()=>{for(const e of w||[])e.kill=1;this.fast=0;this.ghost=0;this.rise=0;this.lean=0})}
  // 입 벌리기: 버섯이 돋고, 끝까지 두면 불버섯이나 얼음버섯을 빨아들인다
  if(k=='gulp'){this.t=9;this.gl=1;this.play('roar',[[1.6,3.4,3.6]]);S.wind(1);const ice=(this.gn=(this.gn||0)+1)%2==0,side=rnd(0,1)<.5?1:-1,at=(w,r)=>p.clone().add(fwd(a+w,r)),F=this.foods();if(!F.some(f=>f.kind=='bmush'))this.grow('bmush',at(side*.55,4.4));if(!F.some(f=>f.kind!='bmush'))this.grow(ice?'imush':'fmush',at(-side*.6,5));if(DF()==2&&F.length<2)this.grow(ice?'fmush':'imush',at(-side*1.5,4.6));
   say('통통버섯을 쳐서 입에 쏙!',2.2);let t=0,pr=null,pp=null;const T0=.7,T1=lv(4.6,4,3.5);lateRun(9,dt=>{t+=dt;if(t<T0)return false;if(!this.gape){if(t>T0+.2)return true;this.gape=1;this.mk=mouthMark();X.scene.add(this.mk);S.wind(2)}
    this.lean=-.22;const q=dirTo(p,me.pos);if(t<T1)this.tyaw=q;for(let i=0;i<2;i++){const w=this.yaw+rnd(-.75,.75),r=rnd(2.5,6),c=p.clone().add(fwd(w,r));fx.p(c.x,rnd(.3,2.4),c.z,-Math.sin(w)*8,1,-Math.cos(w)*8,.4,.4,'#fff2c8',0)}
    if(t<T1)return false;
    if(!pr){pr=this.foods().filter(f=>f.kind!='bmush'&&!f.tos).sort((f,g)=>f.pos.distanceTo(p)-g.pos.distanceTo(p))[0];if(!pr){this.shut();this.lean=0;S.jar();num(V(p.x,5,p.z),'헛꿀꺽!','#ffe36b',1.5);G.answers++;this.st='down';this.t=1.8;this.fn=null;this.faint();return true}pp=pr.pos.clone();pr.tos=1;pr.unwarn();this.tyaw=dirTo(p,pp);num(V(pp.x,2.2,pp.z),'으악!','#fff2b0',1.1)}
    if(!pr.on){this.shut();this.lean=0;this.t=.4;return true}
    const k=Math.min(1,(t-T1)/.5),m=this.mouth();pr.dz=.3;pr.vy=0;pr.pos.set(pp.x+(m.x-pp.x)*k*k,0,pp.z+(m.z-pp.z)*k*k);pr.y=(m.y-.3)*k*k;if(k<1)return false;const kd=pr.kind;pr.on=false;pr.remove();this.lean=0;this.eat(kd);return true},()=>{this.shut();this.lean=0;if(pr)pr.tos=0})}
  // 주홍: 불을 옆에서 옆으로 쓸어 뿜는다. 이미 지나간 쪽이 안전하다
  if(k=='fire'){const n=lv(2,3,3),dir=Math.random()<.5?1:-1,g=.88;this.t=1.1+n*.72+1;S.roar();for(let i=0;i<n;i++){const w=a+dir*(i-(n-1)/2)*1.25;late(i*.72,()=>{const f=fx.warn('fan',p.clone(),w,lv(6.5,7.5,8),0,1.1);(this.w||=[]).push(...f)});late(i*.72+.75,()=>{this.tyaw=w;this.lean=-.2});late(i*.72+1.1,()=>{this.lean=.25;shake(.35);breath(p,w,lv(6.5,7.5,8),{h:1.9,sec:.4})})}late(1.1+n*.72,()=>{this.lean=0;this.fed='';this.t=1})}
  // 하늘빛: 몸을 말고 세 번 구른다. 앞에서 치면 되받는다
  if(k=='roll'){this.t=12;this.ghost=1;const N=lv(2,3,4);const go=v=>{const s=p.clone(),b=dirTo(p,me.pos),f=fwd(b),RR=BR-1.8,ox=s.x-BC.x,oz=s.z-BC.z,m=ox*f.x+oz*f.z,L=Math.max(2,-m+Math.sqrt(Math.max(0,m*m-ox*ox-oz*oz+RR*RR))),to=s.clone().addScaledVector(f,L);this.tyaw=b;const w=fx.warn('line',s,b,3.2,L+1.4,1.15);S.warn();let t=0,h=0,o=null;const end=()=>{X.props=X.props.filter(q=>q!==o);this.rolling=0};
    lateRun(9,dt=>{t+=dt;this.rolling=1;this.spin=(this.spin||0)+dt*(t<1.15?4+t*8:16);if(t<1.15)return false;if(!o){o={gul:1,p,r:1.7,strike:()=>{if(h)return;h=2;G.reflect++;S.jar();S.perfect();num(V(me.pos.x,2.6,me.pos.z),'되받았다!','#7ff5ea',1.5);fx.star(V(p.x,1.4,p.z),4,'#7ff5ea',.2);shake(.5);this.flash=1}};X.props.push(o);S.rock(1);snd.ice();icePath(s,b,L,2.6,5,.6)}
     const u=clamp((t-1.15)/.6,0,1);p.lerpVectors(s,to,u*(2-u)*.6+u*.4);for(let i=0;i<2;i++)fx.p(p.x+rnd(-1.2,1.2),rnd(.1,1.6),p.z+rnd(-1.2,1.2),0,2,0,.45,.6,i?'#ffffff':'#9fe6ff',3);const dx=me.pos.x-s.x,dz=me.pos.z-s.z;if(!h&&p.distanceTo(me.pos)<1.75&&dx*f.x+dz*f.z>-.3){const n=G.hurt;hurt(p);if(G.hurt>n)h=1}for(const q of X.foes)if(q!==this&&q.on&&q.pos.distanceTo(p)<2.3)q.take(8,dirTo(p,q.pos),7,8);
     if(u<1)return false;end();boom(p.clone(),2,.5);if(v+1<N)late(.3,()=>go(v+1));else{this.ghost=0;this.fed='';this.st='down';this.t=1.7;this.fn=null;this.faint();num(V(p.x,5,p.z),'어질!','#ffe36b',1.4)}return true},()=>{for(const e of w)e.kill=1;end()})};go(0)}
 }}
