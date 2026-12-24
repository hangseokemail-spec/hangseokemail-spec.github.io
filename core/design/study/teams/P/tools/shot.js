// node shot.js <out.jpg> <url> [w] [h] [scrollY] [waitms]
const {chromium}=require('playwright');(async()=>{const [,,o,u,w=1366,h=1024,y=0,t=3500]=process.argv;
const b=await chromium.launch();const c=await b.newContext({viewport:{width:+w,height:+h},locale:'ko-KR',ignoreHTTPSErrors:false});const p=await c.newPage();
try{const r=await p.goto(u,{waitUntil:'domcontentloaded',timeout:45000});await p.waitForTimeout(+t);if(+y){await p.mouse.wheel(0,+y);await p.waitForTimeout(1500)}
await p.screenshot({path:o,type:'jpeg',quality:80});console.log(r&&r.status(),await p.title(),p.url())}catch(e){console.log('ERR',e.message.split('\n')[0],u)}await b.close()})()
