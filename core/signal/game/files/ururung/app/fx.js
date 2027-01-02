// 이펙트: 입자, 베기 궤적, 고리, 돌조각, 위험 표시
import * as THREE from 'three';
import {X} from './state.js';import {Stones,stoneColors} from './stone.js';import {quake} from './quake.js';
const tex=(w,h,f)=>{const c=document.createElement('canvas');c.width=w;c.height=h;f(c.getContext('2d'),w,h);const t=new THREE.CanvasTexture(c);t.colorSpace=THREE.SRGBColorSpace;return t};
// 붓 자국, 갈라진 흙, 빛기둥 그림(만드는 코드 art/fxtex.py). 읽기 전에는 빈 그림이라 아무것도 그리지 않는다
const pic=(n,rep)=>{const t=new THREE.TextureLoader().load('assets/'+n+'.webp',t=>{t.needsUpdate=true});t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=4;if(rep)t.wrapS=THREE.RepeatWrapping;return t};
export const T={
 dot:tex(64,64,(g)=>{const r=g.createRadialGradient(32,32,0,32,32,32);r.addColorStop(0,'#fff');r.addColorStop(.25,'rgba(255,255,255,.85)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,64,64)}),
 rim:tex(128,128,(g)=>{const r=g.createRadialGradient(64,64,0,64,64,63);r.addColorStop(0,'rgba(255,255,255,.06)');r.addColorStop(.55,'rgba(255,255,255,.1)');r.addColorStop(.88,'rgba(255,255,255,.85)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,0,128,128)}),
 star:tex(128,128,(g)=>{g.translate(64,64);for(let i=0;i<8;i++){g.rotate(Math.PI/4);const L=i%2?36:62,r=g.createLinearGradient(0,0,L,0);r.addColorStop(0,'#fff');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.beginPath();g.moveTo(0,-7);g.lineTo(L,0);g.lineTo(0,7);g.fill()}}),
 arc:pic('x_arc'),
 ring:pic('x_ring',1),
 moon:pic('x_moon'),
 flower:tex(256,256,(g)=>{g.translate(128,128);for(let k=0;k<2;k++)for(let i=0;i<8;i++){g.save();g.rotate(i/8*6.283+k*.39);const r=g.createLinearGradient(0,0,k?74:118,0);r.addColorStop(0,'rgba(255,255,255,.15)');r.addColorStop(.75,'rgba(255,255,255,.9)');r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.beginPath();g.moveTo(8,0);g.quadraticCurveTo(k?40:70,k?-20:-34,k?74:118,0);g.quadraticCurveTo(k?40:70,k?20:34,8,0);g.fill();g.restore()}}),
 streak:tex(256,32,(g,w,h)=>{for(let y=0;y<h;y++){const v=1-Math.abs(y/h*2-1);const r=g.createLinearGradient(0,0,w,0);r.addColorStop(0,'rgba(255,255,255,0)');r.addColorStop(.85,`rgba(255,255,255,${v**1.6})`);r.addColorStop(1,'rgba(255,255,255,0)');g.fillStyle=r;g.fillRect(0,y,w,1)}}),
 crack:pic('x_crack'),pil:pic('x_pil',1),leaf:pic('x_leaf'),dust:pic('x_dust'),
};
export const behindHero={stencilWrite:true,stencilFunc:THREE.NotEqualStencilFunc,stencilFuncMask:1,stencilRef:1,stencilWriteMask:0};
const bl=(m,c)=>{m.blending=/^#f{3,6}$/i.test(c)?THREE.AdditiveBlending:THREE.NormalBlending};
export const shardGeo=(R=1,D=0)=>{const g=new THREE.DodecahedronGeometry(R,D),p=g.attributes.position,h=(x,y,z,k)=>{const v=Math.sin(Math.round(x*50)*1.7+Math.round(y*50)*3.1+Math.round(z*50)*5.3+k)*4375.5;return v-Math.floor(v)};for(let i=0;i<p.count;i++){const x=p.getX(i),y=p.getY(i),z=p.getZ(i),k=D?.84+.3*h(x,y,z,1):.72+.5*h(x,y,z,1);p.setXYZ(i,x*k*1.18,y*k*.78,z*k*(.86+.3*h(x,y,z,4)))}g.computeVertexNormals();return g};
const WHITE=new THREE.Color('#fff');
// 보스 등장, 땅 울림, 가온의 내려찍기, 낙석이 쓰는 돌빛.
const groundStone=new Set(['#8d8a82','#9a8f86','#a59b90','#9c90a4','#a5958a']);
const rnd=(a,b)=>a+Math.random()*(b-a), add={...behindHero,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,side:THREE.DoubleSide,forceSinglePass:true};
// 부채꼴 고리(베기 궤적)
function arcGeo(r0,r1,ang,n=28){const p=[],u=[],ix=[];for(let i=0;i<=n;i++){const a=(i/n-.5)*ang,s=Math.sin(a),c=Math.cos(a);p.push(s*r0,0,c*r0,s*r1,0,c*r1);u.push(i/n,1,i/n,0);if(i<n){const k=i*2;ix.push(k,k+1,k+2,k+1,k+3,k+2)}}const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(u,2));g.setIndex(ix);return g}
// 불투명 물체의 깊이 검사를 통과한 영웅만 첫 비트에 남긴다.
// 영웅(1)이나 수정(4) 앞에서 뒤늦게 깊이를 쓰는 물체는 해당 표시를 지운다.
export const coverHero={stencilWrite:true,stencilWriteMask:1|4,stencilZPass:THREE.ZeroStencilOp};
// 몸은 상자로 후보만 고르고, 고리는 예전처럼 12개 광선으로 판단한다.
const BODY_POINTS=20,ON_POINTS=9,OFF_POINTS=5; // 45%, 25%
function coverProbe(hero,positions){
 const rays=[],bones=hero.bones,seen={body:0,ring:0};
 function row(name,r,y=0,n=3){
  for(let i=0;i<n;i++)rays.push({bone:bones[name],x:r*(2*i/(n-1)-1),y,ray:new THREE.Ray(),hit:false});
 }
 row('Head',.17,.14,4);row('Head',.15,.32,4);row('neck',.15);row('Spine01',.16);row('Spine02',.17);row('Hips',.15);
 // 몸이 보이더라도 고리만 가려지는 경우를 따로 센다.
 for(let i=0;i<12;i++){
  const a=i*Math.PI/6;
  rays.push({offset:new THREE.Vector3(.64*Math.cos(a),.055,.64*Math.sin(a)),ray:new THREE.Ray(),hit:false});
 }
 const box=new THREE.Box3(),path=new THREE.Box3(),sphere=new THREE.Sphere(),mx=new THREE.Matrix4(),right=new THREE.Vector3(),up=new THREE.Vector3();
 let cam;
 function test(g,m,bend=false){
  if(!g.boundingBox)g.computeBoundingBox();
  box.copy(g.boundingBox);
  // 셰이더에서 앞쪽으로 휘어지는 꼬리와 다리도 검사 범위에 포함한다.
  if(bend)box.max.z+=box.max.y;
  box.applyMatrix4(m);
  if(box.max.y<.45||!path.intersectsBox(box))return;
  // 길 양쪽 둔덕은 낮은 면이 길 한가운데까지 이어져 상자가 주인공을 통째로 감싼다.
  if(box.max.y<1.6&&box.max.x-box.min.x>16)return;
  for(const q of rays)if(!q.hit&&q.ray.intersectsBox(box)){
   q.hit=true;
   if(q.offset)seen.ring++;
   else seen.body++;
  }
 }
 function visit(o){
  if(!o.visible||o===hero.g||seen.body>=ON_POINTS&&seen.ring>=3)return;
  if(o.isMesh&&o.material.depthWrite&&o.material.visible&&o.layers.test(cam.layers)){
   if(o.isInstancedMesh){
    // 움직이는 돌처럼 묶음 범위를 갱신하지 않는 물체는 개별 검사한다.
    if(o.frustumCulled&&o.boundingSphere&&!path.intersectsSphere(sphere.copy(o.boundingSphere).applyMatrix4(o.matrixWorld)))return;
    for(let i=0;i<o.count&&(seen.body<ON_POINTS||seen.ring<3);i++){
     o.getMatrixAt(i,mx);
     if(mx.elements[0]||mx.elements[1]||mx.elements[2])test(o.geometry,mx.premultiply(o.matrixWorld));
    }
   }else{
    const key=o.material.customProgramCacheKey!==THREE.Material.prototype.customProgramCacheKey&&o.material.customProgramCacheKey();
    test(o.geometry,o.matrixWorld,key==='foxtail'||key==='tentleg');
   }
  }
  for(const child of o.children)visit(child);
 }
 return (scene,camera)=>{
  cam=camera;seen.body=seen.ring=0;
  right.setFromMatrixColumn(cam.matrixWorld,0);up.setFromMatrixColumn(cam.matrixWorld,1);
  path.makeEmpty().expandByPoint(cam.position);
  let i=0;
  for(const q of rays){
   q.hit=false;
   const r=q.ray;
   if(q.offset)r.origin.copy(hero.pos).add(q.offset);
   else{
    r.origin.setFromMatrixPosition(q.bone.matrixWorld).addScaledVector(right,q.x).addScaledVector(up,q.y);
    r.origin.toArray(positions.array,i++*3);
   }
   r.direction.subVectors(cam.position,r.origin).normalize();
   if(q.offset)r.origin.addScaledVector(r.direction,.895/Math.max(.1,r.direction.y));
   path.expandByPoint(r.origin);
  }
  visit(scene);
  return seen;
 };
}

// 움직이는 몸의 외곽만 찾는 흑백 그림. 세 영웅이 한 장을 돌려 쓴다.
const maskMap=new THREE.WebGLRenderTarget(256,256,{depthBuffer:false});
const maskScene=new THREE.Scene(),maskCam=new THREE.PerspectiveCamera();
maskScene.background=new THREE.Color(0);
maskCam.matrixWorldAutoUpdate=false;
const white=new THREE.MeshBasicMaterial({fog:false,depthTest:false,depthWrite:false});
const center=new THREE.Vector3(),screen=new THREE.Vector2();
// 실제 몸 안이고(흰 마스크) 영웅이 보이지 않는(스텐실 1 없음) 점만 센다.
// 한 묶음이 끝나기 전에는 다음 질의를 보내지 않는다.
function bodyQueries(hero,frame){
 const g=new THREE.BufferGeometry(),positions=new THREE.BufferAttribute(new Float32Array(BODY_POINTS*3),3);
 g.setAttribute('position',positions);
 const mat=new THREE.ShaderMaterial({
  transparent:true,colorWrite:false,depthTest:false,depthWrite:false,
  stencilWrite:true,stencilFunc:THREE.EqualStencilFunc,stencilFuncMask:1,stencilRef:0,stencilWriteMask:0,
  uniforms:{sil:{value:maskMap.texture},frame:{value:frame}},
  vertexShader:`void main(){
   gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);
   gl_PointSize=1.;
  }`,
  fragmentShader:`uniform sampler2D sil;
   uniform vec4 frame;
   void main(){
    vec2 uv=(gl_FragCoord.xy-frame.xy)*frame.z+.5;
    if(texture2D(sil,uv).r<.75)discard;
    gl_FragColor=vec4(0.);
   }`
 });
 const points=new THREE.Points(g,Array(BODY_POINTS).fill(mat)),queries=[];
 for(let i=0;i<BODY_POINTS;i++)g.addGroup(i,1,i);
 points.frustumCulled=false;points.visible=false;points.renderOrder=11.5;hero.g.add(points);
 let gl,pending=false;
 points.onBeforeRender=(rn,s,c,geo,m,group)=>{
  if(!gl){
   gl=rn.getContext();
   gl.canvas.addEventListener('webglcontextrestored',()=>{queries.length=0;pending=false});
  }
  gl.beginQuery(gl.ANY_SAMPLES_PASSED,queries[group.start]??=gl.createQuery());
 };
 points.onAfterRender=()=>gl.endQuery(gl.ANY_SAMPLES_PASSED);
 return {
  probe:coverProbe(hero,positions),
  reset(){points.visible=pending=false},
  start(){
   if(pending)return false;
   positions.needsUpdate=true;
   return points.visible=pending=true;
  },
  poll(){
   points.visible=false;
   if(!pending||queries.length<BODY_POINTS)return;
   for(let i=BODY_POINTS-1;i>=0;i--)if(!gl.getQueryParameter(queries[i],gl.QUERY_RESULT_AVAILABLE))return;
   pending=false;
   let n=0;
   for(const q of queries)if(gl.getQueryParameter(q,gl.QUERY_RESULT))n++;
   return n;
  }
 };
}
export function heroMask(hero){
 const root=hero.g,color=hero.H.g||hero.H.c,parts=[];
 let body;
 root.traverse(o=>{
  if(!o.isMesh||o.material.transparent)return;
  if(o.isSkinnedMesh)body=o;
  Object.assign(o.material,{stencilRef:1,stencilWriteMask:1|4,stencilZPass:THREE.ReplaceStencilOp});
  parts.push(o);
 });
 // 그리기 버퍼 속 중심, 한 변의 역수, CSS 한 화소의 길이.
 const frame=new THREE.Vector4(),opacity={value:0};
 const checks=bodyQueries(hero,frame);
 // 같은 셰이더로 가린 쪽은 채우고 보이는 쪽은 선만 잇는다. 수정(4)은 두 번 다 제외한다.
 const layer=fill=>new THREE.SkinnedMesh(body.geometry,new THREE.ShaderMaterial({
  transparent:true,depthWrite:false,depthFunc:fill?THREE.GreaterDepth:THREE.LessEqualDepth,
  stencilWrite:true,stencilFunc:THREE.EqualStencilFunc,stencilRef:fill?0:1,stencilFuncMask:1|2|4,
  stencilWriteMask:2,stencilZPass:THREE.InvertStencilOp,
  uniforms:{tint:{value:new THREE.Color(color)},sil:{value:maskMap.texture},frame:{value:frame},opacity,fill:{value:fill}},
  vertexShader:`#include <skinning_pars_vertex>
   varying float height;
   void main(){
    #include <skinbase_vertex>
    #include <begin_vertex>
    #include <skinning_vertex>
    height=(modelMatrix*vec4(transformed,1.)).y;
    #include <project_vertex>
   }`,
  fragmentShader:`uniform vec3 tint;
   uniform sampler2D sil;
   uniform vec4 frame;
   uniform float opacity,fill;
   varying float height;
   float edge(vec2 uv,float r){
    vec2 a=vec2(r,0.),b=vec2(r*.7071);
    float m=min(texture2D(sil,uv+a).r,texture2D(sil,uv-a).r);
    m=min(m,min(texture2D(sil,uv+a.yx).r,texture2D(sil,uv-a.yx).r));
    m=min(m,min(texture2D(sil,uv+b).r,texture2D(sil,uv-b).r));
    b.x=-b.x;
    return 1.-min(m,min(texture2D(sil,uv+b).r,texture2D(sil,uv-b).r));
   }
   void main(){
    if(height<=.35)discard;
    vec2 uv=(gl_FragCoord.xy-frame.xy)*frame.z+.5;
    // 몸의 실루엣 안에서 바깥부터 짙은 선 1px, 크림색 2px, 안쪽 선 .75px.
    float cream=edge(uv,3.*frame.w),line=edge(uv,3.75*frame.w);
    float outer=edge(uv,frame.w);
    gl_FragColor=vec4(tint,.65*fill);
    #include <colorspace_fragment>
    gl_FragColor=mix(gl_FragColor,vec4(.105,.13,.15,.88),line);
    gl_FragColor=mix(gl_FragColor,vec4(1.,.957,.839,.98),cream);
    gl_FragColor=mix(gl_FragColor,vec4(.07,.09,.12,1.),outer);
    gl_FragColor.a*=opacity*smoothstep(.35,.6,height);
   }`
 }));
 // 모두 같은 뼈를 쓰되 10번의 그림자가 복제하는 body 바깥에 둔다.
 const stamp=new THREE.SkinnedMesh(body.geometry,white),shade=layer(1),outline=layer(0);
 for(const o of [stamp,shade,outline]){
  o.bind(body.skeleton,body.bindMatrix);
  o.onBeforeRender=()=>{o.matrixWorld.copy(body.matrixWorld);o.bindMatrixInverse.copy(body.bindMatrixInverse)};
  o.frustumCulled=false;o.visible=false;
 }
 shade.renderOrder=outline.renderOrder=12;root.add(shade,outline);maskScene.add(stamp);
 let last=0,next=0,show=false,ring=false,ringFade=0,since=-1,sent=0,hold=0,warmed=false;
 function reset(){
  checks.reset();since=-1;last=next=hold=opacity.value=ringFade=0;
  ring=show=shade.visible=outline.visible=stamp.visible=false;
 }
 return {
  set(on){
   for(const o of parts){o.material.stencilWrite=on;o.renderOrder=on?10:0}
   reset();
  },
  draw(rn,scene,cam,warm,demo){
   if(warmed&&!warm)reset();
   warmed=warm;
   if(!root.visible||demo){reset();return 0}
   const now=performance.now(),dt=Math.min(50,now-last);
   if(now-last>150){checks.reset();since=-1}
   last=now;
   const hits=checks.poll();
   if(hits!==undefined){
    if(hits<OFF_POINTS)show=false;
    if(hits<ON_POINTS)since=-1;
    else if(since<0)since=sent;
    else if(sent-since>150&&!show){show=true;hold=now+300}
   }
   let query=false;
   if(warm||now>=next){
    const n=checks.probe(scene,cam);
    // 상자만으로도 기준에 못 미치면 늦게 오는 이전 결과도 버린다.
    if(!warm&&n.body<(show?OFF_POINTS:ON_POINTS)){
     checks.reset();since=-1;show=false;
    }else if(checks.start()){sent=now;query=true}
    if(show||n.ring>=3)ring=true;else if(n.ring<2)ring=false;
    next=now+32;
   }
   // 한 번 켜지면 0.3초는 지켜 깜빡이지 않게 한다.
   const lit=show||now<hold;
   opacity.value=warm?1:THREE.MathUtils.clamp(opacity.value+(lit?dt:-dt)/100,0,1);
   ringFade=warm?1:THREE.MathUtils.clamp(ringFade+(lit||ring?dt/75:-dt/125),0,1);
   shade.visible=outline.visible=opacity.value>0;
   if(!shade.visible&&!query)return ringFade;
   rn.getDrawingBufferSize(screen);
   center.setFromMatrixPosition(hero.bones.Spine01.matrixWorld).applyMatrix4(cam.matrixWorldInverse);
   const span=3.8*cam.projectionMatrix.elements[5]*screen.y/(2*Math.max(1,-center.z));
   center.applyMatrix4(cam.projectionMatrix);
   frame.set((center.x+1)*screen.x*.5,(center.y+1)*screen.y*.5,1/span,rn.getPixelRatio()/span);
   const x=screen.x/span,y=screen.y/span;
   maskCam.matrixWorld.copy(cam.matrixWorld);maskCam.matrixWorldInverse.copy(cam.matrixWorldInverse);
   maskCam.projectionMatrix.set(x,0,0,-x*center.x,0,y,0,-y*center.y,0,0,1,0,0,0,0,1).multiply(cam.projectionMatrix);
   const previous=rn.getRenderTarget();
   // 앞 화면의 그림자를 그리며 이미 올린 뼈를 그대로 쓰지 않게, 지금 자세를 다시 올린다.
   body.skeleton.update();
   stamp.visible=true;
   try{rn.setRenderTarget(maskMap);rn.render(maskScene,maskCam)}
   finally{rn.setRenderTarget(previous);stamp.visible=false}
   return ringFade;
  }
 };
}
// 원과 길은 6, 부채는 7. 둘이 섞여도 같은 자리는 한 번만 칠한다.
const WARN_MAX=24;
const fanReach=(s,c)=>s>=.497571?1:Math.max(0,s*.497571+Math.abs(c)*.867424);
const warnVertex=`
 #include <fog_pars_vertex>
 varying vec2 ground;
 void main(){
  vec4 world=modelMatrix*vec4(position,1.);
  ground=world.xz;
  vec4 mvPosition=viewMatrix*world;
  gl_Position=projectionMatrix*mvPosition;
  #include <fog_vertex>
 }`;
const warnFragment=`
 #include <fog_pars_fragment>
 varying vec2 ground;
 uniform int count;
 uniform float many,border;
 uniform bool fans;
 uniform vec4 shape[${WARN_MAX}],motion[${WARN_MAX}],ink[${WARN_MAX}];
 void main(){
  float edge=-1.,front=0.,fill=0.,soonFill=0.,bright=0.,pulse=0.,span=1.,progress=-1.;
  vec3 color=vec3(0.);
  bool fan=false;
  float aa=clamp(.45*length(fwidth(ground)),.008,.05);
  for(int i=0;i<count;i++){
   vec4 s=shape[i],m=motion[i];
   vec2 p=ground-s.xy;
   float along=dot(p,m.xy),side=abs(dot(p,vec2(m.y,-m.x)));
   float d,f,r=s.z;
   if(s.w>0.){
    r=.5*min(r,s.w);
    vec2 wall=vec2(.5*s.z-side,min(along,s.w-along));
    d=min(wall.x,wall.y);
    if(border>0.&&d<0.)d=-length(min(wall,0.));
    f=s.w*m.z-along;
   }else{
    float l=length(p);
    d=r-l;
    f=r*m.z-l;
    if(s.w<0.){
     d=min(d,along*.867423-side*.497571);
     r*=.245;
    }
   }
   if(d< -border)continue;
   fan=fan||s.w<0.;
   // 안쪽 거리가 가장 큰 곳만 남기면 겹친 테두리가 사라진다.
   if(d>edge){edge=d;span=r;}
   if(d<0.)continue;
   float k=ink[i].a;
   if(k>bright||(k==bright&&m.z>progress)){
    bright=k;pulse=m.w;color=ink[i].rgb;progress=m.z;
   }
   float v=smoothstep(-aa,aa,f);
   fill=max(fill,v);
   float soon=smoothstep(.52,1.,k);
   soonFill=max(soonFill,soon*v);
   front=max(front,soon*smoothstep(-.055-aa,0.,f));
  }
  if(edge< -border||fan!=fans)discard;
  // 바깥의 크림색 실선, 주황 띠, 옅은 안쪽.
  float x=edge/min(1.,1.6*span);
  float rim=1.-smoothstep(.085,.12,x);
  float a=0.;
  vec3 tint=vec3(0.);
  // 하나일 때와 여럿일 때의 모습을 짧게 잇는다.
  if(many<1.){
   float body=mix(.46,.36,clamp((x-.5)/max(.12,span-.5),0.,1.));
   body=mix(.9,body,clamp((x-.24)/.26,0.,1.));
   body=mix(1.,body,clamp((x-.12)/.12,0.,1.));
   a=max(body*pulse,fill*(.5+.5*body*pulse));
   tint=mix(vec3(1.),vec3(1.15,1.,1.),1.-smoothstep(.24,.5,x));
  }
  if(many>0.){
   // 나중 것은 바탕까지 고르게, 먼저 터질 것은 모양 전체를 진하게.
   float soon=smoothstep(.52,1.,bright);
   float a1=mix(.56+.105*fill,.76,soon)+.16*soonFill;
   vec3 t1=mix(vec3(1.,1.22,.75),vec3(1.,.86,.75),soon);
   t1=mix(t1,vec3(1.,.52,.36),soonFill);
   // 먼저 차는 앞줄만 남긴다.
   float line=smoothstep(.12,.24,x)*clamp(2.*(front-soonFill),0.,1.);
   t1=mix(t1,vec3(1.4,3.4,17.),.8*line);
   a1=mix(a1,.92,.6*line);
   a1=mix(a1,.78+.22*pulse,rim);
   a=mix(a,a1,many);tint=mix(tint,t1,many);
  }
  tint=mix(tint,vec3(1.5,5.,45.),rim);
  float cover=clamp(x/.03,0.,1.);
  gl_FragColor=vec4(color*tint,a);
  // 밝은 씨름판에선 크림색 선 바깥을 갈색으로 받친다.
  if(border>0.&&cover<1.){
   vec4 brown=vec4(.0423,.0176,.008,smoothstep(-border,-border+min(.024,1.5*aa),edge));
   gl_FragColor=mix(brown,gl_FragColor,cover);
  }else gl_FragColor.a*=cover;
  #include <colorspace_fragment>
  #include <fog_fragment>
 }`;

// 스테이지 갱신에서 마지막에 생기거나 취소된 예고까지 그리기 직전에 모은다.
class WarnFloor extends THREE.Object3D{
 constructor(live){
  super();this.live=live;this.list=[];this.time=0;
  const array=()=>({value:new Float32Array(WARN_MAX*4)});
  const u=this.u={count:{value:0},many:{value:0},border:{value:0},shape:array(),motion:array(),ink:array()};
  const geo=new THREE.PlaneGeometry(1,1).rotateX(-Math.PI/2);
  this.planes=[false,true].map(fans=>{
   const m=new THREE.Mesh(geo,new THREE.ShaderMaterial({
    transparent:true,depthWrite:false,fog:true,
    uniforms:{...THREE.UniformsUtils.clone(THREE.UniformsLib.fog),...u,fans:{value:fans}},
    vertexShader:warnVertex,fragmentShader:warnFragment
   }));
   m.visible=false;m.renderOrder=fans?7:6;this.add(m);
   return {m,box:new THREE.Box2()};
  });
 }
 updateMatrixWorld(force){
  const list=this.list,u=this.u;
  list.length=0;
  for(const e of this.live)if(e.fill&&!e.kill&&!e.fill.kill&&e.t<1&&e.fill.t<1){
   e.left=(1-e.t)*e.life;
   list.push(e);
  }
  if(list.length>1)list.sort((a,b)=>a.left-b.left);
  const n=u.count.value=Math.min(list.length,WARN_MAX);
  const border=u.border.value=X.boss?X.world?.stage?.bossWarnBorder||0:0;
  const go=n>1?1:0,dm=(this.time-(this.last??this.time))*7;this.last=this.time;
  u.many.value=n&&this.had?u.many.value+Math.max(-dm,Math.min(dm,go-u.many.value)):go;this.had=n;
  for(const layer of this.planes)layer.box.makeEmpty();
  for(let i=0;i<n;i++){
   const e=list[i],{kind,pos,yaw,a,b}=e.wk,j=4*i;
   const first=e.left-list[0].left<=.150001?1:.52;
   const step=(this.time-(e.last??this.time))*6;
   e.strength=e.strength==null?first:e.strength+Math.max(-step,Math.min(step,first-e.strength));
   e.last=this.time;
   const fan=kind=='fan',line=kind=='line',s=Math.sin(yaw),c=Math.cos(yaw);
   const q=u.shape.value,v=u.motion.value;
   q[j]=pos.x;q[j+1]=pos.z;q[j+2]=a;q[j+3]=line?b:fan?-1:0;
   v[j]=s;v[j+1]=c;v[j+2]=Math.max(.01,e.t);v[j+3]=.88+.12*Math.sin(e.t*e.life*22);
   e.m.material.color.toArray(u.ink.value,j);u.ink.value[j+3]=e.strength;
   const box=this.planes[+fan].box;
   if(fan){
    box.min.x=Math.min(box.min.x,pos.x-a*fanReach(-s,c));
    box.max.x=Math.max(box.max.x,pos.x+a*fanReach(s,c));
    box.min.y=Math.min(box.min.y,pos.z-a*fanReach(-c,s));
    box.max.y=Math.max(box.max.y,pos.z+a*fanReach(c,s));
    continue;
   }
   const x=pos.x+(line?s*b*.5:0),z=pos.z+(line?c*b*.5:0);
   const w=line?(Math.abs(c)*a+Math.abs(s)*b)*.5:a;
   const h=line?(Math.abs(s)*a+Math.abs(c)*b)*.5:a;
   box.min.x=Math.min(box.min.x,x-w);box.min.y=Math.min(box.min.y,z-h);
   box.max.x=Math.max(box.max.x,x+w);box.max.y=Math.max(box.max.y,z+h);
  }
  for(const {m,box} of this.planes){
   m.visible=!box.isEmpty();
   if(!m.visible)continue;
   if(border)box.expandByScalar(border);
   const {min,max}=box;
   m.position.set((min.x+max.x)*.5,.055,(min.y+max.y)*.5);
   m.scale.set(max.x-min.x,1,max.y-min.y);
  }
  super.updateMatrixWorld(force);
 }
}
// 마루의 번개. 한 묶음에 흰 심, 잔가지, 불꽃과 그을음을 함께 그린다
function boltMesh(){
 const g=new THREE.BufferGeometry();
 for(const k of ['position','strand'])g.setAttribute(k,new THREE.BufferAttribute(new Float32Array(64*6*3),3).setUsage(THREE.DynamicDrawUsage));
 const face=new THREE.Vector4(),v=new THREE.Vector3();
 const m=new THREE.Mesh(g,new THREE.ShaderMaterial({...add,blending:THREE.NormalBlending,
  uniforms:{age:{value:0},fade:{value:1},face:{value:face}},
  vertexShader:`
  attribute vec3 strand;varying vec3 q;varying vec4 clipPos;uniform float age;
  void main(){
   vec3 p=position;q=strand;
   if(q.z>2.5){p*=.32+age*4.;p.y-=age*age*8.;}
   gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);clipPos=gl_Position;
  }`,
  fragmentShader:`
  varying vec3 q;varying vec4 clipPos;uniform vec4 face;uniform float age,fade;
  void main(){
   if(q.z<.5){
    float r=length(q.xy),a=atan(q.y,q.x);
    float soot=1.-smoothstep(.22,.88,r+.12*sin(a*9.)+.07*cos(a*17.));
    gl_FragColor=vec4(.15,.085,.06,soot*.82*fade);return;
   }
   float d=abs(q.x),core=1.-smoothstep(.061,.13,d);
   float room=smoothstep(.9,1.3,length((clipPos.xy/clipPos.w-face.xy)*face.zw));
   float halo=exp(-3.8*d)*(1.-smoothstep(.58,1.,d))*room;
   float spark=step(2.5,q.z);
   if(spark>.5){core=1.-smoothstep(.05,.42,d);halo*=1.-smoothstep(.12,.32,age);}
   float strength=q.z>1.5?room:1.;
   vec3 col=mix(vec3(1.,.58,.035),vec3(1.,.94,.35),exp(-6.*d));
   gl_FragColor=vec4(mix(col,vec3(1.),core),max(core,halo)*strength*fade);
  }`}));
 m.renderOrder=9;m.frustumCulled=false;m.userData.k='maru';
 m.onBeforeRender=(_,s,c)=>{
  const b=X.boss;
  if(!b){face.set(4,4,1,1);return}
  b.body.localToWorld(v.set(0,2.12,.5));v.applyMatrix4(c.matrixWorldInverse);
  const scale=-v.z/c.projectionMatrix.elements[5];
  v.applyMatrix4(c.projectionMatrix);face.set(v.x,v.y,scale*c.aspect/1.6,scale/1.42)
 };
 return m
}
function strike(fx,p,h,life,pair){
 const l=fx.pool.maru||(fx.pool.maru=[]),m=l.pop()||boltMesh(),g=m.geometry,{position:a,strand:b}=g.attributes,u=m.material.uniforms;
 // 모양을 바꿀 때 싸움에서 쓸 난수를 더 뽑지 않는다
 const seed=Array.from({length:pair?24:12},()=>Math.random());
 let frame=-1;
 function draw(k){
  let i=0,n=0;
  const rand=()=>{const v=seed[n++%seed.length]*437.37+k*.713+n*.317;return v-Math.floor(v)};
  const pt=(x,y,z,t,w,kind)=>{a.setXYZ(i,x,y,z);b.setXYZ(i++,t,w,kind)};
  const line=(A,B,kind)=>{
   for(const [q,t] of [[A,-1],[A,1],[B,-1],[B,-1],[A,1],[B,1]])pt(q[0]+t*q[3],q[1],q[2],t,0,kind)
  };
  for(const [x,z] of [[-1,-1],[1,-1],[-1,1],[-1,1],[1,-1],[1,1]])pt(x*1.14,.062,z*1.14,x,z,0);
  const trunk=[[0,.03,0,.34]];
  for(let j=1;j<=18;j++){
   const prev=trunk[j-1],y=h*(j+rand()*.54)/18;
   const q=[prev[0]*.68+(rand()-.5)*1.6,y,(rand()-.5)*.46,.29+rand()*.34];
   line(prev,q,1);trunk.push(q)
  }
  for(let j=0;j<3;j++){
   const s=(j+k)%2?1:-1;
   let q=trunk[3+3*j+Math.floor(rand()*2)].slice();q[3]=.21;
   for(let r=0;r<5;r++){
    const next=[q[0]+s*(rand()-.18)*.86,q[1]-.23-rand()*.28,q[2]+(rand()-.5)*.34,(5-r)*.035];
    line(q,next,2);q=next
   }
  }
  for(let j=0;j<14;j++){
   const t=j*2.4,x=Math.cos(t)*(.3+rand()),z=Math.sin(t)*1.1,y=.97+rand()*1.4;
   line([x*.76,y*.76,z*.76,.095],[x,y,z,.018],3)
  }
  a.needsUpdate=b.needsUpdate=true;g.setDrawRange(0,i)
 }
 m.position.set(p.x,0,p.z);m.visible=true;fx.s.add(m);
 const upd=(_,t)=>{
  const age=u.age.value=t*life,k=Math.floor(age*10+1e-6);
  if(k!==frame){draw(k);frame=k}
  u.fade.value=1-Math.pow(t,3)
 };
 upd(m,0);fx.live.push({m,t:0,life,upd})
}
export class FX{
 constructor(scene){this.s=scene;this.live=[];this.pool={};
  this.warnings=new WarnFloor(this.live);scene.add(this.warnings);
  const N=this.N=1400;this.i=0;const g=this.pg=new THREE.BufferGeometry();
  this.P=new Float32Array(N*3);this.C=new Float32Array(N*4);this.S=new Float32Array(N);this.V=Array.from({length:N},()=>({l:0}));
  g.setAttribute('position',new THREE.BufferAttribute(this.P,3).setUsage(35048));g.setAttribute('c',new THREE.BufferAttribute(this.C,4).setUsage(35048));g.setAttribute('s',new THREE.BufferAttribute(this.S,1).setUsage(35048));
  this.pm=new THREE.ShaderMaterial({...add,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor,uniforms:{t:{value:T.dot},h:{value:800}},vertexShader:'attribute vec4 c;attribute float s;uniform float h;varying vec4 v;varying float k;void main(){v=c;k=fract(float(gl_VertexID)*.618);vec4 m=modelViewMatrix*vec4(position,1.);gl_PointSize=s*h/-m.z;gl_Position=projectionMatrix*m;}',fragmentShader:'uniform sampler2D t;varying vec4 v;varying float k;float n2(vec2 p){return fract(sin(dot(floor(p),vec2(12.9,78.2))+k*40.)*4375.5);}void main(){vec2 q=gl_PointCoord-.5;float sf=step(1.5,v.a),va=v.a-2.*sf;float dust=(1.-sf)*step(v.b*1.45,v.r)*step(v.r,.72)*step(v.g,.55);float an=k*6.283;q=mat2(cos(an),-sin(an),sin(an),cos(an))*q;float ch=abs(q.x)*(1.15+k)+abs(q.y)*2.6+.05*sin(q.x*31.+k*9.);float e=smoothstep(.47,.40,ch),core=smoothstep(.30,.10,ch);float d=length(q*vec2(1.,1.25))+.07*sin(atan(q.y,q.x)*5.+k*20.);float pf=smoothstep(.44,.30,d)*(.55+.25*step(q.y,q.x*.4));float a=va*mix(mix(e,pf*.62,dust),smoothstep(.5,.12,length(gl_PointCoord-.5)),sf);core=mix(core,smoothstep(.22,.0,length(gl_PointCoord-.5)),sf);vec3 col=mix(v.rgb*(.82+.18*step(0.,q.y))+core*.35*(1.-dust),v.rgb,dust);gl_FragColor=vec4(col*a,a*mix(.85,1.,dust));}'});
  const pts=new THREE.Points(g,this.pm);pts.frustumCulled=false;pts.renderOrder=8;scene.add(pts);
  // 돌조각
  this.RN=90;this.rock=new THREE.InstancedMesh(shardGeo(),new THREE.MeshLambertMaterial({color:0xffffff,flatShading:true}),this.RN);this.rock.frustumCulled=false;this.rk=Array.from({length:this.RN},()=>({l:0,p:new THREE.Vector3(),v:new THREE.Vector3(),r:new THREE.Euler(),s:0}));this.ri=0;const z=new THREE.Matrix4().makeScale(0,0,0);for(let i=0;i<this.RN;i++){this.rock.setMatrixAt(i,z);this.rock.setColorAt(i,new THREE.Color(1,1,1))}scene.add(this.rock);this.o=new THREE.Object3D();
  this.col=new THREE.Color();this.stones=new Stones(scene,this.rock);
  // 빛줄기 묶음. al = (진하기, 덮는 정도)
  this.SN=360;this.sk=[];const sg=new THREE.PlaneGeometry(1,1).translate(.5,0,0);this.sa=new THREE.InstancedBufferAttribute(new Float32Array(this.SN*2),2);sg.setAttribute('al',this.sa);
  const sm=new THREE.MeshBasicMaterial({...add,map:T.streak,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor});sm.onBeforeCompile=q=>{q.vertexShader=q.vertexShader.replace('void main() {','attribute vec2 al;varying vec2 vl;void main() {vl=al;');q.fragmentShader=q.fragmentShader.replace('void main() {','varying vec2 vl;void main() {').replace('#include <premultiplied_alpha_fragment>','gl_FragColor.a*=vl.x;gl_FragColor.rgb*=gl_FragColor.a;gl_FragColor.a*=vl.y;')};
  this.sm=new THREE.InstancedMesh(sg,sm,this.SN);this.sm.setColorAt(0,this.col);this.sm.frustumCulled=false;this.sm.renderOrder=6;this.sm.count=0;scene.add(this.sm);
 }
 // shrink 2: 조각 대신 부드러운 빛. 반딧불처럼 이어지는 빛 꼬리에만 쓴다
 p(x,y,z,vx,vy,vz,life,size,color,grav=0,drag=2,shrink=1){const i=this.i=(this.i+1)%this.N,v=this.V[i];this.P.set([x,y,z],i*3);this.col.set(color);this.C.set([this.col.r,this.col.g,this.col.b,1],i*4);Object.assign(v,{l:life,m:life,vx,vy,vz,g:grav,d:drag,s:size,k:shrink})}
 burst(pos,n,color,{sp=6,life=.45,size=.35,up=.5,grav=9}={}){for(let i=0;i<n;i++){const a=rnd(0,6.283),e=rnd(-.3,1)*up+.1,s=sp*rnd(.35,1);this.p(pos.x,pos.y,pos.z,Math.cos(a)*s,e*s*1.3,Math.sin(a)*s,life*rnd(.6,1.2),size*rnd(.5,1.2),Array.isArray(color)?color[i%color.length]:color,grav)}}
 dust(pos,n=8,r=.4,color='#cdbf9d'){for(let i=0;i<n;i++){const a=i/n*6.283+rnd(0,.5);this.p(pos.x+Math.cos(a)*r,.15,pos.z+Math.sin(a)*r,Math.cos(a)*rnd(1,3),rnd(.3,1.4),Math.sin(a)*rnd(1,3),rnd(.3,.6),rnd(.4,.9),'#b3946a',0,3)}}
 allyRocks(pos,n,color,sp,size){this.rocks(pos,n,color,sp,size,true)}
 rocks(pos,n,color='#8d8a82',sp=6,size=.22,mine=false){
  const rock=X.world?.stage?.rock,ground=!mine&&rock&&(color===rock||groundStone.has(color));
  const grain=ground?(rock.wet?3:2):stoneColors.has(color)?1:.75,mask=this.stones.mask;
  if(ground)color=rock.color;
  for(let i=0;i<n;i++){
   const k=this.ri=(this.ri+1)%this.RN,r=this.rk[k],a=rnd(0,6.283);r.l=rnd(.7,1.3);r.p.copy(pos);r.p.y=Math.max(.2,pos.y);r.v.set(Math.cos(a)*sp*rnd(.3,1),sp*rnd(.7,1.5),Math.sin(a)*sp*rnd(.3,1));r.r.set(rnd(0,6),rnd(0,6),0);r.s=size*rnd(.5,1.4);
   mask.setX(k,grain);this.stones.chip(k,mine);this.rock.setColorAt(k,this.col.set(color).multiplyScalar(rnd(.8,1.15)));
   // 물방울은 돌의 속도를 나눠 써서 전투의 난수 순서를 지킨다.
   if(ground&&rock.wet&&i%2===0)this.p(r.p.x,r.p.y,r.p.z,r.v.x*1.3,r.v.y*.85,r.v.z*1.3,r.l*.6,r.s*2.4,i%4?'#83dcec':'#ebfcff',14);
  }
  mask.needsUpdate=this.rock.instanceColor.needsUpdate=true
 }
 mesh(key,geo,map,color,life,upd,opt={}){let l=this.pool[key]||(this.pool[key]=[]),m=l.pop();if(!m){{const{rock,...o}=opt;m=new THREE.Mesh(geo(),rock?new THREE.MeshLambertMaterial({flatShading:true,color}):new THREE.MeshBasicMaterial({...add,map,stencilWrite:map===T.arc||map===T.moon||key=='pil',...o}));if(key=='pil')m.material.onBeforeCompile=q=>{q.vertexShader=q.vertexShader.replace('void main() {','varying float vF;void main() {vec3 fn=normalize(normalMatrix*normal),fv=normalize((modelViewMatrix*vec4(position,1.)).xyz);vF=abs(dot(fn,fv));');q.fragmentShader=q.fragmentShader.replace('void main() {','varying float vF;void main() {').replace('#include <alphatest_fragment>','diffuseColor.a*=smoothstep(.05,.6,vF);\n#include <alphatest_fragment>')}}m.renderOrder=6}m.userData.k=key;m.material.color.set(color);if(m.material.transparent)bl(m.material,color);m.material.opacity=1;m.rotation.set(0,0,0);m.scale.setScalar(1);m.visible=true;this.s.add(m);const e={m,t:0,life,upd};this.live.push(e);upd(m,0);return e}
 slash(pos,yaw,{r=2,color='#7ff5ea',tilt=0,flip=1,life=.2,ang=3.6,y=.9}={}){for(const[k,c,w]of[[1,color,1],[.97,'#ffffff',.38]])this.mesh('arc'+ang,()=>arcGeo(.45,1,ang),T.arc,c,life,(m,t)=>{m.position.set(pos.x,pos.y+y,pos.z);m.rotation.order='YXZ';m.rotation.set(0,yaw+flip*(-.9+t*1.5),tilt);m.scale.set(r*k*flip*(0.8+t*.35),1,r*k*(0.8+t*.35));m.material.opacity=w*(1-t*t)*1.0})}
 ring(pos,r,color,life=.4,y=.06,r0=.1){this.mesh('ring',()=>arcGeo(.7,1,6.2832,48),T.ring,color,life,(m,t)=>{const e=1-(1-t)**3;m.position.set(pos.x,y,pos.z);m.scale.setScalar(r*(r0+e*(1-r0)));m.material.opacity=1-t})}
 star(pos,size,color='#fff',life=.13){const a=rnd(0,3);const l=this.pool.star||(this.pool.star=[]);let m=l.pop();if(!m){m=new THREE.Sprite(new THREE.SpriteMaterial({...add,map:T.star,depthTest:false}));m.renderOrder=9}m.userData.k='star';m.material.color.set(color);bl(m.material,color);m.position.copy(pos);this.s.add(m);m.visible=true;const e={m,t:0,life,upd:(m,t)=>{m.material.rotation=a;m.scale.setScalar(size*(.6+.6*Math.sqrt(t)));m.material.opacity=1-t*t}};e.upd(m,0);this.live.push(e)}
 crack(pos,r,color='#fff1ab',life=1.6){const a=rnd(0,6);this.mesh('crack',()=>new THREE.PlaneGeometry(2,2).rotateX(-Math.PI/2),T.crack,color,life,(m,t)=>{m.material.color.set(color).lerp(WHITE,.8);m.material.blending=THREE.NormalBlending;m.position.set(pos.x,.05,pos.z);m.rotation.y=a;m.scale.setScalar(r*Math.min(1,.5+t*8));m.material.opacity=Math.min(1,(1-t)*1.6)*.92})}
 // 망치로 내려친 땅: 틈이 쩌저적 뻗고 땅 조각이 들린다
 quake(pos,r,lv,life){quake(this,behindHero,pos,r,lv,life)}
 pillar(pos,r,h,color,life=.5){this.mesh('pil',()=>{const g=new THREE.CylinderGeometry(1,1,1,20,1,true).translate(0,.5,0);return g},T.pil,color,life,(m,t)=>{m.position.set(pos.x,0,pos.z);m.rotation.y=pos.x*7+t*1.2;m.scale.set(r*(1-t*.7),h*(.3+.7*Math.min(1,t*6)),r*(1-t*.7));m.material.opacity=(1-t)*.9})}
 // 길게 긋는 빛줄기: 돌진한 자리, 날아가는 불빛
 // 필살기 때 백 개 넘게 겹치므로 한 번에 모아 그린다(stk). 흰빛은 더하고 색 있는 빛은 덮는다
 streak(a,b,w,color,life=.3,y=1){const d=Math.hypot(b.x-a.x,b.z-a.z)||.1,yaw=Math.atan2(b.x-a.x,b.z-a.z);this.sk.push({x:a.x,y:a.y+y,z:a.z,yaw:yaw-Math.PI/2,d,w,color,life,t:0});if(this.sk.length>this.SN/2)this.sk.shift()}
 stk(dt){const o=this.o,m=this.sm;let n=0;for(let i=this.sk.length-1;i>=0;i--)if((this.sk[i].t+=dt/this.sk[i].life)>=1)this.sk.splice(i,1);
  o.rotation.order='YXZ';for(const e of this.sk)for(const[k,c,q]of[[1,e.color,1],[.4,'#ffffff',.9]]){o.position.set(e.x,e.y,e.z);o.rotation.set(-.9,e.yaw,0);o.scale.set(e.d,e.w*k*(1-e.t*.8),1);o.updateMatrix();m.setMatrixAt(n,o.matrix);m.setColorAt(n,this.col.set(c));this.sa.setXY(n++,q*(1-e.t),/^#f{3,6}$/i.test(c)?0:1)}
  o.rotation.order='XYZ';m.count=n;m.visible=n>0;if(n){m.instanceMatrix.needsUpdate=m.instanceColor.needsUpdate=this.sa.needsUpdate=true}}
 // 허공을 가르는 긴 칼자국
 cut(p,ang,len,w,color,life=.24){for(const[k,c,o]of[[1,color,1],[.35,'#ffffff',1]]){const l=this.pool.cut||(this.pool.cut=[]);let m=l.pop();if(!m){m=new THREE.Sprite(new THREE.SpriteMaterial({...add,map:T.streak,depthTest:false}));m.renderOrder=9}m.userData.k='cut';m.material.color.set(c);bl(m.material,c);m.position.copy(p);m.material.rotation=ang;this.s.add(m);m.visible=true;const e={m,t:0,life,upd:(m,t)=>{const g=Math.min(1,t*5);m.scale.set(len*(.3+.7*g),w*k*(1-t*.85),1);m.material.opacity=o*(1-t*t)}};e.upd(m,0);this.live.push(e)}}
 flower(p,r,color,life=.7){for(const[k,c,sp]of[[1,color,.6],[.6,'#fff2c0',-.9]]){const l=this.pool.flw||(this.pool.flw=[]);let m=l.pop();if(!m){m=new THREE.Sprite(new THREE.SpriteMaterial({...add,map:T.flower,depthTest:false}));m.renderOrder=8}m.userData.k='flw';m.material.color.set(c);bl(m.material,c);m.position.copy(p);this.s.add(m);m.visible=true;const a=rnd(0,3),e={m,t:0,life,upd:(m,t)=>{const g=1-(1-Math.min(1,t*2.2))**3;m.scale.setScalar(2*r*k*(.15+.85*g));m.material.rotation=a+t*sp;m.material.opacity=t<.45?1:1-(t-.45)/.55}};e.upd(m,0);this.live.push(e)}}
 // 바닥에서 솟는 돌 가시와 기둥
 spike(p,h,r,color='#b8aea2',life=.9,lean=0,yaw=0,sides=5){
  const upd=(m,t)=>{const u=t<.12?1-(1-t/.12)**3:t>.75?1-(t-.75)/.25:1;m.position.set(p.x,-.05,p.z);m.rotation.order='YXZ';m.rotation.set(lean,yaw,0);m.scale.set(r,Math.max(.01,h*u),r)};
  const geo=this.stones.crags.get(sides);
  if(!geo||!stoneColors.has(color)){const e=this.mesh('spk'+sides,()=>new THREE.CylinderGeometry(sides>5?.82:.04,1,1,sides,1).translate(0,.5,0),null,color,life,upd,{blending:THREE.NormalBlending,transparent:false,depthWrite:true,rock:1});e.sim=true;return e}
  const key='crag'+sides,m=this.pool[key]?.pop()||new THREE.Object3D();
  m.userData.k=key;this.s.add(m);this.stones.track(m,geo,new THREE.Color(color));
  const e={m,t:0,life,upd,sim:true};this.live.push(e);upd(m,0);return e
 }
 bolt(p,h,color,life=.22,pair=false){
  if(X.boss&&X.world.stage.no===7&&color==='#fff27a'&&h>=10)return strike(this,p,h,life,pair);
  if(pair){this.bolt(p,h,color,life);this.bolt(p,h,'#ffffff',.22);return}
  const l=this.pool.bolt||(this.pool.bolt=[]);let m=l.pop();if(!m){m=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshBasicMaterial({...add}));m.frustumCulled=false;m.renderOrder=9}const v=[],n=9;let x=rnd(-1,1),z=0;const pts=[];for(let i=0;i<=n;i++){pts.push([i==n?0:x,h*(1-i/n),z]);x+=rnd(-.8,.8);x*=.8}for(let i=0;i<n;i++){const[a,b]=[pts[i],pts[i+1]],w=.09+.1*(1-i/n);v.push(a[0]-w,a[1],0,a[0]+w,a[1],0,b[0]-w,b[1],0,b[0]-w,b[1],0,a[0]+w,a[1],0,b[0]+w,b[1],0)}m.geometry.setAttribute('position',new THREE.Float32BufferAttribute(v,3));m.userData.k='bolt';m.material.color.set(color);bl(m.material,color);m.position.set(p.x,0,p.z);this.s.add(m);m.visible=true;const e={m,t:0,life,upd:(m,t)=>{m.material.opacity=t<.3||t>.45?1-t:.2}};e.upd(m,0);this.live.push(e);this.star(new THREE.Vector3(p.x,.5,p.z),3,color,.2)}
 // 터지는 순간의 빛 테두리: 가운데가 비어 있어 영웅과 몬스터를 가리지 않는다
 ball(pos,r,color,life=.3){const l=this.pool.ball||(this.pool.ball=[]);let m=l.pop();if(!m){m=new THREE.Sprite(new THREE.SpriteMaterial({...add,map:T.rim,depthTest:false}));m.renderOrder=6}m.userData.k='ball';m.material.color.set(color);bl(m.material,color);m.position.copy(pos);this.s.add(m);m.visible=true;const e={m,t:0,life,upd:(m,t)=>{m.scale.setScalar(2*r*(.35+.65*(1-(1-t)**4)));m.material.opacity=(1-t)**1.4*.9}};e.upd(m,0);this.live.push(e)}
 // 위험 표시: 원, 부채, 길. 차오르는 안쪽이 다 차면 터진다
 warn(kind,pos,yaw,a,b,life,color='#ff7a1e',landing=false){
  // 졸개가 떨어질 자리: 짙어지는 그림자와 모여드는 낙엽(다른 곳은 흙먼지). 다치지 않는 자리라 예고색을 쓰지 않는다. 스테이지가 land(u) 로 {shade 그늘색, dark 그늘 짙기, map 모여드는 재료 그림, color, op} 를 주면 그것을 쓴다
  if(landing){const G=()=>new THREE.PlaneGeometry(2,2).rotateX(-Math.PI/2),o={blending:THREE.NormalBlending,depthTest:true},y=rnd(0,6),L=X.world?.stage?.land?.(-pos.z),lf=!L&&this.leafy;
   const e1=this.mesh('landS',G,T.dot,L?.shade||'#140c08',life,(m,t)=>{m.position.set(pos.x,.04,pos.z);m.scale.setScalar(a*(1.5-.45*t));m.material.opacity=(.2+.55*t)*(L?.dark??1)},o);
   const e2=this.mesh(L?.map?'land'+L.map.uuid:lf?'landL':'landD',G,L?.map||(lf?T.leaf:T.dust),L?.color||(lf?'#ffffff':color),life,(m,t)=>{m.position.set(pos.x,.06+.25*t*(1-t),pos.z);m.rotation.y=y+t*2.4;m.scale.setScalar(a*(1.95-.75*t));m.material.blending=THREE.NormalBlending;m.material.opacity=Math.min(1,t*5)*(L?.op??(lf?1:.8))},o);
   e1.sim=e2.sim=e1.foe=e2.foe=true;e1.wk={kind,pos,yaw,a,b};return[e1,e2]}
  // 봇과 위험 판정이 읽는 두 표지는 그대로 둔다.
  const mark=(key,y,fill)=>{
   const m=this.pool[key]?.pop()||new THREE.Mesh();
   m.userData.k=key;m.visible=false;m.rotation.y=yaw;m.renderOrder=kind=='fan'?7:6;
   m.material.color.set(color);
   const upd=(m,t)=>{
    m.position.set(pos.x,y,pos.z);
    if(fill){
     const k=Math.max(.01,t);
     if(kind=='line')m.scale.set(a,1,b*k);else m.scale.setScalar(a*k);
    }
   };
   const e={m,t:0,life,upd,sim:true,foe:true,mark:true};
   upd(m,0);this.live.push(e);return e;
  };
  const e1=mark('wr'+kind,.055,false),e2=mark('w'+kind,.045,true);
  e1.wk={kind,pos,yaw,a,b};e1.fill=e2;
  return[e1,e2]}
 // 떠 있는 입자와 돌조각을 모두 지운다. 미리 데운 뒤 첫 판에 남지 않게
 wipe(){
  for(let i=this.live.length-1;i>=0;i--){
   const e=this.live[i];if(!e.mark)continue;
   e.kill=1;(this.pool[e.m.userData.k]||=[]).push(e.m);this.live.splice(i,1);
  }
  this.warnings.list.length=0;
  for(const {m} of this.warnings.planes)m.visible=false;
  this.sk=[];for(let i=0;i<this.N;i++){this.V[i].l=0;this.S[i]=0}this.pg.attributes.s.needsUpdate=true;this.o.scale.setScalar(0);this.o.updateMatrix();for(let i=0;i<this.RN;i++){this.rk[i].l=0;this.rock.setMatrixAt(i,this.o.matrix)}this.rock.instanceMatrix.needsUpdate=true}
 update(dt,sim,foe=sim){this.warnings.time+=dt;this.stk(dt);for(let i=this.live.length-1;i>=0;i--){const e=this.live[i];e.t+=(e.foe?foe:e.sim?sim:dt)/e.life;if(e.t>=1||e.kill){e.m.visible=false;this.s.remove(e.m);(this.pool[e.m.userData.k]||=[]).push(e.m);this.live.splice(i,1)}else e.upd(e.m,e.t)}
  for(let i=0;i<this.N;i++){const v=this.V[i];if(v.l<=0)continue;v.l-=dt;const k=Math.max(0,v.l/v.m),d=Math.exp(-v.d*dt);v.vx*=d;v.vz*=d;v.vy=v.vy*d-v.g*dt;const j=i*3;this.P[j]+=v.vx*dt;this.P[j+1]=Math.max(.05,this.P[j+1]+v.vy*dt);this.P[j+2]+=v.vz*dt;this.C[i*4+3]=Math.min(1,k*1.6)+(v.k>1?2:0);this.S[i]=v.l>0?v.s*(v.k?.3+.7*k:1):0}
  for(const n of['position','c','s'])this.pg.attributes[n].needsUpdate=true;
  let any=0;for(let i=0;i<this.RN;i++){const r=this.rk[i];if(r.l<=0)continue;any=1;r.l-=dt;r.v.y-=20*dt;r.p.addScaledVector(r.v,dt);if(r.p.y<.1){r.p.y=.1;r.v.y*=-.35;r.v.x*=.6;r.v.z*=.6}r.r.x+=dt*7;r.r.y+=dt*5;this.o.position.copy(r.p);this.o.rotation.copy(r.r);this.o.scale.setScalar(r.l>0?r.s*Math.min(1,r.l*4)*(this.cam?Math.min(1,Math.max(.12,(this.cam.distanceTo(r.p)-3.5)/6)):1):0);this.o.updateMatrix();this.rock.setMatrixAt(i,this.o.matrix)}if(any)this.rock.instanceMatrix.needsUpdate=true}
}

// 무기가 지나간 자리. 지난 자리들을 부드러운 곡선으로 잇고 붓 자국 결을 입힌다
const TS=4;export class Trail{constructor(scene,color,n=16){this.n=n;this.a=[];const N=this.N=(n-1)*TS+1,g=this.g=new THREE.BufferGeometry(),uv=new Float32Array(N*4);this.p=new Float32Array(N*6);this.c=new Float32Array(N*8);g.setAttribute('position',new THREE.BufferAttribute(this.p,3).setUsage(35048));g.setAttribute('color',new THREE.BufferAttribute(this.c,4).setUsage(35048));const ix=[];for(let i=0;i<N;i++){uv.set([.96-.86*i/(N-1),.96,.96-.86*i/(N-1),.06],i*4);if(i<N-1){const k=i*2;ix.push(k,k+1,k+2,k+1,k+3,k+2)}}g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.setIndex(ix);this.m=new THREE.Mesh(g,new THREE.MeshBasicMaterial({...add,map:T.arc,vertexColors:true,color}));this.m.frustumCulled=false;this.m.renderOrder=7;scene.add(this.m);this.on=0}
 push(base,tip,on,dt){this.on+=((on?1:0)-this.on)*Math.min(1,dt*(on?40:9));this.a.unshift([base.clone(),tip.clone(),this.on]);if(this.a.length>this.n)this.a.pop();this.m.visible=this.on>.03;if(!this.m.visible)return;const a=this.a,L=a.length-1,at=i=>a[Math.max(0,Math.min(L,i))];
  for(let j=0;j<this.N;j++){const i=j/TS|0,t=j/TS-i,q0=at(i-1),q1=at(i),q2=at(i+1),q3=at(i+2),t2=t*t,t3=t2*t,w0=(1-3*t+3*t2-t3)/6,w1=(4-6*t2+3*t3)/6,w2=(1+3*t+3*t2-3*t3)/6,w3=t3/6;
   for(let s=0;s<2;s++){const o=j*6+s*3;for(const[k,x]of[[0,'x'],[1,'y'],[2,'z']])this.p[o+k]=q0[s][x]*w0+q1[s][x]*w1+q2[s][x]*w2+q3[s][x]*w3}
   const k=(1-j/(this.N-1))**1.2*(q1[2]+(q2[2]-q1[2])*t);this.c.set([1,1,1,k*.22,1,1,1,k],j*8)}
  this.g.attributes.position.needsUpdate=this.g.attributes.color.needsUpdate=true}
 clear(){this.a=[];this.on=0;this.m.visible=false}}
