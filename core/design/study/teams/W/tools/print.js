// 인쇄 보기: node print.js <폴더> [...] → /tmp/print/<이름>.pdf 와 흑백 그림 <이름>-1.png. 한 쪽인지도 알린다
const {chromium}=require('playwright'),path=require('path'),fs=require('fs'),{execFileSync:x}=require('child_process');
(async()=>{fs.mkdirSync('/tmp/print',{recursive:true});const b=await chromium.launch();
 for(const d of process.argv.slice(2)){const n=path.basename(path.resolve(d)),f='/tmp/print/'+n,p=await b.newPage({viewport:{width:1366,height:1024}});
  await p.goto('file://'+path.resolve(d,'demo.html'));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1000);
  await p.pdf({path:f+'.pdf',preferCSSPageSize:true,printBackground:true,format:'A4'});
  x('pdftoppm',['-gray','-r','80','-png',f+'.pdf',f]);
  console.log(n,x('pdfinfo',[f+'.pdf']).toString().match(/Pages:.*|Page size:.*/g).join(' / '),fs.readdirSync('/tmp/print').filter(v=>v.startsWith(n+'-')).join(' '));await p.close()}
 await b.close()})();
