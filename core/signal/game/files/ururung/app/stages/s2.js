// 2번 스테이지 「얼음 호수」: 눈 덮인 솔숲 → 오로라가 뜬 호수 → 하얀깃의 둥지. 날려 보낸 몬스터가 다른 몬스터를 쓰러뜨린다
import * as THREE from 'three';
import {G,X,ENV,V,rnd,clamp,dirTo,fwd} from '../state.js';import {S} from '../sound.js';import {cx,hw,lim,ST} from '../level.js';import {say,shout,num,boom} from '../combat.js';import {Mob,reg,shoot} from '../mobs.js';import {hop,dash,gun} from '../brains.js';import {rockFall} from '../boss.js';
import {iceUpd,iceReset,slid,chunk,shards,ball,icicle,blade} from './s2ice.js';import {zoned,breath,geyser} from './zones.js';import {more} from './more.js';import * as P from './props.js';import {Boss} from './s2boss.js';
const ROLL=[64,85],ICE=[109,123];let rT=0,iT=0;
const snow=()=>ball(.34)();
reg('rabbit',{m:'rabbit',hp:30,tint:'#ffffff',cr:[.24,.3,.62,-.12],take:slid,think:gun({reach:7.5,flee:2.2,T:.9,rest:1.8,fire:(m,a)=>shoot(V(m.pos.x,.7,m.pos.z),a,{mk:snow,sp:7.4,life:2.2,onFoe:f=>slid(f,9,0,9,9)})})});
// 얼음 가시를 두른 동안은 단단하다. 세게 치거나 다른 몬스터와 부딪치면 가시가 부서진다
reg('urchin',{m:'urchin',hp:54,tint:'#ffffff',cr:[.24,0,1,-.1],init(m){m.ice=1},guard:(m,from,big,up)=>m.ice&&!big&&!(up>=6),
 take(m,d,yaw,kb,up){if(m.ice&&(d>7||up>=6)){m.ice=0;m.open=2.4;m.dz=1.6;m.unwarn();m.st='go';m.t=1.6;S.crack();X.fx.rocks(m.pos,14,'#7fe3ff',8,.22);num(V(m.pos.x,2,m.pos.z),'가시 와장창!','#9fe6ff',1.3);for(const q of m.mts)q.color.set('#ffc9a8')}return slid(m,d,yaw,kb,up)},think:hop({reach:2.7,r:1.8,T:1,rest:1.4})});
reg('penguin',{m:'penguin',hp:34,tint:'#ffffff',cr:[.24,.28,.86,-.1],take:slid,think:dash({reach:9,len:10,w:2,T:.9,sp:15,rest:1.5,open:.9}),
 tick(m,dt){const u=m.st=='rush'?1:0;m.bel=(m.bel||0)+(u-(m.bel||0))*Math.min(1,dt*14);m.b.rotation.x+=m.bel*1.25;m.b.position.y+=m.bel*.35;if(u){m.slT=.2;m.slH||=new Set([m]);m.slN||=0}else if(m.st=='go'&&!(m.slT>0)){m.slH=null;m.slN=0}}});
// 짚 도롱이: 흰 몸이 눈과 얼음에 묻히지 않게
let capeG,capeM;const cape=()=>{if(!capeG){const l=[];for(const[r0,r1,y0,y1,n]of[[.2,.33,.56,.38,22],[.27,.4,.42,.2,26]]){const g=new THREE.CylinderGeometry(r0,r1,y0-y1,n,1,true,.62,Math.PI*2-1.24).toNonIndexed(),p=g.attributes.position,c=new Float32Array(p.count*3),k=new THREE.Color;for(let i=0;i<p.count;i++){const a=Math.round(Math.atan2(p.getX(i),p.getZ(i))*40),top=p.getY(i)>0,w=Math.abs(a*7%5)/5;if(!top){p.setY(i,p.getY(i)-w*.07);p.setX(i,p.getX(i)*(1+w*.1));p.setZ(i,p.getZ(i)*(1+w*.1))}k.set(top?'#b97a2a':w>.4?'#ffd873':'#e8ae45').toArray(c,i*3)}g.translate(0,(y0+y1)/2,0);g.setAttribute('color',new THREE.BufferAttribute(c,3));g.computeVertexNormals();l.push(g)}capeG=l;capeM=new THREE.MeshLambertMaterial({vertexColors:true,side:2,flatShading:true,emissive:0x6a4312,emissiveIntensity:.5})}const o=new THREE.Group();for(const g of capeG)o.add(new THREE.Mesh(g,capeM));return o};
const straw=m=>m.b.add(cape());
const roly=hop({reach:3.1,r:2.4,T:1.15,rest:1.8,jump:4,sp:3.4});
reg('snowman',{m:'snowman',hp:110,tint:'#c3cdf6',heavy:1,cr:[.24,.3,.86,.02],init:straw,think:roly,take(m,d,yaw,kb,up){const h=m.hp-d;if(h>0&&h<55&&!m.split){m.split=1;S.jar();num(V(m.pos.x,2.6,m.pos.z),'둘이 됐다!','#dfe9ff',1.25);X.fx.rocks(m.pos,16,'#f2f6ff',7,.24);for(const s of[-1,1]){const p=V(m.pos.x+s*.9,0,m.pos.z+.3);lim(p,.5);const q=new Mob(p.x,p.z,'snowlet',.8);q.v.set(s*5,0,2);q.vy=6;X.foes.push(q);G.left++}}return slid(m,d,yaw,kb,up)}});
reg('snowlet',{m:'snowman',hp:24,tint:'#d5dcfb',cr:[.24,.3,.86,.02],init:straw,take:slid,think:hop({reach:2.3,r:1.4,T:.85,rest:1.2})});
const aur=(()=>{let g;return()=>g||=new THREE.PlaneGeometry(70,16,40,1)})();
more(2);
export default zoned({no:2,name:'얼음 호수',bgm:'bgm2',files:['rabbit','urchin','penguin','snowman','owl','pine','rock','jar','gate'],par:300,cap:3,
 curve:u=>2.7*Math.sin(u/17+.8)+.7*Math.sin(u/7.3),door:155.5,spring:149,mid:78,midGate:false,
 zones:[
 {a:13,b:28,w:5.3,n:'눈 덮인 솔숲',
  fl:{tex:'snow',tint:0xfff2f4,cover:.88},md:{fog:0xf0d8e0,sun:0xffe0c0},waves:[[['rabbit',7,.82,'lanes']],[['rabbit',5,.82,'blob'],['penguin',2,1,'back']],[['penguin',4,1,'front'],['rabbit',4,.82,'back']]],
  haz:[['roll',{gap:5.5,look:P.snowball,w:1.8,sp:8.5,T:1.15,from:'front',len:16,col:'#dfe9ff'}]]},
 {a:46,b:62,w:5.8,n:'고드름 골짜기',
  fl:{tex:'cave',tint:0xa8c8ff,cover:.5},md:{top:0x2a5ab0,mid:0x7fb8e8,bot:0xc8ecff,fog:0x90bce0,sun:0xd8ecff,si:2.5,hs:0xb0d8ff,hg:0x6a8ac0},waves:[[['urchin',3,1.05,'front'],['rabbit',5,.82,'back']],[['frost',1,1.5,'back'],['rabbit',5,.82,'lanes']],[['urchin',3,1.05,'front'],['snowman',1,1.55,'back'],['rabbit',3,.82,'sides']]],
  hard:[[['urchin',3,1.05,'front'],['uroll',2,1.05,'back']],[['frost',2,1.5,'sides'],['rabbit',5,.82,'back']],[['snowman',1,1.55,'back'],['frost',1,1.5,'front'],['urchin',3,1.05,'sides']]],
  haz:[['fall',{gap:5,n:2,look:icicle,r:1.3,T:1.15,col:'#bfe6ff'}]],deco:P.edge(shards,1.7,4,{off:.3,y:-.2}),gift:1},
 {a:92,b:108,w:6,n:'호수 한가운데',waves:[[['penguin',5,1,'back'],['rabbit',4,.82,'front']],[['uroll',3,1.05,'back'],['penguin',3,1,'sides']],[['penguin',5,1,'ring'],['uroll',2,1.05,'back']]],
  hard:[[['uroll',3,1.05,'sides'],['penguin',4,1,'back']],[['penguin',7,1,'ring']],[['uroll',4,1.05,'back'],['penguin',3,1,'front']]],
  haz:[[breath({mouth:P.icemouth,col:['#e6f8ff','#7fd0ff'],w:1.9,len:7.5}),{gap:5.5}]]},
 {a:126,b:142,w:6,n:'하얀 둥지 앞',
  fl:{tex:'snow',tint:0xc8b0f0,cover:.68},md:{top:0x14082e,mid:0x4a2a70,bot:0x9a5a8a,fog:0x4c3270,sun:0xffd0e8,si:2.5,hs:0xd8b0ff,hg:0x5a4a90},waves:[[['frost',2,1.5,'sides'],['rabbit',5,.82,'back']],[['snowman',2,1.55,'sides'],['urchin',3,1.05,'front']],[['frost',1,1.55,'back'],['snowman',1,1.6,'blob'],['uroll',2,1.05,'sides'],['rabbit',3,.82,'front']]],
  hard:[[['frost',2,1.5,'sides'],['uroll',3,1.05,'back']],[['snowman',2,1.55,'sides'],['frost',1,1.5,'back'],['rabbit',4,.82,'front']],[['frost',2,1.55,'back'],['snowman',1,1.6,'blob'],['uroll',3,1.05,'ring']]],
  haz:[['roll',{gap:7,look:P.snowball,w:1.9,sp:8.5,T:1.15,from:'side',len:14,col:'#dfe9ff'}],['fall',{gap:6.5,n:2,look:icicle,r:1.3,T:1.2,col:'#bfe6ff'}]],deco:P.edge(P.sheaf,1.1,4.6,{off:.35}),gift:1}],
 jars:[[8,1],[31,-1],[34,1],[40,-1],[66,1],[74,-1],[86,-1],[112,-1],[119,1],[146,-1],[152,1],[152.6,-1]],
 look:{a:{floor:'ice',side:'snow',form:'hill',mist:'snow',top:0x4d7fd0,mid:0xffc2b0,bot:0xffe9dc,fog:0xdcd3ea,sun:0xffd9b8,si:2.6,hs:0xbcd6ff,hg:0x8fa3cf,hi:1.55,near:18,far:50,floorTint:0xd4e6fb,sideTint:0xe9ecff},
  b:{floor:'ice',side:'ice',form:'shore',mist:'snow',top:0x060b2a,mid:0x123a5c,bot:0x1f5f78,fog:0x16405e,sun:0xb9d4ff,si:2.2,hs:0x8fc4ff,hg:0x2b5a80,hi:1.5,near:18,far:48,lamp:12,floorTint:0xbfe0ff,sideTint:0x5f9ccc}},
 dress(W){const pine=[],rk=[],ic=[],glow=[],sn=ball(1)();
  W.rows(-15,this.mid+4,1.8,(i,u,sd,a,b)=>{pine.push({u:u+b,x:cx(-u)+sd*(hw(-u)+2+a*1.4),y:.35,s:.75+b*.5,r:a*6.28});if(i%2)pine.push({u:u+a,x:cx(-u)+sd*(hw(-u)+5+b*4),y:.8,s:1+a*.5,r:b*6.28});if(i%3==0)rk.push({u:u+a,x:cx(-u)+sd*(hw(-u)+.95),y:-.35,s:.5+b*.6,r:a*6})});
  W.rows(44,180,3.1,(i,u,sd,a,b)=>{if(u>152&&u<159||u<64&&i%2)return;const x=cx(-u)+sd*(hw(-u)+.75+a*.8);ic.push({u:u+b,x,y:-.25,s:.6+b*.8,r:a*6.28,tz:-sd*.18});if(i%2==0&&u>76)glow.push([x,.7,-(u+b)])});
  W.round(18,(i,u,x,a,b)=>ic.push({u,x,y:-.2,s:1+a*.9,r:b*6.28}));
  W.put('pine',4.6,pine,{color:0xdfeaff,emissive:0x5c7fb8,emissiveIntensity:.34});W.put(sn,1.5,rk);W.put(shards(),1.9,ic);W.glow(glow,0x7fd8ff);
  // 오로라 세 자락
  this.au=[0,1,2].map(i=>{const m=new THREE.Mesh(aur(),new THREE.ShaderMaterial({transparent:true,depthWrite:false,fog:false,side:2,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},o:{value:0},s:{value:i*7}},vertexShader:'uniform float t,s;varying vec2 v;void main(){v=uv;vec3 p=position;p.z+=sin(p.x*.13+t*.35+s)*4.;p.y+=sin(p.x*.09+t*.22+s*2.)*2.2;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}',fragmentShader:'uniform float t,o,s;varying vec2 v;void main(){float r=.6+.4*sin(v.x*46.+sin(v.x*9.+t*.5+s)*4.);float a=smoothstep(0.,.1,v.y)*pow(1.-v.y,1.7)*r*smoothstep(0.,.2,v.x)*(1.-smoothstep(.8,1.,v.x));gl_FragColor=vec4(mix(vec3(.25,1.,.7),vec3(.35,.55,1.),v.y+.25*sin(s)),a*o);}'}));m.frustumCulled=false;m.renderOrder=-1;W.s.add(m);return m});
  // 얼음에 비친 오로라
  const f=this.rf=new THREE.Mesh(new THREE.PlaneGeometry(34,60).rotateX(-Math.PI/2),new THREE.ShaderMaterial({transparent:true,depthWrite:false,fog:false,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},o:{value:0}},vertexShader:'varying vec2 v,q;void main(){vec4 w=modelMatrix*vec4(position,1.);v=w.xz;q=uv;gl_Position=projectionMatrix*viewMatrix*w;}',fragmentShader:'uniform float t,o;varying vec2 v,q;float b(float x,float w){return exp(-x*x/w);}void main(){float z=v.y*.16;float a=b(v.x-3.2*sin(z+t*.25)-1.5,1.6)*(.6+.4*sin(v.y*1.9+t));float c=b(v.x+3.4+2.6*sin(z*1.3-t*.2+2.),2.4)*(.6+.4*sin(v.y*1.3-t*.8));float e=smoothstep(0.,.3,q.y)*(1.-smoothstep(.7,1.,q.y));gl_FragColor=vec4((vec3(.2,1.,.62)*a+vec3(.2,.55,1.)*c)*o*e,1.);}'}));f.position.y=.035;f.renderOrder=.5;f.frustumCulled=false;W.s.add(f)},
 tick(W,dt,t){const r=this.rf;r.visible=W.k>.02;r.material.uniforms.t.value=t;r.material.uniforms.o.value=W.k*.42*(1-G.dk);r.position.z=(X.me?.pos.z||0)-8;this.au.forEach((m,i)=>{const u=m.material.uniforms;u.t.value=t;u.o.value=W.k*.55*(1-G.dk);m.visible=W.k>.02;const p=W.sky.position;m.position.set(p.x+(i-1)*13,11+i*3.5,p.z-34-i*6)})},
 kinds:['rabbit','urchin','penguin','snowman','snowlet','uroll','frost'],
 boss:()=>new Boss,bossName:['얼음 왕관을 쓴 부엉이','하얀깃'],wonSay:'하얀깃이 친구가 됐어요',bossSay:'내리꽂은 자리에 남은 얼음을 쳐서 하얀깃에게 보내요',
 reset(){ENV.kb=1.8;ENV.drag=.5;rT=.4;iT=.6;iceReset()},
 enter(i){if(i==0)say('세게 쳐서 날리면 다른 몬스터까지 쓰러져요',3.2);else{const z=ST.zones[i];for(const[a,b]of i==1?[[.55,0]]:[[.35,-.55],[.7,.5]]){const u=z.a+(z.b-z.a)*a;chunk(V(cx(-u)+b*(hw(-u)-1.2),0,-u))}if(i==1)say('얼음덩이도 쳐서 보내 봐요',2.6)}},
 upd(dt){if(G.stop<=0)iceUpd(dt)},
 warm(){const c=chunk(V(0,0,-5));c.upd(.2);shoot(V(1,.7,-5),0,{mk:snow});shoot(V(1,.7,-6),0,{mk:blade});const m=icicle();m.position.set(1,0,-7);X.scene.add(m);X.props.push({p:m.position,m})},
 walk(u,dt,once){const me=X.me;
  if(u>ROLL[0]-5&&u<ROLL[1]-3){once('ball',()=>say('큰 눈덩이가 굴러와요! 쳐서 되돌려요',3));if((rT-=dt)<=0){rT=1.5;const z=me.pos.z-17,L=clamp(me.pos.x-cx(me.pos.z)+rnd(-1.2,1.2),-1.7,1.7),p=V(cx(z)+L,.8,z);X.fx.warn('line',V(cx(me.pos.z-9)+L,0,me.pos.z-10),0,1.9,12,1);const s=shoot(p,dirTo(p,me.pos),{mk:ball(.95),sp:10,life:2.6,back:s=>{num(V(s.p.x,2.4,s.p.z),'데굴데굴!','#dfe9ff',1.3)}});s.big=1}}
  if(u>ICE[0]-3&&u<ICE[1]+1){once('icicle',()=>say('고드름이 떨어져요! 동그라미에서 벗어나요',3));if((iT-=dt)<=0){iT=.55;const c=V(me.pos.x+me.v.x*.75+rnd(-1.7,1.7),0,me.pos.z+me.v.z*.75+rnd(-1.8,1.2));lim(c,.6,true);rockFall(c,1.25,1,icicle)}}
  if(u>this.mid+2)once('lake',()=>shout('얼음 호수 위로','#9fe6ff'))}});
