const {chromium}=require('playwright'),http=require('http'),fs=require('fs'),path=require('path');
const srv=http.createServer((q,s)=>{const p=path.join(__dirname,decodeURI(q.url.split('?')[0]));if(!fs.existsSync(p)){s.writeHead(404);return s.end()}s.writeHead(200,{'content-type':p.endsWith('.js')?'text/javascript':p.endsWith('.html')?'text/html':'application/octet-stream'});s.end(fs.readFileSync(p))}).listen(0,async()=>{
 const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});const p=await b.newPage();p.on('console',m=>console.log(m.text()));p.on('pageerror',e=>console.log('ERR',e.message));
 await p.goto(`http://127.0.0.1:${srv.address().port}/r.html`);await p.waitForFunction('window.ready',null,{timeout:30000}).catch(e=>console.log('no ready'));
 const w=(n,d)=>fs.writeFileSync(n,Buffer.from(d.split(',')[1],'base64'));
 if(process.argv[2]=='view'){w('v0.png',await p.evaluate('bind()'));let i=1;for(const[a,e]of[[0,6],[35,8],[80,8],[180,8],[-40,8]]){w(`v${i++}.png`,await p.evaluate(`cam0(${a},${e});rest()`))}}
 else{const f=await p.evaluate(`frames(42)`);fs.mkdirSync('f3',{recursive:true});f.forEach((x,i)=>{w(`f3/${String(i).padStart(2,'0')}.png`,x[0]);fs.writeFileSync(`f3/${String(i).padStart(2,'0')}.txt`,''+x[1])})}
 console.log(JSON.stringify(await p.evaluate('info()')));await b.close();srv.close()});
