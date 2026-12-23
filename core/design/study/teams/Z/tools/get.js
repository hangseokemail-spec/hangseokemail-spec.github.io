// 화면을 보거나 그림 주소를 뽑기(curl이 막히거나 스크립트로 뜨는 곳)
//   node get.js shot <주소> <나갈.jpg> [넘길 화면 수]     node get.js imgs <주소> [가장 작은 폭=300]
const {chromium}=require('playwright');
(async()=>{const [,,m,u,a,n]=process.argv,b=await chromium.launch(),p=await b.newPage({viewport:{width:1440,height:1000},userAgent:'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/130 Safari/537.36'});
const q=await p.goto(u,{waitUntil:'domcontentloaded',timeout:45000});await p.waitForTimeout(3500);
for(const t of ['Reject all','Reject All','Decline','Accept all','Accept All','Accept','I agree','Got it','동의','확인','OK']){const e=p.getByRole('button',{name:t,exact:true}).first();if(await e.isVisible().catch(()=>0)){await e.click({timeout:1200}).catch(()=>{});break}}
console.log(q&&q.status(),await p.title(),p.url());
if(m==='shot'){for(let i=0;i<(+n||1);i++){await p.screenshot({path:i?a.replace(/(\.\w+)$/,`-${i+1}$1`):a,type:'jpeg',quality:80});await p.mouse.move(700,500);await p.mouse.wheel(0,900);await p.waitForTimeout(1200)}}
else{for(let i=0;i<12;i++){await p.mouse.wheel(0,1200);await p.waitForTimeout(350)}
for(const x of await p.evaluate(w=>[...new Map([...document.images].filter(i=>i.naturalWidth>=w).map(i=>[i.currentSrc||i.src,[i.naturalWidth,i.naturalHeight,(i.alt||'').slice(0,80)]]))].map(([k,v])=>v.join(' ')+' '+k),+a||300))console.log(x)}
await b.close()})().catch(e=>{console.error(String(e).slice(0,200));process.exit(1)});
