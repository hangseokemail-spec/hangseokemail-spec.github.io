// 보스 먹실: 머리가 지난 길을 몸마디가 뱀처럼 따라간다. 한꺼번에 그은 먹선 셋 가운데 하나라도 되돌리면 어질어질
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {BC,BR,lim} from '../level.js';import {shake,boom,hurt,say,num} from '../combat.js';
import {Guard,late,lateRun,keep,off,rockFall} from '../boss.js';import {skin} from '../actor.js';import {shoot} from '../mobs.js';import {blastSoon} from '../brains.js';import {inkLine,jet} from './s6.js';
// 먹물 파도 한 토막. 너비 1, 앞(+z)으로 말린 물마루에 흰 거품. 옆 토막과 이어지게 높낮이가 한 바퀴 돈다
const wvG=(()=>{const L=[[-1.7,0,0],[-1.05,.38,0],[-.45,.95,1],[0,1.34,1],[.34,1.5,3],[.68,1.5,3],[.98,1.28,3],[1,1.04,3],[.74,1.12,2],[.56,.8,2],[.6,.36,1],[.95,0,0]],C=[0x20254e,0x343d80,0x5a68b8,0xf2f5ff].map(c=>new THREE.Color(c)),n=12,p=[],c=[],ix=[],w=L.length;for(let i=0;i<=n;i++)L.forEach(([z,y,k],j)=>{const a=i/n*6.283,h=1+.15*Math.sin(a)+.07*Math.sin(a*3+1),q=j==7||j==4?.13*Math.sin(a*4):0;p.push(i/n-.5,y*h+q,z+y*.2*Math.sin(a+.9));c.push(C[k].r,C[k].g,C[k].b);if(i<n&&j<w-1){const v=i*w+j;ix.push(v,v+1,v+w,v+1,v+w+1,v+w)}});const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('color',new THREE.Float32BufferAttribute(c,3));g.setIndex(ix);g.computeVertexNormals();return g})(),wvM=new THREE.MeshLambertMaterial({vertexColors:true,emissive:0x1a1d3a,side:THREE.DoubleSide}),crest=(l=2.6)=>{const g=new THREE.Group(),k=Math.max(1,Math.round(l/2.6));for(let i=0;i<k;i++){const m=new THREE.Mesh(wvG,wvM);m.scale.x=l/k;m.position.x=(i+.5)*l/k-l/2;g.add(m)}return g},WARM=crest();WARM.visible=false;
const N=6,GAP=1.62,FIRST=1.75,ZB=-3.4;
// 보여 줄 때의 똬리: 목 하나, 바닥에 두른 다섯, 위로 든 꼬리
const COIL=[[-.1,1.15,-1],[-1.3,.5,-1],[-1.75,0,.2],[-.65,0,1.35],[.95,0,1.25],[1.8,0,.05],[1.75,.5,-1.1]];
// 수정 셋의 힘. 첫 것은 가볍게, 뒤로 갈수록 단단하게
const HPS=[850,1100,1250];
const PARTS=[{n:'이마',ang:0,at:[0,3.02,.25],add:'coil'},{n:'앞마디',ang:0,at:[0,2,0],seg:1,add:'sweep'},{n:'뒷마디',ang:0,at:[0,1.8,0],seg:4,add:'page'}];
const tailM=()=>{const g=new THREE.Group();const a=new THREE.Mesh(new THREE.CylinderGeometry(.5,.16,1.9,9).rotateX(Math.PI/2).translate(0,.5,-.6),new THREE.MeshLambertMaterial({color:0x2c3268})),r=new THREE.Mesh(new THREE.TorusGeometry(.2,.07,6,12).translate(0,.5,-1.5),new THREE.MeshLambertMaterial({color:0xc23b32})),b=new THREE.Mesh(new THREE.LatheGeometry([[0,0],[.16,0],[.3,.45],[.2,.95],[0,1.4]].map(q=>new THREE.Vector2(...q)),9).rotateX(-Math.PI/2).translate(0,.5,-1.5),new THREE.MeshLambertMaterial({color:0xf0dfba})),c=new THREE.Mesh(new THREE.ConeGeometry(.2,.7,9).rotateX(-Math.PI/2).translate(0,.5,-2.6),new THREE.MeshLambertMaterial({color:0x14162a}));g.add(a,r,b,c);g.traverse(o=>{o.castShadow=true});return g};
// 뚫린 마디 끝을 막는 두루마리 끝
const CAP=new THREE.SphereGeometry(.6,14,8).scale(1,1,.3),CAPM=new THREE.MeshLambertMaterial({color:0x2c3268});
const drop=()=>new THREE.Mesh(new THREE.SphereGeometry(.55,10,8).scale(1,1.35,1),new THREE.MeshLambertMaterial({color:0x2a2f58,emissive:0x0c0e22}));
// 접은 종이. 쳐서 되돌릴 수 있다
const foldG=new THREE.BufferGeometry();foldG.setAttribute('position',new THREE.Float32BufferAttribute([0,0,.8,-.5,.18,-.5,0,0,-.35,0,0,.8,0,0,-.35,.5,.18,-.5,0,0,.8,0,-.3,-.4,0,0,-.35],3));foldG.computeVertexNormals();
const fold=()=>{const g=new THREE.Group(),m=new THREE.Mesh(foldG,new THREE.MeshBasicMaterial({color:0xfff4dc,side:THREE.DoubleSide})),o=new THREE.Mesh(foldG,new THREE.MeshBasicMaterial({color:0xc2452e,side:THREE.DoubleSide}));o.scale.setScalar(1.28);o.position.y=-.06;g.add(o,m);return g};
export class Boss extends Guard{
 constructor(){const g=X.M.snake.scene,b=X.M.snakeb.scene;if(!g.userData.fit){fit(g,3.5);g.userData.fit=1}if(!b.userData.fit){fit(b,2);b.userData.fit=1}super({model:g,h:3.5,r:1.5,turn:7,parts:PARTS,hp:HPS[0],size:.95,pats:['three','lunge','rain','three','lunge','sweep'],hard:'tide',easy:'coil'});this.g.add(WARM);this.free=1;this.pos.set(BC.x,0,BC.z-4);this.go=99;this.dir=Math.PI/2;this.w0=1;this.sh=1;this.pt=0;
  this.tr=[];for(let i=0;i<120;i++)this.tr.push(V(this.pos.x+Math.sin(i*.14)*2.4,0,this.pos.z-i*.02));this.ht=-1;
  this.sg=[...Array(N)].map((_,i)=>{const m=new THREE.Group(),q=new THREE.Group();m.add(b.clone(true));m.rotation.y=Math.PI/2;m.traverse(o=>{if(o.isMesh){o.material=skin(o.material);o.castShadow=true;o.frustumCulled=false;(q.ms||=[]).push(o.material)}});q.add(m);for(const z of[-1,1,0]){const c=new THREE.Mesh(CAP,CAPM);z?c.position.set(0,.78,z*.95):(c.position.y=1.5,c.rotation.x=Math.PI/2);q.add(c)}const s=1.08-i*.085;q.s=s;q.scale.setScalar(s);X.scene.add(q);return q});this.tail=tailM();X.scene.add(this.tail);
  // 몸마디도 때릴 수 있다. 수정이 붙은 마디 둘레를 맡는다
  this.px=[1,4].map(i=>({seg:i,on:true,pos:V(),r:1.55,h:1.8,y:0,far:.4,st:'',kind:'snakeseg',flash:0,punch(){},upd(){},free(){this.on=false},take:(d,yaw)=>{this.src=i;this.hit(d,X.me.pos,d>14);this.src=null;this.sg[i].fl=1}}));for(const p of this.px)X.foes.push(p);this.lay(1)}
 pick(from){const on=this.cr.filter(c=>c.on);if(!on.length)return null;if(this.src!=null){const c=on.find(c=>c.seg==this.src);if(c)return c}else{const h=on.find(c=>c.seg==null);if(h&&this.st!='x'&&this.pos.distanceTo(from)<4)return h}return on.sort((a,b)=>a.m.position.distanceTo(from)-b.m.position.distanceTo(from))[0]}
 // 한 번 휘둘러 머리와 마디가 함께 맞아도 한 번으로 센다
 hit(d,from,big){if(G.t-this.ht<.02&&d<=this.hd)return;this.ht=G.t;this.hd=d;super.hit(d,from,big)}
 // 지난 길에서 몸마디 자리를 찾는다
 at(l,out){let a=this.pos,s=0;for(const b of this.tr){const d=Math.hypot(a.x-b.x,a.z-b.z);if(s+d>=l){const k=(l-s)/(d||1);return out.set(a.x+(b.x-a.x)*k,0,a.z+(b.z-a.z)*k)}s+=d;a=b}return out.copy(a)}
 lay(dt){const p=this.pos,t=this.tr;if(!t.length||Math.hypot(t[0].x-p.x,t[0].z-p.z)>.2){t.unshift(V(p.x,0,p.z));if(t.length>170)t.pop()}const show=G.mode!='fight'&&G.mode!='load'?1:0;this.sh+=(show-this.sh)*Math.min(1,dt*(show?3:4));const k=this.sh,q=V(),prev=V(p.x,1.2,p.z),down=this.st=='down';
  // 보여 주는 자리: 똬리를 틀고 몸을 세워 온몸이 한눈에 들어온다
  const hz=ZB*k;this.body.position.z=hz;prev.z+=hz;this.sg.concat(this.tail).forEach((g,i)=>{const l=FIRST+i*GAP-i*i*.045;this.at(l,q);const wob=Math.sin(G.t*3-i*.9)*.12;let y=.1+Math.abs(wob)*.6;q.x+=Math.cos(this.dir)*wob;if(down)y=0;if(i==0)y+=(this.up||0)*.66*(1-k);const[ox,sy,oz]=COIL[i],sx=p.x+ox,sz=p.z+ZB+oz;q.x+=(sx-q.x)*k;y+=(sy-y)*k;q.z+=(sz-q.z)*k;g.position.set(q.x,y,q.z);const yaw=Math.atan2(prev.x-q.x,prev.z-q.z);g.rotation.order='YXZ';g.rotation.set(i==0?-.75*Math.max(k,(this.up||0)/1.75):(i==N?.75:i==1?-.3:0)*k,yaw,wob*.5);if(g.s)g.scale.setScalar(g.s*(1-.12*k));prev.set(q.x,y,q.z);if(g.ms){g.fl=Math.max(0,(g.fl||0)-dt*8);for(const m of g.ms)m.userData.u.fl.value=Math.max(g.fl,this.flash*.5)}});
  for(const c of this.px)c.pos.set(this.sg[c.seg].position.x,0,this.sg[c.seg].position.z)}
 pts(){for(const c of this.cr){if(!c.on)continue;const m=c.m.position;if(c.seg==null){const f=fwd(this.yaw);m.copy(this.pos).addScaledVector(f,c.at[2]);m.z+=this.body.position.z;m.y=this.y+c.at[1];if(this.lean){m.y-=this.lean*1.6;m.addScaledVector(f,this.lean*2.2)}}else{const g=this.sg[c.seg];m.copy(g.position);m.y+=1.72*g.s}this.gem(c)}}
 // 쉬는 동안 방을 휘감으며 다닌다
 walk(dt,d,a){const p=this.pos,o=off(p),c=dirTo(BC,p),tan=c+Math.PI/2*this.w0,want=o>8.6?tan+this.w0*.9:o<5.4?tan-this.w0*.8:tan+Math.sin(G.t*1.6)*.5;this.dir+=angd(want,this.dir)*Math.min(1,dt*4);p.addScaledVector(fwd(this.dir),dt*(d>8?6.4:5));keep(p,2);this.tyaw=this.dir+clamp(angd(a,this.dir),-1.1,1.1);if(Math.random()<.3)X.fx.p(p.x+rnd(-1,1),.1,p.z+rnd(-1,1),0,1,0,.5,.5,'#2a2f52',2);if(this.t<=0)this.attack(this.next(),d,a)}
 slide(yaw,sp,dt){this.dir=yaw;this.pos.addScaledVector(fwd(yaw),sp*dt)}
 pose(dt){const down=this.st=='down';this.lean=(this.lean||0)+((down?.62:0)-(this.lean||0))*Math.min(1,dt*8);this.body.rotation.x=this.lean+(this.duck||0);this.body.rotation.z=down?Math.sin(G.t*3)*.1:Math.sin(G.t*2.2)*.05;const g=this.glad?Math.abs(Math.sin(G.t*5))*.45:0;// 몸마디가 얼굴 앞에 오면 고개를 든다
  const w=!down&&this.sg.some((q,i)=>i>0&&q.position.z>this.pos.z+.6&&Math.abs(q.position.x-this.pos.x)<1.9)?1.75:0;this.up=(this.up||0)+(w-(this.up||0))*Math.min(1,dt*7);this.y=g+Math.max(1.75*this.sh,this.up)+Math.sin(G.t*2.4)*.08*(1-this.sh);if(this.sh>.4)this.tyaw=0;this.lay(dt);if(down&&Math.random()<.1)X.fx.p(this.pos.x+rnd(-1,1),3.4,this.pos.z+rnd(-1,1),0,.4,0,.6,.5,'#ffe36b')}
 calmDown(){super.calmDown();for(const s of X.shots)if(!s.mine)s.t=99;this.duck=0;this.fn=null;this.flip=0;this.sp6=0}
 joy(){this.glad=1}
 tame(){for(const p of this.px)p.on=false;super.tame()}
 gone(){super.gone();for(const g of this.sg)X.scene.remove(g);X.scene.remove(this.tail);for(const p of this.px){p.on=false;p.dead=true}}
 broken(c,left){const k=3-left;for(const q of this.cr)if(q.on){q.hp*=HPS[k]/HPS[k-1];q.max*=HPS[k]/HPS[k-1]}this.pat=left==2?['three',c.add,'lunge','three','rain']:[c.add,'three',this.add1,'lunge','three'];this.add1=c.add;this.fresh=c.add;this.i=0;this.w0*=-1;this.call(left==2?[['cat',4,1.15]]:[['crane',3,1],['cat',2,1.15]]);if(c.add!=this.easyK)say({coil:'몸으로 빙 둘러싸요! 가운데를 벗어나요',sweep:'꼬리로 크게 쓸어요! 뒤로 물러나요',page:'종이가 날아와요! 쳐서 되돌려요'}[c.add],2.8)}
 // 파도 한 줄: 가운데 o, 가는 쪽 y, 옆 s, 반너비 h, 빈 데 g 의 양옆 1.8미터, 깊이 H
 surge(o,y,s,h,g,H,TS){const fx=X.fx,me=X.me,T=1.15,L=[[-h,g-1.8],[g+1.8,h]].filter(q=>q[1]-q[0]>.5),W=L.flatMap(q=>fx.warn('line',o.clone().addScaledVector(s,q[0]),y+Math.PI/2,H,q[1]-q[0],T)),f=fwd(y);let t=0,M=null,hh=0;
  lateRun(9,dt=>{t+=dt;if(t<T)return false;if(!M){S.whoosh();shake(.16);M=L.map(q=>{const m=crest(q[1]-q[0]);m.rotation.y=y;m.scale.y=.1;X.scene.add(m);m.c=(q[0]+q[1])/2;return m})}
   const u=(t-T)/TS,v=Math.min(1,u);M.forEach((m,i)=>{m.position.copy(o).addScaledVector(s,m.c).add(fwd(y,(v-.5)*H));m.scale.y=u<1?Math.min(1,.55+u*2):Math.max(.02,1-(u-1)*4);const q=L[i];for(let j=0;j<2;j++){const c=o.clone().addScaledVector(s,rnd(...q)).add(fwd(y,(v-.4)*H));fx.p(c.x,1.4*m.scale.y,c.z,f.x*3,rnd(1,4),f.z*3,.45,rnd(.3,.6),j?'#e8eeff':'#3a4488',10)}});
   const x=me.pos.x-o.x,z=me.pos.z-o.z,l=x*Math.sin(y)+z*Math.cos(y),c=x*s.x+z*s.z;if(!hh&&u<1&&Math.abs(l-(v-.5)*H)<.95&&L.some(q=>c>q[0]&&c<q[1])&&(me.y||0)<1.6){hh=1;hurt(me.pos.clone().add(fwd(y,-1)))}
   if(u<1.24)return false;for(const m of M)X.scene.remove(m);return true},()=>{for(const m of M||[])X.scene.remove(m);for(const e of W)e.kill=1});
  X.haz.at(-1).hot=(p,q)=>{const x=p.x-o.x,z=p.z-o.z,l=x*Math.sin(y)+z*Math.cos(y),c=x*s.x+z*s.z;return t>T-q&&t<T+TS&&Math.abs(l)<H/2+.6&&L.some(k=>c>k[0]&&c<k[1])}}
 attack(k,d,a){const me=X.me,fx=X.fx,p=this.pos;this.tyaw=a;this.dir=a;this.punch(-3);
  // 먹선 셋을 한꺼번에. 되돌린 붓길이 머리로 달려간다
  if(k=='three'){this.t=2.95;this.flip=0;S.roar();late(.25,()=>{const q=dirTo(p,me.pos),l=Math.max(0,p.distanceTo(me.pos)-6.2);for(const i of[-1,0,1]){const y=q+i*.5,s=p.clone().add(fwd(y,1.2+l));inkLine(s,y,10,2.2,1.1,{aim:()=>this.pos,onFlip:()=>{if(this.flip||!this.on)return;this.flip=1;X.haz.push({t:.42,f:()=>{if(!this.on||this.st=='tame'||this.st=='down')return;this.calmDown();fx.ball(V(p.x,2,p.z),4,'#8ffff0',.4);fx.burst(V(p.x,2,p.z),30,['#8ffff0','#2a2f52','#fff'],{sp:11,size:.5});this.stun('먹을 뒤집어썼다! 어질어질',3)}})}})}});this.fn=()=>{this.duck=this.t>1.6?.3:0}}
  // 바닥을 스치며 줄을 따라 돌진
  if(k=='lunge'){this.t=2.7;const s=p.clone(),y=a,L=Math.min(16,Math.max(9,d+4));this.w=fx.warn('line',s,y,3.4,L+1,1.15);S.warn();let go=0,h=0,m=0;late(1.15,()=>{go=1;S.roar();S.wind(2)});this.fn=dt=>{if(!go){this.duck=-.18;p.addScaledVector(fwd(y),-.6*dt);return}if(go==1){this.duck=.42;this.slide(y,19,dt);m+=19*dt;if(Math.random()<.7)fx.p(p.x+rnd(-1,1),.3,p.z+rnd(-1,1),0,3,0,.5,.6,'#2a2f52',8);if(!h&&p.distanceTo(me.pos)<1.9){h=1;hurt(p)}if(m>L||off(p)>BR-2){go=2;this.t=Math.min(this.t,.9);boom(p.clone(),1.8,.5);keep(p,2)}}else this.duck=0}}
  // 먹 방울 비
  if(k=='rain'){this.t=2.6;S.roar();for(let i=0;i<7;i++){const c=i%3?V(me.pos.x+rnd(-4.6,4.6),0,me.pos.z+rnd(-4.6,4.6)):me.pos.clone().addScaledVector(me.v,.3);c.y=0;if(off(c)<BR-.8)late(.1+i*.153,()=>rockFall(c,1.5,1.1,drop,'#343a5e'))}}
  // 상: 먹물 파도가 방을 가로지른다. 물결마다 빈 데가 조금씩 옆으로 옮겨 간다
  if(k=='tide'){const y=a,f=fwd(y),s=V(f.z,0,-f.x),x=me.pos.x-BC.x,z=me.pos.z-BC.z,l0=x*f.x+z*f.z,H=2.5,TS=.4;let g=clamp(x*s.x+z*s.z+(Math.random()<.5?-1:1)*rnd(1.6,2.6),-9,9),n=0;S.roar();S.wind(0);say('먹물 파도! 빈 데로 지나가요',2);
   for(let l=Math.max(-10.5,l0-6.5);l<10.6;l+=H){const h=Math.sqrt(Math.max(4,(BR-.3)**2-l*l)),G0=clamp(g,-h+1.6,h-1.6),i=n++;if([-H/2,0,H/2].some(d=>lim(V(BC.x+f.x*(l+d)+s.x*G0,0,BC.z+f.z*(l+d)+s.z*G0),.45))){g=clamp(g+rnd(-2,2),-9,9);continue}late(.15+i*TS,()=>this.surge(V(BC.x+f.x*l,0,BC.z+f.z*l),y,s,h,G0,H,TS));g=clamp(g+rnd(-2,2),-9,9)}
   this.t=.15+n*TS+1.5;let t=0;this.fn=dt=>{t+=dt;this.tyaw=y;this.duck=t<1?-.24:t<1.5?.35:0;if(t>=1.1&&!this.sp6){this.sp6=1;this.punch(-6);S.slam(2);S.whoosh();shake(.5)}if(this.t<.1)this.sp6=0}}
  // 몸으로 빙 둘러싸고 가운데를 조인다
  if(k=='coil'){this.t=3.6;const c=me.pos.clone();c.y=0;keep(c,5.4);let w=dirTo(c,p),t=0,b=0;const sg=this.w0;S.wind(1);this.fn=dt=>{t+=dt;if(t<2.5){w+=sg*dt*3.3;const R=4.6-Math.max(0,t-1.4)*.7,q=c.clone().add(fwd(w,R)),y=dirTo(p,q),l=p.distanceTo(q);this.slide(y,Math.min(17,l*9),dt);this.tyaw=w+sg*Math.PI/2}if(t>.9&&!b){b=1;blastSoon(c,3.3,1.45,{k:1,on:()=>{for(let i=0;i<8;i++)jet(c.clone().add(fwd(i*.785,2)),.9);S.slam(2)}})}}}
  // 꼬리로 쓸기
  if(k=='sweep'){this.t=2.3;const y=a;this.w=fx.warn('fan',p.clone(),y,6.8,0,1.2);let t=0,h=0;this.fn=dt=>{t+=dt;this.duck=t<1.2?-.22:t<1.9?.3:0;if(t>=1.2&&!h){h=1;S.heavy(.9);S.whoosh();shake(.5);fx.slash(p,y,{r:7,color:'#5a6ac8',ang:2.4,y:.8,life:.3});fx.dust(p,16,3);if(p.distanceTo(me.pos)<6.9&&Math.abs(angd(dirTo(p,me.pos),y))<1.08)hurt(p)}if(h&&t<1.6)this.tyaw=y+(t-1.4)*5}}
  // 종이 다섯 장. 두 번
  if(k=='page'){this.t=3;for(let v=0;v<2;v++)late(1.05+v*.816,()=>{const q=dirTo(p,me.pos);S.shoot();for(let i=0;i<5;i++)shoot(V(p.x,.8,p.z).add(fwd(q+(i-2)*.3,1.2)),q+(i-2)*.3+(v?.15:0),{mk:fold,sp:8.5,life:2.6,dmg:20})});this.w=fx.warn('fan',p.clone(),a,5,0,1.05)}
 }}
