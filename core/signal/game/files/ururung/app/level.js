// 길과 방의 모양, 빛, 길가 소품. 스테이지마다 다른 것은 모두 stages/sN.js 의 자료(ST)에서 읽는다
// 길은 -z 쪽으로 뻗는다. u=-z 는 들머리에서 얼마나 걸어왔는지(미터)
import {BAL} from './balance.js';import * as THREE from 'three';
import {V,smooth,clamp,rnd,X,G} from './state.js';import {T,coverHero} from './fx.js';import {S} from './sound.js';import {fit} from './state.js';import {earth,freeTiles} from './ground.js';import {natureTick,freeNature} from './nature.js';
export const BR=12;                                    // 보스방 반지름
export let ST=null,ZONES=[],DOOR=0,BU=0,END=0,SPRING=0,MID=999; // 보스방 문, 방 가운데, 끝, 약수터, 풍경이 바뀌는 곳
// 난이도는 판마다 바뀌므로 판을 새로 시작할 때마다 다시 부른다
export const balance=()=>{const b=BAL[ST.no];ST.bal=G.df==2?{...b,...b.hi}:b};
export function useStage(s){ST=s;balance();ZONES=s.zones;DOOR=s.door;BU=DOOR+11.5;END=BU+BR;SPRING=s.spring;MID=s.mid??999;BC.set(0,0,-BU)}
export const cx=z=>{const u=-z;return smooth(4,14,u)*(1-smooth(DOOR-17.5,DOOR-3.5,u))*ST.curve(u)};
// 보스방에서 벽이 영웅을 가리면 영웅 둘레만 둥글게 비친다
const see={value:new THREE.Vector4()},pk=new THREE.Vector3();// 가로에서는 눈길이 걸을 수 있는 길에 닿는 곳, 곧 영웅과 예고를 가리는 잎만 비친다. 길 밖의 잎은 그대로 둔다
const LANE=10,eyeRay={value:new THREE.Matrix4()},farZ={value:1},lane={value:Array.from({length:LANE},()=>new THREE.Vector3())};
const HIDES=`uniform mat4 eyeRay;uniform float farZ;uniform vec3 lane[${LANE}];
bool inLane(vec3 d,float y){
 float t=(y-cameraPosition.y)/d.y;
 if(d.y>-.001||t*farZ<cpv.z)return false;
 vec2 g=cameraPosition.xz+d.xz*t;
 float f=clamp((lane[0].z-g.y)/2.,0.,${LANE-1}.),i=min(floor(f),${LANE-2}.);
 vec3 r=mix(lane[int(i)],lane[int(i)+1],f-i);
 return abs(g.x-r.x)<r.y;
}
bool hides(){
 if(lane[0].y<0.)return true;
 vec4 q=eyeRay*vec4(cpv.xy/cpv.z,1.,1.);
 vec3 d=q.xyz/q.w-cameraPosition;
 return inLane(d,0.)||inLane(d,.9);
}
`;
// 가로 보스방에서는 영웅보다 카메라 쪽에 선 장식을 모두 비운다. 화면 아래 바닥은 이보다 멀어서 남는다
const strip={get value(){return X.wide&&G.phase=='boss'?1:0}};
export const peek=(m,near=0)=>{const pb=m.onBeforeCompile,pk0=m.customProgramCacheKey();m.customProgramCacheKey=()=>'peek'+near+pk0;m.onBeforeCompile=s=>{pb.call(m,s);s.uniforms.see=see;s.uniforms.eyeRay=eyeRay;s.uniforms.farZ=farZ;s.uniforms.lane=lane;s.uniforms.strip=strip;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 cpv;').replace('#include <project_vertex>','#include <project_vertex>\ncpv=gl_Position.xyw;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 cpv;uniform vec4 see;uniform float strip;'+(near?HIDES:'')).replace('void main() {','void main() {\nif(strip>0.&&1.-smoothstep(.82*see.z-1.,.82*see.z,cpv.z)>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05)discard;\n'+(near?`if(1.-smoothstep(${near.toFixed(2)}*see.z-1.2,${near.toFixed(2)}*see.z,cpv.z)>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05&&hides())discard;`:'')+'if(cpv.z<see.z-.7){vec2 q=cpv.xy/cpv.z*vec2(see.w,1.)-see.xy;float k=1.-smoothstep(.34,.5,length(q));if(k>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05)discard;}')};return m};
// 영웅 둘레를 비추지 않는 소품(put)에는 이 비우기만 넣는다. 세로와 길에서는 아무 일도 하지 않는다
const bare=m=>{m.customProgramCacheKey=()=>'bare';m.onBeforeCompile=s=>{s.uniforms.see=see;s.uniforms.strip=strip;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying float cpw;').replace('#include <project_vertex>','#include <project_vertex>\ncpw=gl_Position.w;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying float cpw;uniform vec4 see;uniform float strip;').replace('void main() {','void main() {\nif(strip>0.&&1.-smoothstep(.82*see.z-1.,.82*see.z,cpw)>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05)discard;')};return m};
// 가로에서 보스 몸이 영웅을 가리면 영웅 둘레의 몸만 넷에 하나쯤 남기고 비친다. 카메라 코앞까지 온 몸도 그렇게 한다
export const veil=m=>{const old=m.onBeforeCompile,key=m.customProgramCacheKey();m.customProgramCacheKey=()=>'veil'+key;m.onBeforeCompile=s=>{old.call(m,s);s.uniforms.see=see;s.uniforms.laneW=laneW;
 s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 cpv;').replace('#include <project_vertex>','#include <project_vertex>\ncpv=gl_Position.xyw;');
 s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 cpv;uniform vec4 see;uniform float laneW;').replace('void main() {',`void main() {
 if(laneW>0.&&cpv.z<see.z+.15){vec2 q=cpv.xy/cpv.z*vec2(see.w,1.)-see.xy;float k=.8*max(1.-smoothstep(.36,.48,length(q*vec2(1.1,1.))),1.-smoothstep(.45*see.z,.62*see.z,cpv.z));if(k>fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))+.05)discard;}`)};return m};
const laneW={get value(){return X.wide?1:0}};
export const hw=z=>{const u=-z;let w=2.5;for(const q of ZONES)w=Math.max(w,2.5+(q.w-2.5)*smooth(q.a-5,q.a+1,u)*(1-smooth(q.b-1,q.b+4,u)));if(u>DOOR-.9){const d=u-BU,c=Math.sqrt(Math.max(0,BR*BR-d*d));w=u<DOOR+1.5?Math.max(2.5,c):c}return w};
export const BC=V();
// 걸을 수 있는 곳 안으로. 넘으면 참
export function lim(p,r=.4,free=false){let o=false;if(!free){if(p.z>G.hi){p.z=G.hi;o=true}if(p.z<G.lo){p.z=G.lo;o=true}}const c=cx(p.z),w=Math.max(.5,hw(p.z)-r);if(p.x<c-w){p.x=c-w;o=true}if(p.x>c+w){p.x=c+w;o=true}return o}
const C=h=>new THREE.Color(h),h1=(a,b=0)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)};
// 빛깔 한 벌. top 하늘 위, mid 하늘 가운데, bot 하늘 아래, fog 안개, sun 해(세기 si), hs/hg 위아래 둘레 빛(세기 hi), near/far 안개 거리
const pal=o=>{const q={si:3,hi:1.75,near:20,far:52,...o};for(const k of['top','mid','bot','fog','sun','hs','hg'])q[k]=C(o[k]);return q};
// 양옆 땅의 모양: 숲 둔덕, 바위벽, 길보다 낮은 물가나 벼랑
const SIDE={hill:[[-6.5,-.03],[.5,0],[1.3,.5],[2.8,.85],[6,1],[13,1.1],[26,1.2]],wall:[[-.5,-.02],[.45,.05],[.75,1.5],[1.4,3],[2.6,4.3],[5,5],[16,5.4]],shore:[[-.5,-.03],[.35,0],[.8,-.3],[1.5,-.8],[4,-1.1],[12,-1.2],[26,-1.2]],cliff:[[-.5,-.03],[.3,0],[.45,-.6],[.6,-2.5],[1,-6],[2,-9],[3,-12]]};
const MIST={leaf:{y:-1,x:.8,w:1.3,c:[[.95,.42,.12],[.95,.545,.12],[.95,.67,.12]]},spark:{y:.35,x:.3,w:1,tw:1,c:[[.25,.9,.8]]},snow:{y:-.9,x:.6,w:.9,c:[[1,1,1],[.85,.93,1]]},ember:{y:.8,x:.7,w:2,tw:1,c:[[1,.55,.15],[1,.35,.1],[1,.8,.3]]},fire:{y:.12,x:.6,w:.8,tw:1,c:[[.85,1,.4],[1,.9,.45]]},foam:{y:.5,x:.4,w:1.4,tw:1,c:[[.6,.85,1],[.85,.95,1]]}};
export class World{
 constructor(s){this.stage=ST;this.top=s;s=this.s=new THREE.Group();this.top.add(s);this.k=0;this.A=pal(ST.look.a);this.B=pal(ST.look.b||ST.look.a);this.dark=0;this.sun=new THREE.DirectionalLight(0xffffff,3);this.sun.castShadow=true;this.sun.shadow.mapSize.set(2048,2048);const c=this.sun.shadow.camera;c.left=c.bottom=-11;c.right=c.top=11;c.near=1;c.far=50;this.sun.shadow.bias=-.002;this.sun.shadow.normalBias=.04;s.add(this.sun,this.sun.target);this.hem=new THREE.HemisphereLight(0xffffff,0x888888,1.7);s.add(this.hem);this.lamp=new THREE.PointLight(0xffc27a,0,11,1.4);s.add(this.lamp);this.top.fog=new THREE.Fog(0xf0c79e,20,52);
  this.sky=new THREE.Mesh(new THREE.SphereGeometry(90,24,16),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{a:{value:C(0)},b:{value:C(0)},c:{value:C(0)}},vertexShader:'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform vec3 a,b,c;varying vec3 p;void main(){float y=p.y;vec3 k=mix(c,b,smoothstep(-.02,.16,y));k=mix(k,a,smoothstep(.12,.6,y));gl_FragColor=vec4(k,1.);\n#include <colorspace_fragment>\n}'}));s.add(this.sky);
  // 그림은 assets/t_이름.webp, 또는 스테이지가 그려 준 캔버스
  const tx=n=>{const f=t=>{t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.MirroredRepeatWrapping;t.anisotropy=8;t.needsUpdate=true;return t};return typeof n=='string'?new THREE.TextureLoader().load('assets/t_'+n+'.webp',f):f(new THREE.CanvasTexture(n()))};
  const lam=(m,o)=>new THREE.MeshLambertMaterial({map:tx(m),vertexColors:true,...o}),mk=L=>L.earth?{floor:earth({...L.earth.floor,fade:true,transparent:true,depthWrite:false}),side:(L.form=='wall'?peek:m=>m)(earth(L.earth.side))}:({floor:lam(L.floor,{transparent:true,depthWrite:false,color:L.floorTint??0xffffff}),side:(L.form=='wall'?peek:m=>m)(lam(L.side,{flatShading:L.form=='wall'||L.form=='cliff',color:L.sideTint??0xffffff}))});this.mt={a:mk(ST.look.a)};this.mt.b=ST.look.b?mk(ST.look.b):this.mt.a;
  this.chunks=[];for(let u=-16;u<END+16;u+=12)this.chunk(u);
  this.mist()}
 add(u,o){(this.chunks.find(c=>u>=c.u&&u<c.u+12)||this.chunks.at(-1)).g.add(o);return o}
 chunk(u0){const g=new THREE.Group();this.s.add(g);this.chunks.push({u:u0,g});const at=u0+6>MID?'b':'a',L=ST.look[at]||ST.look.a,cave=L.form=='wall'||L.form=='cliff',low=L.form=='shore'||L.form=='cliff',n=12;
  { // 걷는 길
   const p=[],uv=[],col=[],ix=[],K=[-1.12,-.97,-.5,0,.5,.97,1.12],A=[0,1,1,1,1,1,0];for(let i=0;i<=n;i++){const u=u0+i,z=-u,w=Math.max(hw(z),u>END?0:.01),c=cx(z);K.forEach((k,j)=>{const x=c+k*w+(Math.abs(k)>1?(h1(u,j)-.5)*.5+Math.sign(k)*.35:0);p.push(x,.02,z);uv.push(x/5.5,z/5.5);const s=1-.16*Math.abs(k);col.push(s,s,s,u>END||u<-12?0:A[j]);if(i<n&&j<6){const a=i*7+j;ix.push(a,a+1,a+7,a+1,a+8,a+7)}})}
   const m=new THREE.Mesh(geo(p,uv,col,ix,4),this.mt[at].floor);m.receiveShadow=true;m.renderOrder=0;ix.length&&g.add(m)}
  for(const sd of[-1,1]){ // 양옆 둔덕(숲)과 바위벽(굴)
   const P=SIDE[L.form||'hill'];const p=[],uv=[],col=[],ix=[],q=P.length;
   for(let i=0;i<=n;i++){const u=u0+i,z=-u,w=u>END-.01?0:hw(z),c=cx(z),rise=cave||low||!ST.look.b||ST.look.b.form!='wall'?1:1+2.6*smooth(MID-12,MID,u);P.forEach(([o,y],j)=>{const jx=j>1?(h1(u,j*7+sd)-.5)*(cave?.7:.8):0,jy=j>1?(h1(u,j*3+sd+9)-.5)*(cave?.8:.35):0;const x=c+sd*(w+o+jx),yy=low?(j>1?Math.min(-.12,y+jy*.4):y):Math.max(-.03,(y+jy)*(j>1?rise:1));p.push(x,yy,z);uv.push(cave?(o+y)/4:x/6,cave?z/4:z/6);const d=cave?1.05-.17*Math.abs(y)*(low?.5:1)+(h1(u,j)-.5)*.16:j<2?.92:.74+(h1(u,j)-.5)*.1;col.push(cave?d*.92:d,cave?d*.98:d,cave?d*1.12:d,1);if(i<n&&j<q-1){const a=i*q+j;sd>0?ix.push(a,a+1,a+q,a+1,a+q+1,a+q):ix.push(a,a+q,a+1,a+1,a+q,a+q+1)}})}
   const m=new THREE.Mesh(geo(p,uv,col,ix,4),this.mt[at].side);m.receiveShadow=true;g.add(m)}
 }
 // 소품 심기. k 는 X.M 의 이름이나 직접 만든 Mesh, h 는 높이(미터), list 는 {u,x,y,s,r,tx,tz}. 구역마다 묶어 한 번에 그린다
 mesh(k){if(k.isMesh)return k;let r;X.M[k].scene.traverse(o=>{if(o.isMesh)r=o});return r}
 put(k,h,list,opt={}){const src=this.mesh(k);src.updateWorldMatrix(true,false);if(!src.userData.h){const b=new THREE.Box3().setFromObject(src);src.userData.h=b.max.y-b.min.y;src.userData.y=b.min.y}const mtl=k.isMesh?src.material:bare(new THREE.MeshLambertMaterial({map:src.material.map,...opt})),by=new Map;for(const it of list){const c=this.chunks.find(c=>it.u>=c.u&&it.u<c.u+12);if(c)(by.get(c)||by.set(c,[]).get(c)).push(it)}
   const o=new THREE.Object3D(),mx=new THREE.Matrix4();for(const[c,l]of by){const m=new THREE.InstancedMesh(src.geometry,mtl,l.length);l.forEach((it,i)=>{const s=h/src.userData.h*it.s;o.position.set(it.x,(it.y||0)-src.userData.y*s,-it.u);o.rotation.set(it.tx||0,it.r,it.tz||0);o.scale.setScalar(s);o.updateMatrix();mx.multiplyMatrices(o.matrix,src.matrixWorld);m.setMatrixAt(i,mx)});m.computeBoundingSphere();c.g.add(m)}}
 // 길 양옆을 따라 gap 미터마다 f(번호, u, 쪽, 아무수, 아무수)를 부른다. 같은 자리는 늘 같은 수라 판마다 풍경이 같다
 rows(a,b,gap,f){for(let i=0,u=a;u<b;i++,u+=gap)for(const sd of[-1,1])f(i,u,sd,h1(i,sd+2),h1(i*5,sd))}
 // 보스방 둘레에 n 개를 세울 자리. 문 앞은 비운다
 round(n,f){for(let i=0;i<n;i++){const a=i/n*6.283,u=BU+Math.cos(a)*(BR+1.1);if(u<DOOR+4)continue;f(i,u,Math.sin(a)*(BR+1.1),h1(i),h1(i,4))}}
 // 음악 박에 맞춰 숨 쉬는 빛점. list 는 [x,y,z]
 glow(list,color){this.gl=new THREE.Points(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(list.flat(),3)),new THREE.PointsMaterial({map:T.dot,color,size:2.6,transparent:true,opacity:.5,blending:THREE.AdditiveBlending,depthWrite:false}));this.gl.frustumCulled=false;this.s.add(this.gl)}
 // 길섶의 풀포기
 tufts(color,a=-16,b=MID){const tuft=new THREE.BufferGeometry();tuft.setAttribute('position',new THREE.Float32BufferAttribute([-.07,0,0,.07,0,0,.05,.42,.06,.02,0,.04,.14,0,0,.2,.3,.02,-.14,0,.02,-.02,0,0,-.18,.33,0],3));tuft.computeVertexNormals();const tm=new THREE.MeshLambertMaterial({color,side:THREE.DoubleSide}),o=new THREE.Object3D();
  for(const c of this.chunks){if(c.u+6>b||c.u+6<a)continue;const N=46,m=new THREE.InstancedMesh(tuft,tm,N);for(let i=0;i<N;i++){const u=c.u+h1(i,c.u)*12,sd=i%2?1:-1;o.position.set(cx(-u)+sd*(hw(-u)+.1+h1(i,c.u+3)*2.4),h1(i,c.u+3)*.3,-u);o.rotation.set(0,i,0);o.scale.setScalar(.8+h1(i)*.7);o.updateMatrix();m.setMatrixAt(i,o.matrix)}m.computeBoundingSphere();c.g.add(m)}}
 dress(){const mat=k=>this.mesh(k);ST.dress(this);
  // 돌문 둘: 굴 입구와 보스방
  this.gates=(MID<900&&ST.midGate!==false?[MID-1,DOOR]:[DOOR]).map((u,i)=>{const g=new THREE.Group(),own=ST.gateMake?.(u,u==DOOR),src=own||mat(ST.gate||'gate'),m=own||src.clone(),mats=[];
   if(own)m.traverse(o=>{for(const v of [].concat(o.material||[])){Object.assign(v,coverHero,{transparent:true});mats.push(v)}});
   else m.material=new THREE.MeshLambertMaterial({map:src.material.map,transparent:true,...coverHero});
   src.updateWorldMatrix(true,false);const b=new THREE.Box3().setFromObject(src),k=9.4/(b.max.x-b.min.x);src.matrixWorld.decompose(m.position,m.quaternion,m.scale);const h=new THREE.Group();h.add(m);h.scale.setScalar(k);h.position.y=-b.min.y*k-.1;g.add(h);g.position.set(cx(-u),0,-u);this.s.add(g);return{g,m,u,mats:own?mats:null}});
  // 약수터
  const sp=new THREE.Mesh(new THREE.CircleGeometry(1.5,32).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:ST.springColor??0x6dfbe6,transparent:true,opacity:.75,fog:false,blending:THREE.AdditiveBlending,depthWrite:false}));sp.position.set(cx(-SPRING),.05,-SPRING);this.spring=this.add(SPRING,sp);
  // 보스방 바닥 무늬
  for(const[r,w]of[[BR-1.2,.12],[BR-1.7,.05],[4.2,.08]]){const m=new THREE.Mesh(new THREE.RingGeometry(r,r+w,72).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0x91dcea,transparent:true,opacity:.5,blending:THREE.AdditiveBlending,depthWrite:false}));m.position.set(0,.04,-BU);this.add(BU,m);(this.rings||=[]).push(m)}
  this.fences=[]}
 // 빛 울타리: 무리를 다 잡아야 열린다
 fence(u){const z=-u,w=hw(z)+.9,m=new THREE.Mesh(new THREE.PlaneGeometry(w*2,1.9,1,1),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},b:{value:0},o:{value:0},w:{value:w*2}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform float t,b,o,w;varying vec2 v;float h(float n){return fract(sin(n*91.7)*4375.5);}void main(){float x=v.x*w,c=floor(x*2.4),f=fract(x*2.4)-.5,r=h(c),k=.45+.55*r;float ray=exp(-f*f*26.)*smoothstep(k,k*.15,v.y)*(.6+.4*sin(t*2.+r*20.));float y=fract(v.y*1.3-t*(.18+.2*r)+r*7.);vec2 q=vec2(f+(r-.5)*.5,(y-.5)*2.6);float mote=smoothstep(.10,.02,length(q))*(1.-v.y);float a=pow(1.-v.y,3.)*.5+ray*.55+mote*.9;a*=smoothstep(0.,.22,v.y)*smoothstep(0.,.06,v.x)*smoothstep(1.,.94,v.x);gl_FragColor=vec4(mix(vec3(1.,.72,.25),vec3(1.,.93,.6),max(b,mote)),a*o*(.45+.3*b));}'}));m.position.set(cx(z),.95,z);m.renderOrder=5;this.s.add(m);const f={m,u,on:1,o:0};this.fences.push(f);return f}
 openFence(f){f.on=0}
 mist(){const N=90,g=new THREE.BufferGeometry(),p=new Float32Array(N*3),c=new Float32Array(N*3);this.mp=Array.from({length:N},(_,i)=>({x:rnd(-7,7),y:rnd(.3,7),z:rnd(-14,8),v:rnd(.4,1.2),s:rnd(0,6)}));g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('color',new THREE.BufferAttribute(c,3));this.mo=new THREE.Points(g,new THREE.PointsMaterial({map:T.dot,size:.24,vertexColors:true,transparent:true,depthWrite:false}));this.mo.frustumCulled=false;this.s.add(this.mo)}
 lanes(z){
  if(!X.wide){lane.value[0].y=-1;return}
  eyeRay.value.copy(X.cam.matrixWorld).multiply(X.cam.projectionMatrixInverse);
  farZ.value=X.cam.far;
  lane.value.forEach((v,i)=>{const q=z+6-2*i;v.set(cx(q),hw(q)+.1,q)})
 }
 // 햇빛도 넓은 양옆을 따라간다. 얼음 호수는 원래 범위를 쓴다
 frameLight(){
  const c=this.sun.shadow.camera;
  this.span??=c.right;
  const w=X.wide?Math.max(16,this.span):this.span;
  if(c.right===w)return;
  c.left=c.bottom=-w;c.right=c.top=w;c.updateProjectionMatrix()
 }
 update(dt,t){this.frameLight();natureTick(dt);const p=X.me?X.me.pos:V(),u=-p.z;if((G.phase=='boss'||ST.look.a.earth)&&G.mode=='fight'&&X.cam){pk.set(p.x,1,p.z).applyMatrix4(X.cam.matrixWorldInverse);const d=-pk.z;pk.applyMatrix4(X.cam.projectionMatrix);see.value.set(pk.x*X.cam.aspect,pk.y,d,X.cam.aspect);this.lanes(p.z)}else see.value.z=0;const tk=smooth(MID-7,MID+5,u);this.k+=(tk-this.k)*Math.min(1,dt*3);const k=this.k,F=this.A,D=this.B,un=this.sky.material.uniforms,dm=1-.72*G.dk;
  un.a.value.lerpColors(F.top,D.top,k).multiplyScalar(dm);un.b.value.lerpColors(F.mid,D.mid,k).multiplyScalar(dm);un.c.value.lerpColors(F.bot,D.bot,k).multiplyScalar(dm);const f=this.top.fog;f.color.lerpColors(F.fog,D.fog,k).multiplyScalar(dm);const boss=X.boss?8:0;f.near=F.near+(D.near-F.near)*k+boss;f.far=F.far+(D.far-F.far)*k+boss*1.6;this.sun.color.lerpColors(F.sun,D.sun,k);this.sun.intensity=(F.si+(D.si-F.si)*k)*(1-.75*G.dk);this.hem.color.lerpColors(F.hs,D.hs,k);this.hem.groundColor.lerpColors(F.hg,D.hg,k);this.hem.intensity=(F.hi+(D.hi-F.hi)*k)*(1-.62*G.dk);
  this.lamp.position.set(p.x,3.6,p.z+.2);this.lamp.intensity=((ST.look.a.lamp||0)*(1-k)+(ST.look.b?.lamp??ST.look.a.lamp??0)*k)*(1-G.dk);this.sun.target.position.set(p.x,0,p.z);this.sun.position.set(p.x-8,17,p.z+7);this.sky.position.set(p.x,0,p.z);
  for(const c of this.chunks)c.g.visible=c.u<u+(X.boss?40:44)&&c.u+12>u-(X.boss?30:15);
  const b=S.beat(),pu=Math.exp(-b.f*3.2);this.pulse=pu;if(this.gl){this.gl.material.opacity=.3+.4*pu;this.gl.material.size=2.2+.7*pu;this.gl.visible=MID>900||k>.02}
  if(this.rings)for(const r of this.rings)r.material.opacity=.25+.5*pu;
  for(let i=this.fences.length-1;i>=0;i--){const q=this.fences[i];q.o+=((q.on?1:0)-q.o)*Math.min(1,dt*(q.on?6:9));const n=q.m.material.uniforms;n.t.value=t;n.b.value=pu;n.o.value=q.o;if(!q.on&&q.o<.02){this.s.remove(q.m);this.fences.splice(i,1)}}
  if(this.gates)for(const q of this.gates){const a=u>q.u-.6?0:u>q.u-5?.45:1;const mats=q.mats||[q.m.material],v=mats[0].opacity+(a-mats[0].opacity)*Math.min(1,dt*7);q.m.visible=v>.03&&Math.abs(u-q.u)<44;for(const m of mats){m.opacity=v;m.stencilWrite=m.depthWrite=v>.9}}
  if(this.spring)this.spring.material.opacity=this.spring.used?.15:.5+.3*pu;
  // 떠다니는 것: leaf 낙엽, spark 빛가루, snow 눈, ember 불티, fire 반딧불, foam 물방울
  const P=this.mo.geometry.attributes.position,Q=this.mo.geometry.attributes.color,kd=MIST[(k<.5?ST.look.a:ST.look.b||ST.look.a).mist||'leaf'];this.mp.forEach((m,i)=>{m.y+=m.v*dt*kd.y;m.x+=Math.sin(t*kd.w+m.s)*dt*kd.x;if(m.y<0||m.y>7){m.y=kd.y<0?7:.2;m.x=rnd(-7,7);m.z=rnd(-14,8)}const wz=((m.z-p.z)%22+22)%22;P.setXYZ(i,p.x+m.x,m.y,p.z+8-wz);const tw=kd.tw?.6+.4*Math.sin(t*3+m.s):1,c=kd.c[i%kd.c.length];Q.setXYZ(i,c[0]*tw,c[1]*tw,c[2]*tw)});P.needsUpdate=Q.needsUpdate=true;ST.tick?.(this,dt,t,pu);
  if(X.wide&&(G.mode=='title'||G.mode=='end')){
   // 길 끝이 하늘과 맞닿기 전에 안개에 잠긴다
   f.near=G.mode=='title'?10:17;f.far=G.mode=='title'?27:32;f.color.copy(un.c.value)
  }
 }
 // 스테이지를 바꿀 때 이 세상을 통째로 치운다
 dispose(){this.top.remove(this.s);const G=new Set;this.s.traverse(o=>{if(o.isInstancedMesh)G.add(o);if(o.geometry)G.add(o.geometry);for(const m of[].concat(o.material||[]))G.add(m)});for(const L of[this.mt.a,this.mt.b])for(const m of[L.floor,L.side]){m.map.dispose();G.add(m)}for(const g of G)g.dispose();this.sun.shadow.map?.dispose();freeTiles();freeNature();this.stage.free?.(this)}
 reset(){for(const f of this.fences)this.s.remove(f.m);this.fences=[];this.k=0;if(this.spring)this.spring.used=false}
}
function geo(p,uv,col,ix,cn){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setAttribute('color',new THREE.Float32BufferAttribute(col,cn));g.setIndex(ix);g.computeVertexNormals();return g}
