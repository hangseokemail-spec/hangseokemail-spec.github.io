import {createRequire} from 'module';import fs from 'fs';const require=createRequire('/opt/node22/lib/node_modules/');const {chromium}=require('playwright');
const L=JSON.parse(fs.readFileSync('ig_list_all.json'));const J=[];for(const z in L)for(const a of L[z])if(!fs.existsSync(`ig/${a}.json`))J.push([z,a]);
// 분야를 섞어 차례를 정한다
J.sort((x,y)=>L[x[0]].indexOf(x[1])-L[y[0]].indexOf(y[1]));
const b=await chromium.launch();const T0=Date.now();let n=0,wall=0;
async function w(){const c=await b.newContext({viewport:{width:600,height:900},locale:'en-US'});await c.route('**/*',r=>['media','font'].includes(r.request().resourceType())?r.abort():r.continue());const p=await c.newPage();
while(J.length&&wall<8){const [z,a]=J.shift();try{await p.goto(`https://www.instagram.com/${a}/embed/`,{waitUntil:'networkidle',timeout:30000}).catch(()=>{});
const head=await p.evaluate(()=>document.body.innerText.slice(0,200));const im=await p.$$('img');const o={a,z,head,posts:[]};
if(im.length<2){if(/login|wait|try again/i.test(p.url()+head))wall++;fs.writeFileSync(`ig/${a}.json`,JSON.stringify(o));continue}
for(let k=1;k<Math.min(im.length,7);k++){const alt=await im[k].getAttribute('alt'),src=await im[k].getAttribute('src');
const [pop]=await Promise.all([c.waitForEvent('page',{timeout:5000}).catch(()=>null),im[k].click({force:true}).catch(()=>{})]);if(!pop)continue;const m=pop.url().match(/\/(p|reel)\/([\w-]+)/);await pop.close();if(!m)continue;
const r=await c.request.get(src).catch(()=>null);if(r&&r.ok())fs.writeFileSync(`ig/img/${m[2]}.jpg`,await r.body());o.posts.push({c:m[2],kind:m[1],alt})}
for(const q of o.posts){await p.goto(`https://www.instagram.com/p/${q.c}/embed/captioned/`,{waitUntil:'networkidle',timeout:25000}).catch(()=>{});const t=await p.evaluate(()=>document.body.innerText);
const l=t.match(/([\d,.]+[KM]?) likes/);q.likes=l?l[1]:null;const v=t.match(/([\d,.]+[KM]?) views/);q.views=v?v[1]:null;const cm=t.match(/View all ([\d,]+) comments/);q.com=cm?+cm[1].replace(/,/g,''):null;q.time=await p.evaluate(()=>document.querySelector('time')?.dateTime||null);q.multi=await p.evaluate(()=>!!document.querySelector('[aria-label="Next"]'))}
fs.writeFileSync(`ig/${a}.json`,JSON.stringify(o));n++;if(n%10==0)console.log(n,J.length,Math.round((Date.now()-T0)/1000)+'s',a,JSON.stringify(o.posts[0]).slice(0,200))}catch(e){console.log(a,e.message.slice(0,100))}}
await c.close()}
await Promise.all([w(),w(),w()]);console.log('끝',n,'벽',wall);await b.close()
