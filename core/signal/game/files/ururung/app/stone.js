import * as THREE from 'three';

// 웅이의 돌 색만 골라 같은 묶음에 섞인 수정, 얼음, 불씨는 그대로 둔다.
export const stoneColors=new Set(['#8d8a82','#b7a895','#94877a','#c3b8aa','#a99e93','#b8aea2','#a08c76','#b9aa98','#a5958a','#c9c0b6','#aea292']);

// 모든 스테이지의 gate 그림 중 이끼와 장식이 없는 돌 면. 밝기 평균을 1로 맞춰 원래 색에 곱한다.
function grain(image){
 const c=document.createElement('canvas'),n=c.width=c.height=64,g=c.getContext('2d');
 g.drawImage(image,354,327,n,n,0,0,n,n);
 const pixels=g.getImageData(0,0,n,n),d=pixels.data;
 let sum=0,squares=0;
 for(let i=0;i<d.length;i+=4){
  const l=Math.round(.213*d[i]+.715*d[i+1]+.072*d[i+2]);
  d[i]=l;sum+=l;squares+=l*l;
 }
 const mean=sum/(n*n),gain=18/Math.sqrt(Math.max(1,squares/(n*n)-mean*mean));
 for(let i=0;i<d.length;i+=4)d[i]=d[i+1]=d[i+2]=128+THREE.MathUtils.clamp((d[i]-mean)*gain,-54,54);
 g.putImageData(pixels,0,0);
 const map=new THREE.CanvasTexture(c);
 map.wrapS=map.wrapT=THREE.MirroredRepeatWrapping;
 return map;
}

// 밑면은 y=0, 가장 높은 점은 y=1. 넓은 기둥과 가는 뿔의 굵기를 따로 유지한다.
function crag(n){
 const pos=[],uv=[],rings=[],width=n>5?[1,.94,.9,.82]:[1,.73,.44,.21];
 for(let j=0;j<4;j++){
  const row=[];
  for(let i=0;i<n;i++){
   const a=2*Math.PI*i/n+j*.055,r=width[j]*(j? .95+.05*Math.cos(i*4+j):1);
   const y=j===0?0:j===3?(i===0?1:.94+.04*Math.sin(i*5)):[0,.35,.76][j]+.065*Math.sin(i*4+j);
   row.push([r*Math.sin(a),y,r*Math.cos(a)]);
  }
  rings.push(row);
 }
 const side=(i,j)=>{const p=rings[j][i%n];pos.push(...p);uv.push(2*i/n,p[1]*1.6)};
 const cap=p=>{pos.push(...p);uv.push(.5+p[0]*.5,.5+p[2]*.5)};
 for(let i=0;i<n;i++){
  for(let j=0;j<3;j++){
   side(i,j);side(i+1,j);side(i,j+1);
   side(i+1,j);side(i+1,j+1);side(i,j+1);
  }
  cap([0,0,0]);cap(rings[0][(i+1)%n]);cap(rings[0][i]);
  cap([0,.98,0]);cap(rings[3][i]);cap(rings[3][(i+1)%n]);
 }
 const geo=new THREE.BufferGeometry();
 geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
 geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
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
void stoneCut(float amount,inout float alpha){
 if(amount<=0.0)return;
 float samples=(1.0-(42.0/64.0)*smoothstep(0.0,1.0,amount))*stoneSamples;
 ivec2 pixel=ivec2(gl_FragCoord.xy)&ivec2(63);
 float threshold=(texelFetch(stoneRanks,pixel,0).r*255.0+.5)/256.0;
 float keep=floor(samples)+step(threshold,fract(samples));
 if(keep<.5)discard;
 alpha=keep/stoneSamples;
}`;
function cutShader(s,pattern,uniform){
 Object.assign(s.uniforms,pattern);
 if(uniform)s.uniforms.stoneCover=uniform;
 else s.vertexShader='attribute float stoneFade; varying float stoneCover;\n'+s.vertexShader
  .replace('#include <begin_vertex>','#include <begin_vertex>\nstoneCover=stoneFade;');
 s.fragmentShader=(uniform?'uniform':'varying')+' float stoneCover;\n'+dots+'\n'+s.fragmentShader
  .replace('#include <alphatest_fragment>','#include <alphatest_fragment>\nstoneCut(stoneCover,diffuseColor.a);');
}
function fadeBuffer(mesh){
 const a=new THREE.InstancedBufferAttribute(new Float32Array(mesh.instanceMatrix.count),1);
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
  if(boss?.g.visible){
   // 10번의 두 번째 모습은 마당의 꼬리와 돌문 뒤의 몸이 따로 움직인다.
   if(boss.bigG&&boss.model.parent===boss.bigG){
    this.body(boss.body,1.8,1);this.body(boss.bigG,1,.4);
   }else this.body(boss.body,boss.h,Math.min(boss.r,boss.h*.5));
  }
 }
 overlaps(p,r){
  for(let i=0;i<this.count;i++){
   const t=this.targets[i],a=t.a,b=t.b,x=b.x-a.x,y=b.y-a.y;
   const u=THREE.MathUtils.clamp(((p.x-a.x)*x+(p.y-a.y)*y)/(x*x+y*y||1),0,1);
   const depth=a.z+(b.z-a.z)*u;
   if(p.z>depth&&(p.x-a.x-u*x)**2+(p.y-a.y-u*y)**2<(r*p.z+t.r*depth)**2)return true;
  }
  return false;
 }
 fade(old,m,points){
  const mv=this.mv.multiplyMatrices(this.view,m),e=mv.elements,scale=Math.hypot(e[0],e[1],e[2]);
  for(const q of points){
   const p=project(this.p.copy(q),mv);
   if(p.z>0&&this.overlaps(p,q.w*scale))return Math.min(1,old+this.step);
  }
  return Math.max(0,old-this.step);
 }
}

export class Stones{
 constructor(scene,rock){
  this.scene=scene;this.material=rock.material;this.batches=new Map();
  this.crags=new Map([5,6,7].map(n=>[n,crag(n)]));
  this.mask=new THREE.InstancedBufferAttribute(new Float32Array(rock.count),1);
  rock.geometry.setAttribute('stoneGrain',this.mask);
  this.sight=new Sight();this.rock=rock;this.chipMatrix=new THREE.Matrix4();
  this.mine=new Uint8Array(rock.count);this.chipFade=fadeBuffer(rock);
  this.chipShape=[new THREE.Vector4(0,0,0,1)];
 }
 warm(gate,renderer){
  const mat=this.material;
  if(mat.map)return;
  const gl=renderer.getContext(),samples=Math.max(1,gl.getParameter(gl.SAMPLES));
  const ranks=new THREE.DataTexture(blueRanks(),64,64,THREE.RedFormat);
  ranks.needsUpdate=true;
  renderer.initTexture(ranks);
  this.pattern={stoneRanks:{value:ranks},stoneSamples:{value:samples}};
  mat.alphaToCoverage=samples>1;
  mat.map=grain(gate.material.map.image);
  mat.onBeforeCompile=s=>{
   s.vertexShader='attribute float stoneGrain; varying float vGrain;\n'+s.vertexShader
    .replace('#include <uv_vertex>','#include <uv_vertex>\nvGrain = stoneGrain;');
   s.fragmentShader='varying float vGrain;\n'+s.fragmentShader
    .replace('#include <map_fragment>','diffuseColor.rgb *= 1.0 + vGrain * (texture2D(map, vMapUv).r * (255.0 / 128.0) - 1.0);');
   cutShader(s,this.pattern);
  };
  mat.needsUpdate=true;
 }
 // 같은 칸에 적의 파편이 들어와도 앞 돌의 값이 남지 않게 한다.
 chip(i,mine){
  this.mine[i]=mine;
  if(this.chipFade.getX(i))this.chipFade.setX(i,0).needsUpdate=true;
 }
 setHammer(g){
  this.hammer=g;
  for(const part of g.children){
   const cover=part.userData.cover={value:0};
   part.userData.points=profile(part.geometry);
   part.material.alphaToCoverage=this.material.alphaToCoverage;
   part.material.onBeforeCompile=s=>cutShader(s,this.pattern,cover);
  }
 }
 // 기존 이동, 회전, 수명은 원래 물체가 맡고, 같은 모양끼리 한 번에 그린다.
 track(root,geo=root.geometry,color=root.material.color,shadow=root.castShadow){
  let b=this.batches.get(geo);
  if(!b){
   geo.setAttribute('stoneGrain',new THREE.Float32BufferAttribute(new Float32Array(geo.attributes.position.count).fill(1),1));
   b={geo,shadow,roots:new Set(),points:profile(geo)};this.batches.set(geo,b);
  }
  root.userData.cover=0;
  for(const part of root.children)part.userData.cover=0;
  root.visible=false;root.userData.tint=color;b.roots.add(root);
  return root;
 }
 put(b,part,tint){
  const mesh=b.mesh,i=mesh.count++;
  mesh.setColorAt(i,tint);mesh.setMatrixAt(i,part.matrixWorld);
  // 묶음에서 앞 돌이 빠지면 번호가 바뀐다. 진행도는 각 돌에 보관한다.
  b.fade.setX(i,part.userData.cover=this.sight.fade(part.userData.cover,part.matrixWorld,b.points));
 }
 update(dt,cam,hero,boss){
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
   const old=this.chipFade.getX(i),v=sight.fade(old,this.chipMatrix,this.chipShape);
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
    if(root.children.length){
     for(const part of root.children)this.put(b,part,root.userData.tint);
    }else this.put(b,root,root.userData.tint);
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
