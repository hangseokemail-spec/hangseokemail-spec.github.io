// 먹빛 서고. 한 시렁의 물건은 함께 짜고, 구역마다 묶어 그린다
import * as T from 'three';
import {cx,hw,BU,peek} from './level.js';
import {tile} from './ground.js';
import {wind,foot,shafts} from './nature.js';
import {X} from './state.js';
const {sin,cos,PI}=Math,half=PI/2,tau=PI*2,hash=n=>{const v=sin(n*35.782+7.1)*48935;return v-Math.floor(v)};
const tea=0x874735,oak=0xb06a44,ebony=0x432c2d,red=0xbd3c2d,gold=0xffcd73,bronze=0xcc8845,jade=0x338983,ink=0x233346,ivory=0xfff1ce;
const covers=[0xa83a34,0x3e6794,0x357e76,0x93412d,0x4d5767,0xd2a556,0x47708d,0x578369];
const C=new T.Color,V=new T.Vector3;
class Batch{
 constructor(){this.p=[];this.i=[];this.c=[];this.uv=[];this.k=[]}
 pt(x,y,z,u,v,c,l,id){
  this.p.push(x,y,z);C.set(c);this.c.push(C.r*l,C.g*l,C.b*l);
  const n=Math.abs(id);
  this.uv.push(((n%4)+.009+.982*u)/4,(3-(n>>2)+.009+.982*v)/4);this.k.push(id<0?n<7?.58:1:0)
 }
 at(x,y,z,ry,s,fn,rz=0,rx=0){
  const j=this.p.length;fn();
  const m=new T.Matrix4().makeRotationFromEuler(new T.Euler(rx,ry,rz,'YXZ'));
  for(let i=j;i<this.p.length;i+=3){
   V.fromArray(this.p,i).multiplyScalar(s).applyMatrix4(m);
   this.p[i]=V.x+x;this.p[i+1]=V.y+y;this.p[i+2]=V.z+z
  }
 }
 face(x,y,z,w,h,id,c=0xffffff,l=1,flat=false){
  const k=this.p.length/3;
  if(flat&&id>=8&&id<=11){
   for(let j=0;j<=3;j++)for(let i=0;i<=3;i++){
    const a=i/3,v=j/3,d=Math.abs(a-.5)*2,t=Math.abs(v-.5)*2;
    const fold=Math.pow(d*t,2)*(.52+.48*sin(k+i+j));
    this.pt(x+(a-.5)*w,y+fold*.008,z-(v-.5)*h,a,v,c,l*(.99+.36*fold),id);
    if(i&&j){const p=k+j*4+i;this.i.push(p-5,p-4,p,p-5,p,p-1)}
   }
   return
  }
  for(const [a,b] of [[0,0],[1,0],[1,1],[0,1]]){
   const v=(b-.5)*h;
   this.pt(x+(a-.5)*w,y+(flat?0:v),z-(flat?v:0),a,b,c,l*(flat?1:.65+b*.48),id)
  }
  this.i.push(k,k+1,k+2,k,k+2,k+3)
 }
 // 단면에 따라 나무를 깎거나 물레를 돌린다
 loft(x,y,z,loop,rows,c,id=0){
  const n=loop.length;
  for(let j=0;j<rows.length;j++){
   const [h,w,d,l=1,col=c]=rows[j],k=this.p.length/3;
   for(let i=0;i<=n;i++){
    const [a,b]=loop[i%n];
    this.pt(x+a*w,y+h,z+b*d,i/n,j/(rows.length-1),col,l,id);
    if(i&&j){const q=k+i;this.i.push(q-n-2,q-1,q,q-n-2,q,q-n-1)}
   }
  }
  for(const j of [0,rows.length-1]){
   const [h,w,d,l=1,col=c]=rows[j],k=this.p.length/3;
   for(const [a,b] of loop)this.pt(x+a*w,y+h,z+b*d,a*.5+.5,.5-b*.5,col,l,0);
   for(let i=1;i<n-1;i++)j?this.i.push(k,k+i+1,k+i):this.i.push(k,k+i,k+i+1)
  }
 }
 box(x,y,z,w,h,d,c,b=.035,id=0){
  w*=.5;d*=.5;h*=.5;
  const r=Math.min(w*.52,d*.52,h*.58,b);
  this.loft(x,y,z,[[1,1],[-1,1],[-1,-1],[1,-1]],r?
   [[-h,w-r,d-r,.42],[-h+r,w,d,.7],[h-r,w,d,1.04],[h,w-r,d-r,1.32]]:
   [[-h,w,d,.57],[h,w,d,1.17]],c,id)
 }
 turn(x,y,z,rows,c,n=10){
  this.loft(x,y,z,Array.from({length:n},(_,i)=>[cos(tau*i/n),sin(tau*i/n)]),rows.map(([h,r,l,col,d=r])=>[h,r,d,l,col]),c)
 }
 rod(x,y,z,r,h,c,n=8){this.turn(x,y,z,[[0,r,.6],[h,r,1.2]],c,n)}
 geo(){
  const g=new T.BufferGeometry;
  for(const [name,data,size] of [['position',this.p,3],['uv',this.uv,2],['color',this.c,3],['lit',this.k,1]])g.setAttribute(name,new T.Float32BufferAttribute(data,size));
  g.setIndex(this.i);g.computeVertexNormals();return g
 }
}
const sun=`
vec3 sun6(vec2 p){
 float u=-p.y;
 vec2 a=vec2(p.x+.38*p.y,p.y-.31*p.x);
 vec2 f=abs(fract(a*vec2(.104,.077)+.12)-.5);
 float e=(1.-smoothstep(.21,.36,f.x))*(1.-smoothstep(.14,.31,f.y));
 vec2 bars=abs(fract(a*vec2(1.04,.925)+.2)-.5);
 float panes=smoothstep(.015,.137,min(bars.x,bars.y));
 float light=e*(.1+.9*panes)*(1.-.78*smoothstep(78.,96.,u));
 return vec3(.86,.89,.94)+vec3(.55,.42,.24)*light;
}
`;
const dim={get value(){return X.wide&&X.boss?1:0}};
function skin(page=false,shelves=false){
 const m=new T.MeshLambertMaterial({map:tile('6silk'),vertexColors:true,flatShading:true,side:T.DoubleSide,transparent:page,depthWrite:!page});
 m.forceSinglePass=true;
 m.onBeforeCompile=s=>{
  s.uniforms.time6=wind;s.uniforms.reader6=foot;s.uniforms.dim6=shelves?dim:{value:0};
  s.vertexShader='attribute float lit;varying float glow6;varying vec3 at6;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nglow6=lit;at6=(modelMatrix*vec4(transformed,1.)).xyz;');
  s.fragmentShader='uniform float dim6;uniform vec4 reader6;varying float glow6;varying vec3 at6;uniform float time6;\n'+sun+s.fragmentShader.replace('#include <opaque_fragment>',page?`
   outgoingLight*=sun6(at6.xz);
   outgoingLight*=mix(vec3(1.04,1.,.96),vec3(1.29,1.19,1.04),smoothstep(81.,99.,-at6.z));
   #include <opaque_fragment>`:`
   outgoingLight+=diffuseColor.rgb*(.11+.13*smoothstep(.0,2.,at6.y));
   outgoingLight*=mix(vec3(1.),vec3(.46,.55,.63),smoothstep(155.,165.,-at6.z));
   outgoingLight*=.58+.42*smoothstep(-.1,1.23,at6.y);
   outgoingLight+=glow6*diffuseColor.rgb*(1.52+.1*sin(time6*4.+at6.z));
   // 먹실 뒤 책장은 빛을 낮추고 카메라 앞 책장은 걷는다
   if(dim6>.5&&-at6.z>135.){
    if(at6.z>reader6.y+2.)discard;
    outgoingLight*=vec3(.38,.44,.54);
   }
   float seat=smoothstep(84.,85.6,-at6.z)*(1.-smoothstep(86.7,87.4,-at6.z));
   outgoingLight*=mix(vec3(1.),mix(vec3(.48,.47,.51),vec3(1.28,1.14,.97),smoothstep(80.,83.7,-reader6.y)),seat);
   #include <opaque_fragment>`)
 };
 m.customProgramCacheKey=()=>'ink6'+page;return m
}
function make(fn,cast=false,hide=false){
 const b=new Batch;fn(b);const m=new T.Mesh(b.geo(),hide?peek(skin(),.6):skin());m.castShadow=cast;m.receiveShadow=true;return m
}
// 판재는 한 방향으로 잇고, 문살 너머로 볕이 든다
export const earth={floor:{a:'6oak',m:10.5,bump:.66},side:{a:'6oak',m:10.5}};
// 연잎 바로 아래는 마루가 비치지 않도록 잎마다 수면까지의 거리를 잰다
function pool(leaves){
 const w=256,h=320,a=new Uint8Array(w*h).fill(255);
 for(const [x,u,r] of leaves){
  const px=(x+12)*w/24,py=(u-120)*h/30;
  for(let j=Math.max(0,Math.floor(py)-24);j<=Math.min(h-1,py+24);j++){
   for(let i=Math.max(0,Math.floor(px)-24);i<=Math.min(w-1,px+24);i++){
    const d=Math.hypot(i+.5-px,j+.5-py)*24/w-r;
    a[j*w+i]=Math.max(0,Math.min(a[j*w+i],d*142))
   }
  }
 }
 const tex=new T.DataTexture(a,w,h,T.RedFormat);
 tex.minFilter=tex.magFilter=T.LinearFilter;tex.needsUpdate=true;return tex
}
function floor(W){
 const land=tile('6silkRoad');
 // 길의 안쪽 다섯 줄은 그대로 두고 바깥 두 줄만 책장 밑까지 잇는다
 for(const {g} of W.chunks){
  const [q,a,b]=g.children;a.visible=b.visible=false;
  const {position:p,color:c}=q.geometry.attributes;
  for(let i=0;i<p.count;i++){
   if(i%7==0||i%7==6){const d=i%7==0?-1:1;p.setX(i,p.getX(i)+d*15);c.setXYZ(i,.14,.14,.14)}
   c.setW(i,1)
  }
  q.geometry.computeVertexNormals()
 }
 for(const {floor:m} of [W.mt.a,W.mt.b]){
  m.transparent=false;m.depthWrite=true;
  const orig=m.onBeforeCompile;
  m.onBeforeCompile=s=>{
   orig(s);s.uniforms.time6=wind;s.uniforms.reader6=foot;s.uniforms.pool6={value:W.pool6};s.uniforms.land6={value:land};
   s.fragmentShader='uniform vec4 reader6; uniform sampler2D land6,pool6; uniform float time6;\n'+sun+s.fragmentShader.replace('gv=GR*gu*.83+.37','gv=gu')
   .replace('diffuseColor*=gt;',`
    float u=-gw.y;
    float side6=(1.-vColor.r)*6.25;
    float deep=smoothstep(88.,96.,u);
    float rest6=smoothstep(81.9,83.7,u)*(1.-smoothstep(88.,90.,u));
    float lamp6=smoothstep(86.,94.,u)*(1.-smoothstep(108.,115.,u));
    float pond=smoothstep(120.,129.,u)*(1.-smoothstep(142.,150.,u));
    float boss6=smoothstep(154.,159.,u);
    vec2 local=gw+vec2(0.,${BU.toFixed(2)});
    float rad=length(local);
    vec2 v=gw;
    v.x-=${cx(-100).toFixed(3)};
    float shine=zf(gw*.46);
    float gloss6=smoothstep(.55,.85,shine)*(.45+.55*gt.g);
    gt.rgb+=vec3(.024,.023,.022)*gloss6;
    gt.rgb*=mix(vec3(1.08,1.,.94),vec3(.43,.91,1.47),deep);
    if(lamp6>0.){
     vec2 grid=abs(fract(v/vec2(4.8,5.)+.5)-.5);
     float band=abs(max(grid.x,grid.y)-.465);
     float rim=1.-smoothstep(.002,.007,abs(band-.016));
     vec3 walnut=gt.rgb*vec3(1.32,.692,.43);
     float line6=max(grid.x,grid.y);
     float corners=smoothstep(.305,.4,min(grid.x,grid.y));
     float braid=abs(fract((grid.x-grid.y)*30.)-.5);
     walnut*=1.-.24*rim-.12*corners*step(.36,braid);
     walnut*=1.-.17*smoothstep(.35,.49,line6);
     walnut*=.88+.21*smoothstep(.23,.76,shine);
     walnut+=vec3(.023,.022,.018)*(1.-smoothstep(.15,.47,line6));
     gt.rgb=mix(gt.rgb,walnut,lamp6);
     vec2 d=vec2(abs(gw.x-(${cx(-106.68).toFixed(3)}))-3.02,u-106.68);
     gt.rgb+=vec3(.29,.214,.081)*exp(-dot(d,d)*2.06)*(.94+.06*sin(time6*4.));
    }
    if(pond>0.){
     float ripple=zf(gw*vec2(.83,2.4)+time6*.08);
     float distance6=texture2D(pool6,vec2((gw.x+12.)/24.,(u-120.)/30.)).r;
     float wave6=smoothstep(.18,.52,distance6+.13*(ripple-.5));
     float spill=max(1.-wave6,smoothstep(.27,.43,side6+.32*(shine-.5)+.27*(ripple-.5))*pond);
     gt.rgb=mix(gt.rgb*mix(vec3(1.),vec3(.88,.78,.69),pond),vec3(.014,.065,.11)*(.48+ripple)+smoothstep(.68,.78,ripple)*vec3(.09,.16,.15),spill);
     float ripples=abs(fract(distance6*5.+.23*ripple-time6*.17)-.5);
     gt.rgb+=vec3(.048,.112,.126)*(1.-smoothstep(.015,.113,ripples))*(1.-smoothstep(.06,.53,distance6))*smoothstep(.012,.056,distance6);
     vec2 water=gw-vec2(0.,-135.);
     float rip=length(water-vec2(1.9,-2.));
     float eddy=abs(fract(rip*2.1+.2*ripple-time6*.12)-.5);
     gt.rgb+=spill*(vec3(.028,.083,.087)*(1.-smoothstep(.0,.06,eddy))+.095*pow(ripple,3.));
    }
    if(u>44.&&u<62.){
     vec2 sc=vec2((gw.x-${cx(-53).toFixed(3)})/8.55,(u-53.)/16.2)+.5;
     float hem=max(abs(sc.x-.5),abs(sc.y-.5));
     vec3 silk=texture2D(land6,clamp(sc,.001,.999)).rgb;
     gt.rgb*=.54+.46*smoothstep(.5,.519,hem);
     gt.rgb=mix(gt.rgb,silk*vec3(.875,.821,.73),1.-smoothstep(.498,.5,hem));
    }
    if(boss6>0.){
     float ring6=abs(rad-6.7);
     float brass=1.-smoothstep(.018,.048,min(abs(ring6-.29),abs(ring6-.4)));
     float angle=atan(local.y,local.x);
     float petals=abs(ring6-.2*abs(sin(angle*24.)));
     brass=max(brass,.66*(1.-smoothstep(.02,.05,petals)));
     float leaf6=abs(rad-3.48-.52*cos(angle*8.));
     brass+=.34*(1.-smoothstep(.022,.058,min(leaf6,abs(leaf6-.14))));
     float grain6=zf(gw*1.47);
     float bleed6=zf(gw*vec2(3.1,4.5));
     float rim6=smoothstep(5.3,11.6,rad);
     float wash6=smoothstep(7.45,9.1,rad+(shine-.5)*4.4+(grain6-.5)*1.85+(bleed6-.5)*1.55);
     float bloom6=smoothstep(.37,.68,.66*shine+.34*grain6);
     vec3 boards=gt.rgb*vec3(.66,.62,.68)+vec3(.04,.052,.059);
     boards*=1.10-.52*rim6+.37*(shine-.5);
     boards=mix(boards,vec3(.011,.035,.057),wash6*(.29+.65*bloom6));
     boards*=1.-.32*rim6*smoothstep(.61,.69,grain6*.56+bleed6*.44);
     boards+=vec3(.27,.19,.08)*brass;
     gt.rgb=mix(gt.rgb,boards,boss6);
    }
    vec2 restPos=vec2(abs(gw.x-${cx(-85).toFixed(3)})-1.92,u-85.8);
    float teaGlow=exp(-dot(restPos,restPos)*1.86);
    float welcome=smoothstep(80.,83.5,-reader6.y);
    gt.rgb=mix(gt.rgb,gt.rgb*mix(vec3(.76,.67,.59),vec3(1.03,.83,.76),welcome)+vec3(.32,.18,.068)*teaGlow*welcome,rest6);
    gt.rgb*=sun6(gw)*(1.-smoothstep(.67,1.27,side6)*.69);
    diffuseColor*=gt;`)
  };
  m.customProgramCacheKey=()=>'oak6'
 }
}
function book(b,w,h,d,c,top=true){
 b.box(0,h/2,0,w-.055,h*.72,d-.05,0xfffbee,0,2);
 for(const s of [-1,1])b.box(0,(.5+.425*s)*h,0,w,h*.15,d,c,.016);
 b.box(-w*.48,h*.5,0,w*.064,h,d,c,.02);
 if(top)b.face(0,h+.004,0,w*.98,d*.98,3,0xffffff,1,true);
 for(const z of [-.32,.32])b.box(-w*.469,h*.5,d*z,w*.09,h+.014,.033,ivory,0)
}
function scroll(b,h,r,band=red,n=10){
 const t=h*.5,cord=Math.min(.92,r*1.04);
 b.turn(0,0,0,[[-t,r*.88,.85],[-t+.03,r,1.15],[-h*.09,r,1.03],[-h*.088,cord,1,band],[h*.088,cord,1,band],[h*.09,r,1],[t-.03,r,1.14],[t,r*.89,1.25]],ivory,n);
 for(const sd of [-1,1]){
  b.rod(0,sd*t-.018,0,r*.59,.036,bronze,n);
  b.rod(0,sd*t-.023,0,r*.47,.046,ivory,n);
  b.rod(0,sd*t-r*.28,0,r*.23,r*.56,ebony,n)
 }
 b.rod(0,-.029,0,Math.min(.93,r*1.07),.058,gold,n)
}
function brush(b,h,c=oak){
 b.turn(0,0,0,[[0,.007,.61,ink],[.14,.071,.9,ink],[.22,.087,1.13,0x58616b],[.26,.092,1.22,ivory],[.32,.067,.84,ivory],[.33,.073,.75,ebony],[.375,.072,1.19,red],[.39,.065,1.4,gold],[.4,.046,.77,c],[.86,.043,1.3,c],[.87,.05,1.25,gold],[.89,.05,1,red],[.97,.048,1,ink],[1,.015,1.42,gold]].map(([y,r,l,a])=>[y*h,r*h,l,a]),c,9)
}
function stone(b){
 b.turn(0,0,0,[[0,.55,.45,ink,.38],[.1,.62,.8,ink,.42],[.22,.59,1.3,0x566371,.4],[.24,.49,.92,ink,.31],[.2,.42,1,0x10182a,.26]],ink,12);
 b.at(.26,.24,0,-.22,1,()=>{b.box(0,.1,0,.23,.22,.69,ebony);b.face(0,.213,0,.18,.58,7,0xffffff,1,true)})
}
function stack(b,k,count=10){
 let y=0;
 for(let i=0;i<count;i++){
  const h=.3+((i*7+k)%3)*.06,w=1.15-((i*5+k)%4)*.08,o=((i*3+k)%5-2)*.05;
  b.at(o,y,0,.14*sin(i*27+k),1,()=>book(b,w+.08,h,1,covers[(i+k)%8],i==count-1));y+=h
 }
}
export const stackM=k=>make(b=>stack(b,k),true,true);
const props=new Map;
function prop(key,f,group=true){
 if(!props.has(key))props.set(key,make(f));
 const m=props.get(key).clone();
 return group?new T.Group().add(m):m
}
export const tome=()=>prop('book',b=>b.at(0,-.24,0,0,1,()=>book(b,1.2,.48,.9,red)));
export const roll=()=>prop('scroll',b=>b.at(0,0,0,0,1,()=>{
 scroll(b,1.7,.9,red,20);
 for(const s of [-1,1])b.at(0,s*1.05,0,0,1,()=>{
  b.turn(0,0,0,[[-.2,.16,.7],[.11,.16,1.2],[.14,.21,1.24,bronze],[.24,.24,1.43,gold],[.36,.21,1.18,bronze],[.49,.03,1.3,gold]],ebony,12)
 },s<0?PI:0)
},half));
// 내려앉을 곳에 먹과 닥종이가 감긴다. 그림은 공통 타일과 함께 비운다
export function land(u){
 return {map:tile('6land'),shade:'#264b5b',dark:u<86?.39:.32,color:'#ffffff',op:.97}
}
export function heap(side){
 const b=new Batch;
 for(let i=0;i<6;i++)b.at(.24*sin(i*8),.032+i*.013,.21*cos(i*8),i*2.4,1,()=>b.face(0,0,0,.55,.77,8+i%4,0xffffff,1,true));
 b.at(-.08,.176,0,.31,1,()=>scroll(b,.79,.113,side=='a'?red:jade,8),half);
 b.at(.39,.196,-.23,.54,1,()=>brush(b,1.01),half-.085);
 if(side=='b')b.at(-.31,.144,-.37,-.78,1,()=>brush(b,.91,red),-half+.19);
 // 크기가 달라져도 마루와 착지 그늘 사이에 놓인다
 const geo=b.geo(),p=geo.attributes.position;
 geo.computeBoundingBox();
 const {min,max}=geo.boundingBox;
 for(let i=0;i<p.count;i++)p.setY(i,.025+.007*(p.getY(i)-min.y)/(max.y-min.y));
 geo.computeBoundingBox();
 return {geo,mat:Object.assign(skin(),{alphaTest:.55}),colors:['#f2e6c6','#fffbeb','#cdad83','#425262']}
}

// 책등은 들쭉날쭉하게, 빈 칸엔 묶은 책을 눕혀 둔다
function shelf(b,seed,moving=false,rows=5){
 const w=moving?3.4:3.54,d=moving?1.5:1.12,h=moving?1.43:rows*1.02+.44,z=d*.5;
 if(moving)rows=1;
 let n=seed*77;const r=()=>hash(++n);
 b.box(0,h*.5,-z+.075,w,h,.15,0x382530);
 for(const s of [-1,1]){
  b.box(s*(w*.5-.09),h*.5,0,.18,h,d,tea);
  b.box(s*(w*.5-.093),h*.5,z,.069,h,.057,bronze,.013);
  b.at(s*w*.5,h*.5,0,s*half,1,()=>{
   const parts=moving?1:3;
   for(let j=0;j<parts;j++)b.face(0,((j+.5)/parts-.5)*(h-.32),.006,d*.92,(h-.4)/parts,7);
   for(const k of [-1,1])b.box(k*d*.46,0,.017,.078,h-.23,.045,oak,.018)
  })
 }
 for(let j=0;j<=rows;j++){
  const y=.18+j*(h-.36)/rows;
  b.box(0,y,0,w,.132,d,oak);
  b.box(0,y-.064,z,w,.046,.058,tea,.01);
  if(j==rows)break;
  let x=-w/2+.21;
  if(r()<.36){
   for(let i=0;i<3;i++)b.at(x+.417,y+.076+i*.23,.09,i*.04,.75,()=>book(b,1.02,.305,.85,covers[(i+n)%8],i==2));
   for(const d of [-1,1])b.box(x+.417+d*.212,y+.416,.44,.041,.71,.051,gold,0);
   x+=.91
  }
  while(x<w*.5-.42){
   const width=.16+r()*.199,height=(moving?.62:.47)+r()*.36,c=covers[Math.floor(r()*8)],lean=r()<.17?.23:0;
   x+=lean*.7;
   if(x+width>w*.5-.17)break;
   b.at(x+width*.5,y+.068,z-.08-r()*.14,0,1,()=>{
    b.box(0,height*.5,-.32,width,height,.64,c,moving?.016:0);
    b.face(0,height*.5,.006,width*.96,height,1,c,1.45);
    b.face(0,height+.004,-.32,width*.78,.53,2,0xffffff,1,true);
    if(r()<.28)b.box(0,.15,.012,width+.012,.033,.046,gold,0)
   },lean);
   x+=width+.014+(r()<.085?.28:0)
  }
 }
 b.box(0,.09,0,w,.18,d,ebony);
 if(moving)for(const s of [-1,1])b.box(s*1.51,.06,z-.13,.27,.12,.22,bronze);
 b.box(0,h-.08,0,w+.1,.16,d+.1,tea);
 for(const s of [-1,1])b.box(s*(w/2-.23),h-.079,z+.055,.44,.12,.038,bronze,.015);
 if(moving){
  b.face(0,h+.003,0,w-.25,d-.08,7,0xffffff,1.42,true);
  b.at(.84,h+.007,0,.18,1,()=>b.face(0,0,0,.54,1.09,12,0xffffff,1.42,true));
  for(const sd of [-1,1])b.box(sd*1.62,h*.45,z,.11,h*.77,.046,bronze);
  for(const a of [-1,1])b.box(a*1.24,h,.01,.085,.008,1.49,gold,0)
 }
}
export const sliding=i=>make(b=>shelf(b,i,true),true,true);
function candle(b){
 b.turn(0,0,0,[[0,.42,.45],[.08,.43,1.2],[.14,.31,.89],[.23,.16,1.2],[.29,.18,1.32,gold],[.36,.081,.7],[.94,.07,1.2],[1.02,.17,1.4,gold],[1.12,.1,.77],[1.21,.24,1.1],[1.37,.42,1.25],[1.42,.42,1.53,gold],[1.43,.34,1,ebony]],bronze,12);
 b.rod(0,1.42,0,.058,.12,ebony)
}
export const lampM=()=>make(candle);
export const flame=()=>make(b=>b.turn(0,0,0,[[0,.03,2],[.17,.19,3],[.29,.15,2.6],[.41,.094,2],[.61,.004,1.8]],0xffdc62));
export function mouth(){return make(b=>{
 b.turn(0,0,0,[[0,.73,.6],[.17,.72,1.2],[.31,.36,.83],[.81,.29,1.2],[.92,.48,.85],[1.23,.66,1.13],[1.5,.59,1.35],[1.64,.45,1],[1.72,.28,1.46,gold],[1.81,.02,1.1]],bronze,14);
 for(const y of [.16,.72,1.31])b.rod(0,y,0,y==1.31?.67:y==.16?.705:.34,.07,jade,14);
 b.at(0,1.27,.32,0,1,()=>b.turn(0,0,0,[[0,.32,.5],[.64,.14,1.12],[.73,.21,1.35,gold],[.77,.14,1,ink]],bronze),0,1.24);
 b.at(0,1.52,1.04,0,.7,()=>b.turn(0,0,0,[[0,.15,2],[.2,.18,3],[.55,.008,2]],0xffc343));
 for(let i=0;i<13;i++)b.at(0,1.48,-.74,0,1,()=>b.rod(0,.32,0,.058,.19,gold,6),0,i*tau/13)
},false,true)}
function pot(b,k,brushes=false){
 b.turn(0,0,0,[[0,.37,.45],[.13,.47,.83],[.48,.58,1.21],[.81,.51,1.1],[.91,.34,.94],[1,.36,1.34,gold],[1.03,.29,.83,ink],[.87,.27,.51,ink]],k%2?jade:0x4f6f90,12);
 b.rod(0,.2,0,.51,.057,bronze,12);b.rod(0,.74,0,.545,.032,gold,12);
 for(let i=0;i<5;i++)b.at(0,.88,0,i*2.4,1,()=>{
  if(brushes)brush(b,1.45+hash(k+i)*.92,i%2?red:oak);
  else b.at(0,.43,0,0,1,()=>scroll(b,1.35+hash(i+k)*.75,.124,i%2?red:jade,7))
 },.04+i*.102)
}
export const inkpot=()=>make(b=>pot(b,2,true),false,true);
function screen(b,bright=false){
 for(let i=-1;i<2;i++)b.at(i*1.69,0,-Math.abs(i)*.08,i*.24,1,()=>{
  b.box(0,2.38,0,1.76,4.6,.14,ebony);
  b.face(0,2.42,.075,1.66,3.78,bright?-(i+5):i+5,0xffffff,bright?1.03:1.37);
  for(const s of [-1,1]){
   b.box(s*.85,2.35,.08,.046,4.65,.033,gold,.01);
   b.box(0,2.42+s*1.94,.077,1.7,.09,.033,bronze,.015);
   b.box(s*.72,.15,0,.21,.28,.46,tea)
  }
 })
}
function window6(b){
 b.box(0,3,0,3.62,6,.18,ebony);
 for(let i=0;i<2;i++)b.face(0,1.86+2.6*i,.11,3.38,2.52,-14,0xffedbb,1.05);
 for(const s of [-1,1])b.box(s*1.73,3,.16,.17,6,.22,oak);
 for(let i=0;i<=2;i++)b.box(0,.55+i*2.59,.14,3.63,.13,.29,tea)
}
function ladder(b){
 b.at(0,0,.82,0,1,()=>{
  for(const s of [-1,1])b.box(.53*s,2.5,0,.139,5,.16,oak);
  for(let j=0;j<10;j++)b.box(0,.31+j*.48,0,1.16,.113,.16,0xdb9c60)
 },0,-.29)
}
function rack(b){
 for(const s of [-1,1]){
  b.box(s*1.24,1.83,0,.21,3.66,.22,tea);
  b.box(s*1.24,.14,0,.56,.28,1,oak);
  b.rod(s*1.24,3.51,0,.16,.29,gold)
 }
 b.box(0,3.34,0,3.26,.21,.32,tea);
 for(let i=-2;i<=2;i++){
  const h=1.8+hash(i)*.81;
  b.rod(i*.47,2.93,0,.026,.47,gold);
  b.at(i*.47,2.99-h,0,0,1,()=>brush(b,h,i%2?red:oak))
 }
 b.at(0,0,.5,0,1.84,()=>stone(b))
}
function desk(b){
 for(const x of [-1,1])for(const z of [-1,1])b.box(x*.93,.34,z*.45,.17,.68,.17,tea);
 b.box(0,.48,0,2.12,.19,1.13,ebony);b.box(0,.69,0,2.46,.2,1.46,oak);
 b.face(0,.798,.07,1.16,1.07,12,0xffffff,1,true);
 b.at(-.84,.8,0,.24,.52,()=>stack(b,1,3));b.at(.84,.8,.2,.15,.53,()=>stone(b));
 b.at(.18,.86,0,.72,1,()=>brush(b,1.1),half)
}
function lantern(b,hang=true){
 b.turn(0,0,0,[[0,.18,.66],[.16,.07,1.34],[.48,.1,1.4],[.53,.33,1.2],[.68,.38,1.4,gold]],red);
 b.turn(0,0,0,[[.67,.35,.87],[.84,.51,1.4],[1.33,.55,1.3],[1.66,.45,1.14],[1.77,.3,1.03]],0xffc657,12);
 for(let i=0;i<8;i++)b.at(0,0,0,i*PI/4,1,()=>b.face(0,1.17,.51,.42,.82,-13,0xffdb81,1.85));
 for(const y of [.68,1.7])b.rod(0,y,0,.4,.13,ebony,12);
 if(hang)b.rod(0,1.83,0,.035,1.84,bronze)
}
export function gateMake(u,boss){
 return make(b=>{
  for(const s of [-1,1]){
   b.at(s*2.93,0,0,0,1,()=>{
    b.box(0,2.72,0,.94,5.44,.91,tea,.1);
    for(const y of [.27,.61,4.29,5.1])b.box(0,y,0,1.28,.23,1.32,bronze);
    if(boss){
     b.at(0,0,.47,.18,1.98,()=>stone(b));
     b.at(0,.39,.64,0,1,()=>brush(b,5.48,red),-.052*s)
    }else{
     b.at(0,2.69,.61,0,1,()=>scroll(b,3.85,.52,red,16));
     b.at(s*.79,0,0,0,1.31,()=>pot(b,1))
    }
   });
   if(boss)b.at(s*1.92,1.52,.22,0,.86,()=>lantern(b));
   else b.at(s*1.86,3.04,.26,0,1,()=>{
    b.rod(0,.41,0,.028,1.07,bronze);
    b.box(0,0,0,.91,1.96,.063,jade);
    b.face(0,0,.04,.81,1.74,12,ivory,1.5);
    for(const y of [-.94,.94])b.at(0,y,0,0,1,()=>scroll(b,1.08,.109),half)
   })
  }
  b.box(0,4.64,0,8.36,.43,1.26,tea,.07);
  b.box(0,4.91,0,8.15,.14,1.42,gold);
  b.box(0,5.14,0,8.78,.34,1.59,ebony,.07);
  if(boss){
   b.at(-2.51,3.84,.96,0,1,()=>brush(b,5.12),-half-.12);
   b.at(2.51,3.84,.93,0,1,()=>brush(b,5.12,red),half+.12)
  }
  else for(let i=-2;i<=2;i++){
   b.box(i*1.14,4.19,0,1.16,.7,.2,tea);
   b.face(i*1.14,4.19,.107,1.05,.56,-14,0xffe8b1)
  }
  if(!boss){
   b.box(0,4.33,.83,1.75,1.36,.24,bronze);b.face(0,4.33,.96,1.61,1.24,3)
  }
 },false,true)
}
// 그림자까지 종이와 함께 겹친다
function paperPath(b){
 let n=24;const r=()=>hash(++n);
 for(let u=-10;u<154;u+=.74+r()*.94){
  const w=hw(-u),first=u<34;
  if(u>44&&u<62||u>126&&u<144||u>82.7&&u<89)continue;
  for(const sd of [-1,1]){
   const off=sd*w*(first?r()*.9+.09:.51+r()*.52),p=cx(-u)+off;
   if((!first&&r()<.38)||u>92&&u<108&&r()<.52)continue;
   b.at(p,.026,-u+r()*.74,(r()-.5)*(first?1.21:1.85),first?.88+r()*.33:.65+r()*.8,()=>{
    b.face(0,0,0,1.57+hash(n)*.57,1.88+hash(n*33)*1.16,Math.abs(off)>w*.4?9+Math.floor(r()*3):8,0xfffcf6,.78+r()*.085,true)
   })
  }
 }
}
export function library(W,lamps){
 X.fx.leafy=false;tile('6land');W.furniture=[];const leaves=[];
 const pages=new Batch;paperPath(pages);
 const paper=new T.Mesh(pages.geo(),skin(true));paper.receiveShadow=true;paper.renderOrder=-2;W.s.add(paper);
 const mat=peek(skin(false,true),.74),rays=[];
 const shade=new Batch;
 const glow=[];
 for(const sd of [-1,1])glow.push([cx(-85)+sd*2.29-.61,1.71,-85.32]);
 for(const sd of [-1,1]){
  for(let i=0;i<3;i++)glow.push([cx(-109)+sd*(1.09+i*1.19),3.13+i*.48,-108.5])
 }

 for(const {u:start,g} of W.chunks){
  const b=new Batch;
  const put=(u,x,a,s,fn,y=0)=>b.at(x,y,-u,a,s,fn);
  for(const sd of [-1,1]){
   for(let j=0;j<3;j++){
    const i=(start+16)/4+j,u=start+j*4+hash(i+sd)*.48;
    if(u>154)continue;
    const edge=t=>cx(-t)+sd*hw(-t),x=edge(u),q=i*29+sd,r=hash(q),a=-sd*half-Math.atan((edge(u+1.8)-edge(u-1.8))/3.6);
    const side=(v,s,fn,off=0,y=0)=>put(u+off,x+sd*v,a,s,fn,y);
    shade.at(x,.028,-u,a,1,()=>{
     shade.face(0,0,0,5.8,3,15,0xffffff,1,true);
     shade.face(1.18,0,.18,1.78,1.73,15,0xffffff,1,true)
    });
    const court=u>41&&u<64,pond=u>123&&u<148,lit=u>89&&u<110;
    if((i+sd)%4==0||u>24&&u<29&&sd==-1){
     side(1.38,1.16,()=>window6(b));if(u<85)rays.push({x:x-sd*2.65,u,y:-1,s:11,w:3.4})
    }else if(pond||court)side(1.58,.87,()=>screen(b));
    else side(1.18,1+r*.12,()=>shelf(b,q,false,3+Math.floor(3*r)));
    side(3.72,1.45,()=>window6(b),0,1.65);
    if(lit||i%4==1&&Math.abs(u-86)>4)side(.42,.81+r*.38,()=>lantern(b),sd*.92,lit?1.53:1.05);
    if(lit)glow.push([x+sd*.42,1.53+1.17*(.81+r*.38),-u-sd*.92]);
    if(u>83&&u<89)continue;
    if(pond)side(.56,1.15,()=>rack(b));
    else if(court)side(.31,1.38,()=>pot(b,q));
    else if(i%5==1)side(.59,.96,()=>ladder(b));
    else if(i%5==3)side(.46,.92,()=>desk(b));
    else if(r<.46)side(.36,.83,()=>pot(b,q,r<.28));
    else side(.43,.89,()=>stack(b,i,3+i%4));
    side(.15,.46,()=>stack(b,i+2,2+i%3),1.42)
   }
  }
  W.round(24,(i,u,x)=>{
   if(u<start||u>=start+12)return;
   const a=-i*tau/24;
   shade.face(x,.029,-u,5.6,5.6,15,0xffffff,1,true);
   if(i==0)put(u-.78,x,a,1.38,()=>screen(b,true));
   else {
    const back=i==1||i==23?1.06:0;
    put(u+cos(a)*back,x-sin(a)*back,a,i%3==0?1.36:1.04,()=>i%3==0?screen(b,true):shelf(b,i,false,5))
   }
   put(u+cos(a)*2.2,x-sin(a)*2.2,a,1.3,()=>window6(b),3.7);
   put(u,x,a,1,()=>b.box(0,6.26,0,4.16,.37,.85,red));
   if(i%3)put(u-cos(a)*.88,x+sin(a)*.88,a,.9,()=>lantern(b),3.9);
   put(u-cos(a)*.84,x+sin(a)*.84,a,1.02,()=>i%2?pot(b,i):lantern(b),i%2?0:1.1)
  });
  if(start<=85&&start+12>85){
   for(const sd of [-1,1]){
    const u=85.69+.36*sd,x=cx(-u)+sd*2.32;
    put(u,x,-sd*.49,1.06,()=>teaTable(b));
    put(u+1.26,x+sd*.5,-sd*.49,.53,()=>screen(b));
    shade.face(x,.031,-u,3.35,2.49,15,0xffffff,1,true)
   }
  }
  if(start<=62.35&&start+12>62.35){
   for(const sd of [-1,1]){
    const x=cx(-62.35)+sd*3.21;
    put(62.35,x,0,1.06,()=>scrollStand(b));
    shade.face(x,.031,-62.35,2.55,1.94,15,0xffffff,1,true)
   }
  }
  if(start<=53&&start+12>53){
   for(const z of [44.9,61.1]){
    const first=b.p.length;
    put(z,cx(-53),0,1,()=>{
     b.at(0,.094,0,0,1,()=>b.rod(0,-4.27,0,.12,8.54,ivory,12),half);
     for(const d of [-1,1])b.at(d*4.29,.094,0,0,1,()=>b.turn(0,0,0,[[-.36,.09,.59,ebony],[-.3,.17,1.2,gold],[-.23,.15,1,red],[.22,.15,1,red],[.32,.13,1.5,gold]],red),half)
    })
    for(let j=first+1;j<b.p.length;j+=3)b.p[j]=.029+b.p[j]*.035
   }
  }
  if(start<=106.68&&start+12>106.68){
   const center=cx(-106.68);
   put(106.68,center,0,1,()=>courtLights(b));
   for(const sd of [-1,1])for(let j=0;j<3;j++){
    const x=center+sd*(2.48+j*.56);
    glow.push([x,1.42+j*.78,-106.38]);
    shade.face(x,.033,-106.68,1.37,1.24,15,0xffffff,1,true)
   }
   put(109,cx(-109),0,1,()=>{
    for(const sd of [-1,1]){
     b.box(sd*3.72,2.6,0,.33,5.2,.33,red);
     for(let j=0;j<3;j++)b.at(sd*(1.09+j*1.19),2.1+j*.48,0,0,.85,()=>lantern(b))
    }
    b.box(0,4.88,0,8.36,.28,.52,tea);
    b.box(0,4.69,0,8.15,.11,.5,gold)
   })
  }
  for(const sd of [-1,1])for(let i=0;i<8;i++){
   const u=126.3+i*2.26+sd*.54;
   if(u<start||u>=start+12||hash(i+sd*83)<.24)continue;
   const x=cx(-u)+sd*(2.33+1.09*hash(i+sd*78));
   for(let j=0;j<4;j++){
    const k=i*31+sd*9+j,px=x+sd*j*.49,pu=u+sin(j*2.4)*.79,size=.65+.39*hash(k);
    leaves.push([px,pu,(.4+hash(k)*.29)*size]);
    put(pu,px,k,size,()=>lotus(b,k,j==1||j==3&&i%2==0))
   }
  }
  if(b.i.length){const m=new T.Mesh(b.geo(),mat);m.receiveShadow=true;g.add(m);W.furniture.push([m,start])}
 }
 for(const [i,u] of lamps.entries()){
  const sd=i%2?1:-1;
  shade.face(cx(-u)+sd*(hw(-u)-.75),.031,-u,1.78,1.64,15,0xffffff,1,true)
 }
 W.glow(glow,0xffda85);
 W.pool6=pool(leaves);floor(W);
 const ao=new T.Mesh(shade.geo(),skin(true));ao.renderOrder=-1;W.s.add(ao);
 for(const u of [21.4,28,51.2,80.1])rays.push({x:cx(-u)+.23,u,y:-1.35,s:11,w:2.4});
 shafts(W,rays,0xffedbf);
 W.mo.material.size=.087
}
// 낙하 표시 안에 겹치는 발밑 그늘도 옅은 먹빛으로 맞춘다
export function inkShadows(W){
 for(const m of X.foes)if(m.bl){
  if(!W.dropInk){
   W.dropInk=m.bl.material.clone();
   W.dropInk.color.set(0x274958);W.dropInk.opacity=.22;
   W.footInk=W.dropInk.clone();
   W.footInk.color.set(0x1b3343);W.footInk.opacity=.55
  }
  m.bl.material=m.y>.3&&!m.fly?W.dropInk:W.footInk
 }
 for(const {g} of X.jars)if(!g.userData.underInk){
  g.userData.underInk=true;
  g.traverse(o=>{
   if(o.isMesh){o.material.transparent=true;o.material.depthWrite=false;o.renderOrder=-.5}
  })
 }
}
export function free(W){
 W.dropInk?.dispose();W.footInk?.dispose();
 W.gl0?.dispose();W.pool6.dispose();
 for(const m of props.values()){m.geometry.dispose();m.material.dispose()}
 props.clear();this.lp=this.bk=this.sh=this.pm=this.pp=this.ob=null
}
// 물에 살짝 잠긴 연잎과 연꽃
function lotus(b,seed,bloom){
 const h=hash(seed),r=.4+h*.29;
 for(let j=0;j<2;j++){
  const k=b.p.length/3;
  b.pt(0,.024+j*.006,0,.5,.5,0x468179,.79,0);
  for(let i=0;i<=22;i++){
   const a=i/22*5.89+seed,v=r*(.89+hash(i*3+seed)*.11)*(1-j*.05);
   const x=v*cos(a),z=v*sin(a)*.86;
   b.pt(x,.026+j*(.01+.006*cos(a*3)),z,.5+.46*cos(a),.5+.46*sin(a),j?(i%3?0x4e9789:0x659e89):ink,j?1.12:.6,0);
   if(i)b.i.push(k,k+i+1,k+i)
  }
 }
 if(!bloom)return;
 for(let i=0;i<15;i++){
  const a=i*2.4,r=i<9?.35:.21,h=i<9?.18:.32,w=i<9?.113:.085;
  const k=b.p.length/3;
  for(const [v,x,y,l] of [[0,0,.058,.8],[.53,-w,.1,1.17],[.57,0,.135,1.47],[.53,w,.1,1.15],[1,0,h,1.14]]){
   b.pt(cos(a)*v*r-sin(a)*x,.027+y*.05,sin(a)*v*r+cos(a)*x,v,.5+x*4,v==1?0xf49688:0xffefcf,l,0)
  }
  b.i.push(k,k+2,k+1,k,k+3,k+2,k+1,k+2,k+4,k+4,k+2,k+3)
 }
 b.rod(0,.038,0,.063,.005,gold)
}
function courtLights(b){
 for(const sd of [-1,1]){
  for(let j=0;j<3;j++){
   const x=sd*(2.48+j*.56);
   b.at(x,0,0,0,1,()=>{
    const h=.88+j*.78;
    b.turn(0,0,0,[[0,.33,.7],[.22,.26,1],[.29,.18,1.23,gold],[.34,.093,.69],[h,.082,1.13],[h+.1,.37,1,bronze]],tea);
    b.at(0,h-.28,0,0,.68,()=>lantern(b,false))
   })
  }
 }
}
function scrollStand(b){
 b.box(0,.13,0,1.37,.26,.95,tea);
 b.box(0,2.44,0,.93,4.5,.63,ebony);
 for(const s of [-1,1]){
  b.box(s*.51,2.41,0,.14,4.61,.83,oak);
  b.rod(s*.51,4.71,0,.118,.27,bronze)
 }
 for(let i=0;i<3;i++){
  b.box(0,.34+i*1.46,0,1.22,.13,.92,oak);
  for(let j=0;j<3;j++)b.at((j-1)*.28,1.02+i*1.46,.29,0,1,()=>scroll(b,1.12+hash(j+i)*.19,.129,(j+i)%2?red:jade,7))
 }
 b.box(0,4.66,0,1.36,.14,.94,tea)
}
// 먹실의 꼬리붓과 두루마리 마구리
export function tail(){
 const g=prop('tail',b=>b.at(0,.5,.35,0,1,()=>{
  b.turn(0,0,0,[[0,.47,.8],[.12,.5,1],[.2,.49,1.4,bronze],[.28,.46,1.2,ink],[1.59,.182,.95,0x334d78],[1.62,.202,1.45,gold],[1.71,.194,1.15,red],[1.82,.208,1.12,red],[1.87,.21,1.35,bronze],[1.91,.19,.86,ivory],[2.15,.283,1.14,ivory],[2.38,.29,1.27,ivory],[2.64,.21,.81,0xa8a795],[2.71,.19,1.18,ink],[3.02,.13,.74,ink],[3.3,.006,1.04,ink]],ink,14)
 },0,-half));
 g.children[0].castShadow=true;return g
}
export function cap(){
 return prop('cap',b=>b.at(0,0,0,0,1,()=>{
  b.turn(0,0,0,[[-.17,.05,.7],[-.087,.54,.8],[0,.6,.86,bronze],[.058,.57,1.11,gold],[.1,.535,1,0x283955],[.135,.38,.9,ink],[.144,.36,1.15,bronze],[.16,.33,1.1,ink],[.178,.01,1.12,ink]],ink,16);
  for(let i=0;i<8;i++)b.at(0,.17,0,i*PI/4,1,()=>b.box(.16,0,0,.17,.014,.039,bronze,0))
 },0,half),false)
}
// 쉼터 찻상. 잔 안쪽만 어둡게 판다
function teaTable(b){
 for(const x of [-1,1])for(const z of [-1,1])b.box(x*.8,.31,z*.48,.15,.62,.16,tea);
 b.box(0,.48,0,1.84,.18,1.16,red);
 b.box(0,.64,0,2.12,.16,1.38,ebony,.05);
 b.box(0,.72,0,2.02,.05,1.31,bronze);
 b.face(0,.754,0,1.98,1.26,7,ivory,1.45,true);
 const celadon=0x79c0ae;
 b.at(.12,.75,-.12,0,1,()=>{
  b.turn(0,0,0,[[0,.21,.57],[.09,.29,.92],[.22,.34,1.31],[.39,.28,1.42],[.46,.18,.72],[.49,.24,1.34,gold],[.53,.21,1.3],[.59,.07,1.47],[.65,.081,1.1,bronze]],celadon,14);
  b.at(-.16,.18,0,0,1,()=>b.turn(0,0,0,[[0,.143,.74],[.43,.077,1.11],[.5,.083,1.5,gold]],celadon),.86);
  for(let i=0;i<8;i++)b.at(.3,.26,0,0,1,()=>b.box(0,.167,0,.062,.105,.073,bronze,.02),i*PI/7-PI)
 });
 for(const x of [-.59,.54]){
  b.rod(x,.76,.32,.187,.029,ivory,12);
  b.turn(x,.79,.32,[[0,.088,.67],[.159,.14,1.47],[.168,.114,1.64,gold],[.132,.107,1,tea]],celadon,12)
 }
 b.at(-.77,.75,-.31,0,.78,()=>lantern(b,false))
}
