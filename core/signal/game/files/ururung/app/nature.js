// 숲을 이루는 것: 밤나무, 풀포기, 고사리, 낙엽 더미. 모양은 여기서 짜고 겉은 오려 붙이는 그림으로 입힌다
import * as THREE from 'three';
import {X} from './state.js';import {tile} from './ground.js';import {peek} from './level.js';
const rng=s=>()=>{s=(s*16807)%2147483647;return s/2147483647},V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z);
export const wind={value:0},foot={value:new THREE.Vector4(0,0,0,0)}; // 바람의 때, 영웅이 풀을 헤치는 자리
class Buf{constructor(){this.p=[];this.n=[];this.u=[];this.c=[];this.i=[]}
 geo(){const g=new THREE.BufferGeometry;for(const[k,a,s]of[['position',this.p,3],['normal',this.n,3],['uv',this.u,2],['color',this.c,3]])g.setAttribute(k,new THREE.Float32BufferAttribute(a,s));g.setIndex(this.i);return g}}
// 굽은 줄기 하나. pts 는 [가운데, 굵기], 밑동 줄기는 뿌리 쪽이 물결친다
function limb(B,pts,sd,root){const C=new THREE.CatmullRomCurve3(pts.map(q=>q[0])),R=t=>{const k=t*(pts.length-1),i=Math.min(pts.length-2,k|0);return pts[i][1]+(pts[i+1][1]-pts[i][1])*(k-i)},m=root?11:5,b0=B.p.length/3,L=C.getLength();let N=V(1,0,0);
 for(let j=0;j<=m;j++){const t=j/m,c=C.getPointAt(t),T=C.getTangentAt(t),b=T.clone().cross(N).normalize();N=b.clone().cross(T).normalize();for(let i=0;i<=sd;i++){const a=i/sd*6.283,fl=root?Math.exp(-c.y*2.1):0,k=R(t)*(1+fl*(.55+.55*Math.pow(Math.abs(Math.cos(a*2.5+.6)),1.5))+(root?.07*Math.sin(a*3+c.y*2.2):0)),d=N.clone().multiplyScalar(Math.cos(a)).addScaledVector(b,Math.sin(a));B.p.push(c.x+d.x*k,c.y+d.y*k,c.z+d.z*k);B.n.push(d.x,d.y,d.z);B.u.push(i/sd*(root?2:1),root?Math.min(.97,c.y/3.6):.35+t*L/3.6);const s=root?.62+.38*Math.min(1,c.y/1.3):.8;B.c.push(s,s,s);if(j<m&&i<sd){const q=b0+j*(sd+1)+i;B.i.push(q,q+sd+1,q+1,q+1,q+sd+1,q+sd+2)}}}}
// 밤나무. fall 은 단풍이 든 정도 0~1. 키 6미터쯤, 원점은 밑동
export function chestnutTree(seed,fall){const r=rng(seed*7919+13),S=(a,b)=>a+r()*(b-a),W=new Buf,L=new Buf,ln=S(-.35,.35),lz=S(-.3,.3);
 const top=V(ln*1.6,3.1,lz*1.6);limb(W,[[V(0,-.25,0),.36],[V(ln*.2,.7,lz*.3),.29],[V(ln*1.2,1.8,lz*.6),.23],[top,.17]],9,true);
 const cl=[[V(ln*1.8,5.05,lz*1.7),1.5]];const n=5,a0=S(0,6.28);for(let i=0;i<n;i++){const a=a0+i/n*6.283+S(-.25,.25),R=S(1.35,1.85),h=S(3.15,4.35),e=V(top.x+Math.cos(a)*R,h,top.z+Math.sin(a)*R);limb(W,[[V(top.x*.8,2.2+S(0,.6),top.z*.8),.13],[top.clone().lerp(e,.5).add(V(0,-.1,0)),.09],[e,.035]],5,false);cl.push([e.clone().add(V(0,.25,0)),S(1.0,1.3)])}
 const o=V(),d=V(),x=V(),y=V(),q=new THREE.Quaternion,mid=V(ln*1.7,4,lz*1.7);
 for(const[c,R]of cl){const m=R>1.4?40:23,tint=S(-.22,.22);for(let i=0;i<m;i++){const v=1-2*(i+.5)/m*.86,w=Math.sqrt(1-v*v),a=i*2.4+R*9;d.set(Math.cos(a)*w,v,Math.sin(a)*w);o.copy(c).addScaledVector(d,R*S(.62,.94));o.y-=.12*R*(1-v);
   // 잎판은 바깥을 보되 조금씩 누워 겹친다
   const f=d.clone().add(V(S(-.5,.5),S(-.05,.75),S(-.5,.5))).normalize();y.set(d.x*.6+S(-.4,.4),-.55+S(-.3,.3),d.z*.6+S(-.4,.4));y.addScaledVector(f,-y.dot(f)).normalize();x.crossVectors(y,f);
   const s=S(.62,.86)*(R>1.4?1.12:1),sun=(o.y-3.2)/3+tint+S(-.22,.22),au=sun<fall*1.5-.35,cell=au?2:r()<.12?3:sun>.55||r()<.32?1:0,ux=cell%2*.5,uy=cell>1?0:.5,out=o.clone().sub(mid).normalize().lerp(d,.45).normalize(),dep=Math.min(1,Math.max(0,o.clone().sub(mid).length()/2.3)),b=(.50+.50*dep)*(.80+.24*Math.min(1,Math.max(0,(o.y-2.6)/2.6))),k0=L.p.length/3;
   for(const[i1,j1]of[[-1,-1],[1,-1],[1,1],[-1,1]]){const e=i1*j1*.05;L.p.push(o.x+x.x*i1*s+y.x*j1*s+f.x*e,o.y+x.y*i1*s+y.y*j1*s+f.y*e,o.z+x.z*i1*s+y.z*j1*s+f.z*e);L.n.push(out.x,out.y,out.z);L.u.push(ux+(i1*.49+.5)*.5,uy+(j1*.49+.5)*.5);L.c.push(b,b,b*.96)}
   L.i.push(k0,k0+1,k0+2,k0,k0+2,k0+3)}}
 return[W.geo(),L.geo()]}
// 오려 붙이는 겉면. 바람에 흔들리고, 뒷면도 앞면처럼 빛을 받으며, 해를 등진 잎은 속이 비친다
const cut=(img,{sway,low=0,thru=.35,at=.42,...o})=>{const m=new THREE.MeshLambertMaterial({map:img,alphaTest:at,side:THREE.DoubleSide,vertexColors:true,...o});
 const vert=s=>{s.uniforms.wd=wind;s.uniforms.fo=foot;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nuniform float wd;uniform vec4 fo;').replace('#include <begin_vertex>',`#include <begin_vertex>
vec4 wp=vec4(transformed,1.);
#ifdef USE_INSTANCING
wp=instanceMatrix*wp;
#endif
float sw=${low?'max(0.,transformed.y)*'+sway.toFixed(3):sway.toFixed(3)};transformed.x+=sw*(sin(wd*1.3+wp.x*.6+wp.z*.45)+.45*sin(wd*3.1+wp.z*2.3+wp.y*3.));transformed.z+=sw*.6*cos(wd*1.1+wp.x*.8+wp.y);
${low?'vec2 aw=wp.xz-fo.xy;float ad=length(aw);float push=(1.-smoothstep(.2,1.1,ad))*max(0.,transformed.y)*.9*fo.z;transformed.xz+=aw/max(ad,.05)*push;transformed.y-=push*.45;':''}`)};
 m.onBeforeCompile=s=>{vert(s);s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>',THREE.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;','')).replace('#include <opaque_fragment>',`
#if NUM_DIR_LIGHTS>0
outgoingLight+=diffuseColor.rgb*directionalLights[0].color*pow(saturate(dot(-normal,directionalLights[0].direction)*.5+.5),2.)*${thru.toFixed(2)}*.32;
#endif
#include <opaque_fragment>`)};m.customProgramCacheKey=()=>'cut'+[sway,low,thru].join();return m};
const TL=new THREE.TextureLoader,pics={},pic=n=>pics[n]||=TL.load('assets/n_'+n+'.webp',t=>{t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;t.needsUpdate=true});
let mats=null;const mat=()=>mats||={leaf:peek(cut(pic('leaf'),{sway:.022,at:.38}),.72),grass:peek(cut(pic('grass'),{sway:.10,low:1,thru:.25}),.45),heap:cut(pic('grass'),{sway:0,thru:.1}),bark:peek(new THREE.MeshLambertMaterial({map:tile('bark'),normalMap:tile('bark_n',false),vertexColors:true}),.72)};
// 자리 목록을 구역마다 한 번에 그린다. list {u,x,y,s,r,c}
function sow(W,g,m,list,{cast=false,recv=true}={}){const by=new Map;for(const it of list){const c=W.chunks.find(c=>it.u>=c.u&&it.u<c.u+12);if(c)(by.get(c)||by.set(c,[]).get(c)).push(it)}const o=new THREE.Object3D,C=new THREE.Color;for(const[c,l]of by){const q=new THREE.InstancedMesh(g,m,l.length);l.forEach((it,i)=>{o.position.set(it.x,it.y||0,-it.u);o.rotation.set(0,it.w?0:it.r||0,0);it.w?o.scale.set(it.w,it.s,1):o.scale.setScalar(it.s||1);o.updateMatrix();q.setMatrixAt(i,o.matrix);if(it.c)q.setColorAt(i,C.set(it.c))});q.castShadow=cast;q.receiveShadow=recv;q.computeBoundingSphere();if(l[0].w){q.frustumCulled=false;q.renderOrder=4}c.g.add(q)}}
let kinds=null;
export function forest(W,list){kinds||=[[3,.15],[11,.55],[23,.95]].map(([s,f])=>chestnutTree(s,f));const M=mat();kinds.forEach(([w,l],i)=>{const q=list.filter((_,j)=>j%3==i);sow(W,w,M.bark,q,{cast:true});sow(W,l,M.leaf,q,{cast:true})})}
// 십자로 엇갈린 판 셋. cell 그림판의 자리, w 너비, h 높이
function clump(cell,w,h){const B=new Buf,ux=cell%2*.5,uy=cell>1?0:.5;for(let k=0;k<3;k++){const a=k*1.047+.2,c=Math.cos(a)*w/2,s=Math.sin(a)*w/2,b=B.p.length/3,z=(k-1)*.05;for(const[i,j]of[[-1,0],[1,0],[1,1],[-1,1]]){const ln=j*.16*(k-1);B.p.push(c*i-s*ln,j*h-.03,s*i+c*ln+z);B.n.push(0,1,0);B.u.push(ux+(i*.49+.5)*.5,uy+(.01+j*.98)*.5);const q=j?1.12:.42;B.c.push(q,q,q)}B.i.push(b,b+1,b+2,b,b+2,b+3)}return B.geo()}
let tufts=null;export function meadow(W,list){tufts||=[clump(0,.95,.72),clump(1,.85,.62),clump(2,1.15,.72)];const m=mat().grass;tufts.forEach((g,i)=>sow(W,g,m,list.filter(q=>q.k==i)))}
// 낙엽 더미: 볼록한 판 한 장에 그림을 덮는다
export function heapGeo(){const B=new Buf,n=6,m=14;for(let j=0;j<=n;j++)for(let i=0;i<=m;i++){const t=j/n,a=i/m*6.283,h=.30*(1-t*t)*(1+.18*Math.sin(a*3+t*4))+.025;B.p.push(Math.cos(a)*t*.62,h,Math.sin(a)*t*.62);const y=1/Math.hypot(1,t*.9);B.n.push(Math.cos(a)*t*.9*y,y,Math.sin(a)*t*.9*y);B.u.push(.75+Math.cos(a)*t*.243,.25+Math.sin(a)*t*.243);const s=1.05-.2*t;B.c.push(s,s,s);if(j<n&&i<m){const q=j*(m+1)+i;B.i.push(q,q+1,q+m+1,q+1,q+m+2,q+m+1)}}return B.geo()}
export const heapMat=()=>mat().heap;
export function freeNature(){for(const k in pics)pics[k].dispose()}
export const natureTick=(dt)=>{wind.value+=dt;const m=X.me;m?foot.value.set(m.pos.x,m.pos.z,m.y>1?0:1,0):foot.value.set(0,0,0,0)};
// 나뭇잎 사이로 비껴드는 빛줄기. 땅에 닿기 전에 옅어져 바닥의 예고를 흐리지 않는다
const AX=V(-8,17,7).normalize();
export function shafts(W,list,color=0xffdc9a){const g=new THREE.PlaneGeometry(1,1),m=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,uniforms:{c:{value:new THREE.Color(color)},t:wind,ax:{value:AX}},
 vertexShader:'uniform vec3 ax;varying vec2 v;varying float k,z;void main(){v=uv;vec3 o=instanceMatrix[3].xyz;float w=instanceMatrix[0].x,h=instanceMatrix[1].y;k=o.x*3.+o.z;vec3 s=normalize(cross(ax,cameraPosition-o));vec4 q=viewMatrix*vec4(o+s*position.x*w+ax*(position.y+.5)*h,1.);z=-q.z;gl_Position=projectionMatrix*q;}',
 fragmentShader:'uniform vec3 c;uniform float t;varying vec2 v;varying float k,z;void main(){float x=v.x*2.-1.;float a=(1.-x*x);a*=a*(.72+.28*sin(v.x*17.+k)+.18*sin(v.x*41.+k*2.));a*=smoothstep(0.,.45,v.y)*(1.-smoothstep(.55,1.,v.y));a*=.8+.2*sin(t*.7+k);a*=smoothstep(5.,10.,z)*(1.-smoothstep(26.,44.,z));gl_FragColor=vec4(c,a*.22);}'});
 sow(W,g,m,list,{recv:false});}
