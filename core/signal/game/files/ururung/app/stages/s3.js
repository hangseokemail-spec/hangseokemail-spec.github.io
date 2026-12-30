// 3번 스테이지 「불가마 대장간」: 쇳물이 흐르는 돌길 → 도깨비 대장간 안 → 쇠먹이의 화덕. 불똥이를 쳐서 폭탄으로 쓴다
import {DIFF,G,X,V,rnd,clamp,dirTo,fwd,angd} from '../state.js';import {S} from '../sound.js';import {ST,cx,hw,lim} from '../level.js';import {say,shout,num,boom,hurt,shake} from '../combat.js';import {Mob,reg,aiming} from '../mobs.js';import {hop} from '../brains.js';
import {EMBER,RUSH,flame,fireReset} from './s3fire.js';import {forge,hammer,plate,heap,gateMake,stoveMouth,ironBall,lavaRock,free} from '../nature3.js';import {zoned,breath,geyser,halt} from './zones.js';import {more} from './more.js';import {Boss} from './s3boss.js';
reg('ember',EMBER);reg('rush',RUSH);
// 등이 무쇠라 단단하다. 띄우거나 불똥이로 터뜨리면 발라당 뒤집힌다
const turnOver=m=>{m.flip=m.open=2.6;m.unwarn();m.st='go';m.t=.6;S.crack();num(V(m.pos.x,2.2,m.pos.z),'발라당!','#ffe36b',1.3);X.fx.rocks(m.pos,8,'#8f97a8',6,.18)};
reg('beetle',{m:'beetle',hp:88,tint:'#ffffff',cr:[.24,0,.8,-.16],guard:(m,from,big,up)=>!m.flip&&!big&&!(up>=6)&&Math.abs(angd(dirTo(m.pos,from),m.yaw))<1.7,take(m,d,yaw,kb,up){if(!m.flip&&(up>=6||d>=24))turnOver(m);return d},think:hop({reach:2.7,r:1.8,T:.95,rest:1.3,jump:3,sp:3.8})});
// 땅속으로 파고들어 발밑에서 솟는다. 흙무더기를 치면 쏙 뽑힌다
const pull=m=>{m.unwarn();m.st='go';m.t=1.6;m.open=1.6;m.vy=8;m.y=.1;S.jar();num(V(m.pos.x,2,m.pos.z),'쏙!','#ffe36b',1.35);X.fx.rocks(m.pos,10,'#8a6a5a',7,.2)};
reg('mole',{m:'mole',hp:50,tint:'#ffffff',cr:[.24,.24,.7,-.14],take(m,d){if(m.und>.4)pull(m);return d},
 think(m,dt,d,a){m.yaw=a;if(m.st=='go'){if(m.t<=0){m.st='dig';m.t=rnd(1,1.7);S.rock(0);X.fx.rocks(m.pos,8,'#8a6a5a',5,.2)}}
  else if(m.st=='dig'){m.v.copy(fwd(a,Math.min(6,d*2.5)));if(Math.random()<.7)X.fx.rocks(m.pos,1,'#8a6a5a',2.5,.22);if((d<1.1||m.t<=0)&&aiming()<Math.min(3,ST.cap)){if(d>5)m.t=.5;else{m.st='aim';m.t=1.05;m.v.set(0,0,0);m.w=X.fx.warn('circle',m.pos.clone(),0,1.7,0,1.05)}}}
  else if(m.st=='aim'){m.v.set(0,0,0);if(Math.random()<.5)X.fx.rocks(m.pos,1,'#8a6a5a',3,.2);if(m.t<=0){m.w=null;m.st='go';m.t=rnd(1.5,2);m.open=1.2;m.vy=8;m.y=.1;boom(m.pos.clone(),1.6,.3);X.fx.rocks(m.pos,10,'#8a6a5a',7,.22);if(d<1.8)hurt(m.pos)}}},
 tick(m,dt){const u=m.on&&(m.st=='dig'||m.st=='aim')?1:0;m.und=(m.und||0)+(u-(m.und||0))*Math.min(1,dt*(u?9:20));m.b.position.y-=m.und*.62;m.b.rotation.z+=Math.sin(G.t*30)*.06*m.und}});
// 주둥이로 쇳물을 길게 쏟는다. 쏟고 나면 빈틈
reg('pot',{m:'pot',hp:165,tint:'#ffffff',heavy:1,cr:[.26,-.26,.52,-.2],
 think(m,dt,d,a){if(m.st=='go'){m.yaw+=angd(a,m.yaw)*Math.min(1,dt*4);if(d>5)m.v.lerp(fwd(a,2.2),Math.min(1,dt*5));if(m.t<=0&&d<7&&aiming()<Math.min(3,ST.cap)){m.st='aim';m.t=1.1;m.dir=a;m.w=X.fx.warn('line',m.pos.clone(),a,2,6,1.1);S.warn()}}
  else if(m.st=='aim'){m.yaw=m.dir;m.pitch=-.25*(1-m.t/1.1);m.sqv+=dt*8;if(m.t<=0){m.w=null;m.st='pour';m.t=.36;m.n=0;m.pitch=.42;S.fire(1)}}
  else{const n=Math.min(3,Math.ceil((.36-m.t)/.102));while(m.n<n){const c=m.pos.clone().add(fwd(m.dir,1.4+m.n*1.9));flame(c,1.4);if(c.distanceTo(X.me.pos)<1.35)hurt(m.pos);m.n++}if(m.t<=0){m.pitch=0;m.st='go';m.t=rnd(1.7,2.2);m.open=1.2}}},tick:m=>halt(m)});
const HAM=[66.5,71.5,76.5,81.5],RUN=[111,122];let rT=0,rN=0;
more(3);
export default zoned({no:3,name:'불가마 대장간',bgm:'bgm3',files:['ember','beetle','mole','pot','bulga','rock','jar','gate'],par:300,cap:4,
 curve:u=>2.4*Math.sin(u/15+2.4)+.9*Math.sin(u/6.1),door:155.5,spring:149,mid:88,
 zones:[
 {a:13,b:28,w:5.3,n:'쇳물 돌다리',
  waves:[[['ember',7,.85,'blob']],[['ember',4,.85,'front'],['mole',3,.95,'back']],[['mole',4,.95,'sides'],['beetle',1,1.1,'back'],['ember',4,.85,'ring']]],
  haz:[['fall',{gap:5.5,look:lavaRock,r:1.35,T:1.2,col:'#ff8a4a'}]]},
 {a:46,b:62,w:5.8,n:'무쇠 언덕',md:{hs:0xb0d9ff,hg:0xfc8259,sun:0xe5efff,si:3.33,fog:0x424758},
  waves:[[['beetle',3,1.1,'front'],['ember',4,.85,'back']],[['ram',2,1.2,'back'],['ember',5,.85,'front']],[['ram',2,1.2,'sides'],['beetle',2,1.1,'back'],['ember',4,.85,'front']]],
  hard:[[['ram',2,1.2,'back'],['beetle',2,1.1,'front'],['ember',3,.85,'blob']],[['mole',4,.95,'sides'],['ram',2,1.2,'back']],[['ram',3,1.2,'ring'],['beetle',2,1.1,'back'],['ember',4,.85,'front']]],
  haz:[['roll',{gap:5.5,look:ironBall,w:1.7,sp:9,T:1.15,from:'front',len:16,col:'#8f97a8'}]],gift:1},
 {a:93,b:108,w:6,n:'도깨비 대장간',
  waves:[[['pot',2,1.5,'back'],['ember',4,.85,'front']],[['bomber',4,.95,'back'],['ember',5,.85,'front']],[['pot',1,1.5,'blob'],['bomber',3,.95,'back'],['ember',4,.85,'sides']]],
  hard:[[['pot',2,1.5,'sides'],['bomber',2,.95,'back']],[['bomber',5,.95,'ring'],['ember',5,.85,'front']],[['pot',2,1.5,'sides'],['bomber',3,.95,'back'],['ember',4,.85,'front']]],
  haz:[[breath({mouth:stoveMouth,mode:'cross',at:[[.18,-1],[.5,1],[.82,-1]],w:1.9}),{gap:5}]]},
 {a:127,b:143,w:6,n:'큰 화덕 앞',md:{hs:0x9fc6fc,hg:0xff4f26,sun:0xffc79f,si:3.1,fog:0x503835},
  waves:[[['mole',5,.95,'ring'],['beetle',2,1.1,'back']],[['ram',3,1.2,'back'],['mole',3,.95,'front']],[['pot',1,1.55,'back'],['ram',2,1.2,'sides'],['beetle',2,1.1,'front'],['ember',4,.85,'blob']]],
  hard:[[['mole',4,.95,'ring'],['ram',2,1.2,'back']],[['ram',3,1.2,'back'],['bomber',3,.95,'sides']],[['pot',2,1.55,'back'],['ram',2,1.2,'sides'],['bomber',2,.95,'ring'],['ember',4,.85,'front']]],
  haz:[[geyser({col:'#ffb060',r:1.3,T:1.15}),{gap:5.5}],['fall',{gap:7,n:2,look:lavaRock,r:1.35,T:1.2,col:'#ff8a4a'}]],gift:1}],
 jars:[[8,-1],[32,1],[36,-1],[41,1],[41.6,1],[64,-1],[86,1],[90,-1],[115,1],[119,-1],[146,1],[152,-1],[152.6,1]],
 look:{a:{earth:{floor:{a:'3slab',b:'3ash',m:6.6,amt:.23,bump:.52,calm:.55},side:{a:'3slag',m:5,bump:1}},form:'shore',mist:'ember',top:0x172436,mid:0x4c4546,bot:0x99533d,fog:0x484757,sun:0xffefd4,si:3.05,hs:0xb1d5ff,hg:0xff5638,hi:2.35,near:14,far:36,lamp:7},
  b:{earth:{floor:{a:'3slab',b:'3ash',m:6.6,amt:.17,bump:.53,calm:.56},side:{a:'3slag',m:5,bump:1.1}},form:'shore',mist:'ember',top:0x121d28,mid:0x3b3235,bot:0x74332c,fog:0x393744,sun:0xffe3c9,si:2.8,hs:0x9acbff,hg:0xff4322,hi:2.2,near:16,far:38,lamp:13}},
 heap,gateMake,free,land(){return this.filings},
 tick(W,dt){
  const fog=W.top.fog,u=-(X.me?.pos.z||0);
  const open=G.zone>3||G.zone==3&&G.phase!='fight'||u>144;
  W.shutter.position.y=open?Math.min(6,W.shutter.position.y+dt*7):0;
  W.shutter.visible=W.shutter.position.y<6;
  W.draft.value=1-W.shutter.position.y/6;
  if(X.boss){fog.near+=11;fog.far+=9}
  else{
   fog.near+=6*clamp(1-(Math.min(Math.abs(u-53),Math.abs(u-100))-6)/8,0,1);
   const k=clamp(1-Math.abs(u-120)/13,0,1);
   fog.near+=8*k+8*clamp(1-Math.abs(u-84)/7,0,1);fog.far+=11*k
  }
 },
 dress(W){forge(W);
  // 쿵쿵 내리찍는 큰 망치 넷
  this.hm=HAM.map((u,i)=>{const s=i%2?1:-1,m=hammer(),base=plate();
   m.position.set(cx(-u)+s*1.15,2.7,-u);base.position.set(m.position.x,0,-u);W.add(u,base);W.s.add(m);
   return{m,u,s,p:V(m.position.x,0,-u),c:-1}})},
 kinds:['ember','rush','beetle','mole','pot','ram','bomber'],
 boss:()=>new Boss,bossName:['쇠를 먹는 무쇠 불가사리','쇠먹이'],wonSay:'쇠먹이가 친구가 됐어요',bossSay:'숨을 들이마실 때 불똥이를 쳐서 입에 넣어요',
 reset(){fireReset();rT=.3;rN=0;for(const h of this.hm){h.m.position.y=2.7;h.w=0}},
 enter(i){if(i==0)say('불똥이를 몬스터 쪽으로 치면 날아가서 펑 터져요',3.2);if(i==1)say('띄우거나 터뜨려 딱정벌레를 뒤집어요',2.8)},
 // 망치는 네 박마다 번갈아 내려온다
 upd(dt){const me=X.me;this.hc=(this.hc||0)+dt*G.foeT*DIFF[G.df].slow;for(const[i,h]of this.hm.entries()){const d=Math.abs(me.pos.z-h.p.z);if(d>22){h.m.position.y=2.7;continue}const T=1.632,q=(this.hc+i*.408)%T,y=q<.9?2.7*Math.min(1,q/.55):q<1.06?2.7*(1-((q-.9)/.16)**2):0;if(q<h.q){h.w=0}h.q=q;if(!h.w&&q>.1&&q<.4&&d<16){h.w=1;X.fx.warn('line',h.p.clone().add(V(0,0,1.35)),Math.PI,3,2.7,1.06-q)}if(q>=1.06&&h.w==1){h.w=2;const n=d<9;if(n){S.slam(1);shake(d<5?.35:.15)}X.fx.dust(h.p,14,1.6);X.fx.ring(h.p,2.4,'#fff1ab',.3);X.fx.rocks(h.p,6,'#9a8f86',5,.18);if(Math.abs(me.pos.x-h.p.x)<1.75&&d<1.55)hurt(h.p);for(const f of X.foes)if(f.on&&Math.abs(f.pos.x-h.p.x)<1.6&&Math.abs(f.pos.z-h.p.z)<1.4)f.take(40,0,3,8)}h.m.position.y=y;h.m.visible=h.p.z<me.pos.z+(y>1?.2:3); // 영웅과 카메라 사이로 온 것은 숨긴다
   // 내려와 있는 망치는 지나갈 수 없다
   if(y<1.4&&me.st!='skill'&&me.st!='ult'){const dx=me.pos.x-h.p.x,dz=me.pos.z-h.p.z;if(Math.abs(dx)<1.9&&Math.abs(dz)<1.65){if(1.9-Math.abs(dx)<1.65-Math.abs(dz))me.pos.x=h.p.x+Math.sign(dx||-h.s)*1.9;else me.pos.z=h.p.z+Math.sign(dz||1)*1.65}}}},
 warm(){flame(V(0,0,-6))},
 walk(u,dt,once){const me=X.me;
  if(u>HAM[0]-7&&u<HAM[3])once('ham',()=>say('망치가 쿵! 올라갈 때 옆으로 지나가요',3));
  if(u>RUN[0]-4&&u<RUN[1]&&rN<16){once('rush',()=>say('불똥이 떼가 달려와요! 앞줄을 쳐서 한꺼번에 펑!',3));if((rT-=dt)<=0){rT=1.35;const n=3+(rN>5);for(let i=0;i<n;i++){const z=me.pos.z-15-rnd(0,2.6),m=new Mob(cx(z)+(i-(n-1)/2)*1.35,z,'rush',.8);m.spd=8+rnd(0,1);X.foes.push(m);rN++}}}
  if(u>this.mid+1)once('in',()=>{shout('대장간 안으로','#ffb35a')})}});
