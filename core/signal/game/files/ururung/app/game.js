// 우르릉 사냥단: 화면, 자료 받기, 되풀이, 카메라, 손
import * as THREE from 'three';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';import {MeshoptDecoder} from 'three/addons/libs/meshopt_decoder.module.js';
import {$,V,dirTo as gdir,rnd,clamp,calm,fresh,G,X,DIFF,ENV,inp,later,runLater,clearLater,runHaz,cutHaz,fit} from './state.js';
import {LS} from './net.js';
import {FX,Trail,heroMask} from './fx.js';import {S} from './sound.js';import {Actor,skin,dress} from './actor.js';import {World,ST,useStage,cx,lim} from './level.js';
import {HERO,WEAPON,GEAR} from './moves.js';import {ATK,bigHammer,ballsUpd,initSkills,skill,skillUpd,slotsUpd,dodge,endLan} from './heroes.js';import {shotsUpd,Mob} from './mobs.js';import {heal,say,shake,thud,dropCombo,resetCombat,resizeText,arrangeText,clearPraise} from './combat.js';
import {ui,uiTick,buildHud,heroHud} from './ui.js';import {stageUpd,resetStage,pick,bossIn} from './stage.js';import {showEnd,showTitle,initMenu} from './menu.js';import {view} from './view.js';import './paths.js';import './skills2.js';import {ic} from './moves.js';import {growTick} from './grow.js';import {palsClear,palsUpd,palIn,yard} from './pals.js';import {cleared} from './grow.js';import {hazWarm} from './hazards.js';
const rn=new THREE.WebGLRenderer({canvas:$('#c'),antialias:true,stencil:true,powerPreference:'high-performance'});let PR=Math.min(devicePixelRatio||1,2);rn.setPixelRatio(PR);rn.shadowMap.enabled=true;rn.shadowMap.type=THREE.PCFShadowMap;rn.toneMapping=THREE.NoToneMapping;
const scene=X.scene=new THREE.Scene(),cam=X.cam=new THREE.PerspectiveCamera(46,1,.1,140),fx=X.fx=new FX(scene);
const size=()=>{rn.setSize(X.W,X.H,false);cam.aspect=X.W/X.H;cam.updateProjectionMatrix();fx.pm.uniforms.h.value=X.H*PR*1.15};
// ---------- 자료 받기 ----------
window.createImageBitmap=undefined; // 게시 화면의 보안 규칙 때문에 그림을 옛 방식으로 읽는다
const L=new GLTFLoader();L.setMeshoptDecoder(MeshoptDecoder);
const TEAM=['gaon','woong','cho'],SK=[...TEAM,'boss','mob'];let world=null;
async function load(files){let n=0;const l=files.filter(f=>!X.M[f]);await Promise.all(l.map(async f=>{const b=(await import('./assets/'+f+'.js')).default;X.M[f]=await L.parseAsync(Uint8Array.from(atob(b),c=>c.charCodeAt(0)).buffer,'');if(SK.includes(f))await dress(f,X.M[f].scene);if(f in GEAR){const w=(await import('./assets/w'+f+'.js')).default;GEAR[f]=(await L.parseAsync(Uint8Array.from(atob(w),c=>c.charCodeAt(0)).buffer,'')).scene;await dress('w'+f,GEAR[f])}$('#bar i').style.width=(++n/l.length*100)+'%'}))}
// 스테이지를 바꾼다: 앞 스테이지의 땅과 몬스터를 치우고, 새 자료를 받아 세상을 다시 세운다
export async function setStage(no){if(ST?.no===no)return;$('#load').hidden=false;$('#bar i').style.width='0';const mode=G.mode;G.mode='load';
 try{const s=(await import(`./stages/s${no}.js`)).default;await load(s.files);
  if(world){clearAll();world.dispose();world=null}
  for(const k in X.M)if(!TEAM.includes(k)&&!s.files.includes(k)){X.M[k].scene.traverse(o=>{if(o.isMesh){o.geometry.dispose();o.material.map?.dispose();o.material.userData.nk?.dispose();o.material.dispose()}});delete X.M[k]}
  X.echo=X.echoL=null;useStage(s);fx.leafy=!!s.look?.a?.earth;world=X.world=new World(scene);world.dress();buildHud();S.song(s.bgm);import(`./assets/${s.bgm||'bgm'}.js`).catch(()=>{});$('#stn').textContent=`${s.no}번 스테이지 ${s.name}`;await warm(s)}
 finally{G.mode=mode;$('#load').hidden=true}}
const heroes={},trails=X.trails={};X.palIn=palIn;let sel='gaon';
function mkHero(k){const g=X.M[k],h=HERO[k],m=g.scene;fit(m,h.h);const a=new Actor(m,Object.fromEntries(g.animations.map(c=>[c.name,c])),h.h);a.k=k;a.H=h;a.v=V();a.st='idle';a.inv=a.hurtT=a.dcd=0;a.y=0;WEAPON[k](a,skin);a.mask=heroMask(a);scene.add(a.g);trails[k]=new Trail(scene,h.c);return heroes[k]=a}
// ---------- 한 판의 처음과 끝 ----------
// 화면에 떠 있던 숫자와 기술 이름을 거둔다
const noText=()=>{resetCombat();for(const q of['#cut','#praise'])$(q).classList.remove('fly')};
export function clearAll(){restoreView();palsClear();fx.stones.clear();for(const q in trails)trails[q].clear();for(const f of X.foes)if(f.g)scene.remove(f.g);for(const s of X.seeds)scene.remove(s.m);for(const s of X.shots)scene.remove(s.m);for(const s of X.drops)scene.remove(s.m);for(const j of X.jars)scene.remove(j.g);X.boss?.gone();if(X.me)endLan(false);X.foes=[];X.seeds=[];for(const o of X.props)if(o.m)scene.remove(o.m);X.props=[];X.shots=[];X.drops=[];X.jars=[];X.balls=[];cutHaz(true);X.boss=null;clearLater();for(const e of fx.live)e.t=1;world?.reset();dropCombo();noText();document.body.classList.remove('dark')}
export function begin(k){clearAll();inp.atk=false;inp.atkT=-9;Object.assign(G,fresh(),{lw:0,stars:0,links:0});X.grow?.(k);sel=k;for(const q in heroes)heroes[q].g.visible=q==k;const m=X.me=heroes[k];X.trail=trails[k];Object.assign(m,{hp:5,st:'idle',hurtT:0,dcd:0,inv:0,y:0,lastSlot:-1,lastT:-9,pf:1,rdy:0});initSkills(m);m.v.set(0,0,0);m.pos.set(0,0,1);m.yaw=m.tyaw=Math.PI;m.cycle('idle',1,.1);G.mode='fight';G.hi=4;resetStage();if(G.seen)palIn(0,false);S.heat(1);camP.set(0,8,11);look.set(0,1,-1);$('#ui').hidden=false;$('#ui').classList.remove('cine');foot.material.color.set(m.H.g||m.H.c);heroHud();ui();uiTick();
 stick.classList.toggle('new',!G.seen&&!LS.get('walked',false));say('길을 따라 앞으로 가요',2.4);later(1,()=>G.zone<0&&$('#fwd').classList.add('on'))}
export function title(k=sel){clearAll();fx.wipe();sel=k;X.me=null;Object.assign(G,fresh());G.mode='title';S.heat(0);$('#ui').hidden=true;$('#fwd').classList.remove('on');for(const q in heroes)heroes[q].y=0;world.reset();yard(!hot0&&cleared(ST.no));choose(k,true);showTitle(k)}
// 스킬 고르는 화면에서 영웅이 스킬을 직접 보여 준다. 서 있기만 하는 졸개 넷을 상대로 세 단계를 이어 쓰고 되풀이한다
let dmo=null;export function demo(k,id){clearAll();fx.wipe();Object.assign(G,fresh());X.grow?.(k);G.mode='demo';sel=k;world.reset();for(const q in heroes)heroes[q].g.visible=q==k;const m=X.me=heroes[k];X.trail=trails[k];Object.assign(m,{hp:5,st:'idle',hurtT:0,dcd:0,inv:0,y:0,showing:0,lastSlot:-1,lastT:-9});initSkills(m);m.sl[0]={id,i:0,win:0,cd:0};m.v.set(0,0,0);foot.material.color.set(m.H.g||m.H.c);S.heat(0);dmo={n:0,w:.35};dmSet();camP.set(0,9,9.5);look.set(0,-1,-1)}
function dmSet(){const m=X.me;for(const f of X.foes)scene.remove(f.g);X.foes=[];m.pos.set(0,0,.6);m.yaw=m.tyaw=Math.PI;m.cycle('idle',1,.1);const kd=X.M.mob?'mob':ST.kinds[0];for(const[x,z]of[[-1.3,-2.4],[1.2,-2.7],[-.2,-3.7],[1.9,-4.6]]){const f=new Mob(x,z,kd,1);f.hp=f.max=1e6;f.K={...f.K,think(){}};X.foes.push(f)}}
function demoUpd(dt){const m=X.me,d=dmo;if(m.grd&&m.st=='skill'&&m.sk.t>.22&&!m.sk.dm){m.sk.dm=1;X.onGuard?.(X.foes[0].pos)}if(m.st!='idle'||(d.w-=dt)>0)return;if(d.n<3){m.sl[0].cd=0;skill(0);d.n++;d.w=d.n<3?.1:1.7}else{d.n=0;d.w=.5;m.sl[0].i=m.sl[0].win=0;dmSet()}}
const SLOT={gaon:['woong','cho'],woong:['gaon','cho'],cho:['woong','gaon']};
// 첫 화면에서 웅이가 땅을 칠 때: 망치 머리 자리에서 땅이 갈라진다
function titleSlam(h){h.tipA.getWorldPosition(ta);h.tipB.getWorldPosition(tb);const p=ta.lerp(tb,.7).clone();p.y=0;S.slam(3);fx.quake(p,2.1,2,2.6);fx.ring(p,3,'#ffe9b8',.45);fx.allyRocks(p,16,'#a5958a',4.6,.13);fx.dust(p,18,.6);for(let i=0;i<20;i++){const a=i*2.4,s=2.4+Math.random()*2;fx.p(p.x+Math.cos(a)*.4,.15,p.z+Math.sin(a)*.4,Math.cos(a)*s,.5+Math.random()*1.6,Math.sin(a)*s,.5+Math.random()*.4,.35+Math.random()*.3,i%3?'#c9a87c':'#a98a66',1,3)}shake(.7);thud(.6);for(const q in heroes)if(heroes[q]!==h)heroes[q].punch(-5)}
export function choose(k,now){sel=k;const[a,b]=SLOT[k];for(const[q,x,z]of k=='woong'?[[k,.12,-1.05],[a,-1.32,-2],[b,1.18,-2.2]]:[[k,0,0],[a,-1.05,-2.2],[b,1.05,-2.2]]){const h=heroes[q];h.g.visible=true;h.to=V(x,0,z);if(now)h.pos.copy(h.to);h.tyaw=q==k?(k=='woong'?.5:.2):x<0?.35:-.2;if(q!=k)h.cycle('idle',1)}const h=heroes[k];h.play(h.H.mv.show.c,h.H.mv.show.s,{fade:.08});h.showing=1;h.boom=k=='woong'?.585:0;G.low=h.boom?2.3:0;document.body.style.setProperty('--me',h.H.c);if(!now){fx.ring(V(),2.6,h.H.g||h.H.c,.5);fx.burst(V(0,.9,0),16,[h.H.c,'#fff'],{sp:5})}}
// 결과 카메라가 현재 위치에서 보스 앞 20m까지 물러나는 동안의 시야.
// W.put은 같은 소품을 묶어 그리므로 가리는 한 개의 행렬만 보관한다.
const hiddenView=[];
function restoreView(){
 for(const [m,i,old] of hiddenView){
  if(i<0)m.layers.mask=old;
  else{m.setMatrixAt(i,old);m.instanceMatrix.needsUpdate=true}
 }
 hiddenView.length=0
}
function clearView(b){
 const p=b.pos,box=new THREE.Box3(),local=new THREE.Matrix4(),mat=new THREE.Matrix4();
 const away=new THREE.Matrix4().makeTranslation(0,-1000,0);
 const view=new THREE.Box3(V(p.x-2.4,1,p.z),V(p.x+2.4,Math.max(4.5,b.h),p.z+20.2));
 view.expandByPoint(cam.position);
 const chunks=new Set(world.chunks.map(c=>c.g));
 function check(m){
  if(!m.isMesh||m===world.sky||m.isInstancedMesh&&!chunks.has(m.parent))return;
  const g=m.geometry;if(!g.boundingBox)g.computeBoundingBox();
  for(let i=0;i<(m.isInstancedMesh?m.count:1);i++){
   if(m.isInstancedMesh){m.getMatrixAt(i,local);mat.multiplyMatrices(m.matrixWorld,local)}
   else mat.copy(m.matrixWorld);
   box.copy(g.boundingBox).applyMatrix4(mat);
   if(!box.intersectsBox(view))continue;
   if(m.isInstancedMesh){
    hiddenView.push([m,i,local.clone()]);m.setMatrixAt(i,away);m.instanceMatrix.needsUpdate=true
   }else{
    hiddenView.push([m,-1,m.layers.mask]);m.layers.disableAll()
   }
  }
 }
 // 따로 장면에 붙이는 돌기둥, 항아리 등도 같은 시야에서 검사한다.
 const roots=new Set([world.s]);
 for(const o of [...X.land,...X.props,...X.jars]){
  const root=o.m||o.g;if(root?.parent===scene)roots.add(root)
 }
 for(const root of roots){root.updateWorldMatrix(true,true);root.traverseVisible(check)}
}
// 모형의 눈 자리에 웃는 눈꺼풀을 그린다. 고개를 움직여도 따라간다
function smile(b){
 const eyes={
  1:[.082,.534,.295,.058,.05,0x35242e,0xffde93],
  2:[.091,.336,.06,.076,.075,0xfff8e4,0x352437],
  3:[.087,.563,.225,.067,.054,0x6b4435,0x241622],
  4:[.241,-.405,.434,.134,.105,0x355365,0xffedbd],
  6:[.365,.013,.509,.199,.15,0x25263b,0xffdf90],
  7:[.199,.076,.474,.133,.109,0x40604e,0xffe8af]
 }[ST.no];
 if(!eyes)return;
 const [x,y,z,w,h,fur,lid]=eyes,mat=b.mats[0],shade=mat.onBeforeCompile,key=mat.customProgramCacheKey();
 mat.onBeforeCompile=s=>{
  shade(s);
  Object.assign(s.uniforms,{eyeAt:{value:V(x,y,z)},eyeSize:{value:new THREE.Vector2(w,h)},fur:{value:new THREE.Color(fur)},lid:{value:new THREE.Color(lid)}});
  s.vertexShader='varying vec3 faceAt;\n'+s.vertexShader.replace('#include <project_vertex>','faceAt=position;\n#include <project_vertex>');
  s.fragmentShader='varying vec3 faceAt;uniform vec3 eyeAt,fur,lid;uniform vec2 eyeSize;\n'+s.fragmentShader.replace('#include <opaque_fragment>',`
   vec3 e=faceAt-eyeAt;
   if(abs(e.z)<eyeSize.x*1.8){
    vec2 q=vec2(abs(faceAt.x)-eyeAt.x,e.y)/eyeSize;
    float a=1.-smoothstep(.78,1.18,length(q));
    float line=length(vec2(max(0.,abs(q.x)-.56),q.y-.12+.93*q.x*q.x));
    vec3 shade=fur*(1.+.23*q.y);
    outgoingLight=mix(outgoingLight,mix(shade,lid,1.-smoothstep(.10,.24,line)),a);
   }
   #include <opaque_fragment>`)
 };
 mat.customProgramCacheKey=()=>key+'smile';mat.needsUpdate=true
}
X.onWin=()=>{G.mode='end';const m=X.me,b=X.boss;clearView(b);smile(b);$('#say').classList.remove('on');b.yaw=b.tyaw=0;m.pos.set(b.pos.x-1.9,0,b.pos.z+3.4);m.yaw=m.tyaw=.5;m.y=0;m.v.set(0,0,0);m.st='idle';m.cycle('joy',1,.1);$('#ui').hidden=true;showEnd()};
X.onUlt=(m,n)=>{const c=$('#cut');c.innerHTML=`<img src="assets/${m.k}.webp" alt=""><b>${n}</b>`;c.classList.remove('fly');
 fitCut();clearPraise();c.classList.add('fly');document.body.classList.add('dark');later(m.sk.def.T-.4,()=>document.body.classList.remove('dark'))};
function fitCut(){
 const c=$('#cut');c.style.marginTop='';if(!c.childElementCount)return;
 c.lastElementChild.style.transform='';
 // 정사각형 초상화의 두 눈과 글 테두리를 비워 두고 넘치는 이름만 줄인다.
 const [img,b]=c.children,w=b.offsetWidth,room=b.offsetLeft+w-img.offsetLeft-img.offsetHeight*.74-8;
 if(w>room)b.style.transform=`scale(${room/w})`;
}
X.onCharm=()=>{G.mode='charm';S.heat(0);const l=pick();$('#cards').innerHTML=l.map(c=>`<button data-c="${c.k}" style="--k:${c.c||HERO[c.h].c}">${c.s?`<i class="sv">${c.s}</i>`:`<i class="ic" style="--ic:${ic(c.h,c.i)}"></i>`}<b>${c.n}</b><span>${c.d}</span></button>`).join('');$('#charm').hidden=false};
$('#cards').onclick=e=>{const b=e.target.closest('button');if(!b)return;S.chain(1);G.charms.add(b.dataset.c);if(b.dataset.c=='cake')heal(2);$('#charm').hidden=true;G.mode='fight';S.heat(1);X.fx.pillar(X.me.pos,1.2,6,'#ffd84d',.6);X.fx.ring(X.me.pos,4,'#ffd84d',.5);$('#fwd').classList.add('on');if(G.pre&&--G.pre)later(.4,()=>{if(G.mode=='fight'&&G.phase=='walk')X.onCharm()})};
export const pause=v=>{if(v&&G.mode!='fight'&&G.mode!='intro')return;G.pause=v;$('#pause').hidden=!v;inp.atk=false;S.duck(v?-14:0,v?9999:.3)};
// ---------- 되풀이 ----------
const camP=V(0,3,7),look=V(),want=V(),wl=V(),ta=V(),tb=V();
export function step(rdt){if(G.pause)return;if(G.mode=='charm'){camera(rdt);return}
 G.t+=rdt;runLater(rdt);if(G.slowT>0)G.slowT-=rdt;let dt=rdt*(G.slowT>0?G.slow:1);if(G.stop>0){G.stop-=rdt;dt=rdt*.03}const ft=dt*G.foeT,fdt=ft*DIFF[G.df].slow;
 if(G.mode=='fight')G.time+=G.stop>0?rdt:dt;if(G.comboT>0&&!(X.me?.st=='ult')&&(G.comboT-=dt)<=0)dropCombo();runHaz(dt,fdt);const m=X.me;
 if(m){m.hurtT=Math.max(0,m.hurtT-dt);m.inv=Math.max(0,m.inv-dt);m.dcd=Math.max(0,m.dcd-dt);const mv=Math.hypot(inp.x,inp.y),play=G.mode=='fight',dm=G.mode=='demo';if(dm)demoUpd(dt);
  if(play||dm||G.mode=='tame'||G.mode=='intro'){
   if(m.st=='skill'||m.st=='ult')skillUpd(dt);else if(m.st=='dodge'||m.st=='hurt'){m.sT-=dt;if(m.sT<=0)m.st='idle'}else if(play)ATK[m.k](dt);if(play||dm){slotsUpd(dt);if(G.charms.has('sock'))for(const q of m.sl)q.cd=Math.max(0,q.cd-dt*.35)}
   if(m.st=='idle'||(m.st=='chg'&&mv>.2)){if(mv>.15&&play){const s=m.H.sp*ENV.sp*(m.st=='chg'?.36:1);m.v.lerp(ta.set(inp.x*s,0,inp.y*s),1-Math.exp(-16*ENV.grip*dt));if(m.st=='idle'){m.tyaw=Math.atan2(inp.x,inp.y);m.cycle('run',m.H.rr,.09);if((G.t*6|0)!=((G.t-rdt)*6|0))fx.dust(m.pos,2,.15)}}else{m.v.multiplyScalar(Math.exp(-14*ENV.grip*dt));if(m.st=='idle')m.cycle(G.mode=='tame'?'joy':'idle',1,.14)}}else if(m.st!='skill')m.v.multiplyScalar(Math.exp(-(m.st=='dodge'?4.2:8)*dt))
   else if(!m.sk?.def.mv)m.v.multiplyScalar(Math.exp(-8*dt));}
  else m.v.multiplyScalar(.9);
  m.pos.addScaledVector(m.v,dt);lim(m.pos,.45);if(m.hurtT>.05)m.flash=Math.max(m.flash,.25+.25*Math.sin(G.t*22));
  if(X.boss?.floor)X.boss.floor(dt);else if(m.st!='skill'&&m.st!='ult')m.y*=Math.exp(-14*dt)}
 // 가로 보스방에서는 영웅의 겉모습만 키운다. 맞는 넓이와 걸음은 그대로다
 const grown=X.wide&&X.boss&&(G.mode=='fight'||G.mode=='intro')?1.12:1;
 for(const k in heroes){const h=heroes[k];h.big=(h.big||1)+((h===m?grown:1)-(h.big||1))*(1-Math.exp(-rdt*5));if(!h.g.visible&&h!==m)continue;if(!m&&h.to)h.pos.lerp(h.to,1-Math.exp(-9*rdt));if(!m&&h.boom&&(h.boom-=dt)<=0){h.boom=0;titleSlam(h)}if(!m&&h.showing&&h.done){h.showing=0;h.cycle('idle',1,.2)}
  // 초롱은 대기 동작 중 등을 돌린다. 첫 화면에서만 정면을 보는 구간을 오간다.
  if(!m&&G.mode=='title'&&k=='cho'){
   const idle=h.cur=='idle';
   if(idle)h.act.idle.time=3.62+.34*Math.sin(G.t*1.9);
   h.tyaw=Math.atan2(cam.position.x-h.pos.x,cam.position.z-h.pos.z)+(idle?-.1:.2)
  }
  h.update(dt,rdt);if(h===m&&h.tipA){h.tipA.getWorldPosition(ta);h.tipB.getWorldPosition(tb);X.trail.push(ta,tb,['atk','slam','skill'].includes(h.st),rdt)}else trails[k].clear()}
 for(const f of[...X.foes])f===X.boss?f.upd(G.mode=='tame'||G.mode=='end'?dt:fdt,rdt):f.upd(f.on?f.dz>0||f.st=='go'&&f.y>(f.fly||0)+.05?ft:fdt:dt,rdt);X.foes=X.foes.filter(f=>!f.dead);
 G.dk+=((G.dark||(m?.st=='skill'?.3:0))-G.dk)*Math.min(1,rdt*13);ballsUpd(dt);palsUpd(dt);growTick(dt);if(m){shotsUpd(fdt);dropsUpd(dt)}fx.update(G.stop>0?rdt*.35:rdt,dt,fdt);
 if(G.mode=='fight')stageUpd(dt);world.update(rdt,G.t);if(m)foot.position.set(m.pos.x,.055,m.pos.z);camera(rdt);if(m&&!$('#ui').hidden)uiTick()}
let coin=0;function dropsUpd(dt){const p=X.me.pos;for(let i=X.drops.length-1;i>=0;i--){const d=X.drops[i];d.t+=dt;d.vy-=16*dt;d.y=Math.max(.7,d.y+d.vy*dt);const q=d.m.position,l=Math.hypot(q.x-p.x,q.z-p.z);if(d.t>.45&&l<4){const k=Math.min(1,dt*(6+d.t*4));q.x+=(p.x-q.x)*k;q.z+=(p.z-q.z)*k}q.y=d.y+Math.sin(d.t*4)*.08;d.m.rotation.y+=dt*4;if(d.t>.45&&l<.8){scene.remove(d.m);X.drops.splice(i,1);if(d.k=='heart')heal(1);else{S.coin(coin++);G.stars=(G.stars||0)+1;G.ult=Math.min(1,G.ult+.04);fx.star(q.clone(),1.8,'#ffd84d',.16)}}else if(d.t>14){scene.remove(d.m);X.drops.splice(i,1)}}}
// 바닥 칠 뒤에 테두리와 고리를 그린다. 깊이는 검사만 하고 스텐실에는 쓰지 않는다.
const ringMat={transparent:true,depthWrite:false};
const foot=new THREE.Mesh(new THREE.RingGeometry(.60,.70,56).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial(ringMat));
const rim=new THREE.Mesh(new THREE.RingGeometry(.575,.725,56).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0x2a2230,...ringMat}));
rim.position.y=-.004;rim.renderOrder=10;foot.renderOrder=11;foot.visible=false;foot.add(rim);scene.add(foot);
// 가려진 고리만 가늘고 끊어진 선으로 비춘다. 같은 화면 자리에서
// 높이 .95m보다 카메라 쪽에 깊이가 있어야 하므로 풀과 바닥 굴곡은 제외된다.
const ghostRing=new THREE.Mesh(foot.geometry,new THREE.ShaderMaterial({
 transparent:true,depthWrite:false,depthFunc:THREE.GreaterDepth,
 stencilWrite:true,stencilFunc:THREE.EqualStencilFunc,stencilFuncMask:1|2|4,stencilRef:0,stencilWriteMask:0,
 uniforms:{tint:{value:foot.material.color},fade:{value:0}},
 vertexShader:`varying vec2 p;
  void main(){
   p=position.xz;
   vec4 v=modelViewMatrix*vec4(position,1.);
   v.xyz*=1.-.895/max(1.,cameraPosition.y-.055);
   gl_Position=projectionMatrix*v;
  }`,
 fragmentShader:`uniform vec3 tint;
  uniform float fade;
  varying vec2 p;
  void main(){
   float t=atan(p.y,p.x)*8.;
   float dash=smoothstep(-.4,.1,cos(t*2.));
   float band=1.-smoothstep(.036,.056,abs(length(p)-.64));
   gl_FragColor=vec4(tint,.65*fade*dash*band);
   #include <colorspace_fragment>
  }`
}));
ghostRing.renderOrder=13;ghostRing.visible=false;foot.add(ghostRing);
let masked=null,warmingMask=false;
// 망원으로 뒤로 물러난 만큼 안개의 시작과 끝도 옮긴다
let fogStep=0;
scene.onAfterRender=()=>{if(fogStep){scene.fog.near-=fogStep;scene.fog.far-=fogStep;fogStep=0}};
scene.onBeforeRender=()=>{
 if(cam.zoom>1){fogStep=cam.near-.1;scene.fog.near+=fogStep;scene.fog.far+=fogStep}
 const m=G.mode=='fight'||G.mode=='demo'?X.me:null;
 if(masked!==m){
  masked?.mask.set(false);m?.mask.set(true);masked=m;foot.visible=!!m;
 }
 // 첫 준비 때도 외곽용 버퍼와 가려진 고리까지 실제로 한 번 그려 둔다.
 const fade=m?m.mask.draw(rn,scene,cam,warmingMask,G.mode=='demo'):0;
 ghostRing.visible=fade>0;ghostRing.material.uniforms.fade.value=fade;
};
// 가로 카메라: 땅의 floor 자리를 화면 아래 92%에 맞춰 내려다본다
const box=new THREE.Box3(),LENS=Math.tan(23*Math.PI/180),LOW=Math.atan(.84*LENS);let barFor='',barLow=57,padLeft=.42;
function aim(x,h,z,floor){
 const tilt=Math.atan2(h,z-floor)-LOW;
 want.set(x,h,z);wl.set(x,h-11*Math.sin(tilt),z-11*Math.cos(tilt))
}
let orb=0,introTime=0;function camera(dt,snap=false){G.shake=Math.max(0,G.shake-dt*2.6);G.zoom=Math.max(0,G.zoom-dt*2);const b=X.boss,m=X.me;let kp=7,kl=9;
 introTime=G.mode=='intro'?introTime+dt:0;
 if(!m){orb+=dt*.12;const a=.12+Math.sin(orb)*.16;want.set(Math.sin(a)*6.4,1.5,Math.cos(a)*6.4);wl.set(0,.12,-.4);kp=6;$('#title').classList.toggle('slam',G.low>.35);if(G.low>0){G.low-=dt;want.set(Math.sin(a)*8.8,2.9,Math.cos(a)*8.8);wl.set(0,-1.62,-.4);kl=6}}
 else if(G.mode=='demo'){const p=m.pos,q=X.H<720?2:0;want.set(p.x*.6,8.6+q*.6,p.z*.7+8.4+q*.6);wl.set(p.x*.6,-2.6-q*1.45,p.z*.7-.4+q*.5)}
 else if(G.mode=='intro'){want.set(b.pos.x+.6,2,b.pos.z+10.5);wl.set(b.pos.x,2.7,b.pos.z);kp=3.4;kl=5}
 else if(G.mode=='tame'||G.mode=='end'){const e=G.mode=='end';want.set(b.pos.x+(e?0:1.5),3.4,b.pos.z+(e?20:14));wl.set(b.pos.x,e?-2.2:2,b.pos.z);kp=2.4;kl=3}
 else{const p=m.pos;let bx=(cx(p.z-2)-p.x)*.3,bz=0,d=12.9;if(b){ta.copy(b.pos).sub(p);bx=clamp(ta.x*.36,-2.6,2.6);bz=clamp(ta.z*.36,-2.6,2);d+=clamp(Math.abs(ta.x)-2.5,0,6)*.75+clamp(ta.length()*.16,0,1.6)+3.4}else if(G.phase=='fight'){let n=0;ta.set(0,0,0);for(const f of X.foes)if(f.on){ta.add(f.pos);n++}if(n){ta.divideScalar(n).sub(p);bx=clamp(ta.x*.3,-1.6,1.6);bz=clamp(ta.z*.3,-2,1.6)}d+=.7;if(X.foes.some(f=>f.big&&f.on))d+=1.1}
  d+=G.zoom*1.3;if(m.st=='ult')d+=1.6;G.lw=(G.lw??0)+((G.phase=='fight'?1:0)-(G.lw??0))*Math.min(1,dt*2.5);const q=G.lw,lo=b?.62:.56+.12*q,bk=b?.95:.96-.07*q,ah=b?0:-1.7+1.3*q;want.set(p.x+bx,d*lo,p.z+bz+ah+d*bk);wl.set(p.x+bx,b?1.5:.7+m.y*.25,p.z+bz+ah+(b?1.1:.7))}
 // 가로에서는 옆을 넓게 쓰고 길은 영웅 너머까지 본다
 let shift=0,drop=0,followZ=0,lens=1;
 if(X.wide){
  if(!m){
   const a=.12+Math.sin(orb)*.16,d=G.low>0?7.4:5.65;
   want.set(Math.sin(a-.21)*d,1.85,Math.cos(a-.21)*d);wl.set(0,1.45,-.4);shift=.25;
   // 앱 단추 아래에 제목이 놓이는 만큼 영웅 셋을 내린다
   if(document.body.classList.contains('bar'))drop=.055
  }else if(G.mode=='demo'){
   want.set(m.pos.x*.6,6.4,m.pos.z*.7+6.6);wl.set(m.pos.x*.6,.6,m.pos.z*.7-1.6);shift=.27
  }else if(G.mode=='tame'||G.mode=='end'){
   const e=G.mode=='end',p=b.pos;
   want.set(p.x+(e?0:1),e?5.3:2.45,p.z+(e?12.8:11.2));wl.set(p.x,e?2.05:2.55,p.z);
   if(e)shift=.23
  }else if(b){
   // 영웅은 아래쪽에 크게 두고, 수정 위끝이 막대 아래로 들어올 만큼만 물러난다
   const p=m.pos,dx=b.pos.x-p.x,dz=b.pos.z-p.z,k=m.h/1.66;
   // 먼 먹실은 영웅의 크기를 지키면서 망원으로 당긴다
   if(ST.no===6)lens+=clamp((-dz-6)/9,0,1)*(G.mode=='intro'?clamp((introTime-1.45)/.8,0,1):1)*.35;
   // 남은 수정의 위끝과 보스 이마를 하나씩 넣어 본다. 몸 앞쪽 수정은 카메라에 가까워 더 높이 보인다
   // 카메라 바로 앞까지 넘어온 것은 어떻게 해도 못 담으니 뺀다
   const pts=[[b.y+b.h*.86,dz]];
   for(const c of b.cr)if(c.on){
    c.tip??=(box.setFromObject(c.m,true).max.y-c.m.getWorldPosition(ta).y)*1.05;
    c.m.getWorldPosition(ta);pts.push([ta.y+c.tip*(.68+.35*c.hp/c.max),ta.z-p.z])
   }
   // 막대 아래로 조금 비운다. 때리는 순간 화면이 조여드는 만큼도 미리 뺀다
   const size=X.W+'x'+X.H+document.body.className,q=barFor===size?null:$('#dod').getBoundingClientRect(),low=q&&$('#cr').getBoundingClientRect().bottom;
   if(low&&q.width){barFor=size;barLow=low;padLeft=(q.left-X.H*.13)/X.W*2-1}
   const open=1-2*(barLow+6)/X.H,roof=Math.atan(open*LENS/lens*.975);
   // 보스가 카메라 쪽으로 넘어오면 보스 발보다 영웅을 먼저 지킨다
   const front=clamp(dz+.8,.55,2.3),slope=.32,near=6*k,side=(Math.abs(dx)*.45+1.1)/(LENS*cam.aspect*.76);
   // 화면이 낮으면 막대가 차지하는 몫이 커서 조금 더 물러날 수 있게 한다
   const most=11.4*Math.max(1,k)*clamp(.74/open,1,1.13);let z=near,hi=most;
   const fits=z=>{
    const h=slope*z,tilt=Math.atan2(h,z-front)-LOW,pull=(lens-1)*Math.hypot(z,h);
    return pts.every(([y,at])=>at>most-3||z-at>2&&Math.atan2(y-h-pull*Math.sin(tilt),z-at+pull*Math.cos(tilt))+tilt<roof)
   };
   if(!fits(z)){for(let i=0;i<12;i++){const mid=(z+hi)/2;if(fits(mid))hi=mid;else z=mid}z=hi}
   z=Math.max(z,Math.min(side,13*k),front+2.6);
   // 물러날 때는 바로, 다가갈 때는 천천히
   b.far=snap||!b.far?z:b.far+(z-b.far)*(1-Math.exp(-dt*(z>b.far?26:.9)));
   z=b.far+G.zoom*1.3+(m.st=='ult'?1.6:0);followZ=z;
   // 보스가 왼쪽에 있어도 영웅이 오른손 단추 밑으로 밀려가지 않게 한다
   aim(p.x+Math.max(dx*.45,-padLeft*z*LENS*cam.aspect),slope*z,p.z+z,p.z+front);
   kp=kl=z>camP.z-p.z+.15?18:10;
   // 등장 연출이 끝나기 전에 싸울 자리로 물러난다
   if(G.mode=='intro'){
    const u=clamp((introTime-1.1)/.95,0,1),a=1-u*u*(3-2*u);
    kp=kl=10-6*a;
    want.lerp(ta.set(b.pos.x+1,2.45,b.pos.z+11.2),a);
    wl.lerp(ta.set(b.pos.x,2.55,b.pos.z),a)
   }
  }else{
   const p=m.pos,q=G.lw;
   const x=p.x+(wl.x-p.x)*.7,k=m.h/1.66,far=G.zoom*1.3+(m.st=='ult'?1.6:0);
   // 뒤에서 오는 적이 많으면 발 아래를 더 보여 준다
   const front=1.4+clamp((wl.z-p.z+1-1.3*q)*.8,0,1.2),slope=.7+.1*q,z=(5.65-.2*q)*k+far+(front-1.4)*.55;
   aim(x,slope*z+m.y*.25,p.z+z,p.z+front)
  }
 }
 // 화면을 돌릴 때는 이전 구도에서 날아오지 않는다
 if(snap){camP.copy(want);look.copy(wl)}
 else{camP.lerp(want,1-Math.exp(-kp*dt));look.lerp(wl,1-Math.exp(-kl*dt))}
 // 뒤로 피할 때 카메라가 늦게 따라와 예고가 잘리지 않게 한다
 if(followZ&&G.mode=='fight'){
  const follow=Math.max(0,m.pos.z+followZ-camP.z-.32);
  camP.z+=follow;look.z+=follow
 }
 if(shift){
  if(!cam.view?.enabled||cam.view.fullWidth!==X.W||cam.view.offsetX!==X.W*shift||cam.view.offsetY!==-X.H*drop||cam.view.fullHeight!==X.H)cam.setViewOffset(X.W,X.H,X.W*shift,-X.H*drop,X.W,X.H)
 }
 else if(cam.view?.enabled)cam.clearViewOffset();
 G.fk=Math.max(0,G.fk-dt*5);const fv=46*(1-.07*G.fk*G.fk);if(Math.abs(cam.fov-fv)>.02){cam.fov=fv;cam.updateProjectionMatrix()}
 const s=calm.on?0:G.shake*G.shake*.4,t=G.t*47;cam.position.copy(camP);cam.position.x+=Math.sin(t)*s;cam.position.y+=Math.sin(t*1.3+1)*s;if(G.thud){G.thT+=dt;cam.position.y-=G.thud*.34*Math.exp(-G.thT*8)*Math.sin(Math.min(G.thT*26,60));if(G.thT>.7)G.thud=0}cam.lookAt(look);cam.rotation.z+=Math.sin(t*.9)*s*.05;
 if(cam.zoom!==1||lens!==1){
  const zoom=snap||!X.wide||!b?lens:cam.zoom+(lens-cam.zoom)*(1-Math.exp(-6*dt));
  cam.zoom=Math.abs(zoom-lens)<.001?lens:zoom;
  const pull=(cam.zoom-1)*(m?ta.copy(camP).sub(m.pos).length():11.05);
  cam.position.addScaledVector(ta.copy(camP).sub(look).normalize(),pull);
  cam.near=.1+pull;cam.updateProjectionMatrix()
 }
 fx.cam=cam.position;if(!snap)fx.stones.update(dt,cam,m,b)}
let last=performance.now(),slowN=0,frames=0;
function frame(n){requestAnimationFrame(frame);if(window.__hold||G.mode=='load')return;const r=(n-last)/1000;last=n;step(Math.min(.04,r));arrangeText();rn.render(scene,cam);if(r>.024&&r<.2)slowN++;if(++frames>50){if(slowN>18){if(PR>1.3){PR=Math.max(1.3,PR-.35);rn.setPixelRatio(PR);size()}else if(world.sun.castShadow)world.sun.castShadow=false;else if(PR>1){PR=1;rn.setPixelRatio(1);size()}}slowN=frames=0}}
// ---------- 손 ----------
const held=new Map();
const press=(el,d,u)=>{
 el.addEventListener('pointerdown',e=>{
  e.preventDefault();if(held.has(el))return;
  held.set(el,e.pointerId);el.setPointerCapture(e.pointerId);el.classList.add('dn');d()
 });
 for(const n of ['pointerup','pointercancel','lostpointercapture'])el.addEventListener(n,e=>{
  if(held.get(el)!==e.pointerId)return;
  held.delete(el);el.classList.remove('dn');u?.()
 })
};
press($('#atk'),()=>{inp.atk=true;inp.atkT=G.t},()=>{inp.atk=false});press($('#dod'),dodge);press($('#s1'),()=>skill(0));press($('#s2'),()=>skill(1));press($('#ult'),()=>skill(2));
const pad=$('#pad'),stick=$('#stick');let pid=null,ox=0,oy=0;const loc=e=>X.pt(e.clientX,e.clientY);
pad.addEventListener('pointerdown',e=>{if(pid!==null)return;pid=e.pointerId;pad.setPointerCapture(pid);[ox,oy]=loc(e);stick.style.left=ox+'px';stick.style.top=oy+'px';stick.classList.add('on')});
pad.addEventListener('pointermove',e=>{if(e.pointerId!==pid)return;const[a,b]=loc(e);let x=(a-ox)/46,y=(b-oy)/46;const l=Math.hypot(x,y);if(l>.15&&stick.classList.contains('new')){stick.classList.remove('new');LS.set('walked',true)}
 if(l>1){x/=l;y/=l;if(l>1.6){ox=a-x*46*1.6;oy=b-y*46*1.6;stick.style.left=ox+'px';stick.style.top=oy+'px'}}inp.x=x;inp.y=y;stick.firstElementChild.style.transform=`translate(${x*34}px,${y*34}px)`});
const off=()=>{pid=null;inp.x=inp.y=0;stick.classList.remove('on');stick.firstElementChild.style.transform=''};for(const n of['pointerup','pointercancel','lostpointercapture'])pad.addEventListener(n,e=>{if(e.pointerId===pid)off()});
function release(){
 if(pid!==null&&pad.hasPointerCapture(pid))pad.releasePointerCapture(pid);
 off();inp.atk=false;inp.atkT=-9;
 for(const [el,id] of held){
  if(el.hasPointerCapture(id))el.releasePointerCapture(id);
  el.classList.remove('dn')
 }
 held.clear();for(const k in keys)keys[k]=0
}
document.addEventListener('visibilitychange',()=>{release();if(document.hidden){S.pause();if(!$('#ui').hidden)pause(true)}else S.resume()});
const keys={},kd=()=>{inp.x=(keys.KeyD||keys.ArrowRight?1:0)-(keys.KeyA||keys.ArrowLeft?1:0);inp.y=(keys.KeyS||keys.ArrowDown?1:0)-(keys.KeyW||keys.ArrowUp?1:0);const l=Math.hypot(inp.x,inp.y);if(l>1){inp.x/=l;inp.y/=l}};
addEventListener('keydown',e=>{if(e.repeat||!X.me||G.mode=='demo'||e.target.tagName=='INPUT')return;keys[e.code]=1;kd();const c=e.code;if(c=='KeyJ'||c=='Space'){e.preventDefault();inp.atk=true;inp.atkT=G.t}if(c=='KeyL'||c=='ShiftLeft')dodge();if(c=='KeyU'||c=='Digit1')skill(0);if(c=='KeyI'||c=='Digit2')skill(1);if(c=='KeyO'||c=='Digit3')skill(2);if(c=='Escape')pause(!G.pause)});addEventListener('keyup',e=>{keys[e.code]=0;if(X.me)kd();if(e.code=='KeyJ'||e.code=='Space')inp.atk=false});
addEventListener('contextmenu',e=>e.preventDefault());for(const n of['gesturestart','dblclick'])document.addEventListener(n,e=>e.preventDefault());
view(changed=>{
 size();if(!changed)return;
 release();
 if(G.mode!='load'){world?.frameLight();camera(0,true);cam.updateMatrixWorld()}
 resizeText();fitCut()
});
initMenu({begin,title,choose,pause,setStage,demo});
// 불러오는 동안 모든 스킬과 졸개, 보스를 한 번씩 꺼내 그림과 셰이더를 미리 만든다. 놀이 중에 처음 나올 때 멈칫하지 않게
let hot=false,hot0=false;async function warm(st){const done=new Set,ready=()=>{scene.traverse(o=>{for(const m of[].concat(o.material||[]))if(m.map&&!done.has(m.map)){done.add(m.map);if(m.map.image)rn.initTexture(m.map)}});rn.compile(scene,cam)},wait=()=>new Promise(r=>setTimeout(r));
 fx.stones.warm(world.mesh('gate'),rn);
 // 다른 필살기를 골랐어도 기본 망치의 두 재질 조합을 미리 준비한다.
 if(!hot){const g=bigHammer();scene.add(g);try{ready()}finally{scene.remove(g)}}
 // 첫 준비 화면에서만 같은 재질의 돌조각으로 바위와 껍데기의 그림자도 미리 그린다.
 fx.rock.castShadow=!hot;
 warmingMask=!hot;
 try{for(const k of hot?[TEAM[0]]:TEAM){begin(k);G.zone=9;G.phase='fight';G.wave=0;st.kinds.forEach((q,i)=>X.foes.push(new Mob(i-2.5,-4-i%2,q,1)));if(k=='gaon'){const b=X.boss=st.boss();b.pts();ready();b.gone();X.boss=null}st.warm?.();hazWarm();ready();
  for(const i of hot?[0]:[0,1,2,3,4,5].flatMap(i=>[i,i,i]).concat('u')){G.ult=1;const q=X.me.sl[0];if(i!='u'){if(q.id!=i){q.id=i;q.i=q.win=0}q.cd=0}skill(i=='u'?2:0);for(let n=0;n<(i=='u'?90:16);n++){step(1/30);if(n%6==3)ready()}await wait()}rn.render(scene,cam)}hot=true}catch(e){console.warn('미리 준비',e)}
 warmingMask=false;
 fx.rock.castShadow=false;
 clearAll();fx.wipe();
 // 지운 돌조각은 다음 그리기까지 그림판에 남는다. 준비 화면 뒤에서 한 번 그려 첫 화면에 비치지 않게 한다.
 rn.render(scene,cam)}
try{await load(TEAM);for(const k of TEAM)mkHero(k);const q=+new URLSearchParams(location.search).get('s');await setStage(q>=1&&q<=10?q:1);title('gaon')}catch(e){$('#load').hidden=false;$('#load b').textContent='그림을 받지 못했어요. 새로고침해 주세요';console.error(e)}
window.__g={demo,cx,dir:gdir,G,X,heroes,inp,dodge,skill,scene,rn,cam,fx,get world(){return world},get ST(){return ST},setStage,ENV,step,begin,title,bossIn,render:()=>{arrangeText();rn.render(scene,cam)},get me(){return X.me},get boss(){return X.boss},get foes(){return X.foes}};
requestAnimationFrame(frame);
