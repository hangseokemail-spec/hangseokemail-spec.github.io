/* 닷과 버드의 재질. 몸재질.js(skin2.js)와 쓰는 법이 같다: glbBody(url, { mat: dotSkin }) 또는 { mat: birdSkin }, 돌려준 재질의 face('sleepy')나 face({ e, m, b, l, c })로 기분을 바꾼다.
   얼굴 이름도 같다(calm joy hello think sleepy drowsy yawn hurt). 눈: open smile shut frown half, 입: smile big yawn sulk
   닷은 눈의 크기와 빛으로, 버드는 눈과 작은 입으로 나타낸다. 버드는 기쁠 때의 날갯짓(wingL/R 뼈)과 앉을 때 발 감추기도 여기서 한다 */
import * as T from 'three';
const { sin, min, max, exp, abs } = Math, cl = (x, a = 0, b = 1) => min(b, max(a, x));
export const FACE = { calm: { e: 'open', m: 'smile' }, joy: { e: 'smile', m: 'big', c: .5 }, hello: { e: 'open', m: 'big', c: .6 }, think: { e: 'open', m: 'sulk', b: [1, -.09, 0], l: [.0055, -.0075] }, sleepy: { e: 'shut', m: 'smile', c: .1 }, drowsy: { e: 'half', m: 'smile' }, yawn: { e: 'shut', m: 'yawn' }, hurt: { e: 'frown', m: 'sulk' } };
function base(head, color, light, U) {
  const m = new T.MeshStandardMaterial({ color: '#fff', roughness: .42 });
  m.onBeforeCompile = s => { Object.assign(s.uniforms, U); s.vertexShader = 'attribute float _part;varying float vK;varying vec3 vD;\n' + s.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvD=position;vK=_part;'); s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vK;varying vec3 vD;\n#define L3(r,g,b) pow(vec3(r,g,b),vec3(2.2))\n' + head).replace('#include <color_fragment>', color + '\ndiffuseColor.rgb *= diffuse;').replace('#include <opaque_fragment>', light + '\n#include <opaque_fragment>'); };
  m.customProgramCacheKey = () => head.slice(0, 40) + color.length;   // 두 재질의 셰이더가 서로 섞이지 않게
  return m;
}
/* 값은 부를 때마다 조금씩 따라가서 눈 모양이 툭 바뀌지 않는다. 처음 한 번은 바로 맞춘다 */
function driver(mat, U, aim, extra) { let on = 0, n = 0; mat.face = k => { const f = typeof k === 'string' ? FACE[k] : k, t = aim(f, ++n); for (const q in t) { const u = U[q]; if (u.value.isVector2) { const x = q === 'look' && t.snap ? 1 : on ? .25 : 1; u.value.x += (t[q][0] - u.value.x) * x; u.value.y += (t[q][1] - u.value.y) * x; } else u.value += (t[q] - u.value) * (on ? .22 : 1); } extra?.(f, n, on); on = 1; }; mat.face('calm'); on = 0; return mat; }
const has = (f, k) => f.e === k ? 1 : 0, sadOf = f => f.e === 'frown' || f.m === 'sulk' && f.b?.[1] < -.2 ? 1 : 0, lookOf = f => [cl((f.l?.[0] || 0) / .008, -1, 1), cl(-(f.l?.[1] || 0) / .008, -1, 1)];

/* ---- 닷 ---- */
const DH = `uniform vec2 look;uniform float sz,open,happy,shut,glow;
float arcD(vec2 p,vec2 c,float r,float w,float s){p-=c;float a=abs(length(p)-r)-w;p.x=abs(p.x);vec2 e=vec2(r*.92,r*.39*s);a=max(a,(e.y-p.y)*s);return min(a,length(p-e)-w);}
vec3 lens(vec2 q){float r=length(q);vec3 c=mix(vec3(.05,.14,.165),vec3(.012,.035,.045),smoothstep(.1,1.,r)),cy=vec3(.13,.88,.95),wh=vec3(.66,1.,1.);vec2 p=q-look*vec2(.27,.25);float o=clamp(open,0.,1.),d=length(p)-.45*sz;
float cut=smoothstep(.04,-.04,p.y-mix(-.45,1.05,o)*.47*sz),op=(1.-happy)*(1.-shut),i=(1.-smoothstep(-.03,.03,d))*cut*op;
float h=arcD(p,vec2(0.,-.26),.44,.115,1.),z=arcD(p,vec2(0.,.26),.42,.05,-1.),hh=(1.-smoothstep(-.025,.025,h))*happy,zz=(1.-smoothstep(-.02,.02,z))*shut*.85;
c+=cy*glow*(exp(-max(d,0.)*6.)*op*(.15+.85*o)*.42+exp(-max(h,0.)*7.)*happy*.38+exp(-max(z,0.)*9.)*shut*.16);
c=mix(c,mix(cy,wh,smoothstep(0.,-.36,d)*.8*i+.3*hh)*(.22+.78*glow),max(i,max(hh,zz)));
c+=smoothstep(.10,0.,abs(length(q-vec2(0.,-.12))-.82)-.035)*smoothstep(.25,.75,q.y)*.16*vec3(.75,.9,1.);c+=.5*smoothstep(.10,.03,length((q-vec2(-.42,.54))*vec2(1.,1.5)));return pow(clamp(c,0.,1.),vec3(2.2));}`;
const DC = `if(vK<.5){vec3 d=normalize(vD-vec3(0.,.355,0.));float s=.866,l=abs(d.y);l=min(l,abs(s*d.x+.5*d.y));l=min(l,abs(s*d.x-.5*d.y));l=min(l,abs(d.z));float aa=fwidth(l),ln=1.-smoothstep(.015-aa*.5,.015+aa,l),hi=(1.-smoothstep(.014,.034,l))*(1.-ln);
float pa=step(0.,d.z)*step(0.,d.y)*step(0.,s*d.x-.5*d.y)+step(d.z,0.)*step(d.y,0.)*step(s*d.x-.5*d.y,0.),bo=9.;for(int i=0;i<6;i++){float a=float(i)*1.0472+.5236;vec3 c=vec3(cos(a)*.62,sin(a)*.62,.785);bo=min(bo,min(length(d-c),length(d+c)));}
vec3 c=mix(L3(.76,.805,.86),L3(.655,.705,.765),pa);c=mix(c,L3(.52,.56,.61),1.-smoothstep(.028,.038,bo));c=mix(c,L3(.42,.46,.51),ln);diffuseColor.rgb=c+hi*.07;}
else diffuseColor.rgb=vK<1.5?L3(.47,.51,.56):L3(.63,.67,.71);`;
export function dotSkin(mesh) {
  const U = { look: { value: new T.Vector2() }, sz: { value: 1 }, open: { value: 1 }, happy: { value: 0 }, shut: { value: 0 }, glow: { value: 1 } };
  const mat = base(DH, DC, 'if(vK>2.5)outgoingLight=lens((vD.xy-vec2(0.,.355))/.182)*diffuse;', U);
  return driver(mat, U, (f, n) => { const bad = sadOf(f), L = lookOf(f), half = has(f, 'half'), shut = has(f, 'shut'); if (f.e === 'frown') { L[0] = sin(n * .3) * .8; L[1] = 0; }   // 막힘: 눈이 작아지고 좌우로 흔들림
    return { look: L, sz: bad ? .58 : f.m === 'big' && f.e === 'open' ? 1.12 : 1, open: half ? .34 : 1, happy: has(f, 'smile'), shut, glow: half ? .5 : shut ? cl(.38 + (f.c || 0) * 1.3) : 1 }; });
}

/* ---- 버드 ---- */
const BH = `uniform vec2 look;uniform float open,happy,shut,sq,big,yawn,cheek,hide;
float arcB(vec2 p,float h,float w){p.y-=h*(1.-p.x*p.x/(.037*.037));float a=abs(p.y)-w;return max(a,abs(p.x)-.036);}
float seg(vec2 p,vec2 a,vec2 b){vec2 q=p-a,d=b-a;return length(q-d*clamp(dot(q,d)/dot(d,d),0.,1.));}
vec3 hue(vec3 p,float w){vec3 mint=L3(.36,.91,.78),aqua=L3(.58,.93,.97),pale=L3(.88,.90,1.),vio=L3(.55,.50,.99),deep=L3(.40,.24,.96),blue=L3(.34,.70,1.),c;
if(w<.5){p.y-=.045;c=mix(pale,aqua,smoothstep(-.10,.20,p.z));c=mix(c,mint,smoothstep(.36,.60,p.y)*smoothstep(-.24,.08,p.z)*.9);c=mix(c,L3(.90,.985,1.),smoothstep(.10,.26,p.z)*(1.-smoothstep(.16,.40,p.y))*.8);c=mix(c,vio,smoothstep(-.12,-.42,p.z)*.85);}
else{p.y-=.445;p.z-=.05;float g=length((p.yz-vec2(-.09,-.08))/vec2(.16,.18));c=mix(pale,aqua,smoothstep(-.10,.09,p.z));c=mix(mix(deep,blue,smoothstep(-.18,0.,p.z)),c,smoothstep(.2,1.2,g));c=mix(c,vio,smoothstep(-.20,-.42,p.z)*.8);}return c;}
vec3 bface(vec3 c,vec3 p){vec2 q=p.xy;vec2 e=vec2(abs(q.x)-.088,q.y-.485),k=e-look*vec2(sign(q.x)*.012,.012);float aa=fwidth(q.y)*.9+.0006;
c=mix(c,L3(1.,.56,.72),cheek*.65*smoothstep(1.,.1,length((vec2(abs(q.x)-.150,q.y-.405))/vec2(.036,.023))));
float o=clamp(open,.05,1.3),A=(1.-happy)*(1.-shut)*(1.-sq),d=(length(k/vec2(.030,.055*o))-1.)*.030;c=mix(c,L3(.05,.055,.085),(1.-smoothstep(-aa,aa,d))*step(.5,A));
c=mix(c,vec3(1.),step(.5,A)*smoothstep(.25,.5,o)*(1.-smoothstep(.0085-aa,.0085+aa,length((vec2(k.x*sign(q.x),k.y)-vec2(-.008,.026*o))*vec2(1.,.75)))));
float ink=max(step(.5,happy)*(1.-smoothstep(-aa,aa,arcB(e+vec2(0.,.012),.036,.0085))),step(.5,shut)*(1.-smoothstep(-aa,aa,arcB(e,-.024,.008))));
vec2 v=vec2(-e.x,e.y);float t=min(seg(v,vec2(-.030,.026),vec2(.022,0.)),seg(v,vec2(-.030,-.026),vec2(.022,0.)))-.009;ink=max(ink,step(.5,sq)*(1.-smoothstep(-aa,aa,t)));c=mix(c,L3(.08,.085,.15),ink);
float mo=max(big,yawn);if(mo>.1){vec2 m=(q-vec2(0.,.398))/vec2(.030-.007*yawn,.026*big+.036*yawn);float z=(length(m)-1.)*.026;c=mix(c,mix(L3(.36,.15,.42),L3(1.,.56,.66),smoothstep(-.15,-.35,m.y)),1.-smoothstep(-aa,aa,z));}return c;}`;
const BC = `if(vK>1.5&&hide>.5)discard;diffuseColor.rgb=vK>1.5?L3(.42,.38,.92):hue(vD,vK);if(vK<.5&&vD.z>.02)diffuseColor.rgb=bface(diffuseColor.rgb,vD);`;
const BL = `if(vK<1.5){outgoingLight=mix(outgoingLight,diffuseColor.rgb,.5);outgoingLight+=vec3(.55,.75,1.)*pow(1.-clamp(dot(normalize(vViewPosition),normal),0.,1.),2.6)*.16;}`;
export function birdSkin(mesh) {
  const U = { look: { value: new T.Vector2() } }; for (const k of ['open', 'happy', 'shut', 'sq', 'big', 'yawn', 'cheek', 'hide']) U[k] = { value: 0 };
  const mat = base(BH, BC, BL, U), B = Object.fromEntries((mesh.skeleton?.bones || []).map(b => [b.name, b])), y0 = B.hip?.position.y; let fl = 0, sit = 0;
  return driver(mat, U, f => ({ look: lookOf(f), open: has(f, 'half') ? .4 : f.m === 'big' && f.e === 'open' ? 1.1 : 1, happy: has(f, 'smile'), shut: has(f, 'shut'), sq: has(f, 'frown'), big: f.m === 'big' ? 1 : 0, yawn: f.m === 'yawn' ? 1 : 0, cheek: cl((f.c || 0) * 1.5) }), (f, n, on) => {
    if (!B.wingL) return; const k = on ? .16 : 1; fl += ((f.e === 'smile' && f.m === 'big' ? 1 : 0) - fl) * k; sit += (cl((y0 - B.hip.position.y - .045) / .04) - sit) * k;   // 기쁨(joy)일 때만 파닥임, 몸이 낮아지면 발을 감춤
    for (const [L, s] of [['L', -1], ['R', 1]]) B['wing' + L].rotation.set(0, -s * 1.05 * fl, s * fl * (.15 + .55 * sin(n * .4)), 'ZXY'); U.hide.value = sit;
  });
}
