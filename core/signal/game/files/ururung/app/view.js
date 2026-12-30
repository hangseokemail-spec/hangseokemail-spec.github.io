// 그림은 창 전체에, 글과 단추는 안전 여백 안에 둔다
import {X,$} from './state.js';
export function view(cb){
 const app=$('#app'),C=document.body.classList,R=document.documentElement.style;
 X.pt=(x,y)=>[x,y];
 const sides=['top','right','bottom','left'];
 for(const side of sides)R.setProperty('--'+side[0],`env(safe-area-inset-${side},0px)`);
 // 앱이 돌린 뒤에 본문 여백을 따로 바꾸기도 한다
 const gauge=document.createElement('div');
 gauge.style.cssText='position:fixed;visibility:hidden;pointer-events:none;width:0;height:0;padding:var(--t) var(--r) var(--b) var(--l)';
 document.body.append(gauge);
 let prev='';
 function lay(){
  const w=innerWidth,h=innerHeight;
  if(!w||!h)return;
  const pad=el=>{const q=getComputedStyle(el);return sides.map(s=>parseFloat(q.getPropertyValue('padding-'+s))||0)};
  const body=pad(document.body),safe=pad(gauge),edge=safe.map((v,i)=>Math.max(v,body[i]));
  const key=[w,h,...body,...safe].join();
  if(key===prev)return;
  prev=key;
  const changed=X.W>0&&(X.W!==w||X.H!==h);
  X.W=w;X.H=h;X.wide=w>h;
  app.style.width=w+'px';app.style.height=h+'px';
  R.setProperty('--w',w+'px');R.setProperty('--h',h+'px');
  C.toggle('land',X.wide);C.toggle('big',!X.wide&&w>=700);
  const bar=body[0]>40||X.wide&&safe[0]>40;
  C.toggle('bar',bar);
  for(const [i,s] of sides.entries()){
   const v='--'+s[0];
   if(bar)app.style.setProperty(v,edge[i]+'px');else app.style.removeProperty(v)
  }
  const t=getComputedStyle($('#title')),room=h-(parseFloat(t.paddingTop)-14)-(parseFloat(t.paddingBottom)-26);
  C.toggle('low',!X.wide&&room<720);C.toggle('mid',!X.wide&&room>=720&&room<880);
  cb(changed)
 }
 lay();addEventListener('resize',lay);
 const watch=new ResizeObserver(lay);
 watch.observe(document.body);watch.observe(gauge,{box:'border-box'});
 new MutationObserver(lay).observe(document.body,{attributes:true,attributeFilter:['style']});
 addEventListener('orientationchange',()=>{lay();setTimeout(lay,250)});
 screen.orientation?.addEventListener?.('change',lay)
}
