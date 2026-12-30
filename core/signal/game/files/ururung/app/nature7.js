// 구름 바다 위의 옥돌길
import * as T from 'three';
import {cx,hw,BU,peek} from './level.js';
import {wind,shafts} from './nature.js';
import {X} from './state.js';
import {tile,NOISE} from './ground.js';
const {PI,cos,sin}=Math,tau=2*PI,H=n=>{const x=sin(12.91*n+17.3)*43758.12;return x-Math.floor(x)};
const V=(...a)=>new T.Vector3(...a),C=c=>new T.Color(c);
const jade=0x80b7a6,ivory=0xe0edd1,teal=0x245658,gold=0xffce65,brass=0x995329,red=0xbf3628,wood=0x582b25,blue=0x233951;
let skin,cloud,tuft;
export const front={value:0};
const cache=new Map;
function pic(name){const m=new T.TextureLoader().load('assets/n_7'+name+'.webp');m.colorSpace=T.SRGBColorSpace;m.anisotropy=4;return m}
export function free(){
 skin?.dispose();cloud?.dispose();tuft?.dispose();skin=cloud=tuft=null;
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
 roof(B,4.63,1.85,5.12,1.38);disc(B,0,4.97,1.91,.6);
 return mesh(B)
}
function pine(B,x,y,z,r,sd){
 const stem=[[0,0,.3],[.34,.9,.24],[.19,1.5,.205],[.84,2.16,.16],[.91,2.65,.11],[1.38,3.17,.046]];
 const P=([a,b])=>[x+sd*r*a,y+b*r,z+r*.19*sin(a*6)];
 for(let i=1;i<stem.length;i++)B.beam(P(stem[i-1]),P(stem[i]),stem[i-1][2]*r,stem[i][2]*r*1.22,0x432d28,7,0x805235);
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
 B.turn(x,y,z,[[-h,.26*r,0x26354b],[-.65*h,.63*r,0x304a61],[-.26*h,.92*r,0x567478],[-.11*h,r,0x6e8279],[-.03*h,.89*r,0x536947],[0,.67*r,0x829557],[.01*h,0,0x9ba767]],9,.22,.91)
}
function tower(B,x,y,z,s,sd){
 const A=new Work;
 A.turn(0,0,0,[[-.58,.61,blue],[.18,.56,teal],[.31,.49,jade],[.44,.36,gold],[.57,.32,blue],[3.43,.26,0x76a69d],[3.54,.37,gold],[3.74,.43,red],[3.92,.51,teal],[4.03,.46,gold],[4.07,.0,ivory]],10);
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
 const m=new T.Mesh(g,new T.MeshLambertMaterial({map:tile('7jade'),vertexColors:true,emissive:0x102829}));
 return m
}
export function pad(){
 const B=new Work;
 B.turn(0,0,0,[[0,.01,blue],[0,1.25,teal],[.16,1.47,jade],[.18,1.54,brass],[.26,1.59,gold],[.35,1.54,ivory],[.35,1.41,gold],[.29,1.36,teal],[.295,.02,jade]],32);
 disc(B,0,.31,0,1.08,true);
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
// 돌판은 줄눈이 이어지게 두고, 돌빛과 이끼만 멀리서 섞는다
function paving(W){
 for(const [i,L] of [W.mt.a,W.mt.b].entries()){
  const m=L.floor,old=m.onBeforeCompile;
  m.customProgramCacheKey=()=> 'jade7'+i;
  m.onBeforeCompile=s=>{
   old(s);
   s.fragmentShader=s.fragmentShader.replace('gv=GR*gu*.83+.37;','gv=gu;')
    .replace('gt=mix(gt,q,gm);',`gm=smoothstep(80.,93.,-gw.y+5.*(zf(gw*.52)-.5));gt=mix(gt,q,gm);`)
    .replace('diffuseColor.rgb*=.80+.40*zf(gw*.17+3.);',`
     float sky=zf(gw*.18+3.);
     float shore=smoothstep(.085,.164,1.-vColor.r);
     float u=-gw.y;
     diffuseColor.rgb*=.72+.53*sky;
     diffuseColor.rgb*=mix(vec3(1.),vec3(.54,.73,.74),shore);
     float garden=smoothstep(39.,47.,u)*(1.-smoothstep(61.,68.,u));
     float storm=smoothstep(121.,132.,u)*(1.-smoothstep(143.,151.,u));
     float boss=smoothstep(153.,159.,u);
     diffuseColor.rgb*=mix(vec3(1.),vec3(.76,1.02,1.03),garden);
     diffuseColor.rgb*=mix(vec3(1.),vec3(1.03,1.15,1.08),storm);
     diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.77,.93,1.13)*dot(diffuseColor.rgb,vec3(.3,.52,.18)),boss);
     vec2 bc=gw+vec2(0.,167.);
     float r=length(bc),a=atan(bc.y,bc.x);
     vec2 court=gw+vec2(2.29,51.);
     float cr=length(court),ca=atan(court.y,court.x);
     float rim=min(abs(cr-4.16),abs(cr-4.31));
     float petals=abs(cr-3.45-.52*cos(10.*ca));
     float inlay=1.-smoothstep(.021,.057,min(petals,rim));
     diffuseColor.rgb*=1.-.23*garden*(1.-smoothstep(.02,.08,min(abs(petals-.097),abs(rim-.064))));
     diffuseColor.rgb+=vec3(.17,.139,.068)*garden*inlay;
     float lotus=abs(r-8.3-1.32*cos(12.*a));
     float border=abs(r-9.97);
     diffuseColor.rgb+=vec3(.07,.115,.14)*boss*(1.-smoothstep(.032,.084,min(lotus,border)));
    `)
  }
 }
}
export function puff(){
 const g=new T.PlaneGeometry(5.3,2.3).rotateX(-.79),uv=g.attributes.uv;
 for(let i=0;i<uv.count;i++)uv.setY(i,.5+uv.getY(i)*.5);
 return new T.Mesh(g,new T.MeshBasicMaterial({map:cloud||=pic('mist'),transparent:true,depthWrite:false}))
}
function mist(W){
 const M=new T.MeshBasicMaterial({map:cloud||=pic('mist'),transparent:true,depthWrite:false,vertexColors:true,side:T.DoubleSide});
 M.forceSinglePass=true;
 M.onBeforeCompile=s=>{s.uniforms.wt=wind;s.vertexShader='uniform float wt;attribute float wave;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
 transformed.x+=1.16*sin(wt*.24+wave);
 transformed.y+=.18*sin(wt*.55+wave+position.x*.61);`)};
 for(const c of W.chunks){
  const B=new Work;
  function add(x,y,u,w,h,i){
   const v=i%2?.25:.75,l=u>90?0xb3c9e8:0xffffff,k=B.w.length;
   for(const [p,q] of [[-1,-1],[1,-1],[1,1],[-1,1]])B.pt(x+p*w,y+q*h,-u-q*h*.81,l,q>0?1:.67,.5+p*.497,v+q*.248,i);
   B.quad(k,k+1,k+2,k+3)
  }
  for(let i=0;i<6;i++){
   const u=c.u+i*2,sd=i%2?1:-1,q=H(u),x=cx(-u)+sd*(hw(-u)+3.8+q*3);
   add(x,-1.86+q*1.74,u,4+q*2.7,1.66+H(3*u),i+u);
   if(i<2)add(x+sd*4,-1.6,u+3,7,3.5,3+i)
  }
  if(c.u>167)for(let j=0;j<4;j++)add(10*j-15,-1+H(j)*2,c.u+j*2,8,3,j);
  const m=mesh(B,M);m.renderOrder=-2;m.receiveShadow=false;c.g.add(m)
 }
}
// 옥빛 난간 안쪽을 따라 구름이 흘러간다
export function skyway(W){
 X.fx.leafy=false;paving(W);mist(W);
 const M=peek(mat(),.72),groups=W.chunks.map(c=>({c,B:new Work})),at=u=>(groups.find(({c})=>u>=c.u&&u<c.u+12)||groups.at(-1)).B;
 const edge=(u,d,o=0)=>cx(-u)+d*(hw(-u)+o);
 const hallB=hall(),D=stand();
 for(const sd of [-1,1]){
  let u=-13;
  while(u<154.3){
   const v=Math.min(154.7,u+2.06+H(u)*.92),x=edge(u,sd,.083),q=edge(v,sd,.083),B=at(u);
   post(B,x,0,-u);
   if((u<62||u>85||H(u)>.6)&&Math.abs(q-x)<3.4){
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
  if(tree)pine(B,x,y,-u,.72+r*.21,-d);return x
 }
 W.rows(-10,154,8.7,(i,u,d,a,b)=>{u+=a*5;island(u,d,7+a*8,b*5-2,1.8+2*b,i%3!=1)});
 for(const [u,d,o,y,r] of [[5,1,2,0,2.4],[9,-1,2,0,2],[26,1,2.2,-.47,2.45],[31,-1,2.4,-1.7,2.7],[39,1,2.3,.25,2.6],[46,-1,2.7,-.5,3],[58,-1,2.3,-.1,2.3],[62,1,1.8,0,2.2],[73,-1,2.4,-.4,2.6],[79,1,3,.2,2.6],[90,-1,3,-.1,2.5],[111,1,3.8,0,3.1],[117,-1,2.6,-.22,2.7],[128,1,2.5,-1,2.5],[141,-1,2.8,.3,2.7],[149,1,2.9,-.13,2.7]])island(u,d,o,y,r);
 for(const [u,d,o,s] of [[12,1,4.56,.91],[36,1,5.7,.98],[69,-1,5.4,.97],[88.5,1,3.1,.93],[99,-1,3.7,1.02],[109.8,1,2.94,1.05],[111.1,-1,3.15,1.16],[124,1,6.8,.95],[150,-1,5.8,.84]]){
  const y=u>=97&&u<114?-3.98:-1.55,x=island(u,d,o,y,s*3.2,false);at(u).copy(hallB,x,y+.08,-u,s,-d*.39)
 }
 for(const [u,d] of [[10,-1],[29,-1],[42,1],[56,1],[63,-1],[84,-1],[87,1],[91,-1],[105,-1],[107,1],[119,1],[127,-1],[138,-1],[142,1],[146,-1],[152,1]]){
  const x=edge(u,d,.66),B=at(u);rock(B,x,-.18,-u,1.03,3.3);tower(B,x,0,-u,.84+H(u)*.36,d)
 }
 for(const [u,d] of [[145.8,1],[146.8,-1],[53,-1],[60,1],[94,1],[131,1],[140,1], [149,-1]]){
  const x=edge(u,d,1.23),B=at(u);rock(B,x,-.1,-u,1.73,4);B.copy(D,x,u>143?-1.14:0,-u,1.12,-d*.4)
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
  const x=d*(3+H(i+d)*10),z=-BU-18-i*2,y=.24+H(i+d*51)*7;rock(A,x,y,z,1.24+H(i*4)*1.26,13);if(i%2)pine(A,x,y,z,1.45,d)
 }
 for(const d of [-1,1]){
  const u=64.65,x=edge(u,d,.5),B=at(u);
  rock(B,x,-.18,-u,1.37,5);tower(B,x,-.28,-u,.74,-d);
  const F=at(30);silks(F,edge(30,d,.28),1.41,-30,.91,d);bell(F,edge(30,d,.28),1.34,-30,1.1)
 }
 for(const {B,c} of groups)if(B.w.length){const m=mesh(B,M);m.castShadow=true;c.g.add(m)}
 shafts(W,Array.from({length:21},(_,i)=>({u:i*4+H(i),x:cx(-i*4)+H(i*17)*8-4,y:-.5,s:10,w:.86+.93*H(i+3)})),0xcfcc9c)
}
