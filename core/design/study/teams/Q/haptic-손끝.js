/* 끄는 도중에도 아이폰을 떨게 하기(Q팀 손끝, 2026-12-23). sm.js 뒤에 붙인다.
   const h=HT(손대는 상자); 눈금을 지날 때 h.tick()
   안드로이드는 navigator.vibrate. 아이폰은 투명한 진짜 스위치를 손가락 밑에 깔고 자리를 옮겨 뒤집는다.
   원리: ios-haptics 3.4.0(tijnjh, MIT)의 hapticDrag. iOS 26.5부터 코드로 누르는 길(SM.buzz의 label.click)은 막혔다.
   손을 대고 있는 동안만 된다. 처음 225ms 안의 부름은 하나로 모아 늦게 떤다. 상자는 스크롤되지 않는다. */
window.HT=el=>{if(navigator.vibrate)return{tick:ms=>SM.buzz(ms||8)};
 const s=document.createElement('input');s.type='checkbox';s.setAttribute('switch','');
 const ios=/iPad|iPhone|iPod/.test(navigator.userAgent)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1);
 if(!ios||s.switch!==true)return{tick(){}};
 const w=document.createElement('div');w.ariaHidden='true';w.style.cssText='position:absolute;inset:0;overflow:clip;opacity:.01;pointer-events:none';
 s.tabIndex=-1;s.style.cssText='position:absolute;margin:0;top:0;left:-14%;width:400%;height:100%;direction:ltr;pointer-events:auto;touch-action:none';
 w.append(s);el.append(w);let live=false,on=false,done=false,t0=0,tm=0;
 const put=v=>{on=v;s.style.left=v?'-286%':'-14%'},re=()=>{s.removeAttribute('switch');s.setAttribute('switch','')},
  flip=()=>{tm=0;if(live){put(!on);s.getBoundingClientRect();done=true}},
  end=e=>{if((!done||e.type==='touchcancel')&&e.cancelable)e.preventDefault();live=false;clearTimeout(tm);tm=0;requestAnimationFrame(()=>{re();put(s.checked)})};
 s.addEventListener('touchstart',e=>{if(e.touches.length!==1){live=false;return}re();put(s.checked);t0=performance.now();done=false;live=true},{passive:true});
 s.addEventListener('touchend',end,{passive:false});s.addEventListener('touchcancel',end,{passive:false});
 return{tick(){if(SM.plain||!live||tm)return;const r=225-(performance.now()-t0);r>0?tm=setTimeout(flip,r):flip()}}};
