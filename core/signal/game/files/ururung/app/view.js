// 늘 세로로만 논다. 휴대폰을 눕혀도 화면을 반대로 돌려 그려서 세로 모양 그대로 둔다
// 기기가 이미 방향을 고정했으면(홈 화면 앱) 폭이 높이보다 좁게 오므로 아무것도 돌리지 않는다
import {X,$} from './state.js';
const touch=matchMedia('(pointer:coarse)');
export function view(cb){const app=$('#app'),C=document.body.classList,R=document.documentElement.style;
 const lay=()=>{const w=innerWidth,h=innerHeight,ang=(screen.orientation?.angle??window.orientation??0)*1,a=((ang%360)+360)%360,turn=w>h&&touch.matches&&(a==90||a==270||h<600);let k=0;
  if(turn){k=a==270?1:-1;X.W=h;X.H=w;app.style.transform=k<0?`translate(0,${h}px) rotate(-90deg)`:`translate(${w}px,0) rotate(90deg)`}
  else{const col=w>h;X.H=h;X.W=col?Math.round(Math.min(w,h*.62)):w;app.style.transform=col?`translate(${Math.round((w-X.W)/2)}px,0)`:'none'}
  app.style.width=X.W+'px';app.style.height=X.H+'px';R.setProperty('--w',X.W+'px');R.setProperty('--h',X.H+'px');
  const s=n=>`env(safe-area-inset-${n},0px)`;R.setProperty('--t',s(k<0?'left':k>0?'right':'top'));R.setProperty('--b',s(k<0?'right':k>0?'left':'bottom'));
  C.toggle('big',X.W>=700);const t=getComputedStyle($('#title')),room=X.H-(parseFloat(t.paddingTop)-14)-(parseFloat(t.paddingBottom)-26); // 노치와 아래 막대를 뺀 높이
  C.toggle('low',room<720);C.toggle('mid',room>=720&&room<880);
  X.pt=k<0?(x,y)=>[h-y,x]:k>0?(x,y)=>[y,w-x]:(x,y)=>[x-(w-X.W)/2,y];cb()};
 lay();addEventListener('resize',lay);addEventListener('orientationchange',()=>{lay();setTimeout(lay,250)});screen.orientation?.addEventListener?.('change',lay)}
// 안드로이드는 홈 화면 앱이나 전체 화면에서 방향을 직접 고정할 수 있다
export function lockUp(){try{screen.orientation?.lock?.('portrait').catch(()=>{})}catch{}}
