// 스스로 해 보는 시험: 길을 따라 걷고, 가까운 상대에게 다가가 때리고, 연속기와 필살기를 쓰고, 가끔 피한다
const run=require('./play');const hero=process.argv[2]||'gaon',max=+process.argv[3]||300,skillP=+(process.argv[4]??.75),shots=(process.argv[5]||'').split(',').filter(Boolean).map(Number);
run({width:440,height:956},async({p,snap})=>{await p.click(`[data-k=${hero}]`);await p.click('#go');await p.evaluate(sk=>{const g=__g;let n=0;window.EV=[];const base=g.G;
 window.bot=()=>{const{G,X,inp}=g,me=X.me;n++;if(G.mode=='charm'){const c=document.querySelector('#cards button');EV.push('부적 '+c.querySelector('b').textContent);c.click();return}if(G.mode!='fight'){inp.x=inp.y=0;inp.atk=false;return}
  let b=null,d=99;for(const f of X.foes){if(!f.on)continue;const q=Math.hypot(f.pos.x-me.pos.x,f.pos.z-me.pos.z)-f.r;if(q<d){d=q;b=f}}if(G.phase=='walk'&&d>2.5)b=null;
  if(!b){inp.atk=false;const tx=g.cx(me.pos.z-2)-me.pos.x;inp.x=Math.max(-.7,Math.min(.7,tx));inp.y=-1;if(X.drops.length&&n%2)0;return}
  const r=me.k=='cho'?5:1.3,dx=b.pos.x-me.pos.x,dz=b.pos.z-me.pos.z,l=Math.hypot(dx,dz)||1;if(d>r){inp.x=dx/l;inp.y=dz/l}else inp.x=inp.y=0;if(d>=r+1&&me.k!='woong')inp.atk=false;
  if(d<r+1){if(me.k=='woong'){if(!inp.atk&&n%9==0){inp.atk=true;inp.atkT=G.t}else if(inp.atk&&(me.st!='chg'?n%9==4&&n%36>9:me.lv>=2+(n%2)))inp.atk=false}else{inp.atk=n%8<3;if(n%8==0)inp.atkT=G.t}}
  const near=X.fx.live.some(e=>e.m.userData.k?.startsWith('w')&&e.t>.45&&Math.hypot(e.m.position.x-me.pos.x,e.m.position.z-me.pos.z)<2.8);
  // 멀리 던지는 스킬은 다가가며 쓰고, 버티는 스킬의 첫 단계는 예고가 가까울 때(없으면 2초에 한 번) 쓴다
  if(n%18==0&&Math.random()<sk){const q=me.sl,ok=i=>q[i].cd<=0&&d<(q[i].id==4?9:4)&&(q[i].id!=5||q[i].win>0||near||n%120<18);const i=q[0].win>0?0:q[1].win>0?1:ok(0)?0:ok(1)?1:-1;if(i>=0&&d<9)g.skill(i)}
  if(G.ult>=1&&n%30==0&&d<5)g.skill(2);
  if(n%10==0){const w=X.fx.live.some(e=>e.m.userData.k?.startsWith('w')&&e.t>.72&&Math.hypot(e.m.position.x-me.pos.x,e.m.position.z-me.pos.z)<2.6);if(w&&Math.random()<.45)g.dodge()}}},skillP);
 // DRAW=1 이면 그리기 횟수도 잰다(느림)
 if(process.env.DRAW)await p.evaluate(()=>{window.DRAW=[]});
 let last='',c=0,si=0;const t0=Date.now();const cap=[];let nid=0;for(let i=0;i<max*2;i++){const st=await p.evaluate(want=>{const{G,X}=__g;let hit=0;for(let k=0;k<30;k++){bot();__g.step(1/60);if(window.DRAW&&k%6==0){const g=__g,q=g.rn.info;q.autoReset=false;q.reset();g.render();const c={};for(const e of X.fx.live)c[e.m.userData.k]=(c[e.m.userData.k]||0)+1;DRAW.push([q.render.calls,q.render.triangles,X.me.st,JSON.stringify(c)])}if(want&&(G.fk>.85||X.me?.st=='ult')){hit=1;break}}return{m:G.mode,ph:G.phase,t:G.time,z:G.zone,hurt:G.hurt,falls:G.falls,best:G.best,ch:G.chains,k:G.kills,ult:G.ult,hp:X.me?.hp,o:G.order.join(','),u:-X.me.pos.z,left:G.left,hit,cr:X.boss?.cr.map(c=>c.hp|0).join('/'),rule:G.rule}},shots.length>0);
  const key=[st.m,st.ph,st.z,st.o].join('|');if(key!=last){last=key;console.log(st.t.toFixed(1),key,'u',st.u.toFixed(0),'다침',st.hurt,'쓰러짐',st.falls,'연속',st.best,'연속기',st.ch,'잡음',st.k)}
  if(shots.length&&(st.hit&&Math.random()<shots[0]||i%shots[1]==0)&&nid<24){await snap('b'+nid+++'.jpg')}
  if(st.m=='end'){await p.waitForTimeout(3500);await snap('end.jpg');console.log('끝',JSON.stringify(st),await p.evaluate(()=>document.querySelector('#end').innerText.replace(/\n+/g,' ')));break}if(i==max*2-1)console.log('시간 끝',JSON.stringify(st))}
 if(process.env.DRAW)console.log(await p.evaluate(()=>{const A=DRAW.sort((a,b)=>b[0]-a[0]);return'그리기 가운데 '+A[A.length>>1][0]+', 120 넘은 때 '+(A.filter(a=>a[0]>120).length/A.length*100).toFixed(1)+'%\n'+[0,20,60].map(i=>A[i].join(' ')).join('\n')}));
 console.log('실제',(Date.now()-t0)/1000,nid)})
