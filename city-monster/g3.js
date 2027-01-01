// 헌터 필드 3D: 몬스터 모형(m3d/*.bin, 도구는 게임 저장소 밖 sculpt.py)과 전장 공간. index.html은 window.G3만 부른다.
import * as T from './lib/three.module.js';
import {GLTFLoader} from './lib/GLTFLoader.js';
const V=T.Vector3,PI=Math.PI,clamp=(v,a,b)=>v<a?a:v>b?b:v,mix=(a,b,t)=>a+(b-a)*t,ease=(a,b,x)=>{x=clamp((x-a)/(b-a),0,1);return x*x*(3-2*x)};
const uT={value:0},uRim={value:new T.Color(1,.45,.2)},uNoise={value:null},uCell={value:null};
const NOISE=`float h21(vec2 p){p=fract(p*vec2(123.34,345.45));p+=dot(p,p+34.345);return fract(p.x*p.y);}
float vn(vec2 p,float w){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec2 a=mod(i,w),b=mod(i+1.,w);return mix(mix(h21(a),h21(vec2(b.x,a.y)),f.x),mix(h21(vec2(a.x,b.y)),h21(b),f.x),f.y);}`;
// ---------- 한 번만 굽는 무늬 두 장(잡음, 갈라진 돌판) ----------
function bakeTex(R,size,frag){const rt=new T.WebGLRenderTarget(size,size,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,magFilter:T.LinearFilter,wrapS:T.RepeatWrapping,wrapT:T.RepeatWrapping,depthBuffer:false,anisotropy:8});
 const m=new T.ShaderMaterial({vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 u;'+NOISE+frag,depthTest:false,toneMapped:false}),q=new T.Mesh(new T.PlaneGeometry(2,2),m);q.frustumCulled=false;const s=new T.Scene();s.add(q);
 const o=R.getRenderTarget();R.setRenderTarget(rt);R.render(s,new T.Camera());R.setRenderTarget(o);m.dispose();return rt.texture}
const F_NOISE=`float fb(vec2 p,float w){float r=0.,a=.5;for(int i=0;i<5;i++){r+=a*vn(p,w);p=p*2.+17.;w*=2.;a*=.5;}return r;}
void main(){gl_FragColor=vec4(fb(u*4.,4.),fb(u*8.+3.,8.),fb(u*16.+9.,16.),1.);}`;
const F_CELL=`vec2 o2(vec2 c){c=mod(c,8.);return vec2(h21(c+.7),h21(c+7.3))*.8+.1;}
void main(){vec2 p=u*8.+(vec2(vn(u*24.,24.),vn(u*24.+5.,24.))-.5)*.34;vec2 n=floor(p),f=fract(p),mg,mr;float md=8.;
for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=vec2(i,j),r=g+o2(n+g)-f;float d=dot(r,r);if(d<md){md=d;mr=r;mg=g;}}
float e=8.;for(int j=-2;j<=2;j++)for(int i=-2;i<=2;i++){vec2 g=mg+vec2(i,j),r=g+o2(n+g)-f;if(dot(mr-r,mr-r)>.00001)e=min(e,dot(.5*(mr+r),normalize(r-mr)));}
gl_FragColor=vec4(clamp(e*2.,0.,1.),h21(mod(n+mg,8.)+2.),vn(u*64.,64.),1.);}`;
// ---------- 살갗 재질: 구운 색, 빛나는 틈, 테두리 빛, 번쩍임과 얼음 ----------
function skinMat(){const m=new T.MeshStandardMaterial({vertexColors:true,roughness:.62,metalness:0});m.userData.u={uF:{value:0},uI:{value:0},uD:{value:0},uG:{value:1}};
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,m.userData.u,{uRim});
  s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nattribute float emi;varying float vE;').replace('#include <color_vertex>','vColor=pow(color,vec3(2.2));vE=emi;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying float vE;uniform float uF,uI,uD,uG;uniform vec3 uRim;')
   .replace('#include <color_fragment>','#include <color_fragment>\nvec3 vc0=diffuseColor.rgb;diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.35,.72,1.)*(.35+dot(vc0,vec3(.6))),uI);')
   .replace('#include <emissivemap_fragment>','float fr=pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),3.);totalEmissiveRadiance+=vc0*vE*1.15*uG*(1.-uI)+uRim*fr*smoothstep(-.2,.9,normal.y)*.42+vec3(1.)*uF*.85+vec3(.5,.85,1.)*fr*uI*.8;')};
 return m}
// ---------- 눈 ----------
const eyeTex={};function eyeMap(e,hurt){const k=[e.iris,e.iris2,e.sclera,e.lid,hurt].join();if(eyeTex[k])return eyeTex[k];const c=document.createElement('canvas');c.width=1024;c.height=512;const g=c.getContext('2d'),X=256,Y=256;g.fillStyle=hurt?e.lid:e.sclera||'#fffdf8';g.fillRect(0,0,1024,512);
 if(hurt){g.strokeStyle='#1a1016';g.lineWidth=30;g.lineCap=g.lineJoin='round';const d=hurt;g.beginPath();g.moveTo(X-62*d,Y-66);g.lineTo(X+50*d,Y);g.lineTo(X-62*d,Y+66);g.stroke()}
 else{const r=e.glow?66:92,q=g.createRadialGradient(X,Y+22,8,X,Y,r);q.addColorStop(0,e.iris);q.addColorStop(.62,e.iris);q.addColorStop(1,e.iris2);g.fillStyle='#160a0a';g.beginPath();g.arc(X,Y,r+7,0,7);g.fill();g.fillStyle=q;g.beginPath();g.arc(X,Y,r,0,7);g.fill();g.fillStyle='#0c0608';g.beginPath();g.arc(X,Y,r*.52,0,7);g.fill();
  if(!e.glow){g.fillStyle='#fff';g.beginPath();g.ellipse(X-30,Y-36,24,28,.3,0,7);g.fill();g.beginPath();g.arc(X+30,Y+32,10,0,7);g.fill()}}
 const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;return eyeTex[k]=t}
const gEye=new T.SphereGeometry(1,28,20),gLid=new T.SphereGeometry(1.055,24,10,0,PI*2,0,PI*.52);
function makeEye(e,sx){const g=new T.Group(),b=new T.Group();g.position.set(...e.p);g.scale.setScalar(e.r);b.lookAt(new V(...e.dir));g.add(b);
 const ball=new T.Mesh(gEye,e.glow?new T.MeshBasicMaterial({map:eyeMap(e)}):new T.MeshStandardMaterial({map:eyeMap(e),roughness:.16}));b.add(ball);
 const lid=new T.Mesh(gLid,new T.MeshStandardMaterial({color:e.lid,roughness:.7,side:T.DoubleSide})),lz=new T.Group();lz.rotation.z=sx*(e.brow||0);lz.add(lid);b.add(lz);
 return{g,b,ball,lid,lz,e,sx,open:.02+(e.half||0)+(e.brow?.3:0)}}
// ---------- 불꽃, 연기 ----------
const FX_V=`varying vec2 u;uniform float uS;void main(){u=uv;vec4 c=modelViewMatrix*vec4(0.,0.,0.,1.);float s=length(vec3(modelMatrix[0]));c.xy+=position.xy*s;gl_Position=projectionMatrix*c;if(uS>0.){vec4 d=projectionMatrix*(c+vec4(0.,0.,uS,0.));gl_Position.z=d.z/d.w*gl_Position.w;}}`;
const flameG=new T.PlaneGeometry(1.15,1.25).translate(0,.5,0),smokeG=new T.PlaneGeometry(1,1.7).translate(0,.75,0);
function flame(s){const m=new T.Mesh(flameG,new T.ShaderMaterial({uniforms:{uT,uN:uNoise,uP:{value:Math.random()*9}},vertexShader:FX_V,transparent:true,depthWrite:false,fragmentShader:`varying vec2 u;uniform float uT,uP;uniform sampler2D uN;
void main(){vec2 p=vec2((u.x-.5)*2.,u.y);float n=texture2D(uN,vec2(u.x*.55+uP,u.y*.42-uT*.75)).r-.5,n2=texture2D(uN,vec2(u.x*1.3+uP,u.y*.9-uT*1.25)).g-.5;p.x+=(n*1.5+n2*.6)*u.y;
float w=.8*pow(max(0.,1.-u.y),.8)*smoothstep(-.12,.22,u.y);float d=w-abs(p.x)+n2*.2*u.y;float a=smoothstep(0.,.05,d);vec3 c=mix(vec3(.95,.16,.02),vec3(1.,.47,.05),smoothstep(.05,.16,d));c=mix(c,vec3(1.,.86,.32),smoothstep(.17,.3,d*(1.15-u.y*.5)));if(a<.02)discard;gl_FragColor=vec4(pow(c,vec3(2.2))*1.7,a);
#include <colorspace_fragment>
}`}));m.scale.setScalar(s);m.renderOrder=3;return m}
function smoke(s,col='#8a8388'){const m=new T.Mesh(smokeG,new T.ShaderMaterial({uniforms:{uT,uN:uNoise,uC:{value:new T.Color(col)},uP:{value:Math.random()*9}},vertexShader:FX_V,transparent:true,depthWrite:false,fragmentShader:`varying vec2 u;uniform float uT,uP;uniform vec3 uC;uniform sampler2D uN;
void main(){float n=texture2D(uN,vec2(u.x*.5+uP,u.y*.35-uT*.16)).r,n2=texture2D(uN,vec2(u.x*.9+uP,u.y*.6-uT*.24)).g;float x=(u.x-.5)*2.+(n-.5)*1.4*u.y;float w=.24+.55*u.y;float a=smoothstep(w,w*.35,abs(x))*smoothstep(.3,.55,n2+.2)*smoothstep(0.,.12,u.y)*smoothstep(1.,.45,u.y);gl_FragColor=vec4(uC*(.6+n2*.8),a*.75);
#include <colorspace_fragment>
}`}));m.scale.setScalar(s);m.renderOrder=4;return m}
function tuft(x){const g=new T.Group();for(let i=0;i<5;i++){const c=new T.Mesh(new T.ConeGeometry(.42,1.5,9).translate(0,.55,0),new T.MeshStandardMaterial({color:i%2?x.c2:x.c,roughness:.5,emissive:x.c,emissiveIntensity:.25}));c.position.set((i-2)*.24,0,-.1*Math.abs(i-2));c.rotation.set(-.35,0,(2-i)*.28+.25);c.scale.setScalar(.8+.25*(2-Math.abs(i-2))*.6);g.add(c)}g.scale.setScalar(x.s);return g}
// ---------- 모형 읽기 ----------
// 블렌더에서 빚은 모형: 번호 -> [파일, 게임 안 키, 화산 연기 크기]
export const GLB={18:['m18.glb',.92],31:['m31.glb',1.04,.22],27:['m27.glb',1],19:['m19.glb',1.04],7:['m7.glb',1,.42],28:['m28.glb',.98],110:['m110.glb',1.12,.5],
 11:['m11.glb',1.04],8:['m8.glb',.92],22:['m22.glb',.92],21:['m21.glb',.86],30:['m30.glb',.98],106:['m106.glb',1.14,.13],107:['m107.glb',1.14,.13],1:['m1.glb',.88],20:['m20.glb',.98],23:['m23.glb',1.04],16:['m16.glb',1],9:['m9.glb',.98],25:['m25.glb',1.06],24:['m24.glb',1.02],29:['m29.glb',.98],10:['m10.glb',1.0],26:['m26.glb',1.14],108:['m108.glb',1.14,.13],3:['m3.glb',.94],4:['m4.glb',1.0],109:['m109.glb',1.1],12:['m12.glb',1.0],15:['m15.glb',1.1],6:['m6.glb',1.1],32:['m32.glb',1.0],111:['m111.glb',1.14],33:['m33.glb',1.0],2:['m2.glb',1.0],17:['m17.glb',1.0],112:['m112.glb',1.14],5:['m5.glb',1.0],13:['m13.glb',1.0],14:['m14.glb',1.05],103:['m103.glb',1.14],101:['m101.glb',1.14],102:['m102.glb',1.14],105:['m105.glb',1.14],104:['m104.glb',1.14]};
// 젖은 눈과 돌 모서리에 비칠 둘레 빛: 위는 노을 하늘, 옆은 용암, 앞은 밝은 창
// 전장마다 몬스터 둘레 빛: [바닥, 중간, 하늘, 지평선 빛, 해]
const AIR={volcano:[[.55,.16,.05],[.34,.27,.42],[.5,.52,.72],[1.2,.4,.096],[5,4.6,4]],castle:[[.36,.29,.27],[.58,.46,.47],[.44,.5,.76],[1.25,.72,.3],[5,4.5,3.7]],forest:[[.12,.2,.2],[.22,.36,.46],[.34,.46,.82],[.3,.75,.62],[3.6,4,5]],space:[[.24,.24,.36],[.3,.36,.56],[.3,.26,.6],[.25,.8,1.05],[4.4,4.6,5]],sky:[[.62,.66,.78],[.5,.68,.95],[.3,.5,.95],[.8,.8,.85],[5,4.7,4]],cave:[[.16,.1,.28],[.26,.2,.44],[.2,.14,.42],[.3,.7,1],[4.6,4,3.2]],snow:[[.6,.68,.85],[.42,.54,.74],[.34,.46,.7],[.7,.9,1.15],[5,4.8,4.4]],home:[[.42,.36,.32],[.5,.48,.46],[.62,.62,.64],[.6,.5,.38],[5,4.9,4.6]]};
const v3g=a=>'vec3('+a.map(x=>x.toFixed(3)).join(',')+')';
let around=null;const airs={};function bakeAround(R,n){n=AIR[n]?n:'volcano';if(airs[n])return airs[n];const A=AIR[n].map(v3g),S=new T.Scene(),p=new T.PMREMGenerator(R);S.add(new T.Mesh(new T.SphereGeometry(20,24,16),new T.ShaderMaterial({side:T.BackSide,vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec3 d;void main(){vec3 n=normalize(d);vec3 c=mix('+A[0]+','+A[1]+',smoothstep(-.25,.35,n.y));c=mix(c,'+A[2]+',smoothstep(.4,1.,n.y));c+='+A[3]+'*(1.-smoothstep(0.,.22,abs(n.y+.04)))*(1.-smoothstep(-.6,.2,n.z));c+='+A[4]+'*smoothstep(.93,.98,dot(n,normalize(vec3(-.45,.55,.7))));gl_FragColor=vec4(c,1.);}'})));const t=p.fromScene(S,.02).texture;p.dispose();return airs[n]=t}
// 휴대폰 망이 잠깐 끊겨도 3D가 통째로 꺼지지 않게 두 번까지 다시 받는다
const getGlb=(f,n=2)=>new GLTFLoader().loadAsync(new URL('m3d/'+f,import.meta.url).href).catch(e=>{if(!n)throw e;return new Promise(k=>setTimeout(k,n>1?500:1500)).then(()=>getGlb(f,n-1))});
const cache={};function loadGlb(id){return getGlb(GLB[id][0]).then(g=>{
 // 재질은 모형마다 하나씩만 두고, 맞은 번쩍임과 얼음빛은 복제본마다 따로 준다
 g.scene.updateMatrixWorld(true);const box=new T.Box3().setFromObject(g.scene);return{glb:g,box}})}
export function load(id){if(GLB[id])return cache[id]||(cache[id]=loadGlb(id).catch(e=>{delete cache[id];throw e}));return cache[id]||(cache[id]=fetch(new URL(`m3d/m${id}.bin`,import.meta.url)).then(r=>{if(!r.ok)throw Error('모형 없음 '+id);return r.arrayBuffer()}).then(parse).catch(e=>{delete cache[id];throw e}))}
function parse(b){const n=new DataView(b).getUint32(4,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(b,8,n)));let o=8+n;const N=h.n,g=new T.BufferGeometry();
 const f=new Float32Array(N*3),q=new Int16Array(b,o,N*4);for(let i=0;i<N;i++){f[i*3]=q[i*4]/32767*h.q;f[i*3+1]=q[i*4+1]/32767*h.q;f[i*3+2]=q[i*4+2]/32767*h.q}o+=N*8;g.setAttribute('position',new T.BufferAttribute(f,3));
 g.setAttribute('normal',new T.InterleavedBufferAttribute(new T.InterleavedBuffer(new Int8Array(b,o,N*4),4),3,0,true));o+=N*4;
 const c=new T.InterleavedBuffer(new Uint8Array(b,o,N*4),4);g.setAttribute('color',new T.InterleavedBufferAttribute(c,3,0,true));g.setAttribute('emi',new T.InterleavedBufferAttribute(c,1,3,true));o+=N*4;
 const s=new Uint8Array(b,o,N*4),si=new Uint8Array(N*4),sw=new Uint8Array(N*4);for(let i=0;i<N;i++){si[i*4]=s[i*4];si[i*4+1]=s[i*4+1];sw[i*4]=s[i*4+2];sw[i*4+1]=s[i*4+3]}g.setAttribute('skinIndex',new T.BufferAttribute(si,4));g.setAttribute('skinWeight',new T.BufferAttribute(sw,4,true));o+=N*4;
 g.setIndex(new T.BufferAttribute(N<65536?new Uint16Array(b,o,h.t*3):new Uint32Array(b,o,h.t*3),1));g.computeBoundingSphere();g.computeBoundingBox();return{h,g}}
// ---------- 몬스터 하나 ----------
const shG=new T.PlaneGeometry(1,1).rotateX(-PI/2);let shM;function shadow(){if(!shM){const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(64,64,6,64,64,62);r.addColorStop(0,'rgba(0,0,0,.82)');r.addColorStop(.55,'rgba(0,0,0,.5)');r.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=r;g.fillRect(0,0,128,128);shM=new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,depthWrite:false,polygonOffset:true,polygonOffsetFactor:-2,polygonOffsetUnits:-2})}const m=new T.Mesh(shG,shM.clone());m.renderOrder=1;return m}
// 종별 박자, 보폭, 탄성, 피격 강도, 쓰러지는 축과 높이
const MOTION={
 0:{kind:'base',rate:8,stride:.52,soft:.7,kick:1,fall:1.38,roll:.35,lift:.38},
 31:{kind:'hop',rate:9,stride:.42,soft:1.3,kick:1.1,fall:.4,roll:.3,lift:.26},
 18:{kind:'crawl',quad:true,rate:10,stride:.39,soft:.45,kick:.85,fall:.32,roll:1.57,lift:.29},
 7:{kind:'box',rate:7,stride:.58,soft:0,kick:1,fall:1.56,roll:.08,lift:.32},
 27:{kind:'flap',rate:11,stride:.32,soft:.65,kick:1,fall:1.42,roll:.58,lift:.42},
 19:{kind:'shell',quad:true,rate:4,stride:.23,soft:.16,kick:.42,fall:2.84,roll:.22,lift:.21},
 28:{kind:'dig',rate:15,stride:0,soft:1,kick:.85,fall:.25,roll:.12,lift:.2},
 110:{kind:'ram',quad:true,rate:5.6,stride:.31,soft:.22,kick:.46,fall:.24,roll:1.46,lift:.13}
};
function turn(b,x,y,z){if(b)b.rotation.set(x,y,z)}
// 120Hz 고정 간격으로 뒤따르는 관절
function follow(a,i,target,k){
 const v=a[i+1]+((target-a[i])*k-1.36*a[i+1])*k/120;
 a[i+1]=v;return a[i]+=v/120
}
function pulse(x,peak,end){return ease(0,peak,x)*(1-ease(peak,end,x))}
function initMotion(o){
 o.style=MOTION[o.id]||MOTION[0];o.frame={};
 o.s={clock:o.ph,walk:0,wind:0,attack:2,hit:2,dir:1,up:2,rest:0,j:new Float64Array(12)};
 if(!o.style.quad)return;
 // 발바닥 범위는 한 번만 측정
 const g=o.mesh.geometry.attributes,p=g.position;
 for(let i=0;i<o.bones.length;i++){
  const b=o.bones[i];if(!/^(arm|leg)[RL]$/.test(b.name))continue;
  const r=o.h.bones[i],box=new T.Box3(),v=new V();
  for(let n=0;n<p.count;n++)if(p.getY(n)<.105&&g.skinIndex.getX(n)===i)
   box.expandByPoint(v.set(p.getX(n)-r[1],p.getY(n)-r[2],p.getZ(n)-r[3]));
  if(!box.isEmpty())b.userData.sole=box
 }
}
// 몸과 자세가 기울어도 디딘 발의 최저점은 지면에 둔다
const footParent=new T.Matrix4(),footWorld=new T.Matrix4();
function plant(b,lift){
 if(!b)return;
 const box=b.userData.sole;if(!box){b.position.y+=lift;return}
 b.updateMatrix();const m=footWorld.multiplyMatrices(footParent,b.matrix).elements;
 const lo=box.min,hi=box.max;
 const y=m[13]+Math.min(m[1]*lo.x,m[1]*hi.x)+Math.min(m[5]*lo.y,m[5]*hi.y)+Math.min(m[9]*lo.z,m[9]*hi.z);
 b.position.y+=Math.max(-.16,(lift-y)/Math.max(.5,footParent.elements[5]))
}
export class Mon{
 constructor(d,id){this.id=id;this.h=d.h;this.root=new T.Group();this.pose=new T.Group();this.root.add(this.pose);this.sh=shadow();this.mat=skinMat();this.u=this.mat.userData.u;
  const B=this.bones=d.h.bones.map(b=>{const o=new T.Bone();o.name=b[0];return o});this.b={};d.h.bones.forEach((b,i)=>{const p=b[4]>=0?d.h.bones[b[4]]:null;B[i].position.set(b[1]-(p?p[1]:0),b[2]-(p?p[2]:0),b[3]-(p?p[3]:0));B[i].userData.p=B[i].position.clone();if(p)B[b[4]].add(B[i]);this.b[b[0]]=B[i]});
  const m=this.mesh=new T.SkinnedMesh(d.g,this.mat);m.add(B[0]);m.updateMatrixWorld(true);m.bind(new T.Skeleton(B));m.frustumCulled=false;this.pose.add(m);
  const at=(n,o,p)=>{const b=this.b[n],q=d.h.bones.find(x=>x[0]===n);o.position.set(p[0]-q[1],p[1]-q[2],p[2]-q[3]);b.add(o)};
  this.eyes=d.h.eyes.map(e=>{const y=makeEye(e,Math.sign(e.p[0]));at(e.bone,y.g,e.p);return y});this.fx=[];
  for(const x of d.h.x){let o;if(x.t==='fire'){o=flame(x.s);this.fx.push(o)}else if(x.t==='smoke'){o=smoke(x.s,x.c);this.fx.push(o)}else if(x.t==='tuft')o=tuft(x);
   else if(x.t==='rod'){const a=new V(...x.a),b=new V(...x.b),l=a.distanceTo(b);o=new T.Mesh(new T.CylinderGeometry(x.r*.4,x.r,l,5),new T.MeshStandardMaterial({color:x.c}));const p=a.clone().add(b).multiplyScalar(.5);o.quaternion.setFromUnitVectors(new V(0,1,0),b.clone().sub(a).normalize());at(x.bone,o,[p.x,p.y,p.z]);continue}
   else if(x.t==='mem'){const q=d.h.bones.find(y=>y[0]===x.bone),g=new T.BufferGeometry(),f=[],P=x.pts.map(p=>[p[0]-q[1],p[1]-q[2],p[2]-q[3]]),C=[0,1,2].map(i=>(P[1][i]*2+P[0][i]+P[2][i])/4);for(let i=0;i<P.length;i++)f.push(...C,...P[i],...P[(i+1)%P.length]);g.setAttribute('position',new T.Float32BufferAttribute(f,3));g.computeVertexNormals();this.b[x.bone].add(new T.Mesh(g,new T.MeshStandardMaterial({color:x.c,side:T.DoubleSide,roughness:.7,emissive:x.c,emissiveIntensity:.12})));continue}
   if(o)at(x.bone,o,x.p)}
  const bb=d.g.boundingBox;this.H=bb.max.y;this.W=Math.max(.5,bb.max.x-bb.min.x);this.ph=Math.random()*6;this.blink=2+Math.random()*3;initMotion(this);this.face=0}
 update(st){
  const {t,dt}=st,b=this.b,s=this.s,p=this.style,j=s.j,kind=p.kind;
  this.u.uF.value=st.flash||0;this.u.uI.value+=((st.frozen?.82:0)-this.u.uI.value)*(1-Math.exp(-12*dt));
  for(let i=0;i<this.fx.length;i++)this.fx[i].visible=!st.frozen;
  if(st.frozen)return;
  const dead=!!st.dead,sl=!!st.sleep,amp=st.calm?.32:1,active=dead||sl?0:1;
  const speed=(st.slow?.5:1)*(st.rage?1.35:1),atk=!!st.atk&&!!active;
  if(atk&&!s.firing)s.attack=0;
  s.firing=atk;
  if(st.hit||st.hurt&&!s.hurting){s.hit=0;s.dir=st.dir||1}
  s.hurting=!!st.hurt;
  if(st.up&&!s.above)s.up=0;
  s.above=!!st.up;
  s.rest+=Math.min(.1,dt);
  while(s.rest>=1/120-1e-9){
   s.rest-=1/120;
   const step=speed/120,charge=st.charge==null?-1:st.charge-s.rest;
   s.clock+=step*(sl?.28:dead?.16:1);s.hit+=1/120;s.attack+=1/120;s.up+=step;
   s.walk+=((st.walk||0)*active-s.walk)*.105;
   // 돌진은 0.9초에 닿고, 발사는 준비가 풀리면 바로 친다
   const strike=st.charge!=null?charge-.81:s.attack;
   const wind=active*(st.wind?1:charge>=0?(.58+.42*ease(.48,.8,charge))*(1-ease(.79,.89,charge)):0);
   s.wind+=(wind-s.wind)*(wind>s.wind?.055:.23);
   const a=active*(pulse(strike,.09,.27)-.21*pulse(strike-.23,.1,.31));
   const h=p.kick*(pulse(s.hit,.052,.19)-.19*pulse(s.hit-.15,.08,.22));
   const w=s.wind,c=s.clock,r=c*p.rate,br=Math.sin(c*2.6),walk=s.walk;
   const beat=Math.sin(r),sway=Math.sin(r*.5),d=st.death||0,flail=dead?1-ease(.2,.7,d):0;
   let y=.012*br+.025*Math.abs(beat)*walk,x=-.2*w+.34*a,roll=.055*beat*walk,yaw=0;
   let head=-.16*w+.22*a+.04*br,neck=0,squash=.09*w-.06*a-.018*br,arms=0;
   let tail=.26*Math.sin(c*2.3),flap=st.fly?beat:.18*br;
   switch(kind){
    case 'hop':{
     const jump=Math.max(0,beat),load=Math.max(0,-beat)**4;
     y=jump*(.025+.13*walk)+.1*a-.038*load;
     squash+=load*(.04+.09*walk)-jump*.08*walk;
     x+=.1*beat*walk;arms=-.55*jump-.38*a;break}
    case 'crawl':
     y=-.028+.012*br+.017*Math.abs(beat)*walk; yaw=.16*beat*walk+.07*sway;
     x=.085*w-.075*a;head=-yaw*.18+.15*w-.24*a;neck=.095*a-.045*w;
     tail=.42*Math.sin(c*2)+.46*walk*Math.sin(r-.8)-.36*a;break;
    case 'box':
     roll=.14*Math.tanh(2*beat)-.27*w+.36*a;
     yaw=.14*sway+.32*w-.42*a;y=.032*Math.abs(beat);arms=.5*beat;break;
    case 'flap':
     flap=beat+.19*Math.sin(2*r)+.52*w-.74*a;
     y=-.066*Math.cos(r-.6)+.095*w-.12*a;x+=.14*walk-.07*beat;
     roll=.12*sway;tail=.38*sway;break;
    case 'shell':
     y=.009*br-.036*w;roll=.045*beat*walk;x=.045*w-.065*a;
     neck=.046*br-.115*w+.15*a-.13*h;head=.1*br+.18*w-.17*a;break;
    case 'dig':
     y=.13*pulse(s.up,.14,.37)-.08*w+.12*a+.015*beat;
     roll=.08*sway;arms=.66*beat*(.5+walk+w)+.55*flail*Math.sin(d*37);break;
    case 'ram':
     y=-.052*w+.018*Math.abs(beat)*walk-.025*Math.max(0,Math.cos(r))**8;
     x=.11*w+.055*a;head=.38*w-.33*a+.045*br;neck=.075*a;roll=.043*beat*(walk+w);break
   }
   const live=dead?0:sl?.14:1;
   s.pitch=amp*(x*live-.29*h-.18*flail);s.roll=amp*(roll*live-s.dir*h*.17);
   s.yaw=amp*(yaw*live+s.dir*h*.15);s.y=amp*(y*live+.026*h);
   s.scale=amp*p.soft*(squash*live+.085*h);s.arms=arms*amp*(dead?flail:live);
   s.a=a*amp;s.h=h*amp;s.flail=flail*amp;s.beat=beat;s.breath=br;
   follow(j,0,amp*(head*live-.32*h+.28*flail)+(sl?.35:0),30);
   follow(j,2,amp*(.1*Math.sin(c*.83)*live-yaw*.6*live+s.dir*.3*h),24);
   follow(j,4,.035+amp*(.38*a+.42*h+.3*flail+.026*br),34);
   follow(j,6,amp*(tail*live+s.dir*(.58*h+.65*flail)),17);
   follow(j,8,amp*(flap*live+.38*h+flail*Math.sin(d*25)-.72*(dead?1-flail:0)),32);
   follow(j,10,amp*(neck*live-(dead&&kind==='shell'?.1:0)),27)
  }
  if(s.a===undefined)return;
  const T0=s.clock,wi=s.wind*amp,at=s.a,hu=s.h,sw=s.walk*amp,beat=s.beat;
  const body=b.body,hop=kind==='hop'?Math.max(0,s.y):0;
  if(body){
   body.position.copy(body.userData.p);body.position.y+=s.y;
   body.position.x+=s.dir*hu*.048;
   body.position.z+=(p.quad?.045:.08)*(at-wi)-hu*.045;
   body.scale.set(1+s.scale*.58,1-s.scale,1+s.scale*.48);
   turn(body,s.pitch,s.yaw,s.roll);
   if(p.quad&&!dead){this.pose.updateMatrix();body.updateMatrix();footParent.multiplyMatrices(this.pose.matrix,body.matrix)}
  }
  if(b.head){
   b.head.position.z=b.head.userData.p.z+j[10];
   const puff=kind==='hop'?amp*(.034*(1+s.breath)+.115*s.wind-.055*at+.15*s.flail):0;
   b.head.scale.set(1+puff,1,1+puff*.6);
   turn(b.head,j[0]+(st.up3||0),j[2]+(st.look||0),-.46*s.roll)
  }
  turn(b.jaw,j[4],0,0);turn(b.tail,-j[0]*.8+.1*amp*Math.sin(T0*1.9),j[6],0);
  for(let z=-1;z<=1;z+=2){
   const arm=z>0?b.armR:b.armL,leg=z>0?b.legR:b.legL,wing=z>0?b.wingR:b.wingL;
   const step=z*beat*sw*p.stride,f=s.flail,spread=.08+.32*wi+.56*hu+.66*f;
   if(arm)arm.position.copy(arm.userData.p);
   if(leg)leg.position.copy(leg.userData.p);
   if(p.quad){
    const lift=z*Math.cos(T0*p.rate),stomp=kind==='ram'&&z>0?Math.max(0,beat)**3*(.035+.095*wi)*amp:0;
    turn(arm,-step-.52*f-.18*hu,0,z*(.28*f+.05*hu));
    turn(leg,step+.35*f,0,z*.24*f);
    if(body&&!dead){
     plant(arm,.068*sw*Math.max(0,lift)+stomp);
     plant(leg,.065*sw*Math.max(0,-lift))
    }
   }else{
    if(leg)leg.position.y+=hop;
    if(arm&&kind==='box')arm.position.y+=z*s.arms*.095;
    turn(arm,-.1+step-wi-.78*at-.65*hu+(kind==='hop'?1:z)*s.arms-.6*f,0,z*spread);
    turn(leg,kind==='hop'?.95*hop-.45*wi:-step+(st.fly?.28+.14*j[8]:0)+.36*hu+.52*f,0,z*f*.2)
   }
   turn(wing,0,-z*(.25+.42*j[8]),z*(.1+.66*j[8]))
  }
  // 눈: 깜빡임, 노려봄, 질끈
  this.blink-=dt;if(this.blink<-.14)this.blink=1.8+Math.random()*3.5;const cl=st.sleep?1:this.blink<0?1-Math.abs(this.blink+.07)/.07:0,H=(st.hurt||st.dead)&&!st.frozen?1:0;if(H!==this.face){this.face=H;for(const e of this.eyes){e.ball.material.map=eyeMap(e.e,H?-e.sx:0);e.lz.visible=!H}}
  for(const e of this.eyes){const o=mix(e.open+wi*.28+(st.rage?.18:0),1.05,cl);e.lid.rotation.x=mix(-.95,1.25,clamp(o,0,1));e.ball.rotation.set(0,H?0:Math.sin(T0*.55)*.14,0)}
  this.u.uG.value=1+wi*1.4+.18*Math.sin(t*3+this.ph)}
 dispose(){this.mat.dispose();this.root.removeFromParent();this.sh.removeFromParent();this.mesh.skeleton.dispose()}
}
// ---------- 용암 화산 ----------
const ENV={volcano(S,R){const g=new T.Group();S.fog=new T.FogExp2(0x3a1420,.026);uRim.value.setRGB(1,.42,.16);
 g.add(new T.HemisphereLight(0xc9b8e8,0x8a3a1c,1.75));const key=new T.DirectionalLight(0xfff0dc,2.7);key.position.set(-4,8,7);key.userData.follow=1;g.add(key);const back=new T.DirectionalLight(0xff6a24,1.5);back.position.set(3,2,-8);back.userData.follow=1;g.add(back);
 // 하늘
 g.add(new T.Mesh(new T.SphereGeometry(180,40,24),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,fog:false,uniforms:{uT,uN:uNoise},vertexShader:'varying vec3 d;void main(){d=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:`varying vec3 d;uniform float uT;uniform sampler2D uN;void main(){vec3 n=normalize(d);float y=n.y;vec2 q=n.xz/(abs(y)+.22);float a=texture2D(uN,q*.075+uT*.0018).r,b=texture2D(uN,q*.16-uT*.0025).g;float c=smoothstep(.42,.72,a*.65+b*.4);vec3 s=mix(vec3(.62,.2,.1),vec3(.2,.07,.13),smoothstep(-.02,.22,y));s=mix(s,vec3(.055,.028,.075),smoothstep(.15,.75,y));vec3 cl=mix(vec3(.1,.045,.075),vec3(.62,.17,.07),smoothstep(.75,.45,a)*smoothstep(.6,.05,y));s=mix(s,cl,c*.8*smoothstep(-.01,.12,y));gl_FragColor=vec4(s*.62,1.);
#include <colorspace_fragment>
}`})));
 // 싸움터 바닥: 갈라진 돌판, 틈에 용암
 const rockU={uT,uC:uCell,uN:uNoise};
 const gm=new T.MeshStandardMaterial({color:0xffffff,roughness:.9});gm.onBeforeCompile=s=>{Object.assign(s.uniforms,rockU);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wp;').replace('#include <begin_vertex>','#include <begin_vertex>\nwp=(modelMatrix*vec4(position,1.)).xyz;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wp;uniform float uT;uniform sampler2D uC,uN;float eg;')
  .replace('#include <color_fragment>',`vec2 q=wp.xz*.052;vec4 c=texture2D(uC,q);vec3 n1=texture2D(uN,wp.xz*.21).rgb;float dd=length(wp.xz);float e=c.r+(n1.g-.5)*.05;float ht=smoothstep(.34,.62,texture2D(uN,wp.xz*.03+.3).r);float crack=1.-smoothstep(.03,.1,e);eg=crack*ht;
   vec3 k=mix(vec3(.085,.06,.085),vec3(.17,.125,.15),c.g)*(.72+n1.b*.62);k*=mix(.45,1.,smoothstep(.02,.2,e));k+=vec3(.05,.04,.045)*smoothstep(.13,.17,e)*(1.-smoothstep(.17,.24,e));diffuseColor.rgb=mix(k,vec3(.02,.01,.015),crack);`)
  .replace('#include <normal_fragment_maps>',`{vec2 h=vec2(.6/1024.,0.)*8.;float a0=min(texture2D(uC,q).r,.22),ax=min(texture2D(uC,q+h.xy*.25).r,.22),ay=min(texture2D(uC,q+h.yx*.25).r,.22);vec3 wn=normalize(vec3((a0-ax)*5.+(n1.r-.5)*.25,1.,(a0-ay)*5.+(n1.g-.5)*.25));normal=normalize((viewMatrix*vec4(wn,0.)).xyz);}`)
  .replace('#include <emissivemap_fragment>',`{float p=.72+.28*sin(uT*1.4+texture2D(uN,wp.xz*.05).r*12.);vec3 hot=mix(vec3(1.,.13,.015),vec3(1.,.62,.13),smoothstep(.45,1.,eg));float halo=(1.-smoothstep(.06,.34,e))*ht;totalEmissiveRadiance+=hot*eg*1.25*p+vec3(.55,.09,.02)*halo*.28*p;}`)};
 const R0=13,gg=new T.RingGeometry(.01,R0,96,24).rotateX(-PI/2),pa=gg.attributes.position;for(let i=0;i<pa.count;i++){const x=pa.getX(i),z=pa.getZ(i),r=Math.hypot(x,z),a=Math.atan2(z,x),k=1+.07*Math.sin(a*5)+.05*Math.sin(a*11+2)+.03*Math.sin(a*23);const e=ease(.86,1,r/R0);pa.setXYZ(i,x*mix(1,k,e),-e*.12,z*mix(1,k,e))}gg.computeVertexNormals();g.add(new T.Mesh(gg,gm));
 // 둘레의 용암 호수
 const lava=(fall)=>new T.ShaderMaterial({fog:false,uniforms:{uT,uN:uNoise},side:T.DoubleSide,vertexShader:'varying vec2 u;varying vec3 w;void main(){u=uv;vec4 p=modelMatrix*vec4(position,1.);w=p.xyz;gl_Position=projectionMatrix*viewMatrix*p;}',fragmentShader:`varying vec2 u;varying vec3 w;uniform float uT;uniform sampler2D uN;void main(){${fall?'vec2 q=vec2(u.x*.9,u.y*.55+uT*.16);float ed=smoothstep(0.,.16,u.x)*smoothstep(1.,.84,u.x);':'vec2 q=w.xz*.045+vec2(uT*.006,uT*.004);float ed=1.;'}
  float a=texture2D(uN,q+${fall?'vec2(0.)':'vec2(uT*.004)'}).r,b=texture2D(uN,q*${fall?'vec2(2.6,.8)':'2.3'}-a*.25).g;float c=smoothstep(.34,.68,a*.55+b*.55);vec3 k=mix(vec3(.32,.025,.012),vec3(.92,.2,.02),smoothstep(.0,.55,c));k=mix(k,vec3(1.,.66,.16),smoothstep(.6,1.,c));${fall?'k*=mix(.75,1.15,u.y);k*=.72;if(ed*smoothstep(1.,.9,u.y)+a*.5<.62)discard;':'float d=length(w.xz);k*=mix(.8,.46,smoothstep(14.,30.,d));'}gl_FragColor=vec4(k,1.);
#include <colorspace_fragment>
}`});
 const lk=new T.Mesh(new T.RingGeometry(10,42,80,1).rotateX(-PI/2),lava(0));lk.position.y=-.32;g.add(lk);
 // 바위 재질(점마다 색)
 const rm=new T.MeshStandardMaterial({vertexColors:true,roughness:.95,flatShading:true});rm.onBeforeCompile=s=>{Object.assign(s.uniforms,rockU);s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wp;').replace('#include <begin_vertex>','#include <begin_vertex>\nwp=(modelMatrix*vec4(position,1.)).xyz;');
  s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wp;uniform sampler2D uN;').replace('#include <color_fragment>','#include <color_fragment>\nvec3 t1=texture2D(uN,vec2(wp.x+wp.z,wp.y*2.4)*.07).rgb,t2=texture2D(uN,vec2(wp.x-wp.z,wp.y*1.3)*.31).rgb;diffuseColor.rgb*=.45+t1.r*.75+t2.g*.55;').replace('#include <normal_fragment_maps>','normal=normalize(normal+(t1-.5)*.7+(t2-.5)*.75);')};
 const hash=(a,b=0)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)},n2=(x,y)=>{const i=Math.floor(x),j=Math.floor(y),f=x-i,h=y-j,u=f*f*(3-2*f),v=h*h*(3-2*h);return mix(mix(hash(i,j),hash(i+1,j),u),mix(hash(i,j+1),hash(i+1,j+1),u),v)};
 const rock=(geo,amp,fq,low=0)=>{geo=geo.index?geo.toNonIndexed():geo;const p=geo.attributes.position,c=new Float32Array(p.count*3);for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),l=Math.hypot(x,z)||1,d=(n2(x*fq+z*fq*.7+9,y*fq*1.4+3)-.5)*2*amp;p.setXYZ(i,x+x/l*d,y+(n2(x*fq,z*fq)-.5)*amp,z+z/l*d)}geo.computeVertexNormals();const bb=(geo.computeBoundingBox(),geo.boundingBox);for(let i=0;i<p.count;i++){const h=(p.getY(i)-bb.min.y)/(bb.max.y-bb.min.y),q=Math.floor(i/3),v=.75+hash(q)*.5,g=low*Math.pow(1-h,5);c[i*3]=(.075+.05*h)*v+g*.75;c[i*3+1]=(.045+.045*h)*v+g*.12;c[i*3+2]=(.075+.055*h)*v+g*.02}geo.setAttribute('color',new T.BufferAttribute(c,3));return geo};
 // 병풍처럼 둘러선 절벽. 네 곳은 낮게 트여 용암 폭포가 흐른다
 const falls=[-.62,1.05,2.75,4.2],NA=240,NH=9,cg=new T.BufferGeometry(),cp=[],ci=[];for(let j=0;j<=NH;j++)for(let i=0;i<=NA;i++){const a=i/NA*PI*2,ii=i%NA;let gap=1;for(const f of falls){const d=Math.abs(((a-f+PI*3)%(PI*2))-PI);gap=Math.min(gap,ease(.05,.16,d))}
  const hh=(4.2+5.5*n2(ii*.09*1.0,7)+3.2*n2(ii*.31,2))+3.4*(1-gap),h=j/NH,r=30-4.5*(n2(ii*.17,h*3)-.3)-3*(1-h)*n2(ii*.4,h*6+20)+h*4+(1-gap)*3.4;cp.push(Math.sin(a)*r,-.6+hh*h+(j?(n2(ii*.8,h*9)-.5)*.9:0),-Math.cos(a)*r)}
 for(let j=0;j<NH;j++)for(let i=0;i<NA;i++){const a=j*(NA+1)+i,b=a+1,c=a+NA+1,d=c+1;ci.push(a,b,c,b,d,c)}cg.setAttribute('position',new T.Float32BufferAttribute(cp,3));cg.setIndex(ci);const cliff=new T.Mesh(rock(cg,.0,1,1.0),rm);cliff.material.side=T.DoubleSide;g.add(cliff);
 for(const a of falls){const w=2.6+hash(a*9)*1.6,m=new T.Mesh(new T.PlaneGeometry(w,7.4,1,1),lava(1));m.position.set(Math.sin(a)*26.8,2.5,-Math.cos(a)*26.8);m.lookAt(0,2.5,0);g.add(m)}
 // 멀리 솟은 화산과 연기, 솟구치는 불덩이
 const vg=rock(new T.CylinderGeometry(5.5,34,30,40,10,true),1.6,.16,0),vm=new T.Mesh(vg,rm);vm.position.set(34,12,-86);g.add(vm);const vt=new T.Mesh(new T.CylinderGeometry(5.2,5.2,.5,24),new T.MeshBasicMaterial({color:0xff7a22,fog:false}));vt.position.set(34,26.6,-86);g.add(vt);
 for(const [dx,s] of[[0,34],[3,26]]){const q=smoke(s,'#4a2a30');q.position.set(34+dx,27,-88);g.add(q)}{const f=flame(13);f.position.set(34,26,-85);g.add(f)}
 // 싸움터 둘레 바위와 뾰족 바위(가까운 것일수록 깊이가 느껴짐)
 const rg=[rock(new T.IcosahedronGeometry(1,2),.34,1.5),rock(new T.DodecahedronGeometry(1,1),.4,1.2),rock(new T.ConeGeometry(.72,3,7,5),.24,1.4,.5)];rg.forEach((q,k)=>{const n=k===2?22:26,im=new T.InstancedMesh(q,rm,n),o=new T.Object3D();for(let i=0;i<n;i++){const a=i/n*PI*2+hash(i,k)*.5,r=k===2?13.5+hash(i,k+3)*12:13.3+hash(i,k+5)*1.3,s=k===2?.8+hash(i,k+7)*1.5:.22+hash(i,k+9)*.62;o.position.set(Math.sin(a)*r,k===2?s*.9-.5:s*.18-.05,-Math.cos(a)*r);o.rotation.set((hash(i,1)-.5)*.35,hash(i,2)*6,(hash(i,3)-.5)*.35);o.scale.set(s,s*(k===2?1:.62+hash(i,4)*.4),s);o.updateMatrix();im.setMatrixAt(i,o.matrix)}im.frustumCulled=false;g.add(im)});
 // 불티
 const N=170,ep=new Float32Array(N*3),es=new Float32Array(N);for(let i=0;i<N;i++){const a=Math.random()*7,r=2.5+Math.random()*17;ep.set([Math.sin(a)*r,Math.random()*9,-Math.cos(a)*r],i*3);es[i]=Math.random()}const eg=new T.BufferGeometry();eg.setAttribute('position',new T.BufferAttribute(ep,3));eg.setAttribute('s',new T.BufferAttribute(es,1));
 const em=new T.Points(eg,new T.ShaderMaterial({uniforms:{uT,uPx:{value:R.domElement.height}},transparent:true,depthWrite:false,blending:T.AdditiveBlending,vertexShader:'attribute float s;uniform float uT,uPx;varying float a;void main(){vec3 p=position;p.y=mod(p.y+uT*(.35+s*.7),9.);p.x+=sin(uT*.7+s*30.)*.5;p.z+=cos(uT*.6+s*20.)*.5;a=smoothstep(0.,.6,p.y)*smoothstep(9.,5.,p.y)*(.55+.45*sin(uT*5.+s*60.));vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;gl_PointSize=clamp(uPx*.034*(.4+s)/-m.z,1.5,16.);}',fragmentShader:'varying float a;void main(){float d=length(gl_PointCoord-.5);gl_FragColor=vec4(vec3(1.,.42,.1)*smoothstep(.5,.05,d)*a,1.);\n#include <colorspace_fragment>\n}'}));em.frustumCulled=false;g.add(em);
 return g}};
// ---------- 블렌더 모형 ----------
// 뼈대까지 함께 복제(뼈와 살의 짝을 다시 맞춤)
function cloneRig(src){const c=src.clone(),m=new Map(),w=(a,b)=>{m.set(a,b);a.children.forEach((x,i)=>w(x,b.children[i]))};w(src,c);src.traverse(o=>{if(o.isSkinnedMesh){const n=m.get(o);n.skeleton=o.skeleton.clone();n.skeleton.bones=o.skeleton.bones.map(b=>m.get(b));n.bind(n.skeleton,o.bindMatrix)}});return c}
// 클립: idle walk windup attack hit death sleep (보스는 roar slam)
// 디자인팀 제안: 조각된 불뿔을 그대로 불로 움직인다. 뿔은 재질 그림의 [.76~.99, .48~.71] 자리, 모형 높이 1.41~2.40
const HORN_V=`{vec2 q=uv;hornK=step(.755,q.x)*step(q.x,.995)*step(.475,q.y)*step(q.y,.715)*step(1.40,position.y);hornH=clamp((position.y-1.41)/.99,0.,1.);
 float w=hornK*hornH*hornH;transformed.y+=hornK*(hornH*(.30-.62*uD)+w*.10*sin(uT*7.));transformed.x+=w*(.09*sin(uT*5.3-hornH*5.)+.04*sin(uT*11.-hornH*11.));transformed.z+=w*(-.06+.06*sin(uT*6.7-hornH*5.+1.));}`;
const HORN_F=`if(hornK>.5){float a=texture2D(uN,vec2(vPosH.x*.9+vPosH.z*.6,vPosH.y*.30-uT*.45)).r,b=texture2D(uN,vec2(vPosH.x*2.2-vPosH.z*1.4,vPosH.y*.55-uT*.95)).g;float rim=pow(1.-abs(dot(normalize(vNormal),normalize(vViewPosition))),1.6);float st=1.-texture2D(emissiveMap,vEmissiveMapUv).g;
 float f=hornH*1.05-.13+(a-.5)*1.1+(b-.5)*.6+rim*.42+st*.45;vec3 k=mix(vec3(1.,.86,.26),vec3(1.,.56,.05),smoothstep(.12,.55,f));k=mix(k,vec3(.97,.30,.03),smoothstep(.55,1.,f));k=mix(k,vec3(.80,.14,.03),smoothstep(1.05,1.5,f));if(hornH>.62&&b<(hornH-.62)*1.15)discard;k=mix(k,vec3(.30,.13,.12)+k*.18,uD);gl_FragColor=mix(vec4(k*(1.02+.05*sin(uT*13.)),1.),vec4(.30,.66,1.,1.)*(.55+.45*rim+.25*st),uI);}`;
// 몽글몽글한 화산 연기: 둥근 덩이 일곱이 차례로 솟으며 커지고 뒤로 흐른다
function puffs(s,st){const g=new T.Group(),n=10,G=new T.PlaneGeometry(1,1),ms=[];for(let i=0;i<n;i++){const m=new T.Mesh(G,new T.ShaderMaterial({uniforms:{uA:{value:0},uH:{value:0},uR:{value:i*1.7},uN:uNoise},transparent:true,depthWrite:false,vertexShader:FX_V.replace('uniform float uS;','').replace(/if\(uS>0\.\)\{[^}]*\}/,''),fragmentShader:`varying vec2 u;uniform float uA,uH,uR;uniform sampler2D uN;void main(){vec2 p=u*2.-1.;float n=texture2D(uN,u*.55+uR).r;float d=length(p)+(n-.5)*1.25;if(d>.95)discard;float l=clamp(.5+.5*dot(normalize(vec3(p,.7)),normalize(vec3(-.4,.8,.5))),0.,1.);vec3 c=${st?'mix(vec3(.46,.42,.44),vec3(.86,.82,.82),l*l)':'mix(vec3(.15,.11,.14),vec3(.50,.43,.47),l*l)'};${st?'':'c=mix(c,vec3(1.,.42,.08),(1.-smoothstep(0.,.35,uH))*(1.-l)*.9);'}gl_FragColor=vec4(c,uA*smoothstep(.92,.68,d));}`}));m.frustumCulled=false;m.userData.i=i;g.add(m);ms.push(m)}
 g.userData.tick=t=>ms.forEach((m,i)=>{const h=(t*.22+i/n)%1;m.position.set(Math.sin(i*2.4)*.11*(.4+h)+h*.12,h*.95,-h*.62).multiplyScalar(s*1.7);m.scale.setScalar(s*(.30+h*.7)*(.8+.4*((i*7)%5)/4));m.material.uniforms.uA.value=Math.min(1,h*8)*(1-h*h)*(st?.6:.88);m.material.uniforms.uH.value=h});return g}
// 도롱뇽 둘레에 떠 있는 불씨 돌
const emG=new T.OctahedronGeometry(1,0);function embers(){const g=new T.Group(),m=new T.MeshStandardMaterial({color:0xff8a1e,emissive:0xff4a00,emissiveIntensity:.55,flatShading:true,roughness:.35}),m2=new T.MeshStandardMaterial({color:0xffc04a,emissive:0xff8a00,emissiveIntensity:.6,flatShading:true,roughness:.35}),L=[[-.62,.72,-.1,.05],[-.74,.52,.1,.034],[-.42,.98,-.25,.036],[.46,.95,-.2,.032],[.68,.44,.15,.034],[.6,.66,-.15,.024]].map(([x,y,z,r],i)=>{const o=new T.Mesh(emG,i%2?m2:m);o.scale.set(r,r*1.25,r);o.userData=[x,y,z,i];g.add(o);return o});
 g.userData.tick=t=>L.forEach(o=>{const[x,y,z,i]=o.userData;o.position.set(x,y+Math.sin(t*1.7+i*1.9)*.05,z);o.rotation.set(t*.5+i,t*.8+i*2,0)});return g}
// 뿔 밑동의 한가운데
function hornBase(g){const p=g.attributes.position,q=g.attributes.uv,c=new T.Vector3();let n=0;for(let i=0;i<p.count;i++){const x=q.getX(i),y=q.getY(i);if(x>.755&&x<.995&&y>.475&&y<.715&&p.getY(i)>1.4&&p.getY(i)<1.6){c.x+=p.getX(i);c.z+=p.getZ(i);n++}}return c.multiplyScalar(1/Math.max(1,n)).setY(1.44)}
const STEP={18:.48,31:.59,27:.9,19:.28,7:.48,28:.3,110:.36,11:.31,8:.53,22:1.1,21:.9,30:.48,106:.34,107:.26,1:.63,20:.62,23:1.25,16:.7,9:.4,25:1.1,24:0.7,29:.304,10:0.55,26:1.3,108:0.286,3:0.432,4:0.72,109:1.28,12:0.288,15:1.8,6:1.19,32:0.244,111:0.383,33:0.32,2:0.66,17:0.384,112:0.5,5:0.165,13:0.54,14:0.394,103:0.6,101:0.42,102:0.3,105:0.3,104:0.2233};
// 조각한 불(재질 이름 fire, UV v=밑동 0 ~ 끝 1): 끝으로 갈수록 흔들리고 결이 위로 흐른다
function fireMat(u,A){const m=new T.ShaderMaterial({side:T.DoubleSide,uniforms:{uT,uN:uNoise,uD:u.uD,uI:u.uI,uF:u.uF,uA:{value:A}},vertexShader:`varying float h;varying vec3 vp,vn,ve;uniform float uT,uD,uA;
#include <common>
#include <skinning_pars_vertex>
void main(){h=clamp(uv.y,0.,1.);vp=position/uA;
#include <beginnormal_vertex>
#include <skinbase_vertex>
#include <skinnormal_vertex>
#include <defaultnormal_vertex>
#include <begin_vertex>
float w=h*h*uA;transformed.y+=w*(.16+.12*sin(uT*7.+vp.x*4.)-.7*uD);transformed.x+=w*(.13*sin(uT*5.3-h*5.+vp.z*3.)+.06*sin(uT*11.-h*11.));transformed.z+=w*.09*sin(uT*6.7-h*5.+1.);
#include <skinning_vertex>
#include <project_vertex>
vn=normalize(transformedNormal);ve=-mvPosition.xyz;}`,fragmentShader:`varying float h;varying vec3 vp,vn,ve;uniform float uT,uD,uI,uF;uniform sampler2D uN;
void main(){float a=texture2D(uN,vec2(vp.x*.45+vp.z*.3,vp.y*.22-uT*.5)).r,b=texture2D(uN,vec2(vp.x*1.1-vp.z*.7,vp.y*.4-uT*1.)).g,rim=pow(1.-abs(dot(normalize(vn),normalize(ve))),1.6);float f=h*1.05-.13+(a-.5)*1.1+(b-.5)*.6+rim*.42;if(h>.62&&b<(h-.62)*1.15)discard;
vec3 k=mix(vec3(1.,.88,.30),vec3(1.,.56,.05),smoothstep(.12,.55,f));k=mix(k,vec3(.97,.30,.03),smoothstep(.55,1.,f));k=mix(k,vec3(.80,.14,.03),smoothstep(1.05,1.5,f));k=mix(k,vec3(.30,.13,.12)+k*.18,uD);k=mix(k*(1.02+.05*sin(uT*13.)),vec3(.30,.66,1.)*(.6+.5*rim),uI);gl_FragColor=vec4(k+uF*.4,1.);}`});m.skinning=true;return m}
// 얼굴의 생기: 카메라 왼쪽 위에서 부드럽게 감싸는 빛, 윤곽 빛, 눈(거칠기 .3 아래)의 큰 반짝임과 홍채 아래쪽 밝기. 디자인팀 지적을 아스트라와 짚어 넣음(12/31)
export const LIFT={value:1},RIM={value:new T.Color(1.5,.62,.22)};
const RIM16={value:new T.Color(3.4,2.3,6.5)}; // 그림자손: 어두운 숲에서 윤곽이 서게 달빛 테두리
const RIMS={value:new T.Color(.28,.3,.62)}; // 설산의 흰 몹: 밝은 테두리는 눈밭에 녹으므로 짙은 남보라로 눌러 세운다
const BODY16=new T.Color(1,1,1); // 그림자손 몸빛: 동굴에서만 밝힌다
const SAT={112:1.25,17:1.35,33:1.3,6:1.1,109:1.4,19:.8,16:1.7,13:1.3};
// 눈알이 납작한 몹: 반사가 눈을 통째로 덮어 하얘지므로 그려 넣은 반짝임만 남긴다
const FLATEYE=new Set([24]);
const LIFT_F=`{vec3 lN=normalize(nonPerturbedNormal),lV=normalize(vViewPosition),lL=normalize(vec3(-.5,.62,.72));float lw=clamp(dot(lN,lL)*.5+.5,0.,1.),lr=1.-clamp(dot(lN,lV),0.,1.),ey=(1.-smoothstep(.24,.36,roughnessFactor))*(1.-uI);
 vec3 o=outgoingLight-totalEmissiveRadiance;float sh=mix(.50,1.30,smoothstep(.12,.95,lw));o*=mix(vec3(1.),sh*mix(vec3(.86,.84,1.06),vec3(1.03,1.,.95),smoothstep(.2,.7,lw)),1.-ey*.6);
 float l=dot(o,vec3(.3,.59,.11));o=max(vec3(0.),mix(vec3(l),o,uSat));
 float rr=smoothstep(.45,.95,lr)*smoothstep(-.1,.7,dot(lN,normalize(vec3(.8,.35,-.35))));o+=(diffuseColor.rgb*.9+.1)*uRim*rr*(1.-ey);
 float lh=max(dot(lN,normalize(lL+lV)),0.);o+=ey*(vec3(1.,.97,.9)*1.6*smoothstep(.978,.993,lh)+diffuseColor.rgb*.6*clamp(.3-lN.y,0.,1.));
 outgoingLight=mix(outgoingLight,o+totalEmissiveRadiance,uL);}
#include <opaque_fragment>`;
export class GMon{
 constructor(d,id){this.id=id;const k=GLB[id][1]/(d.box.max.y-d.box.min.y);this.k=k;this.root=new T.Group();this.pose=new T.Group();this.root.add(this.pose);this.sh=shadow();
  const m=this.model=cloneRig(d.glb.scene);m.scale.multiplyScalar(k);this.pose.add(m);this.u={uF:{value:0},uI:{value:0},uD:{value:0}};this.mats=[];const seen=new Map();
  m.traverse(o=>{if(!o.isMesh)return;o.frustumCulled=false;if(o.material.name==='fire'){o.geometry.computeBoundingBox();const b=o.geometry.boundingBox,q=fireMat(this.u,Math.max(.05,b.max.y-b.min.y));this.mats.push(q);o.material=q;return}let q=seen.get(o.material);if(!q){q=o.material.clone();if(q.isMeshStandardMaterial){q.envMap=around;q.envMapIntensity=.9;q.normalScale.setScalar(.7);q.aoMapIntensity=1.25;if(id===19)q.color.setRGB(.92,.83,.95);if(id===21)q.color.setRGB(.62,.57,.62);if(id===11)q.color.setRGB(.78,.75,.79);if(id===106)q.color.setRGB(.7,.66,.72);if(id===29)q.color.setRGB(.98,.84,.6);if(id===108)q.color.setRGB(.86,.8,.86);if(id===3)q.color.setRGB(.9,.8,.66);if(id===4)q.color.setRGB(.66,.63,.62);if(id===109)q.color.setRGB(.56,.58,.66);if(id===16)q.color=BODY16;if(id===6)q.color.setRGB(.5,.62,.8);if(id===112){q.color.setRGB(.6,.57,.72);q.normalScale.setScalar(1.3);q.aoMapIntensity=1.25}if(id===14)q.color.setRGB(.74,.86,.95);if(id===102)q.color.setRGB(.82,.74,.66);if(id===13)q.color.setRGB(.98,.7,.86);if(id===17)q.color.setRGB(.66,.82,.72);if(id===33)q.color.setRGB(.6,.64,.74);if(id===107){q.color.setRGB(.8,.8,.82);q.normalScale.setScalar(2.2);q.aoMapIntensity=1.7}if(id===18){q.normalScale.setScalar(.55);q.envMapIntensity=.3;q.roughness=1;q.aoMapIntensity=1.3}}q.onBeforeCompile=h=>{h.uniforms.uF=this.u.uF;h.uniforms.uI=this.u.uI;h.uniforms.uL=LIFT;if(id===107){h.uniforms.uNB=uNoise;h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vB;').replace('#include <begin_vertex>','#include <begin_vertex>\nvB=position;')}h.uniforms.uRim=id===16?RIM16:id===112||id===33?RIMS:RIM;h.uniforms.uSat={value:SAT[id]||1.14};if(id===110){h.uniforms.uT=uT;h.uniforms.uN=uNoise;h.uniforms.uD=this.u.uD;h.uniforms.uHB={value:hornBase(o.geometry)};h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nuniform float uT,uD;varying float hornK,hornH;varying vec3 vPosH;').replace('#include <begin_vertex>','#include <begin_vertex>\nvPosH=position;'+HORN_V)}h.fragmentShader=(id===110?h.fragmentShader.replace('#include <colorspace_fragment>','#include <colorspace_fragment>\n'+HORN_F):h.fragmentShader).replace('#include <common>','#include <common>\nuniform float uF,uI,uL;uniform vec3 uRim;uniform float uSat;'+(id===107?'varying vec3 vB;uniform sampler2D uNB;':'')+(id===110?'uniform float uT,uD;uniform vec3 uHB;uniform sampler2D uN;varying float hornK,hornH;varying vec3 vPosH;':'')).replace('#include <opaque_fragment>',FLATEYE.has(id)?LIFT_F.replace('vec3(1.,.97,.9)*1.6','vec3(0.)').replace('float sh=mix','o-=ey*.9*(reflectedLight.directSpecular+reflectedLight.indirectSpecular);float sh=mix'):LIFT_F).replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n'+(id===106?'{float gk=clamp((diffuseColor.g-max(diffuseColor.r,diffuseColor.b))*5.,0.,1.);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.10,.19,.045)*(.5+1.6*diffuseColor.g),gk);}':'')+(id===107?'{float e=max(totalEmissiveRadiance.r,max(totalEmissiveRadiance.g,totalEmissiveRadiance.b));diffuseColor.rgb*=1.-.8*smoothstep(.1,.6,e);totalEmissiveRadiance*=mix(1.05,.7+2.4*smoothstep(.12,.6,e),step(totalEmissiveRadiance.r,totalEmissiveRadiance.g*1.02));}'+'float ml=dot(diffuseColor.rgb,vec3(.3,.59,.11));if(diffuseColor.r>diffuseColor.g*1.15)diffuseColor.rgb*=.6+smoothstep(.02,.2,ml)*.7;if(diffuseColor.r>diffuseColor.g*1.15&&diffuseColor.r<diffuseColor.g*9.){float u1=(vB.x+vB.z*.8)*4.2,b1=abs(texture2D(uNB,vec2(u1,vB.y*1.1)).r-.5),b2=abs(texture2D(uNB,vec2(u1*2.1+.3,vB.y*2.6+.2)).g-.5);diffuseColor.rgb*=mix(.22,1.15,smoothstep(0.,.09,b1))*mix(.6,1.05,smoothstep(0.,.06,b2));}if(false)':'')+'{float e=max(totalEmissiveRadiance.r,max(totalEmissiveRadiance.g,totalEmissiveRadiance.b));diffuseColor.rgb*=1.-.92*smoothstep(.04,.45,e);totalEmissiveRadiance=mix(vec3(e,pow(totalEmissiveRadiance.g/max(e,.001),1.5)*e,pow(totalEmissiveRadiance.b/max(e,.001),2.2)*e),totalEmissiveRadiance,smoothstep(.05,.3,(max(totalEmissiveRadiance.g,totalEmissiveRadiance.b)-totalEmissiveRadiance.r)/max(e,.001)))*.95;'+(id===18?'float sa=(max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b))-min(diffuseColor.r,min(diffuseColor.g,diffuseColor.b)))/max(.001,max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b)));diffuseColor.rgb=mix(diffuseColor.rgb*vec3(.36,.37,.44),diffuseColor.rgb*vec3(1.1,1.06,.9),smoothstep(.45,.8,sa));totalEmissiveRadiance*=1.7;':id===110?'float mx=max(diffuseColor.r,max(diffuseColor.g,diffuseColor.b)),sa=(mx-min(diffuseColor.r,min(diffuseColor.g,diffuseColor.b)))/max(.001,mx);diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.30,.215,.155)*(mx/.62),smoothstep(.28,.45,mx)*(1.-smoothstep(.62,.8,sa))*(1.-hornK));float hg=smoothstep(.42,.0,distance(vPosH.xz,uHB.xz))*smoothstep(.34,.0,abs(vPosH.y-uHB.y))*(1.-hornK);totalEmissiveRadiance+=vec3(1.,.30,.03)*hg*(.55+.12*sin(uT*9.))*(1.-uD)*(1.-uI);':'')+'}\ndiffuseColor.rgb=mix(diffuseColor.rgb,vec3(.42,.78,1.),uI*.55);totalEmissiveRadiance=mix(totalEmissiveRadiance,vec3(.05,.16,.24),uI)+vec3(1.,.9,.75)*uF*.8;')};q.customProgramCacheKey=()=>'mob'+(id===18||id===106||id===107||id===110||FLATEYE.has(id)?id:0);seen.set(o.material,q);this.mats.push(q)}o.material=q});
  this.b={};m.traverse(o=>{if(o.isBone)this.b[o.name]=o});this.head=this.b.head||this.b.Head;this.neck=this.b.neck||this.b.Neck;if(id===106){m.scale.x*=1.13;m.scale.z*=1.08;this.b.hammer?.scale.setScalar(1.12);for(const n of['upperL','upperR'])this.b[n].scale.multiplyScalar(1.1)}if(id===107){m.scale.x*=1.1;m.scale.z*=1.06}this.b.body=this.b.pelvis||this.b.hips||this.b.spine||m;
  this.mx=new T.AnimationMixer(m);this.a={};for(const c of d.glb.animations){const a=this.mx.clipAction(c);a.enabled=true;this.a[c.name]=a}
  for(const n of['windup','attack','hit','death','roar','slam'])if(this.a[n]){this.a[n].setLoop(T.LoopOnce,1);this.a[n].clampWhenFinished=true}
  this.H=(d.box.max.y-d.box.min.y)*k;this.W=Math.max(.5,(d.box.max.x-d.box.min.x)*k);this.style={kind:'glb',soft:.35,fall:0,roll:0,lift:.05,down:id===8?.2:0};this.frame={};this.cur='';this.w={};this.busy=0;this.lk=0;
  this.fx=[];for(const n in this.b){const e=/^fx_(volcano|smoke)/.test(n)&&id!==27?puffs(GLB[id][2]||.3,id===7||id===106):null;if(e){this.b[n].updateWorldMatrix(true,false);e.scale.multiplyScalar(1/k);this.b[n].add(e);this.fx.push(e)}}
  if(id===18){const e=embers();this.pose.add(e);this.fx.push(e)}
  this.to('idle',0);if(this.a.idle)this.a.idle.time=Math.random()*this.a.idle.getClip().duration;this.mx.update(0)}
 // 앞 동작에서 부드럽게 넘어감
 to(n,f=.12,re){const a=this.a[n];if(!a||this.cur===n&&!re)return;const o=this.a[this.cur];a.reset();a.setEffectiveWeight(1);a.setEffectiveTimeScale(1);a.play();if(o&&o!==a)f>0?a.crossFadeFrom(o,f,false):o.stop();this.cur=n}
 once(n,f,extra=0){const a=this.a[n];if(!a)return;this.to(n,f,1);this.busy=a.getClip().duration+extra}
 // 우리 집에는 땅 모형이 없어 두더지가 숨으면 몸이 바닥 아래로 비친다: 바닥 아래는 잘라 낸다
 ground(st){if(this.b.mound){if(st.gy!=null){if(!this.cut){this.cut=new T.Plane(new V(0,1,0),0);for(const q of this.mats){q.clippingPlanes=[this.cut];q.needsUpdate=true}}this.cut.constant=.07*this.root.scale.x-st.gy}const o=this.b.mound,y=o.position.y===this.mdW?this.mdB:o.position.y;this.mdB=y;o.position.y=this.mdW=y+(st.sink||0)/this.k;const w=1-.22*Math.min(1,(st.dn||0));o.scale.set(w,1-.45*(st.dn||0),w)}}
 update(st){const{dt}=st;this.u.uF.value=(st.flash||0)*.42;this.u.uI.value+=((st.frozen?1:0)-this.u.uI.value)*(1-Math.exp(-12*dt));for(const f of this.fx){f.visible=!st.frozen&&!(st.dead&&st.death>.6);f.userData.tick&&f.userData.tick(uT.value)}
  if(st.frozen)return;
  if(st.dead){this.u.uD.value=T.MathUtils.smoothstep(st.death||0,.3,.6);const a=this.a.death;if(a){if(this.cur!=='death')this.to('death',.06);a.paused=true;a.time=Math.min(1,(st.death||0)/.86)*a.getClip().duration*.999}this.mx.update(a?dt*.0001+dt:dt);if(a)a.time=Math.min(1,(st.death||0)/.86)*a.getClip().duration*.999;this.ground(st);return}
  this.busy=Math.max(0,this.busy-dt);
  const ch=st.charge,sl=this.cur==='slam'&&this.busy>.1&&ch==null,strike=ch!=null?ch>=.75:st.atk&&!this.was&&!sl;
  if(st.hit||st.hurt&&!this.hu){if(this.cur!=='attack'||this.busy<.35)this.once('hit',.035)}
  else if(strike&&!this.st){this.once('attack',.05)}
  else if(st.up&&!this.up&&this.a.slam)this.once('slam',.08);
  else if((st.rage&&!this.rg||st.hello&&!this.met)&&this.a.roar&&!sl)this.once('roar',.12);
  else if(this.cur!=='attack'&&!sl&&(st.wind||ch!=null&&ch<.75))this.to('windup',.1);
  else if(!this.busy)this.to(st.sleep?'sleep':st.walk>.25?'walk':'idle',.18);
  this.was=st.atk;this.met=1;this.st=ch!=null?ch>=.75:false;this.hu=st.hurt;this.up=st.up;this.rg=st.rage;
  this.mx.timeScale=this.cur==='walk'?Math.min(this.id===5?4.5:2.4,Math.max(.55,(st.spd||0)/(STEP[this.id]||.6))):(st.slow?.5:1)*(st.rage&&!this.busy?1.25:1);this.mx.update(Math.min(.1,dt));
  // 땅속으로 들어가도 흙더미는 땅 위에 남는다
  this.ground(st);
  // 몸은 비스듬해도 얼굴은 아이 쪽을 본다
  if(this.id===18&&this.b.cheekL&&!st.sleep){const w=this.cur==='idle'||this.cur==='walk'?1:0;this.sm=(this.sm||0)+(w-(this.sm||0))*Math.min(1,dt*8);const c=this.b.cheekL.position,y=c.y===this.smW?this.smB:c.y;this.smB=y;c.y=this.smW=y+.05*this.sm;}
  this.model.position.x=ch!=null&&ch>.2&&ch<.62?Math.sin(ch*52)*.016*Math.min(1,(ch-.2)*5):0;
  const L=st.look||0;if(L&&this.head){const w=st.sleep?0:1;if(this.neck){turnY(this.neck,L*.45*w);turnY(this.head,L*.55*w)}else turnY(this.head,L*w)}}
 dispose(){this.mx.stopAllAction();this.mats.forEach(m=>m.dispose());this.root.removeFromParent();this.sh.removeFromParent();this.model.traverse(o=>o.skeleton&&o.skeleton.dispose())}
}
// 몸의 위쪽 축으로 뼈를 돌림(뼈마다 축이 달라도 같은 방향)
const _q=new T.Quaternion(),_p=new T.Quaternion(),_y=new T.Vector3(0,1,0);
function turnY(b,a){b.parent.getWorldQuaternion(_p);_q.setFromAxisAngle(_y.set(0,1,0).applyQuaternion(_p.invert()),a);b.quaternion.premultiply(_q);b.updateMatrixWorld(true)}
export const make=(d,id)=>d.glb?new GMon(d,id):new Mon(d,id);
// ---------- 무대 ----------
// ---------- 성벽 전장(블렌더로 만든 무대 m3d/castle.glb. 빛은 색에 구워져 있다) ----------
const RIMC={volcano:[1.5,.62,.22],castle:[1.35,.92,.5],forest:[.62,.95,1.45],space:[.55,1.1,1.6],sky:[1.25,1.2,1.05],cave:[1.1,.7,1.5],snow:[.8,1.15,1.5],home:[1.1,1,.85]},STAGE={castle:'castle.glb',forest:'forest.glb',space:'space.glb',sky:'sky.glb',cave:'cave.glb',snow:'snow.glb'},stg={};
export const loadStage=n=>!STAGE[n]?Promise.resolve():stg[n]||(stg[n]=getGlb(STAGE[n]).catch(e=>{delete stg[n];throw e}));
const WAVE=(b,a,v='')=>m=>{m.onBeforeCompile=h=>{h.uniforms.uT=uT;h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nuniform float uT;'+v+(v?'attribute vec2 uvR;':'')).replace('#include <begin_vertex>','#include <begin_vertex>\n'+b);if(a)h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nuniform float uT;'+v).replace('#include <map_fragment>',a)};return m};
const sun=(g,c,k,x,y,z)=>{const l=new T.DirectionalLight(c,k);l.position.set(x,y,z);l.userData.follow=1;g.add(l)};
// 세 점짜리 외톨이 불티는 불길과 함께 늘어나 종잇조각처럼 보인다. 걷어 낸다
function loose(g){const I=g.index;if(!I||g.userData.loose)return;g.userData.loose=1;const n=new Map(),a=I.array,P=g.attributes.position,K=i=>P.getX(i).toFixed(3)+P.getY(i).toFixed(3)+P.getZ(i).toFixed(3);for(const i of a)n.set(K(i),(n.get(K(i))||0)+1);const o=[];for(let i=0;i<a.length;i+=3)if(!(n.get(K(a[i]))===1&&n.get(K(a[i+1]))===1&&n.get(K(a[i+2]))===1))o.push(a[i],a[i+1],a[i+2]);g.setIndex(o)}
// 블렌더 무대를 놓고 이름과 재질을 보고 움직인다: fire 불, flag_ 깃발, water 물, sway_ 흔들리는 풀잎, glow_ 숨 쉬는 빛, cloud_ 흐르는 구름
function putStage(g,name,wc,then){loadStage(name).then(d=>{if(g.userData.gone||!d)return;const s=d.scene.clone(true),cl=[],gl=[],sp=[],bl=[];s.traverse(o=>{if(!o.isMesh)return;o.frustumCulled=false;const n=o.name+' '+(o.parent?.name||''),mn=o.material.name;if((mn==='fire'||/flag_/.test(n))&&!o.geometry.attributes.normal)o.geometry.computeVertexNormals();
  if(mn==='fire'){loose(o.geometry);o.geometry.computeBoundingBox();const b=o.geometry.boundingBox;o.material=fireMat({uF:{value:0},uI:{value:0},uD:{value:0}},Math.max(.05,b.max.y-b.min.y));return}
  o.material=o.material.clone();o.material.fog=false;const uv2=()=>o.geometry.setAttribute('uvR',o.geometry.attributes.uv1||o.geometry.attributes.uv);
  if(/blink_/.test(n))o.renderOrder=.5;
  if(/flag_/.test(n)){o.material.side=T.DoubleSide;WAVE('{float k=uv.x,w=uT*3.4+position.x*1.3+position.z*1.7;transformed+=normal*(sin(k*7.-w)*.16+sin(k*13.-w*1.7)*.05)*k;transformed.y+=(sin(k*5.-w*.8)*.05-.05*k)*k;}')(o.material)}
  else if(mn==='water'){uv2();WAVE('vRv=uvR;',wc,'varying vec2 vRv;')(o.material)}
  else if(/sway_/.test(n)){uv2();WAVE('{float k=uvR.y*uvR.y,w=uT*1.5+position.x*.8+position.z*.6;transformed.x+=(sin(w)*.05+sin(w*2.3+1.)*.02)*k;transformed.z+=cos(w*.8)*.035*k;}',null,' ')(o.material)}
  if(name==='snow')o.material.color.multiply(new T.Color(.8,.84,.92));if(o.material.name==='Deck')o.material.color.setRGB(.62,.6,.7);if(o.material.name==='Orrery')o.material.color.setRGB(.5,.55,.62);
  if(/glow_/.test(n))gl.push([o.material,o.material.color.clone(),gl.length*1.7]);
  if(/cloud_/.test(n))cl.push(o);if(/blink_/.test(n)){o.userData.p=bl.length*1.37;bl.push(o)}if(/spin_/.test(n))sp.push([o,/Orbits/.test(n)?-.26:.13])});g.add(s);then&&then(s);g.userData.stage=t=>{for(const o of bl){const k=(t+o.userData.p)%5;o.scale.y=k<.16?Math.max(.05,Math.abs(k/.08-1)):1}for(const[o,k]of sp)if(/Mill/.test(o.name))o.rotation.z=t*.9;else o.rotation.y=t*k;for(const o of cl)o.rotation.y=t*.0016;for(const[m,c,a]of gl)m.color.copy(c).multiplyScalar(1+.16*Math.sin(t*1.3+a))}}).catch(e=>console.warn('무대를 못 받음',e))}
ENV.castle=S=>{const g=new T.Group();S.fog=null;uRim.value.setRGB(1,.72,.42);g.add(new T.HemisphereLight(0xcfd2f2,0x9a7a66,1.7));sun(g,0xfff0d8,2.6,-4,8,7);sun(g,0xffa552,1.6,3,2.4,-8);
 putStage(g,'castle','#include <map_fragment>\n{float a=sin(vRv.x*26.+sin(vRv.y*31.-uT*.9)*1.6)*sin(vRv.y*150.-uT*2.6);diffuseColor.rgb+=vec3(.34,.24,.13)*smoothstep(.45,.95,a);}');
 g.userData.tick=t=>g.userData.stage?.(t);return g};
// ---------- 마법 숲(달밤. 앞 왼쪽은 따뜻한 등불, 뒤 오른쪽은 보랏빛) ----------
ENV.forest=S=>{const g=new T.Group();S.fog=null;uRim.value.setRGB(.4,.75,1);g.add(new T.HemisphereLight(0xb4d2ff,0x3c5a4c,1.7));sun(g,0xffe6c0,2.4,-4,6,7);sun(g,0xb58cff,1.6,4,3,-8);
 putStage(g,'forest','#include <map_fragment>\n{float x=vRv.x*46.,c=floor(x),r=fract(sin(c*12.98)*43758.5),e=1.-abs(fract(x)-.5)*2.,f=fract(vRv.y*(.9+r*.8)-uT*(.55+r*.4)+r*7.);diffuseColor.rgb+=vec3(.2,.34,.4)*smoothstep(.1,.9,e)*smoothstep(0.,.55,f)*smoothstep(1.,.7,f)*step(.3,r);}');
 // 반딧불: 둘레를 떠다니며 켜졌다 꺼진다
 const N=70,P=new Float32Array(N*3),A=new Float32Array(N);for(let i=0;i<N;i++){const a=Math.random()*6.283,d=5+Math.random()*13;P[i*3]=Math.sin(a)*d;P[i*3+1]=.3+Math.random()*3.6;P[i*3+2]=Math.cos(a)*d;A[i]=Math.random()*6.283}
 const q=new T.BufferGeometry();q.setAttribute('position',new T.BufferAttribute(P,3));q.setAttribute('a',new T.BufferAttribute(A,1));
 const f=new T.Points(q,new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{uT},vertexShader:'attribute float a;uniform float uT;varying float o;void main(){vec3 p=position+vec3(sin(uT*.35+a*3.)*.9,sin(uT*.6+a*5.)*.4,cos(uT*.3+a*2.)*.9);o=smoothstep(-.2,.9,sin(uT*1.5+a*7.));vec4 m=modelViewMatrix*vec4(p,1.);gl_PointSize=clamp(190./-m.z,5.,44.);gl_Position=projectionMatrix*m;}',fragmentShader:'varying float o;void main(){float d=length(gl_PointCoord-.5)*2.;float c=smoothstep(.22,.05,d),h=pow(max(0.,1.-d),2.6);gl_FragColor=vec4(mix(vec3(.75,1.,.35),vec3(1.,1.,.8),c)*(c+h*.55)*o,1.);}'}));f.frustumCulled=false;f.renderOrder=3;g.add(f);
 g.userData.tick=t=>g.userData.stage?.(t);return g};
// ---------- 우주 기지(위의 흰 등, 앞 왼쪽 하늘빛, 뒤 오른쪽 분홍 성운) ----------
ENV.space=S=>{const g=new T.Group();S.fog=null;uRim.value.setRGB(.35,.85,1);g.add(new T.HemisphereLight(0xd6dcff,0x6a6394,1.75));sun(g,0xf4f2ff,2.4,-3,8,6);sun(g,0xff8ad8,1.5,4,3,-8);
 putStage(g,'space','');g.userData.tick=t=>g.userData.stage?.(t);return g};
// ---------- 하늘 비행(m3d/sky.glb): 섬과 구름이 앞에서 다가와 지나가면 다시 먼 앞에 놓인다 ----------
ENV.sky=S=>{const g=new T.Group(),far=230,P=[],sea=[];S.fog=null;uRim.value.setRGB(1,.95,.8);g.add(new T.HemisphereLight(0xcfe6ff,0xe9ecff,1.95));sun(g,0xfff0d0,2.6,-4,7,6);sun(g,0xbfe0ff,1.2,4,3,-8);
 putStage(g,'sky','#include <map_fragment>\n{float x=vRv.x*30.,c=floor(x),r=fract(sin(c*12.98)*43758.5),e=1.-abs(fract(x)-.5)*2.,f=fract(vRv.y*(.9+r*.8)-uT*(.6+r*.4)+r*7.);diffuseColor.rgb+=vec3(.16,.22,.24)*smoothstep(.1,.9,e)*smoothstep(0.,.55,f)*smoothstep(1.,.6,f);}',s=>{S.fog=new T.Fog(0xbfdcff,70,far);
  const top=[];s.traverse(o=>{if(/^(isle_|puff_|sea)/.test(o.name)&&!/^(isle_|puff_|sea)/.test(o.parent?.name||''))top.push(o)});
  for(const o of top){s.attach(o);o.traverse(m=>{if(m.isMesh)m.material.fog=true});if(/^sea/.test(o.name)){const c=o.clone();c.position.z-=300;s.add(c);sea.push(o,c);o.userData.y=o.position.y;c.userData.y=o.position.y}else P.push({o,x:o.position.x,y:o.position.y,w:/Gate/.test(o.name)?1:0,p:/^puff/.test(o.name)})}});
 g.userData.fly=(q,dt)=>{const v=(q.calm?4:10)*dt,px=q.px*.16,py=q.py*.11;for(const o of sea){o.position.z+=v;if(o.position.z>300)o.position.z-=600;o.position.y=o.userData.y+py;o.position.x=0}
  for(const k of P){const o=k.o;o.position.z+=v*(k.p?1.25:1);if(o.position.z>14){o.position.z=Math.min(4-far,Math.min(...P.filter(c=>c.p===k.p&&c!==k).map(c=>c.o.position.z))-(k.w?40:k.p?30:25));if(k.p)o.scale.setScalar(rnd(1.3,2));k.x=px+(Math.random()<.5?-1:1)*(k.w?rnd(34,52):k.p?rnd(9,70):rnd(20,62));k.y=k.p?rnd(-9,17):rnd(-12,-3);if(!k.p)o.rotation.y=rnd(-.5,.5)}
   let x=k.x-px;if(x>95)k.x-=190;else if(x<-95)k.x+=190;o.position.x=k.x-px;o.position.y=k.y+py}};
 g.userData.tick=t=>g.userData.stage?.(t);return g};
ENV.cave=S=>{const g=new T.Group();S.fog=null;uRim.value.setRGB(.6,.5,1);g.add(new T.HemisphereLight(0xcdb6ff,0x4a3a78,1.75));sun(g,0xffe2b8,2.5,-4,6,7);sun(g,0x4fe3ff,1.9,4,3,-8);
 putStage(g,'cave','#include <map_fragment>\n{float w=sin(vRv.x*22.+sin(vRv.y*17.-uT*.8)*1.5)*sin(vRv.y*60.-uT*1.9);diffuseColor.rgb+=vec3(.05,.2,.24)*smoothstep(.45,.95,w);}');
 const fog=mist(0x8a6ad8,.34,.5);g.add(fog);g.userData.tick=t=>{g.userData.stage?.(t);fog.userData.tick(t)};return g};
ENV.snow=S=>{const g=new T.Group();S.fog=null;uRim.value.setRGB(.6,.85,1);g.add(new T.HemisphereLight(0xd4e6ff,0x9fb4d8,1.8));sun(g,0xfff0dc,2.5,-4,7,6);sun(g,0x86c8ff,1.5,4,3,-8);
 putStage(g,'snow','');const s=flakes(420);g.add(s);g.userData.tick=t=>{g.userData.stage?.(t);s.userData.tick(t)};return g};
ENV.home=S=>{const g=new T.Group();S.fog=null;uRim.value.setRGB(1,.95,.85);g.add(new T.HemisphereLight(0xffffff,0xcbbfb0,1.9));sun(g,0xfffaf0,2.4,-3,7,6);sun(g,0xffd9a0,1.2,4,3,-7);return g};
// 바닥에 깔려 천천히 흐르는 안개 고리
function mist(c,k,h){const g=new T.CylinderGeometry(16,13,h*2.4,48,1,true),m=new T.Mesh(g,new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{uT,uN:uNoise,c:{value:new T.Color(c)},k:{value:k}},vertexShader:'varying vec2 q;void main(){q=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'varying vec2 q;uniform float uT,k;uniform vec3 c;uniform sampler2D uN;void main(){float n=texture2D(uN,vec2(q.x*3.+uT*.006,q.y*.35-uT*.004)).r*.6+texture2D(uN,vec2(q.x*5.-uT*.009,q.y*.5)).g*.4;float a=smoothstep(.3,.72,n)*smoothstep(1.,.15,q.y)*smoothstep(0.,.12,q.y)*k;gl_FragColor=vec4(c,a);\n#include <colorspace_fragment>\n}'}));m.position.y=h*1.15;m.renderOrder=1;m.userData.tick=()=>{};return m}
// 둘레에 날리는 눈(점 한 덩이, 자리는 셰이더가 셈한다)
function flakes(n){const p=new Float32Array(n*3),s=new Float32Array(n);for(let i=0;i<n;i++){p.set([rnd(-9,9),rnd(0,8),rnd(-9,9)],i*3);s[i]=rnd(.02,.055)}const g=new T.BufferGeometry();g.setAttribute('position',new T.BufferAttribute(p,3));g.setAttribute('s',new T.BufferAttribute(s,1));const m=new T.Points(g,new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{uT,uH:{value:900}},vertexShader:'attribute float s;uniform float uT,uH;varying float a;void main(){vec3 p=position;float k=s*40.;p.y=mod(p.y-uT*(.7+k*.5),8.);p.x=mod(p.x+9.+uT*(1.1+k*.4)+sin(uT*1.3+p.z)*.3,18.)-9.;p.z=mod(p.z+9.+uT*.35,18.)-9.;vec4 m=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*m;gl_PointSize=min(uH*s/-m.z,26.);a=smoothstep(1.2,2.6,length(p.xz))*smoothstep(8.,7.,p.y);}',fragmentShader:'varying float a;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(1.,1.,1.,smoothstep(1.,.35,d)*.8*a);}'}));m.frustumCulled=false;m.renderOrder=2;m.userData.tick=()=>{};return m}
export function stage(cv){const R=new T.WebGLRenderer({canvas:cv,alpha:true,antialias:true,powerPreference:'high-performance'});R.toneMapping=T.NeutralToneMapping;R.toneMappingExposure=1.08;R.localClippingEnabled=true;const S=new T.Scene(),C=new T.PerspectiveCamera(60,1,.05,400);uNoise.value=bakeTex(R,512,F_NOISE);uCell.value=bakeTex(R,1024,F_CELL);around=bakeAround(R,'volcano');let env=null,name='';const rig=new T.Group();S.add(rig);
 const o={R,S,C,T,rig,load,Mon,make,dpr:Math.min(devicePixelRatio||1,2),size(w,h){R.setPixelRatio(o.dpr);R.setSize(w,h,false);C.aspect=w/h;C.updateProjectionMatrix()},
  env(n){if(n===name)return;if(env){env.traverse(x=>{x.geometry&&x.geometry.dispose();x.material&&x.material.dispose&&x.material.dispose()});env.removeFromParent();env.userData.gone=1}name=n;around=bakeAround(R,n);RIM.value.setRGB(...(RIMC[n]||RIMC.volcano));RIM16.value.setRGB(...(n==='cave'?[2.2,7.5,9.5]:[3.4,2.3,6.5]));BODY16.setRGB(...(n==='cave'?[2.3,2.5,3.6]:[1,1,1]));env=ENV[n]?ENV[n](S,R):null;R.setClearColor(0,n==='home'?0:1);if(env)S.add(env)},has:n=>!!ENV[n],fly(q,dt){env?.userData.fly?.(q,dt)},
  render(t){uT.value=t;env?.userData.tick?.(t);if(env)for(const l of env.children)if(l.userData.follow){if(!l.userData.p0)l.userData.p0=l.position.clone();l.position.copy(l.userData.p0).applyAxisAngle(new V(0,1,0),C.rotation.y)}R.render(S,C)}};return o}
// ---------- 싸움판: 게임 규칙은 index.html이, 자리와 그림은 여기서 ----------
const D2=PI/180,wrap=a=>((a+540)%360)-180,rnd=(a,b)=>a+Math.random()*(b-a);
// 예전 그림처럼 비스듬히 선 자세 [몸을 돌림, 머리를 듦] 라디안. 공격할 때는 정면
export const POSE={31:[.3,-.08],18:[.6,-.26],7:[.18,0],27:[.32,-.1],19:[.45,-.2],28:[.1,-.06],110:[-.6,-.2],11:[.22,-.06],8:[.2,-.1],22:[.16,-.06],106:[-.28,-.08],107:[-.24,-.08],21:[.12,-.04],30:[.12,-.06],1:[.14,-.04],20:[.3,-.1],23:[.14,-.05],16:[.2,-.05],9:[.6,-.05],25:[.18,-.05],24:[.14,-.05],29:[.08,-.05],10:[.14,-.04],26:[.14,-.05],108:[.2,-.07],3:[.14,-.04],4:[.14,-.04],109:[.16,-.06],12:[.14,-.04],15:[.14,-.05],6:[.14,-.05],32:[.14,-.03],111:[.14,-.03],33:[.14,-.03],2:[.14,-.03],17:[.14,-.03],112:[.14,-.03],5:[.14,-.03],13:[.14,-.03],14:[.14,-.03],103:[.14,-.03],101:[.14,-.03],102:[.14,-.03],105:[.14,-.03],104:[.14,-.03]};
// 얼굴이 낮은 몹은 덮칠 때 더 높이 뜬다(단추 뒤로 얼굴이 내려가지 않게)
const NEAR={18:2.45,27:2.15,31:2.25,7:2.5,11:2.4,8:2.3,22:2.2,21:2.1,1:2.4,20:2.35,23:2.2,16:2.6,9:2.35,25:2.3,24:2.35,10:2.35,26:2.4,3:2.35,4:2.4,12:2.35,15:2.4,6:2.4,32:2.3,33:2.35,2:2.5,17:2.6,5:2.5,13:2.5,14:2.5};
const LOW={32:1.5,33:1.65,26:.78,10:1.55,19:1.7,7:1.35,31:1.25,8:1.5,1:1.6,20:1.6,9:1.6,3:1.5,12:1.45,15:0.8,6:0.85,2:1.55};
// 때리는 자세가 낮아지는 몹은 먼저 떠올라야 때리는 순간 얼굴이 가운데 온다
const SOON=new Set([1,20,23,16,9,25,24,10,26,3,4,12,15,6,32,111,33,2,17,112,103,101,102,105,104]);
const WALKS=new Set([12]),FLY=new Set([27,22,21,23,16,25,24,26,15,6]),COL={불:['#ff7a1e','#ffcf4a','#4a3a3f'],돌:['#8d9094','#5f646b','#b8b4ac'],흙:['#7a4a33','#a8734f','#4a2c1e'],잎:['#74c234','#a7e05a','#4c7f1c'],물:['#5ec3ff','#c9efff','#2a8fd4'],얼음:['#bfeaff','#ffffff','#6fc3f0'],털:['#8a5be0','#c9a6ff','#4b2a8a'],솜:['#ffffff','#e8dcc8','#c9b8a0'],빛:['#fff3a0','#ffd23f','#ffffff'],천:['#e06a6a','#ffe0c0','#7a4ab8'],종이:['#ffffff','#f3e6c4','#8fd0ff'],깃:['#d8a05a','#fff0d0','#7a4a28'],젤리:['#ff7fb0','#ffc0d8','#e23a7a'],연기:['#5a4a7a','#8a78b0','#2a2040'],눈:['#ffffff','#cfe8ff','#9fc8f0']};
export function battle(cv){const st=stage(cv),{S,C,R,rig}=st;let W=1,H=1,f=1,vf=60,hf=60,on=false,L=new Map(),dead=[],shots=new Map(),hoops=new Map(),fly=[],shake=0,tN=0,dir=new V(),v=new V(),v2=new V();
 S.add(C);
 // 조각과 불똥 한 덩이로
 const CN=220,cg=new T.InstancedMesh(new T.IcosahedronGeometry(1,0),new T.MeshStandardMaterial({roughness:.6,flatShading:true}),CN),cs=[];cg.frustumCulled=false;cg.instanceMatrix.setUsage(T.DynamicDrawUsage);for(let i=0;i<CN;i++)cg.setColorAt(i,new T.Color(1,1,1));S.add(cg);let ci=0;const M4=new T.Matrix4(),Q=new T.Quaternion(),EU=new T.Euler(),SC=new V(),HID=new T.Matrix4().makeScale(0,0,0);for(let i=0;i<CN;i++)cg.setMatrixAt(i,HID);
 const ADD={blending:T.CustomBlending,blendEquation:T.AddEquation,blendSrc:T.SrcAlphaFactor,blendDst:T.OneFactor,blendSrcAlpha:T.ZeroFactor,blendDstAlpha:T.OneFactor};
 const GN=160,gp=new Float32Array(GN*3),gc=new Float32Array(GN*3),gs=new Float32Array(GN),gl=[],gG=new T.BufferGeometry();gG.setAttribute('position',new T.BufferAttribute(gp,3));gG.setAttribute('color',new T.BufferAttribute(gc,3));gG.setAttribute('s',new T.BufferAttribute(gs,1));let gi=0;const gMt=new T.ShaderMaterial({transparent:true,depthWrite:false,...ADD,uniforms:{uH:{value:800}},vertexShader:'attribute vec3 color;attribute float s;varying vec3 c;uniform float uH;void main(){c=color;vec4 m=modelViewMatrix*vec4(position,1.);gl_Position=projectionMatrix*m;gl_PointSize=min(uH*s/-m.z,420.);}',fragmentShader:'varying vec3 c;void main(){float d=length(gl_PointCoord-.5)*2.;float a=pow(max(0.,1.-d),2.2);gl_FragColor=vec4(c*a+vec3(a*a*.5)*c,1.);\n#include <colorspace_fragment>\n}'}),GP=new T.Points(gG,gMt);GP.frustumCulled=false;GP.renderOrder=6;S.add(GP);
 const chunk=(p,vel,col,s,life)=>{const i=ci=(ci+1)%CN;cs[i]={p:p.clone(),v:vel,s,l:life,L:life,r:rnd(0,6),w:rnd(-9,9)};cg.setColorAt(i,new T.Color(col));cg.instanceColor.needsUpdate=true};
 const spark=(p,vel,col,s,life,g=0)=>{const i=gi=(gi+1)%GN,c=new T.Color(col);gl[i]={p:p.clone(),v:vel,s,l:life,L:life,g,c}};
 // 고리 모양 충격파
 const rings=[],rgG=new T.RingGeometry(.88,1,48),ringAt=(p,col,s,flat)=>{const m=new T.Mesh(rgG,new T.MeshBasicMaterial({color:col,transparent:true,depthWrite:false,...ADD,side:T.DoubleSide}));m.position.copy(p);if(flat)m.rotation.x=-PI/2;else m.quaternion.copy(C.quaternion);m.renderOrder=5;S.add(m);rings.push({m,t:0,s})};
 const mpp=d=>d/f,proj=(p,o)=>{v.copy(p).applyMatrix4(C.matrixWorldInverse);o.d=-v.z;const z=Math.max(.05,-v.z);o.x=W/2+v.x/z*f;o.y=H/2-v.y/z*f;return o},un=(x,y,d)=>{v2.set((x-W/2)/f*d,-(y-H/2)/f*d,-d);return v2.clone().applyMatrix4(C.matrixWorld)};
 const SZ=e=>(e.boss?2.55:e.m.id===28?1.35:1.32)*(e.mini?.6:1)*(e.m.act==='sniper'?.9:1);
 function mon(e){let m=L.get(e);if(m)return m;m={e,o:null,D:9,x:0,p:new V(),face:0,vx:0,fl:0,dn:e.m.act==='burrow'?1:0};L.set(e,m);load(e.m.id).then(d=>{if(!L.has(e))return;m.o=make(d,e.m.id);rig.add(m.o.root,m.o.sh)}).catch(()=>{m.no=1;e.el.classList.remove('m3')});return m}
 function burst(p,cols,n,pw,s=.07){for(let i=0;i<n;i++)chunk(p,new V(rnd(-1,1)*pw,rnd(.4,1.5)*pw,rnd(-1,1)*pw),cols[i%cols.length],s*rnd(.5,1.4),rnd(.5,1.05))}
 const HITC={fire:['#ff8a1e','#ffd24a'],ice:['#bff0ff','#6fd0ff'],water:['#6fd0ff','#d8f4ff']};
 const warm=new Map();
 const api={st,calm:globalThis.matchMedia?.('(prefers-reduced-motion: reduce)').matches??false,get hf(){return hf},has:n=>st.has(n),ready:id=>load(id),stage:loadStage,
  size(){W=innerWidth;H=innerHeight;st.size(W,H);const p=W/H;vf=p<.7?74:p<1?66:p>1.9?46:58;C.fov=vf;C.updateProjectionMatrix();f=H/2/Math.tan(vf/2*D2);hf=2*Math.atan(W/2/f)/D2;gMt.uniforms.uH.value=R.domElement.height*1.1},
  // 이 전장 몬스터를 시작 화면 뒤에서 한 번 그려 둔다(처음 나올 때 끊기지 않게). 재질이 살아 있도록 숨겨서 데리고 있는다
  start(field,ids=[]){on=true;if(api.f!==field){for(const o of warm.values())o.dispose();warm.clear();api.f=field}st.env(field);api.size();cv.style.display='block';for(const[i,o]of warm)if(!ids.includes(i)){o.dispose();warm.delete(i)}
   Promise.all(ids.filter(i=>!warm.has(i)).map(async i=>{const d=await load(i);if(on&&!warm.has(i)){const o=make(d,i);o.root.position.set(0,0,-6);warm.set(i,o);rig.add(o.root)}})).then(()=>{if(!on)return;const tw=tossWarm();S.add(tw);for(const o of warm.values())o.root.visible=true;st.render(tN);tw.removeFromParent();for(const o of warm.values())o.root.visible=false}).catch(e=>console.warn("warm",e))},stop(){on=false;cv.style.display='none';for(const [e] of L)api.drop(e);for(const d of dead)d.o.dispose();dead=[];for(const s of shots.values())s.g.removeFromParent();shots.clear();for(const o of hoops.values())o.g.removeFromParent();hoops.clear();fly.forEach(q=>q.g.removeFromParent());fly=[]},get on(){return on},
  drop(e){const m=L.get(e);if(m&&m.o)m.o.dispose();L.delete(e)},
  cam(h,b,dt,t){shake=api.calm?0:shake*Math.pow(.002,dt);C.rotation.order='YXZ';C.position.set(Math.sin(t*37)*shake*.05,1.58+Math.sin(t*1.3)*(api.calm?0:.012)+Math.sin(t*43)*shake*.05,0);C.rotation.set(((b-90)*.9-(H>W?6.5:4.5)+Math.sin(t*41)*shake*.6)*D2,-h*D2,Math.sin(t*31)*shake*.012);if(api.sky){const q=api.sky;C.position.x*=.5;C.rotation.set((-1.5-q.sy*4)*D2+Math.sin(t*41)*shake*.01,-q.sx*5*D2,-q.sx*10*D2*(api.calm?.35:1));st.fly?.(q,dt)}else if(api.f==='home')C.rotation.x=(b-90)*D2;C.updateMatrixWorld(true)},
  shake(s){shake=Math.min(1.2,shake+s)},
  // 하늘 비행과 우리 집: 게임이 화면 자리와 크기를 정하고, 여기서는 그 크기로 보이는 거리에 세운다
  at(e,x,y,z){if(api.sky){const q=Math.min(H*.54,W*.72);z=Math.min(z,q);y=mix(y,clamp(y,z*.5+H*.27,H-z*.45),ease(.3,.8,z/q));x=mix(x,clamp(x,z*.42,W-z*.42),ease(.3,.8,z/q))}if(api.f==='home'&&e.boss&&GLB[e.m.id]){z=Math.min(z,e.lunge?Math.min(H*.86,W*1.5):Math.min(H*.64,W*1.1));y=Math.max(y,z*.67+H*(W>H?.13:.15))}let D;const m=mon(e),s=SZ(e),h=(m.o?m.o.H:1)*s,px=m.p.x,pz=m.p.z;D=clamp(Math.max(h,(m.o?m.o.W:1)*s*.82)*(api.sky?.92:1.04)*f/Math.max(8,z),.9,60)/(api.sky&&!e.boss?1+.62*Math.pow(clamp((66-e.anc.z)/36,0,1),2.2):1);if(api.f==='home'&&e.boss&&e.lunge&&GLB[e.m.id])D=Math.max(D,h*(W>H?1.6:1.75));if(api.f==='home'&&!e.boss&&e.lunge&&GLB[e.m.id]){D=Math.max(D,NEAR[e.m.id]||2.95);y=mix(y,Math.max(y,H*.57),ease(.4,.75,tN-e.lunge/1e3)*(1-ease(1.05,1.4,tN-e.lunge/1e3)))}if(api.f==='home'&&e.m.act==='burrow')y=Math.min(y,H*(W>H?.86:.72)-h*.5*f/D);m.p.copy(un(x,y,D));m.p.y-=h*.52;m.s=s;m.D=D;const r=C.rotation.y;m.vx+=(clamp((m.p.x-px)*Math.cos(r)-(m.p.z-pz)*Math.sin(r),-.05,.05)-m.vx)*.2;m.mv=api.f==='sky'?.012:Math.hypot(m.p.x-px,m.p.z-pz);
   if(e.m.act==='burrow'){const dw=e.el.classList.contains('down')?1:0;m.dn+=(dw-m.dn)*.2;m.gy=m.p.y;m.p.y-=m.dn*h*1.05}return m},
  // 하늘의 금빛 고리: 게임이 정한 화면 자리와 지름
  hoop(d,x,y,z){let o=hoops.get(d);if(!o){const g=new T.Group(),a=new T.Mesh(mk('hp',()=>new T.TorusGeometry(1,.085,14,64)),mk('hpM',()=>new T.MeshStandardMaterial({color:0xffc52e,roughness:.28,metalness:.35,emissive:0xff9a00,emissiveIntensity:.38}))),b=new T.Mesh(mk('hq',()=>new T.TorusGeometry(.88,.025,8,64)),mk('hqM',()=>new T.MeshBasicMaterial({color:0xfff6c8})));g.add(a,b);const st=mk('hs',()=>new T.OctahedronGeometry(.13,0));for(let i=0;i<8;i++){const c=new T.Mesh(st,mk('hsM',()=>new T.MeshStandardMaterial({color:0x7fe9ff,roughness:.15,emissive:0x19b6e8,emissiveIntensity:.5})));c.position.set(Math.cos(i*PI/4),Math.sin(i*PI/4),.05);g.add(c)}S.add(g);hoops.set(d,o={g,a:rnd(0,6)})}o.seen=1;const k=2.2*f/Math.max(6,z*.93);o.g.position.copy(un(x,y,k));o.g.quaternion.copy(C.quaternion);o.g.rotateZ(tN*.5+o.a);o.g.scale.setScalar(1.1)},
  // 몬스터가 설 자리: 게임이 정한 방향과 다가온 정도를 실제 거리로
  place(e,h){const m=mon(e),a=e.anc,s=SZ(e)*(e.appr<1?Math.max(.05,e.appr):1),adv=e.adv??1,lg=Math.max(1,e.appr),b3=e.boss;let D=(b3?6.9+(C.aspect>1?{111:1.5,112:.7}[e.m.id]||0:0):4.5)/adv;const bn=(C.aspect>1?4.7:3.5)+(e.m.id===111?1.3:e.m.id===112&&C.aspect>1?1.5:0);D=mix(D,b3?bn:1.9,clamp((lg-1)/(b3?1:1.7),0,1));D=clamp(D,b3?bn:1.75,13);
   // 디자인팀 제안: 블렌더 모형은 땅에서 웅크렸다가(0~.62초) 한 번에 뛰어(.62~.9초) 덮치고 내려앉는다. 물기 동작이 앞으로 나오므로 2.45m에서 멈춘다
   const gl=!!GLB[e.m.id]&&!b3&&e.lunge,lc=gl?tN-e.lunge/1e3:0,lp=gl?ease(.62,.9,lc)*(1-ease(1.0,1.4,lc)):0;if(gl)D=mix(3.5,NEAR[e.m.id]||2.95,lp);m.D+=(D-m.D)*(gl?(lc<.6?.09:.45):.25);D=m.D;
   const k=mpp(D),fl=(FLY.has(e.m.id)||e.m.fly)&&!WALKS.has(e.m.id),kx=(e.kx||0)*k*1.25,ky=Math.max(0,-(e.ky||0))*k*1.5,back=Math.min(2.6,Math.hypot(e.kx||0,e.ky||0)*k*1.3),r=D+back,az=a.az*D2,ox=clamp(e.ox*k*.8,-r*.75,r*.75)+kx,sx=Math.sin(az),cx=-Math.cos(az),hh=(m.o?m.o.H:1)*s;
   let y=fl?Math.max(.35,1.62+Math.sin(tN*1.7+e.phase)*.16-hh*.5+D*Math.tan(clamp(a.el||0,-10,16)*.4*D2)-e.oy*k*.7):(e.m.act==='bounce'&&e.m.id!==33?Math.max(0,-e.oy*k):0);if(e.hop&&!fl&&!b3&&e.adv!=null&&!GLB[e.m.id])y+=Math.abs(Math.sin(e.hop))*.1*(m.mv>.006&&!(e.frozen>tN*1e3)?1:0);y+=ky;if(gl&&fl)y=mix(y,LOW[e.m.id]||.42,SOON.has(e.m.id)?ease(.42,.74,lc)*(1-ease(1.05,1.4,lc)):lp);if(!fl&&!b3&&e.m.act!=='burrow')y+=(GLB[e.m.id]?(SOON.has(e.m.id)?ease(.46,.74,lc):ease(.64,.84,lc))*(1-ease(1.05,1.3,lc)):ease(1,2,lg))*Math.max(0,(LOW[e.m.id]||1.12)-hh*.62);
   const dw=e.el.classList.contains('down')?1:0;m.dn+=(dw-m.dn)*.2;if(e.m.act==='burrow')y=-m.dn*hh*1.05+(gl?lp*.5:0);
   const px=m.p.x,pz=m.p.z;m.p.set(sx*r-cx*ox,y,cx*r+sx*ox);m.s=s;m.vx+=(((m.p.x-px)*-cx+(m.p.z-pz)*sx)-m.vx)*.2;m.mv=Math.hypot(m.p.x-px,m.p.z-pz);
   const c=proj(v.set(m.p.x,y+hh*.52,m.p.z).clone(),{}),d=wrap(Math.atan2(m.p.x,-m.p.z)/D2-h);if(Math.abs(d)>80){c.x=d<0?-400:W+400;c.y=H/2;c.d=D}
   m.sz=Math.max(hh,(m.o?m.o.W:1)*s*.82)*f/Math.max(.6,c.d)*1.04;return{x:c.x,y:c.y,size:m.sz}},
  // 맞은 자리: 조각, 불꽃, 고리
  hit(e,k,x,y,lv,dirX,fl){const m=L.get(e);if(!m)return;if(fl)m.fl=.62;m.hx=dirX||1;const p=un(x,y,Math.max(1,Math.hypot(m.p.x,m.p.z)-m.s*.35)),c=HITC[k]||api.wc(k);ringAt(p,c[1],.26+.14*lv);for(let i=0;i<5+lv*3;i++)spark(p,new V(rnd(-2,2),rnd(-.6,2.6),rnd(-2,2)).multiplyScalar(.6+.25*lv),c[i%2],rnd(.05,.12)*(1+lv*.2),rnd(.2,.45),3);spark(p,new V(),c[1],.42+lv*.14,.13);if(lv>1)shake=Math.min(1,shake+.12*lv)},
  chips(e,mat,big){const m=L.get(e);if(!m)return;const p=m.p.clone();p.y+=m.s*.5;m.mat=mat;burst(p,COL[mat]||COL.돌,big?(e.boss?42:16):5,big?2.6:1.7,(e.boss?.12:.065)*(big?1.15:.8))},wc:()=>['#ffd24a','#fff'],
  // 쓰러짐: 넘어짐, 터짐, 흩날림, 흡수
  die(e,fin,d){const m=L.get(e);if(!m||!m.o)return;L.delete(e);m.o.root.visible=true;dead.push({gy:api.f==='home'?m.gy??m.p.y:api.f==='sky'?m.p.y:0,o:m.o,m,e,mat:m.mat,fin:GLB[e.m.id]&&!(fin==='터짐'&&(e.m.id===1||e.m.id===31))?'착지':fin,d,t:0,T:e.boss?1.5:.95,p:m.p.clone(),s:m.s,b:0})},
  // 내가 쏜 것
  fly(k,sx,sy,tx,ty,Tm,arc,cols,done,now){let d=9;for(const m of L.values()){if(!m.p)continue;const q=Math.hypot(m.e.sx-tx,m.e.sy-ty);if(q<m.e.size*.55)d=Math.min(d,Math.hypot(m.p.x,m.p.z)-m.s*.3)}const from=un(sx,sy,3),to=un(tx,ty,Math.max(1.2,d)),g=new T.Group();let o;
   const glos=c=>new T.MeshStandardMaterial({color:c,roughness:.12,metalness:.05,emissive:c,emissiveIntensity:.35});
   if(k==='fire'){o=new T.Mesh(new T.IcosahedronGeometry(.1,2),new T.MeshBasicMaterial({color:'#ffd860'}));const q=flame(.3);q.position.y=-.07;g.add(o,q)}
   else if(k==='ice'){o=new T.Mesh(new T.OctahedronGeometry(.13,0),glos('#8fe0ff'));o.scale.set(.75,.75,1.9);g.add(o);for(const a of[0,2.1,4.2]){const c=new T.Mesh(new T.OctahedronGeometry(.055),glos('#d8f6ff'));c.position.set(Math.cos(a)*.12,Math.sin(a)*.12,.12);c.scale.z=1.8;g.add(c)}}
   else if(k==='water'){for(let i=0;i<4;i++){o=new T.Mesh(gEye,glos(i?'#5ec3ff':'#c9efff'));o.scale.setScalar(.1-.017*i);o.position.set(rnd(-.03,.03),rnd(-.03,.03),i*.13);g.add(o)}}
   else{o=new T.Mesh(new T.IcosahedronGeometry(.12,1),glos(cols[0]));g.add(o)}
   g.position.copy(from);g.lookAt(to);g.rotateY(PI);S.add(g);fly.push({g,k,from,to,t0:now,T:Math.max(40,Tm),arc:arc/f*Math.max(2,d)*.8,cols,done,tr:0})},
  // 몬스터가 쏜 것: 화면 자리(sx,sy,지름 px)를 받아 날아오는 거리로 바꿈
  shot(s,x,y,sz,q,col,hard){let o=shots.get(s);if(!o){const g=new T.Group(),fire=!TOSS[col]&&/ff5|ff6|ff7|ff8|ff9|e2|d8/i.test(col.slice(1,4));o={g,a:rnd(0,6)};const core=new T.Mesh(rockBall(),hard?(api.f==='snow'?iceM():hardM()):grey(col)?stoneM():col==='#7ed957'?leafM():new T.MeshStandardMaterial({color:col,roughness:.35,emissive:col,emissiveIntensity:.75}));g.add(core);o.core=core;if(!hard&&col==='#7ed957'){core.scale.setScalar(.62);core.add(leaves())}else if(!hard&&TOSS[col]){g.remove(core);const q=TOSS[col]();o.core=q.userData.face?new T.Object3D():q;o.face=q.userData.face;o.spin=q.userData.spin;g.add(q)}if(hard&&api.f!=='snow'||fire){const q=flame(2.1);q.position.y=-.5;q.renderOrder=2;g.add(q)}S.add(g);shots.set(s,o)}o.seen=1;const d=mix(7,.9,Math.pow(q,1.15)),r=sz*.33*d/f;o.g.position.copy(un(x,y,d));if(o.face)o.g.lookAt(C.position);if(o.spin)o.spin.rotation.z=o.spin.userData.rock?.15+.55*Math.sin(o.a+q*10):-o.a-q*11;o.g.scale.setScalar(r);o.core.rotation.set(o.a+q*7,o.a+q*5,0);if(Math.random()<.5)spark(o.g.position,new V(rnd(-.3,.3),rnd(0,.7),rnd(-.3,.3)),col,.13*(1-q*.5),.35)},
  tick(now,t,dt,info){tN=t;uT.value=t;const h=info.h;
   const amp=api.calm?.32:1;
   for(const m of L.values()){
    const e=m.e,o=m.o;if(e.dying||!info.live(e)){api.drop(e);continue}if(!o)continue;
    const s=m.s,P=e.pose,fz=e.frozen>now,a=o.frame;
    o.root.position.copy(m.p);o.root.scale.setScalar(s);
    if(!fz||!a.ready){
     const side=dt>0?m.vx/(60*dt):0;
     const ps=POSE[e.m.id]||[0,0],fr=e.wind||e.lunge||e.face==='atk'?0:1;const want=Math.atan2(-m.p.x,-m.p.z)+ps[0]*fr*(GLB[e.m.id]?1-.65*ease(.3,.7,a.spd||0):1)+clamp(-side*9,-.6,.6)*(e.wind||e.lunge?0:amp);
     const delta=Math.atan2(Math.sin(want-m.face),Math.cos(want-m.face));
     m.face+=a.ready?clamp(delta*(1-Math.exp(-34*dt)),-7*dt,7*dt):delta;
     o.root.rotation.y=m.face;a.ready=true;
     const k=amp*o.style.soft;
     if(P){
      o.pose.scale.set(1+(P[3]-1)*k,1+(P[4]-1)*k,1+(P[3]-1)*k);
      o.pose.rotation.set(-Math.abs(P[2])*.012*amp,0,-P[2]*D2*amp);
      o.pose.position.set(P[0]*.009*amp,Math.max(0,-P[1]*.009)*amp,0)
     }else{o.pose.scale.setScalar(1);o.pose.rotation.set(0,0,0);o.pose.position.set(0,0,0)}
    }
    m.fl=Math.max(0,m.fl-dt*9);o.root.visible=!(e.inv>now)||Math.random()<.12;
    a.t=t;a.dt=dt;a.calm=api.calm;a.fly=(e.m.fly||FLY.has(e.m.id))&&!WALKS.has(e.m.id);
    a.wind=!!e.wind;a.charge=e.lunge?(now-e.lunge)*.001:null;
    a.atk=!e.wind&&(e.face==='atk'||!!e.lunge);a.hurt=e.face==='hurt';
    a.hit=!!m.hx;a.dir=m.hx||e.hitDir||1;m.hx=0;
    a.walk=dt>0?ease(.06,.46,m.mv/dt):a.walk||0;a.spd=dt>0?mix(a.spd||0,m.mv/dt/(m.s||1),.15):a.spd||0;a.up=e.boss?e.face==='sk1'||!!(e.slam&&e.wind):e.up;a.hello=e.boss;
    a.dn=m.dn;a.gy=api.f==='home'?m.gy??m.p.y:null;a.sink=e.m.act==='burrow'?((api.f==='home'?m.gy??m.p.y:0)-m.p.y)/(m.s||1):0;a.frozen=fz;a.slow=e.slow>now;a.flash=m.fl*m.fl;
    a.rage=e.raged||(e.boss&&e.hp<e.max*.5);a.sleep=e.sleep||e.stun>now;
    {const g=POSE[e.m.id]||[0,0],q=e.wind||e.lunge||e.face==='atk'?0:1;a.look=mix(a.look||0,-g[0]*q*.62,1-Math.exp(-9*dt));a.up3=g[1]}
    o.update(a);
    const air=m.p.y,ss=s*o.W*1.18/(1+air*.35);o.sh.position.set(m.p.x,.02,m.p.z);o.sh.scale.set(ss,1,ss*.8);o.sh.rotation.y=m.face;o.sh.material.opacity=(1/(1+air*.9))*(o.root.visible?1:.2)*(m.dn>.5?0:1);if(api.f==='sky')o.sh.material.opacity=0;else if(api.f==='home'){const fl=a.fly;o.sh.position.y=(m.gy??m.p.y)-(fl?.5*s:0);o.sh.scale.set(s*o.W*1.1,1,s*o.W*.8);o.sh.material.opacity=(fl?.15:.75)*(o.root.visible?1:.2)*(m.dn>.5?0:1)}
    if(e.burn>now&&Math.random()<dt*22)spark(v.set(m.p.x+rnd(-.3,.3)*s,m.p.y+rnd(.1,.9)*s,m.p.z+.2).clone(),new V(rnd(-.2,.2),1.2,0),Math.random()<.5?'#ff7a1e':'#ffc83a',.2,.5)}
   for(let i=dead.length-1;i>=0;i--){
    const q=dead[i];q.t+=dt/q.T;
    const o=q.o,u=clamp(q.t,0,1),s=q.s,p=o.style,d=q.d||1;
    let sc=1,sy=1,y=q.p.y,rx=0,rz=0,bk=0,spin=0;
    const fa=Math.atan2(-q.p.x,-q.p.z),pop=pulse(u,.085,.25);
    if(q.fin==='착지'){
     const land=p.kind==='ram'?.64:.55,air=clamp((u-.07)/(land-.07),0,1);
     const fall=ease(.12,land,u),bounce=pulse(u-land,.078,.19);
     const slam=pulse(u-land+.026,.055,.14);
     rx=-p.fall*(fall-.085*bounce);rz=-d*p.roll*(fall-.11*bounce);
     if(p.kind==='flap')spin=d*1.1*Math.sin(PI*air);
     if(p.kind==='ram')rx+=.32*pulse(u,.22,.54);
     y=(q.p.y-q.gy)*(1-air*air)+q.gy+s*p.lift*amp*(4*air*(1-air)+.21*bounce);
     sy=1-p.soft*amp*(.14*slam+.09*pop);bk=amp*ease(0,land,u)*.9;
     if(api.f==='sky'){if(q.e.boss){y=q.p.y+s*(.35*Math.sin(Math.min(1,u/.3)*PI)-6*Math.pow(Math.max(0,u-.25),2));spin+=d*ease(.35,1,u)*2.6;rz=-d*ease(.1,.8,u)*.8;rx=0;sc=1}else{y-=s*(2.2*u+9*u*u*u);spin+=d*u*3.2;rz-=d*u*.9}q.b=1}if(u>=land&&!q.b){q.b=1;(o.b.body||o.root).getWorldPosition(v);burst(v.setY(q.gy+.1).clone(),['#6b5a5e','#a08c86','#3a2c32'],10,1.6,.06*s);shake=Math.min(1,shake+(q.e.boss?.9:.15))}
     sc=1-ease(.86,1,u)
    }
    else if(q.fin==='터짐'){const a=u<.42?u/.42:1;sc=a<1?1+.34*Math.sin(a*PI*2.5)*a+a*.22:0;sy=a<1?1-.22*Math.sin(a*PI*2.5):1;if(a>=1&&!q.b){q.b=1;v.set(q.p.x,q.p.y+s*.5,q.p.z);burst(v.clone(),COL[q.mat]||COL.불,20,3.1,.085*s);ringAt(v.clone(),'#fff0c0',1.1*s);for(let i=0;i<14;i++)spark(v.clone(),new V(rnd(-3,3),rnd(-1,4),rnd(-3,3)),(COL[q.mat]||COL.불)[i%2],.2,.5,4)}}
    else if(q.fin==='흩날림'){y=q.p.y+u*u*1.6;rz=q.d*u*3.4;sc=1-ease(.25,1,u);if(Math.random()<.6)spark(v.set(q.p.x+rnd(-.4,.4)*s,y+rnd(0,1)*s,q.p.z).clone(),new V(rnd(-1,1),rnd(.5,2),0),(COL[q.mat]||COL.빛)[0],.12,.6)}
    else{
     const dig=q.e.m.act==='burrow',a=ease(dig?.22:.12,.8,u);
     sc=1-a;sy=1+a*(dig?.42:1.4);spin=dig?d*.32*pop:a*a*11;
     if(dig)y+=s*(p.lift*pop*amp-a*1.2)
    }
    const dd=Math.hypot(q.p.x,q.p.z)||1,kk=1+bk/dd;
    o.root.position.set(q.p.x*kk,y,q.p.z*kk);o.root.rotation.y=fa+spin*amp;
    rx=(rx-.2*pop)*amp;rz=(rz-d*.21*pop)*amp;
    o.pose.rotation.set(rx,0,rz);
    o.pose.position.set(d*amp*(.09*pop+.13*ease(0,.5,u)),Math.abs(Math.sin(rx))*.22+Math.abs(Math.sin(rz))*.3+Math.max(0,-Math.cos(rx))*o.H*.9-(p.down||0)*ease(.25,.5,u),0);
    o.root.scale.setScalar(Math.max(.001,s*sc));o.pose.scale.set(1,sy,1);
    const a=o.frame;a.t=t;a.dt=dt;a.dead=true;a.dn=0;a.gy=api.f==='home'?q.gy:null;a.sink=q.e.m.act==='burrow'?(q.gy-o.root.position.y-o.pose.position.y*s)/(s||1):0;a.death=u;a.look=a.up3=0;a.hurt=true;a.dir=d;
    a.hit=!q.started;q.started=true;a.frozen=a.sleep=a.wind=a.atk=a.fly=a.slow=a.rage=false;
    a.charge=null;a.walk=0;a.flash=u<.07?.4:0;a.calm=api.calm;o.update(a);
    (o.b.body||o.root).getWorldPosition(v);o.sh.position.set(v.x,q.gy+.02,v.z);o.sh.scale.setScalar(s*o.W*1.15*Math.max(.001,sc));o.sh.material.opacity=api.f==='sky'?0:.9*(1-ease(.8,1,u));
    if(u>=1-1e-9){o.dispose();dead[i]=dead[dead.length-1];dead.pop()}
   }
   for(const [s,o] of shots){if(!o.seen){o.g.removeFromParent();shots.delete(s)}o.seen=0}
   for(const[d,o]of hoops){if(!o.seen){o.g.removeFromParent();hoops.delete(d)}o.seen=0}
   for(const q of fly.slice()){const u=clamp((now-q.t0)/q.T,0,1);q.g.position.lerpVectors(q.from,q.to,u);q.g.position.y+=Math.sin(u*PI)*q.arc;q.g.rotateZ(dt*(q.k==='water'?0:9));for(let i=0;i<2;i++)spark(q.g.position,new V(rnd(-.4,.4),rnd(-.2,.5),rnd(-.4,.4)),q.cols[i%2],q.k==='water'?.09:.17,.26,q.k==='water'?5:0);if(u>=1){q.g.removeFromParent();fly=fly.filter(z=>z!==q);q.done&&q.done()}}
   for(let i=0;i<CN;i++){const c=cs[i];if(!c)continue;c.l-=dt;if(c.l<=0){cg.setMatrixAt(i,HID);cs[i]=null;continue}c.v.y-=8.5*dt;c.p.addScaledVector(c.v,dt);if(!api.sky&&c.p.y<c.s*.6&&api.f!=='home'){c.p.y=c.s*.6;c.v.y*=-.42;c.v.x*=.7;c.v.z*=.7;c.w*=.7}c.r+=c.w*dt;const k=c.s*Math.min(1,c.l/c.L*3);M4.compose(c.p,Q.setFromEuler(EU.set(c.r,c.r*.7,0)),SC.set(k,k*.8,k));cg.setMatrixAt(i,M4)}cg.instanceMatrix.needsUpdate=true;
   for(let i=0;i<GN;i++){const c=gl[i];if(!c){gs[i]=0;continue}c.l-=dt;if(c.l<=0){gl[i]=null;gs[i]=0;continue}c.v.y-=c.g*dt;c.p.addScaledVector(c.v,dt);const k=c.l/c.L;c.p.toArray(gp,i*3);gc[i*3]=c.c.r*k;gc[i*3+1]=c.c.g*k;gc[i*3+2]=c.c.b*k;gs[i]=c.s*(.6+.4*k)}for(const n of['position','color','s'])gG.attributes[n].needsUpdate=true;
   for(const r of rings.slice()){r.t+=dt*3.4;if(r.t>=1){r.m.removeFromParent();r.m.material.dispose();rings.splice(rings.indexOf(r),1);continue}r.m.scale.setScalar(r.s*(.25+1.1*Math.sqrt(r.t)));r.m.material.opacity=(1-r.t)*(1-r.t)*.75}
   st.render(t)}};
 // 던지는 것을 처음 던질 때 끊기지 않게 미리 한 번 그려 둔다
 function tossWarm(){const g=new T.Group(),c=new T.Mesh(rockBall(),leafM());c.add(leaves());g.add(c,new T.Mesh(rockBall(),stoneM()));if(api.f==='snow')g.add(new T.Mesh(rockBall(),iceM()));for(const k in TOSS)g.add(TOSS[k]());if(api.f==='sky'){api.hoop('w',0,0,300);g.add(hoops.get('w').g);hoops.delete('w')}g.traverse(o=>o.frustumCulled=false);g.scale.setScalar(.01);g.position.set(0,-3,-6);return g}
 let rb;function rockBall(){if(!rb){rb=new T.IcosahedronGeometry(1,5);const p=rb.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),k=1+.13*Math.sin(x*5+y*3)*Math.sin(z*4+x*2);p.setXYZ(i,x*k,y*k,z*k)}rb.computeVertexNormals();
 const m=new Map(),q=rb.attributes.normal,K=i=>p.getX(i).toFixed(3)+p.getY(i).toFixed(3)+p.getZ(i).toFixed(3);for(let i=0;i<p.count;i++){const k=K(i),v=m.get(k)||m.set(k,new T.Vector3()).get(k);v.x+=q.getX(i);v.y+=q.getY(i);v.z+=q.getZ(i)}for(let i=0;i<p.count;i++){const v=m.get(K(i)).normalize();q.setXYZ(i,v.x,v.y,v.z)}}return rb}
// 골렘이 던지는 돌: 스스로 빛나지 않는 거친 돌에 금과 얼룩
const grey=c=>c==='#8d6e63'; // index.html SHOTC.rock
// 천년 고목과 풀 몬스터가 던지는 잎덩이: 짙은 덩굴 공에 잎을 겹쳐 꽂는다
let lfm,lfg,lfc,lfT;function leafM(){return lfm||(lfm=new T.MeshStandardMaterial({color:0x2c4a18,roughness:.9}))}
function leaves(){if(!lfg){const s=new T.Shape();s.moveTo(0,0);s.bezierCurveTo(.34,.2,.36,.62,0,1);s.bezierCurveTo(-.36,.62,-.34,.2,0,0);lfg=new T.ShapeGeometry(s,5);const p=lfg.attributes.position,c=new Float32Array(p.count*3);for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i);p.setZ(i,Math.abs(x)*.5-y*y*.28);const k=.55+.55*y-(Math.abs(x)<.03?.18:0);c.set([k*.95,k,k*.7],i*3)}lfg.setAttribute('color',new T.BufferAttribute(c,3));lfg.computeVertexNormals();lfc=new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.6,emissive:0x3a7a14,emissiveIntensity:.55})}
 const n=64,im=new T.InstancedMesh(lfg,lfc,n),o=new T.Object3D(),d=new T.Vector3(),C=['#8fce3c','#5fa52c','#b7e05a','#3f8424'].map(c=>new T.Color(c));
 if(lfT){im.instanceMatrix=lfT.instanceMatrix;im.instanceColor=lfT.instanceColor;im.frustumCulled=false;return im} // 자리는 한 번만 셈하고 함께 쓴다
 for(let i=0;i<n;i++){const y=1-2*(i+.5)/n,r=Math.sqrt(1-y*y),a=i*2.39996;d.set(Math.cos(a)*r,y,Math.sin(a)*r);o.position.copy(d).multiplyScalar(.9);o.up.set(0,1,0);o.lookAt(d.x*3,d.y*3,d.z*3);o.rotateZ(i*1.7);o.rotateX(.5);o.scale.setScalar(.62+.22*((i*7)%5)/5);o.updateMatrix();im.setMatrixAt(i,o.matrix);im.setColorAt(i,C[i%4])}im.frustumCulled=false;lfT=im;return im}
// 던지는 것마다 제 모양(index.html SHOTC 색으로 고름): 종이비행기, 솜구름, 번개, 비눗방울
const TG={};function mk(k,f){return TG[k]||(TG[k]=f())}
const TOSS={
 // 물방울: 앞이 둥글고 뒤가 뾰족하다
 '#4fa8ec':()=>{const g=new T.Group(),q=mk('dr',()=>{const P=[];for(let i=0;i<=20;i++){const a=i/20*PI;P.push(new T.Vector2(Math.sin(a)*.78*Math.pow(Math.sin(a/2),.75),-Math.cos(a)*-1.05))}const G=new T.LatheGeometry(P.reverse(),28);G.computeVertexNormals();return G}),M=mk('drM',()=>new T.MeshStandardMaterial({color:0x3fa4f2,roughness:.1,emissive:0x0f6fd0,emissiveIntensity:.45}));for(const[x,y,k,r]of[[0,0,1,.25],[-.85,-.35,.42,.5],[.8,-.5,.34,.1]]){const m=new T.Mesh(q,M);m.position.set(x,y,0);m.scale.setScalar(k);m.rotation.z=r;g.add(m)}g.userData.face=1;return g},
 // 먼지 뭉치: 잿빛 솜에 삐친 털
 '#c9c4bc':()=>{const g=new T.Group(),q=mk('du',()=>{const G=new T.SphereGeometry(1,36,26),p=G.attributes.position,d=new T.Vector3();for(let i=0;i<p.count;i++){d.fromBufferAttribute(p,i);const k=.8+.1*Math.sin(d.x*6+d.y*4)*Math.sin(d.y*7-d.z*5)+.03*Math.sin(d.x*23+d.z*9)*Math.sin(d.y*21);p.setXYZ(i,d.x*k,d.y*k,d.z*k)}G.computeVertexNormals();return G}),M=mk('duM',()=>new T.MeshStandardMaterial({color:0x9c948c,roughness:1,emissive:0x4a4440,emissiveIntensity:.5}));for(const[x,y,z,k]of[[0,0,0,.95],[-.62,.3,0,.45],[.6,-.3,.1,.5],[.45,.5,-.1,.34]]){const m=new T.Mesh(q,M);m.position.set(x,y,z);m.scale.setScalar(k);m.rotation.set(x*3,y*4,z);g.add(m)}const h=new T.InstancedMesh(mk('dh',()=>{const G=new T.ConeGeometry(.028,.62,4,3),p=G.attributes.position;G.translate(0,.3,0);for(let i=0;i<p.count;i++)p.setX(i,p.getX(i)+p.getY(i)*p.getY(i)*.5);return G}),mk('dhM',()=>new T.MeshStandardMaterial({color:0xcfc6bc,roughness:1,emissive:0x6a625a,emissiveIntensity:.5})),90),o=new T.Object3D(),U=new T.Vector3(0,1,0),d=new T.Vector3();for(let i=0;i<90;i++){const y=1-2*(i+.5)/90,r=Math.sqrt(1-y*y),a=i*2.39996;d.set(Math.cos(a)*r,y,Math.sin(a)*r);o.position.copy(d).multiplyScalar(.62);o.quaternion.setFromUnitVectors(U,d);o.rotateY(i*1.9);o.scale.setScalar(.8+.5*((i*7)%5)/5);o.updateMatrix();h.setMatrixAt(i,o.matrix)}h.frustumCulled=false;g.add(h);g.userData.face=1;return g},
 // 짝 잃은 양말
 '#e57373':()=>{const g=new T.Group(),w=new T.Group(),q=mk('so',()=>{const s=new T.Shape();s.moveTo(-.55,1.05);s.lineTo(.12,1.05);s.lineTo(.12,-.1);s.quadraticCurveTo(.2,-.32,.72,-.4);s.quadraticCurveTo(1.12,-.55,1,-.85);s.quadraticCurveTo(.9,-1.05,.5,-1.05);s.lineTo(-.2,-1.05);s.quadraticCurveTo(-.66,-1,-.62,-.45);s.closePath();const G=new T.ExtrudeGeometry(s,{depth:.26,bevelEnabled:true,bevelSize:.1,bevelThickness:.12,bevelSegments:3,steps:1,curveSegments:10});G.translate(-.15,0,-.13);return G}),M=mk('soM',()=>{const m=new T.MeshStandardMaterial({color:0xffffff,roughness:.95,emissive:0x8a2a2a,emissiveIntensity:.18});m.onBeforeCompile=h=>{h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wq;').replace('#include <begin_vertex>','#include <begin_vertex>\nwq=position;');h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wq;').replace('#include <color_fragment>','#include <color_fragment>\n{float k=wq.y*.9+min(0.,-wq.y-.45)*0.+max(0.,wq.x-.2)*-1.1;diffuseColor.rgb=mix(vec3(.72,.07,.08),vec3(.95,.86,.72),step(.5,fract(k*2.3+.1)))*(.86+.14*sin(wq.x*60.));}')};return m});w.add(new T.Mesh(q,M));g.add(w);g.userData.face=1;g.userData.spin=w;return g},
 // 고드름 세 개
 '#bff2ff':()=>{const g=new T.Group(),q=mk('ic',()=>{const G=new T.ConeGeometry(.34,2,6,1);G.translate(0,-.2,0);const n=G.toNonIndexed();n.computeVertexNormals();return n}),M=mk('icM',()=>new T.MeshStandardMaterial({color:0xa9e6ff,roughness:.12,emissive:0x2a9be0,emissiveIntensity:.42,flatShading:true}));for(const[x,y,k,r]of[[0,0,1,PI-.15],[-.55,.2,.68,PI+.22],[.55,.15,.6,PI-.5]]){const m=new T.Mesh(q,M);m.position.set(x,y,0);m.scale.setScalar(k);m.rotation.z=r;g.add(m)}g.userData.face=1;return g},
 // 탄 부스러기
 '#8d5a2b':()=>{const g=new T.Group(),q=mk('cr',()=>new T.DodecahedronGeometry(1,0)),A=mk('crM',()=>new T.MeshStandardMaterial({color:0xb9783a,roughness:1,flatShading:true,emissive:0x5a2a08,emissiveIntensity:.5})),B=mk('crN',()=>new T.MeshStandardMaterial({color:0x3a2418,roughness:1,flatShading:true,emissive:0x1c0c04,emissiveIntensity:.5}));for(const[x,y,z,k,b]of[[0,0,0,.6,0],[-.6,.35,.1,.34,1],[.62,.2,0,.3,0],[.3,-.6,.1,.34,1],[-.45,-.5,0,.28,0],[.15,.68,0,.24,1]]){const m=new T.Mesh(q,b?B:A);m.position.set(x,y,z);m.scale.set(k,k*.8,k);m.rotation.set(x*4,y*5,k*9);g.add(m)}g.userData.face=1;return g},
 // 거미줄 그물
 '#e0e0e0':()=>{const g=new T.Group(),w=new T.Group(),q=mk('wb',()=>{const P=[],I=[],seg=(a,b,r)=>{const d=new T.Vector3().subVectors(b,a),n=new T.Vector3(-d.y,d.x,0).normalize().multiplyScalar(r),k=P.length/3;for(const[p,s,z]of[[a,1,0],[a,-1,0],[b,1,0],[b,-1,0]])P.push(p.x+n.x*s,p.y+n.y*s,p.z+z);I.push(k,k+1,k+2,k+1,k+3,k+2)},V=(i,r)=>{const a=i/8*2*PI;return new T.Vector3(Math.cos(a)*r,Math.sin(a)*r,-.35*r*r)};for(let i=0;i<8;i++){seg(V(i,0),V(i,1.15),.04);for(const r of[.32,.62,.95]){const m=V(i+.5,r*.86);seg(V(i,r),m,.03);seg(m,V(i+1,r),.03)}}const G=new T.BufferGeometry();G.setAttribute('position',new T.Float32BufferAttribute(P,3));G.setIndex(I);return G});w.add(new T.Mesh(q,mk('wbM',()=>new T.MeshBasicMaterial({color:0xf2eeff,side:T.DoubleSide}))));const b=mk('wbs',()=>new T.SphereGeometry(.09,10,8)),bm=mk('wbsM',()=>new T.MeshStandardMaterial({color:0xffffff,roughness:.2,emissive:0xb9a8ff,emissiveIntensity:.5}));for(let i=0;i<8;i++){const m=new T.Mesh(b,bm),a=i/8*2*PI;m.position.set(Math.cos(a)*1.15,Math.sin(a)*1.15,-.46);w.add(m)}g.add(w);g.userData.face=1;g.userData.spin=w;return g},
 // 부엉이 깃 셋
 '#b08968':()=>{const g=new T.Group(),q=mk('fe',()=>{const s=new T.Shape();s.moveTo(0,-1.2);s.quadraticCurveTo(.48,-.5,.4,.3);s.quadraticCurveTo(.3,.95,0,1.2);s.quadraticCurveTo(-.34,.9,-.38,.25);s.quadraticCurveTo(-.4,-.55,0,-1.2);const G=new T.ShapeGeometry(s,10),p=G.attributes.position,c=new Float32Array(p.count*3);for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i);p.setZ(i,.5*Math.abs(x)-.2*y*y);const t=y>.55?[1,.93,.78]:(Math.floor(y*3+9)%2?[.5,.3,.16]:[.72,.47,.27]);c.set(t,i*3)}G.setAttribute('color',new T.BufferAttribute(c,3));G.computeVertexNormals();return G}),r=mk('fr',()=>new T.CylinderGeometry(.035,.05,2.7,6)),M=mk('feM',()=>{const m=new T.MeshStandardMaterial({side:T.DoubleSide,roughness:.75,emissive:0x5a3a1c,emissiveIntensity:.3});m.onBeforeCompile=h=>{h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wq;').replace('#include <begin_vertex>','#include <begin_vertex>\nwq=position;');h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wq;').replace('#include <color_fragment>','#include <color_fragment>\n{float y=wq.y-abs(wq.x)*.7;diffuseColor.rgb=mix(mix(vec3(.5,.26,.11),vec3(.2,.09,.04),step(.52,fract(y*2.2+.2))),vec3(.95,.84,.62),step(.62,y));}')};return m}),B=mk('frM',()=>new T.MeshStandardMaterial({color:0xfff0d0,roughness:.5}));for(const[x,k,a]of[[0,1,-.1],[-.55,.74,.42],[.55,.74,-.6]]){const f=new T.Group(),m=new T.Mesh(r,B);m.position.set(0,-.18,.03);f.add(new T.Mesh(q,M),m);f.position.set(x,0,k<1?-.1:0);f.scale.setScalar(k);f.rotation.z=a;g.add(f)}g.userData.face=1;return g},
 // 푸딩 조각과 체리
 '#ff8fb1':()=>{const g=new T.Group(),q=mk('je',()=>{const G=new T.SphereGeometry(1,28,20),p=G.attributes.position;for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),k=y<0?1+.1*Math.cos(Math.atan2(z,x)*8)*-y:1;p.setXYZ(i,x*k*(1-.18*y),Math.max(-.62,y*.8),z*k*(1-.18*y))}G.computeVertexNormals();return G}),M=mk('jeM',()=>new T.MeshStandardMaterial({color:0xff6f9f,roughness:.1,emissive:0xe0246a,emissiveIntensity:.4})),m=new T.Mesh(q,M),c=new T.Mesh(mk('jc',()=>new T.SphereGeometry(.26,18,12)),mk('jcM',()=>new T.MeshStandardMaterial({color:0xd81428,roughness:.12,emissive:0x7a0010,emissiveIntensity:.4}))),h=new T.Mesh(mk('jh',()=>new T.SphereGeometry(.5,20,12)),mk('jhM',()=>new T.MeshStandardMaterial({color:0xfff2ea,roughness:.6,emissive:0x8a6a70,emissiveIntensity:.3})));h.position.y=.72;h.scale.set(1,.45,1);c.position.y=1.02;const w=new T.Group();w.rotation.set(.35,0,-.2);w.position.y=-.12;w.add(m,h,c);g.add(w);g.userData.face=1;return g},
 // 꼭꼭 뭉친 눈덩이
 '#f4fbff':()=>{const g=new T.Group(),q=mk('sn',()=>{const G=new T.SphereGeometry(1,36,26),p=G.attributes.position,d=new T.Vector3();for(let i=0;i<p.count;i++){d.fromBufferAttribute(p,i);const k=.92+.05*Math.sin(d.x*6+1)*Math.sin(d.y*7)+.035*Math.sin(d.x*17+d.z*13)*Math.sin(d.y*19);p.setXYZ(i,d.x*k,d.y*k,d.z*k)}G.computeVertexNormals();return G}),M=mk('snM',()=>new T.MeshStandardMaterial({color:0x9cc3f2,roughness:1,emissive:0x5f86c8,emissiveIntensity:.28}));for(const[x,y,z,k]of[[0,0,0,.92],[-.85,.55,0,.16],[.9,-.3,.1,.2],[.55,.85,0,.12],[-.7,-.75,0,.13]]){const m=new T.Mesh(q,M);m.position.set(x,y,z);m.scale.setScalar(k);g.add(m)}g.userData.face=1;return g},
 '#fff':()=>{const g=new T.Group(),q=mk('cw',()=>{const s=new T.Shape();s.moveTo(-.1,1.15);s.quadraticCurveTo(.62,.1,-.16,-1.15);s.quadraticCurveTo(.2,.05,-.1,1.15);const G=new T.ExtrudeGeometry(s,{depth:.1,bevelEnabled:true,bevelSize:.05,bevelThickness:.06,bevelSegments:2,curveSegments:14});G.translate(0,0,-.05);return G}),M=mk('cwM',()=>new T.MeshStandardMaterial({color:0xe9e2ff,roughness:.35,emissive:0x8f7bff,emissiveIntensity:.42}));for(const[x,k]of[[-.52,.82],[0,1],[.52,.82]]){const m=new T.Mesh(q,M);m.position.x=x;m.scale.setScalar(k);g.add(m)}const w=new T.Group();w.rotation.z=-.5;w.add(...g.children.slice());g.add(w);g.userData.face=1;return g},
 '#b388ff':()=>{const g=new T.Group(),w=new T.Group(),q=mk('wv',()=>{const P=[];for(let i=0;i<=40;i++){const u=i/40,a=u*9.4,r=.12+.85*u;P.push(new T.Vector3(Math.cos(a)*r,Math.sin(a)*r,.25*(1-u)))}const G=new T.TubeGeometry(new T.CatmullRomCurve3(P),72,.17,8),p=G.attributes.position,n=9;for(let i=0;i<p.count;i++){const u=Math.floor(i/n)/72,c=P[Math.min(40,Math.round(u*40))],k=.35+1.15*Math.sin(PI*Math.min(1,u*1.02+.02));p.setXYZ(i,c.x+(p.getX(i)-c.x)*k,c.y+(p.getY(i)-c.y)*k,c.z+(p.getZ(i)-c.z)*k)}G.computeVertexNormals();return G}),M=mk('wvM',()=>new T.MeshStandardMaterial({color:0x4a2a86,roughness:.35,emissive:0x8a4dff,emissiveIntensity:.8})),m=new T.Mesh(q,M);w.add(m);g.add(w);g.userData.face=1;g.userData.spin=w;return g},
 '#fafafa':()=>{const m=new T.Mesh(mk('pl',()=>{const n=[0,.05,1.25],t=[0,.1,-.8],k=[0,-.55,-.7],L=[-1.05,.42,-.8],R=[1.05,.42,-.8],l=[-.13,.14,-.8],r=[.13,.14,-.8],g=new T.BufferGeometry();g.setAttribute('position',new T.Float32BufferAttribute([n,L,l,n,r,R,n,l,k,n,k,r].flat(),3));g.computeVertexNormals();return g}),mk('plM',()=>new T.MeshStandardMaterial({color:0xfff8ea,side:T.DoubleSide,roughness:.8,flatShading:true,emissive:0x8fa6d8,emissiveIntensity:.28}))),g=new T.Group();m.rotation.set(.62,.42,.2);g.add(m);g.userData.face=1;return g},
 '#ffffff':()=>{const g=new T.Group(),q=mk('cl',()=>new T.SphereGeometry(1,20,14)),M=mk('clM',()=>new T.MeshStandardMaterial({color:0xf4f3ff,roughness:1,emissive:0x7a86c8,emissiveIntensity:.32}));for(const[x,y,z,r]of[[0,0,0,.62],[-.62,-.12,.05,.44],[.64,-.1,0,.46],[-.28,.36,.05,.44],[.32,.32,-.05,.4],[-.2,-.3,.2,.4],[.3,-.28,.22,.4]]){const o=new T.Mesh(q,M);o.position.set(x,y,z);o.scale.setScalar(r);g.add(o)}g.userData.face=1;return g},
 '#ffe14d':()=>{const m=new T.Mesh(mk('sp',()=>{const s=new T.Shape([[.18,1.15],[-.62,-.12],[-.08,-.12],[-.3,-1.15],[.62,.22],[.08,.22],[.5,1.15]].map(p=>new T.Vector2(...p))),g=new T.ExtrudeGeometry(s,{depth:.22,bevelEnabled:true,bevelSize:.07,bevelThickness:.07,bevelSegments:2});g.translate(0,0,-.11);return g}),mk('spM',()=>new T.MeshStandardMaterial({color:0xffd23a,roughness:.3,emissive:0xffa400,emissiveIntensity:.75}))),g=new T.Group();m.rotation.set(0,.35,-.15);g.add(m);g.userData.face=1;return g},
 // 신발장 거인이 벗어 던지는 운동화: 비스듬히 보이게 까딱이며 난다
 '#d1483a':()=>{const g=new T.Group(),w=new T.Group(),ex=(k,f,d,b)=>mk(k,()=>{const s=new T.Shape();f(s);const G=new T.ExtrudeGeometry(s,{depth:d,bevelEnabled:true,bevelSize:b,bevelThickness:b*1.3,bevelSegments:4,curveSegments:12});G.translate(0,0,-d/2);return G}),M=(k,c,e,r=.75)=>mk(k,()=>new T.MeshStandardMaterial({color:c,roughness:r,emissive:e,emissiveIntensity:.3})),
  add=(G,m,x=0,y=0,z=0,r=0)=>{const o=new T.Mesh(G,m);o.position.set(x,y,z);o.rotation.z=r;w.add(o);return o};
  const sole=ex('shS',s=>{s.moveTo(-1.02,-.62);s.lineTo(.95,-.62);s.quadraticCurveTo(1.22,-.56,1.16,-.34);s.lineTo(-1.05,-.34);s.closePath()},.5,.08),up=ex('shU',s=>{s.moveTo(-.98,-.3);s.lineTo(1.02,-.3);s.quadraticCurveTo(1.06,.06,.62,.12);s.quadraticCurveTo(.16,.2,-.08,.78);s.lineTo(-.72,.84);s.quadraticCurveTo(-1.02,.3,-.98,-.3)},.4,.1),toe=ex('shT',s=>{s.moveTo(.5,-.3);s.lineTo(1.08,-.3);s.quadraticCurveTo(1.14,.06,.66,.1);s.quadraticCurveTo(.5,-.06,.5,-.3)},.46,.1),bar=mk('shB',()=>new T.CapsuleGeometry(.055,.5,3,8).rotateX(PI/2)),str=mk('shL',()=>new T.CapsuleGeometry(.06,.62,3,8));
  const R=M('shR',0xffc21c,0xa85a00),W=M('shW',0xf6ead2,0x8a7050),B=M('shN',0x6a35c8,0x2a1070),K=M('shK',0x2a1420,0x10060c);
  add(sole,W);add(up,R);add(toe,W);add(mk('shH',()=>new T.CylinderGeometry(.27,.27,.06,20)),K,-.4,.93,0,.09);
  for(let i=0;i<4;i++)add(bar,W,.5-i*.17,.21+i*.17);for(const z of[-.36,.36]){add(str,B,-.3,.06,z,.5);add(str,B,-.02,-.02,z,.5)}
  for(const[z,r]of[[.1,.7],[-.1,1.1]])add(str,W,-.14,1.02,z,-r).scale.setScalar(.6);
  w.rotation.y=-.75;const t=new T.Group();t.rotation.x=.5;t.scale.setScalar(1.15);t.add(w);g.add(t);w.rotation.order='ZYX';w.userData.rock=1;g.userData.face=1;g.userData.spin=w;return g},
 '#b3e5fc':()=>{const g=new T.Group(),m=new T.Mesh(mk('bb',()=>new T.SphereGeometry(1,32,22)),mk('bbM',()=>new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{uT},vertexShader:'varying vec3 n,e;void main(){vec4 p=modelViewMatrix*vec4(position,1.);n=normalize(normalMatrix*normal);e=normalize(-p.xyz);gl_Position=projectionMatrix*p;}',fragmentShader:'varying vec3 n,e;uniform float uT;void main(){float f=pow(1.-max(dot(n,e),0.),2.2),s=smoothstep(.965,.985,dot(n,normalize(vec3(-.5,.6,.65))))+.6*smoothstep(.985,.995,dot(n,normalize(vec3(.5,-.55,.7))));vec3 c=.72+.28*cos(6.28*(f*1.1+n.y*.35+uT*.12)+vec3(0.,2.1,4.2));c=mix(c,vec3(.16,.45,.82),.7*smoothstep(.3,.75,f));gl_FragColor=vec4(mix(c,vec3(1.),s),.2+.95*f+s);}'})));m.renderOrder=3;g.add(m);g.userData.face=1;return g}};
let sm;function stoneM(){if(!sm){sm=new T.MeshStandardMaterial({color:0xb9a48f,roughness:.95});sm.onBeforeCompile=h=>{h.uniforms.uN=uNoise;h.uniforms.uC=uCell;h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wq;').replace('#include <begin_vertex>','#include <begin_vertex>\nwq=position;');h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wq;uniform sampler2D uN,uC;').replace('#include <color_fragment>','#include <color_fragment>\n{vec2 c=vec2(wq.x*.21+wq.z*.17,wq.y*.23-wq.z*.12);float a=texture2D(uN,c*1.7).r,b=abs(texture2D(uN,c*.9+.3).g-.5);diffuseColor.rgb*=.62+.75*a;diffuseColor.rgb*=mix(.34,1.,smoothstep(.0,.035,b));}')}}return sm}
 // 설산의 막기 어려운 공격은 불붙은 돌이 아니라 속이 빛나는 얼음덩이
 let im;function iceM(){if(!im){im=hardM().clone();im.color.set(0x3f8fd0);im.roughness=.15;im.emissive.set(0x9ff0ff);im.emissiveIntensity=1.1}return im}
 let hm;function hardM(){if(!hm){hm=new T.MeshStandardMaterial({color:0x2a1c20,roughness:.8,emissive:0xff5a12,emissiveIntensity:1.4,emissiveMap:null});const c=document.createElement('canvas');c.width=c.height=256;const g=c.getContext('2d');g.fillStyle='#000';g.fillRect(0,0,256,256);g.strokeStyle='#fff';for(let i=0;i<16;i++){g.lineWidth=rnd(4,10);g.beginPath();let x=rnd(0,256),y=rnd(0,256);g.moveTo(x,y);for(let k=0;k<4;k++)g.lineTo(x+=rnd(-60,60),y+=rnd(-60,60));g.stroke()}hm.emissiveMap=new T.CanvasTexture(c)}return hm}
 // 그림이 버벅이면 화소를 조금씩 낮춤
 let slow=0;api.pace=ms=>{slow=slow*.96+(ms>24?1:0)*.04;if(slow>.55&&st.dpr>1){st.dpr=Math.max(1,st.dpr-.25);slow=0;api.size()}};
 return api}
