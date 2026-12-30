// 7번 스테이지 「천둥 하늘길」: 구름 바다 위 옥돌 다리 → 하늘 누각 → 마루의 너른 마당. 따라오는 번개를 몬스터에게 끌고 간다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd,calm} from '../state.js';import {S} from '../sound.js';import {ST,cx,hw,lim} from '../level.js';import {say,shout,num,boom,hurt,shake} from '../combat.js';import {reg,aiming,mkDrop,jarHit} from '../mobs.js';import {dash,leap,blast,blastSoon} from '../brains.js';
import {zoned,breath,room} from './zones.js';import {more} from './more.js';import {shadows,land,cloudMap,front,free,heap,gateMake,skyway,pad,puff,slab,hail,dragon,jadeBall} from '../nature7.js';import {Boss} from './s7boss.js';
// ---------- 도우미 ----------
// [모양, 빛깔] 여럿을 한 덩어리로
export const paint=(l,o)=>{const p=[],n=[],c=[],k=new THREE.Color;for(const[g,col]of l){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array);n.push(...q.attributes.normal.array);k.set(col);for(let i=0;i<q.attributes.position.count;i++)c.push(k.r,k.g,k.b)}const g=new THREE.BufferGeometry();for(const[a,v]of[['position',p],['normal',n],['color',c]])g.setAttribute(a,new THREE.Float32BufferAttribute(v,3));return new THREE.Mesh(g,new THREE.MeshLambertMaterial({vertexColors:true,...o}))};
// ---------- 번개 규칙: 주황 고리로 따라오다가 주황 바닥으로 굳고 0.55초 뒤에 떨어진다 ----------
const LOCK=.55;let aimG,aimM;
const mark=r=>{if(!aimG){const sh=new THREE.RingGeometry(.86,1,40).rotateX(-Math.PI/2).toNonIndexed(),p=[...sh.attributes.position.array];for(let i=0;i<4;i++){const a=i*Math.PI/2,c=Math.cos(a),s=Math.sin(a);for(const[x,z]of[[.5,0],[1.18,.16],[1.18,-.16]])p.push(x*c-z*s,0,x*s+z*c)}aimG=new THREE.BufferGeometry();aimG.setAttribute('position',new THREE.Float32BufferAttribute(p,3));aimM=new THREE.MeshBasicMaterial({color:0xff7a1e,transparent:true,opacity:.95,depthWrite:false,side:THREE.DoubleSide})}const m=new THREE.Mesh(aimG,aimM);m.scale.setScalar(r);m.renderOrder=3;m.position.y=.07;return m};
export function chase({T:TT=1.25,r=1.9,foes=45,lead=0,onLand}={}){const me=X.me,m=mark(r),c=me.pos.clone().addScaledVector(me.v,lead);c.y=0;X.scene.add(m);let t=0,w=null;S.charge(0);const end=()=>{X.scene.remove(m);for(const e of w||[])e.kill=1};
 X.haz.push({t:9,foe:1,run(dt){if(G.phase!='fight'&&!X.boss){end();return true}t+=dt;if(t<TT-LOCK){const q=me.pos.clone().addScaledVector(me.v,lead);q.y=0;c.lerp(q,1-Math.exp(-11*dt));lim(c,.2,true);m.position.set(c.x,.07,c.z);m.rotation.y+=dt*5;m.scale.setScalar(r*(1+.16*Math.sin(t*20)));if(Math.random()<.5)X.fx.p(c.x+rnd(-1,1)*r*.7,rnd(1.5,4),c.z+rnd(-1,1)*r*.7,0,-5,0,.35,.3,'#c8f6ff');return false}
  if(!w){m.visible=false;w=X.fx.warn('circle',c.clone(),0,r,0,TT-t);S.warn();X.fx.ring(c,r*1.5,'#ffffff',.2)}
  if(t<TT)return false;X.scene.remove(m);X.fx.bolt(c,13,'#fff27a',.3);X.fx.bolt(c,13,'#ffffff',.22);S.slam(2);S.crack();shake(.4);X.fx.crack(c,r*1.3,'#fff27a',1);X.fx.burst(V(c.x,.5,c.z),18,['#fff27a','#ffffff','#7fe6ff'],{sp:9});
  if(me.pos.distanceTo(c)<r+.1&&(me.y||0)<1.6)hurt(c);const n=blast(c,r+.35,foes,{up:9,kb:3,color:'#fff27a',fx:false});jarHit(c,r);if(n>=2&&foes)num(V(c.x,2.8,c.z),n+'마리 찌릿!','#fff27a',1.5);onLand?.(c);return true},kill:end})}
// ---------- 졸개 ----------
// 내리꽂기는 한 번에 둘까지. 번개 자리가 함께 보이게
const swoop=dash({reach:8,len:9,w:2,T:.8,sp:17,rest:1.35,open:.65});
reg('tbat',{m:'bat',hp:32,tint:new THREE.Color(.75,1.25,2),fly:1.35,cr:[.26,0,.86,-.06],think(m,dt,d,q){if(m.st=='go'&&m.t<=0&&X.foes.filter(f=>f.kind=='tbat'&&f.st=='aim').length>=2)m.t=rnd(.25,.5);swoop(m,dt,d,q)},tick(m){m.pitch=m.st=='rush'?.5:m.st=='aim'?-.45:0;if(m.st=='rush')X.fx.p(m.pos.x,m.y+.4,m.pos.z,0,0,0,.25,.45,'#8fd8ff')}});
// 구름양: 떠다니다가 찌릿. 치면 둘레가 함께 둥실 떠오른다
reg('sheep',{m:'sheep',hp:45,tint:'#ffffff',fly:.7,cr:[.24,0,.9,-.1],
 take(m,d){if(G.t-(m.pT??-9)>.9){m.pT=G.t;let n=0;for(const f of X.foes)if(f!==m&&f.on&&f.sz&&!f.big&&f.pos.distanceTo(m.pos)<3){f.vy=Math.max(f.vy,f.hvy?6.5:9);f.dz=Math.max(f.dz||0,.4);if(!f.hvy&&f.st=='aim'){f.st='go';f.t=rnd(.6,1.1);f.unwarn()}n++}X.fx.ring(m.pos,3,'#ffffff',.4);for(let i=0;i<10;i++){const a=i*.628;X.fx.p(m.pos.x+Math.cos(a),.4,m.pos.z+Math.sin(a),Math.cos(a)*3,rnd(2,5),Math.sin(a)*3,.6,.8,'#eaf6ff',3)}if(n)num(V(m.pos.x,2.4,m.pos.z),'둥실!','#bff0ff',1.25)}return d},
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*4);m.v.lerp(fwd(a+Math.sin(G.t*.7+m.ph)*1.2,d>2.4?3.3:.4),Math.min(1,dt*3));if(m.t<=0)if(d<2.6&&aiming()<(ST.cap||3)){m.st='aim';m.t=.95;m.at=m.pos.clone().setY(0);m.w=X.fx.warn('circle',m.at.clone(),0,2,0,.95)}else m.t=.25}
  else if(m.st=='aim'){m.v.multiplyScalar(.8);m.sqv+=dt*10;if(Math.random()<.5)X.fx.p(m.pos.x+rnd(-.8,.8),rnd(.2,1.4),m.pos.z+rnd(-.8,.8),0,.5,0,.2,.35,'#fff27a');if(m.t<=0){m.w=null;m.st='go';m.t=1.4*rnd(.85,1.15);m.open=.6;S.shoot();X.fx.ring(m.at,2.3,'#fff27a',.3);for(let i=0;i<4;i++)X.fx.bolt(m.at.clone().add(fwd(i*1.57+m.ph,1.2)),1.6,'#fff27a',.2);if(X.me.pos.distanceTo(m.at)<2.2)hurt(m.at)}}},
 tick(m){if(m.on){m.b.rotation.x*=.3;m.b.position.y+=Math.sin(G.t*2+m.ph)*.1}}});
// 북채원숭이: 북을 치는 동안 둘레 졸개가 빨라진다. 예고 시간은 그대로 둔다
reg('monkey',{m:'monkey',hp:58,tint:'#ffffff',cr:[.26,-.2,.86,-.16],
 think(m,dt,d,a){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*6);if(m.st=='go'){if(m.t<=0){if(d<5&&aiming()<(ST.cap||3)&&!X.foes.some(f=>f!==m&&f.on&&f.kind=='ttoad'&&f.st=='aim')){m.st='aim';m.t=1.2;m.at=m.pos.clone().setY(0);m.w=X.fx.warn('circle',m.at.clone(),0,3.4,0,1.2)}else{const q=d<3?a+Math.PI:a+rnd(-.6,.6);m.vy=5;m.v.copy(fwd(q,4.2));m.t=rnd(.5,.9)}}}
  else if(m.t<=0){m.w=null;m.st='go';m.t=2.2*rnd(.85,1.15);m.open=1;m.sqv+=9;boom(m.at.clone(),2.9,.5);if(X.me.pos.distanceTo(m.at)<3.5)hurt(m.at)}},
 tick(m,dt){if(!m.on)return;m.dt_=(m.dt_||0)-dt;if(m.dt_<=0){m.dt_=.408;m.sqv-=m.st=='aim'?6:3;if(m.pos.distanceTo(X.me.pos)<12){X.fx.ring(m.pos,m.st=='aim'?3:1.6,'#ffe36b',.35)}}
  for(const f of X.foes)if(f!==m&&f.on&&f.K&&f.kind!='monkey'&&f.st=='go'&&!f.dz&&f.pos.distanceTo(m.pos)<6.5&&f.hT!==G.t){f.hT=G.t;f.t-=dt*.2;f.pos.addScaledVector(f.v,dt*.2);if(Math.random()<.06)X.fx.p(f.pos.x,f.y+f.sz*1.1,f.pos.z,0,1.6,0,.5,.35,'#ffe36b',-1)}}});
// 천둥 두꺼비: 뛰어 찍은 자리에 번개가 한 번 더 떨어진다. 맞느라 예고가 늦으면 거두고 다시 한다. 뛰는 높이는 그림에만 준다(몸을 띄우면 움직임이 멈춘다)
// 뛰다가 맞거나 떠오르면 그만두고 예고도 거둔다. 그대로 두면 풀리는 순간 도착점으로 건너뛴다
const halt=m=>{if(m.w)m.w0=m.w;if(m.on&&m.st=='jump'&&(m.dz>0||m.y>.05)){for(const e of m.w0||[])e.kill=1;m.w0=null;m.st='go';m.t=.8}};
const toadLeap=leap({far:6,T:1.2,air:.45,h:0,r:2.6,rest:1.5,on(m){const c=m.pos.clone();c.y=0;blastSoon(c,2.2,1,{foes:0,k:.3,on:()=>{X.fx.bolt(c,12,'#fff27a',.3);S.crack();for(const f of X.foes)if(f.on&&f!==m&&f!==X.boss&&f.pos.distanceTo(c)<2.3+f.r)f.take(45,dirTo(c,f.pos),3,9)}})}});
reg('ttoad',{m:'toad',hp:135,tint:new THREE.Color(1.9,1.45,.45),heavy:1,cr:[.34,.26,.72,.05],think(m,dt,d,q){if(m.st=='aim'&&m.t<-.1){m.unwarn();m.st='go';m.t=.4;return}toadLeap(m,dt,d,q)},tick(m){halt(m);if(m.on&&m.st=='jump')m.b.position.y+=Math.sin(clamp(1-m.t/.45,0,1)*Math.PI)*3/m.sz}});
// ---------- 장소 ----------
const FALL=[63,86],PAD=[[108.5,115],[116.5,123]];let sT=0,edge=0,pushT=0,ride=null,flT=3;
const NOISE='float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}float fb(vec2 p){return n(p)*.55+n(p*2.1+7.)*.28+n(p*4.3+3.)*.17;}';
more(7);
export default zoned({no:7,name:'천둥 하늘길',bgm:'bgm7',files:['bat','sheep','monkey','toad','dragon','dragonb','rock','jar','gate'],par:300,cap:3,
 curve:u=>3*Math.sin(u/17+1.4)+.7*Math.sin(u/7.4),door:155.5,spring:149,mid:88,midGate:false,springColor:0xbff6ff,
 zones:[
 {a:13,b:28,w:5.6,n:'구름 다리',
  waves:[[['tbat',4,1,'front']],[['tbat',4,1,'back'],['sheep',4,1.15,'blob']],[['sheep',4,1.15,'ring'],['tbat',5,1,'sides']]]},
 {a:46,b:62,w:6,n:'옥돌 너른터',
  md:{top:0x3a70c0,mid:0xffd8a8,bot:0xfff0c8,fog:0x87cce2,sun:0xffefcc,si:3.08,hs:0xbde5ff,hg:0x7fc3ce},waves:[[['monkey',1,1.3,'back'],['tbat',6,1,'front']],[['sheep',5,1.15,'front'],['mdrum',1,1.3,'back']],[['ttoad',1,1.5,'back'],['tbat',5,1,'ring'],['monkey',1,1.3,'blob']]],
  hard:[[['monkey',2,1.3,'back'],['tbat',6,1,'front']],[['sheep',5,1.15,'front'],['mdrum',2,1.3,'back']],[['ttoad',2,1.5,'sides'],['tbat',4,1,'ring'],['monkey',1,1.3,'back']]],
  haz:[['roll',{gap:5.5,look:jadeBall,w:1.8,sp:8.5,T:1.15,from:'front',len:16,col:'#a9e6cf'}]],gift:1},
 {a:92,b:107,w:6,n:'하늘 누각',
  md:{top:0x274973,mid:0x709db1,bot:0xf7dbb7,fog:0xe0c3bc,sun:0xffebdf,si:3.03,hs:0xbedaff,hg:0x89accc},waves:[[['ttoad',2,1.5,'sides'],['rain',3,1.15,'back']],[['mdrum',2,1.3,'back'],['rain',4,1.15,'ring']],[['rain',3,1.15,'sides'],['ttoad',1,1.5,'blob'],['mdrum',1,1.3,'back'],['sheep',2,1.15,'front']]],
  hard:[[['ttoad',2,1.5,'sides'],['rain',4,1.15,'back']],[['mdrum',2,1.3,'back'],['monkey',1,1.3,'blob'],['rain',3,1.15,'sides']],[['rain',4,1.15,'ring'],['ttoad',2,1.5,'sides'],['mdrum',1,1.3,'back']]],
  haz:[[breath({mouth:dragon,mode:'sweep',w:1.7,len:8}),{gap:5.5}]]},
 {a:127,b:143,w:6.2,n:'천둥 마당',
  md:{top:0x080c28,mid:0x1c2a60,bot:0x5a70b8,fog:0x385d8e,sun:0xe3efff,si:2.94,hs:0xc2ddff,hg:0x4a6890},waves:[[['tbat',5,1,'lanes'],['sheep',4,1.15,'front']],[['ttoad',2,1.55,'back'],['monkey',2,1.3,'sides'],['tbat',4,1,'front']],[['ttoad',1,1.55,'back'],['mdrum',1,1.3,'back'],['tbat',5,1,'ring'],['sheep',3,1.15,'front']]],
  hard:[[['tbat',6,1,'lanes'],['rain',2,1.15,'back']],[['ttoad',2,1.55,'back'],['mdrum',2,1.3,'sides'],['tbat',4,1,'front']],[['ttoad',2,1.55,'back'],['monkey',1,1.3,'back'],['rain',3,1.15,'ring'],['tbat',4,1,'sides']]],
  haz:[['fall',{gap:6.5,look:hail,r:1.3,T:1.2,col:'#cfeaff'}]],gift:1}],
 jars:[[8,1],[32,-1],[36,1],[41,-1],[88.5,-1],[89,1],[125,1],[146,-1],[146.8,-1],[152,1]],
 look:{a:{earth:{floor:{a:'7jade',b:'7rain',m:8.8,amt:-.08,bump:.68,calm:.33},side:{a:'7rain',m:6,bump:1,uvm:4}},form:'cliff',mist:'foam',top:0x347bbc,mid:0x7fc9dc,bot:0x94d5fc,fog:0x92ccef,sun:0xffefcf,si:3.16,hs:0xb7e4ff,hg:0x73bbe1,hi:1.86,near:21,far:51},
  b:{earth:{floor:{a:'7jade',b:'7rain',m:8.8,amt:-.08,bump:.68,calm:.33},side:{a:'7rain',m:5.5,bump:1.1,uvm:4}},form:'cliff',mist:'spark',top:0x112753,mid:0x466788,bot:0xa4cbe6,fog:0x77aedc,sun:0xfff4e6,si:3.06,hs:0xb8daff,hg:0x75afcb,hi:1.96,near:22,far:54}},
 heap,gateMake,free,land,
 dress(W){skyway(W);
  // 발아래 구름 바다. 먼 번개가 속에서 번쩍인다
  this.sea=new THREE.Mesh(new THREE.PlaneGeometry(150,150).rotateX(-Math.PI/2),new THREE.ShaderMaterial({fog:false,uniforms:{t:{value:0},f:{value:new THREE.Color},k:{value:0},fl:{value:0},fp:{value:new THREE.Vector2}},vertexShader:'varying vec3 w;varying float d;void main(){vec4 q=modelMatrix*vec4(position,1.);w=q.xyz;vec4 m=viewMatrix*q;d=-m.z;gl_Position=projectionMatrix*m;}',fragmentShader:'uniform float t,k,fl;uniform vec3 f;uniform vec2 fp;varying vec3 w;varying float d;'+NOISE+'void main(){vec2 p=w.xz*.13+vec2(t*.03,t*.05);float a=fb(p+fb(p*1.7)*.6),b=fb(p+vec2(.12,.16)+fb(p*1.7)*.6);float l=clamp((a-b)*4.+.55,0.,1.);vec3 lo=mix(vec3(.092,.438,.873),vec3(.073,.15,.29),k),hi=mix(vec3(1.,.97,.9),vec3(.62,.72,.98),k);vec3 c=mix(lo,hi,smoothstep(.25,.75,a)*.6+l*.4);c+=vec3(1.,.95,.6)*fl*smoothstep(16.,0.,length(w.xz-fp))*(.4+a);gl_FragColor=vec4(mix(c,mix(f,vec3(.37,.60,.79),k),smoothstep(30.,72.,d)),1.);\n#include <colorspace_fragment>\n}'}));this.sea.frustumCulled=false;this.sea.renderOrder=-1;W.s.add(this.sea);
  // 뒤에서부터 길을 덮어 오는 구름
  const p=[],q=[],ix=[];let r=0;for(let u=FALL[0]-9;u<=FALL[1]+3;u+=1,r++)for(let j=0;j<=8;j++){p.push(cx(-u)+(j/4-1)*(hw(-u)+1.1),.09,-u);q.push(u,j/4-1);if(u<FALL[1]+3&&j<8){const a=r*9+j;ix.push(a,a+1,a+9,a+1,a+10,a+9)}}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('q',new THREE.Float32BufferAttribute(q,2));g.setIndex(ix);
  this.cv=new THREE.Mesh(g,new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,uniforms:{t:{value:0},e:{value:0},puff:{value:cloudMap()}},vertexShader:'attribute vec2 q;varying vec2 v;varying vec3 w;void main(){v=q;w=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform sampler2D puff;uniform float t,e;varying vec2 v;varying vec3 w;'+NOISE+'void main(){float a=fb(w.xz*.8+vec2(0.,t*1.2));float g=e-v.x+(a-.5)*3.;if(g<0.)discard;float b=fb(w.xz*.45+vec2(t*.18,t*.68));vec3 c=mix(vec3(.085,.23,.41),vec3(.64,.82,.99),smoothstep(.22,.78,a*.58+b*.56));vec4 p=texture2D(puff,vec2(.5+v.y*.48,fract(v.x*.28-t*.23+a*.12)*.5+.5));vec4 q=texture2D(puff,vec2(.5-v.y*.47,fract(v.x*.28-t*.23+b*.14+.52)*.5+.5));c=mix(c*.74,p.rgb*vec3(.89,.95,1.),p.a*.91);c=mix(c,q.rgb*vec3(.86,.94,1.),q.a*.78);c=mix(vec3(.81,.94,1.),c,smoothstep(0.,.57,g));gl_FragColor=vec4(c,smoothstep(0.,.35,g)*.97);\n#include <colorspace_fragment>\n}'}));this.cv.renderOrder=2;this.cv.frustumCulled=false;this.cv.visible=false;W.s.add(this.cv);
  // 들썩이다가 구름에 밀려 튀어 오르는 옥돌 조각
  const pieces=[slab(0),slab(1)];this.sl=Array.from({length:22},(_,i)=>{const u=FALL[0]+1+i*1.02,m=pieces[i%2].clone();m.position.set(cx(-u)+[-.72,.5,-.15,.78,-.45,.2][i%6]*(hw(-u)-.6),-.3,-u);m.visible=false;W.s.add(m);return{m,u,x:m.position.x,y:-.3,vy:0,go:0}});
  // 바람에 떠오르는 발판 둘
  this.pd=PAD.map(([a,b])=>{const m=pad();const c=puff();c.scale.setScalar(.62);c.position.y=.026;const g=new THREE.Group();g.add(m,c);m.castShadow=true;g.position.set(cx(-a),0,-a);W.s.add(g);return{g,c,a,b}})},
 tick(W,dt,t){shadows();front.value=edge;if(X.boss)for(const m of W.rings)m.material.opacity*=.18;const p=W.sky.position,u=this.sea.material.uniforms;this.sea.position.set(p.x,-5.4,p.z-30);u.t.value=t;u.f.value.copy(W.top.fog.color);u.k.value=W.k;u.fl.value*=Math.exp(-dt*6);if((flT-=dt)<0){flT=rnd(2.5,6);u.fp.value.set(p.x+rnd(-26,26),p.z-rnd(14,42));W.flashSkip=!W.flashSkip;u.fl.value=W.flashSkip?W.k*(calm.on?.034:.19):0;
    W.distant.position.set(p.x+Math.sign(u.fp.value.x-p.x)*10,u.k.value-1,u.fp.value.y)}
  W.distant.visible=u.fl.value>.015;W.distant.material.opacity=u.fl.value*1.28;
  this.cv.material.uniforms.t.value=t;this.cv.material.uniforms.e.value=edge;this.cv.visible=edge>FALL[0]-8&&-p.z<FALL[1]+16},
 kinds:['tbat','sheep','monkey','ttoad','rain','mdrum'],
 boss:()=>new Boss,bossName:['하늘을 지키는 큰 용','마루'],wonSay:'마루가 친구가 됐어요',bossSay:'따라오는 번개를 마루에게 끌고 가요',
 reset(){for(const q of this.sl){q.go=0;q.m.visible=false}sT=2.2;edge=0;pushT=0;ride=null;for(const q of this.pd)q.g.position.set(cx(-q.a),0,-q.a)},
 enter(i){sT=i?2:1.4;if(i==0)say('번개가 따라와요! 몬스터 쪽으로 달리다 피해요',3.4);if(i==1)say('북 치는 원숭이부터 잡아요! 적이 빨라져요',2.8)},
 upd(dt){const me=X.me;
  if(G.phase=='fight'&&G.left>0&&X.foes.some(f=>f.on)&&(sT-=dt)<=0&&room()){sT=[4.2,5.6,5.6,4.4][G.zone];chase();if(G.zone==3)X.haz.push({t:.612,foe:1,f(){if(G.phase=='fight'&&room())chase({lead:.35})}})}
  for(const q of this.pd){const near=Math.abs(me.pos.z+q.a)<20||ride?.q===q;q.g.visible=near||Math.abs(me.pos.z+q.a)<45;if(ride?.q!==q){q.g.position.y=.05+Math.sin(G.t*2.4+q.a)*.05;if(near&&Math.random()<.5){const a=rnd(0,6.28);X.fx.p(q.g.position.x+Math.cos(a)*1.5,.2,q.g.position.z+Math.sin(a)*1.5,-Math.sin(a)*1.6,4,Math.cos(a)*1.6,.6,.35,'#dffcff',-1)}}}
  if(ride){const q=ride.q;ride.t+=dt;const T=1.1,k=clamp(ride.t/T,0,1),e=k*k*(3-2*k),z=-(q.a+(q.b-q.a)*e),y=Math.sin(Math.min(1,k*1.02)*Math.PI)*3.5;q.g.position.set(cx(z),.05+y,z);if(me.st=='skill'||me.st=='ult'){ride.off=1}if(!ride.off){me.pos.x+=(cx(z)-me.pos.x)*Math.min(1,dt*9);me.pos.z=z;me.y=y+.3;me.v.multiplyScalar(.7)}for(let i=0;i<2;i++)X.fx.p(q.g.position.x+rnd(-1.2,1.2),y*rnd(0,1),z+rnd(-1,1),0,6,0,.4,.4,'#eaffff',-1);if(k>=1){if(!ride.off){me.y=0;blast(me.pos.clone(),2.6,14,{up:8,kb:4,color:'#bff6ff'})}q.done=G.t;ride=null}}
  else for(const q of this.pd)if(Math.abs(q.g.position.z+q.b)<.6&&G.t-q.done>1.2&&me.pos.distanceTo(q.g.position)>5)q.g.position.set(cx(-q.a),0,-q.a)},
 // 다리 조각: 구름이 다가오면 들썩이고, 닿으면 튀어 올랐다가 아래로 떨어진다
 slabs(dt){for(const[i,q]of this.sl.entries()){const m=q.m,g=q.u-edge;if(!edge||q.go>1.6||g>6){m.visible=false;continue}m.visible=true;if(g>.3){const k=clamp((6-g)/4,0,1),w=Math.abs(Math.sin(G.t*(9+i%3*2)+i));m.position.set(q.x,-.07+k*(.05+w*.2),-q.u);m.rotation.set(Math.sin(G.t*11+i)*.16*k,0,Math.cos(G.t*9+i*2)*.16*k)}else{if(!q.go){q.vy=rnd(5,7.5);q.y=.15}q.go+=dt;q.vy-=17*dt;q.y+=q.vy*dt;m.position.set(q.x+Math.sign(q.x-cx(-q.u)||1)*q.go*2.4,q.y,-q.u+q.go*1.5);m.rotation.x+=dt*(5+i%3);m.rotation.z+=dt*4}}},
 warm(){chase();this.cv.visible=true;blastSoon(V(0,0,-5),1,1)},
 walk(u,dt,once){const me=X.me;if(u<FALL[1]+12)this.slabs(dt);
  if(u>FALL[0]&&u<FALL[1]+2){once('fall',()=>{edge=u-4.5;S.rock(2);shout('다리가 흩어져요!','#bff6ff');say('구름이 밀어 줘요! 앞으로 달려요',2.6)});if(edge<FALL[1]){edge=Math.min(FALL[1],Math.max(edge,u-3.5)+4.7*dt);const z=-edge;for(let i=0;i<2;i++)X.fx.p(cx(z)+rnd(-1,1)*hw(z),rnd(.1,.6),z+rnd(-.6,.6),0,rnd(1,3),-1,.7,1.1,'#ffffff',1);if(Math.random()<.16)X.fx.rocks(V(cx(z)+rnd(-1,1)*hw(z),.2,z-.6),2,'#a9e6cf',3,.22)}
   if(u<edge+1.1&&me.st!='skill'&&me.st!='ult'){me.pos.z-=Math.min(9,5+(edge-u)*3)*dt;if((pushT-=dt)<=0){pushT=.7;S.wind(0);num(V(me.pos.x,2.4,me.pos.z),'훅!','#dffcff',1.3);X.fx.ring(me.pos,1.8,'#ffffff',.35)}}}
  if(u>PAD[0][0]-5&&u<PAD[1][1]){once('pad',()=>say('바람 발판에 올라타면 하늘로 두둥실!',3));if(!ride)for(const q of this.pd)if(Math.abs(me.pos.z+q.a)<1.1&&Math.abs(me.pos.x-q.g.position.x)<1.5&&Math.abs(q.g.position.z+q.a)<.2&&me.st!='skill'){ride={q,t:0};S.wind(2);num(V(me.pos.x,2.6,me.pos.z),'두둥실!','#dffcff',1.4);for(let i=1;i<4;i++){const z=-(q.a+(q.b-q.a)*i/3.4);X.drops.push(mkDrop(V(cx(z)+(i%2?.8:-.8),0,z),i==2&&me.hp<4?'heart':'star'))}break}}
  if(u>this.mid+1)once('in',()=>shout('하늘 누각으로','#ffe38a'))}});
