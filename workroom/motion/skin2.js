// 디자인팀이 만든 공용 재질(허브 PR 587, 73131e6bce 몸재질.js 그대로). 고양이만 skin.js를 쓴다
// 그림에서 뽑은 3D 몸 공용 재질: 앞은 그림, 옆과 뒤는 점 색, 얼굴은 갈아 끼우는 조각. 캐릭터 하나 = 그리기 한 번
// 쓰는 법: glbBody(url, {mat: skin}). 돌려준 재질의 face('sleepy')나 face({e,m,b,l,c})로 얼굴을 바꿈. 자리 값은 glb 안에 들어 있음
import * as T from 'three';
export const EYE={open:0,smile:1,shut:2,frown:3,half:4},MOUTH={smile:0,big:1,yawn:2,sulk:3};
export const FACE={calm:{e:'open',m:'smile'},joy:{e:'smile',m:'big',c:.5},hello:{e:'open',m:'big',c:.6},think:{e:'open',m:'sulk',b:[1,-.34,0],l:[.005,-.006]},sleepy:{e:'shut',m:'smile',c:.25},drowsy:{e:'half',m:'smile'},yawn:{e:'shut',m:'yawn'},hurt:{e:'frown',m:'sulk'}};
export function skin(m){const M=m.material,K=M.userData.face,v=(a,...b)=>new T['Vector'+(a.length+b.length)](...a,...b);
  const HB=!!M.aoMap;if(HB){M.aoMap.colorSpace=T.SRGBColorSpace;M.aoMap.needsUpdate=true}
  const U={bk:{value:M.aoMap},part:{value:M.emissiveMap},fa:{value:new T.Vector2()},fb:{value:new T.Vector4()},look:{value:new T.Vector2()},eyeP:{value:v(K.eye)},mouP:{value:v([...K.mouth,...K.ms])},broP:{value:v([K.brow[0],K.brow[1],K.es])},cheP:{value:v(K.cheek)},cheR:{value:v(K.cr)},cheC:{value:v(K.cc)}};
  M.map.anisotropy=8;const mat=new T.MeshBasicMaterial({map:M.map});mat.onBeforeCompile=s=>{Object.assign(s.uniforms,U);
    s.vertexShader='attribute vec4 _col;varying vec4 vC;varying vec3 vN,vO;\n'+s.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\nvC=_col;vO=normal;').replace('#include <project_vertex>','#include <project_vertex>\nmat4 bm=bindMatrixInverse*(skinWeight.x*boneMatX+skinWeight.y*boneMatY+skinWeight.z*boneMatZ+skinWeight.w*boneMatW)*bindMatrix;vN=normalize(mat3(modelMatrix)*mat3(bm)*normal);');
    s.fragmentShader=`uniform sampler2D part,bk;uniform vec2 fa,look,cheR;uniform vec4 fb,eyeP,mouP,cheP;uniform vec3 broP,cheC;varying vec4 vC;varying vec3 vN,vO;
vec4 cell(vec2 p,vec2 c,vec2 sz,float rot,vec4 r){p-=c;float s=sin(rot),k=cos(rot);p=vec2(k*p.x+s*p.y,-s*p.x+k*p.y)/sz+.5;if(p.x<0.||p.y<0.||p.x>1.||p.y>1.)return vec4(0);return texture2D(part,vec2(r.x+p.x*r.z,r.y+p.y*r.w)/vec2(1024.,256.));}
`+s.fragmentShader.replace('#include <map_fragment>',`
      vec3 n=normalize(vN),o=normalize(vO),li=normalize(vec3(-.35,.8,.55));vec2 u=vMapUv;vec4 a=texture2D(map,u);
      float wf=clamp(vC.a*2.-1.,0.,1.),wb=clamp(1.-vC.a*2.,0.,1.);if(wf>.2&&abs(u.y-eyeP.y)<.2){for(int i=0;i<2;i++){float f=float(i),sg=f*2.-1.;vec2 e=i==0?eyeP.xy:eyeP.zw;
          a.rgb=mix(a.rgb,cheC*cheC,fb.w*.4*smoothstep(1.,.1,length((u-(i==0?cheP.xy:cheP.zw))/cheR)));
          vec4 w=cell(u,vec2(e.x,broP.x+fb.z),vec2(broP.y,broP.y*.5),-sg*fb.y,vec4(704.+f*120.,96.,120.,60.));a.rgb=mix(a.rgb,w.rgb,w.a*fb.x);
          w=cell(u,e+look*step(fa.x,.5),vec2(broP.z),0.,vec4((fa.x*2.+f)*96.,0.,96.,96.));a.rgb=mix(a.rgb,w.rgb,w.a);}
        vec4 w=cell(u,mouP.xy,mouP.zw,0.,vec4(fa.y*176.,96.,176.,160.));a.rgb=mix(a.rgb,w.rgb,w.a);}
      vec3 col=mix(vC.rgb,a.rgb,wf);${HB?'vec4 b=texture2D(bk,u);col=mix(col,b.rgb,b.a*wb);':''}vec3 ob=vec3(o.x*smoothstep(-.3,.3,o.z)*2.-o.x,o.y,abs(o.z));col*=clamp(1.+.34*(dot(n,li)-dot(ob,li)),.72,1.1);diffuseColor.rgb*=col;`)};
  mat.face=k=>{const f=typeof k=='string'?FACE[k]:k,b=f.b||[0,0,0],l=f.l||[0,0];U.fa.value.set(EYE[f.e],MOUTH[f.m]);U.fb.value.set(b[0],b[1],b[2],f.c||0);U.look.value.set(...l)};mat.face('calm');return mat}
