// 9번 버섯 늪이 졸개와 보스에서 함께 쓰는 것: 소리, 스며 나오는 독, 얼음 길, 불길, 졸개 넷의 버릇
import * as THREE from 'three';
import {G,X,V,rnd,clamp,dirTo,fwd,angd} from '../state.js';import {S,note} from '../sound.js';import {cx,hw,lim} from '../level.js';import {num,boom,hurt,shake,hit} from '../combat.js';import {reg,aiming,shoot} from '../mobs.js';import {T} from '../fx.js';
// 난이도: 0 하, 1 중, 2 상
export const DF=()=>G.df??1;
const lv=(a,b,c)=>[a,b,c][DF()],CAP=()=>lv(2,3,4),free=()=>aiming()<CAP();
// ---------- 소리 ----------
const R=()=>S.raw;let sT={};const once=(k,s)=>{if(G.t>=(sT[k]??-9)&&G.t<(sT[k]??-9)+s)return false;sT[k]=G.t;return true};
export const snd={
 poong(k=0){if(!once('p',.05))return;if(!R())return S.count(3+k%6);const f=R().note(6+k%6);R().tone(f*2.1,.16,.34,{to:f*.9});R().tone(f*4,.05,.12,{type:'triangle'});R().noise(.05,1500,500,.22,{q:.8})},
 boing(k=0){if(!R())return S.jar();const f=R().note(4+k);R().tone(f,.34,.36,{to:f*2.4,type:'triangle'});R().tone(f*2,.22,.14,{to:f*3.6,at:.03});R().noise(.06,900,300,.2)},
 gulp(){if(!R()){S.heap();return S.count(1)}R().tone(420,.15,.5,{to:120});R().tone(190,.2,.6,{to:360,at:.13});R().noise(.09,700,240,.4,{type:'lowpass',at:.02})},
 burp(){if(!R())return S.roar();for(let i=0;i<4;i++)R().tone(120-i*9,.1,.42,{type:'sawtooth',to:80,at:i*.055});R().noise(.3,420,140,.34,{type:'lowpass'})},
 bubble(k=0){if(!R())return S.count(8+k%5);R().tone(300+k*60,.11,.22,{to:900+k*120})},
 ooze(){if(!R())return S.heap();R().noise(.6,240,620,.26,{type:'lowpass'});for(let i=0;i<4;i++)R().tone(150+i*40,.1,.16,{to:320+i*60,at:.1+i*.11})},
 ice(){if(!R())return S.jar();R().noise(.2,6500,3200,.3,{type:'highpass'});[0,2,5].forEach((n,i)=>R().tone(R().note(16+n),.3,.09,{type:'triangle',at:i*.03}))}};
// ---------- 불길 ----------
export const puffFire=(c,w=1)=>{X.fx.pillar(c,.5*w,2.6,'#ff7a2a',.36);for(let i=0;i<5;i++)X.fx.p(c.x+rnd(-.5,.5)*w,.25,c.z+rnd(-.5,.5)*w,rnd(-1,1),rnd(2.5,6),rnd(-1,1),.5,.6,i%2?'#ffd84d':'#ff6a2a',-2)};
// 입에서 부채꼴로 뿜는다. foes 는 몬스터가 입는 피해
// live 가 거짓이 되면(뿜던 몬스터가 튕기면) 바로 그친다
export function breath(p,a,r,{h=.7,foes=0,sec=.45,not,live}={}){p=p.clone();S.fire(1);let t=0,done=0;X.haz.push({t:9,foe:1,run(dt){t+=dt;if(live&&!live())return true;for(let i=0;i<5;i++){const w=a+rnd(-.85,.85),q=r*2.6;X.fx.p(p.x+Math.sin(a)*.5,h,p.z+Math.cos(a)*.5,Math.sin(w)*q*rnd(.7,1.15),rnd(-.4,1.6),Math.cos(w)*q*rnd(.7,1.15),.42,rnd(.7,1.25),['#ffd84d','#ff8a2a','#ff5a1a'][i%3],-1,2.6,.3)}
  const inn=q=>{const d=q.distanceTo(p);return d<r*Math.min(1,.35+t*4)&&Math.abs(angd(dirTo(p,q),a))<1.05};if(inn(X.me.pos)&&(X.me.y||0)<1.6){hurt(p);if(live&&!live())return true}if(!done&&foes&&t>.12){done=1;for(const f of X.foes)if(f.on&&f!==not&&f!==X.boss&&inn(f.pos))hit(f,foes,{up:7,kb:4,from:p,color:'#ff9a4a'})}return t>sec},kill(){}})}
// ---------- 바닥에 남는 것: 독 웅덩이와 얼음 길 ----------
const NOISE='float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}';
const VS='varying vec2 v;varying vec3 w;void main(){v=uv*2.-1.;vec4 q=modelMatrix*vec4(position,1.);w=q.xyz;gl_Position=projectionMatrix*viewMatrix*q;}';
const oozeM=()=>new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{t:{value:0},k:{value:0},o:{value:1}},vertexShader:VS,fragmentShader:'uniform float t,k,o;varying vec2 v;varying vec3 w;'+NOISE+'void main(){float a=atan(v.y,v.x),r=length(v)+(n(vec2(a*1.6+w.x,w.z*.6))-.5)*.22+(n(w.xz*2.4+t*.3)-.5)*.10;float e=k*.92;if(r>e)discard;float d=smoothstep(0.,.22,e-r),q=n(w.xz*1.7+vec2(t*.35,-t*.22));vec2 c=fract(w.xz*1.5)-.5;float s=h(floor(w.xz*1.5)),b=fract(t*.55+s),y=length(c-(s-.5)*.4);float u=smoothstep(.035,.0,abs(y-b*.2))*(1.-b)*step(.35,s);vec3 g=mix(vec3(.10,.40,.03),vec3(.42,.80,.02),smoothstep(.25,.75,q));g=mix(vec3(.78,1.,.10),g,smoothstep(.30,.75,d));g=mix(vec3(.02,.10,.02),g,smoothstep(.12,.30,d));g+=vec3(.55,.6,.10)*u+smoothstep(.70,.80,q)*vec3(.20,.20,.02);gl_FragColor=vec4(g,o*mix(.95,.92,d));\n#include <colorspace_fragment>\n}'});
const iceM=()=>new THREE.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{k:{value:0},o:{value:1},l:{value:1}},vertexShader:VS,fragmentShader:'uniform float k,o,l;varying vec2 v;varying vec3 w;'+NOISE+'void main(){float y=(v.y*-.5+.5);y=1.-y;if(y>k)discard;float e=1.-abs(v.x)-(n(w.xz*2.2)-.5)*.42;e=min(e,min(y,1.-y)*l*.9);if(e<0.)discard;float q=n(w.xz*3.1),c=abs(n(w.xz*1.15+4.)-.5);vec3 g=mix(vec3(.50,.80,.95),vec3(.86,.98,1.),smoothstep(.25,.8,q));g=mix(vec3(1.),g,smoothstep(.0,.030,c));g=mix(vec3(1.),g,smoothstep(0.,.22,e));g+=smoothstep(.86,1.,sin((w.x+w.z)*1.6)*.5+.5)*.25;gl_FragColor=vec4(g,o*.82);\n#include <colorspace_fragment>\n}'});
let pool={W:null,ooze:[],ice:[]},cG,pG;
const take=(k,mk)=>{if(pool.W!==X.world)pool={W:X.world,ooze:[],ice:[]};let q=pool[k].find(m=>!m.visible);if(!q){cG||=new THREE.PlaneGeometry(2,2).rotateX(-Math.PI/2);pG||=new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2).rotateY(Math.PI).translate(0,0,.5);q=new THREE.Mesh((k=='ooze'?cG:pG).clone(),mk());q.renderOrder=1;X.world.s.add(q);pool[k].push(q)}q.visible=true;return q};
let ICE=[];
export function clearIce(){for(const q of ICE)q.m.visible=false;ICE.length=0}
export function kitReset(dispose=false){clearIce();for(const k of['ooze','ice'])for(const m of pool[k])m.visible=false;if(dispose)pool={W:null,ooze:[],ice:[]};sT={}}
// 바닥에서 스며 나오는 독. 주황으로 먼저 알리고, 퍼진 뒤에는 풀빛으로 남는다
export function ooze(c,r,TT=1.1,life=4){c.y=0;const w=X.fx.warn('circle',c,0,r,0,TT);let t=0,m=null;const end=()=>{for(const e of w)e.kill=1;if(m){m.visible=false;m=null}};
 X.haz.push({t:life+9,foe:1,hz:1,ooze:{c,r},hot:(p,s)=>t>TT-.01&&t<TT+life-.3&&p.distanceTo(c)<r+.25,run(dt){t+=dt;if(t<TT){if(Math.random()<.35){const a=rnd(0,6.283),q=r*Math.sqrt(Math.random());X.fx.p(c.x+Math.sin(a)*q,.1,c.z+Math.cos(a)*q,0,rnd(.6,1.8),0,.5,.28,'#c6f06a',0)}return false}
  if(!m){m=take('ooze',oozeM);m.position.set(c.x,.045,c.z);m.scale.set(r*1.1,1,r*1.1);snd.ooze();X.fx.ring(c,r*1.15,'#d8ff7a',.35);for(let i=0;i<8;i++){const a=i*.785;X.fx.p(c.x+Math.sin(a)*r*.6,.2,c.z+Math.cos(a)*r*.6,Math.sin(a)*1.5,rnd(2.5,4.5),Math.cos(a)*1.5,.55,.4,i%2?'#a8e04a':'#e6ff9a',9)}}
  const u=m.material.uniforms,q=t-TT;u.t.value=t+c.x;u.k.value=Math.min(1,.45+q*2.2);u.o.value=clamp((life-q)*2,0,1);if(q>life){end();return true}
  if(q<life-.35){const me=X.me;if(me.pos.distanceTo(c)<r*.9*Math.min(1,.45+q*2.2)&&(me.y||0)<.4&&me.st!='skill'&&!(me.inv>0))hurt(c);
   for(const f of X.foes)if(f.on&&f!==X.boss&&f.y<=.05&&!f.fly&&G.t-(f.kT??-9)<1&&G.t-(f.oz??-9)>.6&&f.pos.distanceTo(c)<r){f.oz=G.t;hit(f,12,{up:6,kb:2,from:c,color:'#c6f06a',quiet:true});num(V(f.pos.x,2,f.pos.z),'풍덩!','#d8ff7a',1.15)}}
  return false},kill:end})}
// 자리가 이미 있는 웅덩이와 겹치지 않는지. 피할 곳을 남긴다
export const dry=(c,r)=>!X.haz.some(h=>h.ooze&&h.ooze.c.distanceTo(c)<r+h.ooze.r+1);
// 얼음 길: 몬스터만 주르르 미끄러진다. 영웅의 발은 그대로다
export function icePath(p,yaw,len,w=1.9,life=6,grow=.45){const m=take('ice',iceM);m.position.set(p.x,.035,p.z);m.rotation.y=yaw;m.scale.set(w,1,len);const q={p:p.clone(),s:Math.sin(yaw),c:Math.cos(yaw),len,w,t:0,life,grow,m};m.material.uniforms.l.value=len/w;ICE.push(q);return q}
const onIce=p=>ICE.some(q=>{const dx=p.x-q.p.x,dz=p.z-q.p.z,a=dx*q.s+dz*q.c;return a>-.3&&a<q.len*Math.min(1,q.t/q.grow)&&Math.abs(dx*q.c-dz*q.s)<q.w*.5+.2});
export function kitUpd(dt){for(let i=ICE.length-1;i>=0;i--){const q=ICE[i],u=q.m.material.uniforms;q.t+=dt;u.k.value=Math.min(1,q.t/q.grow);u.o.value=clamp((q.life-q.t)*1.5,0,1);if(q.t>q.life){q.m.visible=false;ICE.splice(i,1)}}
 if(ICE.length)for(const f of X.foes){if(!f.on||f===X.boss||f.fly||f.y>.1||!f.sz)continue;const v=Math.hypot(f.v.x,f.v.z);if(v<2.2||!onIce(f.pos))continue;f.slide=G.t;f.v.multiplyScalar(Math.exp(6.3*dt));if(v>15)f.v.multiplyScalar(15/v);X.fx.p(f.pos.x,.1,f.pos.z,rnd(-1,1),rnd(1,2),rnd(-1,1),.35,.3,'#dff8ff',4)}
 // 날아가거나 미끄러지다가 다른 졸개에 부딪히면 함께 다친다
 for(const f of X.foes){if(!f.on||f===X.boss||!f.sz||!(G.t-(f.slide??-9)<.1||G.t-(f.shot??-9)<.6||f.puff))continue;if(Math.hypot(f.v.x,f.v.z)<5)continue;for(const o of X.foes)if(o!==f&&o.on&&o!==X.boss&&o.sz&&f.pos.distanceTo(o.pos)<f.r+o.r+.25&&G.t-(o.bT??-9)>.5){o.bT=f.bT=G.t;hit(o,f.puff?20:14,{up:7,kb:5,from:f.pos,color:'#fff2b0',size:1.8,stopMs:45});snd.poong(4);num(V(o.pos.x,2.2,o.pos.z),'콩!','#ffe36b',1.2)}}}
// ---------- 졸개 ----------
const FOOD=['fmush','imush','bmush'],NM={fmush:'불',imush:'얼음',bmush:'통통'};
// 영웅에게 세게 맞아 날아가는 중인지. 냠냠이가 받아 먹는다
// 입으로 날아가는 버섯은 더 맞지 않고, 입을 벌린 동안 통통버섯은 풀려나지 않는다
const bonk=(m,d,yaw,kb,up)=>{if(m.tos)return false;if(m.food&&m.kind=='bmush'&&X.boss?.gl)d=Math.min(d,Math.max(0,m.hp-1));snd.poong(m.kind=='bmush'?4:m.kind=='imush'?2:0);if(kb>2.5||up>3||d>8){m.kT=G.t;m.kick=1}if(X.boss?.gape&&m.on&&(up>3||d>8||kb>3)){X.boss.toss?.(m);if(m.tos)return false}return d};
const back=(m,r)=>{m.w=null;m.st='go';m.t=r*rnd(.85,1.15)};
const stopAct=(m,...st)=>{if(st.includes(m.st)&&(m.dz>0||m.y>.05+m.fly)){for(const e of m.w0||[])e.kill=1;m.w0=null;m.unwarn();m.st='go';m.t=.8;m.pitch=0}};
// 불버섯: 볼을 부풀렸다가 부채꼴로 불을 뿜는다
reg('fmush',{m:'fmush',hp:52,tint:'#ffffff',cr:[.24,.27,.80,-.16],take:bonk,
 think(m,dt,d,a){if(!m.on)return;if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*7);if(m.t<=0){if(d<3.2&&free()){m.st='aim';m.t=1;m.dir=a;m.w=X.fx.warn('fan',m.pos.clone(),a,3.6,0,1)}else{m.vy=4.4;m.v.copy(fwd(a+rnd(-.35,.35),Math.min(4.8,d*2)));m.sqv+=4;m.t=rnd(.45,.95)*(DF()?.6:1)}}}
  else if(m.st=='aim'){m.yaw=m.dir;m.sqv+=dt*13;m.pitch=-.22;if(Math.random()<.5)X.fx.p(m.pos.x+Math.sin(m.dir)*.5,.5*m.sz,m.pos.z+Math.cos(m.dir)*.5,rnd(-1,1),rnd(.5,2),rnd(-1,1),.3,.35,'#ffb04a',-2);if(m.t<=0){m.w=null;m.st='spew';m.t=.45;m.sqv-=10;m.pitch=.3;breath(m.pos,m.dir,3.7,{h:.45*m.sz,not:m,live:()=>m.on&&m.st=='spew'&&!(m.dz>0)})}}
  else if(m.t<=0){m.pitch=0;back(m,1.6);m.open=.9}},
 tick(m){stopAct(m,'spew');if(m.st=='go')m.pitch=0;if(m.on&&Math.random()<.16)X.fx.p(m.pos.x,m.y+m.sz*1.02,m.pos.z,rnd(-.2,.2),rnd(1,2),0,.45,.3,'#ffb04a',-1)}});
// 얼음버섯: 미끄러지듯 다니며 얼음 덩이를 굴린다. 굴러간 자리는 얼음 길이 된다
const ballG=new THREE.IcosahedronGeometry(.42,1),ballM=new THREE.MeshLambertMaterial({color:0xbfeeff,emissive:0x2a7aa8,flatShading:true}),ball=()=>new THREE.Mesh(ballG,ballM);
reg('imush',{m:'imush',hp:54,tint:'#ffffff',cr:[.22,.16,.72,-.22],take:bonk,
 think(m,dt,d,a){if(!m.on)return;if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*6);const q=d>6?3.6:d<3.4?-3.4:1.8;m.v.lerp(fwd(a+Math.sin(G.t*.8+m.ph)*1.2,q),Math.min(1,dt*3.5));if(m.t<=0)if(d<8.5&&free()){m.st='aim';m.t=.95;m.dir=a;m.w=X.fx.warn('line',m.pos.clone(),a,1.3,9,.95)}else m.t=.3}
  else{m.yaw=m.dir;m.v.multiplyScalar(.8);m.sqv+=dt*9;if(Math.random()<.5){const c=rnd(0,6.28);X.fx.p(m.pos.x+Math.cos(c),rnd(.2,1.2),m.pos.z+Math.sin(c),-Math.cos(c)*2,0,-Math.sin(c)*2,.35,.3,'#c8f4ff')}
   if(m.t<=0){back(m,2);m.open=.7;m.sqv-=9;snd.ice();S.shoot();const p=V(m.pos.x,.45,m.pos.z).add(fwd(m.dir,.8));shoot(p,m.dir,{mk:ball,sp:8.2,life:.98,dmg:22,onFoe:f=>X.fx.burst(V(f.pos.x,1,f.pos.z),12,['#dff8ff','#8fdcff'],{sp:8})});icePath(p,m.dir,8.4,1.7,DF()?5:3.5,1.05);m.v.copy(fwd(m.dir+Math.PI,5))}}},
 tick(m){if(m.on&&!m.dz&&m.st=='go')m.b.rotation.z+=Math.sin(G.t*3+m.ph)*.09}});
// 통통버섯: 두 번 이어 통통 뛰어 찍는다. 맞으면 공처럼 멀리 튄다
const AIR=.48,hopAim=(m,a,d,n)=>{const q=Math.min(d,4.6);m.to=V(m.pos.x+Math.sin(a)*q,0,m.pos.z+Math.cos(a)*q);lim(m.to,.8);m.n=n;m.st='aim';m.t=.82;m.w=m.w0=X.fx.warn('circle',m.to.clone(),0,1.7,0,.82+AIR)};
reg('bmush',{m:'bmush',hp:40,tint:'#ffffff',cr:[.23,-.2,.86,-.18],take:bonk,
 think(m,dt,d,a){if(!m.on)return;if(m.st=='go'){m.yaw=a;if(m.t<=0){if(d<5.4&&free())hopAim(m,a,d,DF()?3:1);else{m.vy=6;m.v.copy(fwd(a+rnd(-.5,.5),Math.min(5,d*2)));m.sqv+=5;m.t=rnd(.35,.8)}}}
  else if(m.st=='aim'){m.yaw=dirTo(m.pos,m.to);m.sqv-=dt*13;if(m.t<=0){m.st='jump';m.t=AIR;m.fr=m.pos.clone();m.w=null;m.sqv+=10;snd.boing(m.n)}}
  else{const u=clamp(1-m.t/AIR,0,1);m.pos.lerpVectors(m.fr,m.to,u);if(m.t<=0){m.w0=null;m.sqv-=12;X.fx.ring(m.pos,1.9,'#ff9bc0',.3);X.fx.dust(m.pos,7,.8);snd.poong(1);if(d<1.85&&(X.me.y||0)<1.5)hurt(m.pos);if(!m.on||m.tos)return;if(m.n>1&&d<6)hopAim(m,a,d,m.n-1);else{back(m,1.5);m.open=1.1}}}},
 tick(m,dt){stopAct(m,'jump');if(m.w0&&m.st!='aim'&&m.st!='jump'){for(const e of m.w0)e.kill=1;m.w0=null}if(m.on&&m.st=='jump')m.b.position.y+=Math.sin(clamp(1-m.t/AIR,0,1)*Math.PI)*2.4/m.sz;if(m.kick){m.kick=0;if(m.on)m.v.multiplyScalar(1.45)}if(m.y>.3&&m.on)m.b.rotation.z+=G.t*7%6.283}});
// ---------- 냠냠이 ----------
const TINT={fmush:new THREE.Color(1.25,.72,.55),imush:new THREE.Color(.62,.95,1.4),bmush:new THREE.Color(1.25,.82,.95)},WH=new THREE.Color(1,1,1);
export function swallow(m,f){if(m.bel||!m.on||!f.on)return;f.unwarn();f.on=false;f.st='belly';f.g.visible=false;f.v.set(0,0,0);f.y=f.vy=0;m.bel=f;m.prey=null;m.unwarn();m.eT=G.t;m.use=0;m.jaw=0;m.snap=.25;m.sqv+=13;m.v.multiplyScalar(.3);snd.gulp();const p=V(m.pos.x,m.sz*1.1,m.pos.z);num(p.clone().setY(2.5),NM[f.kind]+'버섯 꿀꺽!',{fmush:'#ffb04a',imush:'#9fe6ff',bmush:'#ffb0cc'}[f.kind],1.35);X.fx.burst(p,12,[{fmush:'#ff7a2a',imush:'#9fe6ff',bmush:'#ff9bc0'}[f.kind],'#fff'],{sp:6});
 if(f.kind=='bmush'){m.puff=1;m.fly=1.15;m.hvy=false;m.st='float';m.t=lv(6,5,4);m.open=m.t;m.dz=0;snd.boing(5)}else{m.st='go';m.t=.9}}
function spit(m,yaw,sp=15){const f=m.bel;if(!f)return;m.bel=null;f.on=true;f.st='go';f.t=1.6;f.g.visible=true;f.pos.copy(m.pos).add(fwd(yaw,m.r+.5));lim(f.pos,f.r);f.y=.5;f.vy=4;f.v.copy(fwd(yaw,sp));f.dz=.9;f.open=2;f.shot=G.t;f.kT=-9;m.snap=-.3;m.eT=G.t;m.puff=0;m.fly=0;m.hvy=true;snd.burp();X.fx.burst(V(m.pos.x,1,m.pos.z).add(fwd(yaw,.8)),14,['#fff2b0','#ffb0c0'],{sp:9});return f}
const land=m=>{const c=m.pos.clone();c.y=0;spit(m,rnd(0,6.28),4);m.st='go';m.t=1.8;m.open=1.8;m.vy=-9;for(const o of X.foes)if(o.on&&o!==m&&o!==X.boss&&o.pos.distanceTo(c)<2.6+o.r&&G.t-(o.shot??-9)>.1)hit(o,16,{up:7,kb:4,from:c,color:'#ffb0cc'});X.fx.ring(c,3,'#ffb0cc',.4);num(V(c.x,2.6,c.z),'푸쉬익!','#ffd0de',1.2);S.whoosh()};
reg('nyam',{m:'nyam',hp:118,tint:'#ffffff',heavy:1,r:.62,cr:[.24,.02,.80,-.30],
 init(m){m.g.traverse(o=>{if(o.name=='lid')m.lid=o});m.jaw=m.jw=m.snap=0;m.eT=G.t+rnd(0,1.5);m.col=new THREE.Color(1,1,1)},
 free(m){m.cr?.removeFromParent();const f=m.bel;if(f){f.on=true;f.g.visible=true;f.pos.copy(m.pos);f.y=.6;m.bel=null;m.puff=0;f.free()}},
 // 세게 맞으면 삼킨 것을 치던 쪽으로 뱉는다
 take(m,d,yaw,kb,up){if(G.t-(m.pT??-9)>.12){m.pT=G.t;snd.poong(0)}if(d>=16||up>=7)m.brk=1;if(m.puff){m.push={a:yaw,q:clamp(kb*2.2,3,15)}}else if(m.bel&&(d>=16||up>=7)&&G.t-m.eT>.35){const k=m.bel.kind;m.breath=null;spit(m,yaw);m.unwarn();m.st='go';m.t=1.8;m.open=1.8;num(V(m.pos.x,2.6,m.pos.z),'퉤!','#ffe36b',1.6);S.chain(1);G.ult=Math.min(1,G.ult+.04)}return d},
 think(m,dt,d,a){if(!m.on)return;if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*5);m.jaw=.06+.05*Math.sin(G.t*5+m.ph);if(d>2.4)m.v.lerp(fwd(a,2.7),Math.min(1,dt*5));
   if(m.t>0)return;
   // 배고프면 가까운 불버섯이나 얼음버섯을 찾아간다. 통통버섯은 스스로 먹지 않는다
   if(!m.bel&&G.t-m.eT>lv(9,6,4)&&(m.prey=X.foes.filter(f=>f.on&&(f.kind=='fmush'||f.kind=='imush')&&f.pos.distanceTo(m.pos)<7).sort((p,q)=>p.pos.distanceTo(m.pos)-q.pos.distanceTo(m.pos))[0])){m.st='hunt';m.t=2.6;num(V(m.pos.x,2.4,m.pos.z),'냠냠?','#ffe8a0',1.2);return}
   if(m.bel){if(d<8&&free()){const ice=m.bel.kind=='imush';m.st='aim';m.t=1.05;m.dir=a;m.w=ice?X.fx.warn('line',m.pos.clone(),a,2.3,9,1.05):X.fx.warn('fan',m.pos.clone(),a,4.7,0,1.05);S.warn()}else m.t=.3;return}
   if(d<(DF()?4.4:3.6)&&free()){m.st='aim';m.t=.95;m.dir=a;m.w=X.fx.warn('line',m.pos.clone(),a,2.3,4.7,.95)}else m.t=.25}
  else if(m.st=='hunt'){const f=m.prey;m.jaw=.95;if(!f?.on||m.t<=0){m.prey=null;m.eT=G.t-2;back(m,.6);return}const q=dirTo(m.pos,f.pos);m.yaw+=angd(q,m.yaw)*Math.min(1,dt*9);m.v.copy(fwd(q,4.4));if(Math.random()<.6)X.fx.p(f.pos.x,.7,f.pos.z,-Math.sin(q)*4,.5,-Math.cos(q)*4,.3,.3,'#fff0b0');if(m.pos.distanceTo(f.pos)<m.r+f.r+.3)swallow(m,f)}
  else if(m.st=='aim'){m.yaw=m.dir;m.v.multiplyScalar(.8);m.jaw=m.bel?.35:1.0;m.sqv+=dt*(m.bel?14:-6);if(m.t<=0){m.w=null;if(!m.bel){m.st='bite';m.bo=m.pos.clone();m.t=.3;S.dodge()}
    else{m.use++;const ice=m.bel.kind=='imush',p=m.pos.clone();m.snap=-.35;m.sqv-=11;const live=()=>m.on&&m.breath===p;m.breath=p;if(ice){snd.ice();S.wind(1);icePath(p,m.dir,9,2.4,lv(4,6,7),.25);let t=0;X.haz.push({t:9,foe:1,run(q){if(!live())return true;t+=q;const l=Math.min(9,t/.25*9),c=p.clone().add(fwd(m.dir,l));for(let i=0;i<4;i++)X.fx.p(c.x+rnd(-1,1),rnd(.1,1),c.z+rnd(-1,1),Math.sin(m.dir)*5,rnd(1,3),Math.cos(m.dir)*5,.4,.55,i%2?'#ffffff':'#9fe6ff',3);const L=[X.me,...X.foes];for(const f of L){if(f===m||f===X.boss||(f!==X.me&&(!f.on||f.icT===p)))continue;const x=f.pos.x-p.x,z=f.pos.z-p.z,al=x*Math.sin(m.dir)+z*Math.cos(m.dir),ac=x*Math.cos(m.dir)-z*Math.sin(m.dir);if(al>0&&al<l+.4&&Math.abs(ac)<1.25)if(f===X.me){if((f.y||0)<1.4){hurt(p);if(!live())return true}}else{f.icT=p;hit(f,14,{up:5,kb:8,from:p,color:'#bfeeff'})}}return t>.3},kill(){}})}else breath(p,m.dir,4.8,{h:.6*m.sz,foes:26,not:m,live});
     if(m.use>=2){const f=spit(m,m.dir+Math.PI*.8,5);if(f)f.open=1}back(m,1.7);m.open=1.1}}}
  else if(m.st=='bite'){m.v.copy(fwd(m.dir,12));{const x=X.me.pos.x-m.bo.x,z=X.me.pos.z-m.bo.z,s=Math.sin(m.dir),c=Math.cos(m.dir),l=x*s+z*c;if(d<1.35&&l>-.2&&l<4.8&&Math.abs(x*c-z*s)<1.2)hurt(m.pos)}if(m.st!='bite')return;if(m.t<=0){m.jaw=0;m.snap=.2;S.jar();back(m,1.4);m.open=.9;m.v.multiplyScalar(.2)}}
  else if(m.st=='float'){m.yaw+=dt*1.2;m.v.lerp(fwd(G.t*.7+m.ph,.8),Math.min(1,dt*.8));if(m.t<=0)land(m)}},
 tick(m,dt){
  // 준비하는 동안 가벼운 공격은 버티고, 센 공격에는 끊긴다. 끊기면 예고도 함께 거둔다
  if(m.on&&!m.puff&&(m.st=='aim'||m.st=='bite')&&(m.dz>0||m.vy>0||m.y>0)){if(m.brk){m.unwarn();m.st='go';m.t=1.2;m.open=1;m.jaw=0}else{m.dz=0;m.vy=m.y=0;if(m.st=='aim')m.v.set(0,0,0)}}m.brk=0;
  if(m.push){const q=m.push;m.push=0;m.v.copy(fwd(q.a,q.q));m.vy=0}
  if(m.on&&m.puff&&m.st!='float'){m.st='float';m.t=Math.max(.1,m.t)}
  // 영웅이 날린 버섯이 가까이 오면 덥석 받아 먹는다
  if(m.on&&!m.bel&&m.st!='bite'&&G.t-m.eT>1.2)for(const f of X.foes)if(f.on&&FOOD.includes(f.kind)&&G.t-(f.kT??-9)<.9&&G.t-(f.shot??-9)>1&&f.pos.distanceTo(m.pos)<m.r+f.r+.5&&(Math.hypot(f.v.x,f.v.z)>2.5||f.y>.4)){swallow(m,f);G.ult=Math.min(1,G.ult+.05);S.chain(0);break}
  if(m.bel)m.bel.pos.copy(m.pos);
  if(m.lid){m.snap*=Math.exp(-dt*7);m.jw+=((m.on?m.jaw:.5)-m.jw)*Math.min(1,dt*16);m.lid.rotation.x=-clamp(m.jw-m.snap*2,0,1.25);if(m.cr&&!m.hung){m.hung=1;const w=m.cr;m.g.updateMatrixWorld(true);m.lid.attach(w)}}
  const c=m.bel?TINT[m.bel.kind]:WH;m.col.lerp(c,Math.min(1,dt*8));for(const q of m.mts)q.color.copy(m.col);
  if(m.bel){const k=m.puff?1.28+.05*Math.sin(G.t*9):1.12;m.b.scale.multiplyScalar(k)}if(m.puff&&m.on){m.b.rotation.z+=Math.sin(G.t*2.6)*.22;if(Math.random()<.3)X.fx.p(m.pos.x+rnd(-.6,.6),m.y,m.pos.z+rnd(-.6,.6),0,-1,0,.5,.3,'#ffc6d8')}}});
