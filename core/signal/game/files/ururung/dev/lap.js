// 100연속, 두 줄 안내, 보스의 말과 외침, 피해 숫자를 한꺼번에 띄우고 겹친 넓이를 잰다: lap.js 너비 높이
const run=require('./play.js'),[,,w,h]=process.argv,st=+(process.env.ST||1),o=`${process.env.OUT||'/tmp'}/lap-${st}-${w}x${h}`;
process.env.LV||='1'; // play.js가 앞 스테이지의 클리어 기록을 넣어 준다
// num은 높이, 배율 순. Guard.stun은 5, saved는 2.6. 8·9의 기존 부하 시험은 배율 1.6을 유지한다.
const T={
 1:[['num','미끌! 어질어질',5,1.7],['num','쿵! 어질어질',5,1.7],['num','돌기둥이 막았어!',2.6,1.35]],
 2:[['num','얼음에 꽝! 어질어질',5,1.7],['num','와르르!',2.4,1.6],['num','슈웅!',2,1.25]],
 3:[['num','꺼억! 갑옷이 펑!',5,1.7],['num','와장창 펑펑!',2.6,1.75],['num','펑! 펑! 펑!',2.6,1.65]],
 4:[['num','다리가 꼬였다! 철퍼덕',5,1.7],['num','하나 더!',2.2,1.4],['num','집게가 번쩍!',1.9,1.15]],
 5:[['num','자기 방망이에 콩!',5,1.7],['num','놓쳤다! 주워요',2.4,1.5],['num','내 차례예요!',2.8,1.5]],
 6:[['num','먹물에 맞아 어질어질',5,1.7],['num','뒤집기!',2.3,1.55]],
 7:[['shout','마루 등에 올라탔다!'],['shout','친구들과 함께!'],['num','찌릿! 어질어질',5,1.7]],
 8:[['num','어지러워…',4,1.6],['num','거꾸로!',3,1.6],['num','다시 반대로!',4.4,1.4]],
 9:[['num','불버섯 꿀꺽!',.3,1.6],['num','얼음버섯 꿀꺽!',.3,1.6],['num','헛꿀꺽!',5,1.6]],
 10:[['shout','그림자를 빼앗겼어요!','#cfd8ff'],['shout','달문이 열려요!','#cfe0ff'],['shout','그림자와 함께!','#fff0b8']]
}[st];
// 그믐의 외침에는 작은 글이 없다. 가온의 실제 두 줄 외침도 따로 잰다.
if(st===10)T.push(['shout','바람길 가르기','#ffe36b','딱 맞았어!']);
// 입장 안내가 길거나 짧은 곳은 같은 보스전 중에 나오는 안내를 쓴다.
const guide={
 1:'보라색 수정 셋을 깨요. 뭐부터 깰까요?',2:'날개바람이 세졌어요! 주황색을 피해요',
 3:'불덩이가 떨어져요! 빈 곳으로 뛰어요',4:'다리 넷이 한꺼번에 와요! 사이로 들어가요',
 5:'떨어진 방망이를 주워 뚝딱이를 쳐요',6:'검은 줄 셋 중 하나를 쳐서 돌려보내요',
 7:'따라오는 번개를 마루에게 끌고 가요',8:'바닥 태엽을 쳐요! 거꾸로 돌면 뒤집혀요',
 9:'입을 벌리면 통통버섯을 쳐서 넣어요',10:'친 곳에 그림자가 와요. 치고 뒤로 가요!'
}[st];
// 졸개전 안내와 말(높이, 배율). 단단해요는 hit()의 실제 몸통 높이에서 0.6 위.
const guard=['단단해요! 뒤로 돌거나 띄워요',null,1.05],ready=['필살기 준비!',3,1.4];
const [hint,kind,...words]={
 1:['왕도톨이가 친구들을 불러요!','toad',guard,['벌러덩!',2.4,1.5],['와르르!',2.6,1.3]],
 2:['세게 쳐 날리면 다른 몬스터도 쓰러져요','urchin',guard,['가시 와장창!',2,1.3],['와르르르!',2.4,1.8]],
 3:['띄우거나 터뜨려 딱정벌레를 뒤집어요','ram',guard,['와장창 펑펑!',2.6,1.85],['쾅! 발라당',2.2,1.3]],
 4:['물이 찰 때 적을 띄우면 더 높이 떠요','crab',guard,['집게가 번쩍!',1.9,1.15],['활짝!',2.2,1.35]],
 5:['나무판이 튀어 오를 때 밟으면 붕 날아요','gob',['방망이!',2.8,1.35],['널뛰기!',2.4,1.4],['뚝딱!',2.8,2]],
 6:['등불을 치면 숨은 고양이가 보여요','cat',['고양이가 보여요!',2.8,1.3],['뒤집기!',2.3,1.55],ready],
 7:['북 치는 원숭이부터 잡아요! 적이 빨라져요','monkey',['5마리 찌릿!',2.8,1.5],['두둥실!',2.6,1.4],ready],
 8:['가운데 태엽을 치면 바닥이 거꾸로 돌아요','cbell',['댕~ 어질어질',2.8,1.2],['5마리 휙!',3,1.5],['틱… 틱…',2,1]],
 9:['굴러오는 이끼 알은 쳐서 돌려보내요','nyam',['얼음버섯 꿀꺽!',2.5,1.35],['통통버섯 꿀꺽!',2.5,1.35],['푸쉬익!',2.6,1.2]],
 10:['해태가 불을 다 뿜으면 해태를 쳐요','haetae',guard,['그림자 5!',2.7,1.32],['뒤로 휙!',2,1.35]]
}[st];
const started=Date.now();
const totals={words:0,digits:0,mixed:0,clip:0,face:0,except:0,far:0,count:0,missing:0};
let done=false;
run({width:+w,height:+h},async({p,step,snap})=>{
 await p.evaluate(st=>{
  // 게임의 흩뿌림도 고정한다. 장면마다 씨앗을 다시 잡아 앞 장면의 난수 소비와 분리한다.
  window.lapSeed=i=>{let seed=7193+st*101+Math.imul(i,2654435761);Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)};
  window.lapSeed(0)
 },st);
 await p.click('[data-k=gaon]');await p.click('#go');
 await p.evaluate(async kind=>{
  const g=__g,{G,X}=g,{Mob}=await import('/mobs.js'),z=g.ST.zones[0];
  Object.assign(G,{phase:'fight',zone:0,wave:0,left:8});
  g.me.pos.z=-(z.a+z.b)/2;g.me.pos.x=g.cx(g.me.pos.z);
  for(let i=0;i<60;i++)g.step(1/60);
  g.cam.updateMatrixWorld();
  // 양 끝 두 마리는 화면 폭의 5%, 95%에 놓고 나머지는 가운데에 모은다.
  for(const [i,u] of [.05,.95,.49,.35,.65,.42,.58,.5].entries()){
   const v=g.me.pos.clone();v.z-=[2.1,2.1,3.8,2.4,2.4,1,1,2.3][i];v.y=1.2;
   const at=x=>v.clone().setX(x).project(g.cam).x;
   for(let j=0;j<2;j++){const a=at(v.x);v.x+=(u*2-1-a)/(at(v.x+1)-a)}
   const f=new Mob(v.x,v.z,i<2?kind:g.ST.kinds[i%3],1);
   f.b.position.y=f.y;f.g.rotation.y=g.dir(f.pos,g.me.pos);X.foes.push(f)
  }
  g.render()
 },kind);
 async function scene(i,boss){
  const data=await p.evaluate(async({i,boss,test,guide,hint,words})=>{
   const g=__g,{G,X}=g,m=await import('/combat.js'),$=q=>document.querySelector(q);
   window.lapSeed(10+i);
   if(boss)for(let k=0;k<70;k++)g.step(1/60);
   else m.resetCombat();
   for(const a of document.getAnimations())if(a.playState!='idle'&&!a.effect.target.closest('#say,#combo'))a.cancel();
   G.combo=122;G.comboT=9;
   if(boss)for(let k=0;k<13;k++)g.step(1/60);
   const c=$('#combo');c.style.transition='none';c.classList.add('on');c.dataset.lv=3;c.firstElementChild.textContent=122;
   $('#say').style.transition='none';m.say(boss?guide:hint,9);g.cam.updateMatrixWorld();
   window.lapSeed((boss?50:40)+i);
   const D=[],origins=new Map(),labels=[];
   for(let j=0;j<(boss?4:8);j++){
    let n;do{n=String(j%2?35+Math.floor(Math.random()*55):110+Math.floor(Math.random()*90))}while(n==='122'||D.includes(n));D.push(n)
   }
   if(boss){
    const [kind,t,a,b]=test;labels.push(t);
    if(kind=='num'){const v=X.boss.pos.clone().setY(a);if(a<1)v.z+=6;m.num(v,t,'#ffe36b',b)}
    else{if(b)labels.push(b);m.shout(t,a||'#ffe36b',b)}
   }else{
    // 장면마다 왼쪽, 오른쪽, 가운데 말을 바꿔 모든 말을 양 끝에서 검사한다.
    for(let j=0;j<3;j++){
     const f=X.foes[j],[t,y,s]=words[(i+j)%3];labels.push(t);
     m.num(f.pos.clone().setY(y??(f.y+f.h*.5+.6)),t,'#ffe36b',s)
    }
   }
   for(const [j,n] of D.entries()){
    const f=boss?X.boss:X.foes[j],v=f.pos.clone().setY(boss?3:f.y+f.h*.5+.5),q=v.clone().project(g.cam);
    origins.set(n,[(1+q.x)*X.W/2,(1-q.y)*X.H/2]);
    const big=!boss&&j%3===0;m.num(v,n,boss||big?'#ffe36b':'#fff',boss?1.2:big?1.75:.9)
   }
   const count={words:0,digits:0,mixed:0,clip:0,face:0,except:0,far:0,count:0,missing:0},out=[];
   const app=$('#app').getBoundingClientRect(),face=m.bossFace();
   const rect=e=>{const rg=document.createRange();rg.selectNodeContents(e);return rg.getBoundingClientRect()};
   const overflow=r=>Math.max(0,app.left-r.left,r.right-app.right,app.top-r.top,r.bottom-app.bottom);
   // 숫자와 말은 시작할 때 불투명하고 가장 크다. 이후 원래대로 30%에서 겹침을 잰다.
   const animations=document.getAnimations().filter(a=>{
    if(a.effect.target.closest('#combo')){a.cancel();return false}
    const d=a.effect.getComputedTiming().duration;return d<2000&&d>100
   });
   for(const a of animations){a.pause();a.currentTime=0}
   const peak=new Map();
   for(const a of animations){
    const e=a.effect.target;if(e.matches('.num'))peak.set(e,overflow(rect(e)));
    if(e.id=='link')for(const child of e.children)peak.set(child,overflow(rect(child)))
   }
   for(const a of animations)a.currentTime=a.effect.getComputedTiming().duration*.3;
   m.arrangeText();
   const leaf=[...document.querySelectorAll('#nums .num,#link b,#link span')].filter(e=>!e.children.length&&(origins.has(e.textContent)||labels.includes(e.textContent))&&getComputedStyle(e).visibility!='hidden'&&getComputedStyle(e).opacity>.2);
   const N=[['안내',$('#say')],['연속',c.firstElementChild],...leaf.map(e=>[e.textContent,e])].map(([n,e])=>{
    const r=rect(e),digit=origins.has(n),clip=Math.max(overflow(r),peak.get(e)||0);
    if(clip>0){count.clip++;out.push(`${n} 잘림 ${Math.ceil(clip)}px`)}
    if(digit){
     const [x,y]=origins.get(n),d=Math.hypot(parseFloat(e.style.left)-x,parseFloat(e.style.top)-y);
     count.count++;if(d>70){count.far++;out.push(`${n} 이동 ${d.toFixed(1)}px`)}
    }
    return {n,digit,r:n=='안내'?e.getBoundingClientRect():r}
   });
   const check=(a,b,key)=>{
    const x=Math.min(a.r.right,b.r.right)-Math.max(a.r.left,b.r.left),y=Math.min(a.r.bottom,b.r.bottom)-Math.max(a.r.top,b.r.top);
    if(x>3&&y>5){count[key]++;out.push(`${a.n}×${b.n} ${x|0}x${y|0}`);return true}
   };
   for(let a=0;a<N.length;a++)for(let b=a+1;b<N.length;b++){
    const A=N[a],B=N[b];check(A,B,A.digit!==B.digit?'mixed':A.digit?'digits':'words')
   }
   if(face){
    const {x,y,w,h}=face,F={n:'얼굴',r:{left:app.left+x-w,right:app.left+x+w,top:app.top+y-h,bottom:app.top+y+h}};
    // 고정된 안내와 연속 수를 빼고, 뜨는 말과 외침의 두 줄까지 각각 검사한다.
    for(const n of N.slice(2))if(check(F,n,'face')&&!n.digit&&F.r.top<=app.top&&
     app.bottom-F.r.bottom<n.r.height&&Math.max(F.r.left-app.left,app.right-F.r.right)<n.r.width){
     count.except++;out[out.length-1]+=' (예외: 화면 위에 붙고 아래·양옆 공간 없음)'
    }
   }
   const css=getComputedStyle($('#say')),lines=Math.round((N[0].r.height-parseFloat(css.paddingTop)-parseFloat(css.paddingBottom))/parseFloat(css.lineHeight));
   const missing=[...labels,...D].filter(q=>!N.some(n=>n.n===q));
   count.missing=missing.length;
   return {count,line:[labels.join(' / '),D.join(' '),N.length+'개','안내 '+lines+'줄',boss&&!face?'얼굴 안 보임':'',missing.length?'누락 '+missing.join(', '):'',out.join(', ')||(missing.length?'측정 불완전':'겹침 없음')].filter(Boolean).join(' | ')}
  },{i,boss,test:T[i],guide,hint,words});
  console.log(st,w+'x'+h,boss?'보스':'졸개',data.line);
  for(const k in totals)totals[k]+=data.count[k];
  if(process.env.SNAP==='1'||(process.env.OUT&&process.env.SNAP!=='0'))await snap(`${o}-${boss?i:'mob-'+i}.jpg`)
 }
 for(let i=0;i<3;i++)await scene(i,false);
 console.log('졸개 숫자 70px 초과',totals.far+'/'+totals.count);
 // 실전처럼 각 글의 시작 시각을 다르게 한다. 04의 칭찬 끝부분과 반대 순서도 포함.
 const orders=await p.evaluate(async hint=>{
  const m=await import('/combat.js'),{G,X,me}=__g,$=q=>document.querySelector(q);
  const range=document.createRange(),out=[],count={words:0,mixed:0,digits:0,missing:0,clip:0};
  const app=$('#app').getBoundingClientRect(),nodes='#combo b,#combo span,#say,#praise,#link b,#link span,#nums .num';
  const actions={
   C(){G.combo=60;m.comboUi()},
   L(){m.shout('하늘 가르기',me.H.c,'3단 연속!')},
   A(){m.say(hint,9)},
   N(){for(const [i,n] of [95,100].entries())m.num(X.foes[i+2].pos.clone().setY(2),n,'#ffe36b',1.2)},
   W(){m.num(X.foes[2].pos.clone().setY(2.4),'필살기 준비!','#ffd84d',1.4)}
  };
  for(const [order,times] of [['CALNW',[0,700,870,905,930]],['NLWCA',[0,40,80,125,170]],['WANCL',[0,50,100,155,210]]]){
   m.resetCombat();m.dropCombo();window.lapSeed(100+order.charCodeAt(0));
   const starts=new Map(),seen=new Set(),end=times.at(-1)+370;
   for(const t of [...new Set([...times,...Array.from({length:Math.floor(end/32)+1},(_,i)=>i*32)])].sort((a,b)=>a-b)){
    for(const [a,start] of starts){
     if(a.playState==='idle')continue;
     if(t-start>=a.effect.getTiming().duration){a.cancel();continue}
     a.currentTime=t-start
    }
    const j=times.indexOf(t);
    if(j>=0){
     actions[order[j]]();
     for(const a of document.getAnimations())if(a.effect.target.closest('#praise,#link,#nums,#combo,#say')&&!starts.has(a)){
      a.pause();a.currentTime=0;starts.set(a,t)
     }
    }
    m.arrangeText();
    const boxes=[];
    for(const e of document.querySelectorAll(nodes)){
     const parent=e.closest('#combo,#link')||e,css=getComputedStyle(e);
     if(css.visibility==='hidden'||+css.opacity===0||+getComputedStyle(parent).opacity===0)continue;
     range.selectNodeContents(e);const r=e.id==='say'?e.getBoundingClientRect():range.getBoundingClientRect();
     const n=e.textContent,d=e.matches('.num')&&!isNaN(n);seen.add(n);
     if(r.left<app.left||r.right>app.right||r.top<app.top||r.bottom>app.bottom){count.clip++;out.push(order+' '+t+'ms '+n+' 잘림')}
     for(const q of boxes){
      const x=Math.min(q.r.right,r.right)-Math.max(q.r.left,r.left),y=Math.min(q.r.bottom,r.bottom)-Math.max(q.r.top,r.top);
      if(x>3&&y>5){count[d!==q.d?'mixed':d?'digits':'words']++;out.push(order+' '+t+'ms '+q.n+'×'+n+' '+(x|0)+'x'+(y|0))}
     }
     boxes.push({r,n,d})
    }
   }
   for(const n of ['60','연속','멈출 수 없어!','하늘 가르기','3단 연속!',hint,'필살기 준비!','95','100'])if(!seen.has(n)){
    count.missing++;out.push(order+' 누락 '+n)
   }
  }
  return {count,out:out.slice(0,10)}
 },hint);
 console.log('시간차 3장면',orders.count,orders.out.join(', '));
 for(const k in orders.count)totals[k]+=orders.count[k];
 await p.evaluate(()=>{const g=__g;window.lapSeed(20);g.begin('gaon')});await step(1);
 await p.evaluate(()=>{const g=__g;for(const f of [...g.X.foes])if(f.on)f.free?.();g.me.pos.z=-(g.ST.door+4);g.bossIn()});await step(5);
 for(let i=0;i<T.length;i++)await scene(i,true);
 done=true
}).then(()=>{
 console.log('실행 시간',((Date.now()-started)/1000).toFixed(2)+'초');
 const a=totals,ratio=a.count?(a.far*100/a.count).toFixed(1)+'%':'측정 불가';
 const verdict=!done||a.missing?'측정 불완전':a.words||a.clip||a.digits||a.mixed||a.face>a.except?'불합격':'합격';
 if(verdict!=='합격')process.exitCode=1
 console.log(`합: 말끼리 겹침 ${a.words}, 잘림 ${a.clip}, 얼굴 겹침 ${a.face} (예외 ${a.except}), 숫자가 70px 넘게 밀린 비율 ${ratio} (${a.far}/${a.count}), 숫자끼리 겹침 ${a.digits}, 말과 숫자 겹침 ${a.mixed} (${verdict})`)
})
