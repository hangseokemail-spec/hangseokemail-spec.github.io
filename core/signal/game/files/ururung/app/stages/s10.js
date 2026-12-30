// 10번 스테이지 「그믐달 마루」: 억새 산길 → 별바다 위 달빛 발판 → 달 제단. 내가 친 자리를 달그림자가 한 번 더 친다
import * as THREE from 'three';import {coverHero} from '../fx.js';
import {G,X,V,rnd,clamp,smooth,dirTo,fwd,angd,calm} from '../state.js';import {S} from '../sound.js';import {cx,hw,lim,BC,BR} from '../level.js';import {say,shout,num,boom,hurt,shake,hit} from '../combat.js';import {reg,aiming,mkDrop} from '../mobs.js';import {hop,dash,gun,leap,swipe} from '../brains.js';import {lateRun} from '../boss.js';import {ooze,danger} from '../hazards.js';
import * as SH from './s10shadow.js';import {Boss} from './s10boss.js';
// ---------- 도우미 ----------
const part=(f,n)=>{let r;X.M[f].scene.updateMatrixWorld(true);X.M[f].scene.getObjectByName(n).traverse(o=>{if(o.isMesh)r=o});return r};
const paint=(l,o)=>{const p=[],n=[],c=[],k=new THREE.Color;for(const[g,col]of l){const q=g.index?g.toNonIndexed():g;p.push(...q.attributes.position.array);n.push(...q.attributes.normal.array);k.set(col);for(let i=0;i<q.attributes.position.count;i++)c.push(k.r,k.g,k.b)}const g=new THREE.BufferGeometry();for(const[a,v]of[['position',p],['normal',n],['color',c]])g.setAttribute(a,new THREE.Float32BufferAttribute(v,3));return new THREE.Mesh(g,new THREE.MeshLambertMaterial({vertexColors:true,...o}))};
const last={};const clink=(k,f)=>{if(performance.now()-(last[k]||0)>120){last[k]=performance.now();f()}}; // 겉면에 어울리는 맞는 소리. 겹치면 하나만
// ---------- 졸개 ----------
// 뛰거나 도는 동안 맞거나 떠오르면 공격과 예고를 함께 거둔다
const halt=(m,st)=>{if(m.w)m.w0=m.w;if(!m.on||m.st==st&&(m.dz>0||m.y>.05)){for(const e of m.w0||[])e.kill=1;m.w0=null;if(m.on){m.st='go';m.t=.8}}else if(m.st!=st&&!m.w)m.w0=null};
// 별베개: 하늘로 튀어 올랐다가 별똥별처럼 떨어진다. 떨어진 뒤에는 잠깐 버둥거린다
const starLeap=leap({far:6.5,T:.8,air:.62,h:0,r:1.55,rest:1.25,on(m){X.fx.burst(V(m.pos.x,.5,m.pos.z),12,['#ffe07a','#ffffff','#8fc4ff'],{sp:7,size:.36});S.seed(m.ph*3|0)}});
reg('star',{m:'star',hp:40,cr:[.25,0,.93,-.04],take(m,d){clink('st',()=>S.seed(rnd(0,5)|0));for(let i=0;i<2;i++)X.fx.p(m.pos.x,m.y+.7,m.pos.z,rnd(-2,2),rnd(1,3),rnd(-2,2),.7,.32,'#ffffff',2);return d},
 think(m,dt,d,a){if(m.st=='go'&&m.t<=0&&(d>6.4||aiming()>=4)){m.vy=5.4;m.v.copy(fwd(a,Math.min(4.6,d*1.6)));m.sqv+=4;m.t=rnd(.45,.9);return}starLeap(m,dt,d,a)},
 tick(m,dt){halt(m,'jump');if(!m.on)return;if(m.st=='jump'){const u=clamp(1-m.t/.62,0,1);m.b.position.y+=(u<.45?8.5*(1-(1-u/.45)**2):8.5*(1-((u-.45)/.55)**2))/m.sz;m.b.rotation.z+=u*18;X.fx.p(m.pos.x+rnd(-.2,.2),m.b.position.y*m.sz+.6,m.pos.z,0,0,0,.4,.62,u<.45?'#bcd8ff':'#ffe07a')}else if(m.st=='rest')m.b.rotation.z+=Math.sin(G.t*26)*.24}});
// 달항아리 데굴이: 줄을 따라 구르고 벽에 한 번 튕긴다. 구를 때 치면 도로 굴러가 다른 놈을 친다
const RL=12;
const path=(p,dir)=>{const a=p.clone(),s=[];a.y=0;let d=dir,left=RL,b=0;while(left>0&&b<2){const f=fwd(d,.25),q=a.clone(),t=V();let l=0;while(l<left){q.add(f);l+=.25;if(lim(t.copy(q),.55)){if(l>=left)break;const side=Math.abs(t.x-q.x)>Math.abs(t.z-q.z);q.copy(t);s.push([a.clone(),d,Math.max(.4,l)]);d=side?-d:Math.PI-d;break}}if(l>=left){s.push([a.clone(),d,l]);return s}left-=l;a.copy(q);b++}return s};
reg('mjar',{m:'mjar',hp:60,cr:[.24,.0,.97,-.02],r:.56,
 take(m,d,yaw,kb,up){clink('jr',()=>S.jar());if(m.st=='roll'&&!m.ret){m.ret=.85;m.ry=yaw;m.st='go';m.t=1.9;m.open=1.6;m.hs=new Set([m]);G.reflect++;num(V(m.pos.x,2,m.pos.z),'뒤로 휙!','#7ff5ea',1.35);X.fx.star(V(m.pos.x,.8,m.pos.z),2.6,'#7ff5ea',.18);return d*.7}return d},
 think(m,dt,d,a){if(m.ret)return;if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*7);if(m.t>.3&&d>3.4)m.v.lerp(fwd(a,2.2),Math.min(1,dt*4));if(m.t<=0){if(d<9&&aiming()<4){m.st='aim';m.t=.95;m.seg=path(m.pos,a);m.dir=a;m.w=m.seg.flatMap(([p,y,l])=>X.fx.warn('line',p,y,1.35,l,.95))}else m.t=.4}}
  else if(m.st=='aim'){m.yaw=m.dir;m.sqv-=dt*8;m.v.multiplyScalar(.8);if(m.t<=0){m.w=null;m.st='roll';m.si=0;m.sl=0;m.pos.copy(m.seg[0][0]);S.rock(0)}}
  else{const[p,y,l]=m.seg[m.si];m.sl+=dt*12.5;m.yaw=y;m.v.set(0,0,0);m.pos.copy(p).add(fwd(y,Math.min(l,m.sl)));if(Math.random()<.4)X.fx.dust(m.pos,1,.2);if(d<.98)hurt(m.pos);if(m.st!='roll')return;if(m.sl>=l){m.sl=0;if(++m.si>=m.seg.length){m.st='go';m.t=1.7*rnd(.85,1.15);m.open=.9;m.seg=null}else{S.jar();shake(.12);X.fx.ring(m.pos,1.6,'#ffffff',.25)}}}},
 tick(m,dt){if(m.on&&m.st=='roll'&&(m.dz>0||m.y>.05)&&!m.ret){m.st='go';m.t=.8;m.seg=null}
  if(m.ret>0&&m.on){m.ret-=dt;const v=fwd(m.ry,13*dt);m.pos.add(v);if(lim(m.pos,m.r))m.ret=0;for(const f of X.foes)if(f.on&&f.sz&&!m.hs.has(f)&&f.pos.distanceTo(m.pos)<m.r+f.r+.15){m.hs.add(f);hit(f,16,{up:7,kb:5,color:'#7ff5ea',size:1.7,from:m.pos.clone().sub(v),stopMs:30})}if(m.ret<=0){m.ret=0;m.hs=null}}
  // 몸이 앞으로 데굴데굴
  const on=m.on&&(m.st=='roll'||m.ret);if(on){m.ra=(m.ra||0)+dt*(m.ret?-19:19);m.b.rotation.order='YXZ';m.b.rotation.x=m.ra;const c=Math.cos(m.ra),s=Math.sin(m.ra);m.b.position.y+=.47-.47*c;m.b.position.z=-.47*s;m.g.rotation.y=m.yaw}else if(m.ra){m.ra=0}}});
// 달맞이꽃: 발밑에서 단물이 스며 나온다. 주황으로 알린 뒤 풀빛 웅덩이. 땅속으로 자리를 옮긴다
reg('primrose',{m:'primrose',hp:52,cr:[.23,-.02,1.0,.06],take(m,d){clink('pr',()=>S.pop(4));X.fx.p(m.pos.x,m.y+.9,m.pos.z,rnd(-2,2),rnd(2,4),rnd(-2,2),.9,.34,'#ffd838',4);return m.st=='dig'?false:d},
 think(m,dt,d,a){m.v.multiplyScalar(.85);if(m.st!='dig')m.yaw+=angd(a,m.yaw)*Math.min(1,dt*6);
  if(m.st=='go'&&m.t<=0){if(m.sh&&d<8.5&&!danger(X.me.pos,2)&&aiming()<4){m.sh=0;m.st='aim';m.t=.55;{const h=ooze(X.me.pos,{r:1.55*Math.min(1.1,m.sz),T:1,life:2.6,col:'#b8ec5a'}),f=h.run;let t=0;h.run=dt=>{if(!m.on||t<1&&(m.dz>0||m.y>.05)){h.kill();return true}t+=dt;return f(dt)}}}else{m.st='dig';m.t=.75;m.fr=m.pos.clone();const q=d>5.5?a+rnd(-.5,.5):a+Math.PI*.6*(Math.random()<.5?1:-1);m.to=m.pos.clone().add(fwd(q,rnd(2.2,3.6)));lim(m.to,m.r+.2);S.heap?.()}}
  else if(m.st=='aim'){m.sqv+=dt*13;if(m.t<=0){m.st='go';m.t=1.5*rnd(.85,1.15);m.open=.7;m.sqv-=7}}
  else if(m.st=='dig'){const u=1-m.t/.75;m.pos.lerpVectors(m.fr,m.to,clamp((u-.25)/.5,0,1));if(Math.random()<.6)X.fx.dust(m.pos,2,.3);if(m.t<=0){m.st='go';m.t=rnd(.35,.7);m.sh=1;m.sqv+=9}}},
 tick(m){if(!m.on)return;if(m.st=='dig'&&(m.dz>0||m.y>.05)){m.st='go';m.t=.5;m.sh=1}if(m.st=='dig'){const u=clamp(1-m.t/.75,0,1),k=Math.max(0,Math.sin(u*Math.PI)*1.5-.25);m.b.position.y-=k*.95;m.b.rotation.y=u*9}else m.b.rotation.y=0;m.b.rotation.z+=Math.sin(G.t*2.2+m.ph)*.07}});
// 향로 해태: 앞이 단단하다. 입에서 옅은 푸른 불을 부채꼴로 쓸며 뿜고, 다 뿜고 나면 빈틈
reg('haetae',{m:'haetae',hp:145,heavy:1,cr:[.27,0,.99,-.06],guard:(m,from,big,up)=>m.st!='rest'&&!big&&up<7&&Math.abs(angd(dirTo(m.pos,from),m.yaw))<1.1,take(m,d){clink('ht',()=>S.jar());return d},
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*2.4);if(d>3)m.v.lerp(fwd(m.yaw,1.9),Math.min(1,dt*4));if(m.t<=0){if(d<5&&aiming()<4){m.st='aim';m.dir=a;m.t=1.1;m.w=X.fx.warn('fan',m.pos.clone(),a,4.8,0,1.1);S.warn()}else m.t=.3}}
  else if(m.st=='aim'){m.yaw=m.dir;m.sqv-=dt*7;m.v.multiplyScalar(.8);const c=V(m.pos.x,.7*m.sz,m.pos.z).add(fwd(m.dir,.5*m.sz));if(Math.random()<.6)X.fx.p(c.x+rnd(-.5,.5),c.y+rnd(-.4,.4),c.z+rnd(-.5,.5),0,0,0,.25,.35,'#9fe8ff');if(m.t<=0){m.w=null;m.st='fire';m.t=1;m.fl=Math.random()<.5?1:-1;S.fire(1)}}
  else if(m.st=='fire'){m.v.set(0,0,0);const u=1-m.t,q=m.dir+(-.68+1.36*u)*m.fl;m.yaw=q;const o=V(m.pos.x,.62*m.sz,m.pos.z).add(fwd(q,.55*m.sz));for(let i=0;i<3;i++){const y=q+rnd(-.16,.16),s=rnd(9,13);X.fx.p(o.x,o.y,o.z,Math.sin(y)*s,rnd(-.6,1),Math.cos(y)*s,rnd(.35,.5),rnd(.7,1.15),['#5fd0ff','#c8f4ff','#7f9fff'][i],-2,1.6)}if(d<4.7&&Math.abs(angd(a,q))<.33)hurt(m.pos);if(!m.on)return;if(m.t<=0){m.st='rest';m.t=m.open=1.6;m.sqv-=9;S.whoosh()}}
  else if(m.t<=0){m.st='go';m.t=.7*rnd(.8,1.3)}},
 tick(m){if(m.on&&(m.st=='fire'||m.st=='aim')&&m.y>.05){m.unwarn();m.st='go';m.t=1}}});
// ---------- 옛 졸개: 마지막 싸움터에 한 무리씩 다시 나온다. 수정이 다시 홀렸다 ----------
// 이름을 따로 둔다. 같은 이름을 쓰면 앞 스테이지의 졸개가 바뀐다
const old=(k,m,d)=>reg('o_'+k,{m,...d});
old('mob','mob',{hp:32,tint:'#c4a8a0',cr:[.28,.26,.72,.05],think:hop({reach:2.4,r:1.45,T:.82,rest:1.1})});
old('rabbit','rabbit',{hp:40,tint:'#ffffff',cr:[.24,.3,.62,-.12],think:(()=>{const f=leap({far:5,T:.85,air:.4,h:0,r:1.6,rest:.8});return(m,dt,d,a)=>f(m,dt,d,a)})(),tick(m){halt(m,'jump');if(m.on&&m.st=='jump')m.b.position.y+=Math.sin(clamp(1-m.t/.4,0,1)*Math.PI)*2.2/m.sz}});
old('ember','ember',{hp:38,tint:'#ffffff',cr:[.26,0,.86,-.06],think:gun({n:3,gap:.34,T:.85,rest:2.1})});
old('crab','crab',{hp:64,tint:'#ffffff',cr:[.26,0,.86,-.1],guard:(m,from,big,up)=>m.st!='aim'&&!(m.open>0)&&!big&&up<7&&Math.abs(angd(dirTo(m.pos,from),m.yaw))<.9,think:swipe({reach:2.6,r:2.7,T:.95,rest:1.4,sp:2.6})});
old('gob','gob',{hp:46,tint:'#ffffff',cr:[.24,-.2,.6,-.16],think:swipe({reach:2.2,r:2.2,T:.82,rest:1.1,sp:3.6})});
old('cat','cat',{hp:42,tint:'#ffffff',cr:[.22,0,.6,-.3],think:dash({reach:7,len:7,w:1.4,T:.85,sp:16,rest:1.5}),tick(m){if(!m.on)m.st='calm'}});
old('sheep','sheep',{hp:46,tint:'#ffffff',fly:.7,cr:[.24,0,.9,-.1],think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*4);m.v.lerp(fwd(a+Math.sin(G.t*.7+m.ph)*1.2,d>2.4?3.3:.4),Math.min(1,dt*3));if(m.t<=0)if(d<2.6&&aiming()<4){m.st='aim';m.t=.95;m.at=m.pos.clone().setY(0);m.w=X.fx.warn('circle',m.at.clone(),0,2,0,.95)}else m.t=.25}else if(m.st=='aim'){m.v.multiplyScalar(.8);if(m.t<=0){m.w=null;m.st='go';m.t=1.5;m.open=.6;S.shoot();X.fx.ring(m.at,2.3,'#fff27a',.3);for(let i=0;i<3;i++)X.fx.bolt(m.at.clone().add(fwd(i*2.09+m.ph,1.2)),1.6,'#fff27a',.2);if(X.me.pos.distanceTo(m.at)<2.2)hurt(m.at)}}},tick(m){if(m.on){m.b.rotation.x*=.3;m.b.position.y+=Math.sin(G.t*2+m.ph)*.1}}});
// ---------- 장소 ----------
const GAP=[68,80],PADS=[[69.3,-.35],[71.7,.4],[74.1,-.4],[76.5,.4],[78.8,-.25]],SIDE=[[72.4,-2.9],[75.4,2.9]],PR=1.5,ROLL=[109,122];
// 끝 두 곳 모두 같은 돌 재질로 한 번에 그린다. 위쪽은 길 안에 두고, 아래로 갈수록 어둡게 깎는다.
function brokenEdges(W){
 const pos=[],uv=[],col=[],ix=[];
 for(const end of GAP){
  const s=end==GAP[0]?1:-1,c=W.chunks.find(q=>q.u==(s>0?end-12:end));
  const terrain=c.g.children.slice(0,3),[floor,left,right]=terrain.map(m=>m.geometry.attributes);
  // level.js의 길과 양옆은 한 줄에 꼭짓점이 일곱 개다. 들머리의 넓은 둔덕도 끝으로 가며 벼랑으로 내린다.
  const row=k=>(s>0?12-k:k)*7,w=hw(-end)-.5;
  const widths=[-.12,.02,.22,.41,.76,1.1,1.5],heights=[-.03,0,-.55,-1.6,-3.8,-7,-10];
  for(let k=1;k<4;k++){
   const z=-end+s*k,t=smooth(4,2,k),x=cx(z);
   for(const [a,sd] of [[left,-1],[right,1]])for(let j=0;j<7;j++){
    const i=row(k)+j,p=a.position;
    p.setXYZ(i,p.getX(i)*(1-t)+(x+sd*(w+widths[j]))*t,p.getY(i)*(1-t)+heights[j]*t,z);
    a.uv.setXY(i,p.getX(i)/5.5,(z+s*p.getY(i))/5.5);
   }
   for(let j=0;j<7;j++){
    const i=row(k)+j,p=floor.position,xx=p.getX(i)*(1-t)+(x+w*(j-3)/3)*t;
    p.setX(i,xx);floor.uv.setX(i,xx/5.5);if(!j||j==6)floor.color.setW(i,t);
   }
  }
  const lip=s>0?[-.52,-.29,-.32,.04,-.13,.17,.08,-.16,.12,.03,-.24,-.14,-.46]
               :[-.44,-.18,.04,-.19,.09,-.08,.18,.11,-.16,-.03,-.32,-.21,-.54];
  // 길의 끝 줄과 돌 윗면은 같은 선을 쓴다. 돌 쪽만 한 칸마다 중점을 더해 깨진 모양을 낸다.
  const seam=[.79,.61,.46,.39,.52,.56,.76].map((back,j)=>{
   const i=row(0)+j,z=-end+s*back,x=cx(z)+w*(j-3)/3;
   floor.position.setXYZ(i,x,.02,z);floor.uv.setXY(i,x/5.5,z/5.5);floor.color.setW(i,1);
   return V().fromBufferAttribute(floor.position,i)
  });
  for(let j=0;j<lip.length;j++){
   const f=j/6-1,r=Math.sin(j*8.7+end),v=Math.sin(j*3.7+end),d=lip[j];
   const start=seam[j>>1].clone();if(j%2)start.lerp(seam[(j>>1)+1],.5);
   // 틈 쪽 거리, 높이, 옆으로 벌어지는 폭, 밝기
   const edge=[[0,.02,0,.74],[d,.01,0,.76],[d+.09+.03*r,-.14+.04*v,.01,.86],[d-.08+.12*v,-.78+.24*r,.16,.53],[d+.18*r,-2.2+.58*v,.38,.36],[d-.38+.25*v,-5+.6*r,.75,.21],[d-.6,-10,1.3,.1]];
   for(let h=0;h<edge.length;h++){
    const [q,y,b,k]=edge[h],z=h?-end-s*q:start.z,x=h?cx(z)+(w+b)*f:start.x,a=k*(1+.09*r);
    pos.push(x,y,z);uv.push(x/5.5,(z+s*y)/5.5);col.push(a*.93,a,a*1.09,1);
    if(!j||j==lip.length-1){const side=j?right:left,i=row(0)+h;side.position.setXYZ(i,x,y,z);side.uv.setXY(i,x/5.5,(z+s*y)/5.5)}
    if(j&&h){const i=pos.length/3-1,p=i-edge.length;if(s>0)ix.push(p-1,i-1,p,p,i-1,i);else ix.push(p-1,p,i-1,p,i,i-1)}
   }
  }
  for(const m of terrain)m.geometry.computeVertexNormals();
 }
 const g=new THREE.BufferGeometry();for(const [k,a,n] of [['position',pos,3],['uv',uv,2],['color',col,4]])g.setAttribute(k,new THREE.Float32BufferAttribute(a,n));
 g.setIndex(ix);g.computeVertexNormals();const m=new THREE.Mesh(g,W.mt.b.side);m.receiveShadow=true;W.add(GAP[0],m)
}
export const SEA='float h(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}float fb(vec2 p){return n(p)*.55+n(p*2.1+7.)*.28+n(p*4.3+3.)*.17;}float st(vec2 p,float k,float t){vec2 i=floor(p),f=fract(p)-.5;float r=h(i);vec2 o=(vec2(h(i+3.),h(i+9.))-.5)*.7;float d=length(f-o);return step(k,r)*smoothstep(.13*(r-k)/(1.-k)+.05,.0,d)*(.65+.35*sin(t*2.+r*60.));}';
let boul=[],bT=0,pf=0,mv=0;const wind={value:0};
const reed=()=>{const l=[];for(let i=0;i<9;i++){const a=i*2.4,r=.10+.04*(i%3),h=.75+.3*((i*7)%5)/5,g=new THREE.PlaneGeometry(.055,h,1,3).translate(0,h/2,0),p=g.attributes.position;for(let k=0;k<p.count;k++){const y=p.getY(k);p.setX(k,p.getX(k)*(1-y/h*.8));p.setZ(k,y*y*.32)}g.rotateY(a).translate(Math.sin(a)*r,0,Math.cos(a)*r);g.computeVertexNormals();l.push([g,['#5f8f94','#7fb0ac','#4d7a88'][i%3]])}for(let i=0;i<5;i++){const a=i*1.257+.4,h=1.15+.13*(i%3),g=new THREE.ConeGeometry(.075,.52,4,2).scale(1,1,.55).rotateX(.42).translate(0,h,.24),s=new THREE.PlaneGeometry(.025,h).translate(0,h/2,0).rotateX(.1);l.push([g.rotateY(a),['#fffaf0','#e6ecf8','#f6e8d2'][i%3]],[s.rotateY(a),'#9fb8b4'])}
 const m=paint(l,{side:THREE.DoubleSide,emissive:0x5a6a90,emissiveIntensity:.35});m.material.onBeforeCompile=s=>{s.uniforms.wd=wind;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nuniform float wd;').replace('#include <project_vertex>','vec4 mvPosition=vec4(transformed,1.);\n#ifdef USE_INSTANCING\nmvPosition=instanceMatrix*mvPosition;\n#endif\nmvPosition.x+=sin(wd*1.7+mvPosition.z*.5+mvPosition.x*.3)*.16*position.y*position.y;mvPosition=modelViewMatrix*mvPosition;gl_Position=projectionMatrix*mvPosition;')};return m};
const lam=(m,o)=>{const q=m.clone();q.material=new THREE.MeshLambertMaterial({map:m.material.map,...o});m.updateWorldMatrix(true,false);q.matrixAutoUpdate=false;q.matrix.copy(m.matrixWorld);return q};
// 달 바위: 구덩이가 파인 동그란 달
const moonRock=()=>{const g=new THREE.SphereGeometry(1,44,30),p=g.attributes.position,c=[],v=V(),H=[[.3,.8,.5,.42],[-.7,.2,.6,.36],[.6,-.5,.6,.4],[-.2,-.7,-.7,.45],[.9,.3,-.3,.34],[-.6,.6,-.6,.4],[0,.1,1,.26],[-.9,-.4,0,.3]].map(([x,y,z,r])=>[V(x,y,z).normalize(),r]);for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).normalize();let d=1+.02*Math.sin(v.x*9)*Math.sin(v.y*8+v.z*5),k=1;for(const[h,r]of H){const q=v.distanceTo(h)/r;if(q<1.15){d-=q<.85?.075:.075-.115*Math.min(1,(q-.85)/.15)*(q<1?1:1-(q-1)/.15);k=q<.85?.56:1.06}}p.setXYZ(i,v.x*d,v.y*d,v.z*d);c.push(.80*k,.74*k,.56*k+.02)}g.setAttribute('color',new THREE.Float32BufferAttribute(c,3));g.computeVertexNormals();return new THREE.Mesh(g,new THREE.MeshLambertMaterial({vertexColors:true,emissive:0x6a5a34,emissiveIntensity:.25}))};
// 구운 빛: 소품 그늘과 석등 빛을 한 장에 담아 바닥에 곱한다. 소품 자리를 옮기면 dev/s10-3d/light.py 로 다시 굽는다
const LM={v:{value:null},on:{value:0}},lit=m=>{m.onBeforeCompile=s=>{s.uniforms.lm=LM.v;s.uniforms.lo=LM.on;s.vertexShader=s.vertexShader.replace('#include <common>','#include <common>\nvarying vec3 wl;').replace('#include <begin_vertex>','#include <begin_vertex>\nwl=(modelMatrix*vec4(position,1.)).xyz;');s.fragmentShader=s.fragmentShader.replace('#include <common>','#include <common>\nvarying vec3 wl;uniform sampler2D lm;uniform float lo;').replace('#include <map_fragment>','#include <map_fragment>\nif(lo>.5)diffuseColor.rgb*=texture2D(lm,vec2(wl.x/28.+.5,(wl.z+190.)/205.)).rgb*2.;')};m.customProgramCacheKey=()=>'lit10';m.needsUpdate=true};
let mrk;
// 저절로 나오는 피할 것의 모양: 별똥별과 구르는 달
const shoot5=()=>{const h=new THREE.Shape();for(let i=0;i<10;i++){const a=i*.6283,k=i%2?.42:.85;h[i?'lineTo':'moveTo'](Math.sin(a)*k,Math.cos(a)*k)}return new THREE.ExtrudeGeometry(h,{depth:.22,bevelSize:.12,bevelThickness:.12,bevelSegments:2}).translate(0,0,-.11)};let s5,s5m,rk0;
const FALL=['fall',{gap:4.6,r:1.4,col:'#ffd84a',look:()=>new THREE.Mesh(s5||=shoot5(),s5m||=new THREE.MeshLambertMaterial({color:0xffcf3a,emissive:0x9a6a10}))}],ROLLM=['roll',{gap:6.4,w:1.9,sp:8,col:'#f2ead0',look:()=>(rk0||=moonRock()).clone()}],OOZ=['ooze',{gap:5.5,r:1.5,life:3,col:'#b8ec5a'}];
export const FR=[['우르소리',3.2],['하얀깃',3.1],['쇠먹이',3.4],['여덟발이',3.1],['뚝딱이',3.3],['먹실',2.8],['마루',2.9]];
export default{no:10,name:'그믐달 마루',bgm:'bgm10',heapGap:[68,80],files:['star','mjar','primrose','haetae','moonset','fox','mob','rabbit','ember','crab','gob','cat','sheep','jar','gate'],par:300,cap:4,
 curve:u=>2.8*Math.sin(u/18+.6)+.8*Math.sin(u/8.2),door:155.5,spring:149.5,mid:62,springColor:0xcfe0ff,
 zones:[
 {a:13,b:28,w:5.6,n:'억새밭 입구',haz:[FALL],waves:[[['star',4,1,'front']],[['star',5,1,'lanes'],['mjar',1,1.15,'back']],[['mjar',3,1.15,'front'],['star',4,1,'sides']]],hard:[[['star',4,1,'front'],['mjar',1,1.15,'back']],[['mjar',4,1.15,'sides']],[['star',4,1,'ring'],['haetae',1,1.5,'back']]],easy:[[['star',4,1,'front']],[['star',4,1,'lanes']],[['mjar',2,1.15,'front'],['star',3,1,'sides']]]},
 {a:42,b:57,w:6,n:'달맞이 꽃밭',haz:[ROLLM],waves:[[['primrose',3,1.15,'back']],[['primrose',3,1.15,'sides'],['star',4,1,'front']],[['primrose',3,1.2,'back'],['mjar',3,1.15,'front']]],hard:[[['primrose',4,1.15,'ring']],[['mjar',3,1.15,'sides'],['primrose',3,1.15,'back']],[['haetae',1,1.55,'back'],['primrose',3,1.15,'sides'],['star',3,1,'front']]],gift:1},
 {a:89,b:104,w:6,n:'달 제단 앞뜰',haz:[FALL,['ooze',{...OOZ[1],hard:1}]],waves:[[['haetae',1,1.55,'back'],['star',4,1,'front']],[['haetae',2,1.5,'sides'],['mjar',2,1.15,'back']],[['haetae',1,1.6,'back'],['mjar',2,1.15,'sides'],['star',4,1,'front']]],hard:[[['haetae',2,1.5,'sides']],[['haetae',1,1.6,'back'],['primrose',3,1.15,'sides']],[['haetae',2,1.55,'sides'],['mjar',3,1.15,'front']]]},
 {a:126,b:142,w:6.3,n:'모두 다시 한 번',haz:[ROLLM,OOZ],waves:[[['o_mob',5,1,'front'],['o_rabbit',3,1.05,'back']],[['o_ember',3,1.05,'back'],['o_crab',3,1.1,'front']],[['o_gob',4,1.25,'sides'],['o_cat',3,1.15,'back']],[['o_sheep',3,1.15,'ring'],['haetae',1,1.6,'back']]],gift:1}],
 jars:[[7,1],[9,-1],[32,1],[33,-1],[37,1],[60,-1],[62,1],[86,-1],[107,1],[124,-1],[145,1],[152,-1]],
 look:{a:{heap:['#8fa6cc','#6f88b8','#b9cbe6'],floor:'silver',side:'silver',form:'hill',mist:'fire',top:0x141c4e,mid:0x3a4c94,bot:0xa9b4e4,fog:0x5f74b4,sun:0xe6ecff,si:2.9,hs:0xcdd8ff,hg:0x8a94c0,hi:1.95,near:21,far:56,floorTint:new THREE.Color(.94,.96,1.10),sideTint:new THREE.Color(1.0,1.06,1.22)},
  b:{heap:['#7486bc','#5a6ca6','#a9b8e0'],floor:'moon',side:'moon',form:'cliff',mist:'spark',top:0x0b1038,mid:0x232c70,bot:0x7f8ccc,fog:0x2b3678,sun:0xf4f2ff,si:3,hs:0xd4dcff,hg:0x8088b8,hi:1.8,near:22,far:62,floorTint:new THREE.Color(.54,.59,.80),sideTint:new THREE.Color(.70,.76,1.05)}},
 dress(W){for(const k of['a','b'])for(const n of['floor','side'])lit(W.mt[k][n]);if(!LM.v.value)new THREE.TextureLoader().load('assets/t_light10.webp',t=>{t.colorSpace=THREE.NoColorSpace;t.flipY=false;t.needsUpdate=true;LM.v.value=t;LM.on.value=1},undefined,()=>{});const R=reed(),rd=[],ms=[],ca=[],la=[],gl=[],isl=[],P=n=>lam(part('moonset',n));mrk=null;
  // 억새는 산길 양옆을 채운다
  W.rows(-14,61,.95,(i,u,sd,a,b)=>{const w=hw(-u);rd.push({u:u+a*.6,x:cx(-u)+sd*(w+.55+b*.7),y:.08,s:.85+a*.45,r:a*6});rd.push({u:u+b*.6,x:cx(-u)+sd*(w+1.7+a*1.9),y:.55,s:1.05+b*.5,r:b*6})});
  W.rows(4,60,9.5,(i,u,sd,a,b)=>{const w=hw(-u);((i+(sd>0))%2?ms:ca).push({u:u+a*3,x:cx(-u)+sd*(w+1.25+b*.4),y:.05,s:.85+b*.35,r:-sd*(.35+a*.3)})});
  // 별바다 위: 석등이 길을 비추고, 떠 있는 돌섬에 돌탑과 억새가 선다
  for(let u=63,i=0;u<153;u+=7.2,i++)for(const sd of[-1,1]){if(u>GAP[0]-1.5&&u<GAP[1]+1.5)continue;const x=cx(-u)+sd*(hw(-u)-.05);la.push({u,x,y:-.02,s:1,r:i});gl.push([x,1.75,-u])}
  W.rows(60,178,8.5,(i,u,sd,a,b)=>{const v=u+a*4,x=cx(-u)+sd*(hw(-u)+4.2+b*2.6),y=-1.5-a*1.5,s=3.6+b*2;isl.push({u:v,x,y,s:s/3.6,r:a*6});const T=y+.20*s*.5+.1;(i%3?ca:ms).push({u:v,x:x-sd*.3,y:T,s:1.1+a*.5,r:-sd*.4});for(let k=0;k<4;k++)rd.push({u:v+Math.cos(k*1.7+a*6)*s*.33,x:x+Math.sin(k*1.7+a*6)*s*.33,y:T-.05,s:.9+b*.4,r:k})});
  W.round(14,(i,u,x,a,b)=>{if(Math.abs(x-BC.x)<2.6)return;la.push({u,x:x*.985,y:-.02,s:1.25,r:i});gl.push([x*.985,2.2,-u])});
  W.put(R,1.25,rd);W.put(P('mstone'),2.1,ms);W.put(P('cairn'),1.5,ca);W.put(P('lantern'),2.1,la);W.put(P('pad'),.72,isl);W.put(P('moongate'),9.5,[{u:BR-BC.z+1.6,x:0,y:-1.1,s:1,r:0}]);W.glow(gl,0xffe9b0);
  // 길이 끊긴 자리: 바닥을 감추고 양 끝을 부서진 돌로 마무리한다
  for(const c of W.chunks)if(c.u>=GAP[0]&&c.u<GAP[1])c.g.children.slice(0,3).forEach(m=>m.visible=false);
  brokenEdges(W);
  // 발아래 별바다. 은하수가 흐르고 왼쪽이 빛나는 그믐달이 비친다
  this.sea=new THREE.Mesh(new THREE.PlaneGeometry(170,170).rotateX(-Math.PI/2),new THREE.ShaderMaterial({fog:false,uniforms:{t:{value:0},f:{value:new THREE.Color},m:{value:new THREE.Vector2},w:{value:0}},vertexShader:'varying vec3 w_;varying float d;void main(){vec4 q=modelMatrix*vec4(position,1.);w_=q.xyz;vec4 m=viewMatrix*q;d=-m.z;gl_Position=projectionMatrix*m;}',fragmentShader:'uniform float t,w;uniform vec3 f;uniform vec2 m;varying vec3 w_;varying float d;'+SEA+'void main(){vec2 p=w_.xz;float a=fb(p*.07+vec2(t*.006,0.)),b=fb(p*.16+a*2.+vec2(0.,t*.012));float r=smoothstep(.35,.8,b*.6+a*.55);vec3 c=mix(vec3(.035,.05,.19),vec3(.14,.2,.5),b);c+=vec3(.34,.42,.80)*r*r*.75+vec3(.50,.36,.55)*smoothstep(.62,.85,a)*.35;c+=vec3(1.,.97,.86)*(st(p*.8,.80,t)*1.1+st(p*1.7+5.,.84,t*1.3)*.7)+vec3(.75,.85,1.)*st(p*.33+2.,.86,t*.7)*1.6;vec2 q=p-m;q.x+=sin(q.y*1.6+t*1.2)*.14;float k=length(q)-4.6,l=length(q-vec2(1.9,.3))-4.15,cr=smoothstep(.12,-.12,max(k,-l));c=mix(c,vec3(1.,.95,.76),cr*(.88+.12*sin(q.y*4.+t)));c+=vec3(1.,.9,.6)*exp(-max(k,0.)*.38)*.26;gl_FragColor=vec4(mix(c,f,smoothstep(34.,80.,d)*.75),1.);\n#include <colorspace_fragment>\n}'}));this.sea.frustumCulled=false;this.sea.renderOrder=-1;W.s.add(this.sea);
  // 달빛 발판: 가까이 가면 차례로 떠오른다
  const pm=P('pad');this.pd=[...PADS.map(q=>[...q,0]),...SIDE.map(q=>[...q,1])].map(([u,x,b],i)=>{const g=new THREE.Group(),m=pm.clone(),h=new THREE.Mesh(new THREE.CircleGeometry(1.25,32).rotateX(-Math.PI/2),new THREE.MeshBasicMaterial({color:0xfff0b8,transparent:true,opacity:0,blending:THREE.AdditiveBlending,depthWrite:false}));const k=new THREE.Group();k.add(m);k.scale.setScalar(PR*2);k.position.y=-.30;m.receiveShadow=true;h.position.y=.03;g.add(k,h);g.position.set(cx(-u)+x,-7,-u);g.visible=false;W.s.add(g);return{g,h,u,x:cx(-u)+x,b,i,y:-7,up:0}});
  // 달 바위
  this.bl=[0,1,2].map(()=>{const m=moonRock();m.castShadow=true;m.visible=false;W.s.add(m);return m});
  // 응원하는 친구들: 앞 스테이지의 보스 일곱
  const tx=new THREE.TextureLoader().load('assets/cheer.webp');W.s.addEventListener('removed',()=>{SH.reset(false);tx.dispose();this.sea=this.pd=this.bl=this.fr=this.bk=this.ls=null});tx.colorSpace=THREE.SRGBColorSpace;const cm=new THREE.MeshBasicMaterial({map:tx,transparent:true,...coverHero,alphaTest:.35,color:0xe4e8ff,side:THREE.DoubleSide});
  this.fr=FR.map(([n,h],i)=>{const g=new THREE.PlaneGeometry(1,1).translate(0,.5,0),v=g.attributes.uv,cxx=i%4,cy=i<4?1:0;for(let k=0;k<4;k++)v.setXY(k,(cxx+v.getX(k)*.99+.005)/4,(cy+v.getY(k)*.99+.005)/2);const m=new THREE.Mesh(g,cm),sd=i%2?1:-1,u=[143.4,144.6,146.6,147.8,150,151.2,153.2][i];m.position.set(cx(-u)+sd*(hw(-u)+1.25+(i%3)*.3),-.05,-u);m.scale.setScalar(h);m.rotation.x=-.34;m.userData={h,home:m.position.clone(),i};W.s.add(m);return m});
  const fl=[];for(const m of this.fr)fl.push({u:-m.userData.home.z,x:m.userData.home.x,y:-.42,s:1,r:m.userData.i});W.put(P('pad'),.64,fl)},
 tick(W,dt,t){if(!W.mg){W.mg=1;const o=part('moonset','moongate');for(const q of W.gates){const m=new THREE.Mesh(o.geometry,new THREE.MeshLambertMaterial({map:o.material.map,transparent:true,...coverHero})),b=new THREE.Box3().setFromObject(o),k=9.6/(b.max.x-b.min.x),h=new THREE.Group();o.matrixWorld.decompose(m.position,m.quaternion,m.scale);h.add(m);h.scale.setScalar(k);h.position.y=-b.min.y*k-2.7;q.g.clear();q.g.add(h);q.m=m}}
  wind.value=t;if(SH.sh.on&&(!X.me||G.mode=='demo'||G.mode=='tame'||G.mode=='end'))SH.reset(false);if(!X.me){for(const q of this.pd)q.g.visible=false;for(const m of this.bl)m.visible=false}const p=W.sky.position,u=this.sea.material.uniforms;this.sea.position.set(p.x,-9,p.z-26);this.sea.visible=-p.z>38;u.t.value=t;u.f.value.copy(W.top.fog.color);u.m.value.set(p.x-9.5,p.z-(X.boss?21:15));
  const far=-p.z<128;for(const m of this.fr){const d=m.userData;m.visible=(!far||G.mode=='end')&&!(X.wide&&G.mode=='fight'&&X.me&&m.position.z>X.me.pos.z+2);if(!m.visible)continue;const k=Math.abs(Math.sin(t*3.85+d.i*.9)),j=calm.on?0:k*.34;m.position.y=d.home.y+j;const q=1+(k-.5)*.07;m.scale.set(d.h/q,d.h*q,1)}},
 kinds:['star','mjar','primrose','haetae','o_mob','o_rabbit','o_ember','o_crab','o_gob','o_cat','o_sheep'],
 boss:()=>new Boss,bossName:['달을 지키는 흰 여우','그믐'],wonSay:'그믐이 친구가 됐어요',bossSay:'그믐이 달려들 때 받아쳐요',
 reset(){this.home();this.bk=this.ls=null;SH.reset();SH.hook();pf=0;mv=0;boul=[];bT=0;for(const q of this.pd){q.up=0;q.y=-7;q.g.visible=false;q.on=q.gift=0}for(const m of this.bl)m.visible=false;for(const m of this.fr){m.position.copy(m.userData.home);m.userData.go=0}},
 enter(i){for(const b of boul)this.end(b);if(i==0)say('내가 친 곳을 달그림자가 또 쳐요! 적을 그곳으로 데려와요',3.8);if(i==1)say('주황색 땅을 피해요! 끈적한 물이 솟아요',3);if(i==2)say('해태가 불을 다 뿜으면 해태를 쳐요',2.8);if(i==3)say('홀린 친구들이 모두 다시 나왔어요!',2.8)},
 upd(dt){SH.upd(dt)},
 bossOn(){SH.drop()},
 warm(){SH.sh.on=true;SH.hook();SH.upd(.016);ooze(V(0,0,-4),{T:.05,life:.4});for(const q of this.pd)q.g.visible=true;for(const m of this.bl)m.visible=true},
 // ---------- 길의 일 ----------
 pads(u,dt,once){const me=X.me;if(u<GAP[0]-9||u>GAP[1]+14){for(const q of this.pd)q.g.visible=false;return}
  once('pad',()=>{say('달빛 발판이 차례로 떠올라요',2.6);shout('별바다 건너기','#fff0b8')});let on=null;
  for(const q of this.pd){const near=q.u-u<(q.b?3.4:4.3);if(near&&!q.up){q.up=1;S.seed(q.i);X.fx.ring(V(q.x,0,q.g.position.z),2.2,'#fff0b8',.4)}const ty=q.up?(q.on?-.07:.0):-7;q.y+=(ty-q.y)*Math.min(1,dt*(q.up?7.5:3));q.g.visible=q.y>-6.5;q.g.position.y=q.y+Math.sin(G.t*2+q.i)*.03*(q.up);q.h.material.opacity=q.on?.42:.12+.08*Math.sin(G.t*4+q.i);
   if(q.up&&Math.hypot(me.pos.x-q.x,-me.pos.z-q.u)<PR+.12)on=q;
   if(q.b&&q.up&&!q.gift&&q.y>-1){q.gift=1;const d=mkDrop(V(q.x,0,-q.u),me.hp<4?'heart':'star');X.drops.push(d)}}
  for(const q of this.pd)if(q!==on)q.on=0;if(on&&!on.on){on.on=1;S.coin(on.i);X.fx.ring(V(on.x,0,-on.u),2.4,'#ffffff',.35);X.fx.burst(V(on.x,.2,-on.u),6,['#fff0b8','#cfe0ff'],{sp:4,size:.3})}
  // 발판 밖: 다치지 않고 앞 발판으로 튕겨 올라온다
  if(!this.bk&&u>GAP[0]+.35&&u<GAP[1]-.35){const busy=me.st=='skill'||me.st=='ult'||me.st=='dodge';if(on){pf=0;this.ls=on}else if(!busy&&(pf+=dt)>.14){pf=0;const b=this.ls||{x:cx(-GAP[0]+.6),u:GAP[0]-.6};S.pop(3);num(V(me.pos.x,2.2,me.pos.z),'퐁!','#cfe0ff',1.5);X.fx.burst(V(me.pos.x,.2,me.pos.z),14,['#cfe0ff','#ffffff','#fff0b8'],{sp:6,size:.36});this.bk={t:0,a:me.pos.clone(),b:V(b.x,0,-b.u)}}}else if(u<GAP[0])this.ls=null;
  if(this.bk){const k=this.bk;k.t+=dt/.42;me.pos.lerpVectors(k.a,k.b,Math.min(1,k.t));me.y=Math.sin(Math.min(1,k.t)*Math.PI)*1.7;me.v.set(0,0,0);if(k.t>=1){me.y=0;this.bk=null}}},
 rocks(u,dt,once){const me=X.me;if(u<ROLL[0]-3||u>ROLL[1]+4){if(boul.length){for(const b of[...boul])this.end(b);boul=[]}return}
  once('roll',()=>say('달 바위가 굴러와요! 쳐서 돌려보내요',2.8));if(u<ROLL[1]-1&&(bT-=dt)<=0&&boul.length<3){bT=1.5;const free=this.bl.find(m=>!m.visible);if(free){const z0=-Math.min(u+15,ROLL[1]+12),ln=mv++%2?1.15:-1.15,b={m:free,z:z0,ln,p:V(cx(z0)+ln,0,z0),sp:7,back:0,on:false,r:1.15};b.strike=()=>{if(b.back)return;b.back=1;b.sp=-15;G.reflect++;S.rock(1);S.slam(1);shake(.35);X.fx.star(V(b.p.x,1.2,b.p.z),3.4,'#fff0b8',.2);num(V(b.p.x,2.6,b.p.z),'뒤로 휙!','#7ff5ea',1.5);X.drops.push(mkDrop(b.p,me.hp<4?'heart':'star'))};X.props.push(b);boul.push(b);free.visible=true;b.w=[0,1,2,3].flatMap(i=>{const p=V(cx(z0+i*3.6)+ln,0,z0+i*3.6),q=V(cx(z0+i*3.6+3.6)+ln,0,z0+i*3.6+3.6);return X.fx.warn('line',p,dirTo(p,q),2.1,3.75,1.15)});S.rock(0);lateRun(60,dt=>this.roll(b,dt),()=>this.end(b))}}
},
 // 달 바위 하나. 상대의 시계로 간다: 예고가 다 찬 다음에 구르고, 그때부터 맞고 되받는다
 roll(b,dt){const me=X.me;if(!boul.includes(b))return true;b.t=(b.t||0)+dt;if(b.t<1.15){b.on=false;b.m.position.set(b.p.x,1.02+Math.abs(Math.sin(b.t*20))*.10*b.t,b.p.z);b.m.rotation.x=Math.sin(b.t*24)*.07;b.m.scale.setScalar(1.05);return false}b.on=true;
  const d=b.sp*dt;b.p.z+=d;b.p.x=cx(b.p.z)+b.ln;b.m.position.set(b.p.x,1.02+Math.abs(Math.sin(b.p.z*1.1))*.12,b.p.z);b.m.rotation.x+=d/1.05;if(Math.random()<.5)X.fx.dust(b.p,1,.4);
  if(!b.back&&Math.hypot(b.p.x-me.pos.x,b.p.z-me.pos.z)<1.3)hurt(b.p);if(b.p.z>me.pos.z+9||b.p.z<-ROLL[1]-14||(b.back&&b.p.z<me.pos.z-16)){if(b.back)X.fx.rocks(V(b.p.x,1,b.p.z),14,'#efe6c8',8,.3);this.end(b);return true}return false},
 end(b){b.m.visible=false;b.on=false;for(const e of b.w||[])e.kill=1;X.props=X.props.filter(o=>o!==b);boul=boul.filter(o=>o!==b)},
 walk(u,dt,once){this.pads(u,dt,once);this.rocks(u,dt,once);if(u>63)once('in',()=>shout('별바다','#cfe0ff'));if(u>143.5)once('fr',()=>{S.friend();say('앞에서 만난 친구들이 응원하러 왔어요!',3)})},
 // 이기고 나면 친구들이 모두 둘러선다
 gather(c){for(const m of this.fr){const i=m.userData.i,a=(i-3)*.36;m.position.set(c.x+Math.sin(a)*6.2,0,c.z-Math.cos(a)*4.4+1.2);m.userData.home0||=m.userData.home;const k=m.position.clone();m.userData.home=k}},
 home(){for(const m of this.fr)if(m.userData.home0){m.userData.home=m.userData.home0;m.userData.home0=null}}
};
