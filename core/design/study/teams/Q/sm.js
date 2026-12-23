/* 손맛 도우미(Q팀). demo.html 안에 그대로 붙여 넣는다.
   SM.plain   참이면 '밋밋하게' 판. 바뀌면 SM.on('plain',f)
   SM.speed   1 | .25  느리게 보기. 시간은 SM.now()와 SM.dt로만 잰다
   SM.loop(f) 매 장면 f(dt초, 지금ms). SM.wait(ms), SM.ctx()=소리판(누른 뒤에만), SM.buzz(ms)
   CSS와 WAAPI 움직임은 느리게 보기에 저절로 따라온다 */
(()=>{const L={};let speed=1,plain=/[?&]plain/.test(location.search),mute=false,t0=performance.now(),v0=0,ac,out,sw;
const SM=window.SM={get plain(){return plain},get speed(){return speed},get mute(){return mute},
 calm:matchMedia('(prefers-reduced-motion: reduce)').matches,
 on(k,f){(L[k]=L[k]||[]).push(f)},now(){return v0+(performance.now()-t0)*speed},
 loop(f){let p=SM.now();const g=()=>{const n=SM.now();f(Math.min((n-p)/1000,.05),n);p=n;requestAnimationFrame(g)};requestAnimationFrame(g)},
 wait(ms){const e=SM.now()+ms;return new Promise(r=>{const g=()=>SM.now()>=e?r():requestAnimationFrame(g);g()})},
 ctx(){if(!ac){ac=new(window.AudioContext||webkitAudioContext)();const c=ac.createDynamicsCompressor();out=ac.createGain();out.gain.value=mute?0:.8;out.connect(c);c.connect(ac.destination)}if(ac.state!=='running')ac.resume();return ac},
 get out(){SM.ctx();return out},
 buzz(ms){if(plain)return;if(navigator.vibrate)return navigator.vibrate(ms||8);
  if(!sw){sw=document.createElement('label');sw.style.cssText='position:fixed;left:-99px;opacity:0;pointer-events:none';sw.innerHTML='<input type=checkbox switch>';document.body.append(sw)}sw.click()}};
const set=d=>{if('speed'in d){v0=SM.now();t0=performance.now();speed=d.speed}if('plain'in d)plain=!!d.plain;if('mute'in d){mute=!!d.mute;if(out)out.gain.value=mute?0:.8}
 for(const k in d)(L[k]||[]).forEach(f=>f(d[k]))};SM.set=set;
addEventListener('message',e=>{if(e.data&&e.data.sm)set(e.data.sm)});
setInterval(()=>{if(speed!==1||SM._s)document.getAnimations().forEach(a=>{if(a.playbackRate!==speed)a.playbackRate=speed});SM._s=speed!==1},30);
})();
