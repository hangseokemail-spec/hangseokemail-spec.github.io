// 디자인팀이 만든 재질(허브 PR 587, d28fe1dacc 고양이재질.js 에서 뒷면 아래 검은 구멍만 메움). glb.js의 mat 자리에 넣는다
// 고양이 몸 자료를 읽고, 앞뒤 그림과 옆 털결, 얼굴 조각을 한 번에 그리는 재질을 입힘(고양이 한 마리 = 그리기 한 번)
import * as T from 'three';import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
export const EYE={open:0,smile:1,shut:2,frown:3,half:4},MOUTH={smile:0,big:1,yawn:2,sulk:3};
// 감정마다 얼굴: 눈, 입, 눈썹(보임, 기울기, 높이), 볼 붉힘, 눈길
export const FACE={calm:{e:'open',m:'smile'},joy:{e:'smile',m:'big',c:.5},hello:{e:'open',m:'big',c:.6},think:{e:'open',m:'sulk',b:[1,-.34,-.004],l:[.006,-.007]},sleepy:{e:'shut',m:'smile',c:.25},drowsy:{e:'half',m:'smile'},yawn:{e:'shut',m:'yawn'},hurt:{e:'frown',m:'sulk'}};
const VS=`attribute vec3 _fb;varying float vS;attribute vec2 uv1;varying vec2 vB;varying float vF;varying vec3 vN;varying vec3 vO;varying vec3 vP;uniform float up;
`,FS=`uniform sampler2D bk,fur,part;uniform vec3 fa;uniform vec4 fb;uniform float sh;uniform vec2 look;varying vec2 vB;varying float vF;varying float vS;varying vec3 vN;varying vec3 vO;varying vec3 vP;
vec4 cell(vec2 p,vec2 c,vec2 sz,float rot,vec4 r){p-=c;float s=sin(rot),k=cos(rot);p=vec2(k*p.x+s*p.y,-s*p.x+k*p.y)/sz+.5;if(p.x<0.||p.y<0.||p.x>1.||p.y>1.)return vec4(0);return texture2D(part,vec2(r.x+p.x*r.z,r.y+p.y*r.w)/vec2(1024.,256.));}
`;
// glb.js의 mat 자리에 그대로 넣음: glbBody(url, {mat: skin}). 돌려준 재질의 face('sleepy')나 face({e,m,b,l,c})로 얼굴을 바꿈
export function skin(m){const M=m.material,U={bk:{value:M.emissiveMap},fur:{value:M.normalMap},part:{value:M.aoMap},fa:{value:new T.Vector3(1,1,0)},fb:{value:new T.Vector4()},look:{value:new T.Vector2()},up:{value:0},sh:{value:.3}};
  M.map.anisotropy=8;M.emissiveMap.anisotropy=8;M.normalMap.wrapS=M.normalMap.wrapT=T.RepeatWrapping;
  for(const t of[M.normalMap,M.aoMap]){t.colorSpace=t===M.aoMap?T.SRGBColorSpace:T.NoColorSpace;t.needsUpdate=true}
  const mat=new T.MeshBasicMaterial({map:M.map});mat.onBeforeCompile=s=>{Object.assign(s.uniforms,U);
    s.vertexShader=VS+s.vertexShader.replace('#include <uv_vertex>','#include <uv_vertex>\nvB=uv1;vF=_fb.x;vS=_fb.z;vO=normal;vP=position;').replace('#include <begin_vertex>','#include <begin_vertex>\ntransformed.x+=_fb.y*up;').replace('#include <project_vertex>','#include <project_vertex>\nmat4 bm=bindMatrixInverse*(skinWeight.x*boneMatX+skinWeight.y*boneMatY+skinWeight.z*boneMatZ+skinWeight.w*boneMatW)*bindMatrix;vN=normalize(mat3(modelMatrix)*mat3(bm)*normal);');
    s.fragmentShader=FS+s.fragmentShader.replace('#include <map_fragment>',`
      vec3 n=normalize(vN),o=normalize(vO),li=normalize(vec3(-.35,.8,.55));vec3 col;
      if(vF>1.5){float q=max(dot(n,li),0.);col=vec3(.235,.075,.04)*(.55+.75*q)+vec3(.5,.36,.28)*pow(max(dot(n,normalize(vec3(-.3,.75,.8))),0.),26.)*.55;}
      else{vec2 u=vMapUv;vec4 a=texture2D(map,u);
        // 얼굴 조각: 볼 붉힘, 눈썹, 눈, 입
        if(vF>.45&&u.y<.45){for(int i=0;i<2;i++){float f=float(i),sg=f*2.-1.;vec2 e=vec2(i==0?.39125:.580625,.2825);
            vec2 d=(u-vec2(i==0?.345:.62375,.3475))/vec2(.034,.022);a.rgb=mix(a.rgb,vec3(.93,.13,.11),fb.w*.42*smoothstep(1.,.1,length(d)));
            vec4 w=cell(u,vec2(e.x,.2425+fb.z),vec2(.075,.0375),-sg*fb.y,vec4(704.+f*120.,96.,120.,60.));a.rgb=mix(a.rgb,w.rgb,w.a*fb.x);
            w=cell(u,e+look*step(fa.x,.5),vec2(.075),0.,vec4((fa.x*2.+f)*96.,0.,96.,96.));a.rgb=mix(a.rgb,w.rgb,w.a);}
          vec4 w=cell(u,vec2(.484375,.375),vec2(.1375,.125),0.,vec4(fa.y*176.,96.,176.,160.));a.rgb=mix(a.rgb,w.rgb,w.a);}
        // 앞뒤 어느 그림에도 바로 보이지 않는 옆면은 털색에 털결만 얹음
        float dt=(texture2D(fur,vec2(vP.z,-vP.y)*3.2+vP.x*.3).r-.502);vec3 fc=vec3(.905,.262,.142)*(.86+.24*clamp(o.y*.6+.5,0.,1.))*(1.+dt*1.5);
        vec3 bc=texture2D(bk,vB).rgb;bc=mix(fc,bc,smoothstep(.25,.5,bc.r));   // 뒷그림 바깥(검은 곳)은 털색으로 메움
        vec3 fb2=mix(bc,u.y>.55?mix(fc,a.rgb,smoothstep(.12,.3,a.r)):a.rgb,smoothstep(.15,.85,vF));
        col=mix(fb2,fc,vS);
        // sh: 집 안처럼 작게 그릴 때 빛을 낮추고, 위 왼쪽에서 비스듬히 드는 그늘과 털 결을 살림
        float lm=dot(col,vec3(.3,.6,.1));col*=mix(1.,clamp(pow(max(lm,.01)/.5,.7),.5,1.15),sh);
        col*=1.+.34*(dot(n,li)-dot(o,li));col*=mix(1.,.5+.46*smoothstep(-.3,.95,dot(n,normalize(vec3(-.5,.85,.35)))),sh);}
      if(vF<.9&&!(col.r>=.5-.32*sh))col=vec3(.72,.2,.11)*(1.-.35*sh);   // 뒤와 아래에 남는 검은 점은 그늘진 털색으로
      diffuseColor.rgb*=col;`)};
  mat.U=U;mat.face=k=>{const f=typeof k=='string'?FACE[k]:k,b=f.b||[0,0,0],l=f.l||[0,0];U.fa.value.set(EYE[f.e],MOUTH[f.m],0);U.fb.value.set(b[0],b[1],b[2],f.c||0);U.look.value.set(l[0],l[1])};mat.face('calm');return mat}
export async function load(url){const g=await new GLTFLoader().loadAsync(url);let m;g.scene.traverse(o=>{if(o.isSkinnedMesh)m=o});
  const mat=skin(m);m.material=mat;m.frustumCulled=false;const B={},P0={};g.scene.traverse(o=>{if(o.isBone){B[o.name]=o;P0[o.name]=o.position.clone()}});
  return {root:g.scene,B,P0,m,U:mat.U,face:mat.face}}
