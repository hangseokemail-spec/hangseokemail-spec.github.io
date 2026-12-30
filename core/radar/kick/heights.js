// kick 탭의 줄 높이와 칸 자리를 화면 크기마다 잰다.
// node core/radar/kick/heights.js 1376x948,1376x880,1366x620,834x1110,390x700,320x640
const {chromium}=require('playwright');
const fs=require('fs'),path=require('path'),os=require('os');
const H=path.resolve(__dirname,'../../..');
const kick=fs.readFileSync(H+'/core/radar/kick/tab.html','utf8');
const live=fs.readFileSync(H+'/radar/v3/index.html','utf8');
const m=live.match(/const F=(\{.*?\});\nconst \$/s);
if(!m)throw new Error('radar/v3/index.html에서 F를 찾지 못했습니다.');
const html=fs.readFileSync(H+'/core/radar/v3/front.html','utf8')
 .replace('<!--__KICK__-->',()=>kick).replace('/*__F__*/{}',()=>m[1]);
const sizes=(process.argv[2]||'1366x900').split(',');
const scale=Number(process.argv[3]||1);

async function measure(browser,s){
 const [w,h]=s.split('x').map(Number),wide=w>900&&h>560;
 const p=await browser.newPage({viewport:{width:w,height:h},deviceScaleFactor:scale});
 const base=new Map(),logs=[];
 const fail=(...v)=>{console.error('FAIL',s,...v);process.exitCode=1};
 p.on('pageerror',e=>fail('pageerror',e.message));
 try{
  await p.route('**/*',r=>{
   const u=new URL(r.request().url());
   if(u.host!=='seoks.app')return r.continue();
   if(u.pathname==='/radar/v3/')return r.fulfill({body:html,contentType:'text/html'});
   const f=H+u.pathname;
   return fs.existsSync(f)&&fs.statSync(f).isFile()
    ?r.fulfill({body:fs.readFileSync(f),contentType:f.endsWith('js')?'text/javascript':f.endsWith('json')?'application/json':'text/plain'})
    :r.fulfill({status:404,body:''});
  });
  await p.goto('https://seoks.app/radar/v3/#f5');
  await p.waitForSelector('#f5 .kl button');
  const settle=()=>p.evaluate(async()=>{
   await document.fonts.ready;
   await new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)));
  });
  await settle();
  const buttons=p.locator('#f5 .kl button'),n=await buttons.count();
  if(!n)fail('변화 단추 없음');
  for(let i=0;i<n;i++){
   const tag=await buttons.nth(i).innerText();
   await buttons.nth(i).click();
   await settle();
   for(let page=0;page<2;page++){
    if(page){await p.locator('#f5 [data-kg="1"]').click();await settle()}
    const o=await p.evaluate(()=>{
     const f=document.querySelector('#f5'),q=x=>f.querySelector(x);
     const rows=[...f.querySelectorAll('.kr:not(.hd)')].map(e=>e.getBoundingClientRect().height);
     const boxes={},fonts={};
     for(const x of ['.kh','.kt','.kx','.ka']){
      const e=q(x),r=e&&e.getBoundingClientRect();
      boxes[x]=r&&r.height?[r.top+scrollY,r.bottom+scrollY]:null;
     }
     for(const x of ['.kl button','.kh h1','.kh .so','.kb','.kr.hd','.nm b','.w','.z b','.kr small','.g b','.kv>div','.kx h2','.kx p','.ka p']){
      const e=q(x);if(e)fonts[x]=getComputedStyle(e).fontSize;
     }
     const tabs=document.querySelector('.tabs');
     return {rows,boxes,fonts,tight:f.classList.contains('tight'),two:f.classList.contains('two'),
      rb:f.classList.contains('rb'),p1:f.classList.contains('p1'),zoom:getComputedStyle(f).zoom,
      tabs:[tabs.scrollWidth,tabs.clientWidth],sw:document.documentElement.scrollWidth-innerWidth,
      overflow:f.scrollHeight-f.clientHeight};
    });
    const label=tag+' '+(page+1)+'쪽';
    const round=x=>Math.round(x*100)/100;
    const positions=Object.entries(o.boxes).map(([x,r])=>x+(r?r.map(round).join('~'):' 숨김')).join(' ');
    logs.push([s,label,'줄높이',o.rows.map(round).join(','),'자리',positions,
     '탭줄'+o.tabs.join('/'),'sw'+o.sw,'tight='+o.tight,'two='+o.two,'rb='+o.rb,'zoom='+o.zoom,'넘침'+o.overflow].join(' '));
    if(!page){
     if(!o.rows.length||Math.min(...o.rows)<=0)fail(label,'.kr 표시된 회사 줄 없음');
     else if(Math.max(...o.rows)-Math.min(...o.rows)>1)fail(label,'.kr 높이 차이 1px 초과',o.rows.map(round));
    }
    if(w===390&&o.tabs[0]>o.tabs[1])fail(label,'.tabs 가로 넘침',o.tabs);
    if(wide){
     if(o.overflow>1)fail(label,'세로 넘침',o.overflow);
     if(o.sw>1)fail(label,'가로 넘침',o.sw);
     if(o.p1!==(page===1))fail(label,'쪽 선택 상태',o.p1);
     if(w===1366&&h===620&&!o.two)fail(label,'두 쪽 보기 아님');
     const expected=o.two?(page?['.kh','.kx','.ka']:['.kh','.kt']):['.kh','.kt','.kx','.ka'];
     for(const x of expected)if(!o.boxes[x])fail(label,x,'표시되지 않음');
     const compare=(key,value,tolerance=0)=>{
      const id=page+' '+key;
      if(!base.has(id))base.set(id,{tag,value,min:value,max:value});
      const ref=base.get(id);
      if(typeof value==='number'){
       ref.min=Math.min(ref.min,value);ref.max=Math.max(ref.max,value);
       if(ref.max-ref.min>tolerance)fail(label,key,'범위',round(ref.min),round(ref.max));
      }else if(value!==ref.value)fail(label,key,ref.tag,ref.value,'현재',value);
     };
     for(const key of ['tight','two','rb','zoom'])compare(key,o[key]);
     for(const [x,r] of Object.entries(o.boxes)){
      compare(x+' 표시',!!r);
      if(r){compare(x+' 시작',r[0],0.1);compare(x+' 끝',r[1],0.1)}
     }
     for(const [x,size] of Object.entries(o.fonts))compare(x+' 글자 크기',size);
    }
    await p.screenshot({path:path.join(os.tmpdir(),`k-${s}-${i}${page?'-p1':''}.png`),fullPage:!wide});
    if(!o.two)break;
   }
  }
  console.log(logs.join('\n'));
 }finally{await p.close()}
}

(async()=>{
 const browser=await chromium.launch();
 try{
  await Promise.all(sizes.map(async s=>{
   try{await measure(browser,s)}catch(e){console.error('FAIL',s,e.message);process.exitCode=1}
  }));
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
