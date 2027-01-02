// 그림은 창 전체에, 글과 단추는 안전 여백 안에 둔다
import {X,$} from './state.js';
import {LS} from './net.js';
export function view(cb){
 const app=$('#app'),C=document.body.classList,R=document.documentElement.style;
 const touch=matchMedia('(pointer:coarse)'),buttons=document.querySelectorAll('.turnBtn');
 let prefer=LS.get('turn',false)===true;
 for(const b of buttons)b.onclick=()=>{prefer=!prefer;LS.set('turn',prefer);lay()};
 const stopScroll=turnScroll(app);
 const sides=['top','right','bottom','left'];
 for(const side of sides)R.setProperty('--'+side[0],`env(safe-area-inset-${side},0px)`);
 // 앱이 돌린 뒤에 본문 여백을 따로 바꾸기도 한다
 const gauge=document.createElement('div');
 gauge.style.cssText='position:fixed;visibility:hidden;pointer-events:none;width:0;height:0;padding:var(--t) var(--r) var(--b) var(--l)';
 document.body.append(gauge);
 let fullHeight=0;
 function lay(){
  const width=innerWidth,height=innerHeight;
  if(!width||!height)return;
  // 글을 쓰다가 너비는 그대로인데 높이만 줄면 키보드가 올라온 것이다
  // 아이디를 적는 동안에는 자판과 같은 세로로 잠깐 돌아간다
  const typing=!!X.turn&&width===X.H&&document.activeElement?.tagName==='INPUT';
  if(!typing)fullHeight=height;
  const can=touch.matches&&(width<=height||typing&&height<fullHeight),turn=can&&prefer&&!document.querySelector('#sheet:not([hidden]) #f');
  const w=turn?height:width,h=turn?width:height;
  // 바깥에서는 늘 창 그대로 재고, 게임 안에서만 오른쪽부터 읽는다
  const order=turn?['right','bottom','left','top']:sides;
  const pad=el=>{const q=getComputedStyle(el);return order.map(s=>parseFloat(q.getPropertyValue('padding-'+s))||0)};
  const body=pad(document.body),safe=pad(gauge),edge=safe.map((v,i)=>Math.max(v,body[i]));
  const key=[w,h,can,turn,...body,...safe].join();
  if(key===X.viewKey)return;
  X.viewKey=key;
  const changed=X.W>0&&(X.W!==w||X.H!==h||X.turn!==turn);
  if(changed)stopScroll();
  X.W=w;X.H=h;X.wide=turn||w>h;X.turn=turn;
  X.pt=turn?(x,y)=>[y,width-x]:(x,y)=>[x,y];
  app.style.transform=turn?`translate(${width}px,0) rotate(90deg)`:'';
  app.style.width=w+'px';app.style.height=h+'px';
  R.setProperty('--w',w+'px');R.setProperty('--h',h+'px');
  C.toggle('canTurn',can);C.toggle('turn',turn);
  C.toggle('tight',turn&&w-edge[1]-edge[3]<480);
  for(const b of buttons){b.hidden=!can;b.textContent=turn?'세로로 하기':'가로로 하기'}
  C.toggle('land',X.wide);C.toggle('big',!X.wide&&w>=700);
  const bar=body[0]>40||X.wide&&safe[0]>40;
  C.toggle('bar',bar);
  for(const [i,s] of sides.entries()){
   const v='--'+s[0];
   if(bar||turn)app.style.setProperty(v,edge[i]+'px');else app.style.removeProperty(v)
  }
  const t=getComputedStyle($('#title')),room=h-(parseFloat(t.paddingTop)-14)-(parseFloat(t.paddingBottom)-26);
  C.toggle('low',!X.wide&&room<720);C.toggle('mid',!X.wide&&room>=720&&room<880);
  cb(changed)
 }
 lay();addEventListener('resize',lay);
 new MutationObserver(lay).observe($('#sheet'),{attributes:true,attributeFilter:['hidden'],childList:true,subtree:true});
 app.addEventListener('focusout',e=>{if(X.turn&&e.target.tagName==='INPUT')setTimeout(lay,0)});
 touch.addEventListener('change',lay);
 const watch=new ResizeObserver(lay);
 watch.observe(document.body);watch.observe(gauge,{box:'border-box'});
 new MutationObserver(lay).observe(document.body,{attributes:true,attributeFilter:['style']});
 addEventListener('orientationchange',()=>{lay();setTimeout(lay,250)});
 screen.orientation?.addEventListener?.('change',lay)
}

// 돌린 목록은 손이 움직인 만큼 넘기고, 밀고 뗀 손은 누름으로 세지 않는다
function turnScroll(app){
 const fingers=new Map();
 let ended=[];
 const button=e=>e.target.closest('button')||e.target;
 app.addEventListener('pointerdown',e=>{
  if(!X.turn||e.target.closest('#ui'))return;
  const list=[];
  for(let el=e.target;el!==app;el=el.parentElement){
   if(getComputedStyle(el).overflowY==='auto')list.push(el)
  }
  if(list.length){
   const [x,y]=X.pt(e.clientX,e.clientY);
   fingers.set(e.pointerId,{list,x,y,start:e,button:button(e)})
  }
 });
 function move(e){
  const f=fingers.get(e.pointerId);if(!f)return;
  const [x,y]=X.pt(e.clientX,e.clientY);
  let dy=f.y-y;
  if(!f.moved&&Math.hypot(x-f.x,dy)<8)return;
  f.moved=true;f.y=y;
  // 안쪽 목록이 끝나면 남은 만큼 바깥 창을 민다
  for(const el of f.list){
   const top=el.scrollTop;
   el.scrollTop+=dy;dy-=el.scrollTop-top;
   if(Math.abs(dy)<1)break
  }
 }
 addEventListener('pointermove',move);
 function finish(e){
  const f=fingers.get(e.pointerId);if(!f)return;
  if(e.type==='pointerup')move(e);
  fingers.delete(e.pointerId);
  f.end=e;ended.unshift(f);
  setTimeout(()=>{ended=ended.filter(q=>q!==f)},350)
 }
 addEventListener('pointerup',finish);
 addEventListener('pointercancel',finish);
 addEventListener('click',e=>{
  if(!ended.length||e.detail===0)return;
  // 사파리에서는 손가락 번호가 바뀌기도 해서 누른 자리와 뗀 자리도 본다
  const near=p=>Math.hypot(p.clientX-e.clientX,p.clientY-e.clientY)<8;
  const same=ended.filter(f=>f.button===button(e));
  const at=f=>near(f.end)||near(f.start);
  const f=same.find(q=>at(q)&&q.end.pointerId===e.pointerId)||same.find(at)||same[0]||ended.find(at);
  if(!f)return;
  ended.splice(ended.indexOf(f),1);
  if(f.moved){e.preventDefault();e.stopImmediatePropagation()}
 },true);
 return ()=>{fingers.clear();ended=[]}
}
