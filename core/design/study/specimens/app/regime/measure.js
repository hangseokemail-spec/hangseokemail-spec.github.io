// 같은 자로 재기: node measure.js <주소나 파일> …   첫 화면(1366×1024)에 보이는 것만
const {chromium}=require('playwright'),path=require('path');
(async()=>{const b=await chromium.launch();const out=[];
for(const u of process.argv.slice(2)){const p=await b.newPage({viewport:{width:1366,height:1024},locale:'ko-KR'});
 await p.goto(/^http/.test(u)?u:'file://'+path.resolve(u));await p.waitForTimeout(/^http/.test(u)?6000:1200);
 const r=await p.evaluate(()=>{const W=innerWidth,H=innerHeight,vis=e=>{const r=e.getBoundingClientRect(),c=getComputedStyle(e);return r.width>0&&r.height>0&&r.bottom>0&&r.top<H&&r.right>0&&r.left<W&&c.visibility!='hidden'&&c.display!='none'&&+c.opacity>0.05};
  const rgb=s=>(s.match(/[\d.]+/g)||[0,0,0]).slice(0,3).map(Number);let tot=0,col=0,max=0,maxT='',small=0,nums=0,sizes={};
  const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let n;
  while(n=w.nextNode()){const t=n.textContent.replace(/\s+/g,'');const e=n.parentElement;if(!t||!e||['SCRIPT','STYLE'].includes(e.tagName)||!vis(e))continue;const c=getComputedStyle(e);
   const isSvg=e instanceof SVGElement;let k=rgb(isSvg?c.fill:c.color);if(c.color=='rgba(0, 0, 0, 0)'&&!isSvg)k=[200,60,160];// 그라데이션 글자
   const f=parseFloat(c.fontSize);tot+=t.length;if(Math.max(...k)-Math.min(...k)>40)col+=t.length;if(f>max){max=f;maxT=t.slice(0,12)}if(f<16.9)small+=t.length;sizes[f]=1;
   nums+=(n.textContent.match(/\d[\d,.]*/g)||[]).length}
  let rad=0;for(const e of document.querySelectorAll('body *')){if(!vis(e))continue;const c=getComputedStyle(e);if(e.tagName=='rect'?(+e.getAttribute('rx')>0):(c.borderTopLeftRadius!='0px'&&!(e instanceof SVGElement)))rad++}
  const tap=[...document.querySelectorAll('a,button,select,input,[role=button],[role=tab],[onclick]')].filter(vis),under=tap.filter(e=>{const r=e.getBoundingClientRect();return r.height<44});
  return {가장큰글자:max,그글:maxT,글자수:tot,색글자비중:+(col/tot*100).toFixed(1),'17px아래글자비중':+(small/tot*100).toFixed(1),글자크기가짓수:Object.keys(sizes).length,둥근값수:rad,숫자수:nums,누를곳:tap.length,'44px아래':under.length,문서높이:document.documentElement.scrollHeight}});
 out.push({u,...r});await p.close()}
console.log(JSON.stringify(out,null,1));await b.close()})();
