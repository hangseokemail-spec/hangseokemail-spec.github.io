// 12/24 독립 검토에서 나온 것: 가로 결과 창 밀기, 「나만 볼래요」, 보스를 잡고 그만하기
// 켜기: 저장소 뿌리에서 python3 -m http.server 7105 --bind 127.0.0.1 뒤 node city-monster/test/browser/review.js
const L=require('./lib');let ok=0,bad=0;const T=(n,c,x)=>{c?ok++:bad++;console.log(c?'통과':'실패',n,x===undefined?'':JSON.stringify(x))};
const old=()=>{if(!localStorage.getItem('hf-cur')){localStorage.setItem('hf-profiles','["점검"]');localStorage.setItem('hf-cur','"점검"');localStorage.setItem('hf-tut-dodge-점검','1')}};
(async()=>{const b=await L.launch();
 for(const size of[[852,393],[667,375]]){const s=await L.open(b,{size}),{ev,w}=s;
  for(const[id,run]of[['over',()=>{G.score=500;G.kills=2;die(0)}],['clear',()=>{G.score=500;stageClear()}]]){
   await ev(()=>__cm.play('forest'));await w(400);await ev(run);await w(2600);
   const q=await ev(id=>{const c=document.querySelector('#'+id+' .card'),r=c.getBoundingClientRect();return{x:r.left+r.width/2,y:r.top+r.height*.7,sh:c.scrollHeight,ch:c.clientHeight}},id);
   for(let i=0;i<3;i++){await s.drag(q.x,q.y,q.x,q.y-220,10);await w(500)}
   const last=await ev(id=>{const a=[...document.querySelectorAll('#'+id+' .card button')].filter(e=>e.offsetWidth&&getComputedStyle(e).display!=='none').at(-1),r=a.getBoundingClientRect(),h=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return{t:a.textContent,hit:h===a||a.contains(h),bottom:Math.round(r.bottom),H:innerHeight}},id);
   T(size.join('x')+' '+id+' 마지막 단추에 손이 닿음',last.hit,{...last,sh:q.sh,ch:q.ch});await s.shot('r-'+size[0]+'-'+id);await ev(()=>endGame())}
  await s.c.close()}
 const api={posts:[]},s=await L.open(b,{init:old,api}),{ev,w,p}=s;
 const fin=async()=>{await ev(()=>__cm.play('forest'));await w(400);await ev(()=>{G.score=500;G.kills=2;die(1)});await w(700)};
 await fin();await p.tap('#shA .ghost');await w(200);T('「나만 볼래요」를 누르면 기다리던 기록을 지움',await ev(()=>ld('hf-rankq',[]).length)===0);
 await fin();await ev(()=>{endGame();setShare(1)});await w(400);T('나중에 켜도 그동안의 기록은 안 보냄',api.posts.length===0,api.posts.length);
 await fin();T('켠 뒤 새 기록은 보냄',api.posts.length===1,api.posts.length);
 await ev(()=>{endGame();sv('hf-share-점검',-1)});await fin();T('답이 없으면 쌓지 않음',await ev(()=>ld('hf-rankq',[]).length)===0&&api.posts.length===1);
 await ev(()=>{endGame();__cm.play('forest')});await w(400);await ev(()=>{G.score=800;G.kills=G.goal;G.bossDone=true;later(stageClear,1200);$('quit').onclick()});await w(300);
 const a=await ev(()=>[getComputedStyle($('clear')).display,G.score]);await w(1800);const c=await ev(()=>G.score);T('보스를 잡고 그만하면 클리어로 한 번만 남음',a[0]==='flex'&&a[1]===c&&await ev(()=>Object.keys(clears).length)===1,[a,c]);
 T('오류 0',s.errs.length===0,s.errs);await b.close();console.log('합계',ok,'통과',bad,'실패');process.exit(bad?1:0)})().catch(e=>{console.log('FAIL',e);process.exit(1)});
