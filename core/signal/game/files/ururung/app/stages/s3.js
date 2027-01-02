// 3번 스테이지 「불가마 대장간」: 쇳물이 흐르는 돌길 → 도깨비 대장간 안 → 쇠먹이의 화덕. 불똥이를 쳐서 폭탄으로 쓴다
import * as THREE from 'three';
import {DIFF,G,X,V,rnd,clamp,dirTo,fwd,angd} from '../state.js';import {S} from '../sound.js';import {ST,cx,hw,lim} from '../level.js';import {say,shout,num,boom,hurt,shake} from '../combat.js';import {Mob,reg,aiming} from '../mobs.js';import {hop} from '../brains.js';
import {EMBER,RUSH,flame,fireReset} from './s3fire.js';import {merge} from './s2ice.js';import {zoned,breath,geyser,halt} from './zones.js';import {more} from './more.js';import * as P from './props.js';import {Boss} from './s3boss.js';
reg('ember',EMBER);reg('rush',RUSH);
// 등이 무쇠라 단단하다. 띄우거나 불똥이로 터뜨리면 발라당 뒤집힌다
const turnOver=m=>{m.flip=m.open=2.6;m.unwarn();m.st='go';m.t=.6;S.crack();num(V(m.pos.x,2.2,m.pos.z),'발라당!','#ffe36b',1.3);X.fx.rocks(m.pos,8,'#8f97a8',6,.18)};
reg('beetle',{m:'beetle',hp:88,tint:'#ffffff',cr:[.24,0,.8,-.16],guard:(m,from,big,up)=>!m.flip&&!big&&!(up>=6)&&Math.abs(angd(dirTo(m.pos,from),m.yaw))<1.7,take(m,d,yaw,kb,up){if(!m.flip&&(up>=6||d>=24))turnOver(m);return d},think:hop({reach:2.7,r:1.8,T:.95,rest:1.3,jump:3,sp:3.8})});
// 땅속으로 파고들어 발밑에서 솟는다. 흙무더기를 치면 쏙 뽑힌다
const pull=m=>{m.unwarn();m.st='go';m.t=1.6;m.open=1.6;m.vy=8;m.y=.1;S.jar();num(V(m.pos.x,2,m.pos.z),'쏙!','#ffe36b',1.35);X.fx.rocks(m.pos,10,'#8a6a5a',7,.2)};
reg('mole',{m:'mole',hp:50,tint:'#ffffff',cr:[.24,.24,.7,-.14],take(m,d){if(m.und>.4)pull(m);return d},
 think(m,dt,d,a){m.yaw=a;if(m.st=='go'){if(m.t<=0){m.st='dig';m.t=rnd(1,1.7);S.rock(0);X.fx.rocks(m.pos,8,'#8a6a5a',5,.2)}}
  else if(m.st=='dig'){m.v.copy(fwd(a,Math.min(6,d*2.5)));if(Math.random()<.7)X.fx.rocks(m.pos,1,'#8a6a5a',2.5,.22);if((d<1.1||m.t<=0)&&aiming()<Math.min(3,ST.cap)){if(d>5)m.t=.5;else{m.st='aim';m.t=1.05;m.v.set(0,0,0);m.w=X.fx.warn('circle',m.pos.clone(),0,1.7,0,1.05)}}}
  else if(m.st=='aim'){m.v.set(0,0,0);if(Math.random()<.5)X.fx.rocks(m.pos,1,'#8a6a5a',3,.2);if(m.t<=0){m.w=null;m.st='go';m.t=rnd(1.5,2);m.open=1.2;m.vy=8;m.y=.1;boom(m.pos.clone(),1.6,.3);X.fx.rocks(m.pos,10,'#8a6a5a',7,.22);if(d<1.8)hurt(m.pos)}}},
 tick(m,dt){const u=m.on&&(m.st=='dig'||m.st=='aim')?1:0;m.und=(m.und||0)+(u-(m.und||0))*Math.min(1,dt*(u?9:20));m.b.position.y-=m.und*.62;m.b.rotation.z+=Math.sin(G.t*30)*.06*m.und}});
// 주둥이로 쇳물을 길게 쏟는다. 쏟고 나면 빈틈
reg('pot',{m:'pot',hp:165,tint:'#ffffff',heavy:1,cr:[.26,-.26,.52,-.2],
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*4);if(d>5)m.v.lerp(fwd(a,2.2),Math.min(1,dt*5));if(m.t<=0&&d<7&&aiming()<Math.min(3,ST.cap)){m.st='aim';m.t=1.1;m.dir=a;m.w=X.fx.warn('line',m.pos.clone(),a,2,6,1.1);S.warn()}}
  else if(m.st=='aim'){m.yaw=m.dir;m.pitch=-.25*(1-m.t/1.1);m.sqv+=dt*8;if(m.t<=0){m.w=null;m.st='pour';m.t=.36;m.n=0;m.pitch=.42;S.fire(1)}}
  else{const n=Math.min(3,Math.ceil((.36-m.t)/.102));while(m.n<n){const c=m.pos.clone().add(fwd(m.dir,1.4+m.n*1.9));flame(c,1.4);if(c.distanceTo(X.me.pos)<1.35)hurt(m.pos);m.n++}if(m.t<=0){m.pitch=0;m.st='go';m.t=rnd(1.7,2.2);m.open=1.2}}},tick:m=>halt(m)});
const HAM=[66.5,71.5,76.5,81.5],RUN=[111,122];let rT=0,rN=0;
const iron=new THREE.MeshLambertMaterial({color:0x6f7a92,flatShading:true}),dark=new THREE.MeshLambertMaterial({color:0x3f3a48,flatShading:true}),hot=new THREE.MeshLambertMaterial({color:0xffb35a,emissive:0xff5a1a,emissiveIntensity:.9});
const box=(w,h,d,x,y,z)=>new THREE.BoxGeometry(w,h,d).translate(x,y,z);
const anvil=()=>new THREE.Mesh(merge([box(1.5,.34,.62,0,.95,0),box(.5,.5,.42,0,.55,0),box(1,.3,.7,0,.15,0),new THREE.ConeGeometry(.2,.7,6).rotateZ(-Math.PI/2).translate(1.05,.97,0)]),iron),
 ingot=()=>new THREE.Mesh(merge([box(.9,.22,.36,0,.11,0),box(.9,.22,.36,0,.11,.46),box(.9,.22,.36,.05,.34,.22)]),hot),
 stove=()=>new THREE.Mesh(merge([new THREE.CylinderGeometry(1,1.35,2.2,7).translate(0,1.1,0),new THREE.CylinderGeometry(.42,.6,2.6,7).translate(0,3.3,0)]),dark);
more(3);
export default zoned({no:3,name:'불가마 대장간',bgm:'bgm3',files:['ember','beetle','mole','pot','bulga','rock','jar','gate'],par:300,cap:4,
 curve:u=>2.4*Math.sin(u/15+2.4)+.9*Math.sin(u/6.1),door:155.5,spring:149,mid:88,
 zones:[
 {a:13,b:28,w:5.3,n:'쇳물 돌다리',
  fl:{tex:'lava',tint:0xffb090,cover:.42},waves:[[['ember',7,.85,'blob']],[['ember',4,.85,'front'],['mole',3,.95,'back']],[['mole',4,.95,'sides'],['beetle',1,1.1,'back'],['ember',4,.85,'ring']]],
  haz:[['fall',{gap:5.5,look:P.lavarock,r:1.35,T:1.2,col:'#ff8a4a'}]]},
 {a:46,b:62,w:5.8,n:'무쇠 언덕',
  fl:{tex:'sand',tint:new THREE.Color(.3,.5,1.1),cover:.75},md:{top:0x2a2a48,mid:0x6a5a70,bot:0xd8a080,fog:0x6a5668,sun:0xffe8d0,si:3.2,hs:0xd0d0ff,hg:0x8a7a80},waves:[[['beetle',3,1.1,'front'],['ember',4,.85,'back']],[['ram',2,1.2,'back'],['ember',5,.85,'front']],[['ram',2,1.2,'sides'],['beetle',2,1.1,'back'],['ember',4,.85,'front']]],
  hard:[[['ram',2,1.2,'back'],['beetle',2,1.1,'front'],['ember',3,.85,'blob']],[['mole',4,.95,'sides'],['ram',2,1.2,'back']],[['ram',3,1.2,'ring'],['beetle',2,1.1,'back'],['ember',4,.85,'front']]],
  haz:[['roll',{gap:5.5,look:P.ironball,w:1.7,sp:9,T:1.15,from:'front',len:16,col:'#8f97a8'}]],gift:1},
 {a:93,b:108,w:6,n:'도깨비 대장간',
  fl:{tex:'jade',tint:0x7888a0,cover:.72},md:{top:0x14100c,mid:0x3a2414,bot:0x6a4420,fog:0x40281a,sun:0xfff0d8,si:2.7,hs:0xc8d0e8,hg:0x9a7a50},waves:[[['pot',2,1.5,'back'],['ember',4,.85,'front']],[['bomber',4,.95,'back'],['ember',5,.85,'front']],[['pot',1,1.5,'blob'],['bomber',3,.95,'back'],['ember',4,.85,'sides']]],
  hard:[[['pot',2,1.5,'sides'],['bomber',2,.95,'back']],[['bomber',5,.95,'ring'],['ember',5,.85,'front']],[['pot',2,1.5,'sides'],['bomber',3,.95,'back'],['ember',4,.85,'front']]],
  haz:[[breath({mouth:P.stovemouth,mode:'cross',at:[[.18,-1],[.5,1],[.82,-1]],w:1.9}),{gap:5}]]},
 {a:127,b:143,w:6,n:'큰 화덕 앞',
  fl:{tex:'lava',tint:0xb87888,cover:.8},md:{top:0x1a0408,mid:0x4a0c10,bot:0x9a2414,fog:0x4c1014,sun:0xffd0c0,si:2.3,hs:0xe0a0b8,hg:0xa04038},waves:[[['mole',5,.95,'ring'],['beetle',2,1.1,'back']],[['ram',3,1.2,'back'],['mole',3,.95,'front']],[['pot',1,1.55,'back'],['ram',2,1.2,'sides'],['beetle',2,1.1,'front'],['ember',4,.85,'blob']]],
  hard:[[['mole',4,.95,'ring'],['ram',2,1.2,'back']],[['ram',3,1.2,'back'],['bomber',3,.95,'sides']],[['pot',2,1.55,'back'],['ram',2,1.2,'sides'],['bomber',2,.95,'ring'],['ember',4,.85,'front']]],
  haz:[[geyser({col:'#ffb060',r:1.3,T:1.15}),{gap:5.5}],['fall',{gap:7,n:2,look:P.lavarock,r:1.35,T:1.2,col:'#ff8a4a'}]],gift:1}],
 jars:[[8,-1],[32,1],[36,-1],[41,1],[41.6,1],[64,-1],[86,1],[90,-1],[115,1],[119,-1],[146,1],[152,-1],[152.6,1]],
 look:{a:{floor:'forge',side:'lava',form:'shore',mist:'ember',top:0x1a1838,mid:0x8a2f3a,bot:0xff8a4a,fog:0x6a2f3e,sun:0xffd9b0,si:3.4,hs:0xb8c4ff,hg:0xb0604a,hi:2.3,near:18,far:46,floorTint:0xe4ebff,sideTint:0xffd8cc},
  b:{floor:'forge',side:'lava',form:'wall',mist:'ember',top:0x120c1c,mid:0x2a1626,bot:0x4a2028,fog:0x2c1826,sun:0xffd2a0,si:2.5,hs:0xa8b6f0,hg:0x9a4a38,hi:2,near:16,far:42,lamp:26,floorTint:0xdde6ff,sideTint:0xffd0c0}},
 dress(W){const av=[],ig=[],st=[],rk=[],gl=[];
  // 길 양옆을 흐르는 쇳물
  this.lv=new THREE.Mesh(new THREE.PlaneGeometry(60,70).rotateX(-Math.PI/2),new THREE.ShaderMaterial({fog:false,uniforms:{t:{value:0},f:{value:new THREE.Color}},vertexShader:'varying vec3 w;varying float d;void main(){vec4 q=modelMatrix*vec4(position,1.);w=q.xyz;vec4 m=viewMatrix*q;d=-m.z;gl_Position=projectionMatrix*m;}',fragmentShader:'uniform float t;uniform vec3 f;varying vec3 w;varying float d;vec2 h(vec2 p){return fract(sin(vec2(dot(p,vec2(127.1,311.7)),dot(p,vec2(269.5,183.3))))*43758.5);}void main(){vec2 p=w.xz*.55+vec2(sin(t*.2)*.3,t*.22);vec2 i=floor(p),r=fract(p);float a=9.,b=9.;for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 g=vec2(x,y);vec2 o=.5+.4*sin(t*.5+6.28*h(i+g));float e=length(g+o-r);if(e<a){b=a;a=e;}else if(e<b)b=e;}float k=1.-smoothstep(.0,.2,b-a);float g2=.5+.5*sin(w.x*.35+sin(w.z*.3+t*.3)*2.);vec3 c=mix(vec3(.17,.03,.04)+vec3(.16,.02,0.)*g2,mix(vec3(.62,.05,.02),vec3(1.,.27,.05),k),smoothstep(.0,.8,k));gl_FragColor=vec4(mix(c,f,smoothstep(20.,46.,d)*.8),1.);\n#include <colorspace_fragment>\n}'}));this.lv.frustumCulled=false;this.lv.position.y=-.42;W.s.add(this.lv);
  W.rows(-14,this.mid-3,2.9,(i,u,sd,a,b)=>{rk.push({u:u+b,x:cx(-u)+sd*(hw(-u)+1+a*.7),y:-.7,s:.5+b*.6,r:a*6});if(i%3==1)rk.push({u:u+a,x:cx(-u)+sd*(hw(-u)+4+b*3),y:-1,s:1.2+a*1.1,r:b*6});if(i%6==2)st.push({u,x:cx(-u)+sd*(hw(-u)+3.2+a),y:-.9,s:.8+b*.3,r:a*6})});
  W.rows(this.mid+3,152,4.2,(i,u,sd,a,b)=>{if((i+(sd>0))%2)av.push({u,x:cx(-u)+sd*(hw(-u)+.35),y:0,s:.8+a*.2,r:b*3});else ig.push({u,x:cx(-u)+sd*(hw(-u)+.3),y:0,s:.9+b*.3,r:a*3});gl.push([cx(-u)+sd*(hw(-u)+.6),1,-u])});
  W.round(14,(i,u,x,a,b)=>i%2?st.push({u,x,y:0,s:1+a*.2,r:b*6}):av.push({u,x,y:0,s:1.1+a*.3,r:b*6}));
  W.put('rock',1.6,rk,{color:0xb0705c});W.put(anvil(),1.15,av);W.put(ingot(),.5,ig);W.put(stove(),4,st);W.glow(gl,0xff8a3a);
  // 쿵쿵 내리찍는 큰 망치 넷
  this.hm=HAM.map((u,i)=>{const s=i%2?1:-1,m=new THREE.Group(),h=new THREE.Mesh(box(3,1,2.4,0,.5,0),iron),k=new THREE.Mesh(box(3.12,.2,2.52,0,.2,0),dark),q=new THREE.Mesh(new THREE.CylinderGeometry(.24,.24,5,8).translate(0,3.4,0),dark);h.castShadow=true;m.add(h,k,q);m.position.set(cx(-u)+s*1.15,2.7,-u);W.s.add(m);return{m,u,s,p:V(m.position.x,0,-u),c:-1}})},
 tick(W,dt,t){const p=X.me?X.me.pos:V();this.lv.position.set(p.x,-.42,p.z-16);this.lv.material.uniforms.t.value=t;this.lv.material.uniforms.f.value.copy(W.top.fog.color);this.lv.visible=W.k<.98},
 kinds:['ember','rush','beetle','mole','pot','ram','bomber'],
 boss:()=>new Boss,bossName:['쇠를 먹는 무쇠 불가사리','쇠먹이'],wonSay:'쇠먹이가 친구가 됐어요',bossSay:'숨을 들이마실 때 불똥이를 쳐서 입에 넣어요',
 reset(){fireReset();rT=.3;rN=0;for(const h of this.hm){h.m.position.y=2.7;h.w=0}},
 enter(i){if(i==0)say('불똥이를 치면 날아가서 펑! 몬스터 쪽으로 쳐요',3.2);if(i==1)say('무쇠 등은 띄우거나 터뜨려서 뒤집어요',2.8)},
 // 망치는 네 박마다 번갈아 내려온다
 upd(dt){const me=X.me;this.hc=(this.hc||0)+dt*G.foeT*DIFF[G.df].slow;for(const[i,h]of this.hm.entries()){const d=Math.abs(me.pos.z-h.p.z);if(d>22){h.m.position.y=2.7;continue}const T=1.632,q=(this.hc+i*.408)%T,y=q<.9?2.7*Math.min(1,q/.55):q<1.06?2.7*(1-((q-.9)/.16)**2):0;if(q<h.q){h.w=0}h.q=q;if(!h.w&&q>.1&&q<.4&&d<16){h.w=1;X.fx.warn('line',h.p.clone().add(V(0,0,1.35)),Math.PI,3,2.7,1.06-q)}if(q>=1.06&&h.w==1){h.w=2;const n=d<9;if(n){S.slam(1);shake(d<5?.35:.15)}X.fx.dust(h.p,14,1.6);X.fx.ring(h.p,2.4,'#ffd08a',.3);X.fx.rocks(h.p,6,'#9a8f86',5,.18);if(Math.abs(me.pos.x-h.p.x)<1.75&&d<1.55)hurt(h.p);for(const f of X.foes)if(f.on&&Math.abs(f.pos.x-h.p.x)<1.6&&Math.abs(f.pos.z-h.p.z)<1.4)f.take(40,0,3,8)}h.m.position.y=y;h.m.visible=h.p.z<me.pos.z+(y>1?.2:3); // 영웅과 카메라 사이로 온 것은 숨긴다
   // 내려와 있는 망치는 지나갈 수 없다
   if(y<1.4&&me.st!='skill'&&me.st!='ult'){const dx=me.pos.x-h.p.x,dz=me.pos.z-h.p.z;if(Math.abs(dx)<1.9&&Math.abs(dz)<1.65){if(1.9-Math.abs(dx)<1.65-Math.abs(dz))me.pos.x=h.p.x+Math.sign(dx||-h.s)*1.9;else me.pos.z=h.p.z+Math.sign(dz||1)*1.65}}}},
 warm(){flame(V(0,0,-6))},
 walk(u,dt,once){const me=X.me;
  if(u>HAM[0]-7&&u<HAM[3])once('ham',()=>say('망치가 쿵! 올라갈 때 옆으로 지나가요',3));
  if(u>RUN[0]-4&&u<RUN[1]&&rN<16){once('rush',()=>say('불똥이 떼가 달려와요! 앞줄을 쳐서 한꺼번에 펑!',3));if((rT-=dt)<=0){rT=1.35;const n=3+(rN>5);for(let i=0;i<n;i++){const z=me.pos.z-15-rnd(0,2.6),m=new Mob(cx(z)+(i-(n-1)/2)*1.35,z,'rush',.8);m.spd=8+rnd(0,1);X.foes.push(m);rN++}}}
  if(u>this.mid+1)once('in',()=>{shout('대장간 안으로','#ffb35a')})}});
