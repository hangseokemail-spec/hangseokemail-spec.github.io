// 움직이는 몸: 동작 자료를 '준비, 치기, 남기기' 시간표에 맞춰 늘이고 줄여서 튼다
import * as THREE from 'three';
const E={l:t=>t,o:t=>1-(1-t)**3,i:t=>t*t*t,io:t=>t*t*(3-2*t)};
export class Actor{
 constructor(model,clips,height){this.g=new THREE.Group();this.body=new THREE.Group();this.g.add(this.body);this.pos=this.g.position;this.yaw=0;this.tyaw=0;this.model=model;this.sq=0;this.sqv=0;this.flash=0;this.shake=0;this.y=0;this.vy=0;this.h=height;
  this.body.add(model);this.bones={};this.mats=[];model.traverse(o=>{if(o.isBone)this.bones[o.name]=o;if(o.isMesh){o.castShadow=true;o.frustumCulled=false;const old=o.material;o.material=skin(old);this.mats.push(o.material)}});
  this.mix=new THREE.AnimationMixer(model);this.act={};for(const k in clips){const a=this.mix.clipAction(clips[k]);a.play();a.timeScale=0;a.weight=0;a.setEffectiveWeight(0);this.act[k]=a}
  this.cur=null;this.segs=null}
 // segs: [[어디서, 어디까지, 몇 초, 빠르기 곡선]]
 play(name,segs,{fade=.07,loop=false,force=true}={}){if(!this.act[name])return;if(!force&&this.cur===name)return;this.cur=name;this.segs=segs;this.si=0;this.sgt=0;this.loop=loop;this.fade=fade;this.done=false;if(segs)this.act[name].time=segs[0][0]}
 cycle(name,rate=1,fade=.12){if(this.cur===name&&this.loop){this.rate=rate;return}if(!this.act[name])return;this.cur=name;this.segs=null;this.loop=true;this.rate=rate;this.fade=fade;this.done=false}
 punch(v){this.sqv+=v}
 update(dt,rdt){
  if(this.cur){const a=this.act[this.cur],d=a.getClip().duration;
   if(this.segs){this.sgt+=dt;while(this.si<this.segs.length&&this.sgt>=this.segs[this.si][2]){this.sgt-=this.segs[this.si][2];this.si++}
    if(this.si>=this.segs.length){this.done=true;a.time=this.segs.at(-1)[1]}else{const s=this.segs[this.si];a.time=s[0]+(s[1]-s[0])*E[s[3]||'l'](this.sgt/s[2])}}
   else a.time=(a.time+dt*this.rate)%d;
   for(const k in this.act){const b=this.act[k],w=b.getEffectiveWeight(),t=k===this.cur?1:0;const n=w+Math.sign(t-w)*Math.min(Math.abs(t-w),dt/this.fade);b.enabled=n>0;b.setEffectiveWeight(n)}
   this.mix.update(0)}
  let d=((this.tyaw-this.yaw+Math.PI)%(2*Math.PI)+2*Math.PI)%(2*Math.PI)-Math.PI;this.yaw+=d*Math.min(1,dt*(this.turn||18));this.g.rotation.y=this.yaw;
  this.sqv+=(-this.sq*420-this.sqv*20)*rdt;this.sq+=this.sqv*rdt;const s=Math.max(-.4,Math.min(.4,this.sq));this.body.scale.set(1-s*.5,1+s,1-s*.5).multiplyScalar(this.big||1);
  this.shake=Math.max(0,this.shake-rdt*2.2);this.body.position.x=Math.sin(performance.now()*.09)*this.shake*.22;this.body.position.y=this.y;
  this.flash=Math.max(0,this.flash-rdt*9);for(const m of this.mats)m.userData.u.fl.value=this.flash;this.ext?.(rdt)}
 bone(n,v){(this.bones[n]||this.g).getWorldPosition(v);return v}
}
// 칠한 그림 위에 만화식 두 단 그늘, 테두리 빛, 맞은 순간 하얗게
// 새 겉면(dress)이 있으면 천, 가죽, 머리카락이 결과 윤기로 갈린다. nk 의 붉은 칸과 초록 칸은 결의 기울기, 푸른 칸은 윤기
export function skin(old,{rim=0xbfe6ff,glow=0,edge=0}={}){const nk=old.userData?.nk,m=new THREE.MeshToonMaterial({map:old.map||null,color:old.map?0xffffff:old.color,gradientMap:nk?grad2():grad()});if(m.map){m.map.anisotropy=4}
 if(nk){m.normalMap=nk;m.normalScale.set(.9,.9)}
 m.userData.u={fl:{value:0},rim:{value:new THREE.Color(rim)},fc:{value:new THREE.Color(0xffffff)}};
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,m.userData.u);let f=s.fragmentShader.replace('#include <common>','#include <common>\nuniform float fl;uniform vec3 rim;uniform vec3 fc;float gls=0.;');
  if(nk)f=f.replace('#include <normal_fragment_maps>',THREE.ShaderChunk.normal_fragment_maps.replace('vec3 mapN = texture2D( normalMap, vNormalMapUv ).xyz * 2.0 - 1.0;','vec3 mk=texture2D(normalMap,vNormalMapUv).xyz;gls=mk.z;vec3 mapN=vec3(mk.xy*2.-1.,1.);'));
  s.fragmentShader=f.replace('#include <opaque_fragment>',`vec3 vw=normalize(vViewPosition);float rr=pow(1.-saturate(dot(vw,normal)),3.);outgoingLight+=rim*rr*${nk?'.34':'.55'}*saturate(normal.y*.6+.6);
#if NUM_DIR_LIGHTS>0
${nk?`{float lit=saturate(dot(reflectedLight.directDiffuse,vec3(.33))/max(.02,dot(diffuseColor.rgb,vec3(.33)))*1.1);float nh=saturate(dot(normal,normalize(directionalLights[0].direction+vw)));
float sp=pow(nh,mix(7.,46.,gls));sp=mix(sp,smoothstep(.25,.6,sp),.45);outgoingLight+=directionalLights[0].color*sp*gls*(.05+.20*gls)*lit;}`:''}
#endif
${edge?`// 졸개는 털결을 빼고 몸의 기울기로만 둘레를 잡는다
{float face=abs(dot(vw,nonPerturbedNormal));
float w=clamp(fwidth(face),.001,.115);
float line=(1.-smoothstep(2.*w,4.*w,face))*smoothstep(.003,.035,w);
outgoingLight*=${edge.toFixed(2)};
outgoingLight=mix(outgoingLight,max(outgoingLight,vec3(1.,.88,.61)),line*.96);}`:''}
{float f=min(fl,1.);outgoingLight=outgoingLight*(1.+.95*f)+fc*vec3(1.,.72,.40)*.10*f;}   // 맞으면 제 색이 밝게 번쩍인다
#include <opaque_fragment>`)};m.customProgramCacheKey=()=>'skin'+!!nk+edge;return m}
const ramp=l=>{const t=new THREE.DataTexture(new Uint8Array(l),l.length,1,THREE.RedFormat);t.minFilter=t.magFilter=THREE.LinearFilter;t.needsUpdate=true;return t};let G,G2;const grad=()=>G||=ramp([120,150,215,255]),grad2=()=>G2||=ramp([70,86,118,190,236,255]);
// 모형 안의 작은 그림 대신 크게 새로 칠한 겉면을 입힌다
const TL=new THREE.TextureLoader;export async function dress(k,scene){const[a,b]=await Promise.all(['','_n'].map(q=>TL.loadAsync('assets/sk_'+k+q+'.webp')));a.colorSpace=THREE.SRGBColorSpace;for(const t of[a,b]){t.flipY=false;t.anisotropy=4}scene.traverse(o=>{if(o.isMesh){o.material.map?.dispose();o.material.map=a;o.material.userData.nk=b}})}
