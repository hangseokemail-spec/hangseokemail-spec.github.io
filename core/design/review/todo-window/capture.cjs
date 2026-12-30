// 저장소 루트의 PowerShell에서 설치된 두 브라우저로 시험한다.
// NODE_PATH=<playwright가 있는 node_modules> node core/design/review/todo-window/capture.cjs   (webkit은 offline이면 file://을 못 연다)
// Chrome의 두 그림은 index.html 옆에 남기고 WebKit 그림은 크기만 검사한다.
const {chromium,webkit}=require('playwright');
const {strict:assert}=require('node:assert');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const fs=require('node:fs');
const url=pathToFileURL(path.join(__dirname,'index.html')).href;
const screens=[['ipad',1366,1024],['phone',390,844]];
const temp=fs.mkdtempSync(path.resolve(__dirname,'../../../../.todo-window-test-'));
process.env.TEMP=process.env.TMP=process.env.TMPDIR=temp;
async function exercise(browser,engine,[name,width,height]){
  const tag=engine+' '+name,issues=[];
  const ctx=await browser.newContext({viewport:{width,height},deviceScaleFactor:1,hasTouch:true,isMobile:true,locale:'ko-KR',offline:engine==='chrome'});
  const page=await ctx.newPage();
  page.setDefaultTimeout(6000);
  page.on('pageerror',e=>issues.push(String(e)));
  page.on('request',r=>{if(/^https?:/.test(r.url()))issues.push('network')});
  page.on('popup',()=>issues.push('popup'));
  const get=id=>page.locator('[data-id="'+id+'"]');
  const tap=id=>get(id).tap();
  const live=()=>page.locator('.live').textContent();
  const rows=()=>page.locator('[data-id^="row"]').count();
  const selected=id=>get(id).getAttribute('aria-pressed');
  const drawn=()=>page.locator('canvas').evaluate(c=>c.toDataURL());
  const save=async()=>{
    const file=name+'-'+width+'x'+height+'.png';
    const bytes=await page.screenshot({animations:'disabled'});
    assert.equal(bytes.readUInt32BE(16),width);assert.equal(bytes.readUInt32BE(20),height)
    if(engine==='chrome')fs.writeFileSync(path.join(__dirname,file),bytes);
  };
  try {
    await page.goto(url);await get('row0').waitFor();
    assert.equal(await rows(),3);
    await tap('row0');
    assert.equal(page.url(),url);
    assert.equal(await page.getByRole('dialog').count(),1);
    assert.equal(await get('done').isDisabled(),true);
    for(const id of ['pick0','pick1','done','close']){
      const b=await get(id).boundingBox();
      assert(b&&b.width>=44&&b.height>=44&&b.y>=0&&b.y+b.height<=height&&b.x>=0&&b.x+b.width<=width,id)
    }
    const before=await drawn();
    await tap('pick0');
    assert.equal(await selected('pick0'),'true');assert.equal(await get('done').isEnabled(),true);
    assert(before!==await drawn());await save();
    await tap('pick1');assert.equal(await selected('pick1'),'true');assert.equal(await selected('pick0'),'false');
    await tap('close');assert.equal(await rows(),3);
    console.log(tag,'1 PASS direct choice + immediate paint, cancel');
    await tap('fail');await tap('row0');await tap('pick1');assert.equal(await selected('pick1'),'true');
    await tap('done');assert.equal(await get('row0').count(),0);assert.equal(await rows(),2);assert((await live()).includes('저장 중'));
    await get('retry').waitFor();assert((await live()).includes('저장하지 못했어요'));assert.equal(await rows(),3);
    assert((await get('row0').boundingBox()).y<(await get('row1').boundingBox()).y);
    await tap('retry');assert.equal(await selected('pick1'),'true');
    console.log(tag,'2 PASS optimistic removal, failure restored row and count, alert, retry draft');
    await tap('done');assert.equal(await rows(),2);assert.equal(await get('row0').count(),0);
    await tap('row1');assert.equal(await get('done').isEnabled(),true);await tap('done');assert.equal(await rows(),1);
    await tap('row2');await get('note').fill('   ');assert.equal(await get('done').isDisabled(),true);
    await get('note').fill('겨울 숲 산책');assert.equal(await get('done').isEnabled(),true);
    await tap('done');assert.equal(await rows(),0);assert((await live()).includes('저장 중'));
    await page.waitForFunction(()=>!document.querySelector('.live').textContent.includes('저장 중'));
    assert.equal(await rows(),0);assert.equal(await get('retry').count(),0);assert.equal(page.url(),url);
    assert.equal(ctx.pages().length,1);assert.deepEqual(issues,[]);
    console.log(tag,'3 PASS all three completed, zero rows after save, no navigation or network');
  }finally{await ctx.close()}
}
async function run(engine,type){
  const browser=await type.launch({headless:true});
  try{
    const results=await Promise.allSettled(screens.map(size=>exercise(browser,engine,size)));
    for(const r of results)if(r.status==='rejected'){console.error(engine,r.reason);process.exitCode=1}
  }finally{await browser.close()}
}
Promise.allSettled([run('chrome',chromium),run('webkit',webkit)]).then(results=>{
  for(const r of results)if(r.status==='rejected'){console.error(r.reason);process.exitCode=1}
}).finally(()=>{
  if(path.dirname(temp)===path.resolve(__dirname,'../../../..') && path.basename(temp).startsWith('.todo-window-test-')){
    fs.rmSync(temp,{recursive:true,force:true,maxRetries:3});
  }
});
