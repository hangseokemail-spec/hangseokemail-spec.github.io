// 100연속, 두 줄 안내, 보스의 말과 외침, 피해 숫자를 한꺼번에 띄우고 겹친 넓이를 잰다: lap.js 너비 높이
const run=require('./play.js'),[,,w,h]=process.argv,o=`${process.env.OUT||'/tmp'}/lap-${process.env.ST}-${w}x${h}`;
const T={8:[['num','어지러워…',4],['num','거꾸로!',3]],9:[['num','불버섯 꿀꺽!',.3],['num','얼음버섯 꿀꺽!',.3],['num','헛입질!',5]],10:[['shout','그림자를 빼앗겼어요!'],['shout','달문이 열려요!'],['shout','그림자와 함께!']]}[process.env.ST];
run({width:+w,height:+h},async({p,step,snap})=>{await p.click('[data-k=gaon]');await p.click('#go');await step(1);
 await p.evaluate(()=>{const g=__g;for(const f of [...g.X.foes])if(f.on)f.free?.();g.me.pos.z=-(g.ST.door+4);g.bossIn()});await step(5);
 for(const[i,[kind,t,y]]of T.entries()){
  const r=await p.evaluate(async([kind,t,y])=>{const g=__g,{G,X}=g,m=await import('/combat.js');for(let i=0;i<70;i++)g.step(1/60);
   for(const a of document.getAnimations())if(a.playState!='idle'&&!a.effect.target.closest('#say,#combo'))a.cancel();
   m.say('바닥의 태엽을 쳐요! 거꾸로 돌면 뒤집혀요',9);G.combo=122;G.comboT=9;const c=document.querySelector('#combo');c.classList.add('on');c.dataset.lv=3;c.firstElementChild.textContent=122;g.step(1/60);
   for(let k=0;k<12;k++)g.step(1/60);
   const f=X.boss||X.foes.find(f=>f.on),v=f.pos.clone(),D=['147','98','163','52'];
   if(kind=='num'){v.y=y;if(y<1)v.z+=6;m.num(v,t,'#ffe36b',1.6)}else m.shout(t,'#cfd8ff','벤 만큼 되찾아요');
   const u=f.pos.clone();u.y=3;for(const q of D)m.num(u,q,'#ffe36b',1.2);
   document.querySelector('#say').style.transition='none';
   for(const a of document.getAnimations()){const d=a.effect.getComputedTiming().duration;if(a.effect.target.closest('#combo'))a.cancel();else if(d<2000&&d>100){a.pause();a.currentTime=d*.3}}
   const leaf=[...document.querySelectorAll('body *')].filter(e=>!e.children.length&&(D.includes(e.textContent)||e.textContent==t)&&getComputedStyle(e).opacity>.2);
   const N=[['안내',document.querySelector('#say')],['연속',c.firstElementChild],...leaf.map(e=>[e.textContent,e])].map(([n,e])=>{const rg=document.createRange();rg.selectNodeContents(e);const b=n=='안내'?e.getBoundingClientRect():rg.getBoundingClientRect();return[n,b]});
   const out=[];for(let i=0;i<N.length;i++)for(let j=i+1;j<N.length;j++){const a=N[i][1],b=N[j][1],x=Math.min(a.right,b.right)-Math.max(a.left,b.left),yy=Math.min(a.bottom,b.bottom)-Math.max(a.top,b.top);if(x>3&&yy>5)out.push(`${N[i][0]}×${N[j][0]} ${x|0}x${yy|0}`)}
   return N.length+'개 | '+(out.join(', ')||'겹침 없음')},[kind,t,y]);
  console.log(process.env.ST,w+'x'+h,t,r);await snap(`${o}-${i}.jpg`)}})
