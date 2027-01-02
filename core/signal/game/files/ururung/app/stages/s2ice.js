// 2번 스테이지의 얼음: 미끄러지는 몬스터가 다른 몬스터를 쓰러뜨리는 규칙과, 쳐서 보내는 얼음덩이
import * as THREE from 'three';
import {G,X,V,rnd,dirTo,fwd} from '../state.js';import {S} from '../sound.js';import {lim} from '../level.js';import {hit,num,shake,boom} from '../combat.js';
import {snowball,icePiece} from '../nature2.js';
const iceM=new THREE.MeshStandardMaterial({color:0x9fdcff,emissive:0x2a7fb8,emissiveIntensity:.45,roughness:.15,flatShading:true});
export const merge=l=>{const p=[];for(const g of l){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array)}const o=new THREE.BufferGeometry();o.setAttribute('position',new THREE.Float32BufferAttribute(p,3));o.computeVertexNormals();return o};
export const shards=()=>icePiece(true);
// 가운데에 등줄기가 솟고 끝으로 갈수록 휘어지는 얼음 깃
export function quill(){
 const g=new THREE.BufferGeometry,p=[],ix=[];
 for(const [z,w,x] of [[-1,.02,0],[-.62,.45,-.09],[-.39,.88,-.1],[-.34,.68,-.1],[-.1,1,0],[.21,.91,.07],[.26,.69,.08],[.34,.86,.11],[.67,.58,.18],[1,0,0]]){
  const k=p.length/3;
  p.push(x-.94*w,0,z,x,.99*w,z,x+.94*w,0,z,x,-.99*w,z);
  if(k)for(let i=0;i<4;i++){const a=k+i,b=k+(i+1)%4;ix.push(a-4,a,b,b,b-4,a-4)}
 }
 g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setIndex(ix);g.computeVertexNormals();return g
}
export const bladeG=quill().scale(.189,.126,.63);
export function freeIce(){bladeG.dispose();iceM.dispose()}
export const blade=()=>new THREE.Mesh(bladeG,iceM);
export const ball=r=>()=>{const m=snowball();m.scale.setScalar(r);return m};
export const icicle=()=>{const m=shards();m.scale.set(.9,-.9,.9);return m};
// 맞아서 날아간 몬스터는 0.55초 동안 볼링공이다
export const slid=(m,dmg,yaw,kb,up)=>{if(kb>2.6||up>3||dmg>7){m.slT=.55;m.slN=0;m.slH=new Set([m])}return dmg};
let pins=0,pinT=-9;
const strike=(f,from,dmg)=>{hit(f,dmg,{from,kb:6.5,up:6,color:'#bfe9ff',size:1.9,stopMs:48,big:dmg>15});f.slT=.55;f.slN=0;f.slH||=new Set([f]);X.fx.rocks(f.pos,5,'#cfeeff',6,.16);if(G.t-pinT>1.1)pins=0;pinT=G.t;if(++pins>=3){num(V(f.pos.x,2.4,f.pos.z),pins>=7?'와르르르!':pins>=5?'와르르!':'우당탕!','#9fe6ff',1.3+Math.min(.5,pins*.06));G.ult=Math.min(1,G.ult+.02)}};
export const iceReset=()=>{pins=0;pinT=-9};
export function iceUpd(dt){
 for(const m of X.foes){if(!(m.slT>0)||!m.v)continue;m.slT-=dt;const sp=Math.hypot(m.v.x,m.v.z);if(sp<4.2||m.y>1.5)continue;if(Math.random()<.6)X.fx.p(m.pos.x,.12,m.pos.z,rnd(-1,1),rnd(.6,2),rnd(-1,1),.35,.4,'#e6f6ff',5);
  if(m.slN<3)for(const f of X.foes)if(f!==m&&f!==X.boss&&f.on&&!m.slH.has(f)&&f.y<1.6&&Math.hypot(f.pos.x-m.pos.x,f.pos.z-m.pos.z)<m.r+f.r+.28){m.slH.add(f);m.slN++;f.slH=new Set([f,m]);S.jar();strike(f,m.pos.clone(),14);m.v.multiplyScalar(.75);if(m.slN>=3)break}}
 for(const o of[...X.props])o.upd?.(dt)}
// 얼음덩이: 치면 그쪽으로 미끄러져 가며 몬스터를 쓰러뜨린다. 보스에게 닿으면 onBoss
export function chunk(p,{s=1,onBoss,grow=true}={}){const m=icePiece(false);m.castShadow=true;m.position.copy(p);m.scale.setScalar(.01);X.scene.add(m);const o={p:m.position,r:.75*s,m,on:true,t:0,go:null,hs:new Set,
 strike(from){if(o.go)return;const b=onBoss&&X.boss?.on?X.boss:null,near=X.foes.filter(f=>f.on&&f!==X.boss&&f.pos.distanceTo(o.p)<9).sort((a,c)=>a.pos.distanceTo(o.p)-c.pos.distanceTo(o.p))[0],a=b?dirTo(o.p,b.pos):near?dirTo(o.p,near.pos):dirTo(from,o.p);o.go=fwd(a,19);o.gt=1.1;S.jar();S.whoosh();shake(.2);num(V(o.p.x,2,o.p.z),'슈웅!','#9fe6ff',1.25);X.fx.star(V(o.p.x,.8,o.p.z),2.4,'#bfe9ff',.16);X.fx.rocks(o.p,6,'#cfeeff',5,.18)},
 end(){o.on=false;X.scene.remove(m);const i=X.props.indexOf(o);if(i>=0)X.props.splice(i,1);X.fx.rocks(o.p,16,'#bfe9ff',8,.26);X.fx.ring(o.p,3,'#bfe9ff',.35);S.crack()},
 upd(dt){o.t+=dt;if(!o.go){const u=Math.min(1,o.t*4);m.scale.setScalar(s*u*(1+.04*Math.sin(G.t*5+p.x)));m.rotation.y=p.x;return}
  o.gt-=dt;o.p.addScaledVector(o.go,dt);m.rotation.y+=dt*13;for(let i=0;i<2;i++)X.fx.p(o.p.x+rnd(-.5,.5),.15,o.p.z+rnd(-.5,.5),rnd(-1,1),rnd(1,3),rnd(-1,1),.4,.45,'#e6f6ff',6);
  for(const f of X.foes)if(f.on&&!o.hs.has(f)&&(f.y||0)<2.4&&Math.hypot(f.pos.x-o.p.x,f.pos.z-o.p.z)<f.r+.85*s){o.hs.add(f);if(f===X.boss){hit(f,30,{from:o.p.clone().addScaledVector(o.go,-.1),big:true,stopMs:90,color:'#bfe9ff',size:2.6});onBoss?.();o.end();return}strike(f,o.p.clone().addScaledVector(o.go,-.05),20)}
  if(lim(o.p,.6)||o.gt<=0){boom(o.p.clone(),1.6,.2);o.end()}}};X.props.push(o);return o}
