// 1번 스테이지 「밤나무 숲과 굴」: 숲 들머리 → 밤나무 빈터 → 굴 → 두꺼비 광장 → 우르소리의 방
import {X,V,rnd,clamp,G} from '../state.js';import {S} from '../sound.js';import {cx,hw,lim} from '../level.js';import {say,shout} from '../combat.js';import {Mob} from '../mobs.js';import {rockFall} from '../boss.js';import {zoned,ground,breath,geyser} from './zones.js';import {more} from './more.js';import * as P from './props.js';import {forest,meadow,shafts} from '../nature.js';import {Boss} from './s1boss.js';
const ROLLS=[64,84],FALLS=[110,123],MID=88;let rollT=0,fallT=0;
more(1);
export default zoned({no:1,name:'밤나무 숲',files:['boss','mob','burr','bat','toad','rock','jar','gate'],par:300,
 curve:u=>2.4*Math.sin(u/15)+.9*Math.sin(u/8.3+1),door:155.5,spring:149,mid:MID,
 zones:[
 {a:13,b:28,w:5.2,n:'숲 입구',
  md:{top:0x7fb0e0,mid:0xffe0b8,bot:0xfff6dc,fog:0xf6dcb4,sun:0xfff0cc,si:3.3},waves:[[['mob',9,.72,'blob']],[['mob',2,1.05,'left'],['mob',3,.72,'left'],['mob',2,1.05,'right'],['mob',3,.72,'right']],[['mob',8,.72,'lanes'],['roll',2,1.05,'back']]],
  hard:[[['mob',9,.72,'blob'],['roll',1,1.05,'back']],[['burr',2,1.05,'back'],['mob',6,.72,'lanes'],['roll',2,1.05,'sides',.6]],[['tower',1,2.1,'back'],['mob',6,.72,'ring']]],
  haz:[['fall',{gap:5.5,look:P.chestnut,r:1.3,T:1.2,col:'#8a6a3a'}]]},
 {a:46,b:62,w:5.7,n:'밤나무 빈터',
  fl:{tex:'meadow',nm:1,cover:.62,sc:.8},md:{top:0x4f7fc8,mid:0xffb070,bot:0xffd9a0,fog:0xf2b070,sun:0xffc878,si:3.5,hs:0xffdcb0,hg:0x6f8a45},waves:[[['mob',7,.72,'front'],['burr',3,1.05,'back']],[['tower',1,2.1,'back'],['mob',5,.72,'front']],[['tower',1,2.1,'blob'],['roll',2,1.05,'sides',.7],['burr',2,1.05,'back']]],
  haz:[['roll',{gap:6,look:P.log,w:1.7,sp:8.5,T:1.15,from:'side'}]],deco:P.edge(P.stump,1.05,5.5,{off:.45}),gift:1},
 {a:93,b:108,w:5.4,n:'박쥐 굴',
  md:{top:0x06181e,mid:0x0c3438,bot:0x15504c,fog:0x0f3c3c,sun:0xa8ffe0,si:2.1,hs:0x7fffd8,hg:0x2a6a50},waves:[[['bat',4,1,'left'],['bat',4,1,'right']],[['burr',4,1.05,'ring'],['bat',3,1,'back']],[['bat',6,1,'ring'],['burr',2,1.05,'back']]],
  hard:[[['bat',5,1,'left'],['bat',4,1,'right']],[['tower',2,2.1,'sides'],['bat',4,1,'back']],[['burr',4,1.05,'back'],['bat',5,1,'ring']]],
  haz:[['ooze',{gap:5.5,n:2,r:1.6,T:1.25,life:4}]],deco:P.edge(P.shroom,1.6,3.6,{off:.2})},
 {a:126,b:142,w:6,n:'두꺼비 광장',
  fl:{tex:'meadow',nm:1,tint:0x9fb0e0,cover:.5,sc:.8},md:{top:0x150a24,mid:0x3a1f3c,bot:0x6a3a3c,fog:0x3c2338,sun:0xffe0c8,si:2.5,hs:0xd0b8ff,hg:0x5a4a6a,lamp:16},waves:[[['mob',8,.72,'front'],['toad',1,1.7,'back']],[['toad',2,1.7,'sides'],['tower',1,2.1,'back']],[['king',1,2.5,'blob'],['mob',4,.72,'front']]],
  hard:[[['tower',2,2.1,'sides'],['toad',1,1.7,'back']],[['toad',2,1.7,'sides'],['burr',4,1.05,'back']],[['king',1,2.5,'blob'],['tower',1,2.1,'back']]],
  haz:[['fall',{gap:5,n:2,look:P.boulder(1.4,'#c8b8d8'),r:1.4,T:1.15}],['roll',{gap:9,look:P.boulder(1.8,'#b8b0c8'),w:1.8,sp:8,T:1.2,from:'front',hard:1}]],gift:1}],
 jars:[[8,-1],[31,1],[33,-1],[40,1],[67,-1],[86,1],[111,1],[119,-1],[146,1],[152,1],[152.6,-1]],
 look:{a:{earth:{floor:{a:'dirt',b:'litter',amt:.02,bump:.9,calm:.72},side:{a:'meadow',b:'litter',amt:-.3,m:4,bump:.9}},floor:'path',floorTint:0xcfe0c4,side:'grass',form:'hill',mist:'leaf',top:0x5f8fd6,mid:0xffc99a,bot:0xfff0cf,fog:0xf0c79e,sun:0xffe3b8,si:3.1,hs:0xc6dcff,hg:0x7f8f55,near:20,far:52},
  b:{earth:{floor:{a:'cavern',m:6.5,bump:1.2,calm:.35},side:{a:'cavern',m:6.5,bump:1.6,uvm:4}},floor:'cave',side:'cave',form:'wall',mist:'spark',top:0x0b1030,mid:0x131a48,bot:0x1d2a63,fog:0x141b45,sun:0xa9c0ff,si:2.1,hs:0x7f95ff,hg:0x274a63,near:15,far:40,lamp:13}},
 dress(W){ground(W,{a:85,b:92},{tex:'dirt',nm:1,cover:.8,sc:.84,sz:2});const pine=[],stone=[],rock=[],glow=[];
  const h=(a,b=0)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)},gr=[];
  // 앞줄은 길로 가지를 뻗고, 뒷줄은 드문드문 깊이를 만든다
  W.rows(-15,MID-3.5,3.7,(i,u,sd)=>{const a=h(i,sd),b=h(i*3,sd+5);pine.push({u:u+b*1.6+(sd>0?1.8:0),x:cx(-u)+sd*(hw(-u)+2.3+a*1.1),y:.5,s:.86+b*.26,r:a*6.28});if(i%2)pine.push({u:u+a*2,x:cx(-u)+sd*(hw(-u)+5.6+b*2.2),y:.85,s:1.0+a*.3,r:b*6.28})});
  // 길섶의 풀, 들꽃, 고사리
  W.rows(-14,MID-2,.42,(i,u,sd)=>{const a=h(i,sd+11),b=h(i*3,sd+7),c=h(i*7,sd+2);if(h(Math.floor(i/5),sd+31)<.22&&c<.7)return;gr.push({k:c<.52?0:c<.80?1:2,u:u+b*.4,x:cx(-u)+sd*(hw(-u)+.12+a*a*2.6),y:a*a*.5,s:.62+b*.55,r:a*6.28,c:['#ffffff','#f2ffd8','#ffeec4'][i%3]})});
  W.rows(MID-3,180,2.6,(i,u,sd,a,b)=>{if(u>152.5&&u<158.5)return;const x=cx(-u)+sd*(hw(-u)+.75+a*.7);rock.push({u:u+b,x,y:-.1,s:.5+b*.75,r:a*6.28});if(i%2==0)glow.push([x-sd*.5,.55,-(u+b)])});
  W.round(16,(i,u,x,a,b)=>rock.push({u,x,y:-.1,s:.7+a*.7,r:b*6.28}));
  for(let i=0;i<9;i++){const u=-8+i*11,sd=i%2?1:-1;if(u<MID-6)stone.push({u,x:cx(-u)+sd*(hw(-u)+1),y:-.2,s:.3+i%3*.06,r:i})}
  forest(W,pine);meadow(W,gr);shafts(W,Array.from({length:22},(_,i)=>({u:-9+i*4.3+h(i,1)*2,x:cx(9-i*4.3)+(h(i,2)-.5)*9,y:-.5,s:9+h(i,3)*4,w:1+h(i,4)*1.9})));W.put('rock',3.1,rock);W.put('rock',3.1,stone,{color:0xffb878});W.glow(glow,0x35ffe0);},
 kinds:['mob','burr','roll','bat','toad','king','tower'],
 boss:()=>new Boss,bossName:['보라색 수정에 홀린 오소리','우르소리'],wonSay:'우르소리가 친구가 됐어요',bossSay:'보라색 수정 셋을 깨요. 뭐부터 깰까요?',
 reset(){rollT=0;fallT=.8},
 king(spawn){S.roar();say('왕도톨이가 친구들을 불러요!',2);spawn([['mob',10,.72,'ring']])},
 walk(u,dt,once){const me=X.me;
  // 내리막에서 굴러 내려오는 도톨이들
  if(u>ROLLS[0]-5&&u<ROLLS[1]-3){once('roll',()=>say('도톨이가 굴러와요! 줄을 피하거나 쳐서 돌려보내요',3));if((rollT-=dt)<=0){rollT=1.22;const lane=clamp(me.pos.x-cx(me.pos.z)+rnd(-1.4,1.4),-2.3,2.3),n=Math.random()<.4?2:1;for(let i=0;i<n;i++){const L=n>1?(i?1.7:-1.7):lane,zz=me.pos.z-17-i*2;X.fx.warn('line',V(cx(me.pos.z-9)+L,0,me.pos.z-10),0,1.15,12,1);const m=new Mob(cx(zz)+L,zz,'run',1.05);m.lane=L;m.spd=10.5;X.foes.push(m)}}}
  if(u>FALLS[0]-3&&u<FALLS[1]+1){once('fall',()=>say('천장에서 바위가 떨어져요! 동그라미에서 벗어나요',3));if((fallT-=dt)<=0){fallT=.62;const c=V(me.pos.x+me.v.x*.75+rnd(-1.6,1.6),0,me.pos.z+me.v.z*.75+rnd(-1.8,1.2));lim(c,.6,true);rockFall(c,1.35)}}
  if(u>MID+2)once('cave',()=>shout('굴 속으로','#7ff5ea'))}});
