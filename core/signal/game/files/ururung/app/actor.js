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
  this.sqv+=(-this.sq*420-this.sqv*20)*rdt;this.sq+=this.sqv*rdt;const s=Math.max(-.4,Math.min(.4,this.sq));this.body.scale.set(1-s*.5,1+s,1-s*.5);
  this.shake=Math.max(0,this.shake-rdt*2.2);this.body.position.x=Math.sin(performance.now()*.09)*this.shake*.22;this.body.position.y=this.y;
  this.flash=Math.max(0,this.flash-rdt*9);for(const m of this.mats)m.userData.u.fl.value=this.flash;this.ext?.(rdt)}
 bone(n,v){(this.bones[n]||this.g).getWorldPosition(v);return v}
}
// 칠한 그림 위에 만화식 두 단 그늘, 테두리 빛, 맞은 순간 하얗게
export function skin(old,{rim=0xbfe6ff,glow=0}={}){const m=new THREE.MeshToonMaterial({map:old.map||null,color:old.map?0xffffff:old.color,gradientMap:grad()});if(m.map){m.map.anisotropy=4}
 m.userData.u={fl:{value:0},rim:{value:new THREE.Color(rim)},fc:{value:new THREE.Color(0xffffff)}};
 m.onBeforeCompile=s=>{Object.assign(s.uniforms,m.userData.u);s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nuniform float fl;uniform vec3 rim;uniform vec3 fc;').replace('#include <opaque_fragment>','float rr=pow(1.-saturate(dot(normalize(vViewPosition),normal)),3.);outgoingLight+=rim*rr*.55*saturate(normal.y*.6+.6);outgoingLight=mix(outgoingLight,fc,fl*.85);\n#include <opaque_fragment>')};return m}
let G;function grad(){if(G)return G;G=new THREE.DataTexture(new Uint8Array([120,150,215,255]),4,1,THREE.RedFormat);G.minFilter=G.magFilter=THREE.LinearFilter;G.needsUpdate=true;return G}
