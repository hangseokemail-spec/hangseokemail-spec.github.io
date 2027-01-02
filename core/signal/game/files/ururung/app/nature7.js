// 구름 바다 위의 옥돌길
import * as T from 'three';
import {cx,hw,BU,peek} from './level.js';
import {wind,shafts} from './nature.js';
import {behindHero} from './fx.js';
import {X,G} from './state.js';
import {tile} from './ground.js';
const {PI,cos,sin}=Math,tau=2*PI,H=n=>{const x=sin(12.91*n+17.3)*43758.12;return x-Math.floor(x)};
const V=(...a)=>new T.Vector3(...a),C=c=>new T.Color(c);
const jade=0x80b7a6,ivory=0xe0edd1,teal=0x245658,gold=0xffce65,brass=0x995329,red=0xbf3628,wood=0x582b25,blue=0x233951;
let skin,cloud,tuft,swirl,shade;
// 떠 있는 졸개의 발밑은 옥빛 그늘
export function shadows(){
 for(const m of X.foes){
  if(!m.bl?.isMesh||m.bl.material===shade)continue;
  if(!shade){shade=m.bl.material.clone();shade.color.set(0x105869);shade.opacity=.61}
  m.bl.material=shade
  // 공중에서 바로 나타나는 무리는 첫 먼지가 풀리는 동안만 구름을 남긴다
  if(m.fly&&m.y<=m.fly){
   const {x,z}=m.pos,r=m.r+.5;
   X.fx.mesh('wind7',()=>new T.PlaneGeometry(2,2).rotateX(-PI/2),swirl,'#ffffff',.61,(o,t)=>{
    o.material.map=swirl;o.material.blending=T.NormalBlending;o.material.opacity=.95*(1-t**3);
    o.position.set(x,.042,z);o.rotation.y=x+t*1.4;o.scale.setScalar(r*(1.08-.34*t));o.renderOrder=1
   },{depthTest:true}).foe=true
  }
 }
}
export function land(){return{map:swirl||=pic('wind'),shade:'#085469',dark:.73,color:'#ffffff',op:1}}
export const cloudMap=()=>cloud||=pic('mist');
export const front={value:0};
const cache=new Map;
function pic(name){const m=new T.TextureLoader().load('assets/n_7'+name+'.webp');m.colorSpace=T.SRGBColorSpace;m.anisotropy=4;return m}
export function free(){
 shade?.dispose();shade=null;skin?.dispose();cloud?.dispose();tuft?.dispose();swirl?.dispose();skin=cloud=tuft=swirl=null;
 for(const m of cache.values()){m.geometry.dispose();m.material.dispose()}cache.clear();
 this.sea=this.cv=this.sl=this.pd=null;for(const z of this.zones)z.mouths=null
}
// 한 구역의 돌과 나무, 기와를 한 번에 그린다
class Work{
 constructor(){this.p=[];this.c=[];this.uv=[];this.i=[];this.w=[]}
 pt(x,y,z,c,k=1,u,v,w=0){
  const q=C(c);this.p.push(x,y,z);this.c.push(q.r*k,q.g*k,q.b*k);this.w.push(w);
  this.uv.push(u??(.75+.23*sin(x*1.8+z*.73+y*.41)),v??(.25+.22*sin(z*1.4+y*.91-x*.33)));return this.w.length-1
 }
 quad(a,b,c,d){this.i.push(a,b,c,a,c,d)}
 copy(B,x,y,z,s=1,r=0){
  const o=this.w.length,l=cos(r),h=sin(r);
  for(let i=0;i<B.w.length;i++){
   const j=i*3;this.p.push(x+s*(B.p[j]*l+B.p[j+2]*h),y+s*B.p[j+1],z+s*(B.p[j+2]*l-B.p[j]*h));
   this.c.push(B.c[j],B.c[j+1],B.c[j+2]);this.uv.push(B.uv[2*i],B.uv[2*i+1]);this.w.push(B.w[i]*s)
  }
  for(const i of B.i)this.i.push(i+o)
 }
 // 층마다 굵기와 빛이 달라진다
 turn(x,y,z,rows,n=10,rough=0,depth=1,phase=0){
  for(let j=0;j<rows.length;j++){
   const [h,r,c,dx=0,dz=0]=rows[j],base=this.w.length;
   for(let i=0;i<n;i++){
    const a=tau*i/n+phase,k=sin(a*3+x*9+z)*.6+.4*cos(a*5+z+j),R=r*(1+rough*k);
    const b=this.pt(x+dx+R*cos(a),y+h+rough*r*.23*sin(a*3+j),z+dz+R*sin(a)*depth,c,.93+.09*k),f=base+(i+1)%n;
    if(j)this.quad(b-n,b,f,f-n)
   }
  }
 }
 beam(a,b,r,t,c,n=6,col=c){
  const p=V(...a),q=V(...b),v=q.clone().sub(p).normalize(),u=V(0,1,0);if(Math.abs(v.y)>.96)u.set(1,0,0);
  u.cross(v).normalize();const w=v.clone().cross(u),o=this.w.length;
  for(let i=0;i<n;i++){
   const ang=(i+.5)*tau/n,d=u.clone().multiplyScalar(cos(ang)).addScaledVector(w,sin(ang));
   for(const [pos,R,cl] of [[p,r,c],[q,t,col]])this.pt(...pos.clone().addScaledVector(d,R).toArray(),cl,.9+.23*d.y);
   const j=o+i*2,k=o+(i+1)%n*2;this.quad(j,k,k+1,j+1)
  }
 }
 // 여덟 모로 깎은 돌
 block(x,y,z,w,h,d,c,edge=.08){
  const a=w/2,b=d/2,e=Math.min(a*.42,b*.42,edge),l=Math.min(h*.24,e),o=this.w.length;
  for(const [Y,t,k] of [[-h/2,l,.46],[-h/2+l,0,.65],[h/2-l,0,.91],[h/2,l,1.12]]){
   for(const [i,j] of [[a-e,b],[-a+e,b],[-a,b-e],[-a,-b+e],[-a+e,-b],[a-e,-b],[a,-b+e],[a,b-e]])this.pt(x+i*(1-t/a),y+Y,z+j*(1-t/b),c,k)
  }
  for(let i=0;i<8;i++){let j=o+i,k=o+(i+1)%8;for(let a=0;a<3;a++,j+=8,k+=8)this.quad(j,j+8,k+8,k)}
  for(let i=1;i<7;i++)this.i.push(o,o+i,o+i+1,o+24,o+25+i,o+24+i)
 }
 geo(){
  const g=new T.BufferGeometry;for(const [name,a,n] of [['position',this.p,3],['color',this.c,3],['uv',this.uv,2],['wave',this.w,1]])g.setAttribute(name,new T.Float32BufferAttribute(a,n));
  g.setIndex(this.i);g.computeVertexNormals();return g
 }
}
function mat(){
 const m=new T.MeshLambertMaterial({map:skin||=pic('work'),vertexColors:true,side:T.DoubleSide,alphaTest:.38});
 m.onBeforeCompile=s=>{s.uniforms.wt=wind;s.vertexShader='attribute float wave;uniform float wt;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 float a=position.z*2.1+position.x*2.4-wt*3.2;transformed.z+=wave*.32*sin(a);transformed.y+=wave*(.21*cos(a*.76)+.08*sin(2.*a));`)};return m
}
function mesh(B,m=mat()){const q=new T.Mesh(B.geo(),m);q.receiveShadow=true;return q}
function band(B,x,y,z,w,h){
 const k=B.pt(x-w,y-h,z,0xffffff,1,.502,.756);
 B.pt(x+w,y-h,z,0xffffff,1,.998,.756);B.pt(x+w,y+h,z,0xffffff,1,.998,.998);B.pt(x-w,y+h,z,0xffffff,1,.502,.998);B.quad(k,k+1,k+2,k+3)
}
function disc(B,x,y,z,r,flat=false){
 const pt=(a,b)=>B.pt(x+a*r,y+(flat?0:b*r),z+(flat?-b*r:0),0xffffff,1,.25+a*.242,.75+b*.242);
 const o=pt(0,0);for(let i=0;i<32;i++){pt(cos(tau*i/32),sin(tau*i/32));B.i.push(o,o+1+i,o+1+(i+1)%32)}
}
function bud(B,x,y,z,r){
 B.turn(x,y,z,[[0,r*.64,brass],[r*.19,r,gold],[r*.4,r*.81,teal],[r*1.13,r*.62,jade],[r*1.97,0,ivory]],8);
 for(let i=0;i<6;i++){
  const a=i*PI/3,p=(t,h,v,c)=>B.pt(x+r*t*cos(a+v),y+r*h,z+r*t*sin(a+v),c);
  const o=p(.52,.25,0,teal);p(.82,.72,-.49,jade);p(.84,1.46,0,ivory);p(.82,.72,.49,jade);p(1,.77,0,0xafe9cb);
  for(let j=0;j<4;j++)B.i.push(o+j,o+4,o+(j+1)%4)
 }
}
function post(B,x,y,z){
 B.turn(x,y,z,[[-.25,.29,teal],[.1,.27,jade],[.18,.19,ivory],[.24,.153,teal],[.76,.144,jade],[.81,.23,ivory],[.9,.23,jade],[.945,.15,teal]],8,.025);
 bud(B,x,y+.94,z,.198)
}
function bell(B,x,y,z,s){
 B.turn(x,y,z,[[-1.07*s,.01*s,brass],[-.78*s,.063*s,red],[-.71*s,.016*s,gold],[-.49*s,.025*s,wood],[-.46*s,.23*s,gold],[-.42*s,.215*s,brass],[-.32*s,.155*s,teal],[-.14*s,.13*s,gold],[-.1*s,.055*s,brass],[0,.026*s,gold]],8)
}
function silks(B,x,y,z,s,sd){
 for(let j=0;j<5;j++){
  const col=[0xf9da66,0xc7352e,0xfaf1ce,0x378cc9,0x1d4545][j],l=s*(1.68+H(j+z)*1.28);
  for(let i=0;i<=12;i++){
   const t=i/12,a=t*5+j*.45+z,h=y-s*(j*.131+t*.79+.21*sin(a)),w=.084*s*(1-t*.36);
   const k=B.pt(x+sd*l*t,h-w,z+t*sin(a)*.36,col,.71+.24*cos(a),undefined,undefined,t*s);
   B.pt(x+sd*l*t,h+w,z+t*sin(a)*.36,col,1.13+.25*cos(a),undefined,undefined,t*s);
   if(i)B.quad(k-2,k,k+1,k-1)
  }
 }
}
function drum(){
 const B=new Work;
 B.turn(0,0,0,[[-.61,0,wood],[-.6,.93,gold],[-.5,1.02,wood],[-.38,1.04,red],[0,1.09,0xf45034],[.38,1.04,red],[.47,1.04,gold],[.51,1.02,wood],[.595,1,red],[.6,0,brass]],24);
 for(let i=0;i<B.p.length;i+=3){const a=B.p[i+1];B.p[i+1]=-B.p[i+2];B.p[i+2]=a}
 disc(B,0,0,.615,1.01);return B
}
function stand(){
 const B=new Work;
 B.block(0,.06,0,2.9,.36,1.45,teal);B.block(0,.29,0,2.78,.16,1.36,ivory);
 for(const s of [-1,1]){
  B.turn(s*1.18,0,0,[[.35,.25,wood],[.52,.22,gold],[.61,.142,wood],[2.58,.124,red],[2.68,.21,gold],[2.74,0,brass]],8);
  bud(B,s*1.18,2.72,0,.18);bell(B,s*1.19,1.18,.29,.75)
 }
 B.copy(drum(),0,1.6,0);band(B,0,.55,.41,1.08,.125);return B
}
// 처마 끝을 들어 올리고 기왓골을 따라 마루를 얹는다
function roof(B,w,d,y,h){
 for(let j=0;j<4;j++){
  const F=new Work,a=j%2?d:w,b=j%2?w:d;
  const pos=(t,v)=>[t*(a-Math.min(w,d)*v),y+h*(v*v+.26*Math.pow(t,4)*(1-v)),b-Math.min(w,d)*v];
  for(let k=0;k<=5;k++)for(let i=0;i<=16;i++){
   const t=i/8-1,v=k/5,[x,Y,z]=pos(t,v),o=F.pt(x,Y,z,0xffffff,.87+v*.35,.501+.497*i/16,.504+.24*v);
   if(k&&i)F.quad(o-18,o-17,o,o-1)
  }
  for(let i=0;i<8;i++){
   const p=pos(i/4-1,0),q=pos(i/4-.75,0);
   F.beam(p,q,.096,.096,blue,6);F.beam([p[0],p[1]-.14,p[2]],[q[0],q[1]-.14,q[2]],.077,.077,jade,5)
  }
  for(let k=0;k<5;k++)F.beam(pos(1,k/5),pos(1,k/5+.2),.105,.1,0x54738a);
  F.beam(pos(1,0),[a*1.06,y+h*.52,b*1.06],.13,.04,gold);
  if(j%2==0)band(F,0,y-.31,b*.78,a*.84,.18);
  B.copy(F,0,0,0,1,j*PI/2)
 }
 B.block(0,y+h,0,Math.max(.55,2*(w-d)+.36),.19,d*.38,blue);
}
function hall(){
 const B=new Work;
 B.block(0,-.14,0,5.1,.65,4.3,teal);B.block(0,.19,0,5.24,.19,4.46,ivory);
 for(const s of [-1,1])for(const q of [-1,1]){
  const x=s*1.83,z=q*1.46;
  B.turn(x,0,z,[[.28,.35,blue],[.47,.35,jade],[.61,.24,ivory],[.67,.195,wood],[2.54,.17,red],[2.6,.205,gold],[2.71,.22,teal],[2.94,.41,jade],[3,.38,red]],9);
  bell(B,s*2.82,3.68,q*2.24,1.24)
 }
 for(let j=0;j<4;j++){
  const F=new Work;F.block(0,1.59,-.8,2.45,2.35,.18,wood);
  F.block(0,1.62,-.67,2.22,1.74,.12,0xffdb8b);
  for(let i=-4;i<=4;i++)F.beam([i*.24,.74,-.57],[i*.24,2.55,-.57],.039,.039,wood,4);
  for(let i=0;i<3;i++)F.beam([-1.1,.9+i*.72,-.56],[1.1,.9+i*.72,-.56],.05,.05,red,4);
  B.copy(F,0,0,0,1,j*PI/2)
 }
 B.block(0,2.99,0,4.9,.42,3.91,teal);roof(B,2.94,2.39,3.38,1.22);
 B.block(0,4.61,0,2.33,1.09,1.97,red);roof(B,1.94,1.65,5.27,1.23);bud(B,0,6.54,0,.36);return B
}
export function gateMake(){
 const B=new Work;
 for(const s of [-1,1]){
  const x=s*3.04;
  B.block(x,.15,0,2.12,.65,1.87,teal);B.block(x,.52,0,2.22,.22,1.97,ivory);
  B.turn(x,0,0,[[.58,.72,blue],[.85,.6,jade],[1,.54,gold],[1.13,.45,wood],[3.89,.43,red],[3.99,.54,gold],[4.29,.68,teal],[4.67,.8,jade]],12);
  B.copy(drum(),x,2.39,.55,1.16,-s*.19);
  for(const dx of [-1,1])B.beam([x+dx*1.07,2.84,.66],[x+dx*.65,4.59,.34],.061,.08,gold);
  bell(B,1.78*s,4.31,.58,1.13);silks(B,x,4.34,.82,.62,s)
 }
 B.block(0,4.58,0,8.6,.7,1.8,teal);band(B,0,4.58,.92,4.23,.31);
 roof(B,4.63,1.85,5.12,1.38);disc(B,0,4.69,2.16,.53);
 return mesh(B)
}
function pine(B,x,y,z,r,sd){
 const stem=[[0,0,.3],[.34,.9,.24],[.19,1.5,.205],[.84,2.16,.16],[.91,2.65,.11],[1.38,3.17,.046]];
 const P=([a,b])=>[x+sd*r*a,y+b*r,z+r*.19*sin(a*6)];
 const trunk=new T.CatmullRomCurve3(stem.map(v=>V(...P(v))));
 for(let i=0;i<=15;i++){
  const p=trunk.getPoint(i/15),t=trunk.getTangent(i/15),v=V(0,0,1).cross(t).normalize(),w=t.clone().cross(v),o=B.w.length;
  for(let j=0;j<8;j++){
   const a=j*PI/4,h=r*(.31-.0173*i)*(1+.13*sin(a*3+i*.75)),q=p.clone().addScaledVector(v,h*cos(a)).addScaledVector(w,h*sin(a));
   const f=B.pt(q.x,q.y,q.z,j%2?0x523321:0x895836,.68+.36*i/15),k=o+(j+1)%8;
   if(i)B.quad(f-8,k-8,k,f)
  }
 }
 for(let i=0;i<4;i++)B.beam([x,y+.32*r,z],[x+.63*r*sin(i*1.57),y-.06,z+.63*r*cos(i*1.57)],.143*r,.026*r,0x4a3024);
 for(const [j,a,b,s] of [[2,-1,1.95,.95],[3,2.27,2.52,1],[4,.05,2.94,.8],[5,1.43,3.48,1.1]]){
  const p=P(stem[j]),q=P([a,b]);
  B.beam(p,[(p[0]+q[0])*.5,q[1]-.32*r,z],.095*r,.07*r,wood);
  B.beam([(p[0]+q[0])*.5,q[1]-.32*r,z],q,.073*r,.036*r,wood);
  for(let i=0;i<10;i++){
   const t=i*2.4,R=r*s,h=R*(i/10-.3)*.44,u=q[0]+cos(t)*R*.6,v=q[2]+sin(t)*R*.46,o=B.w.length;
   for(const [l,m] of [[-1,-1],[1,-1],[1,1],[-1,1]])B.pt(u+R*.86*l,q[1]+h+R*m*.71,v-R*m*.43+R*l*sin(t)*.49,0xffffff,.76+.31*m+.2*H(i),.25+l*.248,.25+m*.247,.064*r);
   B.quad(o,o+1,o+2,o+3)
  }
 }
}
function rock(B,x,y,z,r,h){
 B.turn(x,y,z,[[-h,.26*r,0x26354b],[-.65*h,.63*r,0x304a61],[-.26*h,.92*r,0x567478],[-.11*h,r,0x607f80],[-.057*h,.84*r,0x526e59],[-.023*h,.76*r,0x688145],[0,.43*r,0x8d9d52],[.01*h,0,0x9ba767]],9,.22,.91)
}
function tower(B,x,y,z,s,sd){
 const A=new Work;
 A.turn(0,0,0,[[-.58,.61,blue],[.18,.56,teal],[.31,.49,jade],[.44,.36,gold],[.57,.32,blue],[.86,.32,0x408477],[.92,.33,gold],[.98,.31,teal],[3.12,.26,0x76a69d],[3.18,.28,gold],[3.21,.28,teal],[3.43,.26,0x76a69d],[3.54,.37,gold],[3.74,.43,red],[3.92,.51,teal],[4.03,.46,gold],[4.07,.0,ivory]],10);
 for(let j=0;j<6;j++){
  const a=j*PI/3;
  A.beam([.312*sin(a),1.01,.312*cos(a)],[.267*sin(a),3.11,.267*cos(a)],.017,.012,0xc6ddaf,4)
 }
 bud(A,0,4.04,0,.41);A.beam([-.95,3.38,0],[.95,3.38,0],.073,.073,brass);
 for(const d of [-1,1])bell(A,.83*d,3.37,0,1.14);
 silks(A,0,3.35,0,1,sd);B.copy(A,x,y,z,s,-sd*.27)
}
// 흩어진 옥편과 솔잎
export function heap(side){
 const B=new Work;
 for(const [x,z] of [[-1,1],[1,1],[1,-1],[-1,-1]])B.pt(x*.68,.031,z*.68,0xffffff,1,1.5+.5*x,.5+.5*z);
 B.quad(0,1,2,3);
 for(let i=0;i<10;i++){
  const a=i*2.4,r=Math.sqrt(i/10)*.39,s=.085+H(i)*.104;
  B.turn(cos(a)*r,.037,sin(a)*r,[[0,s*.86,teal],[s*.3,s,side=='a'?jade:0x689197],[s*.58,s*.6,ivory],[s*.66,0,0xf0ffff]],6,.28,.71)
 }
 for(let j=0;j<42;j++){
  const a=j*2.4,r=.51*H(j+6),x=r*cos(a),z=r*sin(a),y=.15-r*.21,q=j*17;
  B.beam([x,y,z],[x+.19*cos(q),y+.013,z+.19*sin(q)],.018,.004,j%2?0x536d36:0xa59542,3)
 }
 const m=mat();m.alphaTest=.21;
 const prev=m.onBeforeCompile;m.customProgramCacheKey=()=>'cloudHeap7';
 m.onBeforeCompile=s=>{prev(s);s.uniforms.tuft={value:tuft||=pic('tuft')};s.uniforms.front=front;
  s.vertexShader=s.vertexShader.replace('#include <project_vertex>',`float d=-instanceMatrix[3].z;
  transformed.y=.032+max(transformed.y-.03,0.)*.047;
  if(d>54.&&d<89.&&d<front+.4)transformed.y-=2.;
  #include <project_vertex>`).replace('uniform float wt;','uniform float wt,front;');
  s.fragmentShader='uniform sampler2D tuft;\n'+s.fragmentShader.replace('#include <map_fragment>',`diffuseColor*=vMapUv.x>=1.?texture2D(tuft,vMapUv-vec2(1.,0.)):texture2D(map,vMapUv);`)};
 return{geo:B.geo(),mat:m,colors:['#b1e5ce','#efffff','#759748']}
}
export function slab(i){
 const B=new Work;
 B.block(0,-.046,0,1.32,.145,1.12,teal,.154);B.block(0,.028,0,1.25,.125,1.05,i%2?0xd6ffff:ivory,.14);
 const g=B.geo(),p=g.attributes.position,uv=g.attributes.uv;
 for(let j=0;j<p.count;j++)uv.setXY(j,.486+p.getX(j)*.17,.417+p.getZ(j)*.163);
 const m=new T.Mesh(g,new T.MeshLambertMaterial({...behindHero,transparent:true,map:tile('7jade'),vertexColors:true,emissive:0x102829}));
 m.material.onBeforeCompile=s=>{
  s.vertexShader='varying vec3 carving;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\ncarving=position;');
  s.fragmentShader='varying vec3 carving;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
   vec2 v=abs(carving.xz);
   float inset=abs(max(v.x-.493,v.y-.394));
   float r=length(v);
   float curl=abs(r-.21-.064*cos(6.*atan(carving.x,carving.z)));
   float l=min(curl,inset);
   diffuseColor.rgb+=vec3(.21,.38,.32)*(1.-smoothstep(.008,.025,l))*step(.078,carving.y);`)};
 m.renderOrder=2.1;m.material=peek(m.material,.66);return m
}
export function pad(){
 const B=new Work;
 B.turn(0,0,0,[[0,.01,blue],[0,1.25,teal],[.16,1.47,jade],[.18,1.54,brass],[.26,1.59,gold],[.35,1.54,ivory],[.35,1.41,gold],[.29,1.36,teal],[.295,.02,jade]],32);
 disc(B,0,.31,0,.69,true);
 for(let j=0;j<16;j++){
  const a=j*PI/8;
  B.beam([1.15*cos(a),.316,1.15*sin(a)],[1.33*cos(a),.32,1.33*sin(a)],.073,.026,ivory,5)
 }
 return mesh(B)
}
function prop(key,fn){
 if(!cache.has(key)){const b=new Work;fn(b);cache.set(key,mesh(b))}
 return cache.get(key).clone()
}
export const jadeBall=()=>prop('ball',B=>{
 const rows=[];for(let i=0;i<=16;i++){const a=i*PI/16;rows.push([-.94*cos(a),.94*sin(a),i%5===0?ivory:i<6?0x4d998d:0x92daba])}
 B.turn(0,0,0,rows,22,.012);
 for(let j=0;j<3;j++){
  const L=new Work;
  for(let i=0;i<28;i++){
   const p=t=>[.94*cos(t),.94*sin(t),0];L.beam(p(i*tau/28),p((i+1)*tau/28),.052,.052,gold,5)
  }
  B.copy(L,0,0,0,1,j*PI/3)
 }
 B.turn(0,0,0,[[.85,.31,brass],[1,.28,gold],[1.15,0,ivory]],10);
 B.turn(0,0,0,[[-1.15,0,ivory],[-1,.28,gold],[-.85,.31,brass]],10)
});
export const hail=()=>prop('hail',B=>{
 for(const [x,y,z,s] of [[0,0,0,.72],[.31,.34,.18,.41],[-.35,.09,.3,.33]])B.turn(x,y,z,[[-s,0,0x518bb6],[-s*.49,s*.82,0x649aca],[.1*s,s,0xbce8fc],[.76*s,.63*s,0xeaffff],[s,0,0xffffff]],9,.16)
});
export function dragon(){
 const B=new Work;
 B.block(0,.53,-.74,1.48,1.16,1.14,teal,.2);B.block(0,1.1,-.74,1.73,.17,1.34,gold);
 band(B,0,.65,-.156,.71,.21);
 B.turn(0,1.18,-.5,[[0,.51,teal],[.44,.68,0x378874],[.84,.56,jade],[1.07,0,gold]],11);
 B.block(0,1.28,.21,.74,.18,.88,teal);B.block(0,1.47,.14,.54,.19,.7,0x8c2320);B.block(0,1.71,.31,.8,.33,.95,jade,.14);
 for(const s of [-1,1]){
  B.beam([s*.29,2,-.55],[s*.47,2.51,-.98],.14,.068,brass,7,gold);B.beam([s*.47,2.51,-.98],[s*.56,2.77,-1.04],.073,.005,gold);
  B.beam([s*.5,1.78,-.45],[s*1.04,1.93,-.81],.21,.016,gold);
  B.turn(s*.35,1.94,.01,[[-.14,0,teal],[.06,.185,ivory],[.17,.1,gold],[.18,0,red]],8);
  B.beam([s*.36,2,.135],[s*.36,2,.203],.092,.02,blue);
  for(let j=0;j<3;j++)B.beam([s*.306,1.62,.16+j*.2],[s*.33,1.39,.22+j*.2],.062,0,ivory);
  B.beam([s*.22,1.84,.6],[s*.22,1.945,.65],.089,.066,teal)
 }
 return mesh(B,peek(mat(),.68))
}
// 앞은 옥판 사이로 구름이 비치고 뒤는 젖은 돌 위로 하늘이 비친다
function paving(W){
 const inlay=tile('7silver',false),vein=tile('7vein',false),boards=tile('7wood');
 for(const L of [W.mt.a,W.mt.b]){
  const m=L.floor,old=m.onBeforeCompile;
  m.customProgramCacheKey=()=> 'jade7';
  m.onBeforeCompile=s=>{
   old(s);Object.assign(s.uniforms,{wt7:wind,inlay7:{value:inlay},grain7:{value:boards},vein7:{value:vein},sky7:{value:cloudMap()}});
   s.fragmentShader='uniform sampler2D inlay7,grain7,vein7,sky7;uniform float wt7;\n'+s.fragmentShader;
   s.fragmentShader=s.fragmentShader.replace(/gu=gw[\s\S]*?diffuseColor\.rgb\*=\.80\+\.40\*zf\(gw\*\.17\+3\.\);/,`
     float u=-gw.y,margin=(1.-vColor.r)/.16;
     float shore=smoothstep(.55,1.,margin);
     float bridge=smoothstep(5.,13.,u)*(1.-smoothstep(28.,37.,u));
     float plaza=smoothstep(39.,46.,u)*(1.-smoothstep(61.,68.,u));
     float hall=smoothstep(87.,92.,u)*(1.-smoothstep(108.,112.,u));
     float storm=smoothstep(120.,127.,u)*(1.-smoothstep(143.,151.,u));
     float boss=smoothstep(153.,158.,u);
     gu=gw/8.8;gv=gu;gk=0.;gm=smoothstep(107.,121.,u)*(1.-boss);
     vec2 wet=gu*1.07+.21;
     vec4 gt=mix(texture2D(map,gu),texture2D(mB,wet),gm);
     vec2 p=gw*.133+vec2(-wt7*.031,wt7*.006);
     float sky=zf(gw*.18+3.);
     vec4 lines=texture2D(vein7,gu);
     float gap=bridge*smoothstep(.52,.8,lines.r)*(1.-shore);
     float depth=bridge*smoothstep(.13,.39,lines.r)*(1.-shore);
     vec3 underside=vec3(0.);
     vec3 tint=gt.rgb;
     tint*=.83+.34*sky;
     tint=mix(tint,vec3(.106,.235,.052),lines.g*shore*.83*(1.-gm));
     tint*=mix(vec3(1.),vec3(.54,.78,.79),shore);
     if(bridge>0.){
      vec4 drift=texture2D(sky7,vec2(fract(p.x*.79),.501+.498*fract(p.y*1.76)));
      tint*=mix(vec3(1.),vec3(.86,1.01,1.33),bridge);
      tint=mix(tint,drift.rgb*vec3(.68,.83,.98),drift.a*(.29+.24*shore)*bridge);
      vec4 sea=texture2D(sky7,vec2(fract(gw.x*.123-wt7*.049),.501+.498*fract(gw.y*.208-wt7*.027)));
      underside=mix(vec3(.056,.30,.65),sea.rgb*vec3(.65,.86,.97),sea.a);
      tint+=vec3(.058,.126,.105)*bridge*smoothstep(.02,.29,lines.r);
      tint=mix(tint,vec3(.034,.138,.164)+vec3(.03,.08,.13)*sky,depth*.84);
     }
     if(plaza>0.){
      tint=mix(tint,tint*vec3(1.16,1.04,.86)+vec3(.035,.04,.013),plaza);
      vec2 uv=(gw+vec2(2.29,50.45))/10.6;
      vec3 line=texture2D(inlay7,(clamp(uv+.5,.005,.995)+vec2(0.,1.))*.5).rgb;
      tint=tint*(1.-plaza*.49*line.g)+plaza*vec3(.209,.216,.158)*line.r;
     }
     float stone=max(bridge,plaza);
     if(stone>0.){
      float light=dot(tint,vec3(.213,.715,.072));
      tint=mix(tint,vec3(light),.253*stone);
      tint*=1.+stone*(lines.a-.5)*.72+.042*plaza;
     }
     if(hall>0.){
      vec3 wood=texture2D(grain7,gw/6.65).rgb*vec3(.99,1.21,1.39);
      vec2 q=gw-vec2(3.091,-100.);
      vec3 cut=texture2D(inlay7,.5+.5*clamp(q/11.2+.5,.005,.995)).rgb;
      float worn=dot(cut,vec3(1.,-.53,.18));
      wood*=.8+.4*sky;
      float shade=smoothstep(.14,.78,zf(gw*.24+vec2(wt7*.036,0.)));
      wood*=mix(vec3(.81,.85,.98),vec3(1.18,1.13,1.05),shade);
      float edge=abs(length(q)-4.96);
      float rim=smoothstep(3.89,4.04,length(q))*(1.-smoothstep(4.75,4.88,length(q)));
      wood=mix(wood,vec3(.031,.192,.181)+wood*.16,.85*rim);
      wood=mix(wood,vec3(.048,.212,.211),.74*(1.-smoothstep(.086,.108,edge)));
      wood+=vec3(.25,.26,.15)*(1.-smoothstep(.012,.037,abs(edge-.113)));
      wood+=mix(vec3(.23,.235,.17),vec3(.38,.32,.147),rim)*worn;
      wood=mix(wood,wood*vec3(.29,.71,.72),shore*.92);
      tint=mix(tint,wood,hall);
     }
     if(storm>0.){
      float pulse=sin(gw.x*.92+gw.y*.61-wt7*1.48+sky*3.);
      float bolt=texture2D(vein7,wet).b;
      vec2 ref=vec2(gw.x*.089-wt7*.009,gw.y*.146+.065*sky+.014*sin(8.*gw.y+wt7));
      vec4 reflection=texture2D(sky7,vec2(fract(ref.x),.5+.5*fract(ref.y)));
      vec3 rain=tint*vec3(.61,.79,.91)+vec3(.029,.048,.075)*(1.-shore);
      vec2 drops=gw*vec2(1.09,1.44);
      float seed=zh(floor(drops));
      float age=fract(wt7*.68+seed*15.);
      float wave=length(fract(drops)-.5)-age*.41;
      rain+=vec3(.065,.136,.158)*(1.-smoothstep(.008,.035,abs(wave)))*step(.79,seed)*sin(age*3.14159)*(.19+.81*smoothstep(.18,.62,margin));
      rain+=reflection.rgb*reflection.a*vec3(.048,.091,.133)*(1.-.61*shore);
      rain+=vec3(.008,.019,.043)*smoothstep(.24,.74,sky);
      rain+=bolt*vec3(.35,.71,.94)*(.35+1.15*smoothstep(.54,1.,pulse));
      tint=mix(tint,rain,storm);
     }
     if(boss>0.){
      vec2 q=gw+vec2(0.,167.);
      float r=length(q);
      vec3 cut=texture2D(inlay7,vec2(.5,0.)+.5*clamp(q/19.6+.5,.005,.995)).rgb;
      vec3 courtyard=vec3(.41,1.,1.22)*dot(tint,vec3(.29,.52,.19));
      courtyard*=1.-.65*smoothstep(4.8,11.3,r);
      courtyard*=1.+dot(cut,vec3(.41,-.53,.018));
      tint=mix(tint,courtyard,boss);
     }
     diffuseColor.rgb*=max(tint,vec3(.005));`)
    .replace('#include <opaque_fragment>',`outgoingLight=mix(outgoingLight,underside,gap);diffuseColor.a*=1.-gap*.31;
    #include <opaque_fragment>`)
    .replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale*(1.-hall);')
  }
 }
}
export function puff(){
 const g=new T.PlaneGeometry(5.3,2.3).rotateX(-.79),uv=g.attributes.uv;
 for(let i=0;i<uv.count;i++)uv.setY(i,.5+uv.getY(i)*.5);
 return new T.Mesh(g,new T.MeshBasicMaterial({map:cloudMap(),transparent:true,depthWrite:false}))
}
function mist(W){
 const M=new T.MeshBasicMaterial({map:cloudMap(),transparent:true,depthWrite:false,vertexColors:true,side:T.DoubleSide});
 M.forceSinglePass=true;
 // 가로 보스방에서는 카메라가 안개 판 속으로 물러나므로 코앞의 안개를 옅게 한다
 M.onBeforeCompile=s=>{s.uniforms.wt=wind;s.uniforms.nearFade={get value(){return X.wide&&G.phase=='boss'?1:0}};s.vertexShader='uniform float wt;attribute float wave;attribute vec2 limit;varying float outside;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 transformed.x+=1.16*sin(wt*.24+wave);
 transformed.y+=.18*sin(wt*.55+wave+position.x*.61);
 outside=(transformed.x-limit.y)*limit.x;
 if(position.z< -180.)outside=3.;`);
 s.fragmentShader='varying float outside;uniform float nearFade;\n'+s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\n diffuseColor.a*=smoothstep(-.08,1.25,outside);if(nearFade>0.)diffuseColor.a*=smoothstep(7.,12.,vFogDepth);')};
 for(const c of W.chunks){
  const B=new Work,limits=[];
  function add(x,y,u,w,h,i){
   const v=i%2?.25:.75,l=u>124&&u<151?0x405f8a:u>171?(y<2.8?0x9ec8e9:0xfffbef):0xe6f7ff,k=B.w.length;
   for(const [p,q] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
    const z=-u-q*h*.81,d=x<cx(z)?-1:1;
    limits.push(d,cx(z)+d*(hw(z)+.24));B.pt(x+p*w,y+q*h,z,l,q>0?1:.67,.5+p*.497,v+q*.248,i)
   }
   B.quad(k,k+1,k+2,k+3)
  }
  for(let i=0;i<6;i++){
   const u=c.u+i*2,sd=i%2?1:-1,q=H(u),x=cx(-u)+sd*(hw(-u)+3.8+q*3);
   add(x,-1.36+q*1.9,u,4+q*2.7,1.89+H(3*u),i+u);
   if(i<2)add(x+sd*4,-1.6,u+3,7,3.5,3+i)
  }
  if(c.u>167)for(let j=0;j<4;j++)add(10*j-15,-1+H(j)*2,c.u+j*2,8,3,j);
  if(c.u===56)for(const d of [-1,1])add(cx(-65)+d*5,1.55,65.4,4.1,1.89,8);
  if(c.u===20)for(const d of [-1,1]){
   add(cx(-31)+d*4.85,1.27,31,4.08,1.77,12);
   add(cx(-33)+d*5.1,1.9,33,4,1.95,16)
  }
  if(c.u===20||c.u===56||c.u===80||c.u===140)for(const d of [-1,1]){
   const u=c.u+10,x=cx(-u)+d*(hw(-u)+1.43);
   add(x+d*.7,-.12,u,3.45,1.31,6);add(x+d*1.9,.15,u-1.8,2.86,1.29,9)
  }
  if(c.u===80)for(const d of [-1,1])add(cx(-94)+d*6.48,1.05,94,4.5,2.24,12);
  if(c.u===104)for(const d of [-1,1])add(cx(-112)+d*5.3,.7,112,3.72,1.62,8);
  if(c.u===140)for(const d of [-1,1]){
   add(d*4.12,1.87,147,5.03,2.51,6);add(d*5.4,2.38,148,5.1,2.6,9)
  }
  if(c.u===176){
   for(let j=0;j<5;j++)add(6*j-12,.94+H(j)*1.79,185+j,7.8,3.58,j);
   add(0,4.51,183,7.41,3.73,2)
  }
  if(c.u===188)for(let j=0;j<6;j++)add(5*j-12,4+H(j)*3.55,192+j,6.9,3.48,j);
  const m=mesh(B,M);m.geometry.setAttribute('limit',new T.Float32BufferAttribute(limits,2));m.renderOrder=-2;m.receiveShadow=false;c.g.add(m)
 }
}
// 옥빛 난간 안쪽을 따라 구름이 흘러간다
export function skyway(W){
 X.fx.leafy=false;land();paving(W);mist(W);
 // 바람에 밀려 길을 건너는 구름 자락
 const wisps=new T.MeshBasicMaterial({map:cloudMap(),transparent:true,opacity:.42,depthWrite:false});
 wisps.onBeforeCompile=s=>{s.uniforms.wt7=wind;
  s.vertexShader='uniform float wt7;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   transformed.x+=sin(wt7*.28+position.z*.31)*2.32;`)};
 for(const [u,x,w,h] of [[14,-2.6,8,2.7],[18.4,3.8,7.5,1.78],[23.3,-2.46,9,2.18],[27,2.75,10,3.2]]){
  const g=new T.PlaneGeometry(w,h,1,5).rotateX(-PI/2).rotateY(.32).translate(cx(-u)+x,.034,-u);
  const uv=g.attributes.uv;
  for(let j=0;j<uv.count;j++)uv.setY(j,uv.getY(j)*.5+.5);
  const q=new T.Mesh(g,wisps);q.renderOrder=.4;W.add(u,q)
 }
 const M=peek(mat(),.72),groups=W.chunks.map(c=>({c,B:new Work})),at=u=>(groups.find(({c})=>u>=c.u&&u<c.u+12)||groups.at(-1)).B;
 const edge=(u,d,o=0)=>cx(-u)+d*(hw(-u)+o);
 const hallB=hall(),D=stand();
 for(const sd of [-1,1]){
  let u=-13;
  while(u<154.3){
   const v=Math.min(154.7,u+2.06+H(u)*.92),x=edge(u,sd,.083),q=edge(v,sd,.083),B=at(u);
   post(B,x,0,-u);
   if((u<62||u>85||H(u)>.6)&&Math.abs(q-x)<3.4&&!(u>143.8&&u<148)){
    for(const [h,r,c] of [[.66,.094,ivory],[.3,.066,jade]])B.beam([x,h,-u],[q,h,-v],r,r,c,6);
    for(const t of [.32,.68]){const z=u+(v-u)*t;B.beam([x+(q-x)*t,.26,-z],[x+(q-x)*t,.71,-z],.058,.048,teal,5)}
   }
   u=v
  }
 }
 function island(u,d,off,y,r,tree=true){
  const x=edge(u,d,off),B=at(u);
  rock(B,x,y,-u,r,2.5+r*1.47);
  for(let i=0;i<3;i++)rock(B,x+cos(i*2.1)*r*.8,y-(i+1)*.54,-u+sin(i*2.1)*r*.81,r*.49,r*2);
  if(tree)pine(B,x,y,-u,.56+r*.16,-d);return x
 }
 W.rows(-10,154,8.7,(i,u,d,a,b)=>{u+=a*5;island(u,d,9+a*8,b*4-2,1.6+1.8*b,i%3===1)});
 for(const [u,d,o,y,r] of [[5,1,3.2,0,1.9],[9,-1,2.63,0,1.83],[39,1,2.8,.15,2.21],[46,-1,2.7,-.5,3],[73,-1,2.4,-.4,2.6],[79,1,3,.2,2.6],[90,-1,3,-.1,2.5],[117,-1,2.6,-.22,2.7],[128,1,2.5,-1,2.5],[149,1,4.37,-.77,2.28]])island(u,d,o,y,r);
 for(const [u,d,o,s] of [[12,1,4.56,.91],[36,1,5.7,.98],[69,-1,5.4,.97],[88.5,1,3.1,.93],[99,-1,3.7,1.02],[112.5,1,3.35,1.07],[112.1,-1,3.64,1.07],[124,1,6.8,.95],[150,-1,5.8,.84]]){
  const y=u>=97&&u<114?-3.13:u==88.5?-2.23:-1.55,x=island(u,d,o,y,s*3.2,false);at(u).copy(hallB,x,y+.08,-u,s,-d*.39)
 }
 for(const [u,d] of [[10,-1],[29,-1],[42,1],[56,1],[63,-1],[84,-1],[105,-1],[107,1],[119,1],[127,-1],[138,-1],[142,1],[152,1]]){
  const x=edge(u,d,.66),B=at(u);rock(B,x,-.18,-u,1.03,3.3);tower(B,x,0,-u,.84+H(u)*.36,d)
 }
 for(const [u,d] of [[146.23,1],[53,-1],[60,1],[94,1],[131,1],[140,1]]){
  const x=edge(u,d,1.23),B=at(u);rock(B,x,-.1,-u,1.73,4);B.copy(D,x,u>143?-.05:0,-u,u>=149?.89:.62,-d*.4)
 }
 // 마루의 마당은 구름 위에 뜬 둥근 돌대
 const A=at(BU);
 A.turn(0,0,-BU,[[-4,8.5,blue],[-2,11,teal],[-.85,12.14,blue],[-.67,12.3,gold],[-.39,12.35,teal],[-.22,12.47,jade],[-.03,12.45,ivory],[-.03,11.5,teal]],96);
 for(let j=-12;j<=12;j++){
  const a=j*PI/14,x=12.16*sin(a),z=-BU-12.16*cos(a);
  post(A,x,0,z);
  if(j<12)A.beam([x,.51,z],[12.16*sin(a+PI/14),.51,-BU-12.16*cos(a+PI/14)],.102,.102,ivory);
  if(j%4===-2||j%4===2||j===0){rock(A,x*1.1,-.13,-BU-13.4*cos(a),2.1,5);A.copy(D,x*1.095,0,-BU-13.31*cos(a),1.28,-a)}
  else if(j%2) tower(A,x*1.03,-.25,-BU-12.57*cos(a),.98+H(j)*.36,Math.sign(j))
 }
 for(const d of [-1,1])for(let i=0;i<6;i++){
  const x=d*(9.1+H(i+d)*10),z=-BU-18-i*2,y=.24+H(i+d*51)*7;
  for(let k=0;k<4;k++)rock(A,x+sin(k*1.9)*2.21,y-k*1.72,z+cos(k*1.9),1.46+H(i*4+k)*.92,13);pine(A,x,y,z,1.15,-d)
 }
 for(const d of [-1,1]){
  const far=at(104);
  for(let i=0;i<4;i++){
   const z=-112-3*i,x=cx(z)+d*(7.4+i*.93),y=1+i*1.28+2.9*H(i+3*d);
   rock(far,x,y,z,1.31+.96*H(i+d),13);pine(far,x,y,z,.78,d)
  }
  const u=64.65,x=edge(u,d,.5),B=at(u);
  rock(B,x,-.18,-u,1.37,5);tower(B,x,-.28,-u,.74,-d);post(B,x-d*.35,0,-u+.49);
  const F=at(30),l=edge(30,d,.28);
  F.turn(l,0,-30,[[-.31,.41,teal],[.24,.32,jade],[.36,.24,gold],[1.5,.21,teal],[1.59,.31,ivory],[1.68,.28,gold]],9);
  bud(F,l,1.68,-30,.29);silks(F,l,1.53,-30,1.04,d);bell(F,l-d*.25,1.47,-30,1.1);
  const P=at(89),x0=edge(89,d,.46);rock(P,x0,-.15,-89,1.35,4.3);
  tower(P,x0,-.15,-89,.92,-d)
 }
 // 돌틈에 모여 난 잔솔과 마른 솔잎
 W.rows(-10,153,1.76,(i,u,d,a,b)=>{
  if(a<.32||u>64&&u<85)return;
  u+=b*.96;const B=at(u),x=edge(u,d,-.19);
  for(let j=0;j<7;j++){
   const t=2.4*j,r=.34*H(i+j),l=.21+.44*H(i*9+j),p=x+r*cos(t),z=-u+r*sin(t);
   B.beam([p,-.013,z],[p+l*.56*cos(t),l*.65,z+l*.75*sin(t)],.044,.003,0x365438,4,0xb6c45a)
  }
  for(let j=0;j<8;j++){
   const h=H(u*j),p=x-d*h*.6,z=-u+H(i*17+j)-.63;
   B.beam([p,.036,z],[p+.17*cos(j),.034,z+.24*sin(j)],.018,.003,j%2?0x606432:0xae9348,3)
  }
 });
 // 구름 속 실번개
 const bolt=new Work;
 const jag=(x,h,steps,w)=>{
  for(let i=0;i<steps;i++){
   const xx=x+(H(i+h)-.57)*1.64,yy=h-.74-H(i+h)*.54;
   bolt.beam([x,h,0],[xx,yy,0],w,w*.75,0xe0faff,3);x=xx;h=yy
  }
 };
 jag(0,8.2,11,.046);jag(.03,6.1,5,.023);
 W.distant=mesh(bolt,new T.MeshBasicMaterial({color:0xc4edff,transparent:true,opacity:0,blending:T.AdditiveBlending,depthWrite:false,fog:false}));
 W.distant.visible=false;W.s.add(W.distant);
 for(const {B,c} of groups)if(B.w.length){const m=mesh(B,M);m.castShadow=true;c.g.add(m)}
 shafts(W,Array.from({length:21},(_,i)=>({u:i*4+H(i),x:cx(-i*4)+H(i*17)*8-4,y:-.5,s:10,w:.86+.93*H(i+3)})),0xcfcc9c)
}

// 마루의 발목 금구와 흰 갈기
export const legs=()=>prop('legs',B=>{
 for(const d of [-1,1]){
  const x=.56*d;
  B.turn(x,0,0,[[-.78,.116,teal,0,.34],[-.69,.164,jade,0,.27],[-.62,.178,brass,0,.24],[-.58,.196,gold,0,.21],[-.52,.17,teal,0,.18],[-.33,.19,0x42886a,0,.06],[-.14,.25,0x347353,-d*.066],[.11,.15,teal,-d*.075],[.15,0,teal]],10);
  for(const s of [-1,0,1]){
   const u=x+s*.127;
   B.turn(u,-.8,.36,[[-.103,.042,brass],[0,.117,gold],[.088,.09,0xffe294],[.11,0,teal]],7,0,1.36);
   B.beam([u,-.82,.45],[u+s*.037,-.84,.56],.068,.048,ivory,7);B.beam([u+s*.037,-.84,.56],[u+s*.086,-.95,.66],.049,.004,0xfff5d2);
   B.beam([x+d*.112,-.31+s*.098,.11],[x+d*.235,-.23+s*.099,-.15],.086,.007,jade,6,ivory)
  }
 }
});
export const tail=()=>prop('tail',B=>{
 for(let i=0;i<11;i++){
  const a=i*2.4,w=.14+H(i)*.36,l=1.23+.77*H(i+12);
  const p=t=>[cos(a)*w*t+sin(t*4)*.106,sin(a)*w*t+.38*t*t,-t*l];
  for(let j=0;j<6;j++){
   const r=t=>.173*(1-t*t);
   B.beam(p(j/6),p((j+1)/6),r(j/6),r((j+1)/6)*1.12,j<2?0xd1ae69:i%2?0xfff0cc:0xeee1bb,7,0xfffbde)
  }
 }
 for(let i=0;i<18;i++){const q=a=>[.283*cos(a),.283*sin(a),-.12];B.beam(q(i*tau/18),q((i+1)*tau/18),.082,.082,gold,6)}
});
