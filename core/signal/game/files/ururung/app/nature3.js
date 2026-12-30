// 불가마의 돌과 쇠. 한 구역의 물건을 한 벌로 묶는다
import * as T from 'three';
import {cx,hw,BU,BR,DOOR,peek} from './level.js';
import {tile,NOISE} from './ground.js';
import {wind,foot} from './nature.js';
import {X} from './state.js';
const {sin,cos,PI}=Math,tau=2*PI,hash=i=>{const a=sin(i*47.19+1.3)*31415.92;return a-Math.floor(a)};
const black=0x373943,iron=0x697586,edge=0xb8c9d1,brass=0xe5ac5c,oak=0x99502c,brick=0xaf5540,stone=0x665453;
const col=new T.Color,v=new T.Vector3;
class Batch{
 constructor(){this.p=[];this.c=[];this.uv=[];this.k=[];this.i=[]}
 point(x,y,z,u,w,c,l,k){
  this.p.push(x,y,z);this.uv.push(u,w);this.k.push(k);col.set(c);
  this.c.push(col.r*l,col.g*l,col.b*l)
 }
 // 한 물건을 다 짠 뒤 자리에 옮긴다
 place(x,y,z,ry,s,make,rz=0,rx=0){
  const a=this.p.length;make();
  const rot=new T.Euler(rx,ry,rz,'YXZ'),m=new T.Matrix4().makeRotationFromEuler(rot);
  for(let i=a;i<this.p.length;i+=3)v.fromArray(this.p,i).multiplyScalar(s).applyMatrix4(m).set(v.x+x,v.y+y,v.z+z).toArray(this.p,i)
 }
 // 굵기가 다른 층을 잇고 양 끝을 막는다
 loft(x,y,z,loop,rows,c,k=0){
  const n=loop.length,uv=k==2?2.8:1.56,ref=rows[Math.floor(rows.length/2)];
  let u=0;
  for(let j=0;j<rows.length;j++){
   const [h,w,d,l=1,cc=c]=rows[j],a=this.p.length/3;
   u=0;
   for(let i=0;i<=n;i++){
    const [dx,dz]=loop[i%n];
    if(i){const [px,pz]=loop[i-1];u+=Math.hypot((dx-px)*ref[1],(dz-pz)*ref[2])}
    this.point(x+dx*w,y+h,z+dz*d,u/uv,h/uv,cc,l,k);
    if(j&&i){const b=a+i-1;this.i.push(b-n-1,b,b+1,b-n-1,b+1,b-n)}
   }
  }
  for(const j of [0,rows.length-1]){
   const [h,w,d,l=1,cc=c]=rows[j],a=this.p.length/3;
   for(const [dx,dz] of loop)this.point(x+dx*w,y+h,z+dz*d,(x+dx*w)/uv,(z+dz*d)/uv,cc,l,k);
   for(let i=1;i<n-1;i++)j?this.i.push(a,a+i+1,a+i):this.i.push(a,a+i,a+i+1)
  }
 }
 box(x,y,z,w,h,d,c,b=.04,k=0){
  const a=w*.5,t=d*.5,e=h*.5,r=Math.min(b,a*.6,t*.6),q=Math.min(r,e*.68),f=1-r/a,g=1-r/t;
  this.loft(x,y,z,[[1,-g],[1,g],[f,1],[-f,1],[-1,g],[-1,-g],[-f,-1],[f,-1]],
   [[-e,a-q,t-q,.48],[-e+q,a,t,.73],[e-q,a,t,1],[e,a-q,t-q,1.27]],c,k)
 }
 round(x,y,z,rows,c,k=0,n=12,rough=0){
  const seed=this.i.length;
  this.loft(x,y,z,Array.from({length:n},(_,i)=>{const a=tau*i/n,r=1+rough*(hash(i+seed)-.5);return [r*cos(a),r*sin(a)]}),
   rows.map(([h,r,l,t,d=r])=>[h,r,d,l,t]),c,k)
 }
 post(x,y,z,r,h,c,k=0,n=10){
  this.round(x,y,z,[[0,r,.55],[h,r,1.13]],c,k,n)
 }
 geo(){
  const g=new T.BufferGeometry;
  for(const [name,arr,d] of [['position',this.p,3],['color',this.c,3],['uv',this.uv,2],['finish',this.k,1]])g.setAttribute(name,new T.Float32BufferAttribute(arr,d));
  g.setIndex(this.i);g.computeVertexNormals();return g
 }
}
// 쇠, 나무, 벽돌은 그림의 세 색을 나눠 쓴다. 뜨거운 곳은 안에서 빛난다
function skin(){
 const m=new T.MeshLambertMaterial({map:tile('3skin',false),flatShading:true,vertexColors:true});
 m.onBeforeCompile=s=>{
  s.uniforms.fireTime=wind;
  s.vertexShader='attribute float finish;varying float fk;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nfk=finish;');
  s.fragmentShader='uniform float fireTime;varying float fk;\n'+s.fragmentShader.replace('#include <common>','#include <common>\n'+NOISE).replace('#include <map_fragment>',`
   vec3 pat=texture2D(map,vMapUv).rgb;
   float flake=fk<.5?pat.r:fk<1.5?pat.g:pat.b;
   diffuseColor.rgb*=max(.14,flake*1.75-.28);
  `).replace('#include <opaque_fragment>',`
   if(fk>3.5){
    vec2 p=vMapUv;
    float t=fireTime;
    float f=zf(p*vec2(6.,2.5)+vec2(sin(p.y*6.-t*3.)*.32,-t*1.87));
    float h=p.y+.93*pow(abs(p.x-.5)*2.,3.)*(.28+p.y)-f*.87;
    outgoingLight=mix(vec3(.035,.006,.008),vec3(1.,.039,.004),1.-smoothstep(.18,.62,h));
    outgoingLight+=vec3(.56,.57,.015)*(1.-smoothstep(-.16,.18,h))+vec3(.3,.45,.23)*(1.-smoothstep(-.41,-.032,h));
   }else if(fk>2.5){
    float t=fireTime;
    float f=zf(vMapUv*vec2(7.,3.)-vec2(0.,t*1.4));
    outgoingLight=vColor.rgb*(.56+1.16*f);
   }
   #include <opaque_fragment>`)
 };return m
}
function mesh(B,m=skin()){const o=new T.Mesh(B.geo(),m);o.receiveShadow=true;return o}
function coal(B,x,y,z,r){
 B.round(x,y,z,[[-r*.55,r*.8,.36],[r*.22,r,1],[r*.7,r*.64,1.25]],0x414351,0,6,.5)
}
export function heap(side){
 const B=new Batch;
 B.round(0,0,0,[[.015,.58,.42],[.11,.42,.88],[.22,.19,1.13]],0x586477,0,10,.24);
 for(let i=0;i<16;i++){
  const a=i*2.4,r=.121*Math.sqrt(i),x=r*cos(a),z=r*sin(a);
  B.place(x,.303-.45*r,z,a+.3,1,()=>{
   if(i%4==1)B.box(0,.038,0,.32,.054,.116,side=='a'?0x67768b:0x877969,.025);
   else if(i%2==0){
    B.box(0,0,0,.34,.144,.155,black,.05,1);
    const a=B.p.length/3;
    for(const [x,z] of [[.116,-.05],[.115,.05],[.15,.04],[.15,-.048],[-.139,-.01],[-.13,.012],[.076,.021],[.095,.007]])
     B.point(x,.074,z,x*4,z*5,x>.1?0x727d89:0x1d1f24,1,1);
    for(const j of [a,a+4])B.i.push(j,j+1,j+2,j,j+2,j+3)
   }
   else coal(B,0,0,0,.09+hash(i)*.105)
  },.38*sin(i))
 }
 // 더미 너비와 부딪히는 자리는 두고 예고 밑으로 누른다
 const mat=skin(),old=mat.onBeforeCompile;
 mat.customProgramCacheKey=()=>'forgeCoal';
 mat.onBeforeCompile=s=>{
  old(s);
  s.vertexShader=s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   transformed.y=clamp(.027+.028*transformed.y,.022,.039)/max(.2,instanceMatrix[1].y);`)
 };
 return {geo:B.geo(),mat,colors:['#383338','#5a5961','#b4a699','#858f95']}
}
// 떨어지는 부품은 판을 떠날 때 한꺼번에 비운다
const props=new Map;
function prop(key,make){
 if(!props.has(key)){const b=new Batch;make(b);props.set(key,mesh(b))}
 return props.get(key).clone()
}
export function free(W){
 W.forgeHeat.dispose();
 const map=this.filings.map,key='land'+map.uuid;
 // 이 그림을 쓰던 착지판도 같이 비운다
 const live=X.fx.live;
 for(let i=live.length-1;i>=0;i--){
  const m=live[i].m;
  if(m.userData.k!==key)continue;
  m.removeFromParent();m.geometry.dispose();m.material.dispose();live.splice(i,1)
 }
 for(const m of X.fx.pool[key]||[]){m.geometry.dispose();m.material.dispose()}
 delete X.fx.pool[key];map.dispose();this.filings=null;
 for(const p of props.values()){p.geometry.dispose();p.material.dispose()}props.clear();this.hm=null
}
export function lump(){return prop('lump',B=>{
 B.round(0,0,0,[[-.56,.23],[-.22,.52],[.32,.49],[.52,.25]],0xff4316,3,10,.19);
 for(let i=0;i<15;i++){
  const a=i*2.4,y=(i-7)/18,r=Math.sqrt(.185-y*y);
  coal(B,r*sin(a),y,r*cos(a),.21)
 }
})}
export function lavaRock(){const q=lump();q.scale.setScalar(1.19);return q}
export function ironBall(){return prop('ball',B=>{
 B.round(0,0,0,Array.from({length:11},(_,i)=>[-.92*cos(i*PI/10),.92*sin(i*PI/10)+.001,.63+i*.06]),iron,0,18);
 for(const a of [0,PI/2])B.place(0,0,0,a,1,()=>{
  for(let i=0;i<16;i++)B.place(0,0,0,0,1,()=>{
   B.box(0,.902,0,.395,.124,.19,i%4?brass:black,.036);
   if(i%2)B.post(0,.945,0,.084,.06,edge,0,6)
  },i*PI/8)
 })
})}
export function hammer(){
 const B=new Batch;
 B.box(0,.51,0,3,.98,2.4,0x586677,.16);
 B.box(0,.93,0,1.66,.159,1.73,black,.078);
 for(const d of [-1,1])for(const e of [-1,1]){
  B.post(.65*d,.99,.67*e,.092,.091,brass,0,6);
  B.box(.59*d,.625,1.192*e,.075,.41,.042,black,.017)
 }
 B.box(0,.2,0,3.12,.2,2.52,black,.085);
 B.box(0,.325,0,3.05,.055,2.45,edge,.024);
 for(const s of [-1,1]){
  B.box(s*1.035,.63,0,.32,.8,2.47,black,.075);
  B.box(s*1.035,.67,0,.19,.79,2.49,brass,.045);
  for(const z of [-.86,.86])B.post(s*1.035,1.04,z,.093,.075,edge,0,6);
  for(const z of [-1,1])B.place(s*1.035,.65,z*1.225,0,1,()=>B.post(0,0,0,.085,.065,edge,0,6),0,z*PI/2)
 }
 B.round(0,.9,0,[[0,.25],[.55,.24],[2.4,.212],[4.86,.24],[5,.22]],0xbc7037,1,14);
 for(const y of [1,1.37,2.96,4.56,5.69])B.round(0,y,0,[[0,.31],[.045,.326],[.15,.318],[.19,.29]],y==1?brass:black);
 B.round(0,.99,0,[[0,.61],[.12,.56],[.2,.41],[.35,.35]],iron,0,8);
 const mat=peek(skin(),.52),old=mat.onBeforeCompile;
 mat.customProgramCacheKey=()=>'forgeHammer';
 mat.onBeforeCompile=s=>{
  old(s);s.uniforms.step3=foot;
  s.vertexShader='varying vec3 hit3;varying float shaft3;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nhit3=(modelMatrix*vec4(position,1.)).xyz;shaft3=position.y;');
  s.fragmentShader='varying vec3 hit3;varying float shaft3;uniform vec4 step3;\n'+s.fragmentShader.replace('vec3 pat=',`
   if(hit3.z>step3.y-.18){
    float back3=hit3.z-step3.y;
    float past=max(smoothstep(.18,1.76,back3)*smoothstep(.94,1.27,shaft3),smoothstep(.81,2.36,back3));
    if(past*.97>fract(dot(floor(gl_FragCoord.xy),vec2(.3125,.25)))+.03)discard;
    float a=length(vec2((hit3.x-step3.x)*.97,hit3.y-.74*(hit3.z-step3.y)-.69));
    if(a<1.25+fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25)))*.36)discard;
   }
   vec3 pat=`).replace('#include <opaque_fragment>',`
   outgoingLight/=1.+.8*max(0.,max(outgoingLight.r,max(outgoingLight.g,outgoingLight.b))-.59);
   #include <opaque_fragment>`)
 };
 const m=mesh(B,mat);m.castShadow=true;return m
}
export function plate(){
 const B=new Batch;
 B.box(0,-.053,0,3.12,.16,2.52,0x212734,.075);
 B.box(0,-.026,0,2.89,.117,2.29,0x344154,.055);
 // 망치코 아래로 패인 쇠와 눌려 번들거리는 턱
 for(let i=0;i<23;i++){
  const x=(hash(i+1)-.5)*2.22,z=(hash(i+32)-.5)*1.54,r=.024+.105*hash(52+i);
  B.place(x,.0326,z,hash(i)*1.7,1,()=>{
   const a=B.p.length/3;
   for(const [p,q,l] of [[-.93,-.35,.6],[-.76,.39,.78],[.57,.5,.77],[1,.21,.6],[.78,-.48,.53],[-.8,.55,1.8],[.61,.67,1.96],[1.05,.33,1.4]])
    B.point(p*r,.002,q*r,x+p*r,z+q*r,0x38495d,l,0);
   for(const j of [0,1,2,0,2,3,0,3,4,1,5,6,1,6,2,2,6,7,2,7,3])B.i.push(a+j)
  })
 }
 for(const s of [-1,1]){
  B.box(0,.031,s*1.07,2.66,.009,.043,0x8c8074,.003);
  for(const t of [-1,1])B.post(s*1.3,.031,t*.92,.074,.009,brass,0,6)
 }
 return mesh(B)
}
// 두 고리가 번갈아 옆을 본다
function chain(B,x,y,z,w,sag,n,r=.105){
 for(let i=0;i<=n;i++){
  const t=i/n,a=Math.atan2((4*t-2)*sag,w/2);
  B.place(x+w*(t-.5),y-sag*4*t*(1-t),z,0,r,()=>{
   const j=B.p.length/3;
   for(let h=0;h<8;h++){
    const b=tau*h/8;
    for(const [k,d,l] of [[.55,0,.5],[.8,.31,1.48],[1.12,0,.8],[.8,-.31,.48]]){
     B.point(cos(b)*(k+.55),sin(b)*k,d,cos(b),sin(b),i%6?iron:brass,l,0)
    }
    for(let q=0;q<4;q++){
     const m=j+h*4,p=j+(h+1)%8*4,u=(q+1)%4;
     B.i.push(m+q,m+u,p+q,m+u,p+u,p+q)
    }
   }
  },a,i%2?.88:-.22)
 }
}
function tool(B,x,y,z,tongs,tilt,s=1){
 B.place(x,y,z,0,s,()=>{
  if(tongs){
   for(const d of [-1,1]){
    B.place(0,-.72,0,0,1,()=>B.post(0,-.19,0,.043,.97,iron,0,7),d*.26);
    B.place(d*.086,-.92,0,0,1,()=>B.box(0,0,0,.078,.25,.09,edge,.02),-d*.52)
   }
   B.box(0,-.72,.02,.14,.14,.12,brass)
  }else{
   B.post(0,-.91,0,.057,.91,oak,1);B.box(0,-.79,0,.61,.26,.26,iron,.056);
   B.box(-.23,-.79,0,.135,.29,.29,edge);B.box(0,-.79,0,.12,.3,.28,brass)
  }
 },tilt)
}
// 화덕 안에서 솟는 불
function fire(B,x,y,z,w,h,k=4){
 const j=B.p.length/3;
 for(const [u,v] of [[0,0],[1,0],[1,1],[0,1]])B.point(x+(u-.5)*w,y+h*v,z,u,v,0xffffff,1,k);
 B.i.push(j,j+1,j+2,j,j+2,j+3)
}
function arch(B,x,y,z,s,face=false){
 B.place(x,y,z,0,s,()=>{
  B.box(0,.88,0,1.84,1.64,.25,black,.13);
  fire(B,0,.18,.14,1.52,1.55);
  for(const d of [-1,1])B.box(d*.91,.51,.16,.36,.95,.48,0x905140,.068);
  for(let i=-4;i<=4;i++)B.place(0,.89,.15,0,1,()=>{
   B.box(0,.93,0,.354,i?.42:.54,.48,i?i%2?0xad694b:0xc47a54:brass,.057)
  },i*PI/8);
  B.box(0,.14,.28,2.32,.22,.85,black,.08);
  for(let i=-2;i<=2;i++)B.post(i*.28,.24,.34,.04,.44,black,0,6);
  B.box(0,.53,.34,1.73,.083,.13,iron);
  if(face)for(const d of [-1,1])B.place(d*.54,2.03,.19,0,1,()=>{
   B.box(0,0,0,.54,.2,.19,0xffed65,.075,3);B.box(0,.14,.048,.79,.21,.22,black,.05)
  },d*.34)
 })
}
function kiln(B,face=false){
 B.round(0,0,-.55,[[0,1.47,.47],[.28,1.56],[1.96,1.37],[2.43,1.18],[2.95,.68],[4.57,.57]],brick,2,14);
 for(const [y,r] of [[.12,1.55],[2.31,1.27],[2.98,.73],[4.25,.68]])B.round(0,y,-.55,[[0,r],[.05,r+.06],[.2,r+.06],[.24,r]],black);
 B.round(0,4.42,-.55,[[0,.76],[.12,.79],[.21,.7],[.21,.49],[.1,.48]],iron);
 B.post(0,4.51,-.55,.49,.02,0xff5422,3);
 arch(B,0,.12,.94,1,face);
 for(const d of [-1,1])B.box(d*1.11,1.19,.36,.3,2.45,.55,black,.075)
}
export function stoveMouth(){
 const B=new Batch;B.place(0,0,-.68,0,.765,()=>kiln(B,true));
 return mesh(B,peek(skin(),.7))
}
export function gateMake(u,boss){
 const B=new Batch,h=boss?3.75:3.44;
 for(const d of [-1,1]){
  const x=d*3.45;
  B.box(x,h*.6,0,1.52,h*1.2,1.68,brick,.13,2);
  B.box(x,h+.91,0,1.18,1.8,1.29,brick,.13,2);
  for(const [y,w] of [[.22,1.99],[.55,1.81],[h-.43,1.76],[h+.58,1.74],[h+1.77,1.5]])B.box(x,y,0,w,.29,w,black,.074);
  for(const y of [.72,h-.26,h+1.61])B.box(x,y,0,1.78,.09,1.79,brass);
  arch(B,x,.55,.93,.73);
  B.place(d*2.65,h-.46,0,0,1,()=>B.box(0,0,0,.31,1.86,.79,oak,.04,1),-d*.81);
  if(boss)for(const q of [-1,1])B.post(x+q*.46,h+.79,.74,.115,1.46,brass)
 }
 B.box(0,h,.04,9.4,.82,1.46,boss?iron:oak,.125,boss?0:1);
 for(const y of [h-.39,h+.39])B.box(0,y,0,9.37,.135,1.55,black);
 for(const x of [-4.3,-2.49,-1.81,1.81,2.49,4.3]){
  B.box(x,h,0,.31,1.09,1.65,black,.07);
  for(const t of [-.26,.26])B.place(x,h+t,.81,0,1,()=>B.post(0,0,0,.089,.092,brass,0,6),0,PI/2)
 }
 chain(B,0,h-.16,.97,5.22,boss?.86:.63,23,.112);
 for(const d of [-1,1])tool(B,d*1.7,h-.52,1.05,d<0,d*.17,.84);
 B.place(0,h,.92,0,1,()=>{
  B.box(0,0,0,1.39,1.39,.34,brass,.095);
  B.box(0,0,.12,1.23,1.23,.29,black,.088)
 },PI/4);
 if(boss){arch(B,0,h-.68,1.2,.63,true);chain(B,0,h+.29,.86,8.52,.49,30,.13)}
 else for(const d of [-1,1])tool(B,-d*.29,h-.33,1.28+d*.046,false,d*2.43,1.13);
 const m=skin(),old=m.onBeforeCompile;
 if(!boss){
  m.customProgramCacheKey=()=>'forgeLintel';
  m.onBeforeCompile=s=>{
   old(s);
   s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
    diffuseColor.a*=mix(.088,1.,smoothstep(.45,.95,opacity));
    #include <opaque_fragment>`)
  }
 }
 return mesh(B,m)
}
function anvil(B){
 B.round(0,0,0,[[0,.65,.48],[.28,.54],[.8,.49],[.9,.51]],oak,1,13,.13);
 for(const y of [.2,.68])B.post(0,y,0,y<.5?.62:.554,.09,black,0,13);
 B.round(0,.86,0,[[0,.55,.58,iron,.34],[.13,.49,1,iron,.32],[.33,.25,1,black,.23],[.56,.34,1,iron,.26]],iron,0,8);
 B.box(0,1.5,0,1.38,.32,.6,iron,.066);B.box(0,1.66,0,1.45,.09,.65,edge);
 B.place(.61,1.51,0,0,1,()=>B.round(0,0,0,[[0,.22],[.32,.154],[.65,.025]],iron),-1.43);
 B.box(-.38,1.74,0,.38,.075,.17,brass)
}
function trough(B){
 B.round(0,0,0,[[0,.52,.4],[.82,.68],[.89,.68],[.89,.61],[.73,.59,.43]],oak,1,15);
 for(const y of [.14,.68])B.post(0,y,0,.58+y*.13,.095,black,0,15);
 B.post(0,.77,0,.607,.017,0x528590,0,16);
 B.place(0,.78,.02,.42,1,()=>B.box(.23,.05,0,.98,.08,.126,edge),.28)
}
function bellows(B){
 B.box(0,.21,0,1.87,.38,1.18,oak,.08,1);
 for(let i=0;i<4;i++)B.place(.08,.42+i*.153,0,0,1,()=>{
  B.round(0,0,0,[[0,.7,.52,oak,.44],[.085,.85,1,0xa84424,.58],[.167,.72,.71,oak,.48]],oak,1)
 },i*.054);
 B.place(.13,1.07,0,0,1,()=>{B.box(0,0,0,1.68,.135,1.08,oak,.064,1);B.box(.82,0,0,1.17,.12,.19,brass)},.23);
 B.place(-.48,.54,0,0,1,()=>B.round(0,0,0,[[0,.34],[.28,.27],[.96,.114]],iron),1.61)
}
function rack(B){
 for(const s of [-1,1]){
  B.box(s*.98,1.26,0,.19,2.59,.23,oak,.035,1);B.box(s*.98,.18,0,.35,.38,.47,black)
 }
 for(const h of [.84,2.19])B.box(0,h,0,2.48,.28,.22,oak,.045,1);
 for(let i=-2;i<=2;i++){
  B.box(i*.4,2.23,.17,.1,.1,.29,brass);
  tool(B,i*.4,2.23,.24,i%2==0,i*.07,.91)
 }
}
// 풀무 옆은 시렁을 낮춰 연장 끝이 보이게 한다
function pegboard(B){
 for(const d of [-1,1])B.box(d*.72,1.02,0,.112,2.13,.18,black);
 B.box(0,1.25,-.08,1.59,1.24,.12,0x573024,.045,1);
 B.box(0,1.92,0,1.79,.18,.21,oak,.042,1);
 for(const x of [-.48,0,.48]){
  B.box(x,1.85,.14,.11,.093,.25,brass);
  if(x){
   for(const d of [-1,1])B.place(x,1.06,.23,0,1,()=>{
    B.post(0,-.24,0,.047,1.05,edge,0,6);
    B.place(0,-.23,0,0,1,()=>B.box(0,-.086,0,.083,.21,.092,iron),-d*.81)
   },d*.204);
   B.box(x,1.06,.28,.139,.133,.091,brass)
  }else tool(B,0,1.87,.24,false,-.04,1.16)
 }
}
function stock(B){
 for(let i=0;i<6;i++)B.box((i<3?i-1:i<5?i-3.5:0)*.45,.11+(i<3?0:i<5?1:2)*.22,0,.42,.213,.97,i==4?brass:iron,.058);
 for(let i=0;i<12;i++)coal(B,.64+hash(i)*.77,.13+hash(i+4)*.24,hash(i+28)-.49,.21)
}
// 쇠바퀴의 테와 바퀴살은 따로 잇는다
function wheel(B){
 const j=B.p.length/3,n=14;
 for(let i=0;i<n;i++){
  const a=i*tau/n;
  for(const [r,z,c,l] of [[.47,-.1,black,.52],[.45,.096,oak,.78],[.54,.122,0xc6894b,1.18],[.61,.098,iron,1.23],[.63,-.067,black,.8],[.59,-.11,black,.63]])
   B.point(r*cos(a),r*sin(a),z,i/n*3,z,c,l,0);
  for(let k=0;k<6;k++){
   const x=j+i*6,y=j+((i+1)%n)*6,q=(k+1)%6;
   B.i.push(x+k,x+q,y+k,y+k,x+q,y+q)
  }
 }
 for(let i=0;i<4;i++)B.place(0,0,0,0,1,()=>B.box(0,0,0,.082,1,.1,oak,.025,1),i*PI/4);
 B.place(0,0,0,0,1,()=>{
  B.post(0,-.13,0,.174,.31,black);B.post(0,.17,0,.103,.06,brass,0,8)
 },0,PI/2)
}
function billets(B){
 for(let j=0;j<4;j++)for(let i=0;i<4-j;i++){
  const x=(i-(3-j)*.5)*.405;
  B.box(x,.125+j*.248,.11*sin(i+3*j),.396,.247,1.15,i==1&&j==1?brass:(i+j)%3?iron:edge,.057)
 }
}
function cart(B){
 B.box(0,.67,0,2.02,.21,1.13,black,.058);
 for(const d of [-1,1]){
  for(const y of [.89,1.16])B.box(0,y,d*.51,2.16,.251,.122,0xba6638,.037,1);
  for(const t of [-1,1]){
   B.box(t*.84,1.01,d*.57,.14,.73,.14,black,.026);
   B.box(t*.84,1.23,d*.644,.085,.09,.035,brass,.015)
  }
  B.box(d*.98,1.02,0,.12,.58,1.13,oak,.04,1);
  B.place(-.13,.63,.72*d,d>0?0:PI,1,()=>wheel(B));
  B.place(1.49,.52,d*.39,0,1,()=>B.box(0,0,0,1.53,.122,.127,oak,.03,1),-.22)
 }
 for(let i=0;i<8;i++)B.place((i%4-1.5)*.39,1.26+Math.floor(i/4)*.237,0,.11*sin(i),1,()=>{
  B.box(0,0,0,.374,.221,.83,i==5?brass:i%3?iron:edge,.048)
 },.12*cos(i))
 B.box(0,1.655,.06,1.07,.17,.34,edge,.062)
}
// 길이 모이는 곳에 운반장과 작업대를 둔다
function workbench(B,u,d,side,smoke){
 const set=(make,off,angle,s,depth=1.8,width=2.25)=>{
  const x=side(u,off);
  B.place(x,-.21,-u,angle,s,()=>{
   B.box(0,-.19,0,width,.85,depth,stone,.105,2);
   B.place(0,.23,0,0,1,()=>make(B))
  });
  if(make==kiln)smoke.push([x+sin(angle)*1.46*s,1.07*s,-u+cos(angle)*1.46*s,s])
 };
 if(u>=55&&u<67){
  if(u==56.5)set(stock,.86,-d*1.26,1.08);
  if(u==59.5)set(stock,1.16,-d*1.26,1.11);
  if(u==62.5)set(kiln,1.26,-d*.91,1.01,3.16,3.16);
  if(u==64.5&&d==-1)set(billets,1.31,.65,1.3);
  if(u==65.5&&d==1)set(cart,.89,-1.04,1.05,1.82,2.32);
  if(u==66.5&&d==-1)set(billets,1.13,.29,1.16);
  return true
 }
 if(u>=107&&u<115){
  if(d>0){
   if(u==107.5)set(kiln,1.56,-1.11,.98,3.2,3.3);
   if(u==109.5)set(anvil,.73,-.61,1.22,1.62,1.62);
   if(u==112.5)set(bellows,.76,-1.04,1.01);
   if(u==110.5)set(pegboard,1.04,-.27,.95,1.69,1.93);
  }else{
   if(u==108.5)set(rack,1.04,1.32,1.04);
   if(u==111.5)set(anvil,.57,1.02,1.16,1.55,1.65);
   if(u==113.5)set(kiln,1.51,1.18,.96,3.26,3.3)
  }
  return true
 }
 return false
}
function strut(B){
 B.box(0,2.75,0,.55,6.4,.56,oak,.063,1);
 for(const y of [.18,.65,3.6,4.14,5.8])B.box(0,y,0,.7,.19,.71,black);
 B.box(0,4,0,.81,.52,2.49,oak,.055,1);
 for(const d of [-1,1])B.place(0,3.39,d*.6,0,1,()=>B.box(0,0,0,.27,1.67,.32,oak,.045,1),0,d*.65)
}
// 석축 밖으로 흐르는 쇳물과 막 식은 쇠껍질
function channel(W){
 const m=new T.MeshBasicMaterial({map:tile('3slag')});
 m.onBeforeCompile=s=>{
  s.uniforms.fireTime=wind;
  s.vertexShader='varying vec2 poolPos;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   poolPos=position.xz+vec2(0.,${(BU-91).toFixed(2)});
   transformed.y-=.76*(1.-smoothstep(8.,12.,poolPos.y));`);
  s.fragmentShader='uniform float fireTime;varying vec2 poolPos;\n'+s.fragmentShader.replace('#include <common>','#include <common>\n'+NOISE).replace('#include <map_fragment>',`
   vec2 p=vMapUv;
   p.y+=fireTime*.055;
   float a=zf(p*vec2(4.,1.5));
   float b=zf(p*vec2(14.,5.)+a*2.);
   float heat=.6*a+.4*b;
   vec3 crust=texture2D(map,p*.57).rgb*vec3(.86,.27,.24);
   diffuseColor.rgb=mix(crust,vec3(.72,.023,.014),smoothstep(.28,.49,heat));
   diffuseColor.rgb+=vec3(.68,.65,.042)*smoothstep(.46,.73,heat);
   diffuseColor.rgb+=vec3(.17,.21,.04)*smoothstep(.78,.97,b);
   float skin3=smoothstep(.34,.59,heat+.14*(b-.5));
   diffuseColor.rgb=mix(crust*.72,diffuseColor.rgb,skin3);
   if(poolPos.y<9.){
    float bank=length(poolPos)-12.;
    float eddy=zf(poolPos*vec2(.98,1.97)+vec2(.11*fireTime,b*.57));
    float ripple=sin(eddy*29.+a*6.+fireTime*1.2)*.11;
    float thin=smoothstep(.29,.67,.39*heat+.61*eddy+ripple);
    vec3 iron3=mix(vec3(.18,.006,.013),vec3(1.19,.044,.008),thin);
    iron3+=vec3(.43,.68,.051)*smoothstep(.66,.95,thin)*(.41+.59*b);
    diffuseColor.rgb=iron3*(.24+.76*smoothstep(.36,1.38,bank));
   }
  `)
 };
 const q=new T.Mesh(new T.PlaneGeometry(58,228,1,76).rotateX(-PI/2),m);
 q.position.set(0,-.19,-91);
 const uv=q.geometry.attributes.uv;
 for(let i=0;i<uv.count;i++)uv.setXY(i,uv.getX(i)*18,uv.getY(i)*66);
 W.s.add(q)
}
// 큰 화덕의 쇠살은 마지막 무리가 쓰러질 때 위로 걷힌다
function furnace(W,spots){
 const u=145,x=cx(-u),B=new Batch,face=new Batch;
 for(const d of [-1,1]){
  B.box(4.36*d,3.86,-.76,2.25,8.1,2.13,brick,.18,2);
  B.box(5.61*d,2.7,-.62,.84,6.17,1.35,black,.13);
  for(const h of [.34,2.68,5.36,7.28]){
   B.box(4.42*d,h,-.69,2.6,.49,2.63,black,.11);
   B.box(4.42*d,h+.17,-.68,2.62,.086,2.64,brass,.03);
   for(const t of [-1,1])B.place(4.42*d+t*.87,h,.6,0,1,()=>B.post(0,0,0,.11,.13,brass,0,6),0,PI/2)
  }
  for(let i=0;i<3;i++)B.box(3.66*d,.46+.86*i,.46,1.02,.844,.91,i==1?brick:0xb86b43,.09,2);
  B.place(4.87*d,3.93,.83,0,1,()=>chain(B,0,0,0,7.1,0,26,.18),PI/2);
  B.box(3.21*d,1.41,.97,.085,2.59,.14,0xff9b35,.025,3)
 }
 B.box(0,6.96,-.93,8.7,3.84,2.55,brick,.18,2);
 for(let i=-7;i<=7;i++){
  const a=i*PI/15;
  B.place(0,2.47,.35,0,1,()=>{
   B.box(0,3.69,0,.794,i?1.16:1.62,1.46,i%2?0xa54e34:0xcb8151,.089,2);
   B.box(0,3.16,.29,.636,.18,1.04,black,.05);
   B.box(0,3.067,.73,.56,.085,.14,0xffac36,.027,3)
  },a)
 }
 B.box(0,7.18,.52,11.3,.6,1.2,black,.13);
 chain(B,0,7.46,1.29,9.72,1.53,31,.23);
 face.box(0,3,-.3,6.66,6.09,.58,0x301c22,.12);
 fire(face,0,.05,.04,6.52,5.74);
 for(let i=-5;i<=5;i++){
  const h=1.35+.26*cos(i*1.3);
  face.box(i*.562,h*.5,.25,.144,h,.18,black,.049);
  face.round(i*.562,h,.25,[[0,.132],[.17,.132],[.46,.018]],iron,0,6)
 }
 for(const h of [.19,.97]){
  face.box(0,h,.32,6.67,.205,.21,black,.052);
  for(let i=-5;i<=5;i++)face.place(i*.562,h,.41,0,1,()=>face.post(0,0,0,.066,.072,brass,0,6),0,PI/2)
 }
 const m=peek(skin(),.87);
 W.draft={value:1};
 const shell=W.add(u,mesh(B,m));shell.position.set(x,0,-u);
 W.shutter=W.add(u,mesh(face,m));W.shutter.position.set(x,0,-u);
 shell.scale.y=W.shutter.scale.y=.78;
 spots.push([x,1.52,1.14-u,2.85])
}
function walls(W){
 const m=peek(new T.MeshLambertMaterial({map:tile('3wall'),normalMap:tile('3wall_n',false),vertexColors:true,side:T.DoubleSide}),.65);
 for(const chunk of W.chunks){
  const B=new Batch;
  for(const d of [-1,1]){
   for(let i=0;i<=12;i++){
    const u=chunk.u+i;
    for(const [j,[h,r,c]] of [[-1,4.3,0xe1633f],[1.6,4.48,0xf2905f],[3.36,4.65,0x977877],[6.7,5.5,0x53515c],[12,7,0x383848]].entries()){
     const a=B.p.length/3,x=cx(-u)+d*((u>154?Math.sqrt(Math.max(0,196-(u-BU)**2)):hw(-u))+r+hash(u*23+j+d)*1.32);
     B.point(x,h+hash(u+j)*.48,-u,h/5,u/5,c,1,0);
     if(i&&j)B.i.push(a,a-1,a-5,a-5,a-1,a-6)
    }
   }
  }
  chunk.g.add(mesh(B,m))
 }
}
function banks(W){
 const m=peek(skin(),.7),smoke=[];
 for(const c of W.chunks){
  const B=new Batch;
  for(const d of [-1,1])for(let i=0;i<12;i++){
   const u=c.u+i+.5,side=(u,off)=>cx(-u)+d*(hw(-u)+off),a=hash(u+13*d),b=hash(u*11+d);
   if(u>=DOOR-.6)continue;
   const x=side(u,.16),slope=side(u+.5,0)-side(u-.5,0);
   B.place(x,.025,-u,-Math.atan(slope),1,()=>{
    B.box(0,0,0,.47,.22+a*.18,Math.hypot(1,slope)+.04,stone,.078);
    if(b>.78)B.box(0,.13+a*.09,0,.51,.065,.25,iron,.03);
    if(a<.49&&(u<64||u>83))for(let j=0;j<3;j++)coal(B,-d*(.27+.19*hash(u+j)),.06,(j-1)*.19,.055+.11*hash(u*6+j))
   });
   if(Math.abs(u-87)<1.9||u>153||u>141&&u<147)continue;
   if(i==1||i==8){
    B.place(side(u,2.87),-.32,-u,-d*.93,1,()=>strut(B));
    if(i==1)B.place(side(u,2.69),3.91,-u-3.5,PI/2,1,()=>chain(B,0,0,0,7,1.3,24,.16))
   }
   if(workbench(B,u,d,side,smoke))continue;
   const j=(i+(d==1?3:0))%12;
   if(j!=0&&j!=4&&j!=7&&j!=10)continue;
   if(d==-1&&(Math.abs(u-95.7)<2||Math.abs(u-105.3)<2)||d==1&&Math.abs(u-100.5)<2)continue;
   const big=j==0||j==7&&u>121,k=big?kiln:[anvil,stock,bellows,trough,rack][Math.floor(a*5)],s=big?.91+b*.28:.85+b*.25;
   const xx=side(u,big?1.86*s:1.11),r=-d*(big?.89:.54+b*.65);
   B.place(xx,-.19,-u,r,s,()=>{
    B.box(0,.02,0,big?3.25:2.34,.44,big?3.3:1.82,stone,.13,2);
    B.place(0,.21,0,0,1,()=>k(B))
   });
   if(big)smoke.push([xx+sin(r)*1.46*s,1.07*s,-u+cos(r)*1.46*s,s])
  }
  if(B.i.length)c.g.add(mesh(B,m))
 }
 // 보스방은 원을 따라 돌턱 밖으로 가마를 밀어낸다
 for(let i=0;i<12;i++){
  const a=i*tau/12;
  if(i==6)continue;
  const B=new Batch,s=i%3?1.26:1.83,r=BR+2.55*s+1.06,x=sin(a)*r,u=BU+cos(a)*r;
  B.place(x,-.24,-u,-a,s,()=>{
   B.box(0,-.43,0,3.54,1.41,3.6,stone,.13,2);
   B.place(0,.26,0,0,1,()=>kiln(B,true));
   for(const d of [-1,1]){
    B.box(d*1.46,.19,1.29,.37,.23,1.87,black,.053);
    B.box(d*1.46,.32,1.31,.29,.044,1.91,0xff6322,.027,3);
    B.round(d*1.46,-.91,2.19,[[0,.24],[.38,.106],[.86,.101],[1.22,.151]],0xff4212,3,7,.13);
    B.round(d*1.46,-.88,2.29,[[0,.13],[.41,.044],[1.22,.06]],0xffce4f,3,6,.38);
    B.box(d*1.46,.41,.85,.47,.31,.56,brick,.041,2)
   }
   chain(B,0,3.64,1.34,4.66,.91,19,.134)
  });
  smoke.push([x-sin(a)*1.53*s,1.12*s,-u+cos(a)*1.53*s,s]);
  W.add(u,mesh(B,m))
 }
 const rim=new Batch;
 for(let i=-39;i<=39;i++){
  const a=i*tau/86;
  rim.place(sin(a)*12.19,0,-BU-cos(a)*12.19,-a,1,()=>rim.box(0,0,0,.91,.33,.5,stone,.065))
 }
 W.add(BU,mesh(rim,m));return smoke
}
// 깨진 판석 위로 얇게 덧댄 쇠판. 예고 아래에 묻는다
function repairs(W){
 const m=skin();
 for(const [u,dx,angle,w,n] of [[9,.95,.18,1.5,2],[21.8,-1.88,.12,1.35,2],[35,-1.25,-.23,1.44,1],[46,-1.84,.28,1.45,1],[53,1.23,-.41,1.71,3],[61,-.97,.02,1.1,1],[125,2.12,.31,1.16,1],[132,-1.88,-.34,1.91,2],[140.7,3.35,.22,1.46,1],[174.7,-1.58,.38,1.53,3]]){
  const B=new Batch;
  for(let i=0;i<n;i++){
   const z=(i-(n-1)*.5)*.58,h=w*(1-.13*hash(i+u));
   B.box(0,.016,z,h+.087,.016,.61,0x17202a,.083);
   B.box(0,.021,z,h,.019,.551,i%2?0x435264:0x384859,.071);
   for(const d of [-1,1]){
    B.box(0,.031,z+.229*d,h-.17,.003,.024,0x867564,.001);
    for(const t of [-1,1]){
     const x=t*(h/2-.146);
     B.post(x,.031,z+.14*d,.069,.004,0x30241d,0,8);
     B.post(x,.035,z+.14*d,.048,.006,0xb08659,0,6)
    }
   }
  }
  const o=W.add(u,mesh(B,m));o.position.set(cx(-u)+dx,0,-u);o.rotation.y=angle
 }
}
export function forge(W){
 const map=new T.TextureLoader().load('assets/t_3land.webp');map.colorSpace=T.SRGBColorSpace;
 W.stage.filings={map,shade:'#294d6c',dark:.36,color:'#ffffff',op:.82};
 X.fx.leafy=false;channel(W);walls(W);rig(W);repairs(W);const spots=banks(W);furnace(W,spots);
 for(const d of [-1,1])for(const u of [87,DOOR])spots.push([cx(-u)+d*3.45,1.24,1.47-u,.81]);
 for(const [u,d] of [[95.7,-1],[100.5,1],[105.3,-1]])spots.push([cx(-u)+d*(hw(-u)-.36),.87,-u,.84]);
 light(W,spots);haze(W,spots);sparks(W,spots)}
// 화구에서 떨어질수록 급히 식는 빛. 길 가운데는 비운다
function heatMap(spots){
 const w=320,h=2048,data=new Uint8Array(w*h);
 for(const [x,,z,size] of spots){
  if(size>2)continue; // 큰 화덕은 쇠살 사이로 비춘다
  const u=-z,a=x*10+w/2,b=(u+16)*10;
  const r=15*Math.min(1.32,size);
  for(let j=Math.max(0,Math.floor(b-r));j<Math.min(h,b+r);j++){
   for(let i=Math.max(0,Math.floor(a-r));i<Math.min(w,a+r);i++){
    const d=((i+.5-a)**2+(j+.5-b)**2)/(r*r);
    const k=j*w+i;
    data[k]=Math.max(data[k],Math.round(255*Math.max(0,1-d)**3))
   }
  }
 }
 const map=new T.DataTexture(data,w,h,T.RedFormat);
 map.magFilter=map.minFilter=T.LinearFilter;map.needsUpdate=true;return map
}
// 같은 간격으로 깎은 이와 여섯 갈래 바퀴살
const gears=`
vec3 wheel3(vec3 floor3,vec2 q,float teeth,float phase,float patina,float tip){
 if(tip>.28)return floor3;
 float pitch=teeth*.114;
 float d=tip+pitch;
 float a=atan(q.y,q.x)-phase;
 float t=abs(fract(a*teeth/6.2831853+.5)-.5)*.716;
 float profile=min(tip+.169,max(tip-.143,t-.156+.27*tip));
 float s=abs(fract(a*.95493+.5)-.5)*1.0472;
 float slot=min(min(d-.32*pitch,.68*pitch-d),sin(s)*d-.085*pitch);
 float face=max(profile,slot);
 float polish=.86+.14*cos(2.*a+.6)+.065*sin(4.*a);
 vec3 metal=vec3(.126,.167,.204)*polish*patina;
 float bevel=1.-smoothstep(.013,.054,abs(face+.048));
 metal+=vec3(.072,.084,.089)*bevel*(.65-.53*sin(a+phase+.54));
 metal*=.43+.57*smoothstep(.0,.041,-face);
 metal*=1.-.31*(1.-smoothstep(.0,.028,abs(d-.728*pitch)));
 metal+=vec3(.033,.042,.05)*(1.-smoothstep(.0,.024,abs(d-.75*pitch)));
 float hex=d*cos(mod(a+.524,1.0472)-.524);
 metal*=.44+.56*smoothstep(.024,.064,abs(d-.263*pitch));
 metal=mix(metal,vec3(.18,.19,.196)*patina*(.93-.25*sin(a)),1.-smoothstep(.162,.178,hex/pitch));
 metal*=.3+.7*smoothstep(.07,.09,hex/pitch);
 float pin=length(vec2(d-.783*pitch,s*d));
 metal*=.54+.46*smoothstep(.064,.092,pin);
 metal+=vec3(.114,.108,.086)*(1.-smoothstep(.034,.057,pin));
 // 바퀴살 아래 쇠 두께와 드리운 그늘
 float tilt=sin(a+phase);
 float drop=mix(tilt,sign(.5*pitch-d)*tilt,step(profile,slot));
 float side=(1.-smoothstep(.0,.086,face))*max(.0,drop);
 floor3=mix(floor3,vec3(.056,.079,.103)*patina,side);
 return mix(floor3,metal,1.-smoothstep(-.012,.013,face));
}`;
// 천창으로 비치는 빛과 화덕 앞의 달궈진 돌
function light(W,spots){
 const heat=W.forgeHeat=heatMap(spots);
 for(const L of [W.mt.a,W.mt.b]){
  const m=L.floor,old=m.onBeforeCompile,key=m.customProgramCacheKey();
  m.customProgramCacheKey=()=>key+'iron';
  m.onBeforeCompile=s=>{
   old(s);s.uniforms.heat3={value:heat};s.uniforms.ties={value:tile('3skin',false)};s.uniforms.truss={value:tile('3shade',false)};s.uniforms.fireTime=wind;
   s.uniforms.sweep3={value:tile('3sweep',false)};
   s.uniforms.seals={value:tile('3seals')};
   s.uniforms.stamps3={value:W.stage.hm.map(h=>new T.Vector2(h.p.x,h.p.z))};
   s.uniforms.draft=W.draft;
   // 돌판과 재의 크기와 결 방향을 따로 잡는다
   s.fragmentShader=s.fragmentShader.replace(/gu=gw\/[^;]+;gv=[^;]+;gk=[^;]+;/,`
    vec2 xy=gw-vec2(0.,-${BU.toFixed(2)});
    float r=length(xy);
    float side3=(1.-vColor.r)*6.25;
    float room=1.-smoothstep(11.,12.,r);
    float sideHeat=mix(side3,r*.084,room);
    float verge=smoothstep(.70,.88,sideHeat);
    float quiet=1.-verge;
    float patch3=zf(gw*.157+17.);
    float drift3=zf(gw*.308+vec2(11.,6.));
    // 대장간은 넓은 장대석, 돌다리는 짧은 판석
    float u=-gw.y;
    float shop=smoothstep(86.,95.,u)*(1.-smoothstep(111.,118.,u));
    float bridge=smoothstep(9.,14.,u)*(1.-smoothstep(28.,32.,u));
    vec2 paving=vec2(gw.x*(1.-.34*shop+.18*bridge),gw.y);
    gu=mat2(.993,.118,-.118,.993)*paving/6.25+vec2(.18,.65);
    gv=mat2(.403,-.915,.915,.403)*paving/8.15+vec2(.41,.07);
    gk=smoothstep(.41,.56,patch3*.72+drift3*.28);
    vec2 ashUV=mat2(-.73,.68,-.68,-.73)*gw/5.32+.21;`)
    .replaceAll('gu*1.07+.21','ashUV')
    .replace('texture2D(map,gu),texture2D(map,gv)','texture2D(map,gu,quiet*1.34),texture2D(map,gv,quiet*1.34)')
    .replace('mapN.xy *= normalScale;', 'mapN.xy *= normalScale*(1.-.73*quiet);')
    .replace('gt=mix(gt,q,gm);',`
     float driftMask=smoothstep(.595,.715,drift3*.72+patch3*.28+.093*(q.r-.17));
     gm=max(gm*.81,driftMask)*(1.-quiet*.76);
     gt=mix(gt,q,gm);
     gt.rgb*=1.-(.34-.25*quiet)*(1.-smoothstep(.23,.38,drift3+.14*(patch3-.5)));
    `);
   s.fragmentShader=gears+'uniform sampler2D truss,heat3,sweep3,seals;uniform float fireTime,draft;uniform sampler2D ties;uniform vec2 stamps3[4];\n'+s.fragmentShader.replace('diffuseColor*=gt;',`
    vec2 sl=mat2(.55,-.84,.84,.55)*gw;
    float shade=texture2D(truss,sl/14.).r;
    float soot=zf(gw*.39+vec2(7.,.1));
    float ash=zf(gw*1.6);
    float spot=mix(smoothstep(.29,.86,soot+.21*ash),.55,.58*quiet);
    float pool3=texture2D(heat3,vec2((gw.x+16.)/32.,(16.-gw.y)/204.8)).r;
    pool3*=smoothstep(.88,.99,sideHeat)*(.95+.05*sin(fireTime*4.+gw.y));
    vec3 sweep=texture2D(sweep3,sl/12.8+vec2(.33,.012*gw.x)).rgb;
    float arena=1.-smoothstep(4.5,6.3,r);
    sweep*=mix(vec3(.21,.24,.13),vec3(1.),verge)*(1.-.89*arena);
    float lip3=length(mix(texture2D(normalMap,gu).rg,texture2D(normalMap,gv).rg,gk)-.5);
    float joint3=(1.-smoothstep(.047,.116,gt.g))*(1.-gm);
    vec3 light3=mix(vec3(.48,.49,.54),vec3(.91,.94,.98),shade*(.5+.5*spot));
    gt.rgb*=light3*mix(.83,1.09,spot);
    gt.rgb*=mix(vec3(1.),vec3(.89,.99,1.03),shop);
    float smear=abs(sin((u-95.7)*.654498))+.13*(ash-.5);
    gt.rgb*=1.-shop*(1.-smoothstep(.12,.69,smear))*(.15+.32*side3);
    float beam3=smoothstep(.21,.86,shade)*smoothstep(.3,.83,spot);
    gt.rgb+=vec3(.027,.027,.023)*shop*beam3;
    float hill=smoothstep(42.,47.,u)*(1.-smoothstep(60.,66.,u));
    float furnace=smoothstep(122.,128.,u)*(1.-smoothstep(142.,148.,u));
    float forge3=step(155.,u);
    float rails=max(bridge,hill);
    float iron3=0.;
    if(rails>.0||forge3>.0){
     float run=mix(u,atan(xy.y,xy.x)*40./6.2831853,forge3);
     float w3=mix((side3-.62+.132*hill)*(5.4+1.62*bridge),(r-6.3)*.81,forge3);
     float dist3=abs(w3)*mix(1.,.77,hill);
     float tab=abs(fract(run)-.5);
     float dust3=texture2D(ties,gw*.42).r;
     float metal3=(1.-smoothstep(.35,.39,dist3+.023*(.63-dust3)));
     iron3=metal3*max(rails,forge3);
     sweep*=1.-.91*iron3;
     float band=smoothstep(.18,.21,dist3);
     float rivet=length(vec2(dist3-.271,(tab-.347)*.82));
     float stud=1.-smoothstep(.032,.051,rivet);
     float groove=1.-smoothstep(.0,.018,abs(dist3-.316));
     float frame=1.-smoothstep(.455,.5,tab);
     vec3 steel=vec3(.064,.077,.091)*(.52+.61*band)*(.63+dust3)*(.37+.63*frame);
     steel*=1.-groove*.74;
     steel+=vec3(.22,.15,.086)*stud;
     steel+=vec3(.16,.132,.085)*(1.-smoothstep(.0,.013,abs(dist3-.339)));
     steel*=.68+.32*shade;
     float hole=(1.-smoothstep(.128,.18,dist3))*smoothstep(.081,.147,abs(fract(run*4.)-.5));
     steel*=1.-hole*.74;
     float wear=smoothstep(.12,.56,ash+.34*dust3-.18*soot);
     gt.rgb=mix(gt.rgb,steel,iron3*mix(.66,.99,wear));
     if(bridge>.0){
      vec2 current=vec2(w3*4.,run*1.7-fireTime*.32);
      float flow=zf(current+ash*.46);
      float crack=1.-smoothstep(.012,.081,abs(flow-.47));
      float glowing=smoothstep(.38,.76,soot+.19*ash);
      gt.rgb+=bridge*exp(-dist3*5.)*vec3(.11,.025,.011)*glowing;
      gt.rgb+=bridge*hole*(vec3(.031,.016,.012)+vec3(.73,.077,.013)*crack*glowing);
     }
     gt.rgb*=1.-.31*max(forge3,rails)*(1.-smoothstep(.37,.63,dist3))*(1.-metal3);
    }
    gt.rgb*=1.+.14*shop;
    diffuseColor*=gt;`).replace('#include <opaque_fragment>',`
    float lum3=dot(outgoingLight,vec3(.299,.587,.114));
    float calm3=1.-smoothstep(.065,.19,outgoingLight.r-outgoingLight.b);
    vec3 stone3=mix(outgoingLight,vec3(lum3)*vec3(1.04,1.,.96),.36);
    outgoingLight=mix(outgoingLight,stone3*.54+vec3(.015,.014,.013),calm3);
    float press3=smoothstep(61.,66.,u)*(1.-smoothstep(82.,87.,u));
    outgoingLight*=1.-.069*press3-.047*hill+.129*shop+.063*furnace;
    // 식은 쇠의 푸른 잿빛. 한가운데는 발밑까지 보이게 한다
    outgoingLight*=1.047-.49*sweep.g-.038*hill-.035*bridge;
    outgoingLight=mix(outgoingLight,vec3(.152,.187,.228)*(.72+.47*ash),sweep.r*.73);
    float glint=pow(.5+.5*sin(sl.y*31.+sl.x*14.+fireTime*2.1),6.);
    outgoingLight+=vec3(.29,.39,.47)*sweep.b*(.51+glint)*(1.-.56*room);
    float edge3=smoothstep(.062,.25,lip3)*(1.-gm)*(1.-iron3);
    outgoingLight*=1.-.065*press3-.145*furnace-.071*room+.056*shop-.062*smoothstep(146.,150.,u)*(1.-room);
    float gray=dot(outgoingLight,vec3(.25,.66,.09));
    float tone=.111+.62*(gray-.1)-.018*shop+.014*room-.022*verge;
    vec3 graphite=mix(vec3(.76,.967,1.23),vec3(.564,.969,1.54),smoothstep(.22,.81,patch3));
    vec3 coal3=graphite*clamp(tone,.063,.19-.051*shop);
    coal3*=1.-.33*joint3+.126*edge3;
    // 들보 사이로 비친 서늘한 빛
    float skylight=smoothstep(.23,.77,patch3+.18*(ash-.5))*shade;
    coal3*=1.+(.165*skylight-.19*(1.-shade))*(1.-.78*room);
    coal3+=vec3(.009,.016,.021)*skylight*edge3;
    // 받침을 따라 박힌 검댕과 두드려 하얗게 닳은 돌
    if(press3>.0){
     float lip=4.;
     for(int i=0;i<4;i++){
      vec2 d=abs(gw-stamps3[i])-vec2(1.33,1.04);
      lip=min(lip,length(max(d,vec2(0.)))-.22);
     }
     float drag=lip+.27*(ash-.5)+.16*(soot-.5);
     float bruised=1.-smoothstep(.04,.53,drag);
     float worn=1.-smoothstep(.025,.136,abs(drag-.39));
     coal3*=1.-.56*bruised;
     coal3+=vec3(.052,.071,.088)*worn*(.14+.86*ash)*(.24+edge3);
    }
    // 돌판 사이를 가로지르는 돌다리의 짧은 꺾쇠
    if(bridge>.0){
     float lane=side3*5.3;
     float row=floor((u+.65)/3.76);
     float hoop=abs(mod(u+.65,3.76)-1.88);
     float width=.7+.54*zh(vec2(row,1.));
     float tongue=lane-3.32+width;
     float wedge=max(abs(tongue-.53*width)-.59*width,hoop-.136-.052*abs(tongue));
     vec3 brace=vec3(.046,.064,.086)*(.58+.78*shade+.4*ash);
     brace+=vec3(.081,.104,.136)*(1.-smoothstep(.01,.044,abs(wedge+.048)));
     brace+=vec3(.27,.184,.095)*(1.-smoothstep(.05,.083,length(vec2(tongue-.18,hoop))));
     coal3*=1.-bridge*(.34*(1.-smoothstep(.01,.068,hoop))+.23*smoothstep(1.74,3.23,lane));
     coal3=mix(coal3,brace,bridge*(1.-smoothstep(.0,.04,wedge)));
    }
    outgoingLight=mix(coal3,outgoingLight,iron3);
    // 두꺼운 압연판마다 모서리를 깎고 둥근 대갈못을 박는다
    if(hill>.0){
     float x=gw.x-2.4*sin(u/15.+2.4)-.9*sin(u/6.1);
     vec2 pitch=vec2(1.91,2.35);
     vec2 grid=vec2(x,u)/pitch+vec2(.5,.21);
     grid.y+=.35*mod(floor(grid.x),2.);
     vec2 p=fract(grid)-.5;
     vec2 inset=(.5-abs(p))*pitch;
     float edge=min(min(inset.x,inset.y),.707*(inset.x+inset.y-.145));
     float border=1.-smoothstep(.0,.051,edge);
     float bevel=1.-smoothstep(.013,.043,abs(edge-.064));
     float line=1.-smoothstep(.006,.021,abs(edge-.121));
     float grain=texture2D(ties,gw/2.8,1.).r;
     float roll=texture2D(ties,gw*vec2(.16,1.63),1.3).r;
     float stain=.77+.26*zh(floor(grid))+.52*(grain-.69)+.28*(roll-.71);
     float polish=smoothstep(.32,.81,patch3+.22*ash-.26*soot);
     vec3 sheet=mix(vec3(.077,.113,.16),vec3(.12,.153,.199),polish)*stain;
     sheet*=(.76+.24*shade)*clamp(.71+gray*2.75,.76,1.11);
     sheet+=vec3(.016,.014,.011)*(1.-smoothstep(.08,.62,abs(p.x+.54*p.y)))*polish;
     sheet*=1.-.79*border-.37*line;
     sheet+=vec3(.061,.068,.076)*bevel*(.62-.47*sign(p.x+p.y));
     vec2 nail=inset-.238;
     float d=length(nail);
     float head=1.-smoothstep(.058,.079,d);
     sheet*=.32+.68*smoothstep(.073,.113,d);
     sheet=mix(sheet,vec3(.29,.228,.154)*(.85+4.6*dot(nail,sign(p))),head);
     sheet+=vec3(.18,.15,.1)*(1.-smoothstep(.012,.039,length(nail-.026*sign(p))));
     outgoingLight=mix(outgoingLight,sheet,hill*(1.-iron3)*(.94-.08*soot));
    }
    // 도깨비 대장간의 쇠 격자. 틈 안쪽은 식은 숯빛
    if(u>91.&&u<109.25){
     // 양 끝 들보의 바깥 모서리에서 돌길로 잇는다
     float deck=smoothstep(91.041,91.075,u)*(1.-smoothstep(109.175,109.209,u));
     vec2 cell=vec2(.54,.89);
     vec2 p=(fract(gw/cell+.5)-.5)*cell;
     vec2 gap=abs(p)-vec2(.122,.261);
     float edge=max(max(gap.x,gap.y),.707*(gap.x+gap.y+.039));
     float grain=texture2D(ties,gw/2.68,1.).r;
     float patina=(.77+.23*shade)*(.53+.46*grain+.35*patch3+.19*(ash-.5));
     vec3 grid=vec3(.081,.112,.151)*patina;
     grid+=vec3(.033,.044,.054)*(1.-smoothstep(.0,.037,abs(edge-.031)))*(.61+.39*sign(p.x+p.y));
     vec3 pit=vec3(.039,.052,.069)*(.82+.38*soot);
     pit+=vec3(.023,.034,.047)*smoothstep(.131,.18,p.y);
     pit*=.72+.28*smoothstep(.0,.06,-edge);
     grid=mix(pit,grid,smoothstep(-.017,.015,edge));
     float beam=abs(mod(gw.y,3.56)-1.335);
     float rib=abs(mod(gw.x+1.35,3.24)-1.62);
     grid*=1.-.23*(1.-smoothstep(.064,.112,rib));
     grid+=vec3(.021,.032,.045)*(1.-smoothstep(.0,.024,abs(rib-.088)));
     float stud=length(vec2(mod(gw.x+.27,1.08)-.54,beam));
     grid=mix(grid,vec3(.072,.105,.143)*patina,1.-smoothstep(.128,.159,beam));
     grid*=1.-.61*(1.-smoothstep(.009,.035,abs(beam-.157)));
     grid+=vec3(.036,.044,.06)*(1.-smoothstep(.0,.028,abs(beam-.105)));
     grid*=.52+.48*smoothstep(.059,.086,stud);
     grid+=vec3(.10,.107,.115)*(1.-smoothstep(.041,.059,stud));
     vec2 large=gw-vec2(-.89,-105.19);
     vec2 small=gw-vec2(1.54,-103.13);
     vec2 tip=vec2(length(large),length(small))-vec2(16.,12.)*.114;
     float socket=min(tip.x,tip.y);
     vec3 collar=vec3(.058,.078,.109)*patina;
     grid=mix(grid,collar,1.-smoothstep(.342,.38,socket));
     grid=mix(grid,vec3(.025,.037,.054)*patina,1.-smoothstep(.19,.23,socket));
     // 축을 잇는 선에서 작은 바퀴를 반 이만큼 돌린다
     grid=wheel3(grid,large,16.,.703,patina,tip.x);
     grid=wheel3(grid,small,12.,.703+.2618,patina,tip.y);
     grid*=.84+.31*smoothstep(.22,.82,soot+.33*ash-.14);
     outgoingLight=mix(outgoingLight,grid*(1.-.28*verge),deck);
     pool3*=1.-deck;
    }
    // 큰 화덕 앞 빗자루가 밀어낸 잿빛 둔덕
    if(furnace>.0){
     vec2 dustUV=mat2(.89,.46,-.46,.89)*gw/15.7;
     float crescent=texture2D(sweep3,dustUV,2.36).r;
     float bank=smoothstep(.45,.79,drift3+.26*(soot-.5)+.18*(ash-.5));
     float trail=texture2D(sweep3,sl/12.8+vec2(.33,.012*gw.x),2.67).r;
     float rake=length((gw-vec2(-5.1,-140.))*vec2(.88,1.))+.28*soot+.11*ash;
     float drift=1.-smoothstep(.07,.93,abs(rake-7.32));
     drift+=.46*(1.-smoothstep(.02,.46,abs(rake-8.56)));
     float veil=clamp(.17*bank+.51*crescent+.29*trail+.53*drift,0.,.69);
     vec3 grayAsh=vec3(.15,.196,.233)*(.69+.38*patch3+.18*ash);
     outgoingLight=mix(outgoingLight,grayAsh,veil*furnace*(1.-.42*edge3));
     // 모루를 고정하던 여덟모 받침과 쇠에 찍힌 모루 자국
     vec2 seat=gw-vec2(${cx(-138.6).toFixed(3)},-138.6);
     float ax=abs(seat.x),az=abs(seat.y);
     float oct=max(max(ax,az*1.22),.746*(ax+az));
     float scuff=oct+.27*ash+.48*(soot-.5);
     float char3=1.-smoothstep(.0,.84,abs(scuff-2.34));
     outgoingLight*=1.-.35*char3*(.5+soot)*furnace;
     outgoingLight+=vec3(.057,.064,.072)*(1.-smoothstep(.02,.19,abs(scuff-2.98)))*drift;
     float border=1.-smoothstep(.022,.055,abs(oct-2.08));
     float band=1.-smoothstep(.083,.11,abs(oct-1.92));
     vec2 bolt=abs(vec2(ax,az*1.22)-vec2(1.92,.45));
     vec2 pin=abs(vec2(ax,az*1.22)-vec2(.45,1.92));
     float nail=min(length(bolt),length(pin));
     vec3 foundation=vec3(.052,.082,.12)*(.59+.52*shade+.27*soot);
     foundation+=vec3(.034,.047,.057)*texture2D(ties,gw/2.).r;
     float cut=1.-smoothstep(.011,.037,min(ax,az));
     float wear=texture2D(ties,seat*.84+.32).g;
     foundation*=1.-.63*border-.45*band-.42*cut*smoothstep(1.46,1.79,oct);
     foundation+=vec3(.026,.047,.073)*smoothstep(.32,.82,wear)*(1.-border);
     foundation+=vec3(.128,.083,.039)*(1.-smoothstep(.0,.029,abs(oct-1.69)))*(.45+soot);
     foundation+=vec3(.15,.18,.202)*(1.-smoothstep(.0,.036,abs(oct-1.78)));
     foundation*=.24+.76*smoothstep(.086,.128,nail);
     foundation+=vec3(.31,.274,.207)*(1.-smoothstep(.057,.087,nail));
     float y=-seat.y;
     float body=max(abs(y-.42)-.214,ax-.93);
     float horn=max(abs(y-.49)-.11+.17*(seat.x-1.),abs(seat.x-1.085)-.43);
     float waist=max(abs(y+.15)-.42,ax-.397-2.35*(y+.18)*(y+.18));
     float base=max(abs(y+.674)-.148,ax-.903+.24*(y+.6));
     float mark=min(min(body,horn),min(waist,base));
     foundation*=.45+.55*smoothstep(.041,.102,mark);
     vec3 die=vec3(.173,.227,.281)*(.49+.38*ash+.45*wear+.32*smoothstep(.36,.56,y));
     die+=vec3(.127,.126,.095)*(1.-smoothstep(.001,.038,abs(mark)));
     foundation=mix(foundation,die,1.-smoothstep(.0,.024,mark));
     outgoingLight=mix(outgoingLight,foundation,(1.-smoothstep(2.08,2.16,oct))*(.77+.19*spot-.17*drift));
    }
    pool3*=1.-.22*press3;
    float poolRim=pool3*(.53+ash+.64*edge3);
    outgoingLight+=vec3(.31,.018,.006)*poolRim+vec3(.14,.062,.023)*pool3*pool3;
    // 싸움터 밖 쇠테는 차가운 모서리만 반짝인다
    if(room>.0&&r>5.7){
     float arc=atan(xy.y,xy.x);
     float lightSpot=.5+.5*cos(arc*12.+.78*sin(arc*7.)+1.5*(ash-.5));
     float baked=smoothstep(.18,.87,.54*lightSpot+.46*soot+.22*(ash-.5));
     float scale3=smoothstep(5.86,6.54,r)*(1.-smoothstep(6.86,8.74,r+.92*ash));
     float charred=smoothstep(.28,.77,ash*.39+soot*.61);
     float rim3=exp(-abs(r-6.69)*11.);
     outgoingLight*=1.-.43*scale3*charred;
     outgoingLight+=vec3(.095,.156,.216)*baked*(.79*rim3+.14*iron3);
    }
    // 모루 터와 싸움터 가장자리에 쌓인 그을음
    float dirt3=.58*soot+.25*ash+.17*patch3;
    float lipAsh=smoothstep(.56,.94,max(side3,abs(u-135.)/8.15)+.37*(dirt3-.5))*furnace;
    float rimAsh=smoothstep(6.34,9.1,r+1.9*(dirt3-.5))*room;
    outgoingLight*=1.-max(lipAsh,rimAsh)*(.31+.44*dirt3);
    float front=144.9-u;
    float across=abs(gw.x - ${cx(-145).toFixed(3)});
    float cone=(1.-smoothstep(1.6,3.36,across-.33*front+.47*(ash-.5)))*smoothstep(-.4,.6,front)*(1.-smoothstep(.2,8.9,front));
    float bars=smoothstep(.073,.16,abs(fract((gw.x - ${cx(-145).toFixed(3)})/(.562+.083*max(0.,front))+.5)-.5));
     float beam=draft*cone*(1.-smoothstep(.43,1.98,front))*(.42+.58*bars)*(.36+.68*ash+.51*edge3);
    outgoingLight+=vec3(.47,.035,.009)*beam;
    // 수레가 오가며 눌린 두 줄과 침목 사이의 그을음
    if(u>110.&&u<131.){
     float track=smoothstep(110.,114.,u)*(1.-smoothstep(125.,131.,u));
     float cross3=abs(gw.x-2.4*sin(u/15.+2.4)-.9*sin(u/6.1));
     float rut=abs(cross3-1.07);
     float tie=abs(fract(u*.76+.02*sin(u*3.))-.5);
     float dust=texture2D(ties,gw*.51).r;
     float rubbed=smoothstep(.21,.76,dust*.61+ash*.55);
     float char3=(1.-smoothstep(.055,.63,rut+.22*(ash-.5)))*(.46+.39*soot);
     float socket=(1.-smoothstep(.07,.12,tie))*(1.-smoothstep(1.43,1.47,cross3));
     vec3 rails3=outgoingLight*(1.-.42*char3);
     rails3=mix(rails3,vec3(.037,.025,.021)*(.54+dust),socket*.88);
     rails3+=vec3(.19,.079,.026)*(1.-smoothstep(.0,.015,abs(tie-.078)))*socket;
     float strip=1.-smoothstep(.118,.14,rut);
     float rail=1.-smoothstep(.046,.073,rut);
     rails3=mix(rails3,vec3(.023,.016,.015)+vec3(.145,.110,.078)*rail*rubbed,strip);
     rails3+=vec3(.29,.19,.081)*(1.-smoothstep(.008,.026,abs(rut-.059)))*(.24+.76*rubbed);
     rails3+=vec3(.38,.203,.077)*(1.-smoothstep(.038,.063,length(vec2(cross3-1.32,tie))));
     outgoingLight=mix(outgoingLight,rails3*1.16,track*(.67+.33*rubbed));
    }
    // 문턱 두 곳의 놋쇠 상감
    if((u>82.&&u<92.)||(u>146.&&u<156.)){
     float king=step(140.,u);
     float delta=u-mix(88.42,154.11,king);
     float threshold=1.-smoothstep(3.79,5.,abs(delta));
     float rail=abs(side3-.75);
     float etch=1.-smoothstep(.002,.012,abs(rail-.061));
     float grit=texture2D(ties,gw*.34).r;
     vec3 rim=vec3(.041,.03,.026)+vec3(.36,.183,.055)*etch;
     rim+=vec3(.177,.098,.036)*step(.5,fract(u*2.+side3*5.))*(1.-smoothstep(.019,.029,rail));
     outgoingLight=mix(outgoingLight,rim*(.3+grit),threshold*(1.-smoothstep(.082,.098,rail))*.91);
     vec2 mark=vec2(gw.x-mix(${cx(-88.42).toFixed(3)},0.,king),delta)/4.32+.5;
     vec3 seal=texture2D(seals,vec2((clamp(mark.x,.002,.998)+king)*.5,mark.y)).rgb;
     float mask=1.-smoothstep(.49,.5,max(abs(mark.x-.5),abs(mark.y-.5)));
     mask*=smoothstep(.005,.022,seal.r);
     seal*=vec3(1.24,.98,.8)*(.59+.57*grit+.16*ash);
     seal+=vec3(.032,.019,.009)*edge3;
     outgoingLight=mix(outgoingLight,seal,mask*(.8+.19*spot));
    }
    #include <opaque_fragment>`)
  }
 }
 W.mo.material.size=.245;
 W.mo.material.onBeforeCompile=s=>{
  s.uniforms.clock=wind;
  s.vertexShader='uniform float clock;varying float flare;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   flare=pow(.5+.5*sin(clock*5.7+float(gl_VertexID)*43.),4.);`);
  s.fragmentShader='varying float flare;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
   vec2 uv3=gl_PointCoord-.5;
   float core=1.-smoothstep(.045,.19,length(vec2(uv3.x*1.85+uv3.y*.53,uv3.y)));
   diffuseColor.a=diffuseColor.a*.41+core*(.37+.63*flare);
   outgoingLight+=vec3(.95,.27,.017)*core;
   #include <opaque_fragment>`)
 }
}
// 화덕 위로 일렁이는 아지랑이
function haze(W,spots){
 const g=new T.PlaneGeometry(1,1),m=new T.ShaderMaterial({transparent:true,blending:T.AdditiveBlending,depthWrite:false,uniforms:{clock:wind,draft:W.draft},
  vertexShader:`uniform float draft;varying vec2 q;varying float depth,seed;
  void main(){
   q=uv;seed=instanceMatrix[3].x*3.+instanceMatrix[3].z;
   vec4 p=viewMatrix*instanceMatrix*vec4(0.,0.,0.,1.);
   depth=-p.z;
   float size=instanceMatrix[0].x;
   p.xy+=(position.xy+vec2(0.,.19))*vec2(4.7,6.1)*(size>2.?1.86*draft:size);
   gl_Position=projectionMatrix*p;
  }`,
  fragmentShader:`uniform float clock;varying vec2 q;varying float depth,seed;
  void main(){
   float t=clock*3.7+seed;
   vec2 p=(q-vec2(.5,.31))*vec2(2.,2.45);
   float d=dot(p,p);
   float k=exp(-d*4.)+.53*exp(-d*18.);
   float heat=p.x+.055*sin(p.y*15.-t)+.03*sin(31.*p.y-1.8*t);
   float wave=pow(.5+.5*sin(heat*36.+sin(p.y*10.-t)),4.)*exp(-heat*heat*9.)*smoothstep(.08,.4,p.y)*(1.-smoothstep(.35,1.49,p.y));
   float fade=smoothstep(6.,10.,depth)*(1.-smoothstep(17.,34.,depth))*smoothstep(-.48,-.09,p.y);
   gl_FragColor=vec4(vec3(1.,.235,.033)*(k*(.32+.034*sin(t))+.123*wave),fade);
  }`});
 const a=new T.InstancedMesh(g,m,spots.length),o=new T.Object3D;
 spots.forEach(([x,y,z,s],i)=>{o.position.set(x,y,z+(s>2?1.2:0));o.scale.setScalar(s);o.updateMatrix();a.setMatrixAt(i,o.matrix)});
 a.frustumCulled=false;a.renderOrder=2;W.s.add(a)
}
// 작은 불티는 화구에 모였다가 위로 흩어진다
function sparks(W,spots){
 const g=new T.BufferGeometry,p=[],k=[];
 for(const [x,y,z,s] of spots)for(let i=0;i<27;i++){
  p.push(x,y,z);k.push(hash(x+i),hash(z+17*i),s)
 }
 for(let i=0;i<72;i++){
  const u=127+hash(i)*17;
  p.push(cx(-u)+(i%2?1:-1)*(2+hash(i*3)*2.8),.17,-u);
  k.push(hash(i+101),hash(i+27),.74)
 }
 g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('seed',new T.Float32BufferAttribute(k,3));
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{clock:wind,draft:W.draft},
  vertexShader:`uniform float clock,draft;attribute vec3 seed;varying float a;
  void main(){
   float t=fract(clock*(.29+seed.x*.35)+seed.y);
   vec3 v=position+seed.z*vec3((seed.x-.5)*1.5+t*sin(t*5.+seed.y*57.),t*(2.2+seed.y*2.),seed.y+sin(seed.x*26.));
   vec4 d=viewMatrix*vec4(v,1.);
   a=sin(t*3.14159)*smoothstep(5.,9.,-d.z)*(1.-smoothstep(15.,28.,-d.z));
   if(seed.z>2.)a*=draft;
   gl_Position=projectionMatrix*d;
   gl_PointSize=clamp(seed.z*(44.+seed.y*126.)/max(1.,-d.z),1.,23.);
  }`,
  fragmentShader:`varying float a;
  void main(){
   vec2 p=gl_PointCoord-.5;
   float d=length(vec2(p.x*1.8+p.y*.56,p.y));
   gl_FragColor=vec4(vec3(1.,.34,.04)+vec3(.0,.53,.19)*(1.-smoothstep(.04,.21,d)),a*(1.-smoothstep(.05,.46,d)));
  }`});
 const q=new T.Points(g,m);q.renderOrder=3;W.s.add(q)
}
// 기둥을 잇는 쇠사슬. 가까이 서면 걷어 낸다
function rig(W){
 const m=peek(skin(),.89),old=m.onBeforeCompile;
 m.customProgramCacheKey=()=>'kilnChain';
 m.onBeforeCompile=s=>{
  old(s);
  s.uniforms.step3=foot;
  s.vertexShader='uniform vec4 step3;varying float hang;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nhang=step3.y-position.z;');
  s.fragmentShader='varying float hang;\n'+s.fragmentShader.replace('vec3 pat=',`
   if(smoothstep(.8,3.4,hang)<=fract(dot(floor(gl_FragCoord.xy),vec2(.5,.25))))discard;
   vec3 pat=`)
 };
 for(const u of [25,56,104]){
  const B=new Batch,w=hw(-u)+.7,x=cx(-u);
  for(const d of [-1,1])B.place(x+d*w,0,-u,0,1,()=>strut(B));
  chain(B,x,5.58,-u,w*2,u==56||u==104?.89:1.98,Math.round(w*4.5),.204);
  W.add(u,mesh(B,m))
 }
}
