import * as THREE from 'three';
import {mergeVertices} from 'three/addons/utils/BufferGeometryUtils.js';
import {X} from './state.js';

// 동작이 끝나도 그때 솟은 돌은 가라앉을 때까지 같은 방식으로 비친다.
const ultStone=()=>X.me?.k=='woong'&&X.me.st=='ult'?1:0;

// 웅이의 돌 색만 골라 같은 묶음에 섞인 수정, 얼음, 불씨는 그대로 둔다.
export const stoneColors=new Set(['#8d8a82','#b7a895','#94877a','#c3b8aa','#a99e93','#b8aea2','#a08c76','#b9aa98','#a5958a','#c9c0b6','#aea292']);

// 돌 결 그림(art/fxtex.py). 빨강은 밝기, 초록과 파랑은 기울기. 색은 웅이 망치와 같은 연보랏빛 회색. 물체의 세 방향에서 덮어 이음매가 없다
const rockPic=new THREE.TextureLoader().load('assets/t_rock.webp',t=>{t.needsUpdate=true});
rockPic.wrapS=rockPic.wrapT=THREE.RepeatWrapping;rockPic.anisotropy=4;

// 둥근 면에 맺힌 빛을 그린 공 그림. 금붙이와 하트에 입힌다
export const shine=(lo,mid,hi,rim)=>{const c=document.createElement('canvas');c.width=c.height=128;const g=c.getContext('2d'),r=g.createRadialGradient(46,38,2,64,64,64);r.addColorStop(0,'#fffdf0');r.addColorStop(.16,hi);r.addColorStop(.5,mid);r.addColorStop(.84,lo);r.addColorStop(1,rim);g.fillStyle=r;g.fillRect(0,0,128,128);g.globalAlpha=.5;g.strokeStyle='#fff';g.lineWidth=5;g.beginPath();g.arc(64,64,50,.5,1.5);g.stroke();const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return new THREE.MeshMatcapMaterial({matcap:t})};
export const GOLD=['#a85a08','#f2ac1e','#ffe680','#fff0a8'];

// 밑면은 y=0, 가장 높은 점은 y=1. 넓은 기둥과 가는 뿔의 굵기를 따로 유지한다.
function crag(n){
 const pos=[],rings=[],J=6,m=n*2,wide=n>5,hash=(i,j)=>{const v=Math.sin(i*127.1+j*311.7+n*74.7)*43758.5453;return v-Math.floor(v)};
 for(let j=0;j<=J;j++){
  const row=[],v=j/J,w=wide?1-.18*v-.05*Math.sin(v*7):Math.pow(1-v,.8)*.96+.05;
  for(let i=0;i<m;i++){
   // 모서리는 살짝 깎이고 면은 층층이 떨어져 나간 모습
   const a=Math.PI*(i+(i%2?.36:-.36)*.55)/n+v*.16,r=w*(.93+.12*hash(i>>1,j)+(j%2?.035:-.02));
   const y=j==0?0:j==J?.90+.10*hash(i>>1,9)*(wide?1:.6):v*.92+.05*(hash(i>>1,j)-.5);
   row.push([r*Math.sin(a),y,r*Math.cos(a)]);
  }
  rings.push(row);
 }
 const tri=(...q)=>{for(const p of q)pos.push(...p)};
 for(let i=0;i<m;i++){const k=(i+1)%m;
  for(let j=0;j<J;j++){const a=rings[j][i],b=rings[j][k],c=rings[j+1][i],d=rings[j+1][k];tri(a,b,c);tri(b,d,c)}
  tri([0,wide?.94:1,0],rings[J][i],rings[J][k]);
 }
 const geo=new THREE.BufferGeometry();
 geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
 geo.computeVertexNormals();
 geo.userData.sides=n;
 return geo;
}

// 첫 준비 때 한 번 만든다. 타일 가장자리도 이웃으로 보고, 붐비는 점을 빈 곳으로 옮긴다.
// 고정된 씨앗을 써서 게임의 난수와 무관하고, 매 프레임 같은 화소가 같은 순서로 열린다.
function blueRanks(){
 const n=64,total=n*n,start=total/8;
 const rank=new Uint8Array(total),density=new Float64Array(total),order=new Uint16Array(total);
 const weight=[];
 for(let y=-5;y<=5;y++)for(let x=-5;x<=5;x++)weight.push(Math.exp(-(x*x+y*y)/2.42));
 let seed=7421;
 for(let i=0;i<total;i++){
  seed=(Math.imul(seed,1664525)+1013904223)>>>0;
  const j=Math.floor(seed/4294967296*(i+1));
  order[i]=order[j];order[j]=i;
 }
 function update(p,delta){
  const x=p%n,y=Math.floor(p/n);
  let k=0;
  for(let j=y-5;j<=y+5;j++){
   const row=(j&(n-1))*n;
   for(let i=x-5;i<=x+5;i++)density[row+(i&(n-1))]+=delta*weight[k++];
  }
 }
 // order 앞쪽은 이미 채운 점, 뒤쪽은 빈 점이다.
 let count=start;
 for(let i=0;i<count;i++)update(order[i],1);
 function move(add){
  const end=add?total:count;
  let best=add?count:0;
  for(let i=best+1;i<end;i++){
   const d=density[order[i]];
   if(add?d<density[order[best]]:d>density[order[best]])best=i;
  }
  const at=add?count++:--count,p=order[best];
  order[best]=order[at];order[at]=p;
  update(p,add?1:-1);
  return p;
 }
 for(let i=0;i<start;i++)if(move(false)===move(true))break;
 // 성긴 쪽은 가장 빽빽한 점부터 덜어 내고, 나머지는 가장 빈 곳부터 채운다.
 const initial=density.slice();
 while(count)move(false);
 density.set(initial);count=start;
 while(count<total)move(true);
 for(let i=0;i<total;i++)rank[order[i]]=Math.floor(i*256/total);
 return rank;
}

// 화면의 실제 화소에 고정한다. 모든 돌이 같은 순서를 써서 겹쳐도 구멍이 메워지지 않는다.
// MSAA가 있으면 한 화소 안에서 먼저 나누고, 한 샘플보다 작은 나머지만 이웃 화소에 분산한다.
const dots=`
uniform sampler2D stoneRanks;
uniform float stoneSamples;
void stoneCut(float amount,float peek,inout float alpha){
 float cut=max(peek,(42.0/64.0)*smoothstep(0.0,1.0,amount));
 if(cut<=0.0)return;
 float samples=(1.0-cut)*stoneSamples;
 ivec2 pixel=ivec2(gl_FragCoord.xy)&ivec2(63);
 float threshold=(texelFetch(stoneRanks,pixel,0).r*255.0+.5)/256.0;
 float keep=floor(samples)+step(threshold,fract(samples));
 if(keep<.5)discard;
 alpha=keep/stoneSamples;
}`;
// 필살기 때는 돌의 겉면과 몸, 머리, 손망치의 깊이를 화소마다 견준다.
const peek=`
varying vec2 stoneCover;
uniform vec4 stoneBody,stoneHead,stoneTool,stoneGrip;
float oval(vec3 p,vec4 target,vec2 scale){
 vec2 q=(p.xy-target.xy)*target.w*scale;
 return (1.-smoothstep(.42,1.,dot(q,q)))*smoothstep(0.,.18,target.z-p.z);
}
float stonePeek(vec3 view){
 if(stoneCover.y<.5||stoneBody.z<=0.)return 0.;
 vec3 p=vec3(-view.xy/view.z,view.z);
 float body=oval(p,stoneBody,vec2(1.,.62));
 float head=oval(p,stoneHead,vec2(1.));
 float tool=oval(p,stoneTool,vec2(1.));
 float grip=oval(p,stoneGrip,vec2(1.));
 return .96*max(max(body,head),max(tool,grip));
}`;
function cutShader(s,pattern,uniform){
 Object.assign(s.uniforms,pattern);
 if(uniform)s.uniforms.stoneCover=uniform;
 else s.vertexShader='attribute vec2 stoneFade; varying vec2 stoneCover;\n'+s.vertexShader
  .replace('#include <begin_vertex>','#include <begin_vertex>\nstoneCover=stoneFade;');
 const args=uniform?'stoneCover,0.':'stoneCover.x,stonePeek(vViewPosition)';
 s.fragmentShader=(uniform?'uniform float stoneCover;':peek)+'\n'+dots+'\n'+s.fragmentShader
  .replace('#include <alphatest_fragment>',`#include <alphatest_fragment>\nstoneCut(${args},diffuseColor.a);`);
}
// 첫 칸은 돌 전체의 비침, 둘째 칸은 웅이 필살기 돌 표시.
function fadeBuffer(mesh){
 const a=new THREE.InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count*2),2);
 mesh.geometry.setAttribute('stoneFade',a.setUsage(THREE.DynamicDrawUsage));
 return a;
}

// 긴 뿔과 망치 자루는 한 큰 원으로 잡으면 옆에 있어도 비친다. 길이를 따라 작은 원을 둔다.
function profile(geo){
 const n=geo.userData.sides;
 if(n)return [.08,.3,.52,.72,.91].map(y=>new THREE.Vector4(0,y,0,1-y*(n===5?.8:.18)));
 if(!geo.boundingBox)geo.computeBoundingBox();
 const box=geo.boundingBox,c=box.getCenter(new THREE.Vector3()),size=box.getSize(new THREE.Vector3());
 const axis=size.x>size.y&&size.x>size.z?'x':size.y>size.z?'y':'z';
 const length=size[axis];size[axis]=0;
 const r=Math.max(size.x,size.y,size.z)/2,span=Math.max(0,length-2*r),steps=Math.ceil(span/(1.5*r));
 return Array.from({length:steps+1},(_,i)=>{
  const p=new THREE.Vector4(c.x,c.y,c.z,r);
  if(steps)p[axis]+=span*(i/steps-.5);
  return p;
 });
}
// 카메라 공간에서 x,y를 깊이로 나누면 가로세로가 같은 눈금이 된다. z에는 역깊이를 둔다.
function project(p,view){
 p.applyMatrix4(view);
 const z=-1/p.z;
 return p.set(p.x*z,p.y*z,z);
}
class Sight{
 constructor(){
  this.targets=Array.from({length:3},()=>({a:new THREE.Vector3(),b:new THREE.Vector3()}));
  this.p=new THREE.Vector3();this.mv=new THREE.Matrix4();
  this.bodyAim=new THREE.Vector4();this.headAim=new THREE.Vector4();
  this.toolAim=new THREE.Vector4();this.gripAim=new THREE.Vector4();
 }
 aim(out,root,y,r){
  const p=this.p.set(0,y,0).applyMatrix4(root.matrixWorld).applyMatrix4(this.view),d=-p.z;
  out.set(p.x/d,p.y/d,d,d/r);
 }
 body(root,h,r){
  if(!root?.visible)return;
  root.updateWorldMatrix(true,false);
  const t=this.targets[this.count],m=root.matrixWorld;
  project(t.a.set(0,r*.8,0).applyMatrix4(m),this.view);
  project(t.b.set(0,h-r*.8,0).applyMatrix4(m),this.view);
  if(t.a.z<=0||t.b.z<=0)return;
  t.r=r*Math.hypot(m.elements[0],m.elements[1],m.elements[2]);
  this.count++;
 }
 begin(dt,cam,hero,boss){
  cam.updateMatrixWorld();
  this.view=cam.matrixWorldInverse;this.step=dt/.12;this.count=0;
  if(hero?.g.visible)this.body(hero.body,hero.h,hero.h*.26);
  if(this.count&&hero.k=='woong'){
   this.aim(this.bodyAim,hero.bones.Hips,0,.72);
   this.aim(this.headAim,hero.bones.Head,0,.69);
   this.aim(this.toolAim,hero.tipB.parent,1.12,.77);
   this.aim(this.gripAim,hero.tipB.parent,.46,.41);
  }else this.bodyAim.z=0;
  if(boss?.g.visible){
   // 10번의 두 번째 모습은 마당의 꼬리와 돌문 뒤의 몸이 따로 움직인다.
   if(boss.bigG&&boss.model.parent===boss.bigG){
    this.body(boss.body,1.8,1);this.body(boss.bigG,1,.4);
   }else this.body(boss.body,boss.h,Math.min(boss.r,boss.h*.5));
  }
 }
 overlaps(p,r,first){
  for(let i=first;i<this.count;i++){
   const t=this.targets[i],a=t.a,b=t.b,x=b.x-a.x,y=b.y-a.y;
   const u=THREE.MathUtils.clamp(((p.x-a.x)*x+(p.y-a.y)*y)/(x*x+y*y||1),0,1);
   const depth=a.z+(b.z-a.z)*u;
   if(p.z>depth&&(p.x-a.x-u*x)**2+(p.y-a.y-u*y)**2<(r*p.z+t.r*depth)**2)return true;
  }
  return false;
 }
 fade(old,m,points,ult=0){
  // 필살기 돌은 보스만 통째로 보고, 웅이는 셰이더에서 본다.
  const first=this.bodyAim.z>0?ult:0;
  if(first===this.count)return Math.max(0,old-this.step);
  const mv=this.mv.multiplyMatrices(this.view,m),e=mv.elements,scale=Math.hypot(e[0],e[1],e[2]);
  for(const q of points){
   const p=project(this.p.copy(q),mv);
   if(p.z>0&&this.overlaps(p,q.w*scale,first))return Math.min(1,old+this.step);
  }
  return Math.max(0,old-this.step);
 }
}

// 두 모양을 한 묶음에 포갠다. 짧은 쪽의 남는 삼각형은 한 점으로 접는다.
function pebbleGeo(base){
 const g=new THREE.BufferGeometry(),p=new THREE.IcosahedronGeometry(1,1).attributes.position;
 const pebble=new THREE.BufferAttribute(new Float32Array(p.count*4),4);
 for(let i=0;i<p.count;i++){
  const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
  pebble.setXYZW(i,x,y,z,Math.sin(x*8+y*5+z*7)*Math.cos(y*9-z*4));
 }
 g.setAttribute('pebble',pebble);
 for(const name of ['position','normal']){
  const a=new Float32Array(p.count*3);a.set(base.attributes[name].array);
  g.setAttribute(name,new THREE.BufferAttribute(a,3));
 }
 const geo=mergeVertices(g);
 for(const name of ['stoneGrain','stoneFade'])geo.setAttribute(name,base.attributes[name]);
 return geo;
}

export class Stones{
 constructor(scene,rock){
  this.scene=scene;this.material=rock.material;this.batches=new Map();
  this.crags=new Map([5,6,7].map(n=>[n,crag(n)]));
  this.mask=new THREE.InstancedBufferAttribute(new Float32Array(rock.count),1);
  rock.geometry.setAttribute('stoneGrain',this.mask);
  this.sight=new Sight();this.rock=rock;this.chipMatrix=new THREE.Matrix4();
  this.mine=new Uint8Array(rock.count);this.chipFade=fadeBuffer(rock);this.shards=rock.geometry;
  this.chipShape=[new THREE.Vector4(0,0,0,1)];
 }
 warm(gate,renderer){
  const mat=this.material;
  this.rock.geometry=X.world.stage.rock?(this.pebbles??=pebbleGeo(this.shards)):this.shards;
  this.rock.count=this.mine.length;
  if(this.pattern)return;
  const gl=renderer.getContext(),samples=Math.max(1,gl.getParameter(gl.SAMPLES));
  const ranks=new THREE.DataTexture(blueRanks(),64,64,THREE.RedFormat);
  ranks.needsUpdate=true;
  renderer.initTexture(ranks);
  this.pattern={stoneRanks:{value:ranks},stoneSamples:{value:samples},
   stoneBody:{value:this.sight.bodyAim},stoneHead:{value:this.sight.headAim},
   stoneTool:{value:this.sight.toolAim},stoneGrip:{value:this.sight.gripAim}};
  mat.alphaToCoverage=samples>1;
  if(rockPic.image)renderer.initTexture(rockPic);
  mat.onBeforeCompile=s=>{
   s.uniforms.rockPic={value:rockPic};
   // 결 값이 2면 장터 돌, 3이면 물에 닳은 갯돌. 같은 묶음의 다른 조각은 그대로 둔다.
   s.vertexShader='attribute float stoneGrain; attribute vec4 pebble; varying float vGrain; varying vec3 vRock,vRockN,vRound; varying float vRockH;\n'+s.vertexShader
    .replace('#include <begin_vertex>',`#include <begin_vertex>
vGrain=stoneGrain;vec3 rs=vec3(1.);vRound=vec3(0.);vRockN=normal;
#ifdef USE_INSTANCING
rs=vec3(length(instanceMatrix[0].xyz),length(instanceMatrix[1].xyz),length(instanceMatrix[2].xyz));
if(stoneGrain>1.5){
 vec3 axes=vec3(1.18,.78,1.);
 transformed=pebble.xyz*axes*(.94+pebble.w*(stoneGrain>2.5?.075:.16));
 vRockN=pebble.xyz/axes;
 vRound=normalMatrix*mat3(instanceMatrix)*vRockN;
}
vRockH=(instanceMatrix*vec4(transformed,1.)).y;
#else
vRockH=(modelMatrix*vec4(position,1.)).y;
#endif
vRock=transformed*rs+vec3(rs.x*3.7,0.,rs.y*2.3);vRockN/=max(rs,vec3(1e-4));
if(stoneGrain>1.5)vRock*=1.9;`);
   s.fragmentShader=`uniform sampler2D rockPic;varying float vGrain;varying vec3 vRock,vRockN,vRound;varying float vRockH;
vec4 rockAt(vec3 p,vec3 n){vec3 w=pow(abs(normalize(n)),vec3(4.));w/=w.x+w.y+w.z;vec3 a=texture2D(rockPic,p.zy).rgb,b=texture2D(rockPic,p.xz).rgb,c=texture2D(rockPic,p.xy).rgb;a.yz-=.5;b.yz-=.5;c.yz-=.5;
 return vec4(a.x*w.x+b.x*w.y+c.x*w.z,vec3(0.,a.z,a.y)*w.x+vec3(b.y,0.,b.z)*w.y+vec3(c.y,c.z,0.)*w.z);}
`+s.fragmentShader
    .replace('#include <map_fragment>',`vec4 rk=rockAt(vRock*.42,vRockN);
float grain=min(vGrain,1.);
diffuseColor.rgb*=mix(vec3(1.),mix(vec3(.36,.32,.47),vec3(1.62,1.54,1.48),smoothstep(.05,.95,rk.x)),grain);
diffuseColor.rgb*=mix(1.,mix(.5,1.,smoothstep(0.,.55,vRockH)),step(.9,vGrain));`)
    .replace('#include <normal_fragment_maps>',`#include <normal_fragment_maps>
if(vGrain>1.5)normal=normalize(mix(normal,normalize(vRound),vGrain>2.5?.93:.62));
{vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);vec3 r1=cross(sy,normal),r2=cross(normal,sx);float det=dot(sx,r1);float hx=dot(rk.yzw,dFdx(vRock)),hy=dot(rk.yzw,dFdy(vRock));
normal=normalize(abs(det)*normal-sign(det)*(hx*r1+hy*r2)*2.2*grain);}
if(vGrain>2.5){
 vec3 moon=mat3(viewMatrix)*vec3(-.32,.86,-.4);
 float glint=max(0.,dot(normal,normalize(moon+normalize(vViewPosition))));
 totalEmissiveRadiance+=vec3(.57,.84,1.)*(.22*pow(glint,9.)+.86*pow(glint,64.));
}`);
   cutShader(s,this.pattern);
  };
  mat.needsUpdate=true;
 }
 // 같은 칸에 적의 파편이 들어와도 앞 돌의 값이 남지 않게 한다.
 chip(i,mine){
  this.mine[i]=mine;
  const ult=mine?ultStone():0;
  if(this.chipFade.getX(i)||this.chipFade.getY(i)!==ult)this.chipFade.setXY(i,0,ult).needsUpdate=true;
 }
 setHammer(g){
  this.hammer=g;
  for(const part of g.children){
   const cover=part.userData.cover={value:0};
   part.userData.points=profile(part.geometry);
   part.material.alphaToCoverage=this.material.alphaToCoverage;
   const own=part.material.onBeforeCompile;part.material.onBeforeCompile=s=>{own.call(part.material,s);cutShader(s,this.pattern,cover)};part.material.customProgramCacheKey=()=>'bigHammer'+!!part.material.normalMap;
  }
 }
 // 기존 이동, 회전, 수명은 원래 물체가 맡고, 같은 모양끼리 한 번에 그린다.
 track(root,geo=root.geometry,color=root.material.color,shadow=root.castShadow){
  let b=this.batches.get(geo);
  if(!b){
   geo.setAttribute('stoneGrain',new THREE.Float32BufferAttribute(new Float32Array(geo.attributes.position.count).fill(1),1));
   b={geo,shadow,roots:new Set(),points:profile(geo)};this.batches.set(geo,b);
  }
  root.userData.cover=0;root.userData.ultStone=ultStone();
  for(const part of root.children)part.userData.cover=0;
  root.visible=false;root.userData.tint=color;b.roots.add(root);
  return root;
 }
 put(b,part,tint,ult){
  const mesh=b.mesh,i=mesh.count++;
  mesh.setColorAt(i,tint);mesh.setMatrixAt(i,part.matrixWorld);
  // 묶음에서 앞 돌이 빠지면 번호가 바뀐다. 진행도는 각 돌에 보관한다.
  part.userData.cover=Math.min(part.userData.see??1,this.sight.fade(part.userData.cover,part.matrixWorld,b.points,ult));
  b.fade.setXY(i,part.userData.cover,ult);
 }
 update(dt,cam,hero,boss){
  // 둥근 돌은 면이 더 많다. 끝에 남은 빈칸은 그리지 않는다.
  if(this.rock.geometry===this.pebbles){
   const chips=X.fx.rk;let n=chips.length;
   while(n>1&&chips[n-1].l<=0)n--;
   this.rock.count=n;
  }
  if(!this.hammer?.parent&&!this.mine.includes(1)){
   let active=false;
   for(const b of this.batches.values())if(b.roots.size){active=true;break}
   if(!active)return;
  }
  const sight=this.sight;
  sight.begin(dt,cam,hero,boss);
  for(let i=0;i<this.mine.length;i++)if(this.mine[i]){
   this.rock.getMatrixAt(i,this.chipMatrix);
   const e=this.chipMatrix.elements;
   if(!e[0]&&!e[1]&&!e[2]){this.chip(i,false);continue}
   const old=this.chipFade.getX(i),v=sight.fade(old,this.chipMatrix,this.chipShape,this.chipFade.getY(i));
   if(v!==old)this.chipFade.setX(i,v).needsUpdate=true;
  }
  if(this.hammer?.parent){
   this.hammer.updateMatrixWorld();
   for(const part of this.hammer.children){
    const {cover,points}=part.userData;
    cover.value=sight.fade(cover.value,part.matrixWorld,points);
   }
  }
  for(const b of this.batches.values()){
   let count=0;
   for(const root of b.roots){
    if(!root.parent){b.roots.delete(root);continue}
    count+=root.children.length||1;
   }
   let mesh=b.mesh;
   if(!count){if(mesh)mesh.visible=false;continue}
   if(!mesh||count>mesh.instanceMatrix.count){
    if(mesh){this.scene.remove(mesh);mesh.dispose()}
    mesh=b.mesh=new THREE.InstancedMesh(b.geo,this.material,Math.max(8,THREE.MathUtils.ceilPowerOfTwo(count)));
    b.fade=fadeBuffer(mesh);
    mesh.castShadow=b.shadow;this.scene.add(mesh);
   }
   mesh.visible=true;mesh.count=0;
   for(const root of b.roots){
    root.updateMatrixWorld();
    const {tint,ultStone}=root.userData;
    if(root.children.length){
     for(const part of root.children)this.put(b,part,tint,ultStone);
    }else this.put(b,root,tint,ultStone);
   }
   mesh.computeBoundingSphere();
   b.fade.needsUpdate=mesh.instanceMatrix.needsUpdate=mesh.instanceColor.needsUpdate=true;
  }
 }
 clear(){
  this.hammer?.removeFromParent();
  this.mine.fill(0);this.chipFade.array.fill(0);this.chipFade.needsUpdate=true;
  for(const b of this.batches.values()){
   for(const root of b.roots)this.scene.remove(root);
   b.roots.clear();if(b.mesh)b.mesh.visible=false;
  }
 }
}
