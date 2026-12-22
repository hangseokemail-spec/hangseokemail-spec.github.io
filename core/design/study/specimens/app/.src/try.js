const {chromium}=require('playwright');
(async()=>{const b=await chromium.launch(),p=await b.newPage({viewport:{width:1366,height:1024}}),U=n=>'file:///home/user/study/specimens/app/버스-'+n+'/index.html';
p.on('pageerror',e=>console.log('오류',e.message));
await p.goto(U('persuade'));const seen=[];
for(const n of await p.$$eval('.hit',a=>a.map(e=>e.dataset.n))){const q=await p.$eval(`.hit[data-n="${n}"]`,e=>{const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]});await p.mouse.click(...q);
 const r=await p.evaluate(()=>{const l=document.querySelector('.l'),x=document.querySelector('#x').getBoundingClientRect(),f=document.querySelector('.ft').getBoundingClientRect();return[document.querySelector('#n').textContent,[...l.querySelectorAll('h1,.w span,.big,.hr p b')].some(e=>{const g=document.createRange();g.selectNodeContents(e);return g.getBoundingClientRect().right>390}),x.bottom>f.top]});
 if(r[0]!=n||r[1]||r[2])console.log('이상',n,r);seen.push(n)}
console.log('누른 정류장',seen.length);
const tap=async n=>{const q=await p.$eval(`.hit[data-n="${n}"]`,e=>{const r=e.getBoundingClientRect();return[r.x+r.width/2,r.y+r.height/2]});await p.mouse.click(...q)};
await tap('남부시장');await p.screenshot({path:'/tmp/p1.png'});await tap('저수지');await p.screenshot({path:'/tmp/p3.png'});await tap('남부환승센터');await p.click('#s0');await p.waitForTimeout(400);await p.screenshot({path:'/tmp/p2.png'});
await p.goto(U('decide'));await p.mouse.move(730,300);await p.mouse.down();await p.mouse.move(730,510,{steps:5});await p.mouse.up();await p.click('#no');await p.waitForTimeout(300);await p.screenshot({path:'/tmp/d1.png'});
await b.close()})()
