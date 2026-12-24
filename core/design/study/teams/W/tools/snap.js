// 실물 찍기: node snap.js <폴더> [...]  → 폴더마다 demo.html을 1366×1024로 찍어 demo.jpg. 넘침과 콘솔 오류도 알린다
const {chromium}=require('playwright'),fs=require('fs'),path=require('path');
(async()=>{const b=await chromium.launch();
 for(const d of process.argv.slice(2)){const p=await b.newPage({viewport:{width:1366,height:1024}}),err=[];
  p.on('pageerror',e=>err.push(e.message));p.on('request',r=>{if(!/^(file|data|blob):/.test(r.url()))err.push('바깥 부름 '+r.url())});
  await p.goto('file://'+path.resolve(d,'demo.html'));await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1200);
  await p.screenshot({path:path.join(d,'demo.jpg'),type:'jpeg',quality:86});
  const o=await p.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight]);
  console.log(d,(o[0]>1366||o[1]>1024)?'넘침 '+o:'한 화면 맞음',err.join(' / ')||'오류 없음');await p.close()}
 await b.close()})();
