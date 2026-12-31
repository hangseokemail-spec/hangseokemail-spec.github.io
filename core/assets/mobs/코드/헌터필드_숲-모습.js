// 헌터 필드 「마법 숲」에서 게임 코드가 더하는 모습 둘. three.js 0.180에서 확인.
// 원래 자리: hangseokemail-spec.github.io@b6d19866 city-monster/g3.js (셈은 그대로 옮기고 함수로 묶음)
// import { elderwood, moonRim } from './헌터필드_숲-모습.js';
// 천년 고목: elderwood(gltf.scene, renderer)   그림자손: moonRim(gltf.scene)   장면에 넣고 처음 그리기 전에 한 번만.
import * as T from 'three';
const NOISE=`float h21(vec2 p){p=fract(p*vec2(123.34,345.45));p+=dot(p,p+34.345);return fract(p.x*p.y);}
float vn(vec2 p,float w){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);vec2 a=mod(i,w),b=mod(i+1.,w);return mix(mix(h21(a),h21(vec2(b.x,a.y)),f.x),mix(h21(vec2(a.x,b.y)),h21(b),f.x),f.y);}`;
function bakeTex(R,size,frag){const rt=new T.WebGLRenderTarget(size,size,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,magFilter:T.LinearFilter,wrapS:T.RepeatWrapping,wrapT:T.RepeatWrapping,depthBuffer:false,anisotropy:8});
 const m=new T.ShaderMaterial({vertexShader:'varying vec2 u;void main(){u=uv;gl_Position=vec4(position.xy,0.,1.);}',fragmentShader:'varying vec2 u;'+NOISE+frag,depthTest:false,toneMapped:false}),q=new T.Mesh(new T.PlaneGeometry(2,2),m);q.frustumCulled=false;const s=new T.Scene();s.add(q);
 const o=R.getRenderTarget();R.setRenderTarget(rt);R.render(s,new T.Camera());R.setRenderTarget(o);m.dispose();return rt.texture}
const F_NOISE=`float fb(vec2 p,float w){float r=0.,a=.5;for(int i=0;i<5;i++){r+=a*vn(p,w);p=p*2.+17.;w*=2.;a*=.5;}return r;}
void main(){gl_FragColor=vec4(fb(u*4.,4.),fb(u*8.+3.,8.),fb(u*16.+9.,16.),1.);}`;
let tex;
// 천년 고목: 노란 초록 눈빛은 밝은 곳만 더 세게, 갈색 껍질에는 세로로 갈라진 결
export function elderwood(root,renderer){tex=tex||bakeTex(renderer,512,F_NOISE);root.scale.x*=1.1;root.scale.z*=1.06;
 root.traverse(o=>{if(!o.isMesh)return;const m=o.material=o.material.clone();m.color.setRGB(.8,.8,.82);m.normalScale.setScalar(2.2);m.aoMapIntensity=1.7;m.envMapIntensity=.9;
  m.onBeforeCompile=h=>{h.uniforms.uNB={value:tex};
   h.vertexShader=h.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 vB;').replace('#include <begin_vertex>','#include <begin_vertex>\nvB=position;');
   h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 vB;uniform sampler2D uNB;').replace('#include <emissivemap_fragment>','#include <emissivemap_fragment>\n'+'{float e=max(totalEmissiveRadiance.r,max(totalEmissiveRadiance.g,totalEmissiveRadiance.b));diffuseColor.rgb*=1.-.8*smoothstep(.1,.6,e);totalEmissiveRadiance*=mix(1.05,.7+2.4*smoothstep(.12,.6,e),step(totalEmissiveRadiance.r,totalEmissiveRadiance.g*1.02));}'+'float ml=dot(diffuseColor.rgb,vec3(.3,.59,.11));if(diffuseColor.r>diffuseColor.g*1.15)diffuseColor.rgb*=.6+smoothstep(.02,.2,ml)*.7;if(diffuseColor.r>diffuseColor.g*1.15&&diffuseColor.r<diffuseColor.g*9.){float u1=(vB.x+vB.z*.8)*4.2,b1=abs(texture2D(uNB,vec2(u1,vB.y*1.1)).r-.5),b2=abs(texture2D(uNB,vec2(u1*2.1+.3,vB.y*2.6+.2)).g-.5);diffuseColor.rgb*=mix(.22,1.15,smoothstep(0.,.09,b1))*mix(.6,1.05,smoothstep(0.,.06,b2));}')}})}
// 그림자손: 어두운 숲에서 윤곽이 서게 달빛 테두리(3.4, 2.3, 6.5)를 두르고 색을 1.7배 짙게
export function moonRim(root,rim=[3.4,2.3,6.5],sat=1.7){
 root.traverse(o=>{if(!o.isMesh)return;const m=o.material=o.material.clone();
  m.onBeforeCompile=h=>{h.uniforms.uRim={value:new T.Color(...rim)};h.uniforms.uSat={value:sat};
   h.fragmentShader=h.fragmentShader.replace('#include <common>','#include <common>\nuniform vec3 uRim;uniform float uSat;').replace('#include <opaque_fragment>',`{vec3 lN=normalize(nonPerturbedNormal),lV=normalize(vViewPosition);float lr=1.-clamp(dot(lN,lV),0.,1.),ey=1.-smoothstep(.24,.36,roughnessFactor);
 vec3 o=outgoingLight-totalEmissiveRadiance;float l=dot(o,vec3(.3,.59,.11));o=max(vec3(0.),mix(vec3(l),o,uSat));
 float rr=smoothstep(.45,.95,lr)*smoothstep(-.1,.7,dot(lN,normalize(vec3(.8,.35,-.35))));o+=(diffuseColor.rgb*.9+.1)*uRim*rr*(1.-ey);outgoingLight=o+totalEmissiveRadiance;}
#include <opaque_fragment>`)}})}
