/* R팀 견본 틀. draw(k,t)만 쓰면 재생, 시각 막대, 소리, 나란히 견주기가 붙는다. t는 초. 같은 t는 늘 같은 그림(되감기와 찍기가 된다). */
(function(){
const W=1280,H=720,cl=(x,a=0,b=1)=>x<a?a:x>b?b:x;
const bez=(a,b,c,d)=>x=>{x=cl(x);let lo=0,hi=1,m;for(let i=0;i<22;i++){m=(lo+hi)/2;const q=3*(1-m)*(1-m)*m*a+3*(1-m)*m*m*c+m*m*m;q<x?lo=m:hi=m}return 3*(1-m)*(1-m)*m*b+3*(1-m)*m*m*d+m*m*m};
const E={lin:x=>cl(x),io:bez(.45,0,.55,1),out:bez(.16,1,.3,1),in:bez(.7,0,.84,0),soft:bez(.33,0,.2,1)};
const IMG={};
function K(c,g){const k={W,H,c,g,E,bez,cl,
 img:n=>IMG[n],
 u:(t,a,b,e='lin')=>(typeof e==='function'?e:E[e])((t-a)/(b-a)), lerp:(a,b,u)=>a+(b-a)*u,
 rnd:(i,s=0)=>{const v=Math.sin(i*127.1+s*311.7)*43758.5453;return v-Math.floor(v)},
 clear:(col='#000')=>{g.setTransform(1,0,0,1,0,0);g.globalAlpha=1;g.globalCompositeOperation='source-over';g.filter='none';g.fillStyle=col;g.fillRect(0,0,W,H)},
 /* 사진 한 장을 칸 [x,y,w,h]에 꽉 차게. cx,cy=화면 가운데에 올 사진 속 점(0~1), z=배율(1=꽉 참), a=투명도, rot(라디안), blur(px), mode(겹치는 법), tone(css filter) */
 photo:(n,o={})=>{const m=IMG[n];if(!m)throw Error('사진 없음 '+n);const [x,y,w,h]=o.box||[0,0,W,H],z=Math.max(o.z||1,.05),s=(o.fit==='in'?Math.min(w/m.width,h/m.height):Math.max(w/m.width,h/m.height))*z,sw=w/s,sh=h/s;
  let cx=(o.cx??.5)*m.width,cy=(o.cy??.5)*m.height;if(o.fit!=='in'&&!o.free){cx=cl(cx,sw/2,m.width-sw/2);cy=cl(cy,sh/2,m.height-sh/2)}
  g.save();g.globalAlpha=o.a??1;if(o.mode)g.globalCompositeOperation=o.mode;const f=(o.blur?`blur(${o.blur}px) `:'')+(o.tone||'');if(f)g.filter=f;g.beginPath();g.rect(x,y,w,h);if(!o.noclip)g.clip();g.translate(x+w/2,y+h/2);if(o.rot)g.rotate(o.rot);if(o.flip)g.scale(-1,1);g.imageSmoothingQuality='high';g.drawImage(m,-cx*s,-cy*s,m.width*s,m.height*s);g.restore()},
 rect:(x,y,w,h,col,a=1)=>{g.save();g.globalAlpha=a;g.fillStyle=col;g.fillRect(x,y,w,h);g.restore()},
 bars:(ratio,u=1)=>{const h=Math.max(0,(H-W/ratio)/2)*u;k.rect(0,0,W,h,'#000');k.rect(0,H-h,W,h,'#000')},
 text:(s,x,y,o={})=>{g.save();g.globalAlpha=o.a??1;g.fillStyle=o.col||'#fff';g.font=`${o.w||600} ${o.size||40}px ${o.serif?'"Noto Serif KR","Nanum Myeongjo",serif':'Pretendard,"Apple SD Gothic Neo","Noto Sans KR",sans-serif'}`;g.textAlign=o.al||'left';g.textBaseline=o.base||'alphabetic';if(o.track&&'letterSpacing'in g)g.letterSpacing=o.track+'px';if(o.shadow){g.shadowColor='rgba(0,0,0,.55)';g.shadowBlur=o.shadow}g.fillText(s,x,y);g.restore()},
 glow:(x,y,r,col,a=1,mode='screen')=>{g.save();g.globalCompositeOperation=mode;g.globalAlpha=a;const q=g.createRadialGradient(x,y,0,x,y,r);q.addColorStop(0,col);q.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=q;g.fillRect(0,0,W,H);g.restore()},
 vig:(a=.5)=>{const q=g.createRadialGradient(W/2,H/2,H*.45,W/2,H/2,W*.62);q.addColorStop(0,'rgba(0,0,0,0)');q.addColorStop(1,`rgba(0,0,0,${a})`);g.fillStyle=q;g.fillRect(0,0,W,H)},
 clip:(path,fn)=>{g.save();g.beginPath();path(g);g.clip();fn();g.restore()},
 /* 지금 몇째 컷인가: k.shot(t,[2,1.5,3]) → {i,t(컷 안 초),d,u} */
 shot:(t,L)=>{let i=0,a=0;while(i<L.length-1&&t>=a+L[i]){a+=L[i];i++}return{i,t:t-a,d:L[i],u:cl((t-a)/L[i])}}
 };return k}
window.FILM=async function(o){
 const names=Object.keys(PHOTOS);await Promise.all(names.map(n=>new Promise((r,j)=>{const m=new Image();m.onload=()=>{IMG[n]=m;r()};m.onerror=j;m.src=PHOTOS[n]})));if(document.fonts)await document.fonts.ready;
 const pair=!!o.before,D=o.dur;document.title=o.title;
 document.body.innerHTML=`<main class="${pair?'pair':''}"><header><h1>${o.title}</h1><p>${o.note||''}</p></header><div class="st">${pair?`<figure><canvas id="b" width=${W} height=${H}></canvas><figcaption>${o.beforeName||'흔한 방법'}</figcaption></figure>`:''}<figure><canvas id="a" width=${W} height=${H}></canvas><figcaption>${o.afterName||(pair?'이 수법':'')}</figcaption></figure></div><div class="bar"><button id="pl">재생</button>${o.sound?'<button id="so">소리 켜기</button>':''}<div id="tr"><div id="cu"></div><i id="hd"></i></div><b id="tm"></b></div><p class="cr">사진: ${names.map(n=>CREDIT[n]).filter((v,i,a)=>v&&a.indexOf(v)===i).join(', ')||'없음(그림은 코드로 그림)'}</p></main>`;
 const q=s=>document.querySelector(s),mk=s=>{const c=q(s);return c?K(c,c.getContext('2d')):null},A=mk('#a'),B=mk('#b');
 (o.cuts||[]).forEach(t=>{const e=document.createElement('u');e.style.left=t/D*100+'%';q('#cu').append(e)});
 let t=0,on=false,last=0,ac=null,snd=false,ev=[];
 const draw=()=>{A.clear();o.draw(A,t);if(B){B.clear();o.before(B,t)}q('#hd').style.left=t/D*100+'%';q('#tm').textContent=t.toFixed(1)+' / '+D+'초'};
 /* 소리: o.sound=[{t,type:'kick|tick|tone|pad|noise|chime',f:주파수,d:길이초,v:0~1}] */
 const stop=()=>{ev.forEach(n=>{try{n.stop()}catch{}});ev=[]};
 const play=()=>{if(!snd||!ac)return;stop();const b=ac.currentTime+.03;for(const s of o.sound){if(s.t+(s.d||.2)<t)continue;const at=b+Math.max(0,s.t-t),v=(s.v??.5)*.5,G=ac.createGain();G.connect(ac.destination);let n;
   if(s.type==='noise'){n=ac.createBufferSource();const bf=ac.createBuffer(1,ac.sampleRate*(s.d||.3),ac.sampleRate),z=bf.getChannelData(0);for(let i=0;i<z.length;i++)z[i]=Math.random()*2-1;n.buffer=bf;const F=ac.createBiquadFilter();F.type='bandpass';F.frequency.value=s.f||1200;n.connect(F);F.connect(G)}
   else{n=ac.createOscillator();n.type=s.type==='pad'?'triangle':'sine';n.frequency.setValueAtTime(s.type==='kick'?120:s.type==='tick'?1800:s.f||440,at);if(s.type==='kick')n.frequency.exponentialRampToValueAtTime(42,at+.12);n.connect(G)}
   const d=s.d||{kick:.28,tick:.05,tone:.4,pad:2,noise:.3,chime:1.6}[s.type]||.3,at0=s.type==='pad'?Math.min(.6,d/3):.005;G.gain.setValueAtTime(.0001,at);G.gain.linearRampToValueAtTime(v,at+at0);if(s.type==='pad')G.gain.setValueAtTime(v,at+d*.6);G.gain.exponentialRampToValueAtTime(.0001,at+d);n.start(at);n.stop(at+d+.05);ev.push(n)}};
 const loop=n=>{if(!on)return;t+=Math.min(.1,(n-last)/1e3);last=n;if(t>=D){t=0;play()}draw();requestAnimationFrame(loop)};
 const go=v=>{on=v;q('#pl').textContent=v?'멈춤':'재생';if(v){last=performance.now();play();requestAnimationFrame(loop)}else stop()};
 q('#pl').onclick=()=>go(!on);if(q('#so'))q('#so').onclick=()=>{ac=ac||new AudioContext();ac.resume();snd=!snd;q('#so').textContent=snd?'소리 끄기':'소리 켜기';snd?(on?play():go(true)):stop()};
 const seek=e=>{const r=q('#tr').getBoundingClientRect();t=cl((e.clientX-r.left)/r.width)*D*.9999;draw();if(on)play()};q('#tr').onpointerdown=e=>{seek(e);q('#tr').setPointerCapture(e.pointerId);q('#tr').onpointermove=seek};q('#tr').onpointerup=()=>q('#tr').onpointermove=null;
 window.__film={dur:D,shots:o.shots,at:v=>{go(false);t=v;draw()}};draw();if(!/still/.test(location.hash))go(true)};
})();
