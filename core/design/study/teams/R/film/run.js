// node run.js still 0,4.2,... out.jpg  |  node run.js range a b out.mp4   (30fps, 1920x1080)
const fs=require('fs'),{spawn}=require('child_process'),{chromium}=require('playwright');const [,,mode,A,Bb,out]=process.argv;
(async()=>{const src=fs.readFileSync('scene.js','utf8'),N=fs.readdirSync('p').map(f=>f.slice(0,-4)).filter(n=>src.includes("'"+n+"'"));
 let kit=fs.readFileSync('../kit/kit.js','utf8').replace('window.FILM=','window.KK=K;window.IM=IMG;window.FILM=').replace('g.setTransform(1,0,0,1,0,0)','g.setTransform(1.5,0,0,1.5,0,0)');
 fs.writeFileSync('page-'+process.pid+'.html',`<meta charset=utf-8><body style="margin:0"><canvas id=a width=1920 height=1080></canvas><script>${kit}\n${src}\nwindow.go=async()=>{await Promise.all(${JSON.stringify(N)}.map(n=>new Promise((r,j)=>{const m=new Image();m.onload=()=>{IM[n]=m;r()};m.onerror=()=>j(n);m.src=PH[n]})));const c=document.querySelector('#a');window.k=KK(c,c.getContext('2d'));await document.fonts.load('500 44px Pretendard')};window.at=t=>{k.clear();draw(k,t);return document.querySelector('#a').toDataURL('image/jpeg',.94)}</script>`);
 const b=await chromium.launch(),p=await b.newPage();p.on('pageerror',e=>console.log('오류',e.message));await p.goto('file://'+__dirname+'/page-'+process.pid+'.html');
 await p.evaluate(o=>{window.PH=o},Object.fromEntries(N.map(n=>[n,'data:image/jpeg;base64,'+fs.readFileSync('p/'+n+'.jpg').toString('base64')])));await p.evaluate(()=>go());
 const buf=async t=>Buffer.from((await p.evaluate(t=>at(t),t)).split(',')[1],'base64');
 if(mode==='still'){for(const[i,t]of A.split(',').entries())fs.writeFileSync(`${Bb}-${String(i).padStart(2,'0')}.jpg`,await buf(+t*60/72))}
 else{const f=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-c:v','mjpeg','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','medium','-crf','17','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709',out]);for(let i=+A;i<+Bb;i++){if(!f.stdin.write(await buf(i/30)))await new Promise(r=>f.stdin.once('drain',r))}f.stdin.end();await new Promise(r=>f.on('close',r))}
 await b.close();fs.unlinkSync('page-'+process.pid+'.html')})();
