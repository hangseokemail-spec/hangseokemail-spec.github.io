// 온 게임이 함께 쓰는 것: 상태, 입력, 게임 시계에 맞춘 예약, 작은 셈 도구
import * as THREE from 'three';
export const $=s=>document.querySelector(s);
export const V=(x=0,y=0,z=0)=>new THREE.Vector3(x,y,z),rnd=(a,b)=>a+Math.random()*(b-a),clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
export const smooth=(a,b,x)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
export const dirTo=(a,b)=>Math.atan2(b.x-a.x,b.z-a.z),fwd=(y,r=1)=>V(Math.sin(y)*r,0,Math.cos(y)*r),angd=(a,b)=>Math.atan2(Math.sin(a-b),Math.cos(a-b));
export const S16=.102; // 배경 음악(1분에 147박)의 16분음 하나. 여러 번 때리는 스킬은 이 간격으로 친다
export const calm={on:matchMedia('(prefers-reduced-motion: reduce)').matches||(()=>{try{return localStorage.ururung_calm==='1'}catch{return false}})()};
export const fresh=()=>({mode:'load',t:0,stop:0,slow:0,slowT:0,shake:0,fk:0,time:0,charms:new Set,hurt:0,combo:0,comboT:0,best:0,kills:0,chains:0,fin:0,tricks:0,perfects:0,answers:0,reflect:0,jars:0,falls:0,ult:0,pt:{},gr:{},foeT:1,dark:0,dk:0,zone:-1,phase:'walk',left:0,wave:0,order:[],rules:new Set,rule:null,zoom:0,lo:-999,hi:4});
export const G=fresh();G.df=1;
// 난이도. G.df 는 0 하, 1 중, 2 상이고 판이 바뀌어도 남는다. mul 순위 점수, hp 상대 체력, slow 상대의 시계(하에서는 예고가 1.2배 길다)
export const DIFF=[{n:'하',mul:.7,hp:.75,slow:1/1.2,xp:.9},{n:'중',mul:1,hp:1,slow:1,xp:1},{n:'상',mul:1.3,hp:1.15,slow:1,xp:1.15}];
// 스테이지가 바꾸는 바닥 사정. 모두 1이면 1번 스테이지와 똑같다. grip 영웅이 멈추고 도는 힘, sp 영웅 빠르기, drag 몬스터가 밀리다 멈추는 힘, kb 밀려나는 힘, grav 몬스터가 떨어지는 힘
export const ENV={};export const envReset=()=>Object.assign(ENV,{grip:1,sp:1,drag:1,kb:1,grav:1});envReset();
export const X={me:null,boss:null,foes:[],seeds:[],balls:[],shots:[],haz:[],land:[],props:[],jars:[],drops:[],M:{},scene:null,cam:null,fx:null,world:null,W:0,H:0};
export const inp={x:0,y:0,atk:false,atkT:-9};
const soon=[];
export const later=(t,f)=>{soon.push({t,f})};
export const runLater=dt=>{for(let i=soon.length-1;i>=0;i--)if((soon[i].t-=dt)<=0)soon.splice(i,1)[0].f()};
export const clearLater=()=>{soon.length=0};
export const haz=(t,f)=>{X.haz.push({t,f})};           // t초 뒤에 한 번
export const lasting=(t,run)=>{X.haz.push({t,run})};  // 참을 돌려줄 때까지 매 장면
// 예약을 거둔다. 상대가 낸 것만, 또는 모두. 화면에 남은 바위와 경고도 함께 치운다
export function cutHaz(all=false){const l=X.haz;X.haz=[];for(const h of l)if(all||h.foe)h.kill?.();else X.haz.push(h)}
export function runHaz(dt,fdt=dt){for(const h of[...X.haz]){if(!X.haz.includes(h))continue;const d=h.foe?fdt:dt;h.t-=d;if(h.run?h.run(d)||h.t<-60:h.t<=0){const i=X.haz.indexOf(h);if(i>=0)X.haz.splice(i,1);if(!h.run)h.f()}}}
export function fit(m,h){m.updateMatrixWorld(true);const b=new THREE.Box3();m.traverse(o=>{if(o.isMesh){if(o.isSkinnedMesh){o.computeBoundingBox();b.union(o.boundingBox.clone().applyMatrix4(o.matrixWorld))}else b.expandByObject(o)}});const s=h/(b.max.y-b.min.y);m.scale.multiplyScalar(s);m.position.y=-b.min.y*s;return b}
