// 1번 스테이지의 길: 숲 들머리 → 밤나무 빈터 → 굴 → 두꺼비 광장 → 우르소리의 방
// 길은 -z 쪽으로 뻗는다. u=-z 는 들머리에서 얼마나 걸어왔는지(미터)
import * as THREE from 'three';
import {V,smooth,clamp,rnd,X,G} from './state.js';import {T} from './fx.js';import {S} from './sound.js';import {skin} from './actor.js';
export const BR=12,BU=167,END=BU+BR;                    // 보스방 반지름과 가운데
// 무리: [누구, 몇, 크기, 모양, 몇 초 뒤]. 모양은 stage.js 의 FORM. 무리마다 서는 자리가 달라 쓰기 좋은 기술도 다르다
export const ZONES=[
 {a:13,b:28,w:5.2,n:'숲 들머리',waves:[[['mob',9,.72,'blob']],[['mob',2,1.05,'left'],['mob',3,.72,'left'],['mob',2,1.05,'right'],['mob',3,.72,'right']],[['mob',8,.72,'lanes'],['roll',2,1.05,'back']]]},
 {a:46,b:62,w:5.7,n:'밤나무 빈터',waves:[[['mob',7,.72,'front'],['burr',3,1.05,'back']],[['mob',5,.72,'blob'],['roll',2,1.05,'left'],['roll',2,1.05,'right',.7]],[['mob',4,1.05,'front'],['mob',4,.72,'blob'],['burr',3,1.05,'back']]],gift:1},
 {a:93,b:108,w:5.4,n:'박쥐 굴',waves:[[['bat',4,1,'left'],['bat',4,1,'right']],[['burr',3,1.05,'left'],['bat',5,1,'right']],[['mob',4,1.05,'front'],['bat',4,1,'back'],['roll',2,1.05,'back',.7]]]},
 {a:126,b:142,w:6,n:'두꺼비 광장',waves:[[['mob',8,.72,'front'],['toad',1,1.7,'back']],[['toad',2,1.7,'sides'],['burr',3,1.05,'back']],[['king',1,2.5,'blob'],['mob',4,.72,'front']]],gift:1}];
export const ROLLS=[64,84],FALLS=[110,123],CAVE=88,SPRING=149,DOOR=155.5;
export const cx=z=>{const u=-z;return smooth(4,14,u)*(1-smooth(138,152,u))*(2.4*Math.sin(u/15)+.9*Math.sin(u/8.3+1))};
export const hw=z=>{const u=-z;let w=2.5;for(const q of ZONES)w=Math.max(w,2.5+(q.w-2.5)*smooth(q.a-5,q.a+1,u)*(1-smooth(q.b-1,q.b+4,u)));if(u>154.6){const d=u-BU,c=Math.sqrt(Math.max(0,BR*BR-d*d));w=u<157?Math.max(2.5,c):c}return w};
export const BC=V(0,0,-BU);
// 걸을 수 있는 곳 안으로. 넘으면 참
export function lim(p,r=.4,free=false){let o=false;if(!free){if(p.z>G.hi){p.z=G.hi;o=true}if(p.z<G.lo){p.z=G.lo;o=true}}const c=cx(p.z),w=Math.max(.5,hw(p.z)-r);if(p.x<c-w){p.x=c-w;o=true}if(p.x>c+w){p.x=c+w;o=true}return o}
const C=h=>new THREE.Color(h),h1=(a,b=0)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)};
const PAL={forest:{top:C(0x5f8fd6),mid:C(0xffc99a),bot:C(0xfff0cf),fog:C(0xf0c79e),sun:C(0xffe3b8),si:3.1,hs:C(0xc6dcff),hg:C(0x7f8f55),hi:1.75,near:20,far:52},cave:{top:C(0x0b1030),mid:C(0x131a48),bot:C(0x1d2a63),fog:C(0x141b45),sun:C(0xa9c0ff),si:2.1,hs:C(0x7f95ff),hg:C(0x274a63),hi:1.75,near:15,far:40}};
export class World{
 constructor(s){this.s=s;this.k=0;this.dark=0;this.sun=new THREE.DirectionalLight(0xffffff,3);this.sun.castShadow=true;this.sun.shadow.mapSize.set(1024,1024);const c=this.sun.shadow.camera;c.left=c.bottom=-11;c.right=c.top=11;c.near=1;c.far=50;this.sun.shadow.bias=-.002;this.sun.shadow.normalBias=.04;s.add(this.sun,this.sun.target);this.hem=new THREE.HemisphereLight(0xffffff,0x888888,1.7);s.add(this.hem);this.lamp=new THREE.PointLight(0xffc27a,0,11,1.4);s.add(this.lamp);s.fog=new THREE.Fog(0xf0c79e,20,52);
  this.sky=new THREE.Mesh(new THREE.SphereGeometry(90,24,16),new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{a:{value:C(0)},b:{value:C(0)},c:{value:C(0)}},vertexShader:'varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform vec3 a,b,c;varying vec3 p;void main(){float y=p.y;vec3 k=mix(c,b,smoothstep(-.02,.16,y));k=mix(k,a,smoothstep(.12,.6,y));gl_FragColor=vec4(k,1.);\n#include <colorspace_fragment>\n}'}));s.add(this.sky);
  const tx=n=>new THREE.TextureLoader().load('assets/t_'+n+'.webp',t=>{t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.MirroredRepeatWrapping;t.anisotropy=8;t.needsUpdate=true});const tp=tx('path'),tg=tx('grass'),tc=tx('cave');
  const lam=(m,o)=>new THREE.MeshLambertMaterial({map:m,vertexColors:true,...o});this.mt={path:lam(tp,{transparent:true,depthWrite:false}),floor:lam(tc,{transparent:true,depthWrite:false}),grass:lam(tg),wall:lam(tc,{flatShading:true})};
  this.chunks=[];for(let u=-16;u<END+16;u+=12)this.chunk(u);
  this.mist()}
 add(u,o){(this.chunks.find(c=>u>=c.u&&u<c.u+12)||this.chunks.at(-1)).g.add(o);return o}
 chunk(u0){const g=new THREE.Group();this.s.add(g);this.chunks.push({u:u0,g});const cave=u0+6>CAVE,n=12;
  { // 걷는 길
   const p=[],uv=[],col=[],ix=[],K=[-1.12,-.97,-.5,0,.5,.97,1.12],A=[0,1,1,1,1,1,0];for(let i=0;i<=n;i++){const u=u0+i,z=-u,w=Math.max(hw(z),u>END?0:.01),c=cx(z);K.forEach((k,j)=>{const x=c+k*w+(Math.abs(k)>1?(h1(u,j)-.5)*.5+Math.sign(k)*.35:0);p.push(x,.02,z);uv.push(x/5.5,z/5.5);const s=1-.16*Math.abs(k);col.push(s,s,s,u>END||u<-12?0:A[j]);if(i<n&&j<6){const a=i*7+j;ix.push(a,a+1,a+7,a+1,a+8,a+7)}})}
   const m=new THREE.Mesh(geo(p,uv,col,ix,4),cave?this.mt.floor:this.mt.path);m.receiveShadow=true;m.renderOrder=0;ix.length&&g.add(m)}
  for(const sd of[-1,1]){ // 양옆 둔덕(숲)과 바위벽(굴)
   const P=cave?[[-.5,-.02],[.45,.05],[.75,1.5],[1.4,3],[2.6,4.3],[5,5],[16,5.4]]:[[-6.5,-.03],[.5,0],[1.3,.5],[2.8,.85],[6,1],[13,1.1],[26,1.2]];const p=[],uv=[],col=[],ix=[],q=P.length;
   for(let i=0;i<=n;i++){const u=u0+i,z=-u,w=u>END-.01?0:hw(z),c=cx(z),rise=cave?1:1+2.6*smooth(CAVE-12,CAVE,u);P.forEach(([o,y],j)=>{const jx=j>1?(h1(u,j*7+sd)-.5)*(cave?.7:.8):0,jy=j>1?(h1(u,j*3+sd+9)-.5)*(cave?.8:.35):0;const x=c+sd*(w+o+jx),yy=Math.max(-.03,(y+jy)*(j>1?rise:1));p.push(x,yy,z);uv.push(cave?(o+y)/4:x/6,cave?z/4:z/6);const d=cave?1.05-.17*y+(h1(u,j)-.5)*.16:j<2?.92:.74+(h1(u,j)-.5)*.1;col.push(cave?d*.92:d,cave?d*.98:d,cave?d*1.12:d,1);if(i<n&&j<q-1){const a=i*q+j;sd>0?ix.push(a,a+1,a+q,a+1,a+q+1,a+q):ix.push(a,a+q,a+1,a+1,a+q,a+q+1)}})}
   const m=new THREE.Mesh(geo(p,uv,col,ix,4),cave?this.mt.wall:this.mt.grass);m.receiveShadow=true;g.add(m)}
 }
 // 받은 3D 소품을 길가에 심는다
 dress(){const M=X.M,mat=k=>{let r;M[k].scene.traverse(o=>{if(o.isMesh)r=o});return r};const put=(k,h,list,opt={})=>{const src=mat(k);src.updateWorldMatrix(true,false);if(!src.userData.h){const b=new THREE.Box3().setFromObject(src);src.userData.h=b.max.y-b.min.y;src.userData.y=b.min.y}const mtl=new THREE.MeshLambertMaterial({map:src.material.map,...opt}),by=new Map;for(const it of list){const c=this.chunks.find(c=>it.u>=c.u&&it.u<c.u+12);if(c)(by.get(c)||by.set(c,[]).get(c)).push(it)}
   const o=new THREE.Object3D(),mx=new THREE.Matrix4();for(const[c,l]of by){const m=new THREE.InstancedMesh(src.geometry,mtl,l.length);l.forEach((it,i)=>{const s=h/src.userData.h*it.s;o.position.set(it.x,(it.y||0)-src.userData.y*s,-it.u);o.rotation.set(it.tx||0,it.r,it.tz||0);o.scale.setScalar(s);o.updateMatrix();mx.multiplyMatrices(o.matrix,src.matrixWorld);m.setMatrixAt(i,mx)});m.castShadow=!!opt.sh;m.computeBoundingSphere();c.g.add(m)}};
  const pine=[],rock=[],glow=[];
  for(let i=0,u=-15;u<CAVE-1;i++,u+=1.75)for(const sd of[-1,1]){const a=h1(i,sd),b=h1(i*3,sd+5),off=2+a*1.3;pine.push({u:u+b,x:cx(-u)+sd*(hw(-u)+off),y:.35,s:.75+b*.5,r:a*6.28});if(i%2)pine.push({u:u+a,x:cx(-u)+sd*(hw(-u)+5+b*4),y:.8,s:.95+a*.55,r:b*6.28})}
  for(let i=0,u=CAVE-3;u<END+1;i++,u+=2.6)for(const sd of[-1,1]){if(u>DOOR-3&&u<DOOR+3)continue;const a=h1(i,sd+2),b=h1(i*5,sd),w=hw(-u),x=cx(-u)+sd*(w+.75+a*.7);rock.push({u:u+b,x,y:-.1,s:.5+b*.75,r:a*6.28});if(i%2==0)glow.push([x-sd*.5,.55,-(u+b)])}
  for(let i=0;i<16;i++){const a=i/16*6.283;if(BU+Math.cos(a)*(BR+1.1)<DOOR+4)continue;rock.push({u:BU+Math.cos(a)*(BR+1.1),x:Math.sin(a)*(BR+1.1),y:-.1,s:.7+h1(i)*.7,r:h1(i,4)*6.28})}
  for(let i=0;i<9;i++){const u=-8+i*11,sd=i%2?1:-1;if(u<CAVE-6)rock.push({u,x:cx(-u)+sd*(hw(-u)+1),y:-.25,s:.32,r:i})}
  put('pine',4.6,pine,{sh:false});put('rock',3.1,rock);
  // 바위 수정의 빛은 음악 박에 맞춰 숨 쉰다
  this.gl=new THREE.Points(new THREE.BufferGeometry().setAttribute('position',new THREE.Float32BufferAttribute(glow.flat(),3)),new THREE.PointsMaterial({map:T.dot,color:0x35ffe0,size:2.6,transparent:true,opacity:.5,blending:THREE.AdditiveBlending,depthWrite:false}));this.gl.frustumCulled=false;this.s.add(this.gl);
  const tuft=new THREE.BufferGeometry();tuft.setAttribute('position',new THREE.Float32BufferAttribute([-.07,0,0,.07,0,0,.05,.42,.06,.02,0,.04,.14,0,0,.2,.3,.02,-.14,0,.02,-.02,0,0,-.18,.33,0],3));tuft.computeVertexNormals();const tm=new THREE.MeshLambertMaterial({color:0x9ccc5a,side:THREE.DoubleSide}),o=new THREE.Object3D();
  for(const c of this.chunks){if(c.u+6>CAVE)continue;const N=46,m=new THREE.InstancedMesh(tuft,tm,N);for(let i=0;i<N;i++){const u=c.u+h1(i,c.u)*12,sd=i%2?1:-1;o.position.set(cx(-u)+sd*(hw(-u)+.1+h1(i,c.u+3)*2.4),h1(i,c.u+3)*.3,-u);o.rotation.set(0,i,0);o.scale.setScalar(.8+h1(i)*.7);o.updateMatrix();m.setMatrixAt(i,o.matrix)}m.computeBoundingSphere();c.g.add(m)}
  // 돌문 둘: 굴 입구와 보스방
  this.gates=[CAVE-1,DOOR].map((u,i)=>{const g=new THREE.Group(),m=mat('gate').clone();m.geometry=mat('gate').geometry;m.material=new THREE.MeshLambertMaterial({map:mat('gate').material.map,transparent:true});const src=mat('gate');src.updateWorldMatrix(true,false);const b=new THREE.Box3().setFromObject(src),k=9.4/(b.max.x-b.min.x);src.matrixWorld.decompose(m.position,m.quaternion,m.scale);const h=new THREE.Group();h.add(m);h.scale.setScalar(k);h.position.y=-b.min.y*k-.1;g.add(h);g.position.set(cx(-u),0,-u);this.s.add(g);return{g,m,u}});
  // 약수터
  const sp=new THREE.Mesh(new THREE.CircleGeometry(1.5,32).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0x6dfbe6,transparent:true,opacity:.75,fog:false,blending:THREE.AdditiveBlending,depthWrite:false}));sp.position.set(cx(-SPRING),.05,-SPRING);this.spring=this.add(SPRING,sp);
  // 보스방 바닥 무늬
  for(const[r,w]of[[BR-1.2,.12],[BR-1.7,.05],[4.2,.08]]){const m=new THREE.Mesh(new THREE.RingGeometry(r,r+w,72).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0xb48cff,transparent:true,opacity:.5,blending:THREE.AdditiveBlending,depthWrite:false}));m.position.set(0,.04,-BU);this.add(BU,m);(this.rings||=[]).push(m)}
  this.fences=[]}
 // 빛 울타리: 무리를 다 잡아야 열린다
 fence(u){const z=-u,w=hw(z)+.9,m=new THREE.Mesh(new THREE.PlaneGeometry(w*2,2.6,1,1),new THREE.ShaderMaterial({transparent:true,depthWrite:false,side:THREE.DoubleSide,blending:THREE.AdditiveBlending,uniforms:{t:{value:0},b:{value:0},o:{value:0},w:{value:w*2}},vertexShader:'varying vec2 v;void main(){v=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',fragmentShader:'uniform float t,b,o,w;varying vec2 v;void main(){float x=v.x*w;float p=smoothstep(.42,.5,abs(fract(x*1.1)-.5));float s=smoothstep(.9,1.,sin(v.y*18.-t*4.)*.5+.5);float a=((1.-v.y)*.3+p*.75*(1.-v.y)+s*.18)*smoothstep(0.,.12,v.y);gl_FragColor=vec4(mix(vec3(1.,.72,.25),vec3(1.,.93,.6),b),a*o*(.55+.45*b));}'}));m.position.set(cx(z),1.3,z);m.renderOrder=5;this.s.add(m);const f={m,u,on:1,o:0};this.fences.push(f);return f}
 openFence(f){f.on=0}
 mist(){const N=90,g=new THREE.BufferGeometry(),p=new Float32Array(N*3),c=new Float32Array(N*3);this.mp=Array.from({length:N},(_,i)=>({x:rnd(-7,7),y:rnd(.3,7),z:rnd(-14,8),v:rnd(.4,1.2),s:rnd(0,6)}));g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('color',new THREE.BufferAttribute(c,3));this.mo=new THREE.Points(g,new THREE.PointsMaterial({map:T.dot,size:.24,vertexColors:true,transparent:true,depthWrite:false}));this.mo.frustumCulled=false;this.s.add(this.mo)}
 update(dt,t){const p=X.me?X.me.pos:V(),u=-p.z,tk=smooth(CAVE-7,CAVE+5,u);this.k+=(tk-this.k)*Math.min(1,dt*3);const k=this.k,F=PAL.forest,D=PAL.cave,un=this.sky.material.uniforms,dm=1-.72*G.dk;
  un.a.value.lerpColors(F.top,D.top,k).multiplyScalar(dm);un.b.value.lerpColors(F.mid,D.mid,k).multiplyScalar(dm);un.c.value.lerpColors(F.bot,D.bot,k).multiplyScalar(dm);const f=this.s.fog;f.color.lerpColors(F.fog,D.fog,k).multiplyScalar(dm);const boss=X.boss?8:0;f.near=F.near+(D.near-F.near)*k+boss;f.far=F.far+(D.far-F.far)*k+boss*1.6;this.sun.color.lerpColors(F.sun,D.sun,k);this.sun.intensity=(F.si+(D.si-F.si)*k)*(1-.75*G.dk);this.hem.color.lerpColors(F.hs,D.hs,k);this.hem.groundColor.lerpColors(F.hg,D.hg,k);this.hem.intensity=(F.hi+(D.hi-F.hi)*k)*(1-.62*G.dk);
  this.lamp.position.set(p.x,3.6,p.z+.2);this.lamp.intensity=k*13*(1-G.dk);this.sun.target.position.set(p.x,0,p.z);this.sun.position.set(p.x-8,17,p.z+7);this.sky.position.set(p.x,0,p.z);
  for(const c of this.chunks)c.g.visible=c.u<u+(X.boss?40:44)&&c.u+12>u-(X.boss?30:15);
  const b=S.beat(),pu=Math.exp(-b.f*3.2);this.pulse=pu;if(this.gl){this.gl.material.opacity=.3+.4*pu;this.gl.material.size=2.2+.7*pu;this.gl.visible=k>.02}
  if(this.rings)for(const r of this.rings)r.material.opacity=.25+.5*pu;
  for(let i=this.fences.length-1;i>=0;i--){const q=this.fences[i];q.o+=((q.on?1:0)-q.o)*Math.min(1,dt*(q.on?6:9));const n=q.m.material.uniforms;n.t.value=t;n.b.value=pu;n.o.value=q.o;if(!q.on&&q.o<.02){this.s.remove(q.m);this.fences.splice(i,1)}}
  if(this.gates)for(const q of this.gates){const a=u>q.u-.6?0:u>q.u-5?.45:1;q.m.material.opacity+=(a-q.m.material.opacity)*Math.min(1,dt*7);q.m.visible=q.m.material.opacity>.03&&Math.abs(u-q.u)<44;q.m.material.depthWrite=q.m.material.opacity>.9}
  if(this.spring)this.spring.material.opacity=this.spring.used?.15:.5+.3*pu;
  // 숲에서는 낙엽, 굴에서는 빛가루
  const P=this.mo.geometry.attributes.position,Q=this.mo.geometry.attributes.color;this.mp.forEach((m,i)=>{if(k<.5){m.y-=m.v*dt;m.x+=Math.sin(t*1.3+m.s)*dt*.8;if(m.y<0){m.y=7;m.x=rnd(-7,7);m.z=rnd(-14,8)}}else{m.y+=m.v*dt*.35;m.x+=Math.sin(t+m.s)*dt*.3;if(m.y>6){m.y=.2;m.x=rnd(-7,7);m.z=rnd(-14,8)}}const wz=((m.z-p.z*1)%22+22)%22;P.setXYZ(i,p.x+m.x,m.y,p.z+8-wz);const tw=.6+.4*Math.sin(t*3+m.s);k<.5?Q.setXYZ(i,.95,.42+.25*((i%3)/2),.12):Q.setXYZ(i,.25*tw,.9*tw,.8*tw)});P.needsUpdate=Q.needsUpdate=true}
 reset(){for(const f of this.fences)this.s.remove(f.m);this.fences=[];this.k=0;if(this.spring)this.spring.used=false}
}
function geo(p,uv,col,ix,cn){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setAttribute('color',new THREE.Float32BufferAttribute(col,cn));g.setIndex(ix);g.computeVertexNormals();return g}
