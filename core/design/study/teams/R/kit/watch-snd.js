// 유튜브 퍼 가기는 앞 60초까지만 재생된다(12/23 실측, 뚫지 않는다). 시작초는 0만 쓴다.
// 유튜브·비메오를 퍼 가기 화면으로 실제로 틀어 보고 잰다. 파일을 내려받지 않는다.
// node watch.js <이름> <yt:ID|vm:ID[?h=..]> [시작초=0] [길이초=90] [빠르기=2]
// 결과: watch/<이름>/sheet-*.jpg(1.5초마다 한 칸, 시각 표시), cuts.jpg(컷 바로 뒤 칸), data.json(컷 시각·길이, 밝기·채도·움직임 곡선, 소리 크기 곡선·때림)
const {chromium}=require('playwright'),fs=require('fs');
const [,,name,src,S='0',L='90',R='2']=process.argv;const s0=+S,len=+L,rate=+R;
(async()=>{
 let slot=null;while(slot===null){for(const n of [1,2,3,4,5,6]){const f='/tmp/watch-slot-'+n;try{if(fs.existsSync(f)){const id=+fs.readFileSync(f);let on=true;try{process.kill(id,0)}catch{on=false}if(!on)fs.unlinkSync(f)}fs.writeFileSync(f,String(process.pid),{flag:'wx'});slot=f;break}catch{}}if(slot===null)await new Promise(r=>setTimeout(r,1500))}
 process.on('exit',()=>{try{fs.unlinkSync(slot)}catch{}});
 const D=__dirname+'/watch/'+name;fs.mkdirSync(D,{recursive:true});
 const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']});
 const p=await b.newPage({viewport:{width:854,height:480}});
 const [k,id]=[src.slice(0,2),src.slice(3)];
 if(k==='lo')await p.route('https://seoks.app/zz.webm',r=>r.fulfill({contentType:'video/webm',body:fs.readFileSync(id),headers:{'accept-ranges':'none'}}));
 const u=k==='lo'?'https://seoks.app/zz-lo':k==='yt'?`https://www.youtube.com/embed/${id}?autoplay=1&mute=0&cc_load_policy=0`:`https://player.vimeo.com/video/${id}${id.includes('?')?'&':'?'}autoplay=1&muted=1`;
 await p.route('https://seoks.app/zz-view',r=>r.fulfill({contentType:'text/html',body:`<meta name=referrer content=strict-origin-when-cross-origin><body style="margin:0"><iframe width=854 height=480 allow="autoplay" src="${u}"></iframe>`}));
 await p.route('https://seoks.app/zz-lo',r=>r.fulfill({contentType:'text/html',body:'<video src=/zz.webm autoplay width=640></video>'}));
 await p.goto('https://seoks.app/zz-view');
 let f=null;for(let i=0;i<75&&!f;i++){await p.waitForTimeout(700);for(const x of p.frames()){if(await x.evaluate(()=>{const v=document.querySelector('video');return !!(v&&v.videoWidth)}).catch(()=>false)){f=x;break}}}
 if(!f){await p.screenshot({path:D+'/fail.png'});let t='';for(const x of p.frames())t+=await x.evaluate(()=>document.body.innerText.slice(0,200)).catch(()=>'');console.log('못 봄:',t.replace(/\s+/g,' '));await b.close();process.exit(1)}
 await p.mouse.move(420,200);if(k==='vm'){await p.waitForTimeout(2500);const t0=await f.evaluate(()=>document.querySelector('video').currentTime);if(!t0){await p.mouse.click(420,240);await p.waitForTimeout(2500)}}
 const title=await f.evaluate(()=>document.title);
 const r=await f.evaluate(async([s0,len,rate])=>{
  const v=document.querySelector('video');v.muted=false;v.volume=1;const A=[],AP=[];let ac,aerr='';
  // 소리: 녹음하지 않는다. 512표본(약 11ms)마다 크기와 대역별 세기 늘어난 양만 남긴다
  try{ac=new AudioContext({sampleRate:48000});await ac.resume();const so=ac.createMediaElementSource(v),sp=ac.createScriptProcessor(2048,2,1);so.connect(sp);sp.connect(ac.destination);
   const N=1024,H=512,ring=new Float32Array(N),win=new Float32Array(N).map((_,i)=>.5-.5*Math.cos(2*Math.PI*i/N)),B=[];for(let i=0;i<=24;i++)B.push(Math.round(2*Math.pow(350/2,i/24)));let pb=null;
   const fft=(re,im)=>{for(let i=1,j=0;i<N;i++){let b=N>>1;for(;j&b;b>>=1)j^=b;j^=b;if(i<j){[re[i],re[j]]=[re[j],re[i]]}}for(let l=2;l<=N;l<<=1){const a=-2*Math.PI/l;for(let i=0;i<N;i+=l)for(let q=0;q<l/2;q++){const c=Math.cos(a*q),s=Math.sin(a*q),x=i+q,y=x+l/2,tr=re[y]*c-im[y]*s,ti=re[y]*s+im[y]*c;re[y]=re[x]-tr;im[y]=im[x]-ti;re[x]+=tr;im[x]+=ti}}};
   sp.onaudioprocess=e=>{const L=e.inputBuffer.getChannelData(0),R=e.inputBuffer.numberOfChannels>1?e.inputBuffer.getChannelData(1):L,t0=e.playbackTime;
    for(let h=0;h<2048;h+=H){ring.copyWithin(0,H);let r2=0;for(let i=0;i<H;i++){const y=(L[h+i]+R[h+i])/2;ring[N-H+i]=y;r2+=y*y}
     const re=ring.map((y,i)=>y*win[i]),im=new Float32Array(N);fft(re,im);const b=[];for(let i=0;i<24;i++){let s=0,n=0;for(let q=B[i];q<Math.max(B[i]+1,B[i+1]);q++){s+=Math.hypot(re[q],im[q]);n++}b.push(Math.log1p(20*s/n))}
     let fl=0,lo=0;if(pb)for(let i=0;i<24;i++){const d=Math.max(0,b[i]-pb[i]);fl+=d;if(i<6)lo+=d}pb=b;A.push([t0+h/48000,Math.sqrt(r2/H),fl/24,lo/6])}};
   setInterval(()=>AP.push([ac.currentTime,v.currentTime]),50)}catch(e){aerr=e.message}
  for(let i=0;i<40&&v.readyState<3;i++)await new Promise(r=>setTimeout(r,300));
  v.play().catch(()=>{});await new Promise(r=>setTimeout(r,1500));v.playbackRate=rate;
  const W=64,H=36,c=new OffscreenCanvas(W,H),x=c.getContext('2d',{willReadFrequently:true});
  const TW=288,TH=162,tc=new OffscreenCanvas(TW,TH),tx=tc.getContext('2d');
  const thumb=async()=>{const vr=v.videoWidth/v.videoHeight;tx.fillStyle='#000';tx.fillRect(0,0,TW,TH);const w=Math.min(TW,TH*vr),h=w/vr;tx.drawImage(v,(TW-w)/2,(TH-h)/2,w,h);const bl=await tc.convertToBlob({type:'image/jpeg',quality:.72});const a=new Uint8Array(await bl.arrayBuffer());let s='';for(const q of a)s+=String.fromCharCode(q);return btoa(s)};
  const F=[],T=[],end=Math.min(s0+len,v.duration-.1);let prev=null,ph=null,last=-9,nextT=s0,stall=Date.now();
  await new Promise(res=>{const step=(_,m)=>{const t=m.mediaTime;if(t!==last){last=t;stall=Date.now();
    x.drawImage(v,0,0,W,H);const d=x.getImageData(0,0,W,H).data;let l=0,sa=0,df=0;const g=new Float32Array(W*H),h=new Float32Array(48);
    for(let i=0,j=0;i<d.length;i+=4,j++){const a=d[i],b=d[i+1],e=d[i+2],y=.3*a+.59*b+.11*e;g[j]=y;l+=y;const mx=Math.max(a,b,e),mn=Math.min(a,b,e);sa+=mx?(mx-mn)/mx:0;h[a>>4]++;h[16+(b>>4)]++;h[32+(e>>4)]++;if(prev)df+=Math.abs(y-prev[j])}
    let hd=0;if(ph)for(let i=0;i<48;i++)hd+=Math.abs(h[i]-ph[i]);const N=W*H;F.push([+t.toFixed(3),+(l/N/255).toFixed(3),+(sa/N).toFixed(3),+(df/N/255).toFixed(4),+(hd/N/6).toFixed(4)]);prev=g;ph=h;
    if(t>=nextT){const at=t;nextT=t+1.5;thumb().then(q=>T.push([at,q]))}}
    if(t>=end||v.ended)res();else v.requestVideoFrameCallback(step)};v.requestVideoFrameCallback(step);const iv=setInterval(()=>{if(v.ended||Date.now()-stall>6000){clearInterval(iv);res()}},1000)});
  v.pause();await new Promise(r=>setTimeout(r,300));return {F,T,A:A.map(q=>[+q[0].toFixed(4),+q[1].toFixed(5),+q[2].toFixed(4),+q[3].toFixed(4)]),AP,aerr,st:ac&&ac.state,dur:v.duration,w:v.videoWidth,h:v.videoHeight}},[s0,len,rate]);
 // 컷 찾기: 화소 차이와 색 분포가 앞뒤보다 크게 튀는 곳
 const F=r.F,cuts=[];for(let i=1;i<F.length;i++){const w=F.slice(Math.max(1,i-8),i+9).filter((_,j,a)=>F.indexOf(_)!==i).map(q=>q[3]).sort((a,b)=>a-b);const med=w[w.length>>1]||0;if(F[i][3]>Math.max(.045,med*3.2)&&F[i][4]>.09&&(!cuts.length||F[i][0]-cuts[cuts.length-1]>.12))cuts.push(F[i][0])}
 const all=[F[0]?F[0][0]:0,...cuts,F.length?F[F.length-1][0]:0],lens=all.slice(1).map((t,i)=>+(t-all[i]).toFixed(2));const so=[...lens].sort((a,b)=>a-b);
 const sec=[];for(let t=Math.floor(all[0]);t<all[all.length-1];t++){const q=F.filter(z=>z[0]>=t&&z[0]<t+1);if(q.length)sec.push([t,...[1,2,3].map(j=>+(q.reduce((a,z)=>a+z[j],0)/q.length).toFixed(3))])}
 const data={name,src,title,at:new Date().toISOString(),dur:r.dur,size:[r.w,r.h],from:all[0],to:all[all.length-1],frames:F.length,cuts,lens,cut_n:cuts.length,len_median:so[so.length>>1],len_min:so[0],len_max:so[so.length-1],per_sec:'초, 밝기, 채도, 움직임',sec};
 fs.writeFileSync(D+'/data.json',JSON.stringify(data));fs.writeFileSync(D+'/snd.json',JSON.stringify({F:r.F.map(q=>[q[0],q[3],q[4],q[1]]),A:r.A,AP:r.AP}));console.log('소리',r.aerr||r.st,'칸',r.A.length,'최대',Math.max(0,...r.A.map(q=>q[1])));
 r.T.sort((a,b)=>a[0]-b[0]);
 for(let i=0;i*30<r.T.length;i++){const g=r.T.slice(i*30,i*30+30);await p.setViewportSize({width:1470,height:Math.ceil(g.length/5)*184+4});await p.setContent('<body style="margin:2px;background:#111;font:12px sans-serif;color:#ddd;display:grid;grid-template-columns:repeat(5,288px);gap:4px">'+g.map(q=>`<div style="height:180px"><img src="data:image/jpeg;base64,${q[1]}"><br>${q[0].toFixed(1)}초</div>`).join(''));await p.waitForTimeout(150);await p.screenshot({path:`${D}/sheet-${i+1}.jpg`,type:'jpeg',quality:74})}
 console.log(title,'| 길이',Math.round(r.dur),'| 본 곳',data.from,'~',data.to,'| 프레임',F.length,'| 컷',cuts.length,'| 컷 길이 가운데값',data.len_median,'최소',data.len_min,'최대',data.len_max);
 await b.close()})().catch(e=>{console.log('막힘',e.message.slice(0,300));process.exit(1)})
