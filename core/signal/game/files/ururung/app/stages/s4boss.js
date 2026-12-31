// 보스 여덟발이: 몸은 뒤쪽 물에 잠겨 있고 다리로 싸운다. 바닥에 박힌 다리 둘을 잇따라 치면 엉켜서 넘어진다
import {pool} from '../nature4.js';
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,fit,later} from '../state.js';import {S} from '../sound.js';import {BC,BR,ST} from '../level.js';import {shake,boom,hurt,say,num,hit} from '../combat.js';
import {Guard,late,lateRun,keep,off} from '../boss.js';import {skin} from '../actor.js';import {blastSoon,lineSoon} from '../brains.js';import {spit} from './s4.js';import {ooze,safe} from '../hazards.js';
const PARTS=[{n:'왼쪽 이마',ang:.8,at:[1.02,2.8,1],add:'star'},{n:'오른쪽 이마',ang:-.8,at:[-1.02,2.8,1],add:'wave'},{n:'맨 위',ang:0,at:[0,4.05,-.05],add:'gush'}];
const LEN=8.2;let tentG,tentMap,tentOf;
// 달 쪽을 향한 머리와 다리의 젖은 가장자리
function moonRim(m){
 const shade=m.onBeforeCompile,key=m.customProgramCacheKey();
 m.customProgramCacheKey=()=>key+'octoMoon';
 m.onBeforeCompile=s=>{
  shade.call(m,s);
  s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
   float silverEdge=1.-abs(dot(normal,normalize(vViewPosition)));
   float topLight=smoothstep(-.67,.56,normal.y);
   outgoingLight+=vec3(.56,.91,1.24)*smoothstep(.49,.91,silverEdge)*(.46+.77*topLight);
   #include <opaque_fragment>`)
 }
}
// 다리 3D를 길이 1, 바닥 0으로 구워 둔다
function bake(){const src=X.M.tent;if(tentOf===src)return;tentOf=src;src.scene.updateMatrixWorld(true);src.scene.traverse(o=>{if(!o.isMesh)return;const a=o.geometry.attributes.position,n=o.geometry.attributes.normal,p=new Float32Array(a.count*3),q=new Float32Array(a.count*3),v=V(),nm=new THREE.Matrix3().getNormalMatrix(o.matrixWorld);for(let i=0;i<a.count;i++){v.fromBufferAttribute(a,i).applyMatrix4(o.matrixWorld).toArray(p,i*3);v.fromBufferAttribute(n,i).applyMatrix3(nm).normalize().toArray(q,i*3)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('normal',new THREE.BufferAttribute(q,3));g.setAttribute('uv',o.geometry.attributes.uv);g.setIndex(o.geometry.index);g.computeBoundingBox();const b=g.boundingBox,h=b.max.y-b.min.y;g.translate(0,-b.min.y,0);g.scale(1/h,1/h,1/h);tentG=g;tentMap=o.material})}
// 휘는 다리 하나. th 전체가 앞으로 눕는 각, cu 끝이 말리는 정도, wv 흔들림
class Leg{constructor(i){this.i=i;this.u={th:{value:.1},cu:{value:.4},wv:{value:.2},tm:{value:i*1.7},see:{value:new THREE.Vector4()},nr:{value:9.5}};const m=skin(tentMap),f=m.onBeforeCompile;m.onBeforeCompile=s=>{f(s);for(const k in this.u)s.uniforms['l_'+k]=this.u[k];
   s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nuniform float l_th,l_cu,l_wv,l_tm;vec4 bend(vec3 p){float n=max(0.,p.y)/12.,y=0.,z=0.,x=0.,a=0.;for(int i=0;i<12;i++){float s=(float(i)+.5)/12.*max(0.,p.y);a=l_th*smoothstep(0.,.2,s)+l_cu*s*s+l_wv*s*sin(s*5.-l_tm*2.6);y+=cos(a)*n;z+=sin(a)*n;x+=sin(s*4.-l_tm*1.9)*l_wv*.5*n*s*2.;}return vec4(x,y+min(0.,p.y),z,a);}')
    .replace('#include <beginnormal_vertex>','vec3 objectNormal=normal;vec4 bq=bend(position);objectNormal=vec3(normal.x,normal.y*cos(bq.w)-normal.z*sin(bq.w),normal.z*cos(bq.w)+normal.y*sin(bq.w));')
    .replace('#include <begin_vertex>','vec3 transformed=vec3(position.x+bq.x,bq.y-position.z*sin(bq.w),bq.z+position.z*cos(bq.w));');s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>','#include <opaque_fragment>\nif(vViewPosition.z<l_nr&&mod(floor(gl_FragCoord.x)+floor(gl_FragCoord.y),2.)<smoothstep(l_nr,l_nr-1.5,vViewPosition.z)*2.-.5)discard;') // 카메라 바로 앞의 다리는 비쳐 보이게
   // 휜 다리에서 영웅을 가리는 타원 안만 비친다
   s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform vec4 l_see;uniform float l_nr;').replace('void main() {',`void main() {
    if(vViewPosition.z<l_see.z){
     vec2 q=(vViewPosition.xy*(l_see.z/vViewPosition.z)-l_see.xy)/(l_see.w*vec2(.54,.78));
     float k=(1.-smoothstep(.63,1.,length(q)))*smoothstep(0.,.22,l_see.z-vViewPosition.z);
     if(k>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05)discard;
    }`)
  };m.customProgramCacheKey=()=>'tentleg';
  this.m=new THREE.Mesh(tentG,m);this.m.frustumCulled=false;
  this.m.onBeforeRender=(rn,scene,cam)=>{
   const me=X.me,v=this.u.see.value;
   // 가로는 카메라가 가까우니 영웅보다 뚜렷이 앞에 선 다리만 비친다. 쳐야 할 옆 다리는 그대로 보인다
   this.u.nr.value=X.wide&&me?-v.set(me.pos.x,1,me.pos.z,1).applyMatrix4(cam.matrixWorldInverse).z*.75:9.5;
   if(!me||G.mode!='fight'||G.phase!='boss'||(this.st!='stuck'&&this.st!='rise')){v.z=0;return}
   v.set(0,me.h*.5,0,1).applyMatrix4(me.body.matrixWorld).applyMatrix4(cam.matrixWorldInverse).negate();v.w=me.h
  };
  this.g=new THREE.Group();this.g.add(this.m);X.scene.add(this.g);this.p=this.g.position;this.yaw=0;this.st='home';this.t=0;this.y=0;this.ty=0;this.th=.1;this.cu=.4;this.wv=.22;this.flash=0;this.len=5.4;this.gr=1.15;this.L=5.4}
 set(st,t=9){this.st=st;this.t=t}
 upd(dt,rdt,k=9){const u=this.u;u.tm.value+=dt*(this.fast||1);for(const n of['th','cu','wv'])u[n].value+=(this[n]-u[n].value)*Math.min(1,dt*(this.sp||k));this.y+=(this.ty-this.y)*Math.min(1,dt*9);this.len+=(this.L-this.len)*Math.min(1,dt*8);this.p.y=this.y;this.g.rotation.y=this.yaw;this.gr+=((this.st=='stuck'||this.st=='rise'?.62:1.15)-this.gr)*Math.min(1,dt*9);this.m.scale.set(this.len*this.gr,this.len,this.len*this.gr);this.flash=Math.max(0,this.flash-rdt*7);this.m.material.userData.u.fl.value=this.flash;this.t-=dt}
 gone(){X.scene.remove(this.g);this.m.material.dispose()}}
// 다리가 닿는 곳은 먼지 네 알 대신 물방울이 더 멀리 튄다.
const drip=(p,n=12,s=1,spray=0)=>{X.fx.ring(p,2.2*s,'#bff4ff',.4);for(let i=0;i<n+spray;i++){const a=rnd(0,6.28),q=rnd(1,4)*s,r=i<n?.6:rnd(.9,1.5);X.fx.p(p.x+Math.cos(a)*r,.2,p.z+Math.sin(a)*r,Math.cos(a)*q,rnd(4,9)*s,Math.sin(a)*q,rnd(.4,.8),rnd(.3,.6)*s,i%3?'#7fdcee':'#f2fdff',14)}};
export class Boss extends Guard{
 constructor(){const g=X.M.octo.scene;if(!g.userData.fit){fit(g,5.6);g.userData.fit=1}bake();super({model:g,h:5,r:2.5,turn:1.6,parts:PARTS,hp:1050,size:1,pats:['slam','ink','gush','slam','star'],hard:'bog',easy:'wave'});if(G.zone==9)ooze(V(0,0,-5),{T:.02});this.free=1;this.go=99;this.home=BC.z-6.6;this.pos.set(BC.x,0,this.home);this.bk=5;this.lean=0;this.legs=[...Array(8)].map((_,i)=>new Leg(i));this.hitN=0;this.set0();
  for(const m of this.mats)moonRim(m);
  for(const l of this.legs)moonRim(l.m.material);
  // 몸이 잠긴 물웅덩이
  this.pool=pool();this.pool.position.set(BC.x,.045,this.home);this.pool.renderOrder=1;X.scene.add(this.pool)}
 // 다리가 쉬는 자리: 몸을 둘러싸고 부채처럼 선다
 spot(i){const k=(i-3.5)/3.5,big=G.mode!='fight'&&G.mode!='load';return{x:this.pos.x+k*(big?3.9:5.8),z:this.home-1.6+Math.abs(k)*(big?1.2:3.3),yaw:k*.9,L:big?7.4-Math.abs(k)*2.2:5.6-Math.abs(k)*.6}}
 set0(){for(const l of this.legs){const s=this.spot(l.i);l.p.x=s.x;l.p.z=s.z;l.yaw=s.yaw}}
 pick(from){const a=clamp(angd(dirTo(this.pos,from),this.yaw),-1.1,1.1);let b=null,d=9;for(const c of this.cr){if(!c.on)continue;const q=Math.abs(angd(a,c.ang));if(q<d){d=q;b=c}}return b}
 walk(dt,d,a){this.tyaw=clamp(angd(a,0),-.45,.45);if(this.t<=0)this.attack(this.next(),d,a)}
 faint(){this.fall=1;for(const l of this.legs)if(l.st!='home')this.back(l)}
 calmDown(){super.calmDown();for(const l of this.legs)if(l.st!='home')this.back(l);X.props=X.props.filter(o=>!o.leg);this.hitN=0;this.stir=0}
 back(l){l.set('sink',.35);X.props=X.props.filter(o=>o.leg!==l)}
 joy(){this.fall=0;this.glad=1}
 gone(){super.gone();for(const l of this.legs)l.gone();X.scene.remove(this.pool);this.pool.material.dispose();this.pool.geometry.dispose();X.props=X.props.filter(o=>!o.leg)}
 broken(c,left){this.pat=left==2?['slam',c.add,'ink',c.add=='gush'?'star':'gush']:[c.add,'slam',this.add1,'ink','star'];this.add1=c.add;this.fresh=c.add;this.i=0;this.call(left==2?[['crab',3,.95],['jelly',1,.95]]:[['jelly',2,.95],['inky',2,1]]);if(c.add!=this.easyK)say({star:'다리 넷이 한꺼번에 와요! 사이로 들어가요',wave:'큰 물결이 와요! 빈 줄로 뛰어요',gush:'발밑에서 물이 솟아요! 계속 움직여요'}[c.add],2.8)}
 // 몸은 물에 잠겨 흔들리고, 넘어지면 앞으로 철퍼덕
 pose(dt,rdt){const st=this.st,down=st=='down',show=G.mode!='fight';if(!down)this.fall=0;this.pool.material.uniforms.t.value=G.t;
  const bk=show&&G.mode!='load'?5:down&&this.fall?2.6:0;this.bk+=(bk-this.bk)*Math.min(1,dt*(show?2.4:6));this.pos.z=this.home+this.bk;this.pos.x+=(BC.x+(down||show?0:Math.sin(G.t*.55)*1.5)-this.pos.x)*Math.min(1,dt*2);if(show)this.tyaw=0;this.body.position.z=show?-this.bk:this.body.position.z*Math.exp(-6*dt);
  this.lean+=((down?.42:0)-this.lean)*Math.min(1,dt*8);this.body.rotation.x=this.lean;const g=this.glad||0;this.y=(down?-.15:-.5+Math.sin(G.t*1.7)*.16)+(g?.5+Math.abs(Math.sin(G.t*5))*.5:0);this.body.rotation.z=down?Math.sin(G.t*2.6)*.06:Math.sin(G.t*1.1)*.05+(g?Math.sin(G.t*5)*.1:0);if(!down){this.sq+=Math.sin(G.t*3.4)*.0035}
  // 웅덩이 쪽으로 물살이 살살 끈다. 멀리서 쏘기만 하다가 뒤로 밀려나지 않는다
  const me=X.me,far=me.pos.distanceTo(this.pos);if(!show&&far>7&&me.st!='dodge'){me.pos.addScaledVector(fwd(dirTo(me.pos,this.pos)),Math.min(2.6,(far-7)*1.1)*dt);if(Math.random()<.12)X.fx.streak(V(me.pos.x+rnd(-2,2),.1,me.pos.z+1),V(me.pos.x+rnd(-1,1),.1,me.pos.z-2.4),.14,'#bff4ff',.5)}
  if(Math.random()<.15)drip(V(this.pos.x+rnd(-2,2),0,this.pos.z+this.body.position.z+rnd(-1,2)),1,.5);
  for(const l of this.legs)this.legUpd(l,dt,rdt)}
 pts(){super.pts();const dz=this.body.position.z,q=Math.sin(this.lean);for(const c of this.cr)if(c.on){c.m.position.z+=dz+q*c.at[1]*.8;c.m.position.y-=q*c.at[1]*.32}}
 legUpd(l,dt,rdt){const s=this.spot(l.i),st=l.st,k=l.i%2?1:-1;l.sp=0;
  if(st=='home'){l.p.x+=(s.x-l.p.x)*Math.min(1,dt*4);l.p.z+=(s.z-l.p.z)*Math.min(1,dt*4);l.yaw+=angd(s.yaw,l.yaw)*Math.min(1,dt*5);l.L=s.L;l.ty=-.35;l.fast=this.glad?3:1;const d=this.st=='down';l.th=d?1.15:this.glad?-.1+Math.sin(G.t*5+l.i)*.35:-.12+Math.sin(G.t*1.3+l.i)*.1;l.cu=d?.3:this.glad?.9:1.1;l.wv=this.glad?.5:.34;if(this.stir&&!d){l.fast=6;l.wv=.75;l.cu=1.5;l.th=-.3+Math.sin(G.t*7+l.i*.8)*.3}}
  else if(st=='dive'){l.ty=-9;l.sp=9;if(l.t<=0){l.p.x=l.to.x;l.p.z=l.to.z;l.y=-7;l.yaw=l.dir;l.L=LEN;l.len=LEN;l.u.th.value=-.3;l.set('rise',l.wait);drip(l.to,16,1.1);S.rock(1);l.up=0}}
  else if(st=='rise'){l.ty=0;l.th=-.42;l.cu=-.2;l.wv=.12;l.fast=2;if(l.t<.2){l.th=1.5;l.cu=0;l.sp=16;l.wv=.03}}
  else if(st=='stuck'){l.ty=-.25;l.th=1.56;l.cu=.02;l.wv=l.flash>.1?.35:.06;l.fast=4;l.sp=14;if(l.t<=0)this.back(l)}
  else if(st=='sink'){l.ty=-8;l.th=.4;l.sp=8;if(l.t<=0){const q=this.spot(l.i);l.p.x=q.x;l.p.z=q.z;l.y=-6;l.yaw=q.yaw;l.len=q.L;l.set('home')}}
  l.upd(dt,rdt)}
 // 다리 하나를 자리 p 에서 yaw 쪽으로 내려친다. T 초 뒤에 떨어지고 stay 초 박혀 있다
 smack(l,p,yaw,T,stay){l.to=p.clone();l.dir=yaw;l.wait=T-.22;l.set('dive',.22);lineSoon(p,yaw,8,2.6,T,{n:1,draw:()=>{},on:()=>{if(l.st!='rise')return;l.set('stuck',stay);S.slam(2);shake(.45);for(let i=1;i<5;i++){const q=p.clone().add(fwd(yaw,i*1.8));drip(q,5,.8,4);X.fx.rocks(q,2,ST.rock,5,.18)}
   if(stay>1)for(const r of[1.6,3.6,5.6,7.2])X.props.push({p:p.clone().add(fwd(yaw,r)),r:1.05,leg:l,strike:from=>this.bump(l,from)})}})}
 // 박힌 다리를 쳤다. 다친 만큼은 가까운 수정으로 간다
 bump(l,from){if(l.st!='stuck'||G.t-(l.hT??-9)<.24)return;l.hT=G.t;l.flash=1;S.hit(3);const q=l.p.clone().add(fwd(l.yaw,clamp(l.p.distanceTo(from),1,7)));X.fx.star(V(q.x,.9,q.z),2.4,'#bff4ff',.16);drip(q,5,.7);if(this.on&&this.st!='tame')this.hit(5,from,false);if(!this.on||l.st!='stuck')return;
  if(!l.hot){l.hot=1;l.t=Math.max(l.t,1.7);const n=this.legs.filter(o=>o.st=='stuck'&&o.hot).length;if(n>=2){for(const o of this.legs)o.hot=0;const t=V(this.pos.x,1,this.pos.z+3);X.fx.ball(t,4,'#8ff2ff',.4);this.calmDown();drip(V(this.pos.x,0,this.pos.z+3.4),26,1.7);this.hit(110,from,true);if(this.on&&this.st!='down'&&this.st!='tame')this.stun('다리가 꼬였다! 철퍼덕',3)}else num(V(q.x,2.2,q.z),'하나 더!','#9ff2ff',1.4)}}
 free2(n){return this.legs.filter(l=>l.st=='home').sort(()=>Math.random()-.5).slice(0,n)}
 // 영웅에게서 d 미터 떨어진 자리(방 안)와 그쪽을 보는 방향
 from(a,d,o=0){const m=X.me.pos,p=m.clone().add(fwd(a,d));p.y=0;keep(p,.6);if(p.distanceTo(m)<2){p.copy(m).add(fwd(a+Math.PI,d));keep(p,.6)}return[p,dirTo(p,m)+o]}
 attack(k,d,a){const p=this.pos,me=X.me,fx=X.fx,b=dirTo(me.pos,p);this.punch(-3);
  if(k=='slam'){this.t=5;this.free2(2).forEach((l,i)=>late(.05+i*.612,()=>{l.hot=0;const[q,y]=this.from(dirTo(me.pos,p)+(i?-1:1)*.75,4.6);this.smack(l,q,y,1.2,2.6)}));if(!this.told){this.told=1;late(1.4,()=>say('다리가 박혔어요! 둘 다 쳐요',2.2))}}
  if(k=='ink'){this.t=4;S.wind(2);this.sqv+=6;for(let v=0;v<2;v++)late(v*1.02,()=>{const c0=me.pos.clone(),o=dirTo(p,c0);c0.y=0;this.sqv-=7;for(let i=0;i<3;i++){const c=c0.clone().add(fwd(o+Math.PI/2,(i-1)*3.1+(v?1.2:0)));keep(c,.8);spit(p.clone().add(fwd(o,1.8)),c,.9+i*.102,{r:1.7,size:1.5,dmg:18,sp:11})}})}
  if(k=='star'){this.t=5;const c=me.pos.clone(),o=rnd(0,1.5);keep(c,3.4);S.roar();this.free2(4).forEach((l,i)=>{const y=o+i*Math.PI/2,q=c.clone().add(fwd(y+Math.PI,5.2)).add(fwd(y+Math.PI/2,1.9));if(off(q)>BR-.4)keep(q,.4);l.hot=0;late(.05+i*.102,()=>this.smack(l,q,y,1.3,2.2))})}
  if(k=='wave'){this.t=4.5;S.roar();S.wind(2);let g=clamp(Math.round((me.pos.x-BC.x)/3.4)+(Math.random()<.5?1:-1),-2,2);for(let v=0;v<2;v++){const s=clamp(g+(v?(g>0?-1:1)*(1+(Math.random()*2|0)):0),-2,2);late(v*1.7,()=>{for(let i=-3;i<=3;i++)if(i!=s){const q=V(BC.x+i*3.4,0,this.home+2.6);lineSoon(q,0,17,3.2,1.25,{n:6,gap:.082,draw:c=>{if(off(c)<BR+1)drip(c,5,1.15)}})}})}}
  // 상: 다리로 물을 휘저어 풀빛 독 웅덩이를 스며 나오게 한다. 세 번, 갈 곳이 남을 때만
  if(k=='bog'){this.t=5.7;this.stir=1;S.roar();S.whoosh();this.sqv+=7;const o0=rnd(0,6.283);for(let v=0;v<3;v++)late(.3+v*1.3,()=>{const c0=me.pos.clone().addScaledVector(me.v,.25);c0.y=0;this.sqv-=6;S.rock(v);shake(.2);for(let i=0;i<4;i++){const c=i?c0.clone().add(fwd(o0+v*.7+i*2.0944,3.5)):c0.clone(),r=i?1.55:1.75;keep(c,1.2);const l=this.legs[(v*3+i*2)%8];if(l.st=='home')l.flash=.7;late(i*.07,()=>{if(i&&safe(me.pos,3.5,q=>q.distanceTo(c)<r+.25)<.5)return;ooze(c,{r,T:1.1,life:1.8,on:()=>{for(let j=0;j<10;j++){const q=rnd(0,6.283);fx.p(c.x+Math.cos(q)*.5,.2,c.z+Math.sin(q)*.5,Math.cos(q)*rnd(1,3),rnd(4,8),Math.sin(q)*rnd(1,3),rnd(.4,.7),rnd(.3,.55),j%3?'#a6e04a':'#f2ffd0',14)}fx.crack(c,r*1.3,'#c8f06a',.8);shake(.15)}})})}});late(3.8,()=>{this.stir=0});if(!this.told3){this.told3=1;say('초록 웅덩이를 밟지 마요!',2)}}
  if(k=='gush'){this.t=4.4;S.roar();for(let i=0;i<(this.add1?9:6);i++)late(.1+i*.408,()=>{const c=me.pos.clone().addScaledVector(me.v,.35);c.y=0;keep(c,.8);blastSoon(c,1.7,1.05,{k:.3,on:()=>{X.fx.pillar(c,1.2,6,'#8fe6f5',.5);drip(c,16,1.3)}})})}
 }}
