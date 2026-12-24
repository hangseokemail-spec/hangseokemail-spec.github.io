// 1번 스테이지 「밤나무 숲과 굴」: 숲 들머리 → 밤나무 빈터 → 굴 → 두꺼비 광장 → 우르소리의 방
import {X,V,rnd,clamp,G} from '../state.js';import {S} from '../sound.js';import {cx,hw,lim} from '../level.js';import {say,shout} from '../combat.js';import {Mob} from '../mobs.js';import {rockFall} from '../boss.js';import {Boss} from './s1boss.js';
const ROLLS=[64,84],FALLS=[110,123],MID=88;let rollT=0,fallT=0;
export default{no:1,name:'밤나무 숲',files:['boss','mob','burr','bat','toad','pine','rock','jar','gate'],par:300,
 curve:u=>2.4*Math.sin(u/15)+.9*Math.sin(u/8.3+1),door:155.5,spring:149,mid:MID,
 zones:[
 {a:13,b:28,w:5.2,n:'숲 들머리',waves:[[['mob',9,.72,'blob']],[['mob',2,1.05,'left'],['mob',3,.72,'left'],['mob',2,1.05,'right'],['mob',3,.72,'right']],[['mob',8,.72,'lanes'],['roll',2,1.05,'back']]]},
 {a:46,b:62,w:5.7,n:'밤나무 빈터',waves:[[['mob',7,.72,'front'],['burr',3,1.05,'back']],[['mob',5,.72,'blob'],['roll',2,1.05,'left'],['roll',2,1.05,'right',.7]],[['mob',4,1.05,'front'],['mob',4,.72,'blob'],['burr',3,1.05,'back']]],gift:1},
 {a:93,b:108,w:5.4,n:'박쥐 굴',waves:[[['bat',4,1,'left'],['bat',4,1,'right']],[['burr',3,1.05,'left'],['bat',5,1,'right']],[['mob',4,1.05,'front'],['bat',4,1,'back'],['roll',2,1.05,'back',.7]]]},
 {a:126,b:142,w:6,n:'두꺼비 광장',waves:[[['mob',8,.72,'front'],['toad',1,1.7,'back']],[['toad',2,1.7,'sides'],['burr',3,1.05,'back']],[['king',1,2.5,'blob'],['mob',4,.72,'front']]],gift:1}],
 jars:[[8,-1],[31,1],[33,-1],[40,1],[67,-1],[86,1],[111,1],[119,-1],[146,1],[152,1],[152.6,-1]],
 look:{a:{floor:'path',floorTint:0xcfe0c4,side:'grass',form:'hill',mist:'leaf',top:0x5f8fd6,mid:0xffc99a,bot:0xfff0cf,fog:0xf0c79e,sun:0xffe3b8,si:3.1,hs:0xc6dcff,hg:0x7f8f55,near:20,far:52},
  b:{floor:'cave',side:'cave',form:'wall',mist:'spark',top:0x0b1030,mid:0x131a48,bot:0x1d2a63,fog:0x141b45,sun:0xa9c0ff,si:2.1,hs:0x7f95ff,hg:0x274a63,near:15,far:40,lamp:13}},
 dress(W){const pine=[],rock=[],glow=[];
  W.rows(-15,MID-1,1.75,(i,u,sd)=>{const h=(a,b=0)=>{const s=Math.sin(a*127.1+b*311.7)*43758.5453;return s-Math.floor(s)},a=h(i,sd),b=h(i*3,sd+5),off=2+a*1.3;pine.push({u:u+b,x:cx(-u)+sd*(hw(-u)+off),y:.35,s:.75+b*.5,r:a*6.28});if(i%2)pine.push({u:u+a,x:cx(-u)+sd*(hw(-u)+5+b*4),y:.8,s:.95+a*.55,r:b*6.28})});
  W.rows(MID-3,180,2.6,(i,u,sd,a,b)=>{if(u>152.5&&u<158.5)return;const x=cx(-u)+sd*(hw(-u)+.75+a*.7);rock.push({u:u+b,x,y:-.1,s:.5+b*.75,r:a*6.28});if(i%2==0)glow.push([x-sd*.5,.55,-(u+b)])});
  W.round(16,(i,u,x,a,b)=>rock.push({u,x,y:-.1,s:.7+a*.7,r:b*6.28}));
  for(let i=0;i<9;i++){const u=-8+i*11,sd=i%2?1:-1;if(u<MID-6)rock.push({u,x:cx(-u)+sd*(hw(-u)+1),y:-.25,s:.32,r:i})}
  W.put('pine',4.6,pine);W.put('rock',3.1,rock);W.glow(glow,0x35ffe0);W.tufts(0x9ccc5a)},
 kinds:['mob','burr','roll','bat','toad','king'],
 boss:()=>new Boss,bossName:['보랏빛 수정에 홀린 오소리','우르소리'],wonSay:'우르소리가 친구가 됐어요',bossSay:'보랏빛 수정 셋을 깨요. 어디부터 깰까요?',
 reset(){rollT=0;fallT=.8},
 king(spawn){S.roar();say('왕도톨이가 친구들을 불러요!',2);spawn([['mob',10,.72,'ring']])},
 walk(u,dt,once){const me=X.me;
  // 내리막에서 굴러 내려오는 도톨이들
  if(u>ROLLS[0]-5&&u<ROLLS[1]-3){once('roll',()=>say('도톨이가 굴러와요! 줄에서 비키거나 쳐서 되돌려요',3));if((rollT-=dt)<=0){rollT=1.22;const lane=clamp(me.pos.x-cx(me.pos.z)+rnd(-1.4,1.4),-2.3,2.3),n=Math.random()<.4?2:1;for(let i=0;i<n;i++){const L=n>1?(i?1.7:-1.7):lane,zz=me.pos.z-17-i*2;X.fx.warn('line',V(cx(me.pos.z-9)+L,0,me.pos.z-10),0,1.15,12,1);const m=new Mob(cx(zz)+L,zz,'run',1.05);m.lane=L;m.spd=10.5;X.foes.push(m)}}}
  if(u>FALLS[0]-3&&u<FALLS[1]+1){once('fall',()=>say('천장에서 바위가 떨어져요! 동그라미에서 벗어나요',3));if((fallT-=dt)<=0){fallT=.62;const c=V(me.pos.x+me.v.x*.75+rnd(-1.6,1.6),0,me.pos.z+me.v.z*.75+rnd(-1.8,1.2));lim(c,.6,true);rockFall(c,1.35)}}
  if(u>MID+2)once('cave',()=>shout('굴 속으로','#7ff5ea'))}};
