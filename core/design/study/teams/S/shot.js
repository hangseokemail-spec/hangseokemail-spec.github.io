// node shot.js <주소|파일> <저장이름(확장자 없이)> [--n 화면수] [--wait ms] [--w 1366] [--h 1024] [--el css] [--full] [--scale 1] [--click css] [--reduce]
const {chromium}=require('playwright'),fs=require('fs');const a=process.argv.slice(2);const o=(k,d)=>{const i=a.indexOf('--'+k);return i<0?d:a[i+1]};const f=k=>a.includes('--'+k);
(async()=>{let slot;const free=()=>{try{fs.unlinkSync(slot)}catch{}};while(!slot){for(let n=1;n<=5;n++){const p='/tmp/vslot-'+n;try{if(fs.existsSync(p)){try{process.kill(+fs.readFileSync(p,'utf8'),0)}catch{fs.unlinkSync(p)}}fs.writeFileSync(p,String(process.pid),{flag:'wx'});slot=p;break}catch{}}if(!slot)await new Promise(r=>setTimeout(r,700))}process.on('exit',free);
const u=/^https?:/.test(a[0])?a[0]:'file://'+require('path').resolve(a[0]);const local=u.startsWith('file');
const b=await chromium.launch();try{const c=await b.newContext({viewport:{width:+o('w',1366),height:+o('h',1024)},deviceScaleFactor:+o('scale',1),reducedMotion:f('reduce')?'reduce':'no-preference'});const p=await c.newPage();const errs=[];p.on('pageerror',e=>errs.push(e.message));
const r=await p.goto(u,{waitUntil:'domcontentloaded',timeout:30000});await p.waitForTimeout(+o('wait',local?600:3500));
if(!local)for(const t of ['Reject all','Reject All','Decline','Necessary only','Accept all','Accept All','Accept','I agree','Got it','동의','확인']){const x=p.getByRole('button',{name:t,exact:true}).first();if(await x.isVisible().catch(()=>false)){await x.click({timeout:1200}).catch(()=>{});await p.waitForTimeout(400);break}}
if(o('click')){await p.click(o('click'),{timeout:5000});await p.waitForTimeout(900)}
const S=(path,x={})=>p.screenshot({path,type:'jpeg',quality:80,...x});const out=[];
if(o('el')){await p.locator(o('el')).first().screenshot({path:a[1]+'.jpg',type:'jpeg',quality:82});out.push(a[1]+'.jpg')}
else if(f('full')){await S(a[1]+'.jpg',{fullPage:true});out.push(a[1]+'.jpg')}
else{const n=+o('n',1);for(let i=0;i<n;i++){const q=n>1?`${a[1]}-${i+1}.jpg`:a[1]+'.jpg';await S(q);out.push(q);if(n>1){await p.mouse.move(683,500);await p.mouse.wheel(0,Math.round(+o('h',1024)*.92));await p.waitForTimeout(900)}}}
console.log(JSON.stringify({status:r&&r.status(),title:(await p.title()).slice(0,120),url:p.url(),over:await p.evaluate('[document.documentElement.scrollWidth-innerWidth,document.documentElement.scrollHeight-innerHeight]'),errs,out}))}catch(e){console.log('실패',e.message.split('\n')[0])}await b.close()})()
