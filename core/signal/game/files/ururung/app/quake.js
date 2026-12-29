// 땅이 쩌저적 갈라지는 효과. 틈은 가운데에서 바깥으로 자라고, 깨진 땅 조각이 들렸다가 가라앉는다
import * as THREE from 'three';
const rng=s=>()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296};
// 틈 하나를 띠로 만든다. d 는 자라는 차례(0 가운데, 1 끝), e 는 띠의 어느 쪽 가장자리인지
function crackGeo(seed){const R=rng(seed),P=[],D=[],S=[],I=[];
 const line=(x,z,a,len,w,d0,d1,fork)=>{const n=Math.max(3,Math.round(len*8)),st=len/n,tw=R()<.5?-1:1;a-=tw*.27;let i0=-1;
  for(let i=0;i<=n;i++){const u=i/n,ww=w*Math.pow(1-u,.75)*(.75+.5*R())+.0015,nx=Math.cos(a),nz=-Math.sin(a),k=P.length/3;
   for(const s of[-1,1]){P.push(x+nx*ww*s,0,z+nz*ww*s);D.push(d0+(d1-d0)*u);S.push(nx*s,nz*s,s)}
   if(i0>=0)I.push(i0,k,i0+1,i0+1,k,k+1);i0=k;
   if(fork&&i>1&&i<n-1&&R()<.34)line(x,z,a+(R()<.5?-1:1)*(.55+R()*.5),len*(1-u)*(.35+R()*.4),ww*.62,d0+(d1-d0)*u,Math.min(1,d0+(d1-d0)*u+.4),fork-1);
   a+=(i%2?1:-1)*(.35+R()*.75)*tw;x+=Math.sin(a)*st;z+=Math.cos(a)*st}};
 const n=8;for(let i=0;i<n;i++){const a=(i+R()*.7)/n*6.283,L=.72+R()*.28;line(Math.sin(a)*.02,Math.cos(a)*.02,a,L,.05+R()*.02,0,L,2)}
 // 가운데는 별처럼 이어 붙인다
 const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('d',new THREE.Float32BufferAttribute(D,1));g.setAttribute('sd',new THREE.Float32BufferAttribute(S,3));g.setIndex(I);g.computeBoundingSphere();return g}
const GEO=[],geo=i=>GEO[i]||=crackGeo(911+i*37);
const mat=o=>new THREE.ShaderMaterial({...o,transparent:true,depthWrite:false,side:THREE.DoubleSide,uniforms:{g:{value:0},o:{value:1},hot:{value:0},wall:{value:new THREE.Color('#7a5232')}},
 vertexShader:'attribute float d;attribute vec3 sd;varying float vd,vs,vz;void main(){vd=d;vs=sd.z;vz=normalize(mat3(modelMatrix)*vec3(sd.x,0.,sd.y)).z;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
 // 카메라에서 먼 쪽 벽은 흙빛으로 보이고, 가까운 쪽은 깊은 그늘. 막 갈라질 때만 속이 달아오른다
 fragmentShader:'uniform float g,o,hot;uniform vec3 wall;varying float vd,vs,vz;void main(){if(vd>g)discard;float e=abs(vs);float w=smoothstep(.12,.5,-vz)*smoothstep(.15,.4,e);vec3 c=mix(vec3(.020,.012,.010),wall*.55,w);float tip=smoothstep(g-.22,g,vd)*step(g,.999);c=mix(c,mix(vec3(.95,.20,.02),vec3(3.2,2.,.75),1.-smoothstep(.05,.7,e)),clamp(hot*(1.-smoothstep(.15,.95,e))+tip*.55*step(.01,hot),0.,1.));float lip=smoothstep(.80,.92,e);c=mix(c,vz<0.?wall*1.75:wall*.35,lip*(1.-hot*.6));gl_FragColor=vec4(c,o);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}'});
// 들린 땅 조각: 위가 평평하고 밑이 좁은 납작한 돌판. 안쪽 모서리가 기준이라 바깥이 들린다
let SL;const slab=()=>{if(SL)return SL;const R=rng(77),n=6,t=[],b=[],P=[];for(let i=0;i<n;i++){const a=i/n*6.283,r=.8+R()*.35;t.push([Math.sin(a)*r,.16+R()*.05,Math.cos(a)*r*.8]);b.push([Math.sin(a)*r*.72,-.34,Math.cos(a)*r*.55])}
 const T=(...q)=>{for(const p of q)P.push(...p)};for(let i=0;i<n;i++){const j=(i+1)%n;T([0,.2,0],t[i],t[j]);T(t[i],b[i],t[j]);T(t[j],b[i],b[j])}
 SL=new THREE.BufferGeometry();SL.setAttribute('position',new THREE.Float32BufferAttribute(P,3));SL.computeVertexNormals();return SL};
const rnd=(a,b)=>a+Math.random()*(b-a);
// lv 1~4: 셀수록 조각이 많고 높이 들린다. life 는 남아 있는 시간
export function quake(fx,o,pos,r,lv=1,life=1.5){const v=Math.random()*3|0,a=rnd(0,6.28);
 {const key='quake'+v,m=fx.pool[key]?.pop()||new THREE.Mesh(geo(v),mat(o));m.userData.k=key;m.renderOrder=5;m.frustumCulled=false;fx.s.add(m);m.visible=true;m.position.set(pos.x,.052,pos.z);m.rotation.y=a;m.scale.setScalar(r);m.material.uniforms.wall.value.set(fx.leafy?'#7a5232':'#6b6672');
  const u=m.material.uniforms,upd=(m,t)=>{const s=t*life;u.g.value=s<.05?.28:s<.11?.5:s<.17?.74:s<.24?.9:1;u.hot.value=Math.max(0,1-s/.24);u.o.value=Math.min(1,(1-t)*3)};
  const e={m,t:0,life,upd};upd(m,0);fx.live.push(e)}
 const n=4+lv*2;for(let i=0;i<n;i++){const q=(i+rnd(-.3,.3))/n*6.283,d=r*(i%2?rnd(.5,.66):rnd(.26,.36)),s=(.16+.07*lv)*rnd(.75,1.25)*(i%2?.8:1.1),up=(.1+.05*lv)*rnd(.7,1.3),tilt=rnd(.35,.7)*(i%2?.8:1.15),at=d/r*.12,yaw=rnd(-.35,.35);
  const m=fx.pool.slab?.pop()||new THREE.Object3D();m.userData.k='slab';fx.s.add(m);fx.stones.track(m,slab(),new THREE.Color(i%3?'#a08c76':'#b9aa98'),true);m.rotation.order='YXZ';
  const upd=(m,t)=>{const c=t*life-at,k=c<=0?0:c<.07?c/.07:1,hop=c>0&&c<.34?Math.sin(c/.34*Math.PI)*up*1.5:0,sink=t>.72?(t-.72)/.28:0;m.position.set(pos.x+Math.sin(q)*d,k?up*.55+hop-sink*(up+s*.6):-s*2,pos.z+Math.cos(q)*d);m.rotation.set(-tilt*k*(1-sink*.6)+(hop?hop*.8:0),q+yaw,0);m.scale.setScalar(Math.max(.01,s))};
  const e={m,t:0,life:life*.92,upd,sim:true};upd(m,0);fx.live.push(e)}}
