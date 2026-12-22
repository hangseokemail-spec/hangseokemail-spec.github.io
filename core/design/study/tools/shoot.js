// 바깥 화면 찍기: node shoot.js <목록.json> <저장 폴더>   결과 index.json, <id>-1.jpg…, <id>.style.json
const {chromium}=require('playwright'),fs=require('fs');
const py=fs.readFileSync('/home/user/refs/cap.py','utf8');
const STYLE=py.split('STYLE = r"""')[1].split('"""')[0].trim();
const VIEW={ipad:[1366,1024,false],pc:[1440,900,false],phone:[390,844,true]};
const NO=['Reject all','Reject All','Reject','Decline all','Decline','Necessary only','Only necessary','Refuser','Tout refuser','Alle ablehnen','Rifiuta','Rechazar','拒否','모두 거부','Accept all','Accept All','Accept','I agree','Got it','동의','확인'];
(async()=>{
 const [,,L,D]=process.argv;fs.mkdirSync(D,{recursive:true});const items=JSON.parse(fs.readFileSync(L)),out=[];
 // 브라우저가 몰려 화면이 덜 뜨는 일을 막는 자리표 셋
 let slot=null;while(slot===null){for(const n of [1,2,3]){const f='/tmp/shoot-slot-'+n;try{if(fs.existsSync(f)){const id=+fs.readFileSync(f);let on=true;try{process.kill(id,0)}catch{on=false}if(!on)fs.unlinkSync(f)}fs.writeFileSync(f,String(process.pid),{flag:'wx'});slot=f;break}catch{}}if(slot===null)await new Promise(r=>setTimeout(r,1500))}
 process.on('exit',()=>{try{fs.unlinkSync(slot)}catch{}});
 const br=await chromium.launch();
 const one=async it=>{const r={...it,at:new Date(Date.now()+324e5).toISOString().slice(0,19)+'+09:00'};
  const [w,h,m]=VIEW[it.view||'ipad'];const cx=await br.newContext({viewport:{width:w,height:h},isMobile:m,hasTouch:m,locale:it.lang||'en-US'});
  try{const p=await cx.newPage();const q=await p.goto(it.url,{waitUntil:'domcontentloaded',timeout:30000});await p.waitForTimeout(it.wait||3500);
   for(const t of NO){const b=p.getByRole('button',{name:t,exact:true}).first();if(await b.isVisible().catch(()=>false)){await b.click({timeout:1200}).catch(()=>{});await p.waitForTimeout(400);break}}
   if(it.click){await p.click(it.click,{timeout:6000});await p.waitForTimeout(1500)}
   const files=[];for(let i=0;i<Math.min(it.screens||3,8);i++){const f=`${it.id}-${i+1}.jpg`;await p.screenshot({path:`${D}/${f}`,type:'jpeg',quality:68});files.push(f);
    const y=await p.evaluate('scrollY');await p.mouse.move(w/2,h/2);await p.mouse.wheel(0,Math.round(h*.92));await p.waitForTimeout(1000);
    if(await p.evaluate('scrollY')===y)break}
   fs.writeFileSync(`${D}/${it.id}.style.json`,JSON.stringify(await p.evaluate(`(${STYLE})()`),null,0));
   Object.assign(r,{ok:!!q&&q.status()<400,status:q&&q.status(),final:p.url(),title:(await p.title()).slice(0,120),files});
  }catch(e){Object.assign(r,{ok:false,why:String(e.message).split('\n')[0].slice(0,160)})}
  await cx.close();out.push(r);console.log(r.id,r.ok?'OK':'X',r.status||'',r.why||'')};
 const q=[...items];await Promise.all([0,1].map(async()=>{while(q.length)await one(q.shift())}));
 await br.close();fs.writeFileSync(`${D}/index.json`,JSON.stringify(out,null,1));
})();
