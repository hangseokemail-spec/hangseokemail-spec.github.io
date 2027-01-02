// node shot.js <html> <png> [폭] [높이]
const {chromium}=require('playwright');(async()=>{const [,,f,o,w=1366,h=1024]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:+w,height:+h},deviceScaleFactor:2});
await p.goto('file://'+require('path').resolve(f));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(600);
console.log(await p.evaluate(()=>[document.documentElement.scrollHeight,document.documentElement.scrollWidth,[...document.fonts].filter(f=>f.status=='loaded').length,[...document.querySelectorAll('h1,h2,h3,h4,p,span,b,td,.map i')].filter(e=>e.scrollWidth>e.clientWidth+1&&e.clientWidth).map(e=>e.innerText.slice(0,20))]));
await p.screenshot({path:o,fullPage:true});await b.close()})()
