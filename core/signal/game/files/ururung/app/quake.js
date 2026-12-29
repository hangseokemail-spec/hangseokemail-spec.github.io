// 땅이 쩌저적 갈라지는 효과. 곧게 꺾인 틈이 가운데에서 바깥으로 뻗어 땅을 조각내고, 깨진 땅 조각이 들렸다가 가라앉는다
import * as THREE from 'three';
const rng=s=>()=>{s=(Math.imul(s,1664525)+1013904223)>>>0;return s/4294967296};
// 깨진 땅 한 장(art/quake.py): 빨강 틈까지의 거리, 초록 틈의 굵기, 파랑 조각의 높낮이. 틈은 곧은 선이 꺾여 이어지고 서로 만나 땅 조각을 닫는다
const pic=new THREE.TextureLoader().load('assets/x_quake.webp',t=>{t.needsUpdate=true});pic.anisotropy=4;
let PL;const plate=()=>PL||=new THREE.CircleGeometry(1,36).rotateX(-Math.PI/2);
const mat=o=>new THREE.ShaderMaterial({...o,transparent:true,depthWrite:false,side:THREE.DoubleSide,uniforms:{q:{value:pic},g:{value:0},o:{value:1},hot:{value:0},w:{value:1},wall:{value:new THREE.Color('#7a5232')}},
 vertexShader:'varying vec2 p,far;void main(){p=position.xz;vec4 w=modelMatrix*vec4(position,1.);vec2 f=normalize(w.xz-cameraPosition.xz);mat3 m=mat3(modelMatrix);far=normalize(vec2(dot(m[0].xz,f),dot(m[2].xz,f)));gl_Position=projectionMatrix*viewMatrix*w;}',
 // w: 넓게 깨질 때도 틈의 굵기는 비슷하게(그대로 키우면 벽이 굵은 뿌리처럼 보인다). gap: 틈 안이면 0보다 크다. 화면 안쪽으로 조금씩 옮겨 보아 먼저 닿는 벽이 있으면 흙 단면, 없으면 깊은 바닥이다
 fragmentShader:`uniform sampler2D q;uniform float g,o,hot,w;uniform vec3 wall;varying vec2 p,far;
float gap(vec2 a,out vec3 t){t=texture2D(q,a*.5+.5).rgb;float d=length(a),k=min(1.,g*1.15)-d+(t.b-.5)*.16;return .066*w*(t.g*1.3)*pow(max(0.,1.-d*.96),.62)*smoothstep(0.,.10,k)-t.r*.16;}
void main(){vec3 t,n;float e=gap(p,t),d=length(p),aa=length(fwidth(p))*.55+1e-5,in0=smoothstep(-aa,aa,e);
 float hit=1.,e0=max(e,0.);for(int i=1;i<=5;i++){float s=float(i)/5.,e1=gap(p+far*.062*w*s*(1.-d*.6),n);if(e1<0.){hit=s-.2*e1/(e1-e0);break;}e0=e1;}
 vec3 deep=mix(vec3(.012,.008,.007),vec3(3.,1.35,.30),hot*smoothstep(.012,.034,e/w));
 vec3 inside=mix(mix(wall*1.45,wall*.42,smoothstep(.1,.75,hit)),deep,smoothstep(.62,1.,hit));
 float live=smoothstep(0.,.12,min(1.,g*1.15)-d)*smoothstep(1.,.62,d);
 float lipN=smoothstep(-.016,-.002,e/w)*step(0.,gap(p+far*.020*w,n))*live,lipF=smoothstep(-.016,-.002,e/w)*step(0.,gap(p-far*.020*w,n))*live;
 float ti=(t.b-.5)*live;vec3 top=ti>0.?wall*1.9:vec3(.03,.02,.015);float ta=abs(ti)*.42;
 top=mix(top,wall*2.5,lipN);ta=max(ta,lipN*.72);top=mix(top,vec3(.03,.02,.015),lipF*(1.-lipN));ta=max(ta,lipF*.5);
 float al=mix(ta,1.,in0);if(al<.01)discard;gl_FragColor=vec4(mix(top,inside,in0),al*o);
 #include <tonemapping_fragment>
 #include <colorspace_fragment>
}`});
// 들린 땅 조각: 위가 평평하고 밑이 좁은 납작한 돌판. 안쪽 모서리가 기준이라 바깥이 들린다
let SL;const slab=()=>{if(SL)return SL;const R=rng(77),n=6,t=[],b=[],P=[];for(let i=0;i<n;i++){const a=i/n*6.283,r=.8+R()*.35;t.push([Math.sin(a)*r,.16+R()*.05,Math.cos(a)*r*.8]);b.push([Math.sin(a)*r*.72,-.34,Math.cos(a)*r*.55])}
 const T=(...q)=>{for(const p of q)P.push(...p)};for(let i=0;i<n;i++){const j=(i+1)%n;T([0,.2,0],t[i],t[j]);T(t[i],b[i],t[j]);T(t[j],b[i],b[j])}
 SL=new THREE.BufferGeometry();SL.setAttribute('position',new THREE.Float32BufferAttribute(P,3));SL.computeVertexNormals();return SL};
const rnd=(a,b)=>a+Math.random()*(b-a);
// lv 1~4: 셀수록 조각이 많고 높이 들린다. life 는 남아 있는 시간
export function quake(fx,o,pos,r,lv=1,life=1.5){const a=rnd(0,6.28);
 {const key='quake',m=fx.pool[key]?.pop()||new THREE.Mesh(plate(),mat(o));m.userData.k=key;m.renderOrder=5;m.frustumCulled=false;fx.s.add(m);m.visible=true;m.position.set(pos.x,.052,pos.z);m.rotation.y=a;m.scale.setScalar(r);m.material.uniforms.w.value=Math.min(1,3/r);m.material.uniforms.wall.value.set(fx.leafy?'#7a5232':'#6b6672');
  const u=m.material.uniforms,upd=(m,t)=>{const s=t*life;u.g.value=s<.05?.28:s<.11?.5:s<.17?.74:s<.24?.9:1;u.hot.value=Math.max(0,1-s/.2);u.o.value=Math.min(1,(1-t)*3)};
  const e={m,t:0,life,upd};upd(m,0);fx.live.push(e)}
 const n=4+lv*2;for(let i=0;i<n;i++){const q=(i+rnd(-.3,.3))/n*6.283,d=r*(i%2?rnd(.5,.66):rnd(.26,.36)),s=(.16+.07*lv)*rnd(.75,1.25)*(i%2?.8:1.1),up=(.1+.05*lv)*rnd(.7,1.3),tilt=rnd(.35,.7)*(i%2?.8:1.15),at=d/r*.12,yaw=rnd(-.35,.35);
  const m=fx.pool.slab?.pop()||new THREE.Object3D();m.userData.k='slab';fx.s.add(m);fx.stones.track(m,slab(),new THREE.Color(i%3?'#a08c76':'#b9aa98'),true);m.rotation.order='YXZ';
  const upd=(m,t)=>{const c=t*life-at,k=c<=0?0:c<.07?c/.07:1,hop=c>0&&c<.34?Math.sin(c/.34*Math.PI)*up*1.5:0,sink=t>.72?(t-.72)/.28:0;m.position.set(pos.x+Math.sin(q)*d,k?up*.55+hop-sink*(up+s*.6):-s*2,pos.z+Math.cos(q)*d);m.rotation.set(-tilt*k*(1-sink*.6)+(hop?hop*.8:0),q+yaw,0);m.scale.setScalar(Math.max(.01,s))};
  const e={m,t:0,life:life*.92,upd,sim:true};upd(m,0);fx.live.push(e)}}
