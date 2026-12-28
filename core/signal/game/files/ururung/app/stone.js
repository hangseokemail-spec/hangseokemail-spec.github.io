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
 return geo;
}

export class Stones{
 constructor(scene,rock){
  this.scene=scene;this.material=rock.material;this.batches=new Map();
  this.crags=new Map([5,6,7].map(n=>[n,crag(n)]));
  this.mask=new THREE.InstancedBufferAttribute(new Float32Array(rock.count),1);
  rock.geometry.setAttribute('stoneGrain',this.mask);
 }
 warm(gate){
  const mat=this.material;
  if(mat.map)return;
  mat.map=grain(gate.material.map.image);
  mat.onBeforeCompile=s=>{
   s.vertexShader='attribute float stoneGrain; varying float vGrain;\n'+s.vertexShader
    .replace('#include <uv_vertex>','#include <uv_vertex>\nvGrain = stoneGrain;');
   s.fragmentShader='varying float vGrain;\n'+s.fragmentShader
    .replace('#include <map_fragment>','diffuseColor.rgb *= 1.0 + vGrain * (texture2D(map, vMapUv).r * (255.0 / 128.0) - 1.0);');
  };
  mat.needsUpdate=true;
 }
 // 기존 이동, 회전, 수명은 원래 물체가 맡고, 같은 모양끼리 한 번에 그린다.
 track(root,geo=root.geometry,color=root.material.color,shadow=root.castShadow){
  let b=this.batches.get(geo);
  if(!b){
   geo.setAttribute('stoneGrain',new THREE.Float32BufferAttribute(new Float32Array(geo.attributes.position.count).fill(1),1));
   b={geo,shadow,roots:new Set()};this.batches.set(geo,b);
  }
  root.visible=false;root.userData.tint=color;b.roots.add(root);
  return root;
 }
 update(){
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
    mesh.castShadow=b.shadow;this.scene.add(mesh);
   }
   mesh.visible=true;mesh.count=0;
   for(const root of b.roots){
    root.updateMatrixWorld();
    if(root.children.length){
     for(const part of root.children){mesh.setColorAt(mesh.count,root.userData.tint);mesh.setMatrixAt(mesh.count++,part.matrixWorld)}
    }else{mesh.setColorAt(mesh.count,root.userData.tint);mesh.setMatrixAt(mesh.count++,root.matrixWorld)}
   }
   mesh.computeBoundingSphere();
   mesh.instanceMatrix.needsUpdate=mesh.instanceColor.needsUpdate=true;
  }
 }
 clear(){
  for(const b of this.batches.values()){
   for(const root of b.roots)this.scene.remove(root);
   b.roots.clear();if(b.mesh)b.mesh.visible=false;
  }
 }
}
