// 10번의 규칙 「내 그림자」: 내가 친 자리에서 1초 뒤 달그림자가 같은 공격을 한 번 더 한다(피해 4할)
// heroes.js 의 area 와 strip 이 X.echo, X.echoL 을 부른다. 보스가 그림자를 빼앗으면(foe) 그 공격이 나에게 온다
import * as THREE from 'three';
import {G,X,V,S16,rnd} from '../state.js';import {S} from '../sound.js';import {near,along,hit,num,hurt,boom} from '../combat.js';import {ST} from '../level.js';import {lateRun} from '../boss.js';import {behindHero} from '../fx.js';
export const DLY=S16*10,K=.4;const SV='#dfe8ff';
export const sh={on:false,foe:false,n:0};
let q=[],rec=[],rt=0,busy=0,gh={},cd=0,fc=0;
const ST_=['atk','skill','slam','ult'];
// ---------- 은빛 자리 표시: 하나의 묶음으로 그린다 ----------
const N=12;let rg;
const rings=()=>{if(!rg){const g=new THREE.RingGeometry(.88,1,40).rotateX(-Math.PI/2),m=new THREE.MeshBasicMaterial({color:0xe6edff,transparent:true,opacity:.34,depthWrite:false});rg=new THREE.InstancedMesh(g,m,N);rg.frustumCulled=false;rg.renderOrder=2}return rg};
const O=new THREE.Object3D();
// ---------- 은빛 몸: 영웅의 뼈를 그대로 베낀 반투명한 몸 ----------
function body(me){let b=gh[me.k];if(b)return b;const mt=new THREE.ShaderMaterial({...behindHero,transparent:true,depthWrite:false,uniforms:{c:{value:new THREE.Color(0xdfe8ff)},o:{value:0}},vertexShader:'#include <common>\n#include <skinning_pars_vertex>\nvarying vec3 n_,v_;void main(){\n#include <beginnormal_vertex>\n#include <skinbase_vertex>\n#include <skinnormal_vertex>\n#include <begin_vertex>\n#include <skinning_vertex>\nvec4 m=modelViewMatrix*vec4(transformed,1.);v_=-m.xyz;n_=normalize(normalMatrix*objectNormal);gl_Position=projectionMatrix*m;}',fragmentShader:'uniform vec3 c;uniform float o;varying vec3 n_,v_;void main(){float r=1.-abs(dot(normalize(n_),normalize(v_)));gl_FragColor=vec4(c,o*(.16+.84*pow(r,1.5)));\n#include <colorspace_fragment>\n}'});
 const g=new THREE.Group(),src=me.body,cp=src.clone(true),A=[],B=[];src.traverse(o=>A.push(o));cp.traverse(o=>B.push(o));
 const map=new Map(A.map((o,i)=>[o,B[i]]));B.forEach((o,i)=>{if(!o.isMesh)return;if(o.isSprite){o.visible=false;return}o.material=mt;o.castShadow=false;o.frustumCulled=false;o.renderOrder=4;if(o.isSkinnedMesh)o.bind(new THREE.Skeleton(A[i].skeleton.bones.map(x=>map.get(x)),A[i].skeleton.boneInverses),A[i].bindMatrix)});
 g.add(cp);g.visible=false;return gh[me.k]={g,A,B,mt,src}}
const snap=(me,b,h)=>{h??={a:new Float32Array(b.A.length*7)};const a=h.a;b.A.forEach((o,i)=>{o.position.toArray(a,i*7);o.quaternion.toArray(a,i*7+3)});h.t=rt;h.on=ST_.includes(me.st)&&me.g.visible;h.x=me.pos.x;h.z=me.pos.z;h.yaw=me.yaw;return h};
export function reset(on=true){q=[];rec=[];rt=0;busy=0;cd=0;fc=0;sh.on=on;sh.foe=false;sh.n=0;for(const k in gh){const g=gh[k].g;gh[k].mt.uniforms.o.value=0;g.visible=false;g.removeFromParent()}if(rg){rg.count=0;rg.removeFromParent()}}
const add=o=>{if(ST.no!=10){X.echo=X.echoL=null;return}if(busy||!sh.on||G.mode!='fight')return;const l=q.at(-1);
 // 빼앗긴 그림자는 내가 친 자리를 주황으로 물들이고 1초 뒤 나를 친다. 치고 물러나면 피한다
 if(sh.foe){if(G.t-fc>1.75){fc=G.t;const c=V(X.me.pos.x*.55+o.p.x*.45,0,X.me.pos.z*.55+o.p.z*.45);const w=X.fx.warn('circle',c,0,1.75,0,DLY),off=()=>{for(const e of w)e.kill=1};let t=0;lateRun(9,dt=>{if(!sh.foe){off();return true}t+=dt;if(t<DLY)return false;boom(c,1.5,.2);X.fx.slash(c,rnd(0,6),{r:2.2,color:'#5a62d8',life:.26,ang:3.6,y:.8});S.slash(2);if(X.me.pos.distanceTo(c)<1.9&&(X.me.y||0)<1.6)hurt(c);return true},off)}return}
 // 잇따라 치는 것은 한 번으로 모은다
 if(l&&l.t>DLY-.16&&l.L===o.L&&Math.hypot(l.p.x-o.p.x,l.p.z-o.p.z)<1.1){l.d+=o.d;l.r=Math.max(l.r,o.r);l.up=Math.max(l.up,o.up);return}q.push({...o,t:DLY})};
export const hook=()=>{X.echo=(p,r,d,o)=>add({p:V(p.x,0,p.z),r,d:d.call?14:d,up:o.up||0});X.echoL=(p,yaw,L,r,d,o)=>add({p:V(p.x,0,p.z),yaw,L,r,d:d.call?d({}):d,up:o.up||0})};
function fire(e){const fx=X.fx,c=e.L?e.p.clone().add(V(Math.sin(e.yaw)*e.L/2,0,Math.cos(e.yaw)*e.L/2)):e.p,l=e.L?along(e.p,e.yaw,e.L,e.r):near(e.p,e.r),R=Math.min(e.r,3.4);
 if(e.L)fx.streak(e.p,e.p.clone().add(V(Math.sin(e.yaw)*e.L,0,Math.cos(e.yaw)*e.L)),e.r*1.1,SV,.26,.7);else fx.slash(c,q.length*2.1,{r:R*1.05,color:SV,life:.2,ang:3.6,y:.7});
 if(!l.length)return;busy=1;const u=G.ult,f=G.fin,n=G.order.length;G.fin=0;for(const o of l)hit(o,e.d*K,{stopMs:14,kb:.6,up:Math.min(6,e.up*.6),color:SV,size:1.2,sh:.04,quiet:true,snd:false,from:e.p});G.ult=Math.min(1,u+.25*(G.order.length-n));G.fin=f;busy=0;sh.n+=l.length;S.seed(sh.n);if(l.length>=3&&G.t-cd>1.2){cd=G.t;num(V(c.x,2.7,c.z),'그림자 '+l.length+'!','#e8eeff',1.32)}}
export function upd(dt){const me=X.me;if(!me||!sh.on)return;const b=body(me);const W=X.world.s;if(b.g.parent!==W)W.add(b.g);const R=rings();if(R.parent!==W)W.add(R);
 rt+=dt;let h0;while(rec.length>1&&rec[1].t<=rt-DLY)h0=rec.shift();rec.push(snap(me,b,h0));
 for(let i=q.length-1;i>=0;i--){const e=q[i];if((e.t-=dt)<=0){q.splice(i,1);fire(e)}}
 let n=0;for(const e of q){if(n>=N)break;const c=e.L?e.L/2:0,k=e.t/DLY;O.position.set(e.p.x+Math.sin(e.yaw||0)*c,.065,e.p.z+Math.cos(e.yaw||0)*c);O.rotation.set(0,e.yaw||0,0);const s=Math.min(e.r,3.4)*(.62+.38*k);O.scale.set(s,1,e.L?e.L/2:s);O.updateMatrix();R.setMatrixAt(n++,O.matrix)}R.count=n;R.instanceMatrix.needsUpdate=true;
 const h=rec[0],on=h&&h.on&&rt>DLY*.9&&h.t<=rt-DLY+.1&&G.mode=='fight',u=b.mt.uniforms.o;u.value+=((on?(sh.foe?.95:.72):0)-u.value)*Math.min(1,dt*18);b.mt.uniforms.c.value.set(sh.foe?0x3a3f9a:0xdfe8ff);b.g.visible=u.value>.03;
 if(b.g.visible&&h){b.g.position.set(h.x,0,h.z);b.g.rotation.y=h.yaw;b.B.forEach((o,i)=>{o.position.fromArray(h.a,i*7);o.quaternion.fromArray(h.a,i*7+3)})}}
export const drop=()=>{q=[];if(rg)rg.count=0};
