// 그림은 창 전체에, 글과 단추는 안전 여백 안에 둔다
import {X,$} from './state.js';
export function view(cb){
 const app=$('#app'),C=document.body.classList,R=document.documentElement.style;
 X.pt=(x,y)=>[x,y];
 for(const side of ['top','right','bottom','left'])R.setProperty('--'+side[0],`env(safe-area-inset-${side},0px)`);
 function lay(){
  const w=innerWidth,h=innerHeight;
  if(!w||!h)return;
  const changed=X.W>0&&(X.W!==w||X.H!==h);
  X.W=w;X.H=h;X.wide=w>h;
  app.style.width=w+'px';app.style.height=h+'px';
  R.setProperty('--w',w+'px');R.setProperty('--h',h+'px');
  C.toggle('land',X.wide);C.toggle('big',!X.wide&&w>=700);
  const t=getComputedStyle($('#title')),room=h-(parseFloat(t.paddingTop)-14)-(parseFloat(t.paddingBottom)-26);
  C.toggle('low',!X.wide&&room<720);C.toggle('mid',!X.wide&&room>=720&&room<880);
  cb(changed)
 }
 lay();addEventListener('resize',lay);
 addEventListener('orientationchange',()=>{lay();setTimeout(lay,250)});
 screen.orientation?.addEventListener?.('change',lay)
}
