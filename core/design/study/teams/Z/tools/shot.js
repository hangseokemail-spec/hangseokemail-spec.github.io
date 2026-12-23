// 우리 견본 찍기와 넘침 보기: node shot.js <demo.html> <나갈.jpg> [폭x높이=1366x1024] [배율=1]
const {chromium}=require('playwright'),path=require('path');
(async()=>{const [,,f,o,s='1366x1024',k='1']=process.argv,[w,h]=s.split('x').map(Number);
const b=await chromium.launch(),p=await b.newPage({viewport:{width:w,height:h},deviceScaleFactor:+k});
await p.goto('file://'+path.resolve(f));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);
console.log(JSON.stringify(await p.evaluate(()=>{const D=document.documentElement,r={문서:[D.scrollWidth,D.scrollHeight],화면:[innerWidth,innerHeight],넘친글:[],작은글px:[]};
for(const e of document.querySelectorAll('body *')){const t=[...e.childNodes].some(n=>n.nodeType==3&&n.data.trim());if(!t||e.closest('script,style,svg'))continue;const c=e.getBoundingClientRect(),z=parseFloat(getComputedStyle(e).fontSize);
if(e.scrollWidth>e.clientWidth+2&&e.clientWidth||c.right>innerWidth+1||c.bottom>innerHeight+1||c.left<-1||c.top<-1)r.넘친글.push(e.textContent.trim().slice(0,30));if(z<14)r.작은글px.push(z+' '+e.textContent.trim().slice(0,16))}
r.넘친글=r.넘친글.slice(0,12);r.작은글px=r.작은글px.slice(0,8);return r})));
await p.screenshot({path:o,type:'jpeg',quality:80});await b.close()})();
