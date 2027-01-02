// 길가 더미: 낙엽, 눈, 재 더미를 밟고 지나가면 와르르 흩어진다. 점수나 싸움과는 상관없는 재미
import * as THREE from 'three';
import {V,rnd,X} from './state.js';import {S} from './sound.js';import {heapGeo,heapMat} from './nature.js';import {ST,ZONES,SPRING,DOOR,cx,hw} from './level.js';
// 떠다니는 것(mist)에 맞춰 색을 정한다. 스테이지의 look.heap 으로 바꿀 수 있다
const COL={leaf:['#e8792b','#f2a53a','#c9502a','#d9c04a'],snow:['#ffffff','#e6f0ff','#cfe0fb'],ember:['#7d6b78','#9c8688','#d9c0a8'],spark:['#5fae8c','#8fd0a4','#4d8f86'],fire:['#6f9a4a','#93b85a','#d8c85a'],foam:['#f2f7ff','#bfe3f2','#f3dcc0']};
const N=15;let mesh,list=[],pile=false;const batches=[];const M=new THREE.Matrix4,Q=new THREE.Quaternion,E=new THREE.Euler,C=new THREE.Color,none=new THREE.Matrix4().makeScale(0,0,0);
export function heapsReset(){for(const m of batches){m.removeFromParent();m.dispose();m.geometry.dispose();m.material.dispose()}batches.length=0;
 if(mesh){mesh.removeFromParent();mesh.dispose();mesh.geometry.dispose();if(!pile)mesh.material.dispose();mesh=null}list=[];
 const gaps=ZONES.map((z,i)=>[i?ZONES[i-1].b+2.5:4,z.a-2]).concat([[ZONES.at(-1).b+2.5,DOOR-3]]);let n=0;
 for(const[a,b]of gaps)for(let u=a;u<b;u+=2.1){n++;const r=Math.sin(n*91.7)*.5+.5,L=(ST.look[u>(ST.mid??999)?'b':'a']||ST.look.a),x=(n%2?1:-1)*(.25+r*.6)*(hw(-u)-.9);if(Math.abs(u-SPRING)<2.5||ST.heapGap&&u>ST.heapGap[0]-1&&u<ST.heapGap[1]+1||ST.jars.some(j=>Math.abs(j[0]-u)<.9))continue;list.push({p:V(cx(-u)+x,0,-u),c:L.heap||COL[L.mist]||COL.leaf,on:true})}
 // 앞뒤 더미는 한 벌씩 묶는다. 흩어지는 자리는 같다
 if(ST.heap){for(const side of ['a','b']){
  const items=list.filter(h=>(-h.p.z>(ST.mid??999)?'b':'a')==side);if(!items.length)continue;
  const {geo,mat,colors}=ST.heap(side),m=new THREE.InstancedMesh(geo,mat,items.length);m.receiveShadow=true;
  items.forEach((h,i)=>{const s=.85+(i*37%10)*.04;M.compose(h.p,Q.setFromEuler(E.set(0,i*1.9,0)),V(s,s,s));m.setMatrixAt(i,M);h.mesh=m;h.slot=i;if(colors)h.c=colors});
  batches.push(m);X.world.s.add(m)}return}
 if(ST.look.a.earth){pile=true;mesh=new THREE.InstancedMesh(heapGeo(),heapMat(),Math.max(1,list.length));mesh.frustumCulled=false;mesh.receiveShadow=true;list.forEach((h,i)=>{const s=.85+(i*37%10)*.04;M.compose(h.p,Q.setFromEuler(E.set(0,i*1.9,0)),V(s,s,s));mesh.setMatrixAt(i,M);mesh.setColorAt(i,C.set(-h.p.z>(ST.mid??999)?'#5fae9c':'#b8a48e'))});X.world.s.add(mesh);return}pile=false;
 mesh=new THREE.InstancedMesh(new THREE.TetrahedronGeometry(.2,0).scale(1,.45,1.25),new THREE.MeshLambertMaterial({flatShading:true}),Math.max(1,list.length*N));mesh.frustumCulled=false;mesh.receiveShadow=true;
 list.forEach((h,i)=>{for(let j=0;j<N;j++){const a=j*2.4,r=.17*Math.sqrt(j),s=1.25-r*.7;M.compose(V(h.p.x+Math.cos(a)*r,.05+(.62-r)*.38,h.p.z+Math.sin(a)*r),Q.setFromEuler(E.set(Math.sin(j*7+i),j*1.9+i,Math.cos(j*5))),V(s,s,s));mesh.setMatrixAt(i*N+j,M);mesh.setColorAt(i*N+j,C.set(h.c[(j+i)%h.c.length]))}});X.world.s.add(mesh)}
export function heapsTick(){const m=X.me;if(!m||m.y>.9)return;for(let i=0;i<list.length;i++){const h=list[i];if(!h.on||Math.abs(h.p.z-m.pos.z)>1||Math.hypot(h.p.x-m.pos.x,h.p.z-m.pos.z)>.85)continue;h.on=false;const o=h.mesh||mesh;if(h.mesh||pile)o.setMatrixAt(h.slot??i,none);else for(let j=0;j<N;j++)o.setMatrixAt(i*N+j,none);o.instanceMatrix.needsUpdate=true;S.heap();
  for(let j=0;j<16;j++){const a=rnd(0,6.283),q=rnd(1,4);X.fx.p(h.p.x,rnd(.1,.5),h.p.z,Math.cos(a)*q+m.v.x*.45,rnd(2,5.5),Math.sin(a)*q+m.v.z*.45,rnd(.6,1.1),rnd(.3,.55),h.c[j%h.c.length],7,2.2,.6)}}}
