// 달빛 갯벌. 모래에 스민 바닷물과 잘게 부서지는 달빛
import * as T from 'three';
import {X,G,V} from './state.js';
import {cx,hw,peek} from './level.js';
import {tile,NOISE} from './ground.js';
import {wind,foot} from './nature.js';
import {behindHero} from './fx.js';
const {sin,cos,PI}=Math,TAU=PI*2,H=n=>{const f=sin(17.91*n+2.09)*32768.7;return f-Math.floor(f)};
const store=new Map;
let landing;
export function land(u){
 if(!landing){
  const map=new T.TextureLoader().load('assets/t_4land.webp');
  map.colorSpace=T.SRGBColorSpace;
  landing={map,shade:'#175677',dark:.46,color:'#edfcff',op:.94}
 }
 return landing
}
function model(name,make){
 if(!store.has(name))store.set(name,make());
 return store.get(name).clone()
}
export function free(W){
 W.dropShade?.dispose();
 W.mobShade?.dispose();
 if(landing){
  const key='land'+landing.map.uuid;
  const pool=X.fx.pool[key]||[];
  for(let i=X.fx.live.length-1;i>=0;i--){
   const m=X.fx.live[i].m;
   if(m?.userData?.k!==key)continue;
   X.fx.live.splice(i,1);m.removeFromParent();pool.push(m)
  }
  for(const m of pool){m.geometry.dispose();m.material.dispose()}
  delete X.fx.pool[key];
  landing.map.dispose();landing=null
 }
 for(const m of store.values()){m.geometry.dispose();m.material.dispose()}
 store.clear()
}
const wet=()=>({t:wind,wash:{value:tile('4wash',false)}});
const ripples=`
uniform float t;
uniform sampler2D wash;
vec3 current(vec2 p){
 vec3 a=texture2D(wash,p*.16+vec2(t*.013,t*.026)).rgb;
 vec3 b=texture2D(wash,p*vec2(-.23,.21)+vec2(.06*a.g,-t*.033)).rgb;
 return vec3(a.r*.65+b.r*.35,a.g*.54+b.g*.46,a.b*.47+b.b*.53);
}
float shine(float x){return smoothstep(.584,.69,x);}
`;
const waterVert=`varying vec2 w;void main(){w=position.xz;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
export function pool(){
 return new T.Mesh(new T.CircleGeometry(5.2,64).rotateX(-PI/2),new T.ShaderMaterial({
  transparent:true,depthWrite:false,uniforms:{...wet(),t:{value:0}},vertexShader:waterVert,
  fragmentShader:ripples+`varying vec2 w;
  void main(){
   vec3 n=current(w);
   float r=length(w)+(n.g-.5)*.84+(n.b-.5)*.25;
   float ring=sin(r*7.-t*3.+n.r*3.);
   float edge=smoothstep(4.42,4.76,r)*(1.-smoothstep(4.76,4.9,r));
   float k=shine(n.r+ring*.041);
   vec3 c=mix(vec3(.012,.057,.125),vec3(.23,.42,.57),smoothstep(1.,5.,r));
   c+=vec3(.57,.74,.78)*(k*.63+edge*(.12+n.b*.55)+.15*smoothstep(.84,1.,ring));
   gl_FragColor=vec4(c,(1.-smoothstep(4.73,5.2,r))*(.72+.18*k));
   #include <colorspace_fragment>
  }`}))
}
// 꼬리가 길게 풀리는 흰 물마루
export function crest(){
 return model('wave',()=>{
  const g=new T.PlaneGeometry(1,1,24,84),p=g.attributes.position;
  for(let i=0;i<p.count;i++){
   const x=p.getX(i)*3.15-.525,z=p.getY(i);
   p.setXYZ(i,x,.028,z)
  }
  g.boundingSphere=new T.Sphere(V(),2.6);
  const m=new T.ShaderMaterial({uniforms:{...wet(),foot},transparent:true,depthWrite:false,side:T.DoubleSide,...behindHero,
   vertexShader:`uniform float t;varying vec2 w,worldP;
   void main(){
    vec3 p=position;float z=p.z*9.;
    float f=sin(z*2.6+t*2.)+.46*sin(z*6.6-t*4.)+.23*sin(z*13.+t*3.);
    float a=p.x-.15;
    w=vec2(p.x,p.z);
    p.x+=f*.11+.14*exp(-a*a*9.);
    p.y+=(.45+.069*f)*exp(-a*a*(a<0.?2.3:9.))*(1.-smoothstep(.37,.5,abs(p.z)));
    worldP=(modelMatrix*vec4(p,1.)).xz;
    gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);
   }`,
   fragmentShader:ripples+`varying vec2 w,worldP;uniform vec4 foot;void main(){
    vec3 n=current(vec2(w.y*13.,w.x*1.24+t*.73));
    float a=w.x+(n.g-.5)*.67+(n.b-.5)*.46;
    float froth=1.-smoothstep(.09,.35,abs(a-.21)+(n.b-.5)*.63);
    float froth2=smoothstep(.52,.69,n.b+.14*sin(a*12.+n.r*5.))*smoothstep(-1.8,.2,a);
    float k=max(froth,froth2);
    vec3 c=mix(vec3(.022,.17,.37),vec3(.13,.57,.77),smoothstep(-1.6,.15,a)+.35*(n.r-.5));
    c=mix(c,vec3(.82,.95,1.),k)+.19*shine(n.r);
    float o=(.12+.65*smoothstep(-2.,.2,a)+.55*k)*(1.-smoothstep(.55,.99,a))*(1.-smoothstep(.41,.5,abs(w.y)))*smoothstep(-2.1,-1.,w.x);
    float feet=mix(.16,1.,smoothstep(.64,1.38,distance(worldP,foot.xy)));
    gl_FragColor=vec4(c,min(.89,o)*feet);
    #include <colorspace_fragment>
   }`});
  m.forceSinglePass=true;
  const mesh=new T.Mesh(g,m);mesh.renderOrder=-.35;return mesh
 })
}
// 약수터는 쓴 뒤에도 맑은 샘 자리가 남는다
function well(m){
 m.userData.ripple=true;m.renderOrder=-1.5;
 m.material.onBeforeCompile=s=>{
  s.uniforms.t=wind;
  s.vertexShader='varying vec2 springP;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nspringP=position.xz;');
  s.fragmentShader='varying vec2 springP; uniform float t;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
   float r=length(springP)+.032*sin(springP.x*12.+t)*cos(springP.y*13.+t);
   float rings=smoothstep(.74,.98,cos(r*11.-t*3.));
   diffuseColor.a*=(1.-smoothstep(1.24,1.49,r))*(.12+.63*rings+.57*exp(-r*r*3.))*(1.-smoothstep(18.,25.,1./gl_FragCoord.w));
   #include <opaque_fragment>`)
 };
}
const flats=`
 uniform sampler2D ledge;
 uniform vec4 foot;
 varying vec2 frame;
 float bankShade(vec2 p){
  float edge=abs(frame.x/frame.y);
  return smoothstep(.32,1.15,edge)*smoothstep(.82,2.15,distance(p,foot.xy));
 }
 float sandAt(vec2 p){return smoothstep(6.,13.,-p.y)*(1.-smoothstep(29.,38.,-p.y));}
 float ebb(vec2 p){return smoothstep(37.,44.,-p.y)*(1.-smoothstep(62.,69.,-p.y));}
 float caveAt(vec2 p){return smoothstep(89.,95.,-p.y)*(1.-smoothstep(112.,120.,-p.y));}
 vec4 slab(vec2 p){return texture2D(ledge,p/11.+vec2(.22,.57));}
 float flood(vec2 p){return smoothstep(119.,127.,-p.y)*(1.-smoothstep(144.,151.,-p.y));}
`;
function shore(W){
 const ledge={value:tile('4ledge')},silt={value:tile('4silt')};
 // 모래톱에서 뻘로, 뻘에서 얕은 여울로
 for(const c of W.chunks)for(const o of c.g.children){
  if(o.material.transparent)o.renderOrder=-3;
  else o.material.depthWrite=false
 }
 for(const side of ['a','b']){
  const m=W.mt[side].floor,f=m.onBeforeCompile;
  m.onBeforeCompile=s=>{
   f(s);
   Object.assign(s.uniforms,{ledge,silt,foot,...wet()});
   s.vertexShader='varying vec2 frame;\n'+s.vertexShader.replace('#include <project_vertex>','#include <project_vertex>\nframe=gl_Position.xw;');
   s.fragmentShader='uniform sampler2D silt;\n'+flats+ripples+s.fragmentShader.replace('gt=mix(gt,q,gm);',`
   float edge=1.-smoothstep(.84,.934,vColor.r);
   float mud=smoothstep(36.,48.,-gw.y)*(1.-smoothstep(62.,71.,-gw.y));
   float joinT=${side=='a'?'smoothstep(84.,92.,-gw.y)':'1.-smoothstep(92.,98.,-gw.y)'};
   gm=max(joinT,smoothstep(.55,.87,zf(gw*.53)+edge*.37+mud*.23));
   gt=mix(gt,q,gm);
   float runnel=smoothstep(.53,.77,zf(gw*vec2(.46,.75)+vec2(gw.y*.33,0.)));
   gt.rgb+=vec3(.061,.045,.026)*mud*(1.-edge);
   gt.rgb=mix(gt.rgb,gt.rgb*vec3(.78,.87,.94)+vec3(.005,.029,.054),mud*runnel*.54);
   float bar=flood(gw);
   float cove=smoothstep(.18,.69,zf(gw*.27+2.)+.61*(1.-smoothstep(.89,.982,vColor.r)));
   float sandbar=smoothstep(-.62,.53,sin(gw.x*1.9+gw.y*1.47+2.4*zf(gw*.56)));
   gt.rgb=mix(gt.rgb,gt.rgb*vec3(1.34,1.08,.78)+vec3(.139,.089,.028),bar*sandbar);
   gt.rgb*=1.-.28*edge*cove;
   `).replace('diffuseColor*=gt;',`
    float sand=sandAt(gw),clay=ebb(gw),creek=0.;
    float dry=sand*smoothstep(.36,.64,zn(gw*1.17+8.));
    float channel=(1.-gt.a)*(1.-smoothstep(83.,93.,-gw.y))*(1.-clay)*(1.-dry);
    gt.rgb+=dry*vec3(.03,.018,.006);
    if(clay>0.){
     vec4 bed=texture2D(silt,(gw+vec2(1.8,50.))/vec2(12.,13.)+.5);
     creek=smoothstep(.06,.99,bed.a);
     // 발밑은 원래의 밝기로
     vec3 lum=vec3(.213,.715,.072);
     float feet=1.-smoothstep(.81,2.25,distance(gw,foot.xy));
     bed.rgb*=mix(1.,dot(gt.rgb,lum)/max(.06,dot(bed.rgb,lum)),feet);
     gt.rgb=mix(gt.rgb,bed.rgb,clay);
    }
    gt.a=1.;
    gt.rgb=mix(gt.rgb,slab(gw).rgb,caveAt(gw));
    gt.rgb*=1.-.29*smoothstep(154.,161.,-gw.y);
    gt.rgb*=mix(vec3(1.07,1.04,1.),vec3(.21,.36,.65),bankShade(gw));
    gt.rgb*=1.+(.212+.016*sand-.027*clay+.11*caveAt(gw))*(1.-smoothstep(.76,2.15,distance(gw,foot.xy)));
    diffuseColor*=gt;
   `).replace('#include <opaque_fragment>',`
    float gleam=smoothstep(.56,.682,texture2D(wash,gw*.16+vec2(t*.013,t*.026)).r+.09*normal.x);
    outgoingLight+=vec3(.58,.82,1.)*channel*(.043+gleam*.31)*(1.-.69*smoothstep(66.,78.,-gw.y));
    if(clay>0.){
     vec3 flow=current(gw+vec2(-1.,2.));
     float glint=shine(flow.r+.27*(flow.g-.5));
     outgoingLight+=vec3(.56,.81,1.)*creek*clay*(.009+.49*glint);
    }
    #include <opaque_fragment>
   `)
  }
 }
 const p=[],e=[],ix=[],K=[-28,-14,-7,-3,-1.35,-1,-.8,-.5,0,.5,.8,1,1.35,3,7,14,28];
 for(let u=-16;u<=212;u++){
  const w=u<179?hw(-u):.02;
  K.forEach((k,j)=>{
   const a=p.length/3;
   p.push(cx(-u)+(Math.abs(k)>2?Math.sign(k)*(w*1.35+Math.abs(k)-2):k*w),.035,-u);
   e.push(Math.abs(k));
   if(u<212&&j<K.length-1)ix.push(a,a+1,a+K.length,a+1,a+K.length+1,a+K.length)
  })
 }
 const g=new T.BufferGeometry;
 g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('e',new T.Float32BufferAttribute(e,1));g.setIndex(ix);
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{...wet(),ledge,foot,l:{value:0},f:{value:W.top.fog.color},d:{value:1},moon:{value:new T.Vector2}},
 vertexShader:`attribute float e;varying float v,z;varying vec2 w,frame;void main(){v=e;w=position.xz;vec4 q=modelViewMatrix*vec4(position,1.);z=-q.z;gl_Position=projectionMatrix*q;frame=gl_Position.xw;}`,
 fragmentShader:ripples+flats+`
 uniform float l,d;uniform vec3 f;uniform vec2 moon;varying float v,z;varying vec2 w;
 void main(){
  vec3 n=current(w);
  float surge=sin(w.y*1.3+t*1.6)*.05+sin(w.y*3.1-t*2.3+w.x)*.03;
  float pd=sin(w.x*.8+sin(w.y*.31)*2.)*sin(w.y*.47+1.)+sin(w.y*1.1+w.x*1.7)*.12-.62;
  float cave=caveAt(w),lagoon=flood(w),room=smoothstep(154.,161.,-w.y);
  float groove=slab(w).a;
  float a=max(v+surge-1.16+l*1.25,mix(min(.4,pd*.5)-.52*ebb(w),groove-.48,cave)*step(v,1.));
  a=mix(a,max(.21,a),lagoon);
  a+=.15*(n.g-.5)+.047*(n.b-.5);
  float bank=bankShade(w),water=lagoon+room;
  float farBank=smoothstep(3.7,10.,-w.y-mix(135.,160.,room));
  float bar=smoothstep(-.68,.62,sin(w.x*1.43+w.y*1.18+3.12*n.g));
  float deep=smoothstep(.63,1.27,v+.44*(n.g-.5));
  float sandTongue=sin(w.x*1.79+w.y*.86+1.38*sin(w.y*1.81)+5.*n.g);
  float rimDepth=max(.41*bank+.27*smoothstep(.19,.55,v),.69*smoothstep(7.,11.6,length(w+vec2(0.,167.)))*room);
  float depth=smoothstep(.16,1.03,rimDepth+.51*farBank+.25*(1.-bar)+.36*(n.g-.5)+.146*sandTongue);
  deep=max(deep,depth*water);
  float shoal=smoothstep(86.,103.,-w.y);
  float film=smoothstep(-.072,.034,a);
  float foam=(1.-smoothstep(.0,.038,abs(a)))*smoothstep(.43,.64,n.b)*mix(.52,.94,l);
  vec2 q=w-moon;
  q.x+=(n.r-.5)*1.53+sin(w.y*4.+t)*.084;
  q.y+=.77*(n.g-.5);
  float disk=1.-smoothstep(1.04,1.36,length(q*vec2(1.,.62)));
  float path=exp(-q.x*q.x*1.46)*exp(-.009*q.y*q.y);
  float ripple=sin(w.y*15.7+1.65*sin(w.x*1.77+w.y+t*.64)+n.g*7.+t*2.);
  float crest=smoothstep(.952,.998,ripple)*smoothstep(.48,.61,n.r);
  float glint=smoothstep(.627,.691,n.r+.053*path);
  float silver=path*(.122+glint*1.71+crest*1.16)+disk*(.073+n.r*.2);
  silver*=1.-sandAt(w)*smoothstep(.38,.62,n.g);
  vec3 c=mix(vec3(.043,.193,.34),vec3(.003,.024,.113),deep);
  c+=vec3(.062,.18,.33)*(n.g-.49)+vec3(.07,.13,.22)*(n.r-.48);
  c=mix(c,vec3(.005,.068,.144)+vec3(.014,.106,.138)*n.r,cave*groove);
  float rim=(1.-smoothstep(.012,.078,abs(a+.045)))*step(.001,v);
  c=mix(c,vec3(.039,.075,.11),.57*rim*(1.-foam)*(1.-l));
  float o=max(deep,.38*film+.059*shoal+.16*l+foam*.61+.12*rim+.23*cave*groove);
  vec3 shallow=vec3(.009,.327,.404)+vec3(.064,.276,.31)*(n.g-.48)+vec3(.076,.17,.19)*(n.r-.5);
  vec3 bay=mix(shallow,vec3(.002,.024,.098),sqrt(deep));
  c=mix(c,bay,water);
  o=mix(o,mix(.56-.25*bar+.095*l,.99,deep),water);
  c*=mix(vec3(1.),vec3(.32,.56,.92),room);
  float steps=1.-smoothstep(.6,1.95,distance(w,foot.xy));
  c+=vec3(.034,.142,.117)*steps*room;
  float caustic=sin(w.y*5.1+w.x*1.5+4.6*n.g+t*.84)+.61*sin(w.x*6.2-w.y*2.13+t*.76+3.6*n.r);
  c+=vec3(.082,.19,.20)*water*(1.-deep)*smoothstep(1.29,1.59,caustic);
  float spark=(crest*.67+glint*.33)*max(water,max(deep,film*(.42+cave*groove)));
  float lip=1.-smoothstep(.018,.126,abs(groove-.56));
  spark+=cave*(groove*(.83*glint+.56*crest)+lip*smoothstep(.47,.62,n.r)*.56);
  c+=vec3(.58,.84,1.)*(spark+foam*(1.-water));
  // 옆파도가 치는 길은 물마루와 달빛이 겹치지 않게 한다
  float crossing=smoothstep(65.,74.,-w.y)*(1.-smoothstep(85.,90.,-w.y));
  silver*=1.-.64*room-.77*crossing-.62*ebb(w);
  c*=1.-.23*crossing;
  c=mix(c,vec3(1.,.978,.841),min(1.,silver));
  o=max(o,max(.86*silver,.81*spark));
  gl_FragColor=vec4(mix(max(vec3(.001),c)*d,f,smoothstep(26.,49.,z)),min(1.,o));
  #include <colorspace_fragment>
 }`});
 const sea=W.sea=new T.Mesh(g,m);sea.renderOrder=-2;W.s.add(sea)
}
// 물안개 너머의 섬과 등대. 먼 수평선만 남겨 가까운 물건 뒤로 보낸다
function sky(W){
 const m=new T.ShaderMaterial({transparent:true,depthWrite:false,uniforms:{...wet(),dark:{value:1},rise:{value:0},inlet:{value:new T.Vector3},crown:{value:new T.Vector2}},
 vertexShader:`uniform float rise;varying vec2 w;void main(){
  vec2 p=vec2(position.x,position.y*.48+.52);
  w=p/vec2(projectionMatrix[0][0],projectionMatrix[1][1]);
  gl_Position=projectionMatrix*vec4(w*60.,-60.,1.);
  w.y-=rise;
 }`,
 fragmentShader:ripples+NOISE+`
 uniform float dark;uniform vec3 inlet;uniform vec2 crown;
 varying vec2 w;
 float cut(float x){return 1.-smoothstep(-.0006,.0006,x);}
 void main(){
  vec2 r=w-mix(vec2(.06+inlet.x-.089*inlet.y,.322-.018*inlet.y),crown,inlet.z);
  float skyY=w.y+min(0.,w.y-.329)*.57;
  float inletFog=inlet.y,night=inlet.z;
  float coast=w.x-inlet.x*.7;
  float stars=zn(w*265.);
  float pin=smoothstep(.954,.998,stars)*(.7+.3*sin(t*1.4+w.x*310.));
  float rad=length(r);
  float haze=zf(w*vec2(16.,83.)+t*.02);
  vec3 k=mix(vec3(.019,.085,.255),vec3(.001,.004,.024),smoothstep(.229,.421,w.y));
  k+=vec3(.86,.91,1.)*pin;
  k+=vec3(.51,.67,.95)*exp(-rad*29.)+vec3(.025,.051,.114)*smoothstep(.53,.78,haze);
  k=mix(k,vec3(1.,.96,.8)*(.86+.29*zf(r*99.)),cut(rad-.046)*(1.-night));
  k=mix(k,vec3(.27,.41,.64),smoothstep(.62,.77,haze)*.18);
  vec2 q=vec2(coast,skyY)-vec2(-.116,.283);
  float x=abs(q.x),y=q.y;
  float beam=exp(-abs(y-.043-.064*q.x*cos(t*.9))*173.)*exp(-x*17.)*(.59+.41*sin(t*1.57));
  k+=vec3(.95,.79,.38)*beam;
  if(y<.049&&y>-.06&&x<.007-y*.042){
   k=vec3(.61,.54,.44)*(.43+.32*smoothstep(-.003,.007,q.x));
   if(y>.032||y<.02&&y>.007)k*=vec3(.6,.22,.22);
  }
  if(abs(y-.034)<.0023&&x<.009||abs(y-.05)<.006&&x<.009-max(0.,y-.05)*1.4)k=vec3(.023,.05,.088);
  float gl=length(q-vec2(0.,.043));
  k+=vec3(1.,.78,.34)*(cut(gl-.0048)+.81*exp(-gl*91.));
  float ridge=zf(vec2(coast*38.,3.))+.33*zn(vec2(coast*155.,19.));
  float h=.216+ridge*.047+.016*sin(coast*31.);
  k=mix(k,vec3(.028,.073,.175),cut(skyY-h));
  h=.201+.071*exp(-q.x*q.x*280.)+.029*zf(vec2(coast*54.,9.));
  float crag=zf(vec2(coast*103.+w.y*43.,w.y*51.));
  vec3 island=vec3(.003,.012,.043)+vec3(.015,.039,.076)*(ridge+crag*.65)*smoothstep(.201,h,w.y);
  k=mix(k,island,cut(skyY-h));
  float trees=zf(vec2(coast*57.,17.));
  float cliff=.192+.043*trees+.23*smoothstep(.027,.19,abs(coast+.013));
  k=mix(k,vec3(.004,.014,.047)+vec3(.014,.024,.042)*(trees+crag),cut(skyY-cliff)*inletFog);
  float huts=zn(vec2(coast*186.,33.));
  k+=vec3(.96,.58,.19)*smoothstep(.72,.91,huts)*exp(-340.*abs(skyY-.241-huts*.004))*cut(skyY-h);
  k*=1.-inletFog*.34;
  vec3 n=current(w*65.);
  float l=exp(-pow(abs(r.x+(n.r-.5)*.085)*24.,2.));
  vec3 sea=vec3(.006,.024,.081)+n.r*vec3(.017,.052,.094)+vec3(.79,.86,.92)*l*(.16+shine(n.r));
  k=mix(k,sea,cut(skyY-.237));
  k=mix(k,k*vec3(.33,.44,.57),night);
  k=mix(k,vec3(.004,.018,.067),night*(1.-smoothstep(.178,.327,w.y))*.87);
  float halo=night*exp(-abs(rad-.091)*26.);
  float face=night*cut(rad-.091);
  k+=vec3(.15,.39,.79)*halo;
  if(face>0.){
   float mare=smoothstep(.31,.78,zf(r*39.+4.)+.29*zf(r*113.));
   vec3 glow=mix(vec3(1.56,1.69,1.79),vec3(.78,1.17,1.49),.68*mare);
   k=mix(k,glow+vec3(.34,.36,.29)*smoothstep(.081,.091,rad),face);
  }
  gl_FragColor=vec4(k*dark,max(smoothstep(.127,.25,skyY),max(face,halo)));
  #include <colorspace_fragment>
 }`});
 const view=W.horizon=new T.Mesh(new T.PlaneGeometry(2,2),m);
 view.frustumCulled=false;view.renderOrder=-1;W.s.add(view)
}
export function coast(W){
 X.fx.leafy=false;
 land(0);
 W.mo.geometry.setDrawRange(0,45);
 shore(W);sky(W);banks(W);
}
const marker=V();
export function tideTick(W,lv){
 const u=W.sea.material.uniforms,p=W.sky.position;
 if(W.spring&&!W.spring.userData.ripple){
  well(W.spring);
  for(const q of W.rings||[])q.renderOrder=-1.2
 }
 for(const [m,start] of W.banks)m.visible=start+p.z<(X.boss?33:23);
 // 발밑 그림자도 물빛으로. 다른 판과 함께 쓰는 재질은 그대로 둔다
 for(const m of X.foes)if(m.bl){
  if(!W.dropShade){
   W.dropShade=m.bl.material.clone();W.dropShade.color.set(0x164a70);W.dropShade.opacity=.28;
   W.mobShade=W.dropShade.clone();W.mobShade.color.set(0x102f50);W.mobShade.opacity=.64
  }
  m.bl.material=m.y>.35&&!m.fly?W.dropShade:W.mobShade
 }
 // 수평선 밖의 항아리는 안개에 숨는다
 for(const j of X.jars){
  if(!j.g.userData.underWarn){
   j.g.userData.underWarn=true;
   j.g.traverse(o=>{
    if(o.isMesh){o.material.transparent=true;o.material.depthWrite=false;o.renderOrder=-.48}
   })
  }
  const q=marker.copy(j.p).applyMatrix4(X.cam.matrixWorldInverse);
  j.g.visible=q.y<-.203*q.z
 }
 const dx=.052*sin(p.z*.059+1.1),cave=T.MathUtils.smoothstep(-p.z,86,94)*(1-T.MathUtils.smoothstep(-p.z,113,124));
 W.horizon.material.uniforms.inlet.value.set(dx,cave,X.boss?1:0);
 W.horizon.visible=G.mode!='title'&&G.mode!='demo';
 W.horizon.material.uniforms.rise.value=X.boss?-.003:.019*(G.lw||0);
 if(X.boss){
  W.top.fog.near+=6;W.top.fog.far+=9;
  const q=marker.copy(X.boss.pos);
  q.y=4.54;q.z+=X.boss.body.position.z;
  q.applyMatrix4(X.cam.matrixWorldInverse);
  W.horizon.material.uniforms.crown.value.set(q.x/Math.max(1,-q.z),T.MathUtils.clamp(q.y/Math.max(1,-q.z),.13,.236))
 }
 W.horizon.material.uniforms.dark.value=(1-.71*G.dk)*(X.boss?.61:1);
 u.l.value=lv;u.d.value=1-.62*G.dk;u.moon.value.set(p.x+1.35+dx*16-1.42*cave,p.z-7.5)
}

// 한 구간의 갯바위와 배, 밧줄을 한 벌로 묶는다
const cream=0xffebc8,oak=0xa96541,tar=0x54362c,rope=0xe7bd80,pearl=0xfff4e1;
class Bank{
 constructor(){this.p=[];this.anchors=[];this.shadows=[];this.c=[];this.i=[];this.uv=[];this.color=new T.Color}
 pt(x,y,z,c,k=1,a=x*.39+z*.22,b=z*.43+y*.53,wood=false){
  this.p.push(x,y,z);this.anchors.push(this.anchor??z);this.shadows.push(0);
  const q=this.color.set(c);
  this.c.push(q.r*k,q.g*k,q.b*k);
  this.uv.push((wood?0:.5)+.018+.464*(.5-.5*cos(a*PI)),b);
  return this.p.length/3-1
 }
 shade(x,z,r,d,amount=.47){
  const mid=this.pt(x,.041,z,0x172032);
  this.shadows[mid]=amount;
  for(let j=0;j<2;j++)for(let i=0;i<12;i++){
   const a=i*TAU/12,q=j?1:.52;
   const k=this.pt(x+cos(a)*r*q,.041,z+sin(a)*d*q,0x172032);
   this.shadows[k]=j?.001:amount*.83;
   const n=mid+1+j*12+(i+1)%12;
   if(j)this.quad(k-12,n-12,n,k);else this.i.push(mid,n,k)
  }
 }
 quad(a,b,c,d){this.i.push(a,b,d,b,c,d)}
 // 돌에 닿아 갈라지는 물결
 swash(x,z,r){
  for(let j=0;j<3;j++)for(let i=0;i<=32;i++){
   const a=i*TAU/32,f=r*(1.25+j*.066+.07*sin(5*a+z)+.045*cos(9*a));
   const k=this.pt(x+f*cos(a),.048,z+f*.88*sin(a),pearl);
   this.shadows[k]=j==1?-.56:-.001;
   if(i&&j)this.quad(k-34,k-33,k,k-1)
  }
 }
 finish(sort=false){
  // 깊이를 쓰지 않는 장식은 먼 면부터 포갠다
  if(sort){
   const faces=[];
   for(let j=0;j<this.i.length;j+=3){
    let d=0;
    for(let k=j;k<j+3;k++){
     const a=this.i[k]*3;
     d+=this.p[a+2]+this.p[a+1]*.75
    }
    faces.push([d,j])
   }
   const order=[];
   for(const [,j] of faces.sort((a,b)=>a[0]-b[0]))order.push(this.i[j],this.i[j+1],this.i[j+2]);
   this.i=order
  }
  const g=new T.BufferGeometry;
  for(const [n,a,s] of [['position',this.p,3],['color',this.c,3],['uv',this.uv,2]])g.setAttribute(n,new T.Float32BufferAttribute(a,s));
  g.setAttribute('contact',new T.Float32BufferAttribute(this.shadows,1));
  g.setAttribute('anchor',new T.Float32BufferAttribute(this.anchors,1));g.setIndex(this.i);g.computeVertexNormals();return g
 }
 // 층마다 굵기와 빛깔이 다른 단면
 lump(x,y,z,r,h,rows,n=9,noise=.1,depth=.85){
  const seed=x*33+z*47+y;
  rows.forEach(([t,w,c],j)=>{
   const start=this.p.length/3;
   for(let i=0;i<n;i++){
    const a=i*TAU/n,f=sin(3*a+seed)+.57*sin(5*a+2*seed),s=w*r*(1+noise*(f+.39*sin(i+j*3)));
    const k=this.pt(x+s*cos(a)+noise*h*t*.55,y+h*(t+w*noise*(.46*sin(2*a+seed)+.29*f)),z+s*sin(a)*depth,c,1+noise*f);
    if(j){const b=start+(i+1)%n;this.quad(k-n,k,b,b-n)}
   }
  })
 }
 // 나뭇결을 따라 펼친 판재. 모서리를 한 번 깎는다
 beam(p,q,r,col,d=r,n=7){
  const f=V(...q).sub(V(...p)),l=f.length();f.normalize();
  const u=V(0,1,0);if(Math.abs(f.y)>.94)u.set(0,0,1);
  u.cross(f).normalize();const v=f.clone().cross(u);
  const box=d!=r;if(box)n=8;
  const start=this.p.length/3;
  for(let j=0;j<2;j++){
   const o=j?q:p;
   for(let i=0;i<n;i++){
    const a=(i+.5)*TAU/n,b=box?Math.max(-1,Math.min(1,cos(a)*1.83)):cos(a),c=box?Math.max(-1,Math.min(1,sin(a)*1.83)):sin(a);
    const t=V(...o).addScaledVector(u,r*b).addScaledVector(v,d*c);
    const k=this.pt(t.x,t.y,t.z,col,(.91+.19*c)*(j?1.1:.82),j*Math.min(.98,l*.29),i/n*(r+d)*1.5,true);
    const next=start+j*n+(i+1)%n;
    if(j)this.quad(k-n,next-n,next,k);
    if(i>0&&i<n-1)this.i.push(start+n*j,j?k:next,j?next:k)
   }
  }
 }
 line(path,r,c,n=4){
  for(let i=1;i<path.length;i++)this.beam(path[i-1],path[i],r,c,r,n)
 }
}
function solid(bank=false,near=false,low=false){
 const m=new T.MeshLambertMaterial({map:tile('4grain'),vertexColors:true,side:T.DoubleSide});
 m.customProgramCacheKey=()=>'coast'+bank+near+low;
 m.onBeforeCompile=s=>{
  if(bank||near){
   s.vertexShader='attribute float contact;varying float under;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nunder=contact;');
   s.fragmentShader='varying float under;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
    if(under>0.){outgoingLight=vec3(.009,.015,.032);diffuseColor.a*=under;}
    #include <opaque_fragment>`)
  }
  if(near){
   s.fragmentShader='varying vec2 coastY;\n'+s.fragmentShader.replace('#include <color_fragment>','#include <color_fragment>\nif(coastY.x<.022)discard;diffuseColor.a*=1.-smoothstep(.185,.237,coastY.y);');
   s.vertexShader='varying vec2 coastY;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>

    mat4 ob=modelMatrix;
    #ifdef USE_INSTANCING
     ob=ob*instanceMatrix;
    #endif
    vec4 base=viewMatrix*ob*vec4(0.,0.,0.,1.);
    coastY=vec2(position.y,base.y/max(.01,-base.z));
    if(coastY.y>.237)transformed=vec3(0.);
   `)
  }
  if(bank){
   s.uniforms.flow=wind;s.uniforms.foot=foot;
   s.vertexShader='uniform float flow;uniform vec4 foot;attribute float anchor;varying vec2 bankP;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
    if(uv.x<0.)transformed.y+=6.*smoothstep(102.,111.,-foot.y);
    if(uv.x>3.5)transformed+=vec3(.097*sin(flow*1.6+position.z*2.),.018*sin(flow*2.+position.x*4.),.071*cos(flow+position.x));
    vec4 base=viewMatrix*vec4(position.x,0.,anchor,1.);
    bankP=vec2(base.y/-base.z,position.y);
    transformed.y-=smoothstep(.217,.267,bankP.x)*max(.0,position.y+.85);
    // 굴을 지난 뒤 가까운 굴 벽이 파도 예고를 덮지 않게 한다
    if(uv.x>=0.&&anchor< -97.&&anchor> -112.){
     float sink=7.*smoothstep(.55,2.88,anchor-foot.y);
     transformed.y-=sink;bankP.y-=sink;
    }
   `);
   s.fragmentShader='varying vec2 bankP;\n'+s.fragmentShader.replace('#include <color_fragment>',`#include <color_fragment>
    if(bankP.y<.031||bankP.x>.245||vViewPosition.z>40.)discard;
    diffuseColor.a*=1.-smoothstep(.217,.245,bankP.x);
   `)
   if(low){
    s.vertexShader=s.vertexShader.replace('bankP=vec2(base.y/-base.z,position.y);',`
     transformed.y-=1.45*(1.-smoothstep(.53,1.47,distance(position.xz,foot.xy)));
     bankP=vec2(base.y/-base.z,transformed.y);`);
    s.fragmentShader='uniform float flow;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
     if(under<0.){
      outgoingLight=vec3(.68,.86,1.);
      diffuseColor.a*=-under*smoothstep(-.59,.61,sin(vMapUv.y*17.+flow*2.3)+cos(vMapUv.x*14.-flow));
     }
     #include <opaque_fragment>`)
   }
  }
  s.fragmentShader=s.fragmentShader.replace('#include <opaque_fragment>',`
  if(vMapUv.x>1.5)outgoingLight+=vec3(.48,.51,.36)*pow(max(0.,dot(normal,normalize(vec3(-.24,.27,1.)))),12.);
  outgoingLight*=mix(vec3(.42,.58,.87),vec3(1.),smoothstep(.038,.29,outgoingLight.g));
  outgoingLight+=vec3(.057,.102,.19)*pow(1.-abs(dot(normal,normalize(vViewPosition))),4.);
  #include <opaque_fragment>`)};
 return m
}
// 가리비의 부챗살과 안쪽 자개
function shell(B,x,y,z,r,a,tilt=0,col=cream,n=16){
 for(let j=0;j<4;j++)for(let i=0;i<=n;i++){
  const t=i/n*2-1,b=t*1.22,w=[.07,.51,.92,1][j],u=r*(w*cos(b)-.42),v=r*w*sin(b),k=(i%2?.73:1.1)*(1-.32*t*t);
  const h=r*([0,.42,.19,.065][j]*k+.055);
  const s=u*cos(tilt)-h*sin(tilt);
  const p=B.pt(x+v*cos(a)+s*sin(a),y+u*sin(tilt)+h*cos(tilt),z-v*sin(a)+s*cos(a),j==3?pearl:j?col:0xb67153,k+.13);
  if(i&&j)B.quad(p-n-2,p-n-1,p,p-1)
 }
}
function star(B,x,y,z,r,a){
 const m=B.pt(x,y+r*.27,z,0xffcf94);
 for(let i=0;i<10;i++){
  const t=a+i*PI/5,d=r*(i%2?.38:1),u=cos(t)*d,v=sin(t)*d;
  const k=B.pt(x+u,y+.018,z+v,0xd65746,i%2?.63:1);
  B.i.push(m,m+1+(i+1)%10,k)
 }
 for(let i=0;i<5;i++){
  const t=a+i*TAU/5;B.beam([x,y+r*.28,z],[x+r*.79*cos(t),y+r*.075,z+r*.79*sin(t)],r*.031,0xffb16f,r*.031,3)
 }
}
// 주름진 다시마가 바위를 타고 늘어진다
function kelp(B,x,y,z,s,a,drop=0,count=7){
 for(let i=0;i<count;i++){
  const b=a+(i-count*.5)*(drop==2?.29:.44),q=H(i+x*8),len=s*(.59+.55*q),n=drop?16:9;
  for(let j=0;j<=n;j++){
   const t=j/n,w=(drop?.042:.058)*len*(.13+sin(PI*t)**.53),f=len*(drop==1?.34*sin(t*1.87):t*.83),g=.064*len*(sin(t*10+i)-sin(i));
   const h=y+len*(drop==2?.018*sin(t*9+i):drop?.11*sin(PI*t)-t**1.54*.94:t*(.48+H(i+z)*.66)-.49*t*t+.11*sin(t*PI));
   for(const side of [-1,1]){
    const curl=sin(t*18+i),v=g+w*side*(1+.33*sin(j*2.61+i+side));
    const k=B.pt(x+f*sin(b)+v*cos(b),h+w*.67*side*curl,z+f*cos(b)-v*sin(b)+side*w*curl,[0x535923,0x877437,0x3e592d,0x687134][i%4],.54+t*.49+(side>0?.31:0)+.17*curl);
    B.uv[k*2]+=drop==2?4:2;
    if(j&&side>0)B.quad(k-3,k-2,k,k-1)
   }
  }
 }
}
const basalt=[[-.32,.66,0x192639],[.08,1,0x273240],[.34,.94,0x3a475a],[.69,.79,0x53657a],[.78,.78,0x748089],[.94,.57,0x8192a2],[1,.08,0xa6aeb1],[.97,0,0x9ca9b2]];
function reef(B,x,y,z,r,h,sd,rich=true){
 if(y<0&&rich)B.shade(x,z,r*1.48,r*1.24,.66);
 B.lump(x,y,z,r,h,basalt,10,.18);
 if(!rich)return;
 const a=-sd*1.16;
 B.lump(x-sd*.57*r,y,z+r*.39,r*.61,h*.48,basalt,8,.18);
 B.lump(x+sd*.61*r,y,z-r*.43,r*.74,h*.69,basalt,8,.24);
 for(let i=0;i<10;i++){
  const t=a+.66+H(i+z)*1.31,l=.56+.26*H(i+x),f=(.055+.087*H(24*i+x))*r;
  const X=x+r*l*sin(t),Z=z+r*l*cos(t)*.86,Y=y+h*(.87-(l-.56)*.74);
  B.lump(X,Y-f*1.45,Z,f,f,[[-1,1,0x534c48],[1.55,.92,0xdbc7a5],[1.84,.65,pearl],[1.78,.34,0x504747],[1.4,0,0x282835]],6,.14);
 }
 for(let j=0;j<4;j++)shell(B,x-sd*r*(.72+j*.084),y+h*.455,z+r*(.26+.13*sin(j*4)),r*.24,a+j*.37,.5,0xdbb592,10);
 kelp(B,x-r*sd*.55,y+h*.91,z+r*.23,Math.min(r*1.5,h),a,1,9)
}
export function heap(side){
 const b=new Bank;
 b.shade(.04,-.035,.74,.63,.39);
 b.lump(0,0,0,.48,.195,[[-.51,1,0x978674],[.36,.85,0xd4bd97],[.86,.51,0xd1ac83],[1,0,cream]],11,.15);
 for(let i=0;i<5;i++)shell(b,.29*sin(i*2.4),.145,.31*cos(i*2.4),.17+.095*H(i),i*2.4,-.13,i%2?0xf7b793:cream,10);
 kelp(b,0,.206,0,.51,1,0,7);
 shell(b,0,.31,0,.27,.2,.12,side=='b'?0xf5bf9f:pearl,12);
 if(side=='b')star(b,-.19,.293,.13,.16,.75);
 for(let i=0;i<12;i++)b.lump(.45*cos(i*2.4),.102,.38*sin(i*2.4),.042+H(i)*.047,.094,[[0,1,0xa5c7cd],[.71,.8,pearl],[1,0,0xffffff]],5);
 // 발에 흩어지는 범위는 그대로 두고 예고보다 낮게 깐다
 const mat=solid(false,true);mat.transparent=true;mat.forceSinglePass=true;mat.depthWrite=false;
 const geo=b.finish(),p=geo.attributes.position;
 for(let i=0;i<p.count;i++)p.setY(i,.029+.012*p.getY(i));
 return {geo,mat,colors:['#98b66c','#fff4dc','#e7b694','#dcf4ff']}
}
export function boulder(){
 return model('stone',()=>{
  const b=new Bank;reef(b,0,-.5,0,.62,1.06,1);
  const g=b.finish();g.center();g.computeBoundingBox();const k=1.4/(g.boundingBox.max.y-g.boundingBox.min.y);
  return new T.Mesh(g.scale(k,k,k),solid())
 })
}
export function conch(){
 return model('conch',()=>{
  const b=new Bank;
  for(let j=0;j<=114;j++)for(let i=0;i<=16;i++){
   const q=j/114,t=q*TAU*4,a=i*TAU/16,w=(1-q)**1.32,r=(.54+.033*sin(t*15))*w,d=.49*w+r*cos(a);
   const k=b.pt(-.78+2.33*q+r*sin(a),d*cos(t),d*sin(t),i%4==1?0xd68768:i%4==0?0xefb48e:cream,.95+.12*sin(t*15));
   if(j&&i)b.quad(k-18,k-17,k,k-1)
  }
  return new T.Mesh(b.finish(),solid())
 })
}

// 뱃전은 양끝이 들리고, 바닥으로 갈수록 좁아진다
function skiff(B,x,y,z,a,s,broken=false){
 const p=(u,v,w)=>[x+s*(u*cos(a)+w*sin(a)),y+s*(v+w*.27),z+s*(w*cos(a)-u*sin(a))];
 for(const t of [-1,0,1]){const [X,,Z]=p(t,0,0);B.shade(X,Z,s*1.41,s*1.31,.63)}
 const hull=(t,h,sd)=>p(t*(1.93+.24*h),h+.46*t*t,sd*(.47+.41*h)*(1-.96*Math.pow(Math.abs(t),2.3)));
 for(const sd of [-1,1]){
  for(let j=0;j<=4;j++){
   const h=.13+j*.214;
   for(let i=0;i<10;i++){
    if(broken&&i>5+j%3)continue;
    const t=i*.2-1;
    B.beam(hull(t,h,sd),hull(t+.2,h,sd),.064,j==4?0xe5b372:[tar,oak,0xb67b4c,0x88463a][j],j==4?.059:.102)
   }
  }
  for(let i=-3;i<4;i++){
   const t=i*.22;
   B.beam(hull(t,.04,sd),hull(t,broken&&i>0?1.21+H(i):.92,sd),.079,tar,.062)
  }
 }
 for(let i=-2;i<=2;i++)B.beam(p(-1.14,.14,i*.132),p(1.14,.14,i*.132),.079,oak,.044);
 for(const t of [-.56,0,.52]){
  B.beam(hull(t,.77,-1),hull(t,.77,1),.152,0xca8c56,.062)
 }
 B.beam(p(-1.56,1.18,-.37),p(1.31,1.08,.86),.052,rope);
 B.beam(p(1.22,1.08,.81),p(2.1,1.06,1.19),.155,0xcd8b4f,.042);
 for(let i=0;i<3;i++){
  const path=[];
  for(let j=0;j<=14;j++)path.push(p(-1.16+.29*cos(j*TAU/14),1.03+i*.062,.27+.26*sin(j*TAU/14)));
  B.line(path,.038,rope)
 }
 if(broken){
  B.beam(p(-.5,.1,0),p(-1.38,3.46,0),.125,oak);
  B.beam(p(-2.25,2.38,.16),p(.24,2.93,.16),.087,rope);
  B.line([p(-1.38,3.42,0),p(-.33,1.99,.24),p(1.53,1.12,.21)],.033,rope)
 }
}
function buoy(B,x,y,z,s,c){
 B.lump(x,y,z,s,s,[[-1.27,.1,tar],[-.85,.67,c],[-.3,1,c],[-.26,1,pearl],[.25,1,pearl],[.3,1,c],[.87,.6,c],[1.1,.24,tar],[1.21,0,rope]],10,0,1)
}
function post(B,x,y,z,r,h){
 B.beam([x,y-.35,z],[x,y+h,z],r,oak,r,10);
 for(const f of [h-.24,h-.15,h-.06,h*.28]){
  B.lump(x,y+f,z,r+.034,.087,[[0,.94,0x987552],[.4,1,rope],[.9,1,cream],[1,.86,tar]],10,.025,1)
 }
}
function net(B,p,n,depth,thick){
 // 그물코를 비스듬히 엮는다
 for(let j=0;j<depth;j++)for(let i=0;i<=n;i++)for(const s of [-1,1]){
  if(i+s<0||i+s>n||(i+j)%2)continue;
  B.beam(p(i/n,j/depth),p((i+s)/n,(j+1)/depth),thick,0xc4b494,thick,3)
 }
 for(const v of [0,1])B.line(Array.from({length:n+1},(_,i)=>p(i/n,v)),thick*2.45,rope)
}
function fishing(B,x,z,sd,h){
 for(let i=0;i<2;i++)post(B,x+i*.39*sd,-.06,z-3.32*i,.124,h+i*.44);
 const p=(u,v)=>[x+u*sd*.39-.25*sd*sin(PI*u)*sin(v*PI),h-.29+.44*u-.48*sin(PI*u)-v*1.26,z-u*3.32];
 net(B,p,12,5,.013);
 for(let j=1;j<6;j++)buoy(B,...p(j/6,0),.118,j%2?0xd04c43:0xffd579)
}
// 깎인 굴 천장. 물목 쪽으로 턱이 여러 겹 돌출된다
function arch(B,u){
 const x=cx(-u)+.38,z=-u;
 B.anchor=z+2;
 for(const sd of [-1,1]){
  reef(B,x+sd*4.11,-.32,z,1.67,5.49,sd);
  reef(B,x+sd*3.88,-.31,z+2.12,1.24,3.06,sd);
  reef(B,x+sd*3.24,2.36,z,1.18,2.3,sd,false);
  kelp(B,x+sd*2.87,3.59,z+.91,1.46,-sd*.77,1,6)
 }
 const layers=[[-1.3,1.31,0x283747],[-.51,.21,0x243142],[.61,0,0x1d2b40],[1.07,.37,0x44586a],[1.11,.6,0x61737d],[.91,.83,0x3e5061],[1.15,1.5,0x65737b],[.63,2.11,0x849097],[-1.3,1.31,0x44586a]];
 for(let i=0;i<=26;i++){
  const t=i/13-1,base=3.87-1.66*t*t+.17*sin(i*.79)+.23*H(i);
  layers.forEach(([d,h,c],j)=>{
   const k=B.pt(x+4.31*t+.18*H(i+j),base+h+.21*H(i*7+j),z+d+.43*H(i*9+j),c,.81+.33*H(i));
   B.uv[k*2]-=1;
   if(i&&j)B.quad(k-layers.length-1,k-layers.length,k,k-1)
  })
 }
}
// 떠밀려 온 나무의 꺾인 가지와 씻겨 나온 뿌리
function limb(B,path,r,col){
 for(let j=0;j<path.length;j++){
  const p=V(...path[j]),t=j/(path.length-1);
  const f=V(...path[Math.min(j+1,path.length-1)]).sub(V(...path[Math.max(j-1,0)])).normalize();
  const u=V(0,1,0).cross(f).normalize(),v=f.clone().cross(u);
  const start=B.p.length/3;
  for(let i=0;i<9;i++){
   const a=i*TAU/9+.3*t,w=r*(1.23-.72*t)*(.78+.48*H(i));
   const q=p.clone().addScaledVector(u,w*cos(a)).addScaledVector(v,w*sin(a));
   if(t==1)q.addScaledVector(f,r*(H(i+3)-.33));
   const k=B.pt(q.x,q.y,q.z,col,.79+.26*sin(a)+.23*H(i),t,i*.062,true);
   if(j){const m=start+(i+1)%9;B.quad(k-9,m-9,m,k)}
   if((!j||t==1)&&i>1)B.i.push(start,k-1,k)
  }
 }
}
function wrack(B,u,sd,d,r){
 const x=cx(-u)+sd*d,z=-u;
 B.anchor=z;
 if(u>120)B.swash(x,z,r);
 reef(B,x,-.13,z,r,r*.92,sd);
 const flip=H(u*2)>.5?1:-1,reach=.72+.52*H(u);
 const p=(a,b,c)=>[x+sd*a*r,b*r,z+c*r*flip*reach];
 if(u==99.3||u==102||u==136.2||u==132.3||u==142){
  const col=flip>0?0xc4a17d:0x936f54;
  B.shade(x-sd*r*.69,z+r*.57*flip,r*.63,r*1.53,.62);
  limb(B,[p(-.27,.04,2.12),p(-.49,.16,1.47),p(-.81,.21,.93),p(-.91,.18,.53),p(-.91,.11,-.39),p(-.72,.07,-1.09)],r*.185,col);
  limb(B,[p(-.81,.21,.93),p(-1.16,.25,.65),p(-1.34,.33,.18)],r*.095,col);
  limb(B,[p(-.57,.18,1.29),p(-.84,.34,1.6),p(-1.04,.29,1.65)],r*.078,0xc5aa8c);
 }else{
  reef(B,...p(-.57,-.11,.62),r*.57,r*.66,sd);
  star(B,...p(-1.1,.045,1.18),r*.23,u)
 }
 kelp(B,...p(-.66,.16,.81),r*.84,-sd,0,9);
 for(let j=0;j<4;j++){
  const [a,,b]=p(-.81-H(j+z)*.42,0,-.47-H(j+x));
  reef(B,a,-.05,b,r*(.18+H(j+u)*.21),r*(.17+.19*H(j+x)),sd,false)
 }
}
function banks(W){
 W.banks=[];
 const mat=peek(solid(true),.66);mat.transparent=true;mat.forceSinglePass=true;
 // 낮은 장식은 깊이를 쓰지 않아 그 위에 예고가 보인다
 const low=peek(solid(true,false,true),.66);
 low.transparent=true;low.depthWrite=false;low.forceSinglePass=true;
 for(const c of W.chunks){
  const B=new Bank,L=new Bank,here=u=>u>=c.u&&u<c.u+12;
  if(here(106.8))arch(B,106.8);
  for(const args of [[96,1,3.26,.94],[99.3,-1,3.2,.93],[102,1,3.63,1.09],[105.4,-1,3.8,1.19],[129.9,-1,3.06,.93],[132.3,1,3.17,.8],[136.2,-1,3.22,1.02],[138.9,1,3.56,1.22],[142,-1,3.8,1.31]]){
   if(here(args[0]))wrack(L,...args)
  }
  for(const [u,d,a,s] of [[131,-1.74,-1.2,.57],[133.4,2.16,-.9,.71],[136.6,-1.9,1.7,.54],[138,1.71,.42,.84],[141,-2.53,.9,.79]]){
   if(!here(u))continue;
   L.anchor=-u;
   kelp(L,cx(-u)+d,.095,-u,s*1.24,a,2,6)
  }
  W.rows(-11,154,3.32,(i,u,sd,a,b)=>{
   u+=a*2+(sd>0?1.26:0);
   if(!here(u)||Math.abs(u-87)<1.45||u>153)return;
   B.anchor=-u;
   const w=hw(-u),x=cx(-u)+sd*w;
   const high=u>89&&u<126;
   if(b<.79||high)reef(B,x+sd*((u>106&&u<126?2.13:1.03)+a*.57),-.29,-u,.94+a*.81,(high?1.76:.72)+b*(high?3.24:1.74),sd);
   if(a>.29)reef(B,x+sd*(3.62+b*2),-.32,-u-1,1.87+a,1.18+3*b,sd,false);
   if(i%4==(sd>0?2:0))fishing(B,x+sd*.44,-u,sd,1.62+.84*b)
  });
  W.rows(-11,154,1.24,(i,u,sd,a,b)=>{
   u+=b*.86;
   if(!here(u))return;
   B.anchor=-u;
   const w=hw(-u),x=cx(-u)+sd*(w-.16-a*.32);
   if(a<.49)kelp(B,x+sd*.52,.015,-u,.5+a*.83,b*6,0,7);
   if(b>.22)return;
   L.anchor=-u;gathering(L,x+sd*.49,-u,sd,a+.72,i)
  });
  for(const [u,sd,s] of [[16.6,-1,.96],[22.4,1,1.17],[27,-1,.77],[46.3,1,.96],[52.5,-1,1.23],[59.4,1,.89],[98,-1,.7],[103.3,1,.86],[133.1,1,.78],[140.1,-1,.9]]){
   if(!here(u))continue;
   L.anchor=-u;gathering(L,cx(-u)+sd*(hw(-u)-.19),-u,sd,s,u)
  }
  if(L.p.length){
   const m=new T.Mesh(L.finish(true),low);m.receiveShadow=true;m.renderOrder=-.74;c.g.add(m);W.banks.push([m,c.u])
  }
  for(const [u,sd,a,s] of [[6,-1,.87,.91],[29.8,1,.66,1.13],[36,-1,-1.3,.85],[62.9,-1,-.94,1.2],[74,1,1.1,1.02],[91,-1,-.8,1],[116,1,1.21,.94],[123,-1,1.38,1],[145,1,.74,1.26],[150,-1,-1.24,.93]]){
   B.anchor=-u+3.57;if(here(u))skiff(B,cx(-u)+sd*(hw(-u)+1.18),-.22,-u,a,s,u>90)
  }
  // 물목을 감싼 큰 바위와 부서진 뱃전
  for(const [u,sd,r,h] of [[107.9,-1,2.46,4.5],[110.4,-1,1.91,3.71],[108.6,1,1.97,3.21],[102.5,1,2.55,2.3],[97.2,-1,2.72,3.92],[142.7,-1,1.72,1.58],[67,1,1.85,1.75]]){
   if(!here(u))continue;
   B.anchor=-u+3.22;
   reef(B,cx(-u)+sd*(hw(-u)+r*(u>106&&u<126?1.13:.71)),-.21,-u,r,h,sd)
  }
  if(here(60)){
   B.anchor=-56;
   fishing(B,cx(-60)+5.95,-60,1,1.68)
  }
  if(here(110.7)){
   B.anchor=-107;
   reef(B,cx(-110.7)-4.73,-.18,-110.7,1.74,3.2,-1);
   fishing(B,cx(-110.7)-3.59,-110.7,-1,1.73)
  }
  if(here(145.8)){
   B.anchor=-140.9;
   reef(B,-5.39,-.29,-145.38,1.53,.98,-1);
   skiff(B,-5.42,-.49,-145.8,-.58,1.11,true)
  }
  W.round(27,(i,u,x,a,b)=>{
   if(!here(u))return;
   B.anchor=-u;const q=i*TAU/27;
   reef(B,x*1.09,-.19,-u-.96*cos(q),1.36+a*1.09,Math.abs(x)<4?.72+b*.63:1.29+b*3,Math.sign(x)||1);
   if(i%3==1&&Math.abs(x)>3.8)skiff(B,x,-.06,-u,-q+.35,1.1,true)
  });
  if(B.p.length){
   const m=new T.Mesh(B.finish(),mat);m.receiveShadow=true;m.renderOrder=-.8;c.g.add(m);W.banks.push([m,c.u])
  }
 }
}

// 한 번에 밀려와 쌓인 자개와 불가사리
function gathering(B,x,z,sd,s,seed){
 B.shade(x,z,s*.58,s*.72,.49);
 const a=H(seed+3)*TAU;
 if(H(seed)>.29)star(B,x-sd*.24*s,.049,z+.21*s,.23*s,a);
 if(H(seed+7)>.48)kelp(B,x+sd*.31*s,.042,z-.24*s,.53*s,sd*1.15,0,5);
 for(let j=0;j<9;j++){
  const t=j*2.4+a,f=s*(.18+j*.049),r=s*(.233-j*.019);
  shell(B,x+sd*f*sin(t)*.65,.053+.018*(j%2),z+f*cos(t),r,t,.15*H(j+seed),j%3?cream:0xe79b76,10)
 }
}
// 들머리엔 부표와 조개를 꿴 그물, 안쪽엔 뒤집힌 배의 늑골
export function gateMake(u,boss){
 const b=new Bank;
 for(const sd of [-1,1]){
  if(!boss){
   post(b,sd*3.02,0,0,.31,4.87);
   post(b,sd*3.74,0,.34,.23,3.24);
   b.beam([sd*2.77,.28,.24],[sd*4.15,3.81,.31],.13,oak);
   b.beam([sd*3.55,1.21,.12],[sd*1.63,4.4,.07],.115,tar);
   net(b,(t,v)=>[sd*(3.71-t*(1.5-v*.77)),3.36+.98*t-v*(2.44-t*.59),.64+.32*sin(PI*v)],6,8,.022);
   for(let i=0;i<4;i++)buoy(b,sd*(3.44-.3*i),1.36+i*.57,.92,.225,i%2?0xce4739:0xffce5c);
  }else{
   // 부러진 용골과 뱃전
   for(let j=0;j<5;j++){
    const z=1.09-j*.64,x=sd*(3.74-.21*j);
    const p=[[x,0,z],[x*.93,1.7,z],[x*.73,3.38,z],[x*.38,4.31,z],[.02*sd,4.54,z]];
    for(let k=1;k<p.length;k++)b.beam(p[k-1],p[k],.185,j%2?oak:0xb37a52,.147);
    if(j%2==0)b.beam([x*.72,3.27,z],[x*1.06,4.5+.48*H(j+sd),z+.07],.16,tar,.092)
   }
   for(let j=0;j<7;j++){
    const h=.32+j*.44,x=sd*(3.51-h*.28);
    b.beam([x+.21*sd,h,1.48],[x-.45*sd,h+.09,-1.68],.2,j%2?0x784433:oak,.19)
   }
   const cable=[];
   for(let i=0;i<=14;i++){
    const t=i/14;
    cable.push([sd*(.22+t*3.34),4.51-.76*t-1.07*sin(PI*t),1.29])
   }
   b.line(cable,.057,rope);
   for(let j=0;j<4;j++)kelp(b,sd*(2.37+j*.36),3.08+j*.21,1.28,1.84-.28*j,.4,1)
  }
  reef(b,sd*3.56,.01,.33,.92,1.18,sd);
 }
 if(!boss){
  b.beam([-3.91,4.46,0],[3.87,4.46,0],.161,oak);
  const p=(t,v)=>[(t-.5)*6,4.66-.37*sin(PI*t)-v*(.72+.32*sin(PI*t)),.34+v*.35];
  net(b,p,24,4,.018);
  for(let j=1;j<12;j++){
   const [x,y,z]=p(j/12,1),h=y-.18-.16*cos(j*2);
   b.beam([x,y,z],[x,h-.07,z],.027,rope);
   if(j%2==0)buoy(b,x,h-.12,z,.183,j%4?0xd34b42:0xffce63);
   else shell(b,x,h-.165,z,.28,0,-1.07,j==5?0xfabda1:cream)
  }
 }else{
  b.beam([0,4.43,-1.9],[0,4.63,1.51],.19,tar,.15);
  // 뱃머리에 걸린 닻
  b.beam([0,4.71,1.62],[0,3.34,1.71],.097,0x385462);
  b.beam([-.55,4.28,1.68],[.55,4.28,1.68],.079,0xcbaa69);
  for(const s of [-1,1]){
   b.line([[0,3.31,1.69],[s*.43,3.46,1.69],[s*.7,3.84,1.69]],.095,0x385462);
   b.beam([s*.72,3.87,1.69],[s*.41,3.81,1.69],.075,0xcbaa69)
  }
 }
 const mat=peek(solid(false,true));mat.forceSinglePass=true;
 return new T.Mesh(b.finish(),mat)
}
