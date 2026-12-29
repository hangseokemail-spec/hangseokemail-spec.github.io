// 고양이(오퍼스 A) '기쁨': 웅크림 → 뜀 → 내려앉음. 뜬 동안은 포물선, 귀·꼬리·앞발 끝은 용수철로 뒤따라감
import * as T from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
export const DUR=1.75, T0=.375, T1=.875, H=.30;
const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),S=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)},L=(a,b,t)=>a+(b-a)*t;
const keys=(t,k)=>{for(let i=1;i<k.length;i++)if(t<=k[i][0])return L(k[i-1][1],k[i][1],S(k[i-1][0],k[i][0],t));return k[k.length-1][1]};
export async function load(url){
  const g=await new GLTFLoader().loadAsync(url);let m;g.scene.traverse(o=>{if(o.isSkinnedMesh)m=o});
  const f=m.material.map,b=m.material.emissiveMap;f.anisotropy=b.anisotropy=8;
  const up={value:0};const mat=new T.MeshBasicMaterial({map:f});
  mat.onBeforeCompile=s=>{s.uniforms.bk={value:b};s.uniforms.up=up;
    s.vertexShader='uniform float up;attribute vec2 _fb;attribute vec2 uv1;varying vec2 vB;varying vec2 vF;varying vec3 vN;varying vec3 vNo;\n'+s.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\nvB=uv1;vF=_fb;vNo=normal;').replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed.x+=_fb.y*up;').replace('#include <project_vertex>','#include <project_vertex>\nvec3 nn=normal;mat4 bm=bindMatrixInverse*(skinWeight.x*boneMatX+skinWeight.y*boneMatY+skinWeight.z*boneMatZ+skinWeight.w*boneMatW)*bindMatrix;vN=normalize(mat3(modelMatrix)*mat3(bm)*nn);');
    s.fragmentShader='uniform sampler2D bk;varying vec2 vB;varying vec2 vF;varying vec3 vN;varying vec3 vNo;\n'+s.fragmentShader.replace('#include <map_fragment>',
     `vec4 a=texture2D(map,vMapUv),c=texture2D(bk,vB);diffuseColor.rgb*=mix(c.rgb,a.rgb,smoothstep(.15,.85,vF.x));
      // 그림에 이미 든 빛은 그대로 두고, 몸이 돌거나 팔이 움직여 달라진 만큼만 밝기를 바꿈
      vec3 li=normalize(vec3(-.35,.8,.55));diffuseColor.rgb*=1.+.34*(dot(normalize(vN),li)-dot(normalize(vNo),li));`)};
  m.material=mat;m.frustumCulled=false;const B={};g.scene.traverse(o=>{if(o.isBone)B[o.name]=o});const P0={};for(const k in B)P0[k]=B[k].position.clone();
  return {root:g.scene,B,P0,m,up}}
// 시각 t(0~DUR)의 큰 움직임
export function pose(t){
  const air=t>T0&&t<T1,u=cl((t-T0)/(T1-T0)),y=air?4*H*u*(1-u):0;
  const dip=keys(t,[[0,0],[.26,.085],[T0,-.015],[T1,0],[T1+.09,.095],[T1+.27,-.012],[T1+.42,.008],[T1+.56,0],[DUR,0]]);
  const st=keys(t,[[0,0],[.26,-.075],[T0,.07],[T0+.25,.0],[T1,.035],[T1+.09,-.10],[T1+.27,.03],[T1+.42,-.01],[T1+.58,0],[DUR,0]]);
  const arm=keys(t,[[0,.62],[.26,.78],[T0+.06,-.92],[T0+.26,-1.08],[T1,-.72],[T1+.14,.42],[T1+.32,.74],[T1+.5,.6],[DUR,.62]]);
  const back=keys(t,[[0,0],[.26,.42],[T0+.05,-.2],[T1,-.1],[T1+.12,-.35],[T1+.4,0],[DUR,0]]);
  const lean=keys(t,[[0,0],[.26,.16],[T0+.05,-.10],[T0+.25,-.05],[T1,.02],[T1+.1,.15],[T1+.32,-.025],[T1+.5,0],[DUR,0]]);
  const head=keys(t,[[0,0],[.26,-.05],[T0+.06,-.20],[T0+.25,-.14],[T1,-.02],[T1+.12,.10],[T1+.34,-.05],[T1+.52,0],[DUR,0]]);
  const tuck=keys(t,[[0,0],[T0,0],[T0+.22,1],[T1-.03,.15],[T1,0],[DUR,0]]);
  const yaw=keys(t,[[0,0],[.26,-.10],[T0+.25,.24],[T1+.1,.12],[T1+.5,0],[DUR,0]]);
  const roll=keys(t,[[0,0],[T0,0],[T0+.25,.09],[T1+.1,.03],[T1+.4,0],[DUR,0]]);
  return {y,dip,st,arm,back,lean,head,tuck,yaw,roll}}
export function apply(c,p,s){const {B,P0,root}=c,k=1+p.st,w=1/Math.sqrt(k);
  root.rotation.y=p.yaw;B.hip.position.y=P0.hip.y-p.dip+p.y;B.hip.rotation.set(0,0,p.roll);
  B.body.scale.set(w,k,w);B.body.rotation.set(p.lean,0,0);
  B.head.scale.set(1/w,1/k,1/w);B.head.rotation.set(p.head-p.lean*.6+s.head[0],0,p.roll*.7+s.head[1]);
  for(const[d,l]of[[-1,'L'],[1,'R']]){const f=l=='R'?1:.94;
    const up=c.up.value=S(.25,-1.05,p.arm)||0;B['arm'+l].position.set(P0['arm'+l].x-d*.02*up,P0['arm'+l].y+.022*up,P0['arm'+l].z);B['arm'+l].rotation.set(p.back,0,-d*p.arm*f);B['hand'+l].rotation.set(0,0,-d*(p.arm*.22+s.hand[0]));
    // 발은 땅에 붙어 있고 다리만 눌림
    const len=.16,q=p.y>0?1+.1*(1-p.tuck):cl((len-p.dip)/len,.35,1.15);B['leg'+l].scale.set(1/Math.sqrt(q),q,1/Math.sqrt(q));
    B['leg'+l].rotation.set(-p.tuck*(l=='R'?.45:-.25),0,d*p.tuck*(l=='R'?.55:.12));B['leg'+l].position.y=P0['leg'+l].y+p.tuck*.02;
    B['ear'+l].rotation.set(s.ear[0]*.6,0,-d*s.ear[0]*.55)}
  for(let i=0;i<4;i++)B['tail'+i].rotation.set(-s['t'+i][0]*.9,s['t'+i][1]*.7,s['t'+i][0]*.55)}
// 용수철: 몸이 갑자기 오르내리면 늦게 따라오는 부위
export function springs(){const s={};const mk=(n,k,d)=>s[n]={x:0,v:0,k,d,z:0,w:0};mk('ear',420,17);mk('hand',300,16);mk('head',500,30);for(let i=0;i<4;i++)mk('t'+i,150-i*18,8.5-i*.6);
  let py=null,vy=0;return{step(p,dt){const Y=p.y-p.dip+p.st*.35;if(py===null)py=Y;const v=(Y-py)/dt,a=cl((v-vy)/dt,-26,26);py=Y;vy=v;
    const o={};for(const n in s){const q=s[n],g=n[0]=='t'?.34+.1*+n[1]:n=='ear'?.62:n=='hand'?.5:.16;const f=-a*g*2.2-v*(n[0]=='t'?6:3);
      q.v+=(f-q.k*q.x-q.d*q.v)*dt;q.x+=q.v*dt;const f2=p.yaw*-60*(n[0]=='t'?1:0);q.w+=(f2-q.k*q.z-q.d*q.w)*dt;q.z+=q.w*dt;o[n]=[cl(q.x,-.55,.55),q.z]}return o}}}
