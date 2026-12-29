// 싸움터마다 다른 얼굴: 바닥, 빛, 피할 것. 스테이지의 zones 한 줄에 자료만 적으면 여기서 꺼내 쓴다
// fl {tex 덧깔 그림, tint 빛깔, cover 덮는 정도 0~1, sc 그림 크기, sz 얼룩 크기}  md {top mid bot fog sun si hs hg hi} 바꿀 빛만
// haz 는 바탕(../stage.js)이 부른다. 여기서는 옆에서 뿜는 입(breath)과 솟는 물기둥(geyser)만 보탠다
import * as THREE from 'three';
import {G,X,V,rnd,clamp,smooth,dirTo} from '../state.js';import {S} from '../sound.js';import {cx,hw,lim} from '../level.js';import {hurt} from '../combat.js';import {flame,safe} from '../hazards.js';import {tile} from '../ground.js';
// [모양, 빛깔] 여럿을 한 덩어리로
export const paint=(l,o)=>{const p=[],n=[],c=[],k=new THREE.Color;for(const[g,col]of l){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array);n.push(...q.attributes.normal.array);k.set(col);for(let i=0;i<q.attributes.position.count;i++)c.push(k.r,k.g,k.b)}const g=new THREE.BufferGeometry();for(const[a,v]of[['position',p],['normal',n],['color',c]])g.setAttribute(a,new THREE.Float32BufferAttribute(v,3));return new THREE.Mesh(g,new THREE.MeshLambertMaterial({vertexColors:true,...o}))};
// 이미 받아 둔 3D 하나를 키 h 로 맞춰 꺼낸다. 가운데가 0
export const model=(k,h,tint)=>()=>{const src=X.M[k].scene,b=new THREE.Box3().setFromObject(src),s=h/(b.max.y-b.min.y),c=b.getCenter(V()),g=new THREE.Group(),m=src.clone(true);m.traverse(o=>{if(o.isMesh)o.material=mat(k,o.material,tint)});m.position.sub(c);const q=new THREE.Group();q.add(m);q.scale.setScalar(s);g.add(q);return g};
const mats={};const mat=(k,m,tint='#ffffff')=>{const n=k+tint,o=mats[n];if(o&&o.map===m.map)return o;return mats[n]=new THREE.MeshLambertMaterial({map:m.map,color:tint})};
// ---------- 바닥 ----------
const texs={};const tex=n=>texs[n]||=new THREE.TextureLoader().load('assets/t_'+n+'.webp',t=>{t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.MirroredRepeatWrapping;t.anisotropy=8;t.needsUpdate=true});
const NOISE='float zh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}float zn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(zh(i),zh(i+vec2(1,0)),f.x),mix(zh(i+vec2(0,1)),zh(i+vec2(1,1)),f.x),f.y);}float zf(vec2 p){return zn(p)*.6+zn(p*2.3+7.)*.27+zn(p*5.1+3.)*.13;}';
export function ground(W,z,f){const p=[],uv=[],c=[],ix=[],K=[-1.1,-.97,-.6,-.3,0,.3,.6,.97,1.1],n=K.length,a=z.a-5,b=z.b+5;let r=0;for(let u=a;u<=b;u+=1,r++){const w=hw(-u),x=cx(-u),e=smooth(a,a+4,u)*(1-smooth(b-4,b,u));K.forEach((k,j)=>{p.push(x+k*w,.028,-u);uv.push((x+k*w)/(5.5*(f.sc||1)),-u/(5.5*(f.sc||1)));const s=1-.16*Math.abs(k);c.push(s,s,s,Math.abs(k)>1?0:e);if(u<b&&j<n-1){const i=r*n+j;ix.push(i,i+1,i+n,i+1,i+n+1,i+n)}})}
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setAttribute('color',new THREE.Float32BufferAttribute(c,4));g.setIndex(ix);g.computeVertexNormals();
 const m=new THREE.MeshLambertMaterial({map:f.nm?tile(f.tex):tex(f.tex),normalMap:f.nm?tile(f.tex+'_n',false):null,color:f.tint??0xffffff,vertexColors:true,transparent:true,depthWrite:false}),cv=(1-(f.cover??.6)).toFixed(3),sz=(1/(f.sz||3)).toFixed(3),sd=(z.a*1.7).toFixed(1);
 m.onBeforeCompile=s=>{s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 zw;').replace('#include <begin_vertex>','#include <begin_vertex>\nzw=position.xz;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec2 zw;'+NOISE).replace('#include <color_fragment>',`#include <color_fragment>\nfloat zq=zf(zw*${sz}+${sd})*.86+.07;float zl=dot(diffuseColor.rgb,vec3(.33))*.16;diffuseColor.a*=smoothstep(${cv}-.05,${cv}+.05,zq+zl-.05);diffuseColor.rgb*=.8+.2*smoothstep(${cv},${cv}+.12,zq);`)};m.customProgramCacheKey=()=>'zone'+(f.nm||0)+cv+sz+sd;
 const q=new THREE.Mesh(g,m);q.receiveShadow=true;q.renderOrder=.3;W.add((a+b)/2,q);return q}
// ---------- 빛 ----------
const tc=new THREE.Color;const KEY=['top','mid','bot','fog','sun','hs','hg'];
function light(W,md,k){const dm=1-.72*G.dk,un=W.sky.material.uniforms,to=(c,q,d=1)=>{if(md[q]!=null)c.lerp(tc.copy(md['_'+q]||=new THREE.Color(md[q])).multiplyScalar(d),k)};to(un.a.value,'top',dm);to(un.b.value,'mid',dm);to(un.c.value,'bot',dm);to(W.top.fog.color,'fog',dm);to(W.sun.color,'sun');to(W.hem.color,'hs');to(W.hem.groundColor,'hg');if(md.si!=null)W.sun.intensity+=(md.si*(1-.75*G.dk)-W.sun.intensity)*k;if(md.hi!=null)W.hem.intensity+=(md.hi*(1-.62*G.dk)-W.hem.intensity)*k;if(md.lamp!=null)W.lamp.intensity+=(md.lamp*(1-G.dk)-W.lamp.intensity)*k}
// ---------- 피할 것: 바탕의 넷(../hazards.js)에 보태는 것. 자료에는 haz:[[breath({…}),{gap:5}]] 처럼 적는다 ----------
let Z=null;const clampA=(a,b,m)=>b+clamp(Math.atan2(Math.sin(a-b),Math.cos(a-b)),-m,m);
// 싸움터 옆에 세운 입에서 뿜는다. mode 없으면 영웅을 겨누어 한 번, twice 두 번, sweep 비질하듯 셋, cross 모든 입이 곧게 한꺼번에.
// mouth 는 +z 를 보는 3D(바닥이 0), at 은 [[싸움터 길이의 몇 할, 어느 쪽]], 나머지는 flame 에 그대로
export const breath=({mouth,at=[[.3,-1],[.72,1]],mode,...o})=>Object.assign(()=>{const me=X.me,l=Z?.mouths?.slice().sort((a,b)=>Math.abs(a.p.z-me.pos.z)-Math.abs(b.p.z-me.pos.z));if(!l)return;const q=l[0],aim=()=>clampA(dirTo(q.p,me.pos),q.yaw,.55),go=(m,y,x)=>Object.assign(flame(m.p.clone(),y,{len:7.5,w:1.8,T:1.15,...o,...x})||{},{hz:1}),wait=(t,f)=>X.haz.push({t,foe:1,hz:1,kill(){},f(){if(G.phase=='fight')f()}});
 if(mode=='cross')for(const m of l)go(m,m.yaw,{len:hw(m.p.z)*2});else{const y=aim();if(mode=='sweep'){const s=Math.random()<.5?-1:1;[-1,0,1].forEach((i,n)=>n?wait(n*.4,()=>go(q,y+i*s*.42,{life:.45})):go(q,y+i*s*.42,{life:.45}))}else{go(q,y);if(mode=='twice')wait(1,()=>go(q,aim(),{T:1}))}}},{mouth,at});
// 바닥에서 솟는 물기둥이나 김. 셋이 영웅 쪽으로 차례로 다가온다
export const geyser=({n=3,r=1.25,T=1.1,col='#bff4ff'}={})=>()=>{const me=X.me,a=rnd(0,6.28);for(let i=0;i<n;i++){const c=V(me.pos.x+Math.sin(a)*(n-1-i)*r*2,0,me.pos.z+Math.cos(a)*(n-1-i)*r*2),t=T+i*.306;lim(c,.7);const w=X.fx.warn('circle',c,0,r,0,t);X.haz.push({t,foe:1,hz:1,f(){if(G.phase!='fight')return;X.fx.pillar(c,r*.8,5,col,.5);X.fx.ring(c,r*1.4,'#ffffff',.3);S.whoosh();for(let k=0;k<12;k++){const q=rnd(0,6.28);X.fx.p(c.x+Math.cos(q)*r*.4,.2,c.z+Math.sin(q)*r*.4,Math.cos(q)*2,rnd(6,11),Math.sin(q)*2,.7,.5,k%2?col:'#ffffff',16)}if(me.pos.distanceTo(c)<r+.1&&(me.y||0)<1.6)hurt(c);for(const f of X.foes)if(f.on&&f!==X.boss&&f.pos.distanceTo(c)<r+f.r*.6)f.take(6,rnd(0,6.28),1,9)},kill(){for(const e of w)e.kill=1}})}};
// 영웅 둘레 4미터에 피할 자리가 35%보다 적으면 새 공격을 시작하지 않는다. 졸개는 ST.cap 만 보므로 거기서 0을 준다
let rk='',rv=1;export const room=()=>{const k=G.t+'/'+X.fx.live.length+'/'+X.haz.length;if(k!=rk){rk=k;rv=X.me&&G.phase=='fight'?safe(X.me.pos,4):1}return rv>=.35};
// 스테이지 자료에 바닥, 빛, 장식을 입힌다. export default zoned({...})
export function zoned(s){const wrap=(k,f)=>{const o=s[k];s[k]=function(...a){o?.apply(this,a);f.apply(this,a)}},cap=s.cap||3;
 Object.defineProperty(s,'cap',{get:()=>room()?cap:-1});
 wrap('dress',function(W){for(const z of this.zones){if(z.fl)for(const f of[].concat(z.fl))ground(W,z,f);const h=z.haz?.find(h=>h[0].mouth)?.[0];z.mouths=null;if(h)z.mouths=h.at.map(([k,sd])=>{const u=z.a+(z.b-z.a)*k,x=cx(-u)+sd*(hw(-u)+.3),m=h.mouth();m.position.set(x,m.position.y,-u);m.rotation.y=-sd*Math.PI/2;W.add(u,m);return{p:V(x-sd*.7,0,-u),yaw:-sd*Math.PI/2}});z.deco?.(W,z)}});
 wrap('tick',function(W){const u=X.me?-X.me.pos.z:-99;for(const z of this.zones){if(!z.md)continue;const k=smooth(z.a-9,z.a-1,u)*(1-smooth(z.b+1,z.b+9,u));if(k>.01)light(W,z.md,k)}});
 wrap('upd',()=>{for(const f of X.foes)if(!f.on&&f.w0){for(const e of f.w0)e.kill=1;f.w0=null}}); // 뛰다가 풀려난 졸개의 예고
 wrap('enter',function(i){Z=this.zones[i]});return s}
// 졸개가 뛰거나 돌진하다 뜨거나 맞으면 공격과 예고를 함께 거둔다. tick 에서 부른다
export const halt=(m,keep=()=>{})=>{if(m.w)m.w0=m.w;const b=m.fly?m.fly+.3:.05;if(m.on&&m.st!='go'&&m.st!='rest'&&(m.y>b||m.t<-.1||m.dz>.15&&m.st!='aim')){for(const e of m.w0||[])e.kill=1;m.w=m.w0=null;m.st='go';m.t=rnd(.6,1);m.dive=1;m.pitch=0;keep(m)}};
