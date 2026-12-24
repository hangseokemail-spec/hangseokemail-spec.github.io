// 카드와 한 장을 찍는다: node shot.js [elements 폴더] [저장 배율]
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{const E=process.argv[2]||path.join(__dirname,'../../../elements');const b=await chromium.launch();const p=await b.newPage({viewport:{width:1366,height:1024}});
for(const d of fs.readdirSync(E).filter(x=>x.startsWith('t-'))){await p.goto('file://'+path.resolve(E,d,'demo.html'));await p.addStyleTag({content:'.b,.p{animation:none!important}'});await p.evaluate(()=>document.fonts.ready);
const o=await p.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight]);if(o[0]>1366||o[1]>1024)console.log(d,'넘침',o);await p.screenshot({path:path.join(E,d,'demo.jpg'),type:'jpeg',quality:82});}
await b.close()})();
