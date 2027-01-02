// 소리. 배경 음악은 한 곡을 되풀이하고, 효과음은 그 자리에서 만든다.
// 효과음 하나는 '딱'(높고 짧게), '몸통'(가운데), '꼬리'(울림) 세 겹이고 음높이는 곡의 조(마단조 다섯 음)를 따른다
import{makeSfxBank}from'./sfxbank.js';
// 새 효과음(12/31). 부딪히고 갈라지는 소리는 녹음한 파일로, 곡의 음을 따르는 울림은 전처럼 만든다. 한 줄을 지우면 그 순간은 전 소리로 돌아간다
export const NEW=makeSfxBank('./assets/sfx/',{
 hit:{f:['light-2','light-3','light-4','light-5','light-6','light-7'],v:1.35}, // 가벼운 타격
 heavy:{f:['heavy-3','light-1'],v:1.4},  // 센 타격
 slam:{f:['heavy-3'],v:1.6},             // 망치로 땅 치기, 약하게
 slam3:{f:['heavy-1'],v:1.1},            // 망치로 땅 치기, 세게
 slash:{f:['swing'],v:0.6,jit:.08},      // 칼 휘두름
 swing:{f:['swing-2'],v:0.35,jit:.06},    // 망치 휘두름
 crack:{f:['crack'],v:1},              // 부위가 깨짐
 fire:{f:['fire'],v:0.9},                // 불 스킬
 ult:{f:['ult'],v:1},                  // 필살기가 터짐
 roar:{f:['roar'],v:1.15},                // 괴수 포효
 heal:{f:['frost'],v:0.45},               // 회복
});
const fresh=(k,o)=>!!A&&NEW.play(A,sfx,k,o);
const KEY='ururung_snd';let set={on:true,mus:1,sfx:1};try{Object.assign(set,JSON.parse(localStorage[KEY]||'{}'))}catch{}const save=()=>{try{localStorage[KEY]=JSON.stringify(set)}catch{}};
let A,out,an,ab,quiet,dt0,seenT=-1,seenAt=0,sfx,mus,lp,rev,drive,nb,src,t0=0,heat=0,seen={},DB=[],L0=0,L1=0,step=0,nextB=0,songN=0;
const PEN=[0,3,5,7,10];let E3=164.81,song='bgm';export const note=n=>E3*2**((PEN[((n%5)+5)%5]+12*Math.floor(n/5))/12);
const now=()=>A.currentTime;
function env(g,t,d,v,at=.002){g.gain.setValueAtTime(.0001,t);g.gain.linearRampToValueAtTime(v,t+at);g.gain.exponentialRampToValueAtTime(.0006,t+d)}
function tone(f,d,v,{type='sine',at=0,to=0,dest=sfx,vib=0}={}){if(!A)return;const t=now()+at,o=A.createOscillator(),g=A.createGain();o.type=type;o.frequency.setValueAtTime(f,t);if(to)o.frequency.exponentialRampToValueAtTime(to,t+d*.75);env(g,t,d,v);o.connect(g);g.connect(dest);o.start(t);o.stop(t+d+.02)}
function noise(d,f0,f1,v,{type='bandpass',at=0,q=1,dest=sfx}={}){if(!A)return;const t=now()+at,s=A.createBufferSource(),b=A.createBiquadFilter(),g=A.createGain();s.buffer=nb;s.playbackRate.value=.9+Math.random()*.2;b.type=type;b.Q.value=q;b.frequency.setValueAtTime(f0,t);b.frequency.exponentialRampToValueAtTime(Math.max(30,f1),t+d);env(g,t,d,v);s.connect(b);b.connect(g);g.connect(dest);s.start(t,Math.random()*.6);s.stop(t+d+.02)}
const J=()=>.95+Math.random()*.1;
const LP=[3200,6500,15000,18000]; // 휴대폰 스피커는 낮은 음을 못 내므로 너무 막으면 음악이 사라진다
function wake(){if(A&&A.state!='running'&&A.state!='closed')A.resume().catch(()=>{})}
// 무음 스위치를 켠 아이폰에서도 소리가 나게, 들리지 않는 소리를 계속 틀어 '음악을 듣는 중'으로 만든다
function hush(){if(!/iPhone|iPad|iPod/.test(navigator.userAgent)&&!(navigator.platform=='MacIntel'&&navigator.maxTouchPoints>1))return;try{if(!quiet){const n=4000,b=new Uint8Array(44+n).fill(128),v=new DataView(b.buffer),w=(o,s)=>[...s].forEach((c,i)=>b[o+i]=c.charCodeAt(0));w(0,'RIFF');v.setUint32(4,36+n,true);w(8,'WAVEfmt ');v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);v.setUint32(24,8000,true);v.setUint32(28,8000,true);v.setUint16(32,1,true);v.setUint16(34,8,true);w(36,'data');v.setUint32(40,n,true);quiet=document.createElement('audio');quiet.setAttribute('playsinline','');quiet.loop=true;quiet.src='data:audio/wav;base64,'+btoa(String.fromCharCode(...b))}quiet.play()?.catch(()=>{})}catch{}}
// 같은 소리가 한꺼번에 몰리면 하나만 낸다
function once(k,ms){if(!A)return false;const t=now()*1000;if(t-(seen[k]||-1e9)<ms)return false;seen[k]=t;return true}
function duck(db=-9,back=.5){if(!A)return;const g=mus.gain,t=now(),v=vol();g.cancelScheduledValues(t);g.setValueAtTime(g.value,t);g.linearRampToValueAtTime(v*10**(db/20),t+.05);g.linearRampToValueAtTime(v,t+.05+back)}
const vol=()=>[.6,.62,.66,.72][heat]*set.mus,SFX=()=>.95*set.sfx;
// 스테이지의 곡을 틀고, 효과음의 음높이도 그 곡의 조에 맞춘다
async function play(){const n=++songN,a=A;try{const m=await import(`./assets/${song}.js`),buf=await a.decodeAudioData(Uint8Array.from(atob(m.default),c=>c.charCodeAt(0)).buffer);if(n!=songN||a!==A)return;try{src?.stop()}catch{}DB=m.bars;L0=m.loop[0];L1=m.loop[1];E3=164.81*2**((m.key||0)/12);
   // 이음매 50밀리초는 되풀이가 시작되기 바로 앞의 소리로 넘어가며 섞는다
   for(let c=0;c<buf.numberOfChannels;c++){const x=buf.getChannelData(c),r=buf.sampleRate,n=r*.05|0,a=Math.round(L0*r),b=Math.round(L1*r);for(let i=0;i<n;i++){const k=i/n;x[b-n+i]=x[b-n+i]*Math.cos(k*Math.PI/2)+x[a-n+i]*Math.sin(k*Math.PI/2)}}
   src=A.createBufferSource();src.buffer=buf;src.loop=true;src.loopStart=L0;src.loopEnd=L1;src.connect(mus);t0=now()+.05;src.start(t0)}catch(e){console.warn('음악',e)}}
export const S={
 raw:{tone,noise,note}, // 스테이지마다 제 소리를 만들 때
 song(k='bgm'){if(k==song)return;song=k;if(A)play()},
 async start(){if(A)return wake();try{if(navigator.audioSession)navigator.audioSession.type='playback'}catch{}hush();try{A=new(window.AudioContext||webkitAudioContext)({latencyHint:'interactive'})}catch{return}
  // 아이폰은 만든 자리에서 한 번 더 깨우고 빈 소리를 하나 내야 확실히 열린다
  wake();const e0=A.createBufferSource();e0.buffer=A.createBuffer(1,1,A.sampleRate);e0.connect(A.destination);e0.start(0);
  const c=A.createDynamicsCompressor();c.threshold.value=-12;c.ratio.value=6;c.attack.value=.002;c.release.value=.12;out=A.createGain();out.gain.value=set.on?.9:0;out.connect(c);
  // 마지막 문턱: 큰 소리가 겹쳐도 찢어지지 않게 위쪽만 둥글린다
  const lim=A.createWaveShaper(),lc=new Float32Array(4097);for(let i=0;i<4097;i++){const x=(i/2048-1)*4,a=Math.abs(x);lc[i]=Math.sign(x)*(a<.6?a:.6+.36*Math.tanh((a-.6)/.36))}lim.curve=lc;const pre=A.createGain();pre.gain.value=.25;c.connect(pre);pre.connect(lim);lim.connect(A.destination);an=A.createAnalyser();an.fftSize=1024;an.smoothingTimeConstant=.5;ab=new Uint8Array(an.frequencyBinCount);lim.connect(an);
  sfx=A.createGain();sfx.gain.value=SFX();sfx.connect(out);
  nb=A.createBuffer(1,A.sampleRate*2,A.sampleRate);const d=nb.getChannelData(0);for(let i=0;i<d.length;i++)d[i]=Math.random()*2-1;
  // 동굴 울림
  const ir=A.createBuffer(2,A.sampleRate*1.3,A.sampleRate);for(let c=0;c<2;c++){const r=ir.getChannelData(c);for(let i=0;i<r.length;i++)r[i]=(Math.random()*2-1)*(1-i/r.length)**3.2}const cv=A.createConvolver();cv.buffer=ir;rev=A.createGain();rev.gain.value=0;sfx.connect(rev);rev.connect(cv);cv.connect(out);
  // 묵직한 타격에 거친 결을 더한다
  drive=A.createWaveShaper();const cu=new Float32Array(257);for(let i=0;i<257;i++){const x=i/128-1;cu[i]=Math.tanh(x*2.6)}drive.curve=cu;const dg=A.createGain();dg.gain.value=.8;drive.connect(dg);dg.connect(sfx);
  mus=A.createGain();mus.gain.value=vol();lp=A.createBiquadFilter();lp.type='lowpass';lp.frequency.value=LP[heat];lp.Q.value=.6;mus.connect(lp);lp.connect(out);
  NEW.load(A);play();
  clearInterval(dt0);dt0=setInterval(drums,70);S.heat(heat)},
 resume(){hush();wake()},pause(){quiet?.pause();if(A&&A.state=='running')A.suspend().catch(()=>{})},
 // 화면에 손이 닿을 때마다 부른다. 전화나 다른 앱 때문에 멈춘 소리를 깨우고, 깨워도 시계가 안 가면 소리 길을 새로 만든다
 touch(){if(!A)return S.start();if(A.state!='running'){hush();return wake()}const t=performance.now();if(t-seenAt<600)return;if(A.currentTime===seenT&&t-seenAt<20000){const old=A;A=null;src=null;seenT=-1;seenAt=0;old.close().catch(()=>{});return S.start()}seenT=A.currentTime;seenAt=t},
 mute(v=!set.on){set.on=v;save();if(out)out.gain.setTargetAtTime(v?.9:0,now(),.02);return v},get on(){return set.on},get live(){return!!A&&A.state=='running'},get mus(){return set.mus},get sfx(){return set.sfx},
 level(k,v){set[k]=v;save();if(!A)return;k=='mus'?S.heat(heat):sfx.gain.setTargetAtTime(SFX(),now(),.03)},
 // 지금 실제로 나가는 소리의 크기를 낮은 음부터 네 칸으로. 소리 그림의 막대가 이 값으로 움직인다
 bars(){if(!an||A.state!='running'||!set.on)return null;an.getByteFrequencyData(ab);const r=[];let a=2;for(const b of[8,24,70,200]){let m=0;for(;a<b;a++)m=Math.max(m,ab[a]);r.push(Math.max(0,(m-70)/185))}return r},
 tryMusic(){S.start();const h=heat;S.heat(2);setTimeout(()=>S.heat(h),3000)},
 // 0 첫 화면과 고르기, 1 길 걷기, 2 싸움, 3 보스
 heat(v){heat=v;if(!A)return;const t=now();mus.gain.cancelScheduledValues(t);mus.gain.setTargetAtTime(vol(),t,.25);lp.frequency.cancelScheduledValues(t);lp.frequency.setTargetAtTime(LP[v],t,v>1?.12:.5)},
 cave(k){if(rev)rev.gain.setTargetAtTime(k*.5,now(),.4)},duck,
 // 곡에서 지금 어디인지: 박 번호와 그 박 안에서의 자리
 beat(){if(!A||!src||now()<t0)return{n:0,f:(performance.now()/408)%1,bar:1.63};let p=now()-t0-(A.outputLatency||0);if(p>L1)p=L0+(p-L0)%(L1-L0);let i=DB.length-2;for(let a=0,b=DB.length-1;a<b-1;){const m=(a+b)>>1;if(DB[m]<=p)i=a=m;else b=i=m,i=a}const q=(p-DB[i])/((DB[i+1]||DB[i]+1.63)-DB[i])*4;return{n:i*4+Math.floor(q),f:((q%1)+1)%1,bar:DB[i+1]?DB[i+1]-DB[i]:1.63}},
 // --- 휘두르기와 맞히기 ---
 slash(n=0){const p=J();if(fresh('slash',{rate:1+n*.04}))return tone(note(5+n)*2,.09,.05,{type:'triangle',at:.012});noise(.1,1500*p+n*220,6200*p,.48,{q:.9});noise(.05,5200,2400,.16,{type:'highpass'});tone(note(5+n)*2,.09,.05,{type:'triangle',at:.012})},
 swing(){if(fresh('swing'))return;noise(.2,260*J(),1100,.8,{q:1.1});noise(.12,900,300,.3,{at:.06})},
 hit(n=0,k=1){if(!A||!once('hit',34))return;if(fresh('hit',{vol:k}))return tone(note(10+Math.min(n,8)),.16,.07*k,{type:'triangle',at:.006});const p=J();noise(.028,3400*p,1900,.5*k,{q:.7});tone(330*p,.11,.42*k,{to:120,type:'triangle',dest:drive});noise(.09,700,240,.34*k,{type:'lowpass'});tone(note(10+Math.min(n,8)),.16,.07*k,{type:'triangle',at:.006})},
 heavy(k=1){if(!A||!once('heavy',60)||fresh('heavy',{vol:k}))return;const p=J();noise(.03,4200*p,1800,.6*k,{q:.6});tone(190*p,.3,.9*k,{to:52,dest:drive});tone(96,.4,.5*k,{to:40});noise(.32,1100,110,.6*k,{type:'lowpass'});noise(.7,420,90,.22*k,{type:'lowpass',at:.08})},
 // 웅이가 땅을 칠 때: 쿵(낮은 몸통), 휴대폰 스피커로도 들리는 가운데 소리, 갈라지는 소리, 뒤늦게 떨어지는 돌 부스러기
 slam(lv=1){if(!A||!once('slam',70))return;const p=J(),k=.72+lv*.12;if(lv>1)duck(-4-lv*1.5,.45);if(!fresh(lv>1?'slam3':'slam',{vol:k})){noise(.035,3600*p,1500,.75*k,{q:.6});tone(165*p,.42+lv*.08,k,{to:46,dest:drive});tone(430*p,.17,.5*k,{to:150,type:'triangle',dest:drive});tone(250*p,.26,.42*k,{to:92,type:'square',dest:drive,at:.012});noise(.24,1500,260,.62*k,{type:'lowpass',at:.01})}noise(.5+lv*.14,620,120,.42*k,{type:'lowpass',at:.07});for(let i=0;i<2+lv*2;i++){const f=900+Math.random()*1900;noise(.045,f,f*.6,(.24-i*.018)*k,{at:.09+i*.052+Math.random()*.04,q:3.5})}},
 crack(){if(!fresh('crack')){noise(.35,6800,1700,.5,{type:'highpass'});tone(120,.5,.7,{to:38,dest:drive})}[15,17,19,22].forEach((n,i)=>tone(note(n),.6,.09,{type:'triangle',at:i*.035}));duck(-10,.8)},
 // 스킬: 영웅마다 음색이 다르고, 단계가 오를수록 음이 오른다
 wind(i=0){noise(.34,500+i*200,5400,.95,{q:1.2});noise(.05,4200,1800,.4,{q:.7});tone(150+i*20,.2,.32,{to:70,dest:drive});[0,2,4].forEach((n,k)=>tone(note(10+i*2+n),.26,.15,{type:'triangle',at:k*.03}))},
 rock(i=0){tone(82+i*10,.42,.6,{to:44,dest:drive});noise(.36,520+i*90,150,.5,{type:'lowpass'});noise(.16,2200,900,.14,{at:.04});[0,2].forEach((n,k)=>tone(note(5+i*2+n),.24,.1,{type:'square',at:k*.05}))},
 fire(i=0){if(!fresh('fire',{rate:1+i*.05})){noise(.4,900+i*200,3200,.62,{q:.8});noise(.3,240,900,.7,{type:'lowpass'});tone(120+i*15,.26,.34,{to:60,dest:drive})}[0,1,3].forEach((n,k)=>tone(note(12+i*2+n),.34,.15,{at:k*.05}))},
 pop(n=0){if(!A||!once('pop',28))return;noise(.04,3000,1400,.4);tone(240*J(),.2,.5,{to:70,dest:drive});noise(.26,1900,200,.34,{type:'lowpass'});tone(note(12+n%8),.3,.09,{type:'triangle',at:.01})},
 seed(n){tone(note(15+n%5),.3,.12);tone(note(15+n%5)*2.01,.2,.05)},
 rocket(){noise(.5,500,5200,.2,{q:2.5});tone(420,.5,.1,{to:1500})},
 whoosh(){noise(.45,300,2600,.4,{q:1.2})},
 charge(n){tone(note(3+n*2),.2,.13,{type:'square',to:note(5+n*2)});tone(note(13+n*2),.3,.1,{at:.02})},
 ultIn(){if(!A)return;duck(-16,2.2);noise(.6,400,7000,.35,{q:2});tone(55,.9,.5,{to:110,dest:drive});[5,7,9,10,12].forEach((n,i)=>tone(note(n),.5,.11,{type:'sawtooth',at:i*.05}))},
 ultOut(){if(!A)return;duck(-14,1.6);if(!fresh('ult'))noise(.05,5000,1800,.8,{q:.5});tone(170,.9,1,{to:34,dest:drive});noise(1.1,1600,70,.8,{type:'lowpass'});[5,10,12,15].forEach(n=>tone(note(n),1.1,.1,{type:'triangle',at:.03}))},
 ready(){[10,12,15].forEach((n,i)=>tone(note(n),.35,.09,{type:'triangle',at:i*.07}))},
 chain(i){[10+i*2,12+i*2,15+i*2].forEach((n,k)=>tone(note(n),.26,.1,{type:'triangle',at:k*.05}))},
 // --- 나머지 ---
 dodge(){noise(.17,800,3800,.5,{q:1.2})},perfect(){duck(-8,.8);tone(note(20),.6,.24);tone(note(22),.8,.18,{at:.06});noise(.6,6500,900,.1,{q:2})},
 hurt(){if(!A)return;duck(-9,.5);tone(196,.24,.5,{type:'square',to:82,dest:drive});noise(.12,1300,300,.4,{type:'lowpass'})},
 roar(){duck(-8,.9);if(fresh('roar'))return;tone(104,.9,.6,{type:'sawtooth',to:46,dest:drive});noise(.9,520,150,.6,{type:'lowpass'})},
 heap(){if(!once('heap',90))return;noise(.22,1400*J(),3800,.2,{q:.7});noise(.12,500,260,.16,{at:.02})},
 warn(){if(!once('warn',160))return;tone(note(14),.08,.2,{type:'square'});tone(note(14),.08,.2,{type:'square',at:S16})},
 shoot(){if(!once('shoot',70))return;noise(.08,2600,1200,.16);tone(620,.09,.1,{to:360,type:'triangle'})},flap(){noise(.12,500,240,.18)},
 jar(){noise(.2,4200,1200,.4,{type:'highpass'});noise(.12,900,300,.3);tone(note(12),.12,.1,{type:'triangle'})},
 coin(n=0){tone(note(17+n%5),.12,.09,{type:'triangle'});tone(note(19+n%5),.2,.07,{type:'triangle',at:.05})},
 heal(){fresh('heal');[10,12,14,15].forEach((n,i)=>tone(note(n),.4,.1,{at:i*.07}))},
 open(){duck(-6,.6);noise(.5,5000,1500,.25,{type:'highpass'});[10,12,15,17].forEach((n,i)=>tone(note(n),.5,.12,{type:'triangle',at:i*S16}))},
 ui(){tone(note(12),.07,.12,{type:'triangle'});tone(note(14),.1,.09,{type:'triangle',at:.04})},
 count(i){tone(note(10+i),.12,.11,{type:'triangle'})},grade(){duck(-10,1.4);noise(.05,4000,1500,.6);tone(150,.6,.8,{to:48,dest:drive});[10,12,14,15,17].forEach((n,i)=>tone(note(n),.9,.12,{type:'triangle',at:.04+i*.06}))},
 friend(){[10,12,14,15,17,20].forEach((n,i)=>{tone(note(n),.5,.13,{type:'triangle',at:i*S16});tone(note(n-5),.5,.08,{at:i*S16})})}
};
// 보스 싸움에서는 곡의 박에 큰북을 더한다
function drums(){if(!A||A.state!='running'||heat<3||!src)return;const b=S.beat(),n=b.n+1;if(n===step)return;const wait=(1-b.f)*b.bar/4;if(wait>.12)return;step=n;const q=n%4;tone(q==0?92:78,.32,q==0?.5:.3,{to:42,at:wait,dest:mus});if(q==1||q==3)noise(.13,1900,700,.3,{at:wait,dest:mus});if(q==3){tone(130,.14,.3,{to:70,at:wait+b.bar/8,dest:mus});tone(110,.14,.3,{to:60,at:wait+b.bar*3/16,dest:mus})}}
const S16=.102;
