// 상황실 아래 줄의 배터리에 숫자를 붙인 두 시안을 지금 화면과 같은 자료로 찍는다. node shot.js <허브> <사용량.json> <그림 폴더>
const PW=require('playwright'),fs=require('fs'),http=require('http'),path=require('path');
const [HUB,UF,OUT]=process.argv.slice(2),X=JSON.parse(fs.readFileSync(UF)),st=JSON.parse(fs.readFileSync(HUB+'/core/workroom/state.json'));
const T={html:'text/html',js:'text/javascript',css:'text/css',json:'application/json',svg:'image/svg+xml',webp:'image/webp',webmanifest:'application/json'};
const css=fs.readFileSync(__dirname+'/배터리-숫자.css','utf8');
const OLD="cell(off(u) ? null : v)}</span>`",NEW="`<span class=\"fubox\">${cell(off(u) ? null : v)}<span class=\"funum\">${off(u) ? '못 씀' : v + '%'}</span></span>`}</span>`";
const low=X.usage.map(u=>u.who==='gem'?{...u,h5:{...u.h5,left:6}}:u.who==='ca'?{...u,wk:{...u.wk,left:100}}:u);
let MB=st.members,V='지금',U=X.usage;
const s=http.createServer((q,r)=>{let p=decodeURIComponent(q.url.split('?')[0]);const js=o=>{r.setHeader('content-type','application/json');r.end(JSON.stringify(o))},t=new Date().toISOString();
 if(p==='/api/radar/me')return js({unlocked:true});if(p==='/api/workroom/state'||p==='/core/workroom/state.json')return js({...st,members:MB,at:t,built:t,updated:t,live:true,asks:[],...X,usage:U});if(p.startsWith('/api/'))return js({asks:[],ok:true});
 if(p.endsWith('/'))p+='index.html';try{let b=fs.readFileSync(path.join(HUB,p));
  if(V!=='지금'&&p.endsWith('/fuel.js')){b=b.toString();if(!b.includes(OLD))throw Error('자리 없음');b=b.replace(OLD,()=>NEW)}
  if(V!=='지금'&&p.endsWith('/fuel.css'))b=b+'\n'+css;
  if(V!=='지금'&&p.endsWith('/me.js'))b=require('./fix.js').me(b.toString());
  if(V!=='지금'&&p.endsWith('/wr.js'))b=require('./fix.js')(b.toString());if(V!=='지금'&&p.endsWith('/wr.css'))b=b+'\n'+fs.readFileSync(__dirname+'/날지-않게.css','utf8');
  if(V==='밑'&&p==='/workroom/index.html')b=b.toString().replace('<html','<html data-fn="under"');
  r.setHeader('content-type',T[p.split('.').pop()]||'application/octet-stream');r.end(b)}catch(e){r.statusCode=404;r.end()}});
const S=[['PC',1920,911],['아이패드',1366,1024],['낮은아이패드',1180,820],['세로아이패드',1024,1366],['휴대폰',390,844],['작은휴대폰',360,740]];
const see=()=>{const bad=[],R=e=>e.getBoundingClientRect(),bt=R(document.querySelector('#bteams')),f=document.querySelector('#fuel');
 const it=[...f.children].filter(e=>R(e).width),bar=[...f.closest('.bar').children].filter(e=>e.id!=='bteams'&&R(e).width);
 for(const e of it){const r=R(e);if(r.right>bt.right+.5||r.bottom>bt.bottom+.5||r.top<bt.top-.5)bad.push('잘림 '+(e.title||e.textContent)+' '+Math.round(r.right-bt.right))}
 const parts=[...f.querySelectorAll('.fu .mav,.fc,.funum,.fu>b,.fu>em,#fuel>b'),...bar].filter(e=>R(e).width);
 parts.forEach((a,i)=>parts.slice(i+1).forEach(b=>{const x=R(a),y=R(b);if(!a.contains(b)&&Math.min(x.right,y.right)-Math.max(x.left,y.left)>.5&&Math.min(x.bottom,y.bottom)-Math.max(x.top,y.top)>.5)bad.push('겹침 '+a.className+'/'+b.className)}));
 const last=it.reduce((m,e)=>Math.max(m,R(e).right),0),nx=bar.filter(e=>R(e).left>=last-1&&Math.abs(R(e).top-R(f).top)<30).map(e=>R(e).left);
 return {bad:[...new Set(bad)],barH:Math.round(R(f.closest('.bar')).height),spare:Math.round((bt.right-last)*10)/10,fn:f.querySelector(".funum")&&getComputedStyle(f.querySelector(".funum")).fontSize,scroll:document.documentElement.scrollWidth-innerWidth}};
(async()=>{await new Promise(k=>s.listen(0,'127.0.0.1',k));const b=await PW.chromium.launch(),url=`http://127.0.0.1:${s.address().port}/workroom/`;
 for(const c of ['보통','낮음'])for(V of ['지금','밑','옆']){U=c==='보통'?X.usage:low;for(const [n,w,h] of S){
  const cx=await b.newContext({viewport:{width:w,height:h},deviceScaleFactor:2,hasTouch:true,isMobile:w<640,locale:'ko-KR',timezoneId:'Asia/Seoul',serviceWorkers:'block'}),p=await cx.newPage();
  await p.goto(url);await p.waitForSelector('#fuel',{timeout:30000,state:'attached'});await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(1500);
  const o=await p.evaluate(see);console.log(c,V,n,JSON.stringify(o));
  await p.locator('.bar:has(#fuel)').screenshot({path:`${OUT}/${c}-${V}-${n}.png`});if(c==='보통'&&/^(아이패드|휴대폰)$/.test(n)){await p.evaluate(()=>scrollTo(0,0));await p.screenshot({path:`${OUT}/전체-${V}-${n}.png`})}
  await cx.close()}}
 await b.close();s.close()})();
