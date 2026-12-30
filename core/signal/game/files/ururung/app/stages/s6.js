// 6번 스테이지 「먹빛 서고」: 책장 사이 한지 길 → 등잔 켜진 깊은 서고 → 먹실의 방. 바닥에 그어진 먹선을 쳐서 적 쪽으로 뒤집는다
import * as THREE from 'three';import {tile} from '../ground.js';import {coverHero} from '../fx.js';
import {G,X,DIFF,V,rnd,clamp,dirTo,fwd,angd,smooth} from '../state.js';import {S} from '../sound.js';import {ST,cx,hw,lim} from '../level.js';import {say,shout,num,boom,hurt,shake,hit,near} from '../combat.js';import {reg,aiming,KIND} from '../mobs.js';import {dash,leap} from '../brains.js';
import {zoned,breath} from './zones.js';import {more} from './more.js';import {library,inkShadows,land,heap,gateMake,free,earth,tome,roll,mouth,inkpot,sliding,stackM,lampM,flame} from '../nature6.js';import {edge} from './props.js';import {Boss} from './s6boss.js';
// ---------- 도우미 ----------
// [모양, 빛깔] 여럿을 한 덩어리로
const paint=(l,o)=>{const p=[],n=[],c=[],k=new THREE.Color;for(const[g,col]of l){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array);n.push(...q.attributes.normal.array);k.set(col);for(let i=0;i<q.attributes.position.count;i++)c.push(k.r,k.g,k.b)}const g=new THREE.BufferGeometry();for(const[a,v]of[['position',p],['normal',n],['color',c]])g.setAttribute(a,new THREE.Float32BufferAttribute(v,3));return new THREE.Mesh(g,new THREE.MeshLambertMaterial({vertexColors:true,...o}))};
// ---------- 먹선 ----------
const INK='#20233c';
const strokeG=new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2).translate(0,0,.5);
const strokeM=()=>new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{u:{value:0},f:{value:0},o:{value:1},l:{value:new THREE.Vector2(1,1)},s:{value:Math.random()*9},t:{value:0}},vertexShader:'varying vec2 v;void main(){v=vec2(position.x,position.z);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`uniform float u,f,o,s,t;uniform vec2 l;varying vec2 v;float h(float x){return fract(sin(x*91.7+s*7.3)*4375.5);}float n(float x){float i=floor(x),r=fract(x);return mix(h(i),h(i+1.),r*r*(3.-2.*r));}
 void main(){float x=v.x*2.,y=v.y*l.y;float e=.74+.16*n(y*1.6+(x>0.?40.:0.))+.08*n(y*6.+(x>0.?9.:70.));float tip=smoothstep(0.,.5,y)*smoothstep(0.,1.1,u*l.y-y+n(x*5.+3.)*.8);float a=smoothstep(e,e-.07,abs(x))*tip;float br=n(x*13.+17.)*.6+n(x*31.)*.4;a*=1.-.75*smoothstep(.45,.9,br)*smoothstep(.45,1.,v.y);vec3 c=mix(vec3(.018,.02,.05),vec3(.05,.42,.5),f);c=mix(c,mix(vec3(.12,.14,.26),vec3(.75,1.,.95),f),smoothstep(.62,.72,abs(x)/e)*.7);c+=f*.35*smoothstep(.8,1.,sin(y*3.-t*18.));gl_FragColor=vec4(c,a*.95*o);
#include <colorspace_fragment>
 }`});
// 먹이 솟는 기둥 하나
const jetG=()=>{const l=[[new THREE.LatheGeometry([[1.1,0],[.72,.05],[.4,.2],[.26,.45],[.15,.75],[0,1.05]].map(q=>new THREE.Vector2(...q)),12),'#fff']];for(let i=0;i<6;i++)l.push([new THREE.ConeGeometry(.17,.5+(i%3)*.14,6).translate(0,.25+(i%3)*.07,0).rotateZ(-.55-(i%2)*.2).translate(.42,.02,0).rotateY(i*1.047+.3),'#fff']);return paint(l).geometry};
// 가로에서는 카메라가 낮아 영웅 앞에 솟은 먹 기둥이 온몸을 덮는다. 영웅과 카메라 사이의 것만 허리 아래로 낮춘다
const mid=(a,b,v)=>{const u=Math.min(1,Math.max(0,(v-a)/(b-a)));return u*u*(3-2*u)};
const low=c=>{const m=X.me;if(!X.wide||!m)return 1;const front=mid(-2.4,-.9,c.z-m.pos.z),near=1-mid(1.5,2.9,Math.abs(c.x-m.pos.x));return 1-front*near*(.7+.08*mid(0,2,c.z-m.pos.z))};
export const jet=(c,r,good)=>{const y=rnd(0,6);for(const[k,h,q,d,l]of[[1,3,good?'#2fc4bd':'#262a4a',0,.6],[.62,1.7,good?'#8ffff0':'#4a5388',.5,.46]])X.fx.mesh('inkjet',jetG,null,q,l,(m,t)=>{const u=t<.16?1-(1-t/.16)**3:t>.6?1-((t-.6)/.4)**2:1;m.position.set(c.x+d*Math.cos(y),-.02,c.z+d*Math.sin(y));m.rotation.y=y+t*1.4;const q=low(c),w=r*k*(.75+t*.5)*(.6+.4*q);m.scale.set(w,Math.max(.01,h*u*q),w)},{blending:THREE.NormalBlending,transparent:false,depthWrite:true,rock:1}).sim=true;X.fx.ring(c,r*1.7,good?'#8ffff0':'#4a5180',.35);for(let i=0;i<9;i++){const a=rnd(0,6.28),q=rnd(1,4);X.fx.p(c.x+Math.cos(a)*r*.5,rnd(.4,2.4),c.z+Math.sin(a)*r*.5,Math.cos(a)*q,rnd(4,9),Math.sin(a)*q,rnd(.4,.7),rnd(.3,.55),good?'#8ffff0':'#2a2f52',15)}};
// 먹선 하나. T 초 뒤 기둥 넷이 차례로 솟는다. 그 전에 치면 붓길이 적 쪽으로 뒤집힌다. onFlip 이 있으면 뒤집힐 때 부른다
export const lines=[];
export function inkLine(p,yaw,len,w,T,{onFlip,aim}={}){const m=new THREE.Mesh(strokeG,strokeM()),q=m.material.uniforms,W=X.fx.warn('line',p.clone(),yaw,w,len,T),o={p:p.clone(),yaw,len,t:0,flip:0,n:0,done:new Set};m.position.set(p.x,.07,p.z);m.rotation.y=yaw;m.scale.set(w*.9,1,len);m.renderOrder=7;q.l.value.set(w,len);X.scene.add(m);S.whoosh();lines.push(o);
 const pr=[];for(let i=0;i<5;i++){const c=p.clone().add(fwd(yaw,len*(i+.5)/5));pr.push({p:c,r:w*.55,strike:f=>o.strike(f)})}X.props.push(...pr);
 const clean=()=>{X.props=X.props.filter(e=>!pr.includes(e));const i=lines.indexOf(o);if(i>=0)lines.splice(i,1)},off=()=>{for(const e of W)e.kill=1};
 // 쳤다: 맞은 자리에서 적이 많은 쪽으로 다시 긋는다
 o.strike=from=>{if(o.flip||o.t<.22||o.t>=T)return;o.flip=1;off();const dx=from.x-p.x,dz=from.z-p.z,al=clamp(dx*Math.sin(yaw)+dz*Math.cos(yaw),.4,len-.4),c=p.clone().add(fwd(yaw,al));let b=null,bn=-9;for(const f of X.foes){if(!f.on)continue;const d=f.pos.distanceTo(c);if(d>len+2)continue;const n=near(f.pos,2).length+(f===X.boss?6:0)-d*.18;if(n>bn){bn=n;b=f}}const to=aim?.()||b?.pos;o.p=c;o.yaw=to?dirTo(c,to):yaw+Math.PI;o.t2=0;m.position.set(c.x,.07,c.z);m.rotation.y=o.yaw;q.f.value=1;q.u.value=0;G.reflect++;S.jar();S.perfect();num(V(c.x,2.3,c.z),'뒤집기!','#8ffff0',1.55);X.fx.star(V(c.x,.8,c.z),3,'#8ffff0',.18);X.fx.ring(c,2.4,'#8ffff0',.35);shake(.2);clean();onFlip?.(o)};
 let fade=0;X.haz.push({t:9,foe:1,run(dt){o.t+=dt;q.t.value=G.t;
   if(o.flip){o.t2+=dt;q.u.value=Math.min(1.2,o.t2/.24);while(o.n<4&&o.t2>.26+o.n*.102){const c=o.p.clone().add(fwd(o.yaw,len*(o.n+.75)/4.4));jet(c,w*.62,1);S.rock(o.n%3);if(o.n==0)shake(.25);for(const f of near(c,w*.62+.5))if(!o.done.has(f)){o.done.add(f);hit(f,9,{up:10,kb:3,color:'#8ffff0',from:o.p,size:1.8,stopMs:40})}o.n++}if(o.n<4)return false}
   else{q.u.value=Math.min(1.2,o.t/T*1.35);while(o.n<4&&o.t>T+o.n*.102){const c=p.clone().add(fwd(yaw,len*(o.n+.5)/4)),me=X.me,dx=me.pos.x-p.x,dz=me.pos.z-p.z,al=dx*Math.sin(yaw)+dz*Math.cos(yaw),ac=dx*Math.cos(yaw)-dz*Math.sin(yaw);jet(c,w*.55);if(o.n==0){S.heavy(.6);clean()}if(al>len*o.n/4-.3&&al<len*(o.n+1)/4+.3&&Math.abs(ac)<w/2+.15&&(me.y||0)<1.6)hurt(c);o.n++}if(o.n<4)return false}
   fade+=dt;q.o.value=1-fade/.45;if(fade<.45)return false;X.scene.remove(m);m.material.dispose();clean();return true},kill(){off();clean();X.scene.remove(m);m.material.dispose()}});return[{set kill(v){if(o.t<T&&!o.flip)o.t=99,o.n=4,off(),clean()}}]}
// ---------- 졸개 ----------
// 까만 털만 옅어지고 눈과 꼬리와 종이 목걸이는 늘 보인다. 등잔이 켜지면 테두리가 크림색으로 드러난다
let lampT=0;const CREAM=new THREE.Color(0xffe9b8).multiplyScalar(3.4),COOL=new THREE.Color(0xbfe6ff);
const pounce=dash({reach:6,len:6,w:1.6,T:.8,sp:16,rest:1.25,open:.7});
reg('cat',{m:'cat',hp:38,tint:'#ffffff',cr:[.22,0,.6,-.3],init(m){m.hd=1;for(const q of m.mts){const f=q.onBeforeCompile;q.transparent=true;Object.assign(q,coverHero);q.userData.hd={value:1};q.onBeforeCompile=s=>{f(s);s.uniforms.hd=q.userData.hd;s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform float hd;').replace('#include <map_fragment>','#include <map_fragment>\ndiffuseColor.a=mix(hd,1.,smoothstep(.16,.4,max(diffuseColor.r,diffuseColor.g)));')};q.customProgramCacheKey=()=>'inkcat'}},
 think(m,dt,d,a){pounce(m,dt,d,a);if(m.st=='go'&&d>2.2)m.v.lerp(fwd(a+Math.sin(G.t*1.1+m.ph)*1.5,3.4),Math.min(1,dt*4))},
 tick(m,dt){const lit=lampT>0,h=!m.on||lit||m.st!='go'||m.open>0||m.flash>.1?1:.16;m.hd+=(h-m.hd)*Math.min(1,dt*(h==1?16:3));for(const q of m.mts){q.userData.hd.value=m.hd;q.userData.u.rim.value.copy(lit?CREAM:COOL)}if(m.hd<.5&&Math.random()<.08)X.fx.p(m.pos.x+rnd(-.4,.4),rnd(.1,.7),m.pos.z+rnd(-.4,.4),0,.6,0,.6,.45,'#2a2f52',0)}});
// 머리부터 발까지, 몸 앞을 가린 종이만 점으로 남긴다
const paperBones=['Head','neck','Hips','LeftFoot','RightFoot'],paperSee={value:paperBones.map(()=>V())};
const paperBox={value:new THREE.Vector4()};
let paperFrame=-1;
function paperView(rn,scene,cam){
 if(paperFrame===rn.info.render.frame)return;
 paperFrame=rn.info.render.frame;
 const me=X.me,box=paperBox.value;
 if(!me?.g.visible||G.mode!='fight'){box.z=0;return}
 // 한 화면에 한 번만 뼈를 비춰 보고, 먼 종이는 바로 거른다
 box.set(Infinity,-Infinity,0,me.h);
 for(let i=0;i<paperBones.length;i++){
  const p=paperSee.value[i].setFromMatrixPosition(me.bones[paperBones[i]].matrixWorld).applyMatrix4(cam.matrixWorldInverse).negate();
  if(!i)p.y-=me.h*.11;
  p.x/=p.z;p.y/=p.z;
  const r=me.h*.21/p.z;
  box.x=Math.min(box.x,p.x-r);box.y=Math.max(box.y,p.x+r);box.z=Math.max(box.z,p.z)
 }
}
function paper(m){
 m.b.traverse(o=>{
  if(!o.isMesh||!m.mts.includes(o.material))return;
  o.onBeforeRender=paperView;
  const q=o.material;
  const skin=q.onBeforeCompile,key=q.customProgramCacheKey();
  q.customProgramCacheKey=()=>'paper'+key;
  q.onBeforeCompile=s=>{skin(s);s.uniforms.paperSee=paperSee;s.uniforms.paperBox=paperBox;
   s.fragmentShader=s.fragmentShader.replace('void main() {',`
    uniform vec3 paperSee[5];
    uniform vec4 paperBox;
    float cover(vec3 a,vec3 b,float ra,float rb){
     vec2 p=vViewPosition.xy/vViewPosition.z-a.xy,d=b.xy-a.xy;
     float t=clamp(dot(p,d)/max(dot(d,d),1e-7),0.,1.),z=mix(a.z,b.z,t);
     float r=length(p-d*t)*z/(paperBox.w*mix(ra,rb,t));
     return (1.-smoothstep(.68,1.,r))*smoothstep(0.,.18,z-vViewPosition.z);
    }
    void main() {
    float x=vViewPosition.x/vViewPosition.z;
    if(vViewPosition.z<paperBox.z&&x>paperBox.x&&x<paperBox.y){
     float k=max(cover(paperSee[0],paperSee[1],.2,.12),cover(paperSee[1],paperSee[2],.12,.15));
     k=max(k,max(cover(paperSee[2],paperSee[3],.13,.085),cover(paperSee[2],paperSee[4],.13,.085)));
     if(.75*k>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05)discard;
    }`)
  }
 })
}
// 종이학: 내리꽂다가 한 번 꺾는다. 꺾을 자리와 길도 함께 보인다
reg('crane',{m:'crane',hp:27,tint:'#d63a45',fly:1.2,cr:[.22,0,.62,-.16],init:paper,
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*7);const q=d>5.4?4.6:d<3.2?-3.2:1.2;m.v.lerp(fwd(a+Math.sin(G.t*.9+m.ph)*1.3,q),Math.min(1,dt*3));if(m.t<=0)if(d<7.5&&aiming()<Math.min(4,ST.cap)){const k=Math.random()<.5?1:-1;m.st='aim';m.t=.85;m.d1=a+k*.42;const p1=m.pos.clone().add(fwd(m.d1,4));p1.y=0;lim(p1,.4);m.d2=dirTo(p1,X.me.pos);if(p1.distanceTo(X.me.pos)<1)m.d2=m.d1-k*1.1;m.w=[...X.fx.warn('line',m.pos.clone(),m.d1,1.8,4,.85),...X.fx.warn('line',p1,m.d2,1.8,4,1.15),...X.fx.warn('circle',p1,0,.9,0,.95)];S.flap()}else m.t=.35}
  else if(m.st=='aim'){m.yaw=m.d1;m.pitch=-.35;m.v.multiplyScalar(.82);m.dive=1.2;if(m.t<=0){m.st='rush';m.leg=0;m.t=.25;S.dodge()}}
  else{const y=m.leg?m.d2:m.d1;m.yaw=y;m.pitch=.35;m.dive=.45;m.v.copy(fwd(y,16));if(Math.random()<.6)X.fx.p(m.pos.x,m.y+.3,m.pos.z,0,0,0,.3,.4,'#fff1d4');if(d<1.15)hurt(m.pos);if(m.t<=0){if(!m.leg){m.leg=1;m.t=.25;S.dodge();X.fx.ring(m.pos,1.2,'#fff1d4',.25,.6)}else{m.w=null;m.st='go';m.t=1.5*rnd(.85,1.15);m.open=.6;m.pitch=0;m.dive=1;m.v.multiplyScalar(.2)}}}},
 // 나는 중에 맞으면 길이 어긋나므로 남은 예고를 거두고 그만둔다
 tick(m){if(m.on&&m.st=='rush'&&m.dz>0){m.unwarn();m.st='go';m.t=1.2;m.pitch=0;m.dive=1}}});
// 책벌레: 책 등딱지로 몸을 말아 데굴데굴 굴러와 찍는다. 뛰는 높이는 그림에만 준다(몸의 높이를 올리면 바탕이 공중으로 보고 움직임을 멈춘다)
// 뛰다가 맞거나 떠오르면 그만두고 예고도 거둔다. 그대로 두면 풀리는 순간 도착점으로 건너뛴다
const halt=m=>{if(m.w)m.w0=m.w;if(m.on&&m.st=='jump'&&(m.dz>0||m.y>.05)){for(const e of m.w0||[])e.kill=1;m.w0=null;m.st='go';m.t=.8}};
reg('worm',{m:'worm',hp:72,tint:'#ffffff',cr:[.24,0,.66,.12],think:leap({far:5.5,T:1,air:.55,h:0,r:2,rest:1.4,on:m=>X.fx.burst(V(m.pos.x,.5,m.pos.z),10,['#fff1d4','#d8c49a'],{sp:6})}),
 tick(m,dt){halt(m);if(m.on&&(m.st=='jump'||m.st=='aim')){m.rl=(m.rl||0)+dt*(m.st=='jump'?24:10);m.b.rotation.x=m.rl%6.283;m.b.position.y+=.12+(m.st=='jump'?Math.sin(clamp(1-m.t/.55,0,1)*Math.PI)*.7:0)}else m.rl=0;if(m.on&&m.st=='go')m.b.scale.z*=1+Math.sin(G.t*8+m.ph)*.1}});
// 먹붓: 몸으로 먹선을 긋는다. 끊지 못해도 그은 선을 치면 되돌릴 수 있다
reg('brush',{m:'brush',hp:85,tint:'#ffffff',heavy:1,cr:[.24,.24,.62,-.2],
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*5);if(d>5)m.v.lerp(fwd(a,2.6),Math.min(1,dt*5));else if(d<2.6)m.v.lerp(fwd(a+Math.PI,1.8),Math.min(1,dt*5));if(m.t<=0&&d<8.5&&aiming()<Math.min(4,ST.cap)){m.st='aim';m.t=1.1;m.dir=a;m.w=inkLine(m.pos.clone().add(fwd(a,.5)),a,8,1.8,1.1)}}
  else{m.yaw=m.dir+Math.sin(m.t*14)*.35;m.pitch=.35;if(Math.random()<.5)X.fx.p(m.pos.x+rnd(-.5,.5),.2,m.pos.z+rnd(-.5,.5),rnd(-1,1),2,rnd(-1,1),.4,.4,'#2a2f52',9);if(m.t<=0){m.w=null;m.pitch=0;m.st='go';m.t=1.8*rnd(.85,1.15);m.open=1}}}});
// ---------- 길의 장치 ----------
const SH=[63.5,67.5,71.5,75.5,79.5,83.5],BK=[109.5,113.5,117.5,121.5];
let cd=0,lampSay=0;
more(6);
KIND.cfan.init=paper;
export default zoned({no:6,name:'먹빛 서고',bgm:'bgm6',files:['cat','crane','worm','brush','snake','snakeb','rock','jar','gate'],par:300,cap:4,
 curve:u=>2.5*Math.sin(u/15+3.4)+.8*Math.sin(u/6.8),door:155.5,spring:149,mid:88,springColor:0xffd98a,
 zones:[
 {a:13,b:28,w:5.4,n:'한지 길',
  md:{sun:0xfff6e6,si:2.65,fog:0x6b6260},waves:[[['brush',1,1.45,'back'],['cat',4,1.15,'front']],[['cat',5,1.15,'blob'],['brush',1,1.45,'back']],[['brush',2,1.45,'sides'],['cat',4,1.15,'ring']]],
  haz:[['fall',{gap:5.5,look:tome,r:1.3,T:1.2,col:'#fff1d4'}]]},
 {a:46,b:61,w:5.8,n:'두루마리 마당',
  md:{sun:0xfff9ee,hs:0xeaf1ff,si:2.54,fog:0x574d47},waves:[[['crane',6,1,'ring'],['worm',2,1.2,'front']],[['worm',4,1.2,'ring'],['crane',3,1,'back']],[['inkcat',3,1.15,'front'],['worm',2,1.2,'sides'],['crane',3,1,'back']]],
  hard:[[['crane',5,1,'ring'],['cfan',3,1,'back']],[['cat',6,1.15,'front'],['brush',2,1.45,'back']],[['worm',4,1.2,'ring'],['cat',4,1.15,'back']]],
  haz:[['roll',{gap:5.5,look:roll,w:1.8,sp:8.5,T:1.15,from:'side',col:'#fff1d4'}]],gift:1},
 {a:92,b:106,w:5.9,n:'등잔 서고',
  md:{sun:0xfff5ea,si:2.39,hs:0xe0eeff,fog:0x37282b},waves:[[['cfan',4,1,'back'],['cat',4,1.15,'front']],[['inkcat',4,1.15,'ring'],['brush',1,1.45,'back']],[['cfan',4,1,'sides'],['inkcat',3,1.15,'front'],['brush',1,1.45,'back']]],
  hard:[[['cfan',5,1,'ring'],['cat',4,1.15,'front']],[['inkcat',5,1.15,'ring'],['brush',2,1.45,'back']],[['cfan',4,1,'back'],['worm',2,1.2,'sides'],['inkcat',3,1.15,'front']]],
  haz:[[breath({mouth,mode:'twice',w:1.8,len:7.5}),{gap:5}]]},
 {a:127,b:143,w:6.1,n:'먹물 못가',
  md:{sun:0xd3edff,si:2.4,hs:0xafd9f2,fog:0x20374a},waves:[[['worm',3,1.2,'back'],['crane',4,1,'sides']],[['brush',3,1.45,'back'],['cfan',3,1,'sides'],['worm',1,1.2,'front']],[['brush',2,1.45,'sides'],['worm',3,1.2,'front'],['crane',4,1,'ring']]],
  hard:[[['worm',3,1.2,'back'],['cfan',4,1,'sides']],[['brush',3,1.45,'back'],['inkcat',4,1.15,'front']],[['brush',2,1.45,'sides'],['worm',3,1.2,'front'],['cfan',3,1,'back'],['inkcat',2,1.15,'ring']]],
  haz:[['ooze',{gap:5.5,n:2,r:1.65,T:1.25,life:4}],['fall',{gap:7,look:tome,r:1.3,T:1.2,col:'#fff1d4'}]],deco:edge(inkpot,1.7,4.4,{off:.35}),gift:1}],
 jars:[[8,1],[32,-1],[36,1],[42,-1],[59,1],[87,-1],[90,1],[108,-1],[125,1],[146,-1],[152,1],[152.6,1]],
 look:{a:{earth,form:'shore',mist:'spark',top:0x1d2832,mid:0x544437,bot:0x87705a,fog:0x574e49,sun:0xffefdc,si:2.6,hs:0xe4ecff,hg:0xb48972,hi:1.9,near:21,far:42,lamp:0},
  b:{earth,form:'shore',mist:'spark',top:0x091a27,mid:0x172e39,bot:0x363c42,fog:0x182b39,sun:0xe4efff,si:2.4,hs:0xc7dcf1,hg:0x9d7462,hi:1.92,near:20,far:42,lamp:0}},
 land,heap,gateMake,free,
 dress(W){const lamps=[16,25,49,58,68,95,103,130,140];library(W,lamps);
  // 등잔: 싸움터마다 둘. 치면 밝아져 고양이가 드러난다
  this.lp=lamps.map((u,i)=>{const sd=i%2?1:-1,g=new THREE.Group(),f=flame(),h=new THREE.Sprite(new THREE.SpriteMaterial({map:W.gl0||(W.gl0=glowT()),color:0xffa040,transparent:true,opacity:.5,depthWrite:false,blending:THREE.AdditiveBlending}));f.position.y=1.43;h.position.y=1.7;h.scale.setScalar(2.6);g.add(lampM(),f,h);g.scale.setScalar(1.15);g.position.set(cx(-u)+sd*(hw(-u)-.75),0,-u);W.add(u,g);return{g,f,h,p:g.position,on:0}});
  // 번갈아 밀려 나오는 책장
  this.sh=SH.map((u,i)=>{const sd=i%2?1:-1,m=sliding(i),g=new THREE.Group();g.add(m);g.position.set(cx(-u)+sd*(hw(-u)+1.8),0,-u);W.add(u,g);return{g,u,sd,k:0}});
  // 넘어지는 책 더미
  this.bk=BK.map((u,i)=>{const sd=i%2?-1:1,g=new THREE.Group(),m=stackM(i);g.add(m);g.scale.set(1.2,1.25,1.2);g.position.set(cx(-u)+sd*(hw(-u)-.1),0,-u);W.add(u,g);return{g,u,sd,st:0,t:0}});
  // 떠다니는 종잇장
  const pg=new THREE.PlaneGeometry(.34,.49,1,4),pp=pg.attributes.position;
  const uv=pg.attributes.uv;
  for(let i=0;i<uv.count;i++)uv.setXY(i,.27+uv.getX(i)*.2,.269+uv.getY(i)*.206);
  for(let i=0;i<pp.count;i++)pp.setZ(i,Math.sin(pp.getY(i)*4)*.07);pg.computeVertexNormals();this.pn=22;this.pp=Array.from({length:this.pn},(_,i)=>({x:rnd(-7,7),y:rnd(.8,4),z:rnd(-16,5),s:rnd(0,6),v:rnd(.3,.8)}));this.pm=new THREE.InstancedMesh(pg,new THREE.MeshLambertMaterial({map:tile('6silk'),color:0xfff8e1,side:THREE.DoubleSide,emissive:0x282420}),this.pn);this.pm.frustumCulled=false;W.s.add(this.pm);this.ob=new THREE.Object3D},
 tick(W,dt,t){inkShadows(W);
  for(const [m,u] of W.furniture)m.visible=!X.me||u+X.me.pos.z<26||!!X.boss;
  const dust=W.mo.geometry.attributes.color;
  for(let i=0;i<dust.count;i++){const k=dust.getY(i);dust.setXYZ(i,k,k*.86,k*.57)}
  const p=X.me?X.me.pos:V(),o=this.ob;this.pp.forEach((q,i)=>{q.y+=Math.sin(t*.7+q.s)*dt*.35;q.x+=Math.sin(t*.4+q.s*2)*dt*q.v;let x=((q.x-p.x+8)%16+16)%16-8,z=((q.z-p.z+17)%23+23)%23-17;o.position.set(p.x+x,q.y,Math.abs(x)<3&&z>-6||X.me&&G.mode!='fight'?p.z-19:p.z+z);o.rotation.set(t*q.v+q.s,t*.5*q.v+q.s,Math.sin(t+q.s)*.6);o.updateMatrix();this.pm.setMatrixAt(i,o.matrix)});this.pm.instanceMatrix.needsUpdate=true;
  for(const l of this.lp){const f=1+Math.sin(t*13+l.p.x)*.08;l.f.scale.setScalar((l.on>0?1.7:.75)*f);l.h.scale.setScalar((l.on>0?7:2.4)*f);l.h.material.opacity=l.on>0?.75:.4}},
 kinds:['cat','crane','worm','brush','inkcat','cfan'],
 boss:()=>new Boss,bossName:['책장 사이를 다니는 먹물 구렁이','먹실'],wonSay:'먹실이가 친구가 됐어요',bossSay:'검은 줄 셋 중 하나를 쳐서 돌려보내요',
 reset(){lines.length=0;lampT=0;cd=0;lampSay=0;for(const l of this.lp){l.on=0;X.props.push({p:l.p,r:.6,strike(){if(l.on>0)return;l.on=lampT=9;S.fire(0);S.ready();X.fx.ball(V(l.p.x,1.8,l.p.z),3.4,'#ffd98a',.45);X.fx.ring(l.p,6,'#fff1ab',.6);if(X.foes.some(f=>f.kind=='cat'&&f.on))num(V(l.p.x,2.8,l.p.z),'고양이가 보여요!','#ffe9b8',1.3)}})}for(const b of this.bk){b.st=0;b.t=0;b.g.rotation.z=0;b.g.position.y=0}},
 enter(i){if(i==0)say('바닥에 검은 줄이 보이면 쳐요! 적에게 돌아가요',3.6);},
 upd(dt){lampT-=dt;for(const l of this.lp)if(l.on>0)l.on-=dt;const me=X.me;
  if(!lampSay&&G.zone==1&&G.phase=='fight'&&lampT<=0&&X.foes.filter(f=>f.kind=='cat'&&f.on&&f.y<=.1).length>2){lampSay=1;say('등불을 치면 숨은 고양이가 보여요',2.8)}
  // 초의 반딧불은 바닥을 쓸지 않으므로 가까운 먹선을 대신 쳐 준다
  const did=me.st=='atk'&&me.did;if(me.k=='cho'&&did&&!cd)for(const o of[...lines]){const dx=me.pos.x-o.p.x,dz=me.pos.z-o.p.z,al=dx*Math.sin(o.yaw)+dz*Math.cos(o.yaw),ac=dx*Math.cos(o.yaw)-dz*Math.sin(o.yaw);if(!o.flip&&al>-1&&al<o.len+1&&Math.abs(ac)<2.2){o.strike(me.pos);break}}cd=did;
  // 책장: 천천히 밀려 나왔다 들어간다. 닿으면 밀려날 뿐 다치지 않는다
  for(const[i,s]of this.sh.entries()){if(Math.abs(me.pos.z+s.u)>26)continue;const q=((G.t+i*1.02)%2.04)/2.04,k=smooth(.08,.36,q)*(1-smooth(.62,.9,q)),w=hw(-s.u),x=cx(-s.u)+s.sd*(w+1.8-k*(w*1.12));if(k>.95&&s.k<=.95&&Math.abs(me.pos.z+s.u)<12){S.heavy(.4);X.fx.dust(V(x-s.sd*1.7,0,-s.u),6,.8)}s.k=k;s.g.position.x=x;s.g.position.y=k>.02&&k<.98?Math.abs(Math.sin(G.t*30))*.03:0;
   for(const o of[me,...X.foes]){if(!o.pos||o===X.boss||o===me&&(me.st=='skill'||me.st=='ult'))continue;const dz=o.pos.z+s.u,dx=o.pos.x-x;if(Math.abs(dz)<1.15&&Math.abs(dx)<2.05){if(1.15-Math.abs(dz)<2.05-Math.abs(dx)&&k>.9)o.pos.z=-s.u+Math.sign(dz||1)*1.15;else o.pos.x=x-s.sd*2.05}}}
  // 책 더미: 다가가면 흔들리다 길 쪽으로 쓰러진다
  for(const b of this.bk){const u=-me.pos.z;if(!b.st&&u>b.u-8.5&&u<b.u+2&&G.phase=='walk'){b.st=1;b.t=0;S.warn();const p=V(b.g.position.x,0,b.g.position.z);b.w=X.fx.warn('line',p,-b.sd*Math.PI/2,1.7,4.6,1.15)}if(b.st==1){b.t+=dt*G.foeT*DIFF[G.df].slow;const f=clamp((b.t-.75)/.4,0,1);b.g.rotation.z=b.sd*(f*f*1.5)+(b.t<.75?Math.sin(b.t*26)*.06:0);if(f>=1){b.st=2;b.t=0;S.slam(1);shake(.35);const p=b.g.position;for(let i=1;i<5;i++){const c=V(p.x-b.sd*i,0,p.z);X.fx.dust(c,5,.7);X.fx.burst(V(c.x,.5,c.z),4,['#fff1d4','#d8c49a'],{sp:6,size:.4})}if(Math.abs(me.pos.z-p.z)<1&&(me.pos.x-p.x)*-b.sd<4.9)hurt(p);for(const m of X.foes)if(m.on&&Math.abs(m.pos.z-p.z)<1.2)m.take(30,0,3,8)}}else if(b.st==2){b.t+=dt;if(b.t>6)b.g.position.y=-Math.min(3,(b.t-6)*1.3);if(b.t<.4)b.g.rotation.z=b.sd*(1.5-Math.abs(Math.sin(b.t*8))*.12*(1-b.t*2.5));if(b.t<6&&me.st!='skill'&&me.st!='ult'&&me.st!='dodge'){const p=b.g.position,dz=me.pos.z-p.z,dx=(me.pos.x-p.x)*-b.sd;if(Math.abs(dz)<.75&&dx<3.6&&dx>-1)me.pos.x+=-b.sd*dt*7}}}},
 warm(){inkLine(V(0,0,-6),0,3,1,.1);jet(V(1,0,-6),1,1);jet(V(-1,0,-6),1)},
 walk(u,dt,once){if(u>SH[0]-6&&u<SH[5])once('sh',()=>say('책장이 번갈아 나와요! 들어갈 때 지나가요',3));if(u>BK[0]-9.5&&u<BK[3])once('bk',()=>say('쌓인 책이 넘어져요! 주황색을 피해요',3));if(u>this.mid+1)once('in',()=>shout('깊은 서고로','#ffd98a'))}});
function glowT(){const c=document.createElement('canvas');c.width=c.height=64;const g=c.getContext('2d'),r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.3,'rgba(255,255,255,.4)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64);return new THREE.CanvasTexture(c)}
