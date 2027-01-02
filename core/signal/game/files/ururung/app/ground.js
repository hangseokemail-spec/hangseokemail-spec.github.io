// 땅의 겉면: 흙길에 낙엽이 쌓이고, 그림이 되풀이되는 티가 나지 않게 둘을 돌려 섞는다. 노멀 그림이 햇빛 결을 만든다
import * as THREE from 'three';
export const NOISE='float zh(vec2 p){p=fract(p*vec2(.1031,.1130));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x*43.7);}float zn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(zh(i),zh(i+vec2(1,0)),f.x),mix(zh(i+vec2(0,1)),zh(i+vec2(1,1)),f.x),f.y);}float zf(vec2 p){return zn(p)*.6+zn(p*2.3+7.)*.27+zn(p*5.1+3.)*.13;}';
const ld=new THREE.TextureLoader,has={};
export const tile=(n,srgb=true)=>has[n]||=ld.load('assets/t_'+n+'.webp',t=>{if(srgb)t.colorSpace=THREE.SRGBColorSpace;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.anisotropy=8;t.needsUpdate=true});
// calm 은 싸우는 바닥의 결과 채도를 낮춰 캐릭터와 예고가 먼저 보이게 한다. a 바탕 그림, b 가장자리와 얼룩에 쌓이는 그림, m 그림 하나가 덮는 미터, amt 쌓이는 정도
export function earth({a,b,m=4.6,amt=0,bump=1,fade=false,uvm=0,calm=0,...o}){
 const mt=new THREE.MeshLambertMaterial({map:tile(a),normalMap:tile(a+'_n',false),normalScale:new THREE.Vector2(bump,bump),vertexColors:true,...o});
 mt.onBeforeCompile=s=>{if(b){s.uniforms.mB={value:tile(b)};s.uniforms.nB={value:tile(b+'_n',false)}}
  s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec2 gw;').replace('#include <begin_vertex>','#include <begin_vertex>\n'+(uvm?`gw=uv*${uvm.toFixed(1)};`:'gw=position.xz;'));
  s.fragmentShader=s.fragmentShader.replace('#include <common>',`#include <common>\nvarying vec2 gw;${b?'uniform sampler2D mB,nB;':''}${NOISE}
vec2 gu,gv;float gk,gm;const mat2 GR=mat2(.8,.6,-.6,.8);`)
  .replace('#include <map_fragment>',`gu=gw/${m.toFixed(2)};gv=GR*gu*.83+.37;gk=smoothstep(.42,.58,zf(gw*.31+11.));gm=0.;
vec4 gt=mix(texture2D(map,gu),texture2D(map,gv),gk);
${b?`{vec4 q=texture2D(mB,gu*1.07+.21);float e=(1.-vColor.r)/.16;gm=smoothstep(.0,.16,e*e*.5+zf(gw*.55)*.95-${(1.02-amt).toFixed(3)}+dot(q.rgb,vec3(.3)));gt=mix(gt,q,gm);}`:''}
${calm?`{vec3 q=mix(texture2D(map,gu,3.5).rgb,texture2D(map,gv,3.5).rgb,gk);gt.rgb=mix(gt.rgb,q,${calm.toFixed(2)}*(1.-gm*.5));gt.rgb=mix(vec3(dot(gt.rgb,vec3(.3,.59,.11))),gt.rgb,${(1-calm*.55).toFixed(2)});}`:''}
diffuseColor*=gt;diffuseColor.rgb*=.80+.40*zf(gw*.17+3.);`)
  .replace('#include <color_fragment>',fade?`#include <color_fragment>\n{float h=dot(gt.rgb,vec3(.33));diffuseColor.a=smoothstep(.34,.66,vColor.a+(h-.35)*.5+(zf(gw*1.9)-.5)*.75*(1.-abs(vColor.a*2.-1.)));}`:'#include <color_fragment>')
  .replace('#include <normal_fragment_maps>',THREE.ShaderChunk.normal_fragment_maps.replace('texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0',`${b?'mix(':''}mix(texture2D(normalMap,gu).xyz,texture2D(normalMap,gv).xyz,gk)${b?',texture2D(nB,gu*1.07+.21).xyz,gm)':''}*2.-1.`))};
 mt.customProgramCacheKey=()=>'earth'+[a,b,m,amt,fade,uvm,calm].join();return mt}
export const freeTiles=()=>{for(const k in has)has[k].dispose()};
