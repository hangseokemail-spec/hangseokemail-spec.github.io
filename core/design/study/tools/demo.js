// 내 실물 찍기: node demo.js <demo.html> <demo.jpg> [가로 1366] [세로 1024]   화면 밖으로 넘친 글과 콘솔 오류도 알린다
const {chromium}=require('playwright'),path=require('path');
(async()=>{const [,,f,o,w=1366,h=1024]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:+w,height:+h}});
 p.on('pageerror',e=>console.log('오류',e.message));p.on('request',r=>{if(!/^(file|data|blob)/.test(r.url()))console.log('바깥 파일!',r.url())});
 await p.goto('file://'+path.resolve(f));await p.waitForTimeout(1500);await p.screenshot({path:o,type:'jpeg',quality:80});
 console.log(await p.evaluate(()=>{const d=document.documentElement;const cut=[...document.querySelectorAll('body *')].filter(e=>e.childElementCount==0&&e.textContent.trim()&&e.scrollWidth>e.clientWidth+2&&getComputedStyle(e).display!='inline').slice(0,8).map(e=>e.textContent.trim().slice(0,30));return JSON.stringify({문서:[d.scrollWidth,d.scrollHeight],넘친글:cut})}));await b.close()})();
