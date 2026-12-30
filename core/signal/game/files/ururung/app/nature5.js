// 도깨비 장터. 흙길 위의 달빛과 가게 불빛
import * as T from 'three';
import {cx,hw,peek,BU} from './level.js';
import {tile} from './ground.js';
import {wind} from './nature.js';
import {X} from './state.js';

// 한 미터마다 바닥에 닿는 등불만 모아 둔다
function lampMap(points){
 const lamps=[],rows=Array.from({length:224},()=>[]);
 for(const [p,,c] of points){
  const u=-p.z,x=p.x,off=Math.abs(x-cx(p.z)),width=hw(p.z);
  if(c.r<.5)continue;
  // 한가운데 매단 등은 갓만 밝힌다
  if(u<155&&(off<width*.49||off>width+.45))continue;
  if(lamps.some(l=>Math.hypot(l.x-x,l.z-p.z)<2.32))continue;
  lamps.push({x,z:p.z,r:1.29+.21*p.y+.35*H(u),k:.93+.31*H(x+u)})
 }
 for(const {x,z,r,k} of lamps)rows.forEach((row,j)=>{
  if(Math.abs(15.5-j-z)<r+.5)row.push(x,z,1/(r*r),k)
 });
 const w=Math.max(...rows.map(q=>q.length))/4,data=new Float32Array(224*w*4);
 rows.forEach((row,j)=>data.set(row,j*w*4));
 const map=new T.DataTexture(data,w,224,T.RGBAFormat,T.FloatType);
 map.needsUpdate=true;return map
}
export function market(W){
 X.fx.leafy=false;bazaar(W);
 // 함께 쓰는 타일처럼 나갈 때 freeTiles에서 비운다
 W.dust={map:tile('5land'),shade:'#365b85',dark:.54,op:1};
 for(const k of ['a','b']){
  const m=W.mt[k].floor,base=m.onBeforeCompile;
  m.customProgramCacheKey=()=>'road5'+k;
  m.onBeforeCompile=s=>{
   base(s);
   s.uniforms.pools={value:W.pools};s.uniforms.weave={value:tile('5skin')};s.uniforms.herb={value:tile('5edge')};
   s.fragmentShader='uniform sampler2D weave,herb;uniform highp sampler2D pools;\n'+s.fragmentShader;
   s.fragmentShader=s.fragmentShader.replace('gt=mix(gt,q,gm);',`
    float u=-gw.y,edge=clamp((1.-vColor.r)/.16,0.,1.);
    float n=zf(gw*.41+11.)-.5;
    float road=smoothstep(39.,48.,u+n*8.)*(1.-smoothstep(57.,66.,u+n*8.));
    float alley=smoothstep(82.,90.,u+n*8.)*(1.-smoothstep(120.,129.,u+n*9.));
    float pit=smoothstep(149.,157.,u+n*7.);
    float rad=length(gw+vec2(0.,167.));
    // 박석 사이로 파고든 흙과 밟힌 풀
    float chips=zf(gw*2.35)-.5;
    float patches=.39*road+alley+pit*smoothstep(6.,10.,rad)+n*.72+edge*.21;
    float joint=1.-smoothstep(.055,.21,q.g);
    float worn=smoothstep(80.,85.,u)*(1.-smoothstep(88.,93.,u))+smoothstep(116.,122.,u)*(1.-smoothstep(126.,130.,u));
    gm=smoothstep(.18,.79,patches+chips*.43-(.18+.52*worn)*joint);
    float clump=4.*gm*(1.-gm)*worn*smoothstep(.22,.75,edge+chips);
    gt=mix(gt,q,gm);
    float slope=1.-smoothstep(30.,39.,u);
    vec3 grass=texture2D(herb,gw/4.8).rgb;
    float tufts=smoothstep(.37,.73,edge+.51*n+.27*(zf(gw*1.9)-.5)+.14*grass.g);
    float seam=4.*gm*(1.-gm)*smoothstep(.12,.68,edge+.64*chips+.28*joint);
    gt.rgb=mix(gt.rgb,grass,max(tufts*mix(.36,.97,slope)*(1.-.79*alley)*(1.-pit),max(seam*.86,clump)));`).replace('#include <opaque_fragment>',`
    float u=-gw.y,edge=clamp((1.-vColor.r)/.16,0.,1.),n=zf(gw*.41+11.)-.5;
    float dusk=1.-smoothstep(30.,41.,u);
    float r=edge;
    float lane=smoothstep(86.,94.,u)*(1.-smoothstep(118.,125.,u));
    float court=smoothstep(125.,128.,u)*(1.-smoothstep(142.,146.,u));
    float boss=step(151.,u);
    float grit=zn(gw*19.);
    float shade=zf(gw*.63+vec2(8.,.2))+.12*grit;
    float lit=smoothstep(.34,.74,shade+.24*cos(gw.x*1.9+u*.58+sin(u*1.4)));
    // 남색 밤그늘. 고갯마루에는 도깨비불이 비친다
    float pass=smoothstep(61.,72.,u)*(1.-smoothstep(84.,91.,u));
    float l=dot(outgoingLight,vec3(.24,.62,.14));
    float value=l*.89/(1.+l*1.07);
    vec3 soil=vec3(.32,.62,1.34)*value;
    soil=mix(soil,vec3(.28,.59,1.37)*value/(1.+1.63*l),pass);
    soil=mix(soil,vec3(.27,.62,1.51)*value,lane);
    soil=mix(soil,vec3(.085,.45,.82)*l,dusk);
    float moss=4.*gm*(1.-gm)*smoothstep(.22,.76,r+.8*n)*smoothstep(.34,.67,shade);
    soil*=mix(vec3(1.),vec3(.72,1.09,.65),moss);
    outgoingLight=soil*mix(vec3(.62,.68,.79),vec3(1.14,1.08,1.),lit);
    outgoingLight*=mix(vec3(1.),vec3(.42,.65,.81),smoothstep(.55,.98,r+.24*n));
    // 고개와 골목 가운데에만 드는 달빛
    float hill=smoothstep(9.,14.,u)*(1.-smoothstep(28.,33.,u));
    float street=smoothstep(88.,93.,u)*(1.-smoothstep(106.,109.,u));
    float moon=1.-smoothstep(.23,.73,r+.1*n);
    outgoingLight+=hill*moon*vec3(.062,.131,.206)*(.51+2.4*l);
    if(street>0.){
     // 박석의 결은 남기고 돌마다 다른 바탕색을 살린다
     float slab=texture2D(mB,gu*1.07+.21,2.7).g;
     float reflectance=smoothstep(.11,.34,slab);
     outgoingLight+=street*moon*vec3(.074,.117,.194)*(.42+.75*reflectance+1.8*value);
    }
    // 좌판 앞의 멍석
    float fair=smoothstep(42.,46.,u)*(1.-smoothstep(61.,64.,u));
    if(fair>.01){
     float side=r*5.8+.04*sin(u*1.3);
     vec2 w=vec2((side-1.98)*.465,fract(u*.207+.14*sign(gw.x+2.)));
     float hem=smoothstep(-.024,.01,w.x)*(1.-smoothstep(.94,.985,w.x))*smoothstep(.01,.04,w.y)*(1.-smoothstep(.96,.99,w.y));
     vec3 matColor=texture2D(weave,(vec2(.02,1.02)+clamp(w,0.,1.)*.96)*.25).rgb*vec3(.67,.47,.22);
     if(w.x<.105||w.x>.851)matColor*=vec3(.27,.64,.72);
     if(w.x<.033||abs(w.x-.125)<.012)matColor=vec3(.54,.15,.064);
     outgoingLight=mix(outgoingLight,matColor*(.75+.5*lit),fair*hem*.94);
    }
    // 씨름판의 짚을 둥글게 엮고 남색과 다홍색 천으로 테를 두른다
    if(court+boss>.01){
     vec2 p=gw+mix(vec2(1.56,135.),vec2(0.,167.),boss);
     float a=atan(p.y,p.x)/6.283185+.5;
     float radius=length(p)+.029*(grit-.5)+.078*n;
     float size=mix(4.48,8.86,boss);
     float d=radius-size;
     // 모래 알갱이와 씨름꾼이 쓸고 간 발자국
     float grain=zn(gw*51.)-.5;
     float sweep=zn(vec2(p.x*2.5,radius*6.3+3.*n))-.5;
     float light=l/max(.03,dot(diffuseColor.rgb,vec3(.24,.62,.14)));
     float dust=.755+.4*n+.155*sweep+.31*grain+.16*(grit-.5)+.13*(lit-.5);
     // 판을 따라 발을 끈 자국과 그 앞에 쌓인 모래
     float track=a*mix(20.,46.,boss),stride=floor(track);
     float drag=zh(vec2(stride,4.));
     vec2 foot=vec2(fract(track)-.5,d+1.62+.37*mod(stride,2.)+.61*(drag-.5));
     foot.y+=foot.x*(.63*drag-.34)+.041*grain;
     float printD=length(foot*vec2(3.9,7.1+3.4*foot.x));
     float scuff=sin(26.*d+8.*n+1.7*sweep);
     dust+=smoothstep(-3.1,-1.25,d)*(.047*scuff+.06*sweep);
     dust+=smoothstep(.08,.52,drag)*(.16*(1.-smoothstep(.03,.36,abs(printD-1.)))-.17*(1.-smoothstep(.42,1.,printD)));
     vec3 sand=mix(vec3(.868,.634,.254),vec3(.856,.653,.281),boss)*dust*clamp(.37+.46*light,.42,1.29);
     outgoingLight=mix(outgoingLight,sand,(court+boss)*(1.-smoothstep(-1.,-.65,d)));
     float weaveMask=(court+boss)*smoothstep(-1.09,-.85,d)*(1.-smoothstep(.5,.59,d));
     vec2 uv=vec2(fract(a*mix(18.,36.,boss)),clamp((d+1.)/1.57,0.,1.));
     vec3 rope=texture2D(weave,(vec2(.02,1.02)+uv*.96)/4.).rgb;
     vec3 knot=texture2D(weave,(vec2(3.02,1.02)+vec2(uv.x,fract(uv.y*3.))*.96)/4.).rgb;
     vec3 straw=vec3(.58,.44,.28)*rope;
     if(abs(d+.18)<.22)straw=knot*1.09;
     else if(abs(d+.18)<.29||abs(d+.18)>.68)straw*=vec3(.32,.34,.4);
     outgoingLight=mix(outgoingLight,straw*(.61+.46*lit),weaveMask*.84);
     outgoingLight*=1.-.25*smoothstep(.56,.74,d)*(1.-smoothstep(.79,1.22,d));
    }
    // 등잔에서 멀어질수록 둥글게 흐려진다
    float pool=0.;
    for(int i=0;i<${W.pools.image.width};i++){
     vec4 lamp=texelFetch(pools,ivec2(i,int(u+16.)),0);
     if(lamp.w==0.)break;
     vec2 d=gw-lamp.xy;
     float falloff=max(0.,1.-dot(d,d)*lamp.z);
     pool=max(pool,lamp.w*falloff*falloff*falloff);
    }
    pool*=mix(smoothstep(.38+.18*pass,.58+.17*pass,r),smoothstep(9.1,10.2,length(gw+vec2(0.,167.))),boss);
    pool*=mix(1.,smoothstep(3.65,4.48,length(gw+vec2(1.56,135.))),court);
    outgoingLight*=1.-min(.85,pool)*vec3(.04,.36,.86);
    outgoingLight+=pool*vec3(1.,.584,.046)*(.24+2.36*diffuseColor.g)*(.92+.19*lit)*(1.-.23*fair);
    #include <opaque_fragment>`);
  }
 }
}
const {sin,cos,PI}=Math,tau=PI*2,H=i=>{const a=sin(i*43.91+5)*14553;return a-Math.floor(a)};
const red=0xca3931,blue=0x266798,teal=0x258d85,gold=0xffce64,cream=0xffedbb,wood=0xb76b3a,brown=0x6e3826,ink=0x34202a,white=0xffffff;
const V=(...p)=>new T.Vector3(...p),sides=[-1,1];
// 겉감 한 장. 등 안쪽과 창호에만 불을 켠다
function surface(near=0){
 const m=new T.MeshLambertMaterial({map:tile('5skin'),vertexColors:true,alphaTest:.42,side:T.DoubleSide});
 m.onBeforeCompile=s=>{
  s.uniforms.hour=wind;
  s.vertexShader='attribute float fire; varying float hot; uniform float hour;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
   hot=abs(fire);
   if(fire<0.){transformed.x+=.07*sin(hour*3.+position.z*2.);transformed.y+=.11*sin(hour*2.+position.x*1.6);}`);
  s.fragmentShader='varying float hot;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`outgoingLight+=diffuseColor.rgb*(hot+.084);
   #include <opaque_fragment>`)
 };
 m.customProgramCacheKey=()=>'market';
 return near?peek(m,near):m
}
class Parts{
 constructor(){this.p=[];this.c=[];this.uv=[];this.i=[];this.f=[];this.m=new T.Matrix4}
 at(x,y,z,a,s,fn,rx=0,rz=0){
  const m=this.m;
  this.m=m.clone().multiply(new T.Matrix4().makeRotationFromEuler(new T.Euler(rx,a,rz,'YXZ')).scale(V(s,s,s)).setPosition(x,y,z));
  fn(this);this.m=m
 }
 grid(nx,ny,tex,col,fn,hot=0){
  const c=new T.Color(col),m=this.m.elements;
  for(let j=0;j<=ny;j++)for(let i=0;i<=nx;i++){
   const u=i/nx,v=j/ny,[x,y,z,k=1,U=u,D=v,h=hot]=fn(u,v,i,j),q=this.f.length;
   this.p.push(m[0]*x+m[4]*y+m[8]*z+m[12],m[1]*x+m[5]*y+m[9]*z+m[13],m[2]*x+m[6]*y+m[10]*z+m[14]);
   const cell=tex==16?5:tex,tx=tex==16?.508+.488*U:tex==5?.004+.488*U:U;
   this.c.push(c.r*k,c.g*k,c.b*k);this.uv.push(((cell%4)+.012+.976*tx)/4,1-((cell>>2)+.988-.976*D)/4);this.f.push(h);
   if(i&&j)this.i.push(q-nx-2,q-nx-1,q,q-nx-2,q,q-1)
  }
 }
 // 받침과 어깨, 전을 따라 돌린다
 lat(x,y,z,r,h,rows,col,t=0,n=10,d=1,hot=0){
  this.grid(n,rows.length-1,t,col,(u,v,i,j)=>{
   const [a,b,k=.54+.57*v]=rows[j];
   return [x+r*b*sin(tau*u),y+a*h,z+r*b*cos(tau*u)*d,k]
  },hot)
 }
 rod(p,q,r,col,t=0,r2=r,n=6){
  const a=V(...p),b=V(...q).sub(a),u=V(0,1,0);
  if(Math.abs(b.y)>.91*b.length())u.set(1,0,0);
  u.cross(b).normalize();const w=b.clone().cross(u).normalize();
  this.grid(n,1,t,col,(s,j)=>{
   const c=cos(tau*s)*(j?r2:r),d=sin(tau*s)*(j?r2:r);
   return [a.x+j*b.x+u.x*c+w.x*d,a.y+j*b.y+u.y*c+w.y*d,a.z+j*b.z+u.z*c+w.z*d,.72+j*.36]
  })
 }
 plank(x,y,z,w,h,d,c,t=0){
  const b=Math.min(.055,w*.12,h*.22,d*.12);
  this.grid(8,3,t,c,(u,v,i,j)=>{
   const k=j==0||j==3?b*.6:0,a=w/2-k,l=d/2-k;
   return [x+[-a+b,a-b,a,a,a-b,-a+b,-a,-a,-a+b][i],y+[-h/2,-h/2+b,h/2-b,h/2][j],z+[l,l,l-b,-l+b,-l,-l,-l+b,l-b,l][i],[.34,.63,.96,1.3][j],v,u]
  });
  this.grid(1,1,t,c,(u,v)=>[x+(v-.5)*(w-b),y+h/2,z+(u-.5)*(d-b),1.13])
 }
 disc(x,y,z,w,h,c,t,hot=0){
  this.grid(18,1,t,c,(u,v)=>[x+sin(tau*u)*v*w,y+cos(tau*u)*v*h,z,1,.5+.5*v*sin(tau*u),.5+.5*v*cos(tau*u)],hot)
 }
 panel(x,y,z,w,h,c,t,hot=0){
  this.grid(1,1,t,c,(u,v)=>[x+(u-.5)*w,y+(v-.5)*h,z,.76+.3*v],hot)
 }
 geo(){
  const g=new T.BufferGeometry;
  for(const [k,a,n] of [['position',this.p,3],['color',this.c,3],['uv',this.uv,2],['fire',this.f,1]])g.setAttribute(k,new T.Float32BufferAttribute(a,n));
  g.setIndex(this.i);g.computeVertexNormals();return g
 }
}
const rim=[[0,.85],[.2,1],[.82,1],[1,.86],[1,0]],round=[[-1,0],[-.67,.76],[0,1],[.67,.76],[1,0]];
function lamp(B,x,y,z,r=1,lit=true,fest=false){
 B.at(x,y,z,0,r,b=>{
  b.lat(0,0,0,.32,1,[[-.43,.74],[-.36,.93],[-.15,1],[.02,1]],fest?0xff503c:0x4fa9db,7,10,1,lit?1.55:.35);
  b.lat(0,0,0,.32,1,[[.02,1,1],[.26,.99,1.1],[.39,.92],[.46,.73]],fest?gold:0xff5146,7,10,1,lit?1.9:.45);
  for(const h of [-.46,.43])b.lat(0,h,0,.268,.075,rim,ink,9,8);
  b.lat(0,-.028,0,.328,.075,[[0,1],[1,1]],cream,15,10,1,lit?2:.65);
  b.rod([0,-.44,0],[0,-.76,0],.035,red,2,.075);
  b.rod([0,.44,0],[0,.68,0],.022,brown)
 })
}
const parts=new Map;
function prop(key,fn){
 if(!parts.has(key)){const b=new Parts;fn(b);parts.set(key,new T.Mesh(b.geo(),surface()))}
 return parts.get(key).clone()
}
export function tick(W){
 const u=W.sky.position.z;
 W.halo.value=u;
 if(X.boss){W.top.fog.near+=2.45;W.top.fog.far+=1.6}
 else if(u> -38)W.top.fog.near+=3*(1-T.MathUtils.smoothstep(-u,30,38));
 for(const {g,u:z} of this.lp)g.visible=z+u> -1.52;
 for(const [m,z] of W.market)m.visible=Math.abs(z+u)<(X.boss?42:31)
}
export function land(){return X.world.dust}
export function free(W){
 W.dust=null;
 W.pools.dispose();
 for(const [key,m] of parts)if(key!='post'&&key!='plank'){m.material.dispose();m.geometry.dispose()}
 parts.clear();
 this.pk=this.lp=null;for(const z of this.zones)z.mouths=null
}
export function heap(side){
 const b=new Parts;
 b.m.makeScale(1,side=='a'?.51:.45,1);
 b.lat(0,0,0,.52,.3,[[0,1,.42],[.43,.84,.62],[.8,.52,.95],[1,0,1]],0xc69248,10,11);
 for(let i=0;i<55;i++){
  const r=H(i*3)*.54,a=i*2.4,x=r*cos(a),z=r*sin(a),y=.31-r*r*.89,w=.08+H(i+2)*.18;
  b.grid(2,1,1,i%3?0xf3ca79:0x996634,(u,v)=>[x+(u-.5)*w*2,y+.046*sin(PI*u)-.082*u,z+.045*v+.28*w*sin(i)*u,.75+.45*v])
 }
 for(let i=0;i<9;i++){
  const a=i*2.4,r=.43*Math.sqrt(i/9),x=r*cos(a),z=r*sin(a),y=.309-r*r*.92+.043*sin(i*3.8);
  if(side=='a'||i%3==0)b.at(x,y,z,a,.22+.11*H(i),q=>{
   q.grid(4,4,13,[0xff6561,0xffda43,0x6bc6ff,0xfff8ee,0x75c691][i%5],(u,v)=>[u-.5,.75*((u-.5)**2+(v-.5)**2)+.06*sin(u*22),v-.5,1.35],.18)
  });
  else b.at(x,y,z,a,.11,q=>q.lat(0,0,0,1,.8,round,i%2?0xffecbb:0xe6a444,15,6,.72),.8)
 }
 // 더미가 가장 커도 예고 면 아래에 둔다
 const geo=b.geo(),p=geo.attributes.position;
 for(let i=0;i<p.count;i++)p.setY(i,.026+.009*T.MathUtils.clamp(p.getY(i)*4,0,1));
 return {geo,mat:surface(),colors:[red,gold,cream,teal,blue].map(c=>'#'+c.toString(16))}
}
// 두 겹 가죽에 박은 못과 양쪽을 당기는 줄
function drum(b,n=20){
 b.lat(0,0,0,1,1,[[-.99,.82],[-.94,.88],[-.74,.89],[0,.98],[.74,.89],[.94,.88],[.99,.82]],wood,0,n);
 for(let i=0;i<6;i++)b.grid(4,1,5,white,(u,v)=>[.997*sin((i+u)*tau/6),.69*(v-.5),.997*cos((i+u)*tau/6),1.24],.14);
 for(const s of sides){
  b.at(0,0,0,0,1,q=>{
   q.lat(0,0,0,1,1,[[.72,.91],[.76,.96],[.93,.94],[.99,.89],[1,.81]],cream,15,n);
   q.at(0,1,0,0,1,g=>g.disc(0,0,0,.83,.83,white,16,.14),-PI/2);
   for(const y of [.36,.71])q.lat(0,y,0,y>.5?.938:.994,.07,[[0,.98],[.2,1],[1,.995]],y>.5?ink:gold,1,n);
   for(let i=0;i<12;i++){
    const a=tau*i/12,x=sin(a),z=cos(a);
    q.lat(x*.95,.86,z*.95,.056,.057,round,ink,9,5);
    for(const d of sides)q.rod([x*.93,.73,z*.93],[sin(a+d*.26),.39,cos(a+d*.26)],.023,cream,1,.026,4)
   }
  },s>0?0:PI)
 }
}
// 옆으로 눕힌 원래 통의 길이와 두 반지름
export const barrel=()=>prop('drum',b=>{
 b.m.makeScale(1,.896,.908);b.at(0,0,0,0,1,drum,0,PI/2)
});
export const redlamp=()=>prop('fall',b=>b.at(0,0,0,0,1.18,q=>{
 q.lat(0,0,0,.53,.44,round,0xff4733,7,16,1,.88);
 for(const s of sides)q.lat(0,s*.418-.05,0,.29,.09,rim,gold,1);
 q.rod([0,-.42,0],[0,-.94,0],.038,red,2,.094);
 for(let j=0;j<10;j++)q.at(0,0,0,j*tau/10,1,g=>g.grid(1,4,1,gold,(u,v)=>[(u-.5)*.026,(v-.5)*.78,.54*cos((v-.5)*2.3)]))
}));
export const post=()=>prop('post',b=>{
 b.lat(0,0,0,.22,.4,rim,0x887b70,15,8);
 b.rod([0,.2,0],[0,3.48,0],.106,wood,0,.074,8);
 b.plank(.4,3.34,0,1.35,.12,.13,wood);
 b.rod([0,2.9,0],[.53,3.34,0],.051,brown);
 for(const y of [.38,3.14,3.38])b.lat(0,y,0,.13,.12,rim,gold,1,8)
});
export function lantern(){
 const b=new Parts;lamp(b,0,.53,0,1,false);return new T.Mesh(b.geo(),surface(.39))
}
export const board=()=>prop('plank',b=>{
 for(let j=-1;j<=1;j++){
  b.plank(0,.1,.495*j,4.4,.2,.486,0xe4a55e);
  if(j){
   b.grid(1,1,2,j>0?red:blue,(u,v)=>[(u-.5)*4.4,.206,j*.495+(v-.5)*.32],.19);
   b.grid(1,1,11,cream,(u,v)=>[(u-.5)*4.4,.208,j*.495+(v-.5)*.165],.23)
  }
 }
 for(const s of sides){
  b.plank(1.9*s,.12,0,.18,.24,1.52,gold,1);
  for(let j=-1;j<=1;j++)b.lat(1.9*s,.242,j*.49,.057,.028,round,ink,9,7)
 }
});
export const candy=()=>prop('sweet',b=>{
 for(let i=-1;i<=1;i++)b.at(i*.36,0,i?0:.2,0,1,q=>{
  q.lat(0,0,0,.2,1,[[-.75,0],[-.73,.72],[-.64,.96],[.57,1],[.72,.82],[.75,0]],i?i>0?0xffdfdd:0xfff1cf:gold,15,10);
  for(let j=0;j<3;j++)q.grid(1,20,2,i?0xeeb776:cream,(u,v)=>[.201*sin(v*10+j*2.094+u*.45),1.28*v-.64,.201*cos(v*10+j*2.094+u*.45)])
 },0,i*.2)
})
// 둥글게 빚어 볼록하게 구운 귀면와
function mask(b,mouth=false){
 b.lat(0,0,0,.92,.92,round,0x486863,9,24,.29);
 b.grid(36,7,6,white,(u,v)=>{
  const x=sin(tau*u)*v,y=cos(tau*u)*v;
  const nose=.14*Math.exp(-x*x*14-y*y*21);
  return [.92*x,.92*y,.32-.14*v*v+nose,1.08-.09*v,.5+.5*x,.5+.5*y]
 },.32);
 if(mouth)b.at(0,-.38,.27,0,1,q=>{
  q.lat(0,0,0,.375,.22,[[0,.86],[.45,1],[.98,.91],[1,.73]],red,2,14);
  q.lat(0,.195,0,.27,.02,[[0,1],[1,0]],0x49efda,9,14,1,1.35)
 },PI/2)
}
export function totem(){
 const b=new Parts;
 b.lat(0,0,-.35,.64,.32,rim,0x79685a,15);
 b.lat(0,.21,-.35,.45,2.19,[[0,.95],[.27,.91],[.83,.84],[1,.76],[1,0]],wood,0,10);
 for(const y of [.27,.52,2.13])b.lat(0,y,-.35,.48,.14,rim,gold,1);
 b.at(0,1.5,-.08,0,.7,q=>mask(q,true));
 return new T.Mesh(b.geo(),surface(.64))
}
// 기왓골과 처마의 들린 끝
function roof(b,w,d,h,hay=false){
 const curve=(u,v)=>h*(v*.46+v*v*.54)+(.09+.29*(1-v))*Math.pow(Math.abs(2*u-1),3);
 for(const s of sides)b.at(0,0,0,s<0?PI:0,1,q=>{
  const n=hay?12:Math.ceil(w*2.8);
  q.grid(n*2,5,hay?10:3,hay?0xe6b35e:0x537794,(u,v)=>[w*(u-.5)*(1-.19*v),curve(u,v)+.048*cos(u*n*tau),d*(1-v),1.14-.25*v]);
  q.grid(n*2,1,hay?10:0,hay?0xb28140:0x793622,(u,v)=>[w*(u-.5),curve(u,0)-.23+v*(.24+.05*cos(u*n*tau)),d+.012,.52+.5*v]);
  if(!hay)for(let i=0;i<=n;i++){
   const u=i/n;
   q.disc(w*(u-.5),curve(u,0)-.012,d+.035,.095,.096,0x7091a7,9);
   q.disc(w*(u-.5),curve(u,0)-.012,d+.04,.055,.055,0x2f454c,9)
  }
  q.grid(6,1,hay?10:0,hay?0xb28140:brown,(u,v)=>[(.5-.095*u)*w,curve(1,u)*v-.23*(1-v),d*(1-u)]);
  if(hay)for(let j=0;j<41;j++){
   const u=H(j);
   q.rod([(u-.5)*w,curve(u,0)-.15,d+.02],[(u-.5)*w+.04,curve(u,0)-.23-H(j+5)*.13,d+.12],.024,0xe9bd69,1,.007,3)
  }
 });
 b.rod([-.44*w,h+.13,0],[.44*w,h+.13,0],.145,hay?0xd39a49:0x456482,hay?1:9);
 for(const s of sides)b.rod([s*.39*w,h+.1,0],[s*.463*w,h+.39,0],.18,hay?0xaa693a:0x496f83,0,.105)
}
function swag(b,x,y,z,w,h,c){
 b.grid(18,4,2,c,(u,v)=>[x+(u-.5)*w,y-h*(1-v)*(.21+.85*sin(u*PI)**.68),z+.14*sin(u*PI)+.06*cos(u*26+v*3),.84+.26*cos(u*32+v*4)+.26*v]);
 b.grid(18,1,1,gold,(u,v)=>[x+(u-.5)*w,y-h*(.21+.85*sin(u*PI)**.68)+.06*v,z+.16*sin(u*PI)+.06*cos(u*26),1.28])
}
export function gateMake(u,boss){
 const b=new Parts;
 for(const s of sides){
  const x=s*3.08;
  b.lat(x,0,0,.76,.79,[[0,.97],[.14,1],[.26,.85],[.78,.79],[.94,.9],[1,.72],[1,0]],0x8a8382,15,8);
  b.lat(x,.69,0,.43,3.3,[[0,1,.53],[.2,.96,.81],[.82,.83,1.2],[1,1,.6]],boss?0xa63526:wood,0,12);
  for(const y of [.78,1.01,3.17,3.44])b.lat(x,y,0,.48,.17,rim,y==1.01||y==3.44?gold:teal,1,12);
  b.rod([x,2.98,0],[s*1.88,3.91,0],.15,red,0,.21,8);
  b.plank(x,3.68,0,1.7,.24,1.46,teal,11);
  b.rod([x,2.92,.13],[s*2.03,3.85,.14],.062,gold);
  b.rod([s*2.13,3.86,.62],[s*2.13,3.31,.62],.033,gold);
  lamp(b,s*2.13,2.76,.62,1.13,true,boss);
  swag(b,s*1.45,3.81,.37,2.86,.76,boss?red:s<0?teal:red);
  b.grid(5,7,2,s<0?blue:red,(t,v)=>[x+.43*(t-.5)+s*.21*sin(v*4),1.17+v*2.41+.17*t,.53+.1*sin(v*8+t*2),.73+.49*t])
 }
 b.plank(0,3.94,0,8.55,.56,1.01,brown);
 b.panel(0,3.94,.518,8.34,.41,white,11,.25);
 b.at(0,4.23,0,0,1,q=>roof(q,9.38,1.39,1.03));
 if(boss)b.at(0,3.76,1.47,0,1.17,q=>mask(q));
 else{
  b.plank(0,3.63,.78,1.78,.72,.23,ink);
  b.panel(0,3.64,.91,1.64,.58,white,5,.49);
  lamp(b,0,3.05,1.14,.78,true,true)
 }
 return new T.Mesh(b.geo(),surface())
}
// 옹기 전과 잿물 자국
function jar(b,x,y,z,s,c=0x8c4a32){
 b.at(x,y,z,0,s,q=>{
  q.lat(0,0,0,.54,1,[[0,.57,.34],[.14,.76,.54],[.49,1,.78],[.72,.94,1.24],[.86,.66,.79],[.94,.61],[.97,.71],[1,.7],[1,.57],[.92,0,.09]],c,9,11);
  q.lat(0,.65,0,.542,.083,[[0,.99],[1,.96]],0xedc384,1,11)
 })
}
function mat(b,x,y,z,w,d){
 b.grid(8,2,8,0xe9b764,(u,v)=>[(u-.5)*w+x,y+.02*cos(24*u),z+(v-.5)*d,.89+.16*v]);
 for(const s of sides)b.rod([x-w/2,y,z+s*d*.49],[x+w/2,y,z+s*d*.49],.048,0xa26939,1)
}
function wares(b,k){
 b.plank(0,.76,0,3.1,.18,1.04,wood);
 for(const x of sides)b.plank(1.23*x,.33,0,.19,.84,.86,brown);
 b.panel(0,.52,.49,2.86,.38,white,k==1?5:11,.13);
 mat(b,0,.88,0,3,.99);
 if(k==1){
  for(let i=0;i<4;i++)jar(b,-1.09+i*.72,.89,0,.54+.18*H(i),i==1?0x499897:0x9c5036);
  jar(b,.84,0,.94,1.08);jar(b,1.5,0,.76,.59)
 }else if(k==2){
  for(let i=0;i<3;i++){
   const x=(i-1)*.91;
   b.lat(x,.91,0,.45,.48,[[0,.56],[.12,.68],[.84,1],[1,.98],[.95,.91],[.32,.49],[.31,0]],0xffc771,8,12);
   b.lat(x,1.32,0,.46,.08,rim.slice(0,4),0xa66132,1)
  }
  for(let i=0;i<4;i++)b.at(-1.36+i*.34,.066,.91,.13*(i-2),1,q=>{
   q.lat(0,0,0,.155,.098,round,0xe6b461,8,9,2.24);
   for(const s of sides)q.rod([s*.14,.035,0],[0,.18,.19],.033,cream,1)
  })
 }else{
  for(const s of sides){
   b.lat(s*.74,.9,0,.54,.12,rim,0xb2542c,9,12,.83);
   for(let j=0;j<9;j++){
    const x=s*.74+(j%3-1)*.255,z=(Math.floor(j/3)-1)*.25;
    if(s>0)b.lat(x,1.09,z,.147,.123,round,[cream,0xf19a88,0xb5d37f][j%3],15,6);
    else b.rod([x,1.02,z],[x+.1,1.18+.16*H(j),z-.14],.064,j%2?gold:cream,15,.059,6)
   }
  }
 }
}
// 천막은 처진 천 아래에 술을 늘인다
function canopy(b,c,w=4){
 for(const s of sides)b.rod([s*w*.47,-.36,1.38],[s*w*.47,2.87,1.38],.096,wood,0,.069);
 b.rod([-w*.51,2.76,1.38],[w*.51,2.76,1.38],.073,brown);
 for(let i=0;i<5;i++){
  const f=(u,v)=>{const a=(i+u)/5;
   return [(a-.5)*w,3.64-.82*v-.36*sin(PI*a)-.29*sin(PI*v)+.059*cos(u*12.56+v),-1.17+2.7*v,.91+.24*cos(u*12.56+v)]
  };
  const dye=i%2?cream:c;
  b.grid(6,4,2,dye,f);
  b.grid(6,2,2,dye,(u,v)=>{
   const [x,y,z,k]=f(u,1);
   return [x,y-(1-v)*(.18+.24*sin(u*PI)),z+.06*sin(u*7),k*(.61+.4*v)]
  });
  b.grid(6,1,1,gold,(u,v)=>{
   const [x,y,z]=f(u,1);
   return [x,y-.18-.24*sin(u*PI)+.046*v,z+.016+.06*sin(u*7)]
  })
 }
}
function shop(b,k,kind,c){
 if(kind!=2){
  b.plank(0,1.24,-1.19,4.43,3.53,2.11,brown);
  for(let i=-1;i<=1;i++){
   b.panel(i*1.41,1.8,-.11,1.36,1.99,white,4,.93);
   b.rod([i*1.41-.7,0,0],[i*1.41-.7,3.2,0],.11,wood)
  }
  b.plank(0,3.03,0,4.69,.28,.32,red,11);
  b.at(0,3.15,-1.1,0,1,q=>roof(q,5.35,2.02,1.26,kind==1))
 }else{
  b.panel(0,1.53,-1.27,4.04,3.72,c,2);
  for(const s of sides)b.rod([s*1.92,-.4,-1.15],[s*1.92,3.7,-1.15],.112,wood)
 }
 if(kind!=1)canopy(b,c);
 else swag(b,0,3.11,.86,4.44,.54,c);
 b.at(0,.06,.84,0,1,q=>wares(q,k));
 lamp(b,-1.59,1.96,1.56,.81,true,k==1)
}
function cart(b){
 b.plank(0,.75,0,2.62,.19,1.42,wood);
 for(const s of sides){
  b.rod([-2.36,1.21,s*.46],[1.31,.63,s*.46],.076,brown);
  for(let j=0;j<2;j++)b.plank(0,.93+j*.21,s*.65,2.51,.18,.12,wood);
  b.at(.15,.7,.87*s,0,1,q=>{
   q.lat(0,0,0,.71,.15,[[0,.84],[0,1],[.78,1],[1,.95],[1,.83],[0,.84]],wood,0,16);
   for(let j=0;j<10;j++)q.rod([0,.06,0],[.62*cos(j*tau/10),.06,.62*sin(j*tau/10)],.039,wood);
   q.lat(0,0,0,.149,.24,rim,0xf5b257,9)
  },s*PI/2)
 }
 for(let i=0;i<3;i++)jar(b,(i-1)*.76,.83,0,.71+i*.1,i==2?teal:brown)
}
function pole(b,c){
 b.rod([0,-.23,0],[0,4.14,0],.1,wood,0,.058);
 b.rod([-.24,3.96,0],[1.27,3.96,0],.051,wood);
 b.grid(8,7,2,c,(u,v)=>[.13+1.03*u+.14*sin(v*6),1.56+v*2.39+.23*u,.14*sin(u*7+v*5),1+.27*sin(u*6+v*5)]);
 b.disc(.69,3,.18,.44,.44,white,6,.44);
 b.lat(0,4.16,0,.13,.17,round,gold,9,7)
}
function guardian(b){
 b.lat(0,-.11,0,.44,3.67,[[0,1,.42],[.48,.89,.82],[.9,.99,1.19],[1,.87],[1,0]],wood,0,9);
 for(const h of [.28,1.63,3.23])b.lat(0,h,0,.47,.15,rim,h==3.23?red:gold,1,9);
 b.lat(0,3.39,0,.71,.61,[[0,.93],[.13,1],[.19,.64],[.84,.53],[1,.45],[1,0]],ink,0,10);
 for(const s of sides){
  b.lat(.199*s,2.86,.38,.156,.176,round,cream,15,8,.66,.45);
  b.lat(.185*s,2.87,.47,.073,.105,round,ink,9,7,.58);
  b.rod([.038*s,3,.45],[.48*s,3.17,.38],.073,ink,0,.097);
  b.rod([s*.23,2.04,.38],[s*.37,2.46,.45],.086,cream,15,.003)
 }
 b.lat(0,2.61,.456,.138,.237,round,0xcd7146,0,8);
 b.lat(0,2.193,.348,.38,.155,round,red,9,10,.35);
 for(let i=-2;i<=2;i++)b.plank(i*.114,2.21,.469,.097,.149,.083,cream,15)
}
function bird(b){
 b.rod([0,-.31,0],[.26,4.52,0],.13,wood,0,.058);
 b.lat(.24,4.58,0,.44,.179,round,0xb67743,0,8,.46);
 b.rod([.45,4.58,0],[.57,4.99,0],.088,wood);
 b.lat(.58,5.02,0,.141,.133,round,wood,0,7);
 b.rod([.61,5.02,0],[.96,4.96,0],.064,gold,0,.005);
 b.rod([-.06,4.57,0],[-.53,4.86,0],.124,wood,0,.027)
}
function stand(b){
 for(const s of sides){
  b.rod([s*.74,.02,.53],[s*.74,1.74,-.53],.087,red);
  b.rod([s*.74,.02,-.53],[s*.74,1.74,.53],.087,wood)
 }
 b.plank(0,.55,0,2.36,.15,.76,brown);
 b.at(0,1.49,0,0,.95,q=>drum(q,16),1.21)
}
// 줄 양끝은 묶고 가운데를 늘어뜨린다
function line(b,w,h,n,glow,bunting){
 for(const s of sides)b.rod([s*w*.5,-.19,0],[s*w*.5,h+.14,0],.091,wood,0,.059);
 const at=t=>[(t-.5)*w,h-1.07*sin(t*PI),.36*cos(t*PI)];
 for(let j=0;j<18;j++)b.rod(at(j/18),at((j+1)/18),.029,0xca9a58,1,.029,4);
 if(bunting)for(let i=1;i<n;i++){
  const [x,y,z]=at(i/n);
  b.grid(4,3,2,[red,gold,teal,cream,blue][i%5],(t,v)=>[
   x+(t-.5)*.71*v,y-.64*(1-v),z+.16*sin(4*v+3*t),.87+.29*sin(t*7+v)
  ],.57)
 }
 for(let i=0;i<n;i++){
  const [x,y,z]=at((i+.5)/n);
  lamp(b,x,y-.48,z,.78,true,i%3==1);
  glow(b,x,y-.48,z,2.74,0xffdc62)
 }
}
function bazaar(W){
 const chunks=new Map,points=[],matl=surface(.76);
 function set(x,u,a,y,s,fn){
  const k=Math.floor(u/6)*6;
  if(!chunks.has(k))chunks.set(k,new Parts);
  chunks.get(k).at(x,y,-u,a,s,fn)
 }
 const edge=(u,sd,o,a,s,fn,y=0)=>set(cx(-u)+sd*(hw(-u)+o),u,-sd*a,y,s,fn);
 function glow(b,x,y,z,w,c){
  const p=V(x,y,z).applyMatrix4(b.m);
  points.push([p,w,new T.Color(c)])
 }
 function spirit(b){
  b.panel(0,0,0,.77,1.17,white,14,-2.1);
  b.panel(0,-.11,.02,.33,.51,white,14,-4.8);
  glow(b,0,0,0,2.24*b.m.getMaxScaleOnAxis(),0x22eac6)
 }
 // 고갯마루의 돌무더기와 서낭당
 W.rows(-9,39,2.18,(i,u,s,a,d)=>{
  u+=a*1.3;
  edge(u,s,.89+d,.18,.78+d*.69,b=>{
   for(let j=0;j<3;j++)b.lat(.57*cos(j*2.4),.14,.45*sin(j*2.4),.58+.21*H(i+j),.63+.31*H(j+i*7),[[-.63,.7],[0,1],[.63,.84],[.89,.51],[1,0]],j==0?0x537b73:0x5c727b,15,7,.87);
   if(i%2==0) b.at(0,1.33+a,.61,0,.94,spirit)
  })
 });
 for(const [u,s] of [[4,-1],[8,1],[14,-1],[24,1],[29,-1],[30.8,1],[36,-1]]){
  edge(u,s,.47,.46,1.1,guardian);
  edge(u+.74,s,1.1,.61,1.16,bird);
  edge(u-.29,s,-.24,0,1.22,spirit,1.31)
 }
 // 고갯길의 풀과 짚새끼, 흩어진 작은 불씨
 W.rows(10,31,.45,(i,u,s,a,d)=>{
  if(a<.32)return;
  edge(u,s,-1.31-d*.89,.4,.49+a*.37,b=>{
   for(let j=0;j<3;j++)b.at(j*.18,0,.11,j*1.2,1,q=>q.panel(0,.28,0,1.12,.74,0x96e9bd,12,.21));
   if(a>.79)b.at(.32,.56,.04,0,.52,spirit)
  })
 });
 for(const s of sides){
  edge(28.32,s,-.48,.34,.93,b=>{
   b.lat(0,0,0,.51,.79,[[0,1],[.61,.84],[1,.78],[1,0]],0x59636c,15,7);
   b.lat(0,.74,0,.54,.14,rim,0x9b8764,1,8);
   b.at(0,1.26,0,0,1.44,spirit)
  });
  edge(61.8,s,.52,.66,.83,b=>wares(b,s>0?1:0),.12);
  // 등불 골목의 낮은 진열대와 떡 광주리
  edge(108.56,s,.39,.86,.92,b=>{
   b.plank(0,.18,0,2.46,.38,1.38,brown);
   mat(b,0,.39,0,2.48,1.38);
   for(let i=0;i<3;i++){
    const x=.73*(i-1);
    b.lat(x,.4,.09,.384,.42,[[0,.68],[.82,1],[1,.98],[1,.85],[.62,.77],[.61,0]],0xffcc7a,8,11);
    for(let j=0;j<6;j++)b.lat(x+.18*cos(j*2.4),.753+.023*j,.1+.17*sin(j*2.4),.118,.127,round,[0xffcf57,cream,0xfd8881][i],15,6)
   }
   b.rod([s*.91,.33,-.54],[s*.91,2.32,-.54],.079,wood);
   b.rod([s*.94,2.25,-.54],[.04,2.25,-.54],.071,brown);
   lamp(b,.08,1.73,-.54,.88,true,true);glow(b,.08,1.73,-.54,2.43,gold)
  },.036)
 }
 // 길이 좁아지는 모퉁이의 좌판은 마당 쪽으로 돌린다
 for(const [u,c] of [[64.3,red],[110.1,teal],[146.5,blue]])for(const s of sides){
  edge(u,s,u>140?1.67:1.59,.76,u>140?.88:.77,b=>{
   for(const x of [-1,0,1])b.panel(1.31*x,1.54,-.55,1.27,2.5,white,4,1.57);
   canopy(b,s<0?c:0xe34b35);
   b.at(0,0,.75,0,1,q=>wares(q,s<0?0:1));
   lamp(b,-s*1.43,1.92,1.54,.84,true,true);
   glow(b,-s*1.43,1.92,1.54,3.21,0xffce47);
   if(u<65){
    lamp(b,s*1.43,1.92,1.54,.89,true,false);
    glow(b,s*1.43,1.92,1.54,3.48,0xffde66)
   }
  },.08)
 }
 for(const [u,s] of [[94.6,-1],[96.7,1],[131,-1],[139.8,-1],[141.2,1]]){
  edge(u,s,.17,1.48,.91,b=>{
   const arm=u<110?3.04:2.06;
   b.rod([0,0,0],[0,2.56,0],.082,wood);
   b.rod([0,2.52,0],[0,2.48,arm+.18],.062,brown);
   b.rod([0,1.52,0],[0,2.48,arm*.57],.051,wood);
   lamp(b,0,1.97,arm,.87,true,true);
   glow(b,0,1.97,arm,2.63,gold)
  })
 }
 // 각 점포 앞에 내민 좌판
 const shops=[[-3,1,1,2],[3,1,0,1],[10,-1,1,0],[34.5,1,2,1],[39,-1,1,0],[42,1,0,2],[48,-1,2,1],[51,1,1,0],[55,-1,0,2],[59,1,2,2],[64,-1,0,1],[68,1,1,0],[73,-1,2,2],[76.6,1,0,1],[81,-1,1,0],[89.7,1,0,0],[92,-1,1,2],[96.5,1,2,0],[99,-1,0,0],[104,1,1,2],[109.4,-1,0,0],[112,1,2,1],[117,-1,1,0],[120,1,0,2],[125,-1,2,1],[129,1,0,0],[135,-1,1,2],[141,1,2,2],[147,-1,0,1],[151,1,1,0]];
 shops.forEach(([u,s,k,t],i)=>{
  edge(u,s,2.78+.29*H(i),1.34+.34*H(i+2),.91+.13*H(i+4),b=>{
   shop(b,k,t,[red,teal,blue,0xe6a032][i%4]);
   glow(b,-1.59,2,1.65,2.65,0xffd738)
  },.39)
 });
 for(const [u,s] of [[2,-1],[38,1],[57,-1],[63.9,1],[71,-1],[92,1],[105.7,-1],[115,1],[137,1],[149,1]])edge(u,s,1.79,.64,.9,cart,.18);
 for(const [u,s,k] of [[44,-1,1],[54,1,0],[66,-1,1],[77.4,1,2],[96,-1,0],[110.4,1,2],[122,-1,1],[132,1,0],[141.8,-1,2]])edge(u,s,u==77.4?2.14:1.21,.85,.86,b=>wares(b,k),.07);
 // 쉼터에서 식는 차
 edge(84.89,-1,1.19,.42,.93,b=>{
  b.plank(0,.32,0,1.94,.64,1.06,brown);
  mat(b,0,.67,0,2.01,1.1);
  b.lat(.15,.72,0,.423,.62,[[0,.55],[.12,.87],[.46,1],[.76,.79],[.87,.56],[.97,.61],[1,0]],0x74ae96,9,13);
  b.lat(.15,1.37,0,.091,.079,round,gold,9);
  b.rod([.44,.9,0],[.83,1.29,0],.14,0x70ad99,9,.076,9);
  for(let i=0;i<9;i++){
   const pt=t=>[.15+.37*cos(t*PI),1.13+.66*sin(t*PI),-.04];
   b.rod(pt(i/9),pt((i+1)/9),.039,gold,1)
  }
  for(let i=0;i<2;i++)b.lat(-.59,.71,i*.44-.14,.167,.191,[[0,.66],[.84,1],[1,1],[1,.81],[.78,0]],cream,9,10);
  b.rod([-.91,0,-.43],[-.91,2.69,-.43],.069,wood);
  lamp(b,-.91,1.99,-.43,.91,true,true);glow(b,-.91,1.99,-.43,2.67,gold)
 },.04);
 for(const [u,w,h,n] of [[6,7,5.14,5],[42,8.8,4.53,6],[57.5,12.7,3.77,9],[62.4,11,3.94,8],[92.3,13,4.73,9],[95,13.5,4.96,9],[104.3,12.6,4.01,9],[108.1,10.8,4.14,8],[123,8,4.63,6],[140.55,12.9,3.84,9]]){
  set(cx(-u),u,.076,0,1,b=>line(b,w,h,n,glow,u>55&&u<63))
 }
 for(const u of [16,26,36,45,52,58,70,75,89,94,101,104,111,119,126,130,136,150]){
  for(const s of sides)if(H(u+s)>.23)edge(u+s*.48,s,.59,1.47,.95,b=>{
   const arm=1.03+Math.max(0,hw(-u)-2.5)*(u>125?.43:.81);
   b.rod([0,0,0],[0,3.43,0],.093,wood,0,.063);
   b.rod([0,3.38,0],[0,3.32,arm+.16],.062,wood);
   b.rod([0,2.34,0],[0,3.34,arm*.62],.055,brown);
   lamp(b,0,2.77,arm,.89,true,u%2==0);
   glow(b,0,2.77,arm,2.46,0xffda53)
  })
 }
 // 멍석 끝에 흐트러진 볏짚
 W.rows(46,61,.71,(i,u,s,a,d)=>{
  edge(u,s,1.88+.37*a-hw(-u),0,1,b=>{
   for(let j=0;j<8;j++){
    const f=i*17+j;
    if(H(f+3)<.32||a<.24)continue;
    b.at(.79*(H(f)-.5),.03,.69*(H(f+5)-.5),j*1.78+d,.56+H(f+2),q=>{
     q.grid(2,1,8,j%2?0xe4b55b:0x976c32,(v,t)=>[(v-.5)*.257,.009*sin(v*PI),t*.026+.04*v*v],.11)
    })
   }
  })
 });
 // 등불 아래 남은 꽃잎
 W.rows(92,107,1.21,(i,u,s,a,d)=>{
  const w=hw(-u);
  edge(u,s,-w*(.36+a*.26),d*4,1,b=>{
   for(let j=0;j<5;j++)b.at(.87*cos(j*2.4)*a,.033,.64*sin(j*2.4),j,.59+.46*H(i+j),q=>{
    q.grid(5,1,2,[0xffba75,0xffdf8b,0xe45b51][j%3],(v,t)=>[(v-.5)*.18,.009*cos(6*v),.11*(t-.5)*sin(v*PI)**.62+.051*v*v],.16)
   })
  })
 });
 W.rows(-9,155,.74,(i,u,s,a,d)=>{
  if(a<.23)return;
  edge(u+.48*d,s,(u>62&&u<86?.48:.09)+a*.58,0,.64+d*.6,b=>{
   for(let j=0;j<3;j++)b.at(j*.12,-.13,.04,j*1.11,1,q=>q.panel(0,.39,0,1.21,1.17,u<37?0x99dfce:0xffe996,12,.12))
  },a*.14)
 });
 for(const [u,s] of [[128,-1],[134,1],[140,-1],[144.25,1],[144.7,-1],[153,-1]]){
  edge(u,s,.97,.49,1.05,stand,.1);
  edge(u+.5,s,1.8,.3,1.24,b=>pole(b,s<0?red:blue),.24)
 }
 // 멍석을 둥글게 깔고 장막 뒤에도 불을 잇는다
 for(let j=-8;j<=8;j++){
  const a=j*tau/22,x=sin(a),z=cos(a),s=j%2?red:teal;
  set(13.97*x,BU+13.97*z,-a,.71,1,b=>{
   b.plank(0,-.63,0,4.11,1.22,3.32,brown);
   b.panel(0,-.31,1.67,4.09,.48,white,11,.23);
   mat(b,0,.035,.94,3.95,1.43);
   if(j%2==0){
    canopy(b,s,4.6);b.panel(0,1.49,-1.24,4.41,3.59,s,2);
    swag(b,0,1.98,-.53,4.03,.82,j?red:gold);b.panel(0,1.29,-.91,3.8,2.57,white,4,j?.64:1.92)
   }else b.at(0,.1,0,0,1,stand);
   b.rod([-1.39,2.74,1.32],[-1.39,2.66,3.14],.06,wood);
   lamp(b,-1.39,2.08,3.04,.86,true,j%2==0);
   glow(b,-1.39,2.08,3.04,2.7,0xffcc48)
  });
  if(j%2==0)set(17*x,BU+17*z,-a,.36,1.26,b=>{
   b.plank(0,1.25,-1,8.3,4.8,2.34,brown);
   b.panel(0,2.24,.24,7.92,2.49,white,4,.82);
   b.at(0,3.74,-.89,0,1,q=>roof(q,8.77,2.45,1.3));
   for(const s of sides)b.at(2.89*s,.8,1.63,0,1.08,q=>pole(q,s<0?red:blue))
  })
 }
 // 흙담 너머의 겹지붕
 for(const u of [14,28,46,55,70,93,104,119,131,141,151])for(const s of sides){
  edge(u+s*1.94,s,6.32,1.31,1.07+H(u+s)*.32,b=>{
   b.plank(0,1.78,0,8.62,3.93,3.06,0x684339);
   b.panel(0,2.53,1.55,8.23,1.81,white,4,.63);
   // 먼 처마는 기왓골도 겉그림으로
   for(const side of sides)b.grid(12,3,u<52?10:3,u<52?0xb47944:0x536e83,(a,v)=>[
    (a-.5)*9.13*(1-.18*v),3.71+1.47*v*v+.38*(2*a-1)**4,side*2.4*(1-v),.72+.24*v
   ]);
   b.rod([-3.99,5.27,0],[3.99,5.27,0],.19,0x374d65,9)
  },.61)
 }
 // 장승과 수레 발치의 그늘
 const shadows=new Parts;
 for(const [u,s,r] of [[29,-1,1.8],[30.8,1,1.7],[38,1,2.4],[63.9,1,2.1],[71,-1,1.8],[84.89,-1,1.7],[108.56,1,1.6],[108.56,-1,1.6],[115,1,1.8],[144.25,1,2.2],[144.7,-1,2.2]]){
  shadows.grid(1,1,0,ink,(x,z)=>[cx(-u)+s*(hw(-u)+.45)+(x-.5)*r*2.6,.038,-u+(z-.5)*r*1.74])
 }
 const contact=new T.Mesh(shadows.geo(),new T.ShaderMaterial({transparent:true,depthWrite:false,side:T.DoubleSide,
  vertexShader:'varying vec2 v;varying float fade;void main(){v=uv*4.-vec2(.5,3.5);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);fade=1.-smoothstep(13.,27.,gl_Position.w);}',
  fragmentShader:'varying vec2 v;varying float fade;void main(){gl_FragColor=vec4(.065,.045,.09,.55*fade*(1.-smoothstep(.11,.49,length(v))));}'}));
 contact.renderOrder=.1;W.s.add(contact);
 // 보스 문 앞에서는 지나온 좌판을 일찍 걷는다
 for(const [u,b] of chunks){
  const m=new T.Mesh(b.geo(),u==144?surface(.94):matl);
  m.receiveShadow=true;W.add(Math.min(u+3,BU+23),m);(W.market||=[]).push([m,u+3])
 }
 W.pools=lampMap(points);
 halos(W,points)
}
function halos(W,list){
 const b=new Parts;
 for(const [p,w,c] of list)b.grid(1,1,0,c,(u,v)=>[p.x,p.y,p.z,1,u,v,w]);
 const g=b.geo(),m=new T.ShaderMaterial({transparent:true,vertexColors:true,depthWrite:false,blending:T.AdditiveBlending,uniforms:{time:wind,hero:W.halo={value:0}},
 vertexShader:`attribute float fire;varying vec3 tint;varying vec2 v;uniform float time,hero;
 void main(){vec4 p=viewMatrix*vec4(position,1.);v=uv*4.-vec2(.5,3.5);
 tint=color*smoothstep(-1.2,1.,hero-position.z)*(.77+.13*sin(time*4.+position.z))*smoothstep(7.,11.,-p.z)*(1.-smoothstep(18.,34.,-p.z));
 p.xy+=v*fire;gl_Position=projectionMatrix*p;}`,
 fragmentShader:`varying vec3 tint;varying vec2 v;void main(){float d=length(v);gl_FragColor=vec4(tint,1.04*pow(max(0.,1.-d*2.),3.));}`});
 const o=new T.Mesh(g,m);o.renderOrder=2;W.s.add(o)
}
