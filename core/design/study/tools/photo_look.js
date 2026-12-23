// node look.js <주소> <저장폴더> [몇 번 내릴지]  : 화면 그림과 큰 그림 주소 목록
const {chromium}=require('playwright');const fs=require('fs');
(async()=>{const [,,u,d,n='6']=process.argv;fs.mkdirSync(d,{recursive:true});
const b=await chromium.launch();const p=await b.newPage({viewport:{width:1366,height:1024}});
let st='';try{const r=await p.goto(u,{waitUntil:'domcontentloaded',timeout:30000});st=r&&r.status();}catch(e){st=String(e).slice(0,120)}
await p.waitForTimeout(2500);
for(let i=0;i<+n;i++){if(i<4)await p.screenshot({path:`${d}/page-${i}.jpg`,type:'jpeg',quality:70});await p.mouse.wheel(0,900);await p.waitForTimeout(500)}
const im=await p.evaluate(()=>[...document.images].filter(i=>i.naturalWidth>300).map(i=>({src:i.currentSrc||i.src,alt:i.alt,w:i.naturalWidth,h:i.naturalHeight,near:(i.closest('figure,a,li,article,div')?.innerText||'').slice(0,160)})));
const ln=await p.evaluate(()=>[...document.links].map(a=>a.innerText.trim().slice(0,60)+' | '+a.href).filter(x=>x.length>15).slice(0,250));
fs.writeFileSync(`${d}/images.json`,JSON.stringify(im,null,1));fs.writeFileSync(`${d}/links.txt`,ln.join('\n'));fs.writeFileSync(`${d}/text.txt`,await p.evaluate(()=>document.body.innerText));
console.log(st,await p.title(),'images',im.length,'links',ln.length);await b.close()})()
