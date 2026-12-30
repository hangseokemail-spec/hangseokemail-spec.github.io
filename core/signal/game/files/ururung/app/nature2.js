// 얼음 호수의 눈솔, 서릿발, 얼음 속살
import * as T from 'three';
import {cx,hw,peek} from './level.js';
import {wind,shafts} from './nature.js';
import {NOISE,tile} from './ground.js';
const {sin,cos,PI}=Math,tau=2*PI,hash=n=>{const f=sin(n*78.17+6.4)*43758.54;return f-Math.floor(f)};
const V=(...a)=>new T.Vector3(...a),C=c=>new T.Color(c);
const frost=0xf9fcff,blue=0x97bed6;
class Shape{
 constructor(){this.p=[];this.c=[];this.i=[];this.uv=[]}
 pt(x,y,z,c,k=1){this.p.push(x,y,z);this.c.push(c.r*k,c.g*k,c.b*k);return this.p.length/3-1}
 // 단면을 층층이 쌓는다. 밑동에서 멀어질수록 줄기가 휜다
 rings(n,x,y,z,rows,rough=.1,lean=0,d=1){
  const phase=this.p.length*.74;
  rows.forEach(([h,r,col],j)=>{
   const c=C(col),base=this.p.length/3;
   for(let i=0;i<n;i++){
    const a=i*tau/n,t=sin(a*3+phase)*.6+cos(a*5-phase)*.4;
    const R=r*(1+rough*(t+.42*sin(a*4+j*1.7)));
    const k=this.pt(x+R*cos(a)+lean*h,y+h+r*rough*.32*sin(a*3+j+phase),z+R*sin(a)*d,c,.94+.09*t);
    if(j){const b=base+(i+1)%n;this.i.push(k-n,k,b,b,b-n,k-n)}
   }
  })
 }
 snow(x,y,z,r,h,d=1,col=frost,n=10){
  this.rings(n,x,y,z,[[-.27*h,.54*r,0x546f89],[.04*h,r,blue],[.49*h,r*.91,0xd2e7f4],[.85*h,r*.61,col],[h,.001,col]],.14,.12,d)
 }
 // 양 끝의 굵기가 다른 나뭇가지
 stick(p,q,r,s,c,n=5){
  const a=V(...p),b=V(...q),v=b.clone().sub(a).normalize(),u=V(0,1,0);
  if(Math.abs(v.y)>.93)u.set(1,0,0);u.cross(v).normalize();const w=v.clone().cross(u),col=C(c);
  const start=this.p.length/3;
  for(let i=0;i<n;i++){
   const t=tau*i/n,off=u.clone().multiplyScalar(cos(t)).addScaledVector(w,sin(t));
   for(const [o,R] of [[a,r],[b,s]])this.pt(...o.clone().addScaledVector(off,R).toArray(),col,.8+.25*sin(t*3));
   const k=start+i*2,j=start+(i+1)%n*2;this.i.push(k,j,j+1,k,j+1,k+1)
  }
 }
 geo(){const g=new T.BufferGeometry;
  for(const [k,a,m] of [['position',this.p,3],['color',this.c,3],['uv',this.uv,2]])if(a.length)g.setAttribute(k,new T.Float32BufferAttribute(a,m));
  g.setIndex(this.i);g.computeVertexNormals();return g}
}
// 얼음의 세로 결, 눈가루의 잔결
function solid(glow=0,pile=false){
 const m=new T.MeshLambertMaterial({vertexColors:true,emissive:glow});
 m.onBeforeCompile=s=>{
  s.vertexShader='varying vec3 skinP;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nskinP=position;');
  s.fragmentShader='varying vec3 skinP;\n'+s.fragmentShader.replace('#include <common>','#include <common>\n'+NOISE).replace('#include <color_fragment>',`#include <color_fragment>
    vec2 uv2=skinP.xz+skinP.y*vec2(.31,.76);
    float grain=zf(uv2*21.);
    ${pile?'grain=.4*grain+.3*zf(skinP.xy*23.)+.3*zf(skinP.yz*22.);':''}
    float vein=zn(vec2((skinP.x+skinP.z*.62)*39.+grain*.68,skinP.y*2.4));
    float ice=${pile?'0.':'smoothstep(.15,.52,vColor.b-vColor.r)'};
    diffuseColor.rgb*=.78+.42*grain+ice*(vein-.5)*.55;
    diffuseColor.rgb+=vec3(.6,.9,1.)*ice*(.085+.32*smoothstep(.83,.99,vein));`)
 };return m
}
function column(B,x,y,z,r,h,a=0,point=false){
 const rows=point?[[0,1,0x539aba],[.18,.98,0x97ddeb],[.67,.46,0x4eb1cd],[.93,.14,0xbffaff],[1,0,frost]]:
  [[0,.94,0x294c72],[.12,1,0x477f9d],[.24,.88,0x60c7db],[.29,.91,0x90ecf4],[.61,.82,0x327eaa],[.71,.72,0x54b6d6],[.76,.75,0x8bddea],[.91,.58,0x79cce0],[.99,.28,0xc2f5fa],[1,0,frost]];
 const start=B.p.length;
 B.rings(8,x,y,z,rows.map(([t,w,c])=>[t*h,w*r,c]),.21,a,.83);
 if(!point){
  const tilt=cos(x*12+z*23)*.52;
  for(let i=start;i<B.p.length;i+=3){
   const t=(B.p[i+1]-y)/h;
   if(t>.58)B.p[i+1]+=(B.p[i]-x-a*t*h)*tilt+(B.p[i+2]-z)*.32
  }
 }
}
function iceBank(){
 const B=new Shape;
 column(B,0,-.25,0,.73,3.25,-.13);column(B,.48,-.2,.18,.54,2.31,.31);column(B,-.52,-.2,.3,.46,1.7,-.38);
 B.snow(-.31,2.57,.02,.56,.46,.97);
 B.snow(.98,1.68,.18,.44,.34,.86);
 B.snow(-.15,.06,.28,1.13,.56,.78);
 for(let i=0;i<6;i++){
  const x=-.67+i*.22,h=.42+hash(i)*.55;
  B.rings(6,x-.3,2.69,.39,[[-h,0,frost],[-.23,.092,0x70bad4],[0,.11,blue]],.21)
 }
 return B.geo()
}
export function heap(side){
 const B=new Shape,n=36;
 // 살짝 녹아 한데 붙은 눈. 가장자리만 작은 덩이로 갈라진다
 B.pt(0,.335,0,C(frost));
 for(let j=1;j<=12;j++)for(let i=0;i<n;i++){
  const t=j/12,a=i*tau/n,r=t*(.57+.045*sin(3*a)+.029*cos(7*a)+.02*sin(11*a));
  const x=r*cos(a),z=r*sin(a)*.9;
  const h=.335*(1-t*t)+.04*sin(x*11+z*4)*sin(z*14)+.028*cos(a*8)*t*t-.065*t**9;
  const k=B.pt(x,h,z,C(blue).lerp(C(frost),Math.min(1,Math.max(0,h*4.8+.08))));
  const b=i==n-1?k-n+1:k+1;
  if(j==1)B.i.push(0,b,k);else B.i.push(k-n,b-n,k,b-n,b,k)
 }
 for(let i=0;i<6;i++){
  const a=2.4*i,r=.062+.075*hash(i);
  B.rings(12,.53*cos(a),0,.47*sin(a),[[-.04,r*.82,blue],[.016,r,0xbedaea],[r*.55,r*.84,0xe6f5ff],[r*.87,r*.5,frost],[r,0,frost]],.055)
 }
 if(side=='b')for(let j=0;j<6;j++){
  const a=j*2.4,r=.06+hash(j)*.11,h=.09+hash(j+4)*.24;
  B.rings(5,.28*cos(a),.14,.25*sin(a),[[-.09,r,0x407999],[h*.51,r*1.2,0x61bbd7],[h,r*.56,0xb4efff],[h*1.09,0,frost]],.38,.65*cos(a),.72)
 }
 // 뭉친 눈, 바람에 길어진 눈, 두 봉우리로 갈린 눈
 const start=B.pt(0,0,0,C(0));
 for(let i=0;i<24;i++){
  B.pt(.94*cos(i*tau/24),0,.87*sin(i*tau/24),C(0));
  B.i.push(start,start+1+(i+1)%24,start+1+i)
 }
 const geo=B.geo().scale(.7,.476,.7),foot=new Float32Array(geo.attributes.position.count);
 foot.fill(1,start);geo.setAttribute('foot',new T.BufferAttribute(foot,1));
 const mat=solid(0x172535,true),base=mat.onBeforeCompile;
 mat.transparent=true;
 mat.onBeforeCompile=s=>{base(s);
  s.vertexShader='attribute float foot;varying float contact;\n'+s.vertexShader.replace('skinP=position;',`
   skinP=position;contact=foot;
   int kind=gl_InstanceID%3;
   if(kind==1){
    transformed.x*=1.24;transformed.z*=.76+.42*position.x;
    transformed.y*=.83-.24*position.x;
   }else if(kind==2){
    transformed.x*=1.19;
    transformed.z*=.67+.37*smoothstep(.0,.21,abs(position.x));
    transformed.y*=.54+.57*smoothstep(.0,.19,abs(position.x));
   }
   // 밟는 자리는 두고 주황 예고 밑에 얕게 깐다
   float scaleY=max(.1,length(instanceMatrix[1].xyz));
   transformed.y=(foot>.5?.006:.012+.024*smoothstep(-.022,.25,transformed.y))/scaleY;`);
  s.fragmentShader='varying float contact;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
  float powder=.5*zn(skinP.xz*99.)+.25*zn(skinP.xy*107.)+.25*zn(skinP.yz*93.)-.5;
  float cap=smoothstep(.0175,.133,skinP.y+.098*(grain-.5));
  float shade=1.-smoothstep(.02,.38,reflectedLight.directDiffuse.r);
  outgoingLight+=vec3(.28,.32,.34)*shade*cap;
  outgoingLight*=1.+.21*powder+.15*(grain-.42);
  outgoingLight+=vec3(.088)*smoothstep(.30,.46,powder);
  if(contact>.5){
   float d=length((skinP.xz-vec2(.032,-.02))*vec2(1.,1.08));
   outgoingLight=vec3(.013,.043,.099);
   diffuseColor.a=.38*(1.-smoothstep(.264,.625,d));
   if(diffuseColor.a<.006)discard;
  }
  #include <opaque_fragment>`)};
 return{geo,mat}
}
function roll(){
 const B=new Shape;
 // 크기가 다른 눈 뭉치가 겹친다
 const g=new T.SphereGeometry(1,40,28),p=g.attributes.position;
 for(let i=0;i<p.count;i++){
  const x=p.getX(i),y=p.getY(i),z=p.getZ(i);
  const t=sin(x*8+y*3)*cos(y*9+z*4)*sin(z*8+x*3),f=sin(19*x-8*y)*cos(20*z+y),q=cos(34*x+y*27)*sin(z*32-x*13);
  const k=.975+.073*t+.037*f+.021*q;
  B.pt(x*k,y*k,z*k,C(0xe5f3ff),.87+t*.19+f*.15+q*.13)
 }
 B.i.push(...g.index.array);g.dispose();
 for(let i=0;i<19;i++){
  const y=1-2*(i+.5)/19,r=Math.sqrt(1-y*y),x=cos(i*2.4)*r,z=sin(i*2.4)*r,R=.09+hash(i)*.2,D=1.003-R*.87;
  B.rings(7,x*D,y*D,z*D,[[-R,0,blue],[-R*.58,R*.79,0xcbdfef],[0,R,frost],[R*.68,R*.75,frost],[R,0,frost]],.22)
 }
 B.stick([-.41,.65,.5],[.13,.87,.47],.035,.019,0x604d38);B.stick([-.12,.79,.5],[-.08,.93,.58],.02,.006,0x745a40);
 return B.geo()
}
const parts=new Map;
function model(k,make,glow){
 if(!parts.has(k))parts.set(k,new T.Mesh(make(),solid(glow)));
 return parts.get(k).clone()
}
export const snowball=()=>model('ball',roll,0x293e59);
export function icePiece(point){
 return model(point?'tip':'block',()=>{
  const B=new Shape;
  if(point){column(B,0,0,0,.33,2.3,0,true);column(B,.39,0,.14,.24,1.54,.26,true);column(B,-.36,0,.12,.23,1.36,-.26,true);column(B,0,0,-.36,.22,1.1,-.06,true)}
  else{column(B,0,0,0,.59,1.37,-.1);column(B,.4,0,.16,.34,.85,.16);column(B,-.4,0,-.16,.36,.7,-.23)}
  return B.geo()
 },0x123e58)
}
let atlas,flakes;
export function land(u){
 return {map:flakes,shade:'#18547b',dark:u<78?.63:.61,color:'#ffffff',op:.94}
}
export function free(fx){
 atlas?.dispose();atlas=null;
 // 눈가루 그림을 물고 있는 착지판도 함께 비운다
 if(flakes){
  const k='land'+flakes.uuid,marks=fx.pool[k]||[];
  for(let i=fx.live.length-1;i>=0;i--){
   const m=fx.live[i].m;
   if(m.userData.k==k){marks.push(m);fx.live.splice(i,1)}
  }
  for(const m of marks){m.removeFromParent();m.geometry.dispose();m.material.dispose()}
  delete fx.pool[k];flakes.dispose();flakes=null
 }
 for(const m of parts.values()){m.geometry.dispose();m.material.dispose()}parts.clear()
}
// 얼어붙은 바람 구멍. 입은 길을 본다
export function iceMouth(){
 const B=new Shape;
 B.rings(20,0,0,0,[[-.6,.01,0x112940],[-.55,1.01,0x347b99],[.04,.95,0x468eac],[.14,.84,0xdcffff],[.08,.73,0x51c4df],[-.31,.59,0x123b5d],[-.37,0,0x0a2134]],.065);
 for(let i=0;i<11;i++){
  const a=i*tau/11,h=.51+hash(i)*.55;
  const start=B.p.length;
  B.rings(6,0,0,0,[[0,.33,0x397693],[h*.46,.24,0x7ccfe4],[h*.95,.084,0xc3f3fb],[h,0,frost]],.22,.18);
  for(let k=start;k<B.p.length;k+=3){
   const x=B.p[k],y=B.p[k+1]+.9,z=B.p[k+2];
   B.p[k]=x*cos(a)+y*sin(a);B.p[k+1]=z-.18;B.p[k+2]=x*sin(a)-y*cos(a)
  }
 }
 return new T.Mesh(B.geo().rotateX(PI/2).translate(0,1.1,0),solid(0x092237))
}
export function gateMake(){
 const B=new Shape;
 for(const s of [-1,1]){
  column(B,s*3.24,0,0,.96,4.7,s*.06);
  column(B,s*3.97,0,.34,.56,2.96,s*.14);
  B.snow(s*3.42,.04,.19,1.19,.81);
  B.stick([0,4.4,0],[4.32*s,4.98,0],.41,.25,0x57453e,9);
  B.stick([s*2.4,4.72,0],[s*3.98,5.76,-.1],.19,.04,0x70584b);
  for(let i=0;i<9;i++){
   const x=(i+.5)*.46*s,y=4.4+Math.abs(x)*.135;
   B.snow(x,y+.21,0,.52,.37,.94);
   const h=.47+.9*hash(i+7*s);
   B.rings(7,x,y,.18,[[-h,0,frost],[-h*.25,.135,0x8cdbed],[0,.2,blue]],.15)
  }
 }
 // 문 위의 부엉이 눈
 B.snow(0,4.36,.24,.88,.92,.6);
 for(const s of [-1,1]){
  for(const [r,c,z] of [[.39,0x273749,.58],[.28,0xffd068,.66],[.16,0x203141,.74]]){
   B.rings(12,.34*s,4.43,z,[[-r,0,c],[-r*.66,r*.78,c],[0,r,c],[r*.66,r*.78,c],[r,0,c]],0,0,.32)
  }
  B.stick([.01*s,4.58,.83],[.94*s,5,.58],.13,.02,frost,7)
 }
 B.rings(6,0,4.26,.8,[[-.38,0,0x94521e],[0,.17,0xffd477],[.13,0,0xffe38a]]);
 return new T.Mesh(B.geo(),solid(0x0b1721))
}

// 솔가지는 눈 무게로 휘고, 갈대와 깃은 바람에 기운다
function spray(B,cell,x,y,z,a,w,h,slope){
 const n=cell?2:4,c=C(0xffffff),co=cos(a),si=sin(a);
 for(let j=0;j<=n;j++)for(let i=-1;i<=1;i++){
  const t=j/n,u=i*w*.5,f=cell?t*t*slope:t*h;
  const k=B.pt(x+co*f-si*u,y+(cell?t*h:t*slope-.27*t*t-.15*i*i+.14*sin(t*PI)),z+si*f+co*u,c,.45+.68*t);
  B.uv.push((cell+.5+.495*i)/3,t*.988+.006);
  if(j&&i<1)B.i.push(k-3,k-2,k,k,k-2,k+1)
 }
}
function tree(B,F){
 B.rings(9,0,-.3,0,[[0,.51,0x43352a],[.8,.32,0x6b4932],[2.1,.23,0x4a3229],[5.35,.08,0x584234]],.17,.04);
 B.snow(0,.05,0,.88,.49);
 for(let j=0;j<6;j++){
  const n=8-j,h=1.64+j*.74;
  for(let i=0;i<n;i++){
   const a=i*tau/n+j*2.4,r=hash(j*17+i),l=(2.6-j*.34)*(.84+.28*r);
   const y=h+.28*r,dy=j*.17-.37;
   B.stick([h*.04,y,0],[.05+l*.74*cos(a),y+dy*.7-.1,l*.74*sin(a)],.09,.021,0x46352a,4);
   spray(F,0,h*.04,y,0,a,l*.88,l,dy);
  }
 }
 for(let i=0;i<4;i++)spray(F,0,.21,5.22,0,i*1.57,.96,.34,1.28)
}
// 눈 틈으로 갈라져 드리우는 윗가지
function pineTips(W,pine,m,cut){
 const B=new Shape,F=new Shape;
 for(const a of [.73,-.95]){
  const co=cos(a),si=sin(a);
  const tip=t=>[.18+co*t,4.34+.13*t-.06*t*t,si*t];
  B.stick(tip(0),tip(1.65),.098,.06,0x483a36);
  B.stick(tip(1.65),tip(3.34),.062,.012,0x584134);
  for(let i=0;i<6;i++)for(const sd of [-1,1]){
   const t=.7+i*.454+.126*sd+.11*hash(i*8+sd),l=(1.41-.276*t)*(.83+.31*hash(3*i+sd)),b=a+sd*(.69+.55*hash(i+sd));
   const p=tip(t);
   spray(F,0,...p,b,l*.355,l,hash(i)*.24+.13);
   if(i<5)spray(F,0,p[0]+l*.41*cos(b),p[1]+.13,p[2]+l*.41*sin(b),b-sd*.78,l*.23,l*.58,.11)
  }
  spray(F,0,...tip(2.95),a,.32,.77,.17)
 }
 const set=pine.filter(o=>o.u>9&&o.u<29&&o.x<0&&o.y<.6).map(o=>({...o,r:.17*sin(o.u)}));
 sow(W,B.geo(),m,set,true);sow(W,F.geo(),cut,set,true)
}
function stone(){
 const B=new Shape;
 for(const [x,z,r,h] of [[0,0,1.28,1.34],[1,.4,.71,.68],[-.5,.85,.61,.48]]){
  B.rings(9,x,0,z,[[-.36,r*.91,0x36445a],[h*.29,r,0x4f636e],[h*.76,r*.83,0x687a88],[h,r*.55,0xa5afba]],.24,.15,.84);
  B.snow(x,h*.68,z,r*.99,h*.52,.92)
 }
 B.snow(.35,.04,.84,.65,.36);
 return B.geo()
}
function nest(B,F){
 // 눈이 비집고 들어간 둥지의 휘어진 테
 for(let j=0;j<5;j++){
  const z=.28+j*.12,y=.26*j,r=.16-j*.018;
  let prev;
  for(let i=0;i<=9;i++){
   const x=(i-4.5)*.44,k=x*x*.16+.17*sin(j*4+x*2.4);
   const p=[x,y+k,z-.18*x*x+.12*cos(x*3+j)];
   if(prev)B.stick(prev,p,r,r*.98,j%2?0x865332:0x513023,7);
   if(j==4&&i%4!=1)B.snow(x,y+k+.08,p[2],.41,.19,.65,frost,7);
   prev=p
  }
 }
 for(let i=0;i<29;i++){
  const x=hash(i)*1.1-.55,y=.04+i*.028,z=hash(2*i)*.97-.48,d=hash(i+2)*.45-.2;
  B.stick([x-.93,y-d,z],[x+.92,y+d,z+.3*sin(i)],.068+hash(i)*.05,.042,[0x6b4632,0xa27850,0x553735,0xd5ac75][i%4]);
  if(i%3==0)B.stick([x+.22,y,z],[x+.97,y+.39,z+.43],.043,.008,0x8b6341)
 }
 B.snow(-.52,1.01,.08,.81,.32,.72);
 B.snow(0,-.15,.52,1.97,.56,.53);
 B.snow(1.13,-.05,.46,.89,.49,.94);
 // 둥지 테에 엮인 하얀깃의 방울
 B.stick([.28,1.31,.8],[.28,.91,.94],.052,.048,0xa02c26);
 B.rings(12,.28,.77,.95,[[-.2,.25,0x76492e],[-.16,.25,0xffdf8c],[-.1,.21,0x965d38],[.11,.17,0xe6ad61],[.18,.08,0xffedba],[.19,0,0x915630]],.01);
 B.rings(8,.28,.52,.95,[[-.11,0,0x742427],[-.01,.098,0xbc3d2d],[.09,0,0x8e2927]],.05);
 for(let i=0;i<7;i++)spray(F,2,-1.28+i*.42,.86,.59,hash(i)*1.5+.86,.76+hash(i)*.44,1.08+hash(i+9)*.98,.74*sin(i*3.7))
}
// 골짜기 양쪽 벼랑에서 얼음 처마가 길 쪽으로 뻗는다
function ravine(W){
 const B=new Shape;
 for(const sd of [-1,1]){
  const x=cx(-50),at=(d,y,u)=>[x+sd*d,y,-u];
  for(let j=0;j<10;j++){
   const u=45+j*2.18,r=hash(j+sd*17);
   column(B,cx(-u)+sd*(hw(-u)+1.24),-.4,-u,1.74,5.9+r*3,-.33*sd)
  }
  for(let j=0;j<4;j++){
   const u=47.3+j*4.6+.53*sd,y=3.4+.45*hash(j-8*sd),d=1.95+.53*hash(j+sd*13);
   const a=at(d+2.43,y,u);
   B.rings(12,...a,[[-1.3,1.06,0x173451],[-.53,1.88,0x285376],[-.14,2.46,0x5088a7],[.17,2.6,0x8ae0ee],[.34,2.53,0x367099],[.86,2.21,0x225584],[.93,2.25,0x8eb8d3],[1.7,2.15,0x1b5379],[3.2,1.82,0x78c9e9],[4.8,1.4,0x4a8aae],[5,0,blue]],.063,.14*sd,1.08);
   // 처마와 벼랑 사이가 물결처럼 굳은 기둥
   for(let i=0;i<9;i++){
    const t=(i-4)*.55,r=.65+.26*hash(i+11*j+sd);
    const q=at(d+.54+t*t*.135,y,u+t);
    B.rings(9,...q,[[-.69*r,.12,0x285073],[-.32*r,r*.8,0x507eaa],[.09,r,0xa4eafa],
     [.45,r*.87,0x5caace],[.87,r*.81,0x2b6594],[1.98,r*1.12,0x538bb0],[3.7,r*1.23,0x32739a],[5,r*.91,0x8ecbdb],[5.3,0,blue]],.083,sd*.16,.88)
   }
   for(let i=0;i<13;i++){
    const t=-1.35+i*.218,R=hash(i+17*j+32*sd),w=.095+R*.18;
    const p=at(d+2.43-2.43*cos(t),y+.1+.11*sin(4*t),u+2.44*sin(t)),h=.61+R*1.72+.36*cos(t*12);
    if(i%3!=2){
     const l=h*(.37+.31*hash(i+3));
     B.rings(5,p[0]-.152*sd,p[1]+.12,p[2]-.16,[[-l,0,frost],[-l*.3,.068,0x649cbd],[.05,.115,0xc5f3ff]],.16,-sd*.036)
    }
    B.rings(7,...p,[[-h,.004,frost],[-h*.83,w*.26,0x9be5ff],[-h*.46,w*.59,0x3474a1],[-h*.32,w*.74,0x74cddf],[-h*.14,w*1.02,0x397ba7],[.03,w*1.63,0x91ddf5],[.48,w*1.32,0x5994b4]],.08,sd*.044);
    if(i%4==1)B.snow(p[0]+sd*.13,p[1]+.22,p[2],.33+.2*R,.13+.16*R,1.52)
   }
  }
 }
 const wall=W.add(53,new T.Mesh(B.geo(),peek(solid(0x071626),.79)));
 wall.castShadow=true;return wall
}
// 짙은 깃대 양쪽에 끊어져 포개진 깃
function quill(B,x,y,z,dx,h){
 const p=t=>[x+dx*t*t,y-h*t,z+.52*t];
 B.stick([x,y+.35,z-.09],p(.15),.031,.027,0x543743);
 for(let j=0;j<22;j++){
  const t=j/22,a=p(t),b=p((j+1)/22);
  B.stick(a,b,.019*(1-t),.019*(1-t),0x676482,4);
  for(const s of [-1,1]){
   const i=B.p.length/3,f=hash(j+6*s);
   const cut=f<.18?.65:1;
   for(const q of [t,(j+cut)/22]){
    const w=.328*Math.pow(Math.max(0,sin(PI*q)),.68)*(1.35-q*.64),r=p(q);
    const k=j==5||j==12?.55:.86+f*.18;
    B.pt(r[0],r[1],r[2],C(0xeaf6ff),k);
    B.pt(r[0]+s*w*(.94+.12*f),r[1]-w*(1.24-q*.54)+s*dx*w*q,r[2]-.07,C(0xfffdf4),k*1.43)
   }
   if(s>0)B.i.push(i,i+2,i+1,i+1,i+2,i+3);else B.i.push(i,i+1,i+2,i+1,i+3,i+2)
  }
 }
}
function chime(B,x,y,z){
 B.stick([x,y+.84,z-.2],[x,y,z],.044,.036,0xac2325,7);
 B.rings(9,x,y+.26,z-.07,[[-.13,.055,0xa52317],[0,.115,0xd94021],[.07,.099,0xffce79],[.12,.044,0x882019]],.015);
 B.rings(12,x,y,z,[[-.37,.01,0x462328],[-.34,.31,0x503232],[-.27,.34,0xffd075],[-.22,.33,0xd38e3d],[-.17,.269,0x6e3518],[-.12,.24,0xeab560],[-.04,.23,0xbd7434],[.05,.224,0xffdc88],[.13,.105,0xffe8a3],[.19,.063,0x9e4828],[.21,0,0x943632]],.02);
 B.rings(8,x,y-.39,z,[[-.15,0,0x622036],[-.04,.12,0xb5382b],[.08,.07,0xffc271],[.11,0,0x841816]],.04)
}
// 눈에 휘어진 둥지 담
function bower(W){
 const B=new Shape;
 for(const s of [-1,1])for(let j=0;j<4;j++){
  const u=128.2+4.32*j+s*.54,x=cx(-135),y=2.97+hash(j+7*s)*.45;
  const p=(d,h,t)=>[x+s*d,h,-u-t];
  // 길 밖의 밑동에서 두 갈래로 휘어 올라간다
  for(const k of [-1,1]){
   const foot=[cx(-u)+s*(hw(-u)+.5),-.4,-u-k*1.8],joint=p(4.1,1.15,k*1.49);
   B.stick(foot,joint,.57,.32,0x50352d,9);
   B.stick(joint,p(2.44,y-.46,k*.41),.37,.17,0x72432c,8);
   B.stick(joint,p(3.32,y+.28,k*1.63),.26,.109,0x48312d,7);
   B.snow(joint[0],joint[1]+.21,joint[2],.56,.31,1.47);
   for(let i=0;i<4;i++){
    const f=.21*i,l=.23+.48*hash(i+j*s);
    B.rings(6,...p(2.59+f,y-1.37,k*(.75+f)),[[-l,.006,0xd3f7ff],[-.11,.071,0x719aba],[.19,.12,0xc0deed]],.12)
   }
  }
  for(const l of [0,2,4]){
   let prev;
   for(let k=0;k<=12;k++){
    const t=(k-6)*.46,d=2.29+t*t*.32+.24*cos(2*t+l*1.7)+.043*l;
    const h=y-l*.27+.32*sin(1.7*t+l*2)+.08*t;
    const a=p(d,h,t),r=.14+.052*sin(k+l);
    if(prev)B.stick(prev,a,r,r*1.09,[0x875e50,0x735561,0x966e5e][l%3],7);
    if(l==0&&k%5!=2||l==2&&k%5==1)B.snow(a[0],h+.1,a[2],.28+hash(k+9*j)*.115,.105+.11*hash(k),1.49,frost,8);
    if(l==0&&k%4==0){
     const tip=p(d-.27,h+.44,t+.48);
     B.stick(a,tip,.076,.037,0x483135);
     B.stick(tip,p(d-.43,h+.56,t+1.14),.042,.008,0x794836);
     B.stick(tip,p(d-.33,h+.79,t+.56),.038,.01,0x5d342c)
    }
    prev=a
   }
  }
  if(j%2==(s>0?0:1))chime(B,...p(2.12,y-.57,-.93));
  if(j==2||j==0||j==3&&s>0){
   const d=j%2==(s>0?0:1)?2.43:2.04;
   quill(B,...p(d,y-.46,-.69),-.51*s,j==3?1.38:1.71)
  }
 }
 const m=peek(solid(0x100c12),.8);m.side=T.DoubleSide;
 // 뒤쪽 가지에는 저녁 안개 빛을 얹는다
 const coat=m.onBeforeCompile;
 m.onBeforeCompile=s=>{coat(s);s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
  float dusk=smoothstep(13.6,21.,1./gl_FragCoord.w);
  float wood=1.-smoothstep(.34,.72,vColor.g);
  outgoingLight=mix(outgoingLight,vec3(.244,.247,.345),(.105+.355*dusk)*wood+.25*dusk);
  #include <opaque_fragment>`)};
 const hedge=W.add(135,new T.Mesh(B.geo(),m));
 hedge.castShadow=true;return hedge
}
function leaves(){
 atlas=new T.TextureLoader().load('assets/n_2sprigs.webp');atlas.colorSpace=T.SRGBColorSpace;atlas.anisotropy=4;
 const m=new T.MeshLambertMaterial({map:atlas,vertexColors:true,alphaTest:.38,side:T.DoubleSide});
 m.onBeforeCompile=s=>{
  s.uniforms.wd=wind;
  s.vertexShader='uniform float wd;\n'+s.vertexShader.replace('#include <beginnormal_vertex>','vec3 objectNormal=vec3(0.,1.,0.);').replace('#include <begin_vertex>',`#include <begin_vertex>
   vec3 p=(instanceMatrix*vec4(position,1.)).xyz;
   transformed.x+=uv.y*(uv.x<.334?.035:.085)*sin(wd*1.9+p.z+p.x*.4);
`);
  s.fragmentShader=s.fragmentShader.replace('#include <normal_fragment_begin>',T.ShaderChunk.normal_fragment_begin.replace('normal *= faceDirection;',''))
 };return peek(m,.72)
}
function sow(W,geo,mat,list,cast=false){
 const o=new T.Object3D;
 for(const c of W.chunks){
  const set=list.filter(q=>q.u>=c.u&&q.u<c.u+12);if(!set.length)continue;
  const m=new T.InstancedMesh(geo,mat,set.length);
  set.forEach(({u,x,y=0,s=1,r=0,sy=s},i)=>{o.position.set(x,y,-u);o.rotation.y=r;o.scale.set(s,sy,s);o.updateMatrix();m.setMatrixAt(i,o.matrix);if(u>159)m.setColorAt(i,C(0x50677d));
   else if(u>=125&&u<148)m.setColorAt(i,C(0xd7c5ec))});
  m.castShadow=cast;m.receiveShadow=true;m.computeBoundingSphere();c.g.add(m)
 }
}
// 둥지에서 날아와 얼음에 갇힌 깃털
function down(W){
 const B=new Shape;
 W.rows(125,146,3.18,(i,u,sd,a,b)=>{
  u+=a*1.1;
  const x=cx(-u)+sd*hw(-u)*(.415+b*.25);
  for(let j=0;j<(i%4?1:2);j++){
   const t=a*5.3+sd*.46+j*1.08,L=(.23+.16*b)*(j?.58:1);
   const n=B.p.length/3;
   for(const [k,l] of [[-1,-1],[1,-1],[1,1],[-1,1]]){
    B.pt(x+j*.27*sd+L*(k*cos(t)-l*sin(t)),.029,-u+j*.37+L*(l*cos(t)+k*sin(t)),C(0xc4edfb),.66+.33*a);
    B.uv.push((2.5+k*.494)/3,.5+l*.493)
   }
   B.i.push(n,n+2,n+1,n,n+3,n+2)
  }
 });
 const m=new T.Mesh(B.geo(),new T.MeshBasicMaterial({map:atlas,vertexColors:true,transparent:true,depthWrite:false,opacity:.43}));
 m.renderOrder=-1;W.s.add(m)
}
// 둥지 아래 갈라진 판. 짙은 단면 한쪽에만 빛이 맺힌다
function floe(W){
 const B=new Shape;
 const polar=(a,r)=>[r*cos(a),r*sin(a)-167];
 function split(p,q,w,seed){
  const dx=q[0]-p[0],dz=q[1]-p[1],l=Math.hypot(dx,dz),n=Math.ceil(l/.41);
  for(let k=0;k<=n;k++){
   const t=k/n,f=hash(seed+k),j=k&&k<n?(f-.5)*.24:0;
   let i=B.p.length/3;
   for(const [offset,c] of [[-.82,0x366485],[0,0x092544],[.19,0xd5ffff],[.38,0x79acbb]]){
    const h=(j+offset*w*(.17+.83*f*f))/l;
    B.pt(p[0]+t*dx-dz*h,.027,p[1]+t*dz+dx*h,C(c));
    if(k&&offset<.38)B.i.push(i-4,i-3,i,i,i-3,i+1);
    i++
   }
  }
 }
 const angle=i=>(i+.69*hash(i+41))*tau/19;
 for(let i=0;i<19;i++){
  const a=angle(i),p=polar(a,6.35+hash(i)*1.53),q=polar(angle((i+1)%19),6.35+hash((i+1)%19)*1.53);
  split(p,q,.11+.09*hash(i+75),i*31);
  const b=a+.37*(hash(i+88)-.5),r=polar(b,9.62+hash(i+12)*.86);
  split(p,r,.145,i*29);split(r,polar(b+.12*sin(i),11.62),.07,i*23);
  if(i%3)split(p,polar(a+.24*(hash(i+77)-.5),5.34+.59*hash(i+20)),.047,i*11)
 }
 const m=new T.Mesh(B.geo(),new T.MeshBasicMaterial({vertexColors:true,transparent:true,opacity:.24,depthWrite:false,side:T.DoubleSide}));
 m.renderOrder=-1;W.add(167,m)
}
// 길 양옆에 낮게 고여 옆으로 흐르는 냉기
function chill(W){
 const B=new Shape;
 for(const s of [-1,1])for(let u=44;u<=110;u++){
  const w=hw(-u),x=cx(-u),d=Math.min(2.13,.48*w);
  for(const [i,r] of [d*.72,d,w*.86,w+1.3].entries()){
   const k=B.pt(x+s*r,.18+.105*sin(u*.76+s)+.083*i,-u,C(frost));
   B.uv.push(i/3,u);
   if(i&&u>44)B.i.push(k-5,k-1,k,k-5,k,k-4)
  }
 }
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,uniforms:{t:wind},
  vertexShader:`varying vec2 v,p;
   void main(){v=uv;p=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
  fragmentShader:`varying vec2 v,p;uniform float t;
   ${NOISE}
   void main(){
    float fade=smoothstep(44.,51.,v.y)*(1.-smoothstep(100.,110.,v.y));
    float side=smoothstep(.0,.43,v.x)*(1.-smoothstep(.68,1.,v.x));
    vec2 q=vec2(p.x*.55,p.y*1.31+p.x*.42);
    float w=zf(q-vec2(t*.18,t*.04));
    float fog=smoothstep(.27,.78,w+.26*(zn(q*.58+t*.076)-.5));
    gl_FragColor=vec4(.72,.93,1.,fade*side*(.024+.27*fog));
   }`});
 const haze=new T.Mesh(B.geo(),m);haze.renderOrder=-1;W.s.add(haze)
}
// 호숫가에 덮인 눈은 안쪽으로 조금씩 끊어져 나간다
function shore(W){
 const plates=tile('2plates',false);
 // 열두 미터로 나뉜 길에서 호숫가만 두 미터 앞당긴다
 for(const c of W.chunks)for(const o of c.g.children){
  if(o.material!==W.mt.a.floor&&o.material!==W.mt.b.floor)continue;
  o.renderOrder=-2;
  if(c.u<76&&c.u+12>76){
   const g=o.geometry,n=g.index.count,cut=n*(76-c.u)/12;
   g.addGroup(0,cut,0);g.addGroup(cut,n-cut,1);
   o.material=[W.mt.a.floor,W.mt.b.floor]
  }
 }
 for(const side of ['a','b']){
  const m=W.mt[side].floor,f=m.onBeforeCompile;
  m.onBeforeCompile=s=>{f(s);
   const snow=side=='a'?'smoothstep(73.,76.,-gw.y)':'1.-smoothstep(76.,80.,-gw.y)';
   s.fragmentShader=s.fragmentShader.replaceAll('gu*1.07+.21','gw/5.7+.21');
   s.fragmentShader=s.fragmentShader.replace('vec4 gt=mix(', 'vec3 bank;vec4 gt=mix(').replace('gt=mix(gt,q,gm);',`
    float edge=${snow};
    gm=max(gm,smoothstep(.29,.69,edge+(zf(gw*1.5)-.5)*.85));
    bank=q.rgb;gt=mix(gt,q,gm);`);
   // 양쪽의 눈과 그늘이 이음매에서 만나게 한다
   s.fragmentShader=s.fragmentShader.replace('diffuseColor*=gt;',`
    float frostRim=clamp((1.-vColor.r)/.16,0.,1.);
    float frostBank=smoothstep(.18,.54,frostRim)*smoothstep(44.,51.,-gw.y)*(1.-smoothstep(100.,110.,-gw.y));
    float joint=1.-smoothstep(.0,1.4,abs(gw.y+76.));
    gt.rgb=mix(gt.rgb,bank,joint);
    diffuseColor*=gt;`);
   s.fragmentShader=s.fragmentShader.replace('#include <tonemapping_fragment>',`
    if(frostBank>0.)gl_FragColor.rgb+=vec3(.008,.082,.076)*frostBank*smoothstep(.08,.89,zn(gw*.61+1.6));
    #include <tonemapping_fragment>`);
   // 솔숲의 반그늘은 부드럽게, 둥지 안쪽은 가지 그림자를 걷는다
   const sun=T.ShaderChunk.lights_fragment_begin;
   const light=side=='a'?sun.replace('directionalLightShadow.shadowRadius','directionalLightShadow.shadowRadius*(1.+1.9*grove)'):
    sun.replace('directionalLightShadow.shadowIntensity','directionalLightShadow.shadowIntensity*(1.-nest*(.78-.62*smoothstep(.18,.58,rim)))')
     .replace('directionalLightShadow.shadowRadius','directionalLightShadow.shadowRadius*(1.+3.*nest)');
   s.fragmentShader=s.fragmentShader.replace('#include <lights_fragment_begin>',light);
   if(side=='a')s.fragmentShader=s.fragmentShader.replace('diffuseColor*=gt;',`
    float grove=1.-smoothstep(30.,40.,-gw.y);
    float beam=smoothstep(.31,.73,zf(gw*.21+5.));
    gt.rgb=mix(gt.rgb,vec3(.74,.68,.55),.15*beam*(1.-gm));
    diffuseColor*=gt;`).replace('#include <opaque_fragment>',`
     outgoingLight+=vec3(.18,.098,.029)*(1.-joint)*beam*max(0.,reflectedLight.directDiffuse.r)*1.55;
     outgoingLight+=diffuseColor.rgb*vec3(.21,.19,.15)*(1.-joint)*(1.-smoothstep(.02,.21,reflectedLight.directDiffuse.r));
     // 얇은 눈을 통과한 볕과 하늘빛
     float sunlit=clamp(reflectedLight.directDiffuse.r/max(.04,diffuseColor.r)*1.63,0.,1.);
     vec3 white=mix(vec3(.282,.464,.715),vec3(.936,.851,.736),sunlit);
     white*=.976+.136*(beam-.5)+.52*(gt.g-.54);
     outgoingLight=mix(outgoingLight,white,grove*.72);
     // 얼음 틈으로 들어온 빛이 처마 끝에서 잘게 갈라진다
     float canyon=smoothstep(38.,46.,-gw.y)*(1.-smoothstep(61.,68.,-gw.y));
     float line=gw.y-.96*gw.x+.71*(zf(gw*.65)-.5);
     float slit=zf(vec2(line*.36,gw.x*.32+4.));
     float scatter=zf(vec2(line*4.8,gw.x*.38));
     float ray=smoothstep(.32,.73,slit+.083*sin(line*.93+2.)+(scatter-.5)*.27+(zf(gw*.37+4.)-.5)*.82);
     float glint=smoothstep(.64,.82,scatter)*ray;
     vec3 shade=outgoingLight*vec3(.43,.56,.76)+vec3(.006,.024,.056);
     vec3 lit=outgoingLight*vec3(1.14,1.26,1.19)+vec3(.063,.092,.079);
     outgoingLight=mix(outgoingLight,mix(shade,lit,ray)+glint*vec3(.17,.29,.32),canyon);
     #include <opaque_fragment>`);
   else{
    s.uniforms.plates={value:plates};s.uniforms.iceHero={value:W.sky.position};
    s.fragmentShader='uniform sampler2D plates;uniform vec3 iceHero;\n'+s.fragmentShader.replace('diffuseColor*=gt;',`
    float rim=frostRim;
    float depthNoise=zf(gw*.37+8.)-.5;
    float lake=smoothstep(87.,93.,-gw.y)*(1.-smoothstep(107.,113.,-gw.y));
    float nest=smoothstep(119.,128.,-gw.y)*(1.-smoothstep(141.,149.,-gw.y));
    float arena=smoothstep(154.,160.,-gw.y);
    float radius=length(gw+vec2(0.,167.));
    float r=mix(rim,radius*.08333,arena);
    vec3 plate=texture2D(plates,GR*gw/16.).rgb;
    plate.r=mix(plate.r,.54,arena*(1.-smoothstep(.4,.75,r))*.62);
    float ledge=r+depthNoise*.23+(.53-plate.r)*.12;
    float border=smoothstep(.13,.65,ledge);
    float center=(1.-smoothstep(.15,.9,ledge))*(1.-gm);
    vec3 jade=vec3(.29,.478,.546)+vec3(.012,.048,.094)*lake;
    jade*=1.-arena*(.50+.09*smoothstep(.29,.72,r));
    jade*=1.-(.25+.17*lake)*smoothstep(.16,.53,ledge);
    jade*=1.+.22*smoothstep(.58,.85,plate.r)-.25*(1.-smoothstep(.14,.44,plate.r))*(.4+.6*border);
    jade+=depthNoise*vec3(.15,.24,.3);
    jade*=1.+(plate.r-.51)*(.37+.66*border)-.36*border;
    vec3 fine=min(gt.rgb,vec3(.27,.395,.45));
    vec3 deep=mix(gt.rgb*(.54+.52*plate.r),gt.rgb,gm);
    gt.rgb=mix(deep,jade+.62*(fine-vec3(.034,.134,.19)),center);
    gt.rgb+=(1.-gm)*vec3(.68,.93,1.)*(plate.g*(.033+.13*border)+plate.b*(.103+.14*border));
    // 호수 입구에 밀려 포개진 얼음판과 그 아래 고인 물빛
    float lip=smoothstep(76.,81.,-gw.y)*(1.-smoothstep(87.,93.,-gw.y))*(1.-gm);
    float bevel=texture2D(plates,gw.yx/9.7+.41).r;
    float split=smoothstep(.23,.48,bevel+.24*depthNoise);
    vec3 shallow=mix(vec3(.45,.55,.68),vec3(.79,.87,1.01),split);
    gt.rgb*=mix(vec3(1.),shallow,lip*(.66+.34*border));
    gt.rgb+=vec3(.126,.151,.17)*lip*smoothstep(.68,.91,bevel);
    // 호수 중앙엔 판 사이로 깊은 골이 비친다
    float trench=lake*(1.-gm)*smoothstep(.11,.45,ledge+.14*(.5-plate.r));
    gt.rgb*=mix(vec3(1.),vec3(.39,.52,.69),trench);
    gt.rgb*=mix(vec3(1.),vec3(.896,.893,.87),lake);
    gt.rgb+=vec3(.056,.079,.065)*lake*smoothstep(.45,.79,plate.r)*(.92-.66*border);
    gt.rgb+=vec3(.29,.67,.73)*plate.g*(.18*lip+.26*trench);
    // 가장자리 기포는 깊은 층일수록 푸르고 흐리다
    if(iceHero.z< -74.&&iceHero.z> -112.){
     float coast=smoothstep(76.,79.5,-gw.y)*(1.-smoothstep(105.,109.,-gw.y));
     float margin=smoothstep(.2,.46,rim)*(1.-gm)*coast;
     margin*=smoothstep(74.,79.,-iceHero.z)*(1.-smoothstep(106.,112.,-iceHero.z));
     margin*=smoothstep(1.22,1.96,length(gw-iceHero.xz));
     vec2 air=GR*gw*.088+vec2(.0295+.076*smoothstep(84.,98.,-gw.y),.918);
     float nearAir=texture2D(plates,air).b;
     float farAir=texture2D(plates,air+vec2(.005,.014),1.15).b;
     vec3 trapped=vec3(.78,.95,1.)*.36*nearAir+vec3(.17,.51,.85)*.22*farAir;
     float seam=smoothstep(.092,.49,texture2D(map,gv).r);
     gt.rgb+=margin*(trapped*(1.+.41*lip)+vec3(.19,.275,.33)*seam);
    }
    // 둥지 아래에는 바람에 쓸려 온 눈이 비스듬히 쌓인다
    float trail=zf(vec2(gw.x*.45,gw.y*1.06+gw.x*.59+depthNoise*.8));
    float drift=nest*smoothstep(.27,.46,rim+depthNoise*.37+(trail-.5)*.75);
    float shelf=smoothstep(.34,.69,trail+.38*depthNoise+.24*rim);
    gt.rgb=mix(gt.rgb,gt.rgb*vec3(.75,.735,.91),nest);
    gt.rgb=mix(gt.rgb,bank*vec3(.93,.82,.89),nest*shelf*.69);
    gt.rgb=mix(gt.rgb,bank*vec3(.97,.87,.98),drift);
    gt.rgb=mix(gt.rgb,gt.rgb*vec3(1.12,.96,1.03),nest*smoothstep(.24,.56,rim));
    gt.rgb+=vec3(.065,.053,.024)*nest*max(0.,trail-.34);
    // 둥지 한가운데의 밝은 얼음판과 남청색 가장자리
    if(arena>0.){
     vec2 p=gw+vec2(0.,167.);
     vec2 foot=gw-iceHero.xz+vec2(0.,.64);
     float pool=1.-smoothstep(.49,3.22,length(foot*vec2(1.,.78))+.48*depthNoise);
     vec2 d=p+vec2(depthNoise,plate.r-.5)*1.47;
     vec2 a=(d-vec2(-3.65,1.74))*vec2(.58,.39);
     vec2 b=(d-vec2(3.4,-3.64))*vec2(.46,.67);
     vec2 c=(d-vec2(2.1,8.15))*vec2(.72,.54);
     float well=exp(-dot(a,a))+exp(-dot(b,b))+exp(-dot(c,c));
     vec3 night=vec3(.004,.011,.058)+gt.rgb*vec3(.118,.181,.417);
     night+=vec3(.012,.3,.284)*well*(.47+plate.r*.66+depthNoise*1.07);
     night+=vec3(.016,.081,.104)*(plate.g+plate.b);
     night+=vec3(.069,.112,.135)*max(gt.g-.212,0.)*(.92+depthNoise);
     float sheet=1.-smoothstep(3.2,8.35,radius+.23*max(-p.y,0.)+depthNoise*2.62+(.52-plate.r)*2.18);
     vec3 day=vec3(.266,.468,.628)+vec3(.18,.28,.33)*(depthNoise+1.2*(plate.r-.52));
     day+=.42*(gt.rgb-vec3(.139,.24,.32))+.14*plate.g;
     night=mix(night,day,sheet);
     night+=vec3(.105,.212,.252)*pool*(1.-.54*well)*(.98+.39*depthNoise)*(1.-.82*sheet);
     gt.rgb=mix(gt.rgb,night,arena);
    }
    diffuseColor*=gt;`)
   }
  }
 }
}
export function lake(W){
 flakes=new T.TextureLoader().load('assets/n_2land.webp');flakes.colorSpace=T.SRGBColorSpace;
 shore(W);W.ravine=ravine(W);W.bower=bower(W);floe(W);chill(W);
 // 떠다니는 눈가루마다 다른 때에 빛을 받는다
 W.mo.material.onBeforeCompile=s=>{
  s.uniforms.clock=wind;
  s.vertexShader='uniform float clock;varying float glint;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   glint=pow(.5+.5*sin(clock*3.7+float(gl_VertexID)*83.),9.);`);
  s.fragmentShader='varying float glint;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
   vec2 q=abs(gl_PointCoord-.5);
   float star=max(0.,1.-min(q.x,q.y)*32.)*max(0.,1.-length(q)*2.);
   diffuseColor.a=min(1.,diffuseColor.a*(.36+glint)+star*glint);
   outgoingLight+=vec3(.65,.76,.8)*glint;
   #include <opaque_fragment>`)
 };
 shafts(W,Array.from({length:20},(_,i)=>{const u=i*4.3-11;return{u,x:cx(-u)-3+hash(i+6)*6,y:-.56,s:8+hash(i)*3,w:.86+hash(i+4)*1.42}}),0xe3b476);
 // 둥지 너머의 눈 언덕도 같은 그늘에 잠긴다
 const side=W.mt.b.side,coat=side.onBeforeCompile;
 side.onBeforeCompile=s=>{coat(s);s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
  outgoingLight=mix(outgoingLight,outgoingLight*.036+vec3(.005,.012,.055),smoothstep(158.,172.,-gw.y));
  #include <opaque_fragment>`)};
 const cam=W.sun.shadow.camera;cam.left=cam.bottom=-18;cam.right=cam.top=18;cam.updateProjectionMatrix();
 const pine=[],rocks=[],ice=[],grass=[],nests=[];
 const bark=new Shape,needles=new Shape,tuft=new Shape,twigs=new Shape,plumes=new Shape;
 tree(bark,needles);nest(twigs,plumes);
 for(let i=0;i<3;i++)spray(tuft,1,0,-.04,0,i*1.047,.97,1.16,.2);
 W.rows(-14,77,4.77,(i,u,sd,a,b)=>{
  u+=1.52*b+(sd>0?1.8:0);
  const x=cx(-u)+sd*(hw(-u)+1.84+a*.91);
  pine.push({u,x,y:.37,s:.86+.32*b,r:a*tau,sy:1.02+a*.32});
  if(i%3==0)pine.push({u:u+2,x:x+sd*3.5,y:.62,s:1.25,r:b*tau})
 });
 W.rows(-12,153,3.44,(i,u,sd,a,b)=>{
  u+=b*1.9;const x=cx(-u)+sd*(hw(-u)+.99+a*.44);
  if(u<46||i%3==0)rocks.push({u,x,y:-.09,s:.52+b*.63,r:a*tau});
  if(u>41&&i%3!=0&&!(u>128&&u<148))ice.push({u,x,y:-.13,s:.53+a*.46,sy:(u<65?.92:.59)+b*.53,r:b*tau});
  if(u>125&&u<148&&i%2==0)nests.push({u,x:x+sd*.23,y:-.15,s:1.04+a*.24,r:-sd*1.19,sy:1.18+b*.59})
 });
 W.rows(-14,151,.57,(i,u,sd,a,b)=>{
  if(hash(Math.floor(i/5)+sd*18)<.35||u>80&&a<.61)return;
  u+=a*.37;grass.push({u,x:cx(-u)+sd*(hw(-u)+.02+b*b*1.12),y:b*b*.18,s:.4+a*.7,r:b*6})
 });
 W.round(32,(i,u,x,a,b)=>{
  const r=i*tau/32;
  nests.push({u,x,y:-.08,s:1.16,r:-r,sy:1.04+a*.5});
  ice.push({u:u+cos(r)*1.6,x:x+sin(r)*1.6,y:-.2,s:1+b*.63,sy:1.05+a*1.46,r:b*tau})
 });
 // 둥지 너머로 겹쳐 선 빙벽
 for(let i=-5;i<=5;i++)ice.push({u:183+hash(i)*1.55,x:2.42*i,y:-.8,s:1.56,sy:2.35+hash(i+7)*1.63,r:i*.91});
 const m=peek(solid(),.71),cut=leaves();down(W);
 // 날개 뒤는 어둡게, 기둥의 윤곽은 또렷하게
 for(const mat of [m,cut]){
  const bind=mat.onBeforeCompile;
  mat.onBeforeCompile=s=>{
   bind(s);
   s.vertexShader='varying float distant;\n'+s.vertexShader.replace('#include <project_vertex>',`#include <project_vertex>
    distant=smoothstep(159.,171.,-instanceMatrix[3].z);`);
   s.fragmentShader='varying float distant;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
    outgoingLight=mix(outgoingLight,outgoingLight*vec3(.36,.49,.86),distant);
    ${mat===m?`
    float heart=1.-smoothstep(.09,.74,abs(skinP.x+.12*skinP.y));
    float core=heart*smoothstep(.12,.75,skinP.y)*(1.-smoothstep(1.33,2.84,skinP.y));
    outgoingLight+=distant*core*vec3(.012,.272,.31)*(.44+vein*.72)*smoothstep(.022,.091,vColor.b-vColor.r);`:''}
    #include <opaque_fragment>`)
  }
 }
 pineTips(W,pine,m,cut);
 sow(W,bark.geo(),m,pine,true);sow(W,needles.geo(),cut,pine,true);
 sow(W,stone(),m,rocks);sow(W,tuft.geo(),cut,grass);sow(W,iceBank(),m,ice);
 sow(W,twigs.geo(),m,nests);sow(W,plumes.geo(),cut,nests)
}
