// 5번 스테이지 「도깨비 장터」: 도깨비불 고갯길 → 등불 장터 → 뚝딱이의 씨름판. 떨어진 방망이를 주워 "뚝딱!" 한 방으로 모아 터뜨린다
import * as THREE from 'three';import {coverHero} from '../fx.js';
import {G,X,V,rnd,clamp,dirTo,fwd,angd} from '../state.js';import {S} from '../sound.js';import {ST,cx,hw,lim} from '../level.js';import {say,shout,num,boom,hurt,shake,flash,target,crowd} from '../combat.js';import {Mob,reg,aiming,shoot,parry,mkDrop} from '../mobs.js';import {hop,dash,leap,blast} from '../brains.js';
import {zoned,breath,geyser} from './zones.js';import {more} from './more.js';import * as P from './props.js';import {Boss} from './s5boss.js';
// ---------- 빛깔을 입힌 덩어리 ----------
const lam=(c,o)=>new THREE.MeshLambertMaterial({color:c,...o});
// [모양, 빛깔] 여럿을 한 덩어리로
export const paint=(l,o)=>{const p=[],n=[],c=[],k=new THREE.Color;for(const[g,col]of l){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array);n.push(...q.attributes.normal.array);k.set(col);for(let i=0;i<q.attributes.position.count;i++)c.push(k.r,k.g,k.b)}const g=new THREE.BufferGeometry();for(const[a,v]of[['position',p],['normal',n],['color',c]])g.setAttribute(a,new THREE.Float32BufferAttribute(v,3));return new THREE.Mesh(g,new THREE.MeshLambertMaterial({vertexColors:true,...o}))};
const box=(w,h,d,x=0,y=0,z=0)=>new THREE.BoxGeometry(w,h,d).translate(x,y,z),cyl=(a,b,h,x=0,y=0,z=0,n=8)=>new THREE.CylinderGeometry(a,b,h,n).translate(x,y,z);
// 도깨비방망이. 손잡이 끝이 0, 길이 1.5쯤
let clubM;export const club=(s=1)=>{if(!clubM){const l=[[new THREE.LatheGeometry([[0,0],[.1,.0],[.12,.06],[.07,.12],[.08,.45],[.2,.75],[.3,1.12],[.27,1.38],[.12,1.5],[0,1.52]].map(q=>new THREE.Vector2(...q)),10),'#b9702f'],[new THREE.TorusGeometry(.085,.03,6,10).rotateX(Math.PI/2).translate(0,.42,0),'#e8b23a']];for(let i=0;i<11;i++){const y=.72+(i%3)*.27,a=i*2.4,r=[.2,.28,.27][i%3];l.push([new THREE.SphereGeometry(.075,6,5).translate(Math.cos(a)*r,y,Math.sin(a)*r),'#ffd45a'])}clubM=paint(l,{emissive:0x4a2a08})}const g=new THREE.Group(),m=clubM.clone();m.castShadow=true;g.add(m);g.scale.setScalar(s);return g};
// ---------- 방망이 규칙 ----------
const HOLD=5;let lie=[],have=0,hold=null,ring=null,did=0,first=0,cool=0,big=[];
export function dropClub(p){const m=club(.95),g=new THREE.Group();m.rotation.z=.5;g.add(m);g.position.set(p.x,.3,p.z);lim(g.position,.8);X.scene.add(g);const o={g,t:0,vy:7,y:.3,first:first<2,pr:{p:g.position,m:g,on:false}};first=2;X.props.push(o.pr);lie.push(o);X.fx.ring(p,1.6,'#ffd45a',.4);cool=4}
// 장치 목록에 함께 넣어 두어 판을 그만둘 때 바탕이 치운다
const unlie=o=>{X.scene.remove(o.g);X.props=X.props.filter(q=>q!==o.pr);lie=lie.filter(q=>q!==o)};
export const tidy=()=>{for(const o of[...lie])unlie(o);letGo()};
const drop1=m=>{if(X.boss?.st=='tame')return;if(!first||cool<=0&&!lie.length&&!have&&Math.random()<.45)dropClub(m.pos)};
function pickUp(){have=HOLD;if(!hold){hold=club(.8);ring=new THREE.Mesh(new THREE.PlaneGeometry(1.7,1.7),new THREE.ShaderMaterial({transparent:true,depthWrite:false,depthTest:false,uniforms:{k:{value:1}},vertexShader:'varying vec2 v;void main(){v=uv-.5;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform float k;varying vec2 v;void main(){float r=length(v),a=atan(v.x,v.y)/6.2832;a=a<0.?a+1.:a;float o=smoothstep(.36,.38,r)*smoothstep(.48,.46,r);gl_FragColor=vec4(mix(vec3(.1,.08,.2),vec3(1.,.84,.3),step(a,k)),o*(a<k?1.:.55));}'}));ring.renderOrder=9}
 X.scene.add(hold,ring);X.props=X.props.filter(o=>!o.held).concat({p:hold.position,m:hold,on:false,held:1},{p:ring.position,m:ring,on:false,held:1});S.ready();num(V(X.me.pos.x,2.8,X.me.pos.z),'방망이!','#ffd45a',1.35);X.fx.ring(X.me.pos,2.4,'#ffd45a',.35)}
const letGo=()=>{have=0;if(hold){X.scene.remove(hold);X.scene.remove(ring);X.props=X.props.filter(o=>!o.held)}};
// 하늘에서 커다란 방망이가 떨어진다
export function bang(c){letGo();const m=club(4.4);m.position.set(c.x+2.6,7,c.z+1);m.rotation.z=.4;X.scene.add(m);big.push(m);S.whoosh();const T=.16;let t=0;X.haz.push({t:9,run(dt){t+=dt;const u=Math.min(1,t/T);m.rotation.z=.4+1.25*u*u;m.position.y=7-6.5*u*u;if(t>=T&&!m.hit){m.hit=1;blast(c,4.5,36,{up:10,kb:4,color:'#ffd45a'});S.slam(3);S.crack();shake(.7);flash('#ffe9a0',.22);G.fk=1;num(V(c.x,2.8,c.z),'뚝딱!','#ffd45a',2);X.fx.crack(c,4.6,'#ffd45a',1.2);X.fx.burst(V(c.x,.6,c.z),34,['#ffd45a','#fff4c0','#ff9a3a'],{sp:13,size:.45});for(let i=0;i<3;i++)X.fx.ring(c,3+i*1.6,'#ffd45a',.35+i*.1)}if(t>T+.5)m.scale.setScalar(4.4*Math.max(.01,1-(t-T-.5)*5));if(t<T+.7)return false;X.scene.remove(m);big.splice(big.indexOf(m),1);return true},kill(){X.scene.remove(m)}})}
function clubs(dt){const me=X.me;cool-=dt;for(let i=lie.length-1;i>=0;i--){const o=lie[i];o.t+=dt;o.vy-=20*dt;o.y=Math.max(.3,o.y+o.vy*dt);const q=o.g.position,l=Math.hypot(q.x-me.pos.x,q.z-me.pos.z);o.g.rotation.y+=dt*3;q.y=o.y+Math.sin(o.t*4)*.08;if(Math.random()<.35)X.fx.p(q.x+rnd(-.5,.5),q.y+rnd(0,1.2),q.z+rnd(-.5,.5),0,1.2,0,.4,.3,'#ffe38a');if(o.t>.4&&l<3){const k=Math.min(1,dt*6);q.x+=(me.pos.x-q.x)*k;q.z+=(me.pos.z-q.z)*k}if(o.t>.4&&l<1){unlie(o);pickUp()}else if(o.t>14&&!o.first)unlie(o)}
 const act=(me.st=='atk'||me.st=='slam')&&me.did;if(act&&!did&&me.k=='cho')parry(me.pos.clone().add(fwd(me.yaw,1)),2);
 if(have>0){have-=dt;const y=me.pos.y+me.y+2.55;hold.position.set(me.pos.x,y-.55,me.pos.z);hold.rotation.y+=dt*(have<1.5?14:6);ring.position.set(me.pos.x,y,me.pos.z);ring.quaternion.copy(X.cam.quaternion);ring.material.uniforms.k.value=have/HOLD;
  // 다음 기본 공격이 맞는 순간. 둘레에 몬스터가 없으면 아껴 둔다
  if(act&&!did){const t=me.k=='cho'?crowd(9)||target(9):target(6);if(t)bang(V(t.pos.x,0,t.pos.z))}else if(have<=0)letGo()}did=act}
// ---------- 졸개 ----------
// 공격하다 떠오르거나 세게 맞으면 그만두고 예고도 거둔다. 바탕은 떠 있는 동안 생각을 멈추므로 그대로 두면 내려와서 예고 없이 때린다
const drop0=m=>{if(m.w)m.w0=m.w;if(m.on&&m.st!='go'&&m.st!='rest'&&(m.y>.05||m.t<-.1||m.dz>.15&&m.st!='aim')){for(const e of m.w0||[])e.kill=1;m.w=m.w0=null;m.st='go';m.t=rnd(.6,1);m.dive=1}};
const gobHop=hop({reach:2.4,r:1.6,T:.82,rest:1.15,jump:5.4,sp:5.4});
reg('gob',{m:'gob',hp:36,tint:'#ffffff',cr:[.24,-.2,.6,-.16],free:drop1,think(m,dt,d,a){if(m.st=='go'&&m.t<=0&&d>3.2&&Math.random()<.35){m.yaw=a;m.vy=8.6;m.v.copy(fwd(a+rnd(-.4,.4),Math.min(5.4,d*1.1)));m.sqv+=7;m.t=rnd(.9,1.3);return}gobHop(m,dt,d,a)}});
const show=(m,o)=>{for(const q of m.mts){q.transparent=o<.98;q.opacity=o;q.depthWrite=o>.5;q.stencilWrite=q.transparent&&q.depthWrite}};
const hatDash=dash({reach:5.4,len:5,w:1.6,T:1,sp:15,rest:1.5,open:.8});
reg('hat',{m:'hat',hp:32,tint:'#ffffff',cr:[.24,.16,.5,-.12],free:drop1,init(m){m.op=1;for(const q of m.mts)Object.assign(q,coverHero)},think(m,dt,d,a){hatDash(m,dt,d,a);if(m.st=='go'&&d>2)m.v.lerp(fwd(a+Math.sin(G.t*.8+m.ph)*1.5,2.6),Math.min(1,dt*3))},
 tick(m,dt){drop0(m);const o=!m.on||m.st!='go'||m.open>0||m.flash>.1?1:.24;m.op+=(o-m.op)*Math.min(1,dt*(o==1?14:3));show(m,m.op);if(o<1&&Math.random()<.05)X.fx.p(m.pos.x+rnd(-.4,.4),rnd(.2,1),m.pos.z+rnd(-.4,.4),0,.8,0,.5,.3,'#9affb8')}});
// 외발도깨비: 뛰는 높이는 그림에만 준다(몸의 높이를 올리면 바탕이 공중으로 보고 움직임을 멈춘다).
const drumLeap=leap({far:6,T:.95,air:.5,h:0,r:2.5,rest:1.4});
reg('drum',{m:'drum',hp:64,tint:'#ffffff',cr:[.24,-.24,.7,-.14],free:drop1,think:drumLeap,tick(m){drop0(m);if(m.on&&m.st=='jump')m.b.position.y+=Math.sin(clamp(1-m.t/.5,0,1)*Math.PI)*3/m.sz;if(m.on&&m.y<.05&&m.st!='jump'){const q=Math.abs(Math.sin(G.t*(m.st=='aim'?14:6)+m.ph));m.b.position.y+=q*(m.st=='aim'?.1:.28);m.b.scale.y*=.94+q*.1}}});
// 엿장수: 가위로 두 번 자른다
const snip=(m,a)=>{X.fx.slash(m.pos,a,{r:3.3,color:'#ffb45a',ang:2.1,y:.7});S.slash(3);S.jar();m.sqv+=8;const me=X.me;if(m.pos.distanceTo(me.pos)<3.5&&Math.abs(angd(dirTo(m.pos,me.pos),a))<1.05)hurt(m.pos)};
reg('candy',{m:'candy',hp:92,tint:'#ffffff',heavy:1,cr:[.24,.26,.66,-.24],free:drop1,think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*4);if(d>2.6)m.v.lerp(fwd(a,2.5),Math.min(1,dt*5));if(m.t<=0&&d<3&&aiming()<Math.min(4,ST.cap)){m.st='aim';m.t=1.22;m.dir=a;m.w=X.fx.warn('fan',m.pos.clone(),a,3.3,0,1.22)}}
  else if(m.st=='aim'){m.yaw=m.dir;m.sqv-=dt*8;m.b.rotation.z+=Math.sin(G.t*30)*.05;if(m.t<=0){m.w=null;snip(m,m.dir);m.st='two';m.t=.408;m.w=X.fx.warn('fan',m.pos.clone(),m.dir,3.3,0,.408)}}
  else{m.yaw=m.dir;if(m.t<=0){m.w=null;snip(m,m.dir);m.st='go';m.t=1.7*rnd(.85,1.15);m.open=1.2}}},tick:drop0});
// ---------- 도깨비불 ----------
const fireG=new THREE.LatheGeometry([[0,-.26],[.2,-.18],[.27,0],[.2,.2],[.09,.4],[0,.62]].map(q=>new THREE.Vector2(...q)),9),fA=new THREE.MeshBasicMaterial({color:0x35d8ff}),fB=new THREE.MeshBasicMaterial({color:0xe8fff2}),fO=new THREE.MeshBasicMaterial({color:0x1a55c8,side:THREE.BackSide});
export const wispM=()=>{const g=new THREE.Group(),a=new THREE.Mesh(fireG,fA),b=new THREE.Mesh(fireG,fB),c=new THREE.Mesh(fireG,fO);b.scale.setScalar(.55);b.position.y=-.05;b.position.z=.16;c.scale.setScalar(1.2);g.add(a,b,c);g.scale.setScalar(1.1);return g};
export const wisp=(p,yaw,o={})=>{const s=shoot(V(p.x,.85,p.z),yaw,{mk:wispM,sp:7,life:3.4,dmg:15,...o});s.m.children[0].rotation.x=0;return s};
const LAMP=[63,84],PLANK=[109,113.5,118,122.5];let wT=0,lit=0,jy=0,jv=0,air=0;
// ---------- 장터 물건 ----------
const RED='#d8413a',BLU='#2f66b8',CRM='#ffeccb',WD='#8a5534',GLD='#ffc84a';
// 청사초롱: 위는 붉고 아래는 푸르다
const lantern=()=>paint([[cyl(.3,.3,.42,0,.72,0,10),'#ff5a40'],[cyl(.3,.3,.36,0,.33,0,10),'#3f86e8'],[cyl(.32,.32,.05,0,.95,0,10),GLD],[cyl(.32,.32,.05,0,.52,0,10),'#fff0c0'],[cyl(.32,.32,.05,0,.14,0,10),GLD],[cyl(.03,.03,.3,0,0,0,5),RED]],{emissive:0xffffff,emissiveIntensity:.0});
const post=()=>paint([[cyl(.07,.09,3.4,0,1.7,0,6),WD],[box(1.1,.09,.09,.45,3.3,0),WD]]);
const tent=(a,b)=>{const l=[];for(let i=0;i<8;i++){const g=new THREE.ConeGeometry(2.1,1.15,8,1,true,i/8*6.283,.7854);l.push([g.rotateY(.3927).translate(0,2.75,0),i%2?a:b]);l.push([new THREE.CylinderGeometry(2.08,2.08,.34,8,1,true,i/8*6.283,.7854).rotateY(.3927).translate(0,2.02,0),i%2?b:a])}for(const x of[-1.35,1.35])for(const z of[-1.35,1.35])l.push([cyl(.07,.08,2.2,x,1.1,z,6),WD]);l.push([box(2.6,.7,1,0,.45,.9),WD],[box(2.7,.08,1.1,0,.84,.9),'#c98a4e']);for(let i=0;i<5;i++)l.push([box(.36,.16,.7,-.95+i*.48,.96,.9),i%2?CRM:'#f2b25a']);l.push([new THREE.SphereGeometry(.16,8,6).translate(0,3.4,0),GLD]);return paint(l,{side:THREE.DoubleSide})};
const jarG=()=>paint([[new THREE.LatheGeometry([[0,0],[.3,0],[.52,.4],[.5,.72],[.3,.92],[.34,1]].map(q=>new THREE.Vector2(...q)),10),'#6a3a2a'],[cyl(.38,.4,.1,0,1.03,0,10),'#8a5038']]);
const kite=()=>paint([[box(1.1,1.4,.06,0,2.5,0),CRM],[new THREE.CylinderGeometry(.3,.3,.08,16).rotateX(Math.PI/2).translate(0,2.5,.02),RED],[box(1.12,.2,.07,0,3.1,0),BLU],[cyl(.05,.06,1.9,0,.95,0,6),WD]]);
more(5);
export default zoned({no:5,name:'도깨비 장터',bgm:'bgm5',files:['gob','hat','drum','candy','chief','pine','rock','jar','gate'],par:300,cap:4,
 curve:u=>2.7*Math.sin(u/14+.6)+.8*Math.sin(u/6.6+1),door:155.5,spring:149,mid:88,springColor:0xffd45a,
 zones:[
 {a:13,b:28,w:5.4,n:'도깨비불 고개',
  fl:{tex:'night',tint:0xb8ffd8,cover:.6},md:{fog:0x1f4060,mid:0x1a4066,bot:0x3f7a90,hs:0x90d8ff},waves:[[['gob',4,1.25,'front']],[['gob',5,1.25,'blob'],['hat',3,1.2,'back']],[['gob',5,1.25,'ring'],['hat',3,1.2,'sides'],['drum',1,1.3,'back']]],
  haz:[[breath({mouth:P.totem,col:['#d8ffff','#35c8ff'],w:1.7,len:7}),{gap:6}]]},
 {a:46,b:61,w:5.8,n:'장터 입구',
  fl:{tex:'path',tint:0x7f86d0,cover:.7},md:{top:0x101040,mid:0x4a3070,bot:0xc07060,fog:0x4a3464,sun:0xffd8b0,si:2.9,hs:0xffc8b0},waves:[[['drum',2,1.3,'back'],['gob',5,1.25,'front']],[['hat',5,1.2,'ring'],['gob',3,1.25,'front']],[['gobjar',3,1.25,'back'],['drum',1,1.3,'blob'],['gob',4,1.25,'front']]],
  hard:[[['drum',2,1.3,'back'],['gobjar',3,1.25,'sides'],['gob',2,1.25,'front']],[['hat',6,1.2,'ring'],['drum',1,1.3,'back']],[['candy',1,1.6,'back'],['gobjar',3,1.25,'sides'],['gob',4,1.25,'front']]],
  haz:[['roll',{gap:5.5,look:P.barrel,w:1.7,sp:8.5,T:1.15,from:'side',col:'#8a4a34'}]],gift:1},
 {a:92,b:106,w:5.9,n:'등불 골목',
  fl:{tex:'jade',tint:0x588890,cover:.78},md:{top:0x200c20,mid:0x6a2a40,bot:0xd06a40,fog:0x5c2a3c,sun:0xffe8d0,si:2.8,hs:0xe8c0d0,hg:0x906058},waves:[[['hat',4,1.2,'sides'],['dtrio',2,1.3,'back']],[['candy',2,1.6,'front'],['gobjar',4,1.25,'back']],[['dtrio',2,1.3,'sides'],['gobjar',3,1.25,'back'],['hat',3,1.2,'front']]],
  hard:[[['dtrio',3,1.3,'ring'],['hat',4,1.2,'back']],[['candy',2,1.6,'front'],['gobjar',4,1.25,'back'],['hat',2,1.2,'sides']],[['dtrio',2,1.3,'sides'],['candy',1,1.6,'blob'],['gobjar',4,1.25,'back']]],
  haz:[['fall',{gap:5,n:2,look:P.redlamp,r:1.35,T:1.15,col:'#ff7a50'}]]},
 {a:127,b:143,w:6.1,n:'씨름판 앞',
  fl:{tex:'sand',tint:new THREE.Color(.42,.78,2),cover:.85},md:{top:0x0c1038,mid:0x2a3a80,bot:0x7a80c0,fog:0x303c78,sun:0xfff0d0,si:3.1,hs:0xc0c8ff,hg:0x8a7058},waves:[[['gob',7,1.25,'blob'],['candy',1,1.6,'back']],[['candy',2,1.6,'sides'],['drum',2,1.3,'back'],['gob',4,1.25,'front']],[['dtrio',1,1.35,'back'],['candy',1,1.6,'blob'],['drum',2,1.3,'sides'],['gob',5,1.25,'front']]],
  hard:[[['gob',6,1.25,'blob'],['dtrio',2,1.35,'back']],[['candy',3,1.6,'ring'],['drum',2,1.3,'back'],['gob',2,1.25,'front']],[['dtrio',2,1.35,'back'],['candy',2,1.6,'sides'],['gobjar',3,1.25,'ring'],['gob',3,1.25,'front']]],
  haz:[['roll',{gap:7,look:P.barrel,w:1.8,sp:8.5,T:1.15,from:'front',len:16,col:'#8a4a34'}],[breath({mouth:P.totem,mode:'cross',col:['#d8ffff','#35c8ff'],w:1.7}),{gap:7}]],deco:P.edge(()=>P.flag('#2f66b8'),3.1,5.2,{off:.7,face:0}),gift:1}],
 jars:[[8,-1],[32,1],[37,-1],[42,1],[66,1],[78,-1],[88.5,1],[111,1],[120,-1],[146,1],[146.7,1],[152,-1]],
 look:{a:{heap:['#e8553d','#ffd95a','#5aa2dc','#f3ead2'],floor:'fest',side:'night',form:'hill',mist:'fire',top:0x0a1236,mid:0x1e2f6e,bot:0x5a5aa8,fog:0x27336e,sun:0xd8e2ff,si:2.7,hs:0x9fb4ff,hg:0x8a6a5a,hi:1.9,near:19,far:48,lamp:10},
  b:{heap:['#e8553d','#ffd95a','#5aa2dc','#f3ead2'],floor:'fest',side:'night',form:'hill',mist:'ember',top:0x160c34,mid:0x40235e,bot:0x7a4068,fog:0x3c2450,sun:0xffd8b0,si:2.7,hs:0xb8a8ff,hg:0xa86a48,hi:2,near:18,far:46,lamp:18}},
 dress(W){const pn=[],ps=[],ln=[],t1=[],t2=[],jr=[],kt=[],gl=[];
  W.rows(-14,this.mid-4,4.4,(i,u,sd,a,b)=>{pn.push({u:u+b*2,x:cx(-u)+sd*(hw(-u)+3+a*5),y:.4,s:.8+b*.6,r:a*6})});
  const lamp=(u,sd,s=1)=>{const x=cx(-u)+sd*(hw(-u)+.75);ps.push({u,x,y:0,s:1,r:sd>0?Math.PI:0});ln.push({u,x:x-sd*.85,y:2.25,s,r:u});gl.push([x-sd*.85,2.75,-u])};
  for(let u=-8,i=0;u<62;u+=9,i++)lamp(u,i%2?1:-1);for(let u=86,i=0;u<152;u+=5,i++)lamp(u,i%2?1:-1);
  W.rows(37,153,7.6,(i,u,sd,a,b)=>{if(u>61&&u<86)return;if((i+(sd>0))%2)(b>.5?t1:t2).push({u:u+a*2,x:cx(-u)+sd*(hw(-u)+3.4),y:0,s:.95+a*.15,r:sd>0?-Math.PI/2+.25:Math.PI/2-.25});else{for(let k=0;k<3;k++)jr.push({u:u+k*.9+a,x:cx(-u)+sd*(hw(-u)+1.2+(k%2)*.7),y:0,s:.7+((k*7+i)%3)*.18,r:k});if(b>.45)kt.push({u,x:cx(-u)+sd*(hw(-u)+2.3),y:0,s:1,r:sd>0?-.5:.5})}});
  W.round(14,(i,u,x,a,b)=>{const c=Math.atan2(-x,-(-u+W.BU||0));i%3==0?t1.push({u,x:x*1.12,y:0,s:1.05,r:Math.atan2(-x,u-167)}):i%3==1?(ps.push({u,x,y:0,s:1.1,r:Math.atan2(-x,u-167)-Math.PI/2}),ln.push({u:u-Math.sign(u-167)*.4,x:x*.94,y:2.5,s:1.2,r:i}),gl.push([x*.94,3,-u])):jr.push({u,x,y:0,s:1.2+a*.4,r:b*6})});
  W.put('pine',5.4,pn,{color:0x7f9ad8});W.put(post(),3.4,ps);const L=lantern();L.material=new THREE.MeshBasicMaterial({vertexColors:true});W.put(L,1.05,ln);W.put(tent(RED,CRM),3.6,t1);W.put(tent(BLU,CRM),3.6,t2);W.put(jarG(),1,jr);W.put(kite(),3.2,kt);W.glow(gl,0xffa04a);
  // 길에서 켜는 등 여섯: 꺼져 있다가 도깨비불을 되돌리면 켜진다
  this.lp=[...Array(6)].map((_,i)=>{const u=LAMP[0]+2+i*3.6,sd=i%2?1:-1,g=new THREE.Group(),q=post(),l=lantern();q.rotation.y=sd>0?Math.PI:0;l.material=new THREE.MeshBasicMaterial({vertexColors:true,color:0x39405e});l.scale.setScalar(1.35);l.position.set(-sd*.85,1.9,0);g.add(q,l);g.position.set(cx(-u)+sd*(hw(-u)+.5),0,-u);W.add(u,g);return{g,l,u,on:0,p:V(g.position.x-sd*.85,2.6,-u)}});
  // 북 장단에 맞춰 튀어 오르는 널빤지
  this.pk=PLANK.map((u,i)=>{const g=new THREE.Group(),m=paint([[box(4.4,.2,1.5,0,.1,0),'#c98a4e'],[box(4.42,.06,.3,0,.2,-.5),RED],[box(4.42,.06,.3,0,.2,.5),BLU],[box(.18,.24,1.52,-1.9,.12,0),GLD],[box(.18,.24,1.52,1.9,.12,0),GLD]]);m.castShadow=m.receiveShadow=true;g.add(m);g.position.set(cx(-u),.02,-u);g.rotation.y=Math.atan2(cx(-u-1)-cx(-u+1),-2)+Math.PI;W.add(u,g);return{g,m,u,p:V(cx(-u),0,-u),q:0}})},
 kinds:['gob','hat','drum','candy','gobjar','dtrio'],
 boss:()=>new Boss,bossName:['씨름을 좋아하는 도깨비 대장','뚝딱이'],wonSay:'뚝딱이가 친구가 됐어요',bossSay:'떨어진 방망이를 주워 뚝딱이를 쳐요',
 reset(){for(const o of lie)X.scene.remove(o.g);for(const m of big)X.scene.remove(m);lie=[];big=[];letGo();first=did=lit=0;cool=0;wT=.4;jy=jv=air=0;for(const l of this.lp){l.on=0;l.l.material.color.set(0x39405e)}for(const p of this.pk){p.m.position.y=0;p.q=0}},
 enter(i){if(i==0)say('도깨비가 떨어뜨린 방망이를 주워 뚝딱! 쳐요',3.4);if(i==1)say('모자 쓴 도깨비는 숨었다가 잘 보일 때 덤벼요',2.8);if(i==3)cool=0},
 upd(dt){clubs(dt);const me=X.me;
  // 널빤지: 네 박마다 번갈아 튀어 오른다
  for(const[i,p]of this.pk.entries()){if(Math.abs(me.pos.z-p.p.z)>24)continue;const q=(G.t+i*.816)%1.632,y=q<.09?q/.09*.75:.75*Math.exp(-(q-.09)*7)*Math.abs(Math.cos((q-.09)*9));p.m.position.y=y+(q>1.2?Math.sin(q*60)*.025:0);if(q<p.q){const d=Math.abs(me.pos.z-p.p.z);if(d<14){S.heavy(.45);X.fx.dust(p.p,8,1.8)}if(d<1&&Math.abs(me.pos.x-p.p.x)<2.3&&me.st!='skill'&&me.st!='ult'){jv=9.4;jy=.1;air=1;S.flap();S.ready();num(V(me.pos.x,2.4,me.pos.z),'널뛰기!','#ffd45a',1.4);X.fx.ring(p.p,2.6,'#ffe38a',.4)}for(const f of X.foes)if(f.on&&Math.abs(f.pos.z-p.p.z)<1.1&&Math.abs(f.pos.x-p.p.x)<2.4)f.take(6,Math.PI,2,12)}p.q=q}
  if(air){jv-=20*dt;jy+=jv*dt;me.pos.z-=6.4*dt;me.v.z*=.9;if(jy<=0||me.st=='skill'||me.st=='ult'){air=0;jy=0;if(me.st!='skill'&&me.st!='ult'){me.y=0;blast(me.pos.clone(),2.6,14,{up:8,kb:4,color:'#ffd45a'})}}else me.y=jy}},
 warm(){const c=club(1);c.position.set(0,0,-5);X.scene.add(c);wisp(V(0,0,-6),0);setTimeout(()=>X.scene.remove(c),0)},
 walk(u,dt,once){const me=X.me;
  if(u>LAMP[0]-6&&u<LAMP[1]-2){once('wisp',()=>say('도깨비불을 쳐서 돌려보내면 등불이 켜져요',3));if((wT-=dt)<=0){wT=2.448;const L=this.lp,z=me.pos.z-12,k=Math.random()<.5?1:-1;
   // 셋 가운데 하나만 영웅에게 온다. 날아올 길을 먼저 보여 준다
   for(let i=0;i<3;i++){const x=cx(z)+k*rnd(-.6,.6)+(i-1)*1.7,p=V(x,0,z),q=me.pos.clone();q.x+=(i-1)*2.3;const a=dirTo(p,q),w=X.fx.warn('line',p,a,1,15,1.02+i*.204);X.haz.push({t:.816+i*.204,foe:1,kill(){for(const e of w)e.kill=1},f(){wisp(p,a,{sp:9,life:1.7,back(s){const l=L.filter(q=>!q.on).sort((a,b)=>a.u-b.u)[0];if(!l)return;l.on=1;const a=dirTo(s.p,l.p),d=Math.hypot(l.p.x-s.p.x,l.p.z-s.p.z);s.v.copy(fwd(a,17));s.v.y=(l.p.y-s.p.y)/(d/17);s.o.life=d/17;X.haz.push({t:d/17,f(){l.l.material.color.set(0xffffff);S.open();X.fx.ball(l.p,1.6,'#ffb45a',.35);X.fx.burst(l.p,14,['#ffd45a','#ff6a40'],{sp:6});X.drops.push(mkDrop(l.p,++lit==3?'heart':'star'));if(lit==6)shout('장터에 불이 환해요!','#ffd45a')}})}})}})}}}
  if(u>PLANK[0]-5&&u<PLANK[3])once('plank',()=>say('나무판이 튀어 오를 때 밟으면 붕 날아요',3));
  if(u>this.mid+1)once('in',()=>shout('등불 장터로','#ffb45a'))}});
