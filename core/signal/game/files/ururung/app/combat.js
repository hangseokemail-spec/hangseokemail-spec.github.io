// 맞히기, 멈춤, 흔들림, 숫자, 내가 맞거나 아슬아슬하게 피할 때
import {G,X,V,rnd,clamp,$,dirTo,angd,later,calm} from './state.js';import {S} from './sound.js';import {MOVES,HERO} from './moves.js';import {ui} from './ui.js';import {ST} from './level.js';
export const near=(p,r)=>X.foes.filter(f=>f.on&&Math.hypot(f.pos.x-p.x,f.pos.z-p.z)<r+f.r);
// 길쭉한 자리 안의 상대: p에서 yaw 쪽으로 len, 반폭 w
export const along=(p,yaw,len,w)=>X.foes.filter(f=>{if(!f.on)return false;const dx=f.pos.x-p.x,dz=f.pos.z-p.z,s=Math.sin(yaw),c=Math.cos(yaw),al=dx*s+dz*c,ac=dx*c-dz*s;return al>-f.r&&al<len+f.r&&Math.abs(ac)<w+f.r});
export function target(max=8){let b=null,d=max;for(const f of X.foes){if(!f.on)continue;const q=f.pos.distanceTo(X.me.pos)-f.r+(f.far||0);if(q<d){d=q;b=f}}return b}
// 가장 많이 모인 곳
export function crowd(max=9,r=2.6){let b=null,n=0;for(const f of X.foes){if(!f.on||f.pos.distanceTo(X.me.pos)-f.r>max)continue;const k=near(f.pos,r).length+(f===X.boss?5:0)-f.pos.distanceTo(X.me.pos)*.05;if(k>n){n=k;b=f}}return b}
let numI=0;const nums=[...Array(22)].map(()=>{const d=document.createElement('b');d.className='num';$('#nums').append(d);return d}),pv=V();
// 같은 말이 한꺼번에 여럿 뜨면 하나만 띄운다(숫자는 모두 띄운다)
let said={},hardT=-9;
const RING=[[0,54],[0,-54],[-54,0],[54,0],[-38,38],[38,38],[-38,-38],[38,-38]];
const spots=[],TRY=[];for(let b=-1;b<6;b++)for(let a=-2;a<3;a++)TRY.push([a,b]);TRY.sort((p,q)=>Math.hypot(p[0]*1.6,p[1])-Math.hypot(q[0]*1.6,q[1]));
// 안내와 연속 수, 외침은 내용이나 화면이 바뀔 때와 0.15초마다 한 번만 잰다
const msg=$('#say'),combo=$('#combo'),link=$('#link');
let layoutDirty=true,hudT=-9,hudL=[],hudW,hudH,shoutAnim,fwdAnim,comboAnim;
function hud(showLink=playing(shoutAnim)){
 if(G.t>=hudT&&G.t-hudT<=.15&&hudW===X.W&&hudH===X.H)return hudL;
 hudT=G.t;hudW=X.W;hudH=X.H;hudL=[];
 const add=(e,dy=0,pad=3)=>{const w=e.offsetWidth,h=e.offsetHeight;
  const tw=e.tagName=='B'?Math.min(w,[...e.textContent].length*parseFloat(getComputedStyle(e).fontSize)*.95):w;
  hudL.push({x:e.offsetLeft+w/2,y:dy+e.offsetTop+h/2,w:tw/2+3,h:h/2+pad+(dy?tw*.036:0)})};
 if(msg.classList.contains('on'))add(msg);
 if(combo.classList.contains('on'))add(combo);
 if(praise.classList.contains('fly'))add(praise);
 if(showLink){const top=link.offsetTop;for(const e of link.children)add(e,top,9)}
 return hudL
}
// 눈과 입을 감싼 상자의 중심(위, 앞)과 반폭·반높이·반깊이. Head/head 뼈 기준,
// 뼈 없는 부엉이·문어·구렁이·용은 fit 뒤 body 기준이다. 머리가 돌아가도 앞면을 따라간다.
const FACE={
 1:[7,27,32,22,8],2:[2.45,1,1.12,.85,.48],3:[3,83,62,43,22],
 4:[2.25,1.34,1.25,.77,.35],5:[16,44,49,37,13],6:[1.65,1.05,1.12,.82,.4],
 7:[1.73,1.09,1.08,.84,.5],8:[.045,.215,.215,.18,.1],
 9:[-.12,.35,.37,.43,.33],10:[.12,.11,.17,.11,.09]
};
const fp=V(),front=V();
let faceT=-9,faceBoss,faceBox,faceW,faceH;
export function bossFace(){
 const b=X.boss;if(!b?.on||!b.g.visible||ST.no===8&&b.in>.8)return null;
 if(faceT===G.t&&faceBoss===b&&faceW===X.W&&faceH===X.H)return faceBox;
 faceT=G.t;faceBoss=b;faceW=X.W;faceH=X.H;faceBox=null;
 const root=b.bones.Head||b.bones.head||b.body,[y,z,w,h,d]=FACE[ST.no];
 root.updateWorldMatrix(true,false);
 const mat=root.matrixWorld,cam=X.cam;
 front.setFromMatrixColumn(mat,2);
 fp.set(0,y,z).applyMatrix4(mat).sub(cam.position);
 if(front.lengthSq()<.00001||front.normalize().dot(fp.normalize())>.2)return null;
 let l=Infinity,r=-Infinity,t=Infinity,u=-Infinity;
 for(let i=0;i<8;i++){
  fp.set(i&1?w:-w,y+(i&2?h:-h),z+(i&4?d:-d)).applyMatrix4(mat).project(cam);
  if(fp.z>1||fp.z< -1)return null;
  const x=(1+fp.x)*X.W/2,v=(1-fp.y)*X.H/2;
  l=Math.min(l,x);r=Math.max(r,x);t=Math.min(t,v);u=Math.max(u,v)
 }
 if(r<0||l>X.W||u<0||t>X.H)return null;
 return faceBox={x:(l+r)/2,y:(t+u)/2,w:(r-l)/2,h:(u-t)/2}
}
// 크기와 이동 곡선은 그대로 두고 숫자만 끝 16%에서 흐려지게 한다.
const pop=(large,say)=>[
 {opacity:1,transform:large?'translate(-50%,-50%) scale(2.3)':'translate(-50%,-50%) scale(1.7)'},
 large?{transform:'translate(-50%,-60%) scale(1)',offset:.16}:{transform:'translate(-50%,-70%) scale(1)',offset:.2},
 large?{opacity:1,transform:'translate(-50%,-70%) scale(1)',offset:.7}:{opacity:1,offset:.65},
 ...(!say?[{opacity:1,offset:.84}]:[]),
 {opacity:0,transform:'translate(-50%,-190%) scale(.9)'}
];
const wordPop=[pop(false,true),pop(true,true)],digitPop=[pop(false,false),pop(true,false)];
// 말은 공백과 문장 부호에 따라 폭이 다르다. 화면 배치를 강제로 갱신하지 않고 글꼴별로 한 번 잰다.
const measure=document.createElement('canvas').getContext('2d'),widths=new Map();
document.fonts?.addEventListener('loadingdone',()=>{widths.clear();hudT=-9;layoutDirty=true});
window.addEventListener('resize',()=>{layoutDirty=true});
function wordWidth(t,s){
 const key=s+' '+t;
 if(!widths.has(key)){
  measure.font=`400 ${18*s}px "Black Han Sans", sans-serif`;
  widths.set(key,Math.ceil(measure.measureText(t).width))
 }
 return widths.get(key)
}
export function num(p,t,c,s=1){
 const say=isNaN(t);
 pv.copy(p).project(X.cam);if(pv.z>1||pv.z< -1||Math.abs(pv.x)>1.05||pv.y>.86||pv.y<-1)return;
 if(say){const q=said[t];if(q&&G.t>=q[0]&&G.t-q[0]<.45&&Math.hypot(p.x-q[1],p.z-q[2])<4)return;said[t]=[G.t,p.x,p.z]}
 const d=nums[numI=(numI+1)%nums.length],large=s>1.3,ms=large?850:560;
 const limit=X.W/2-6,half=say?wordWidth(t,s)/2:String(t).length*6*s;
 // 긴 말도 첫 박자에 최소 15%는 튀게 한다. 한 줄이 넘치면 가운데에 고정한다.
 if(say&&half+5>limit/1.15)s*=Math.max(1,limit/1.15-5)/half;
 const w=say?Math.min(half+5,limit/1.15):half+5,h=11*s+3;
 const edge=half+5>limit?X.W/2:w+6,peak=Math.min(large?2.3:1.7,limit/w);
 const top=X.W<700?200:130,bottom=X.H-Math.max(60,h*peak+6);
 const px=(pv.x*.5+.5)*X.W,py=(.5-pv.y*.5)*X.H;
 const x0=clamp(px+rnd(-26,26),edge,X.W-edge),y0=clamp(py+rnd(-20,12)-(say?46:0),top,bottom);
 for(let i=spots.length-1;i>=0;i--)if(spots[i].el===d||!playing(spots[i].el.anim))spots.splice(i,1);
 const nearby=!say&&!X.boss?.on;
 const fixed=hud(),face=bossFace(),rise=h*(large?1.35:1.9);
 const above=say?h*peak:h,below=Math.max(above,h+rise);
 const overFace=(u,v)=>face&&Math.abs(face.x-u)<face.w+w&&v+above>face.y-face.h&&v-below<face.y+face.h;
 const penalty=X.W**2+X.H**2,wordPenalty=(nums.length+1)*penalty,stepX=Math.max(w+22,w*2+1);
 let x=x0,y=y0,best=Infinity;
 // 위로 떠오를 여백까지 본다. 꽉 찬 경우에도 얼굴보다 다른 숫자와 겹치는 쪽을 택한다.
 function tryAt(u,v){
  if(u<edge||u>X.W-edge||v<top||v>bottom)return;
  const dist=(u-x0)**2+(v-y0)**2;
  if(dist>=best)return;
  // 졸개 숫자는 원래 자리와 타점 양쪽에서 가깝게. 보스전은 얼굴과 외침을 피할 여유를 둔다.
  if(nearby&&(dist>70**2||(u-px)**2+(v-py)**2>70**2))return;
  if(overFace(u,v))return;
  let cost=dist;
  for(const q of fixed)if(Math.abs(q.x-u)<q.w+w&&Math.abs(q.y-v+.4*h)<q.h+1.4*h){cost+=wordPenalty;break}
  for(const q of spots)if(Math.abs(q.x-u)<q.w+w&&Math.abs(q.y-v)<q.h+h){
   cost+=q.say?wordPenalty:penalty;if(q.say)break
  }
  if(cost<best){best=cost;x=u;y=v}
  return cost===dist
 }
 if(!tryAt(x0,y0)){
  // 말은 이마 위와 턱 아래 중 가까운 곳, 숫자는 양옆과 아래부터 본다.
  if(overFace(x0,y0)){
   if(say)tryAt(x0,face.y-face.h-above-1);
   else{tryAt(face.x-face.w-w-1,y0);tryAt(face.x+face.w+w+1,y0)}
   tryAt(x0,face.y+face.h+below+1)
  }
  // 앞서 뜬 말의 위아래에 숫자가 들어갈 수 있으면 다른 숫자와의 겹침보다 우선한다.
  if(!say&&best>=wordPenalty)for(const q of spots)if(q.say&&Math.abs(q.x-x0)<q.w+w){
   const gap=q.h+h+3;
   tryAt(x0,q.y-gap);tryAt(x0,q.y+gap)
  }
  for(const[a,b]of TRY){
   if(say&&best<penalty)break;
   if(!a&&!b||nearby&&b*h*2>70)continue;
   const v=Math.max(top,y0+b*h*2);
   let u=clamp(x0+a*stepX,edge,X.W-edge);
   if(a&&overFace(u,v))u=face.x+Math.sign(a)*(face.w+w+1);
   if(!say&&face&&b<0&&y0+h>face.y-face.h&&Math.abs(u-face.x)<face.w+w)continue;
   if(tryAt(u,v)||best<=(h*2)**2)break
  }
 }
 // 숫자를 놓을 양옆과 아래가 모두 막혔을 때만 이마 위로 보낸다.
 if(!say&&face&&best===Infinity)tryAt(x0,face.y-face.h-h-1);
 // 졸개가 몰리면 타점과 첫 자리 사이를 중심으로 70px 안쪽 여덟 방향도 본다.
 if(nearby&&best>=penalty){
  const mx=(x0+px)*.5,my=(y0+py)*.5;
  for(const [dx,dy] of RING)if(tryAt(mx+dx,my+dy))break
 }
 // 맨 아래 줄까지 차면 같은 곳에 몰린 최근 글 네 개의 가장자리도 살핀다.
 if(!say&&best>=penalty)for(let i=spots.length-1;i>=0&&i>=spots.length-4;i--){
  const q=spots[i];if(Math.abs(q.x-x0)>stepX*3||Math.abs(q.y-y0)>h*10)continue;
  tryAt(q.x-q.w-w-1,q.y);tryAt(q.x+q.w+w+1,q.y);tryAt(q.x,q.y+q.h+h+1)
 }
 spots.push({x,y,w,h,say,nearby,px,py,fade:ms*(say?(large?.7:.65):.84),el:d});
 d.classList.toggle('word',say);
 d.textContent=t;d.style.cssText=`left:${x}px;top:${y}px;color:${c};font-size:${18*s}px`;d.anim?.cancel();
 // 확대할 때만 중심을 화면 안으로 당긴다. 줄어드는 동안 원래 자리로 돌아온다.
 const inset=Math.min(X.W/2,w*peak+6),dx=clamp(x,inset,X.W-inset)-x;
 let frames=(say?wordPop:digitPop)[+large];
 if(dx||peak!==(large?2.3:1.7)){
  frames=frames.slice();frames[0]={opacity:1,transform:`translate(calc(-50% + ${dx}px),-50%) scale(${peak})`}
 }
 d.anim=d.animate(frames,ms)
}
// 실제로 그릴 때 한 번만 읽는다. 게임 시계가 멈춰도 CSS와 Web Animations는 진행한다.
const praise=$('#praise'),cut=$('#cut'),range=document.createRange();
for(const e of [praise,cut])e.addEventListener('animationend',()=>e.classList.remove('fly'));
const playing=a=>a&&(a.playState=='running'||a.playState=='paused');
function bounds(e,letters=false){
 if(letters)range.selectNodeContents(e);
 const r=(letters?range:e).getBoundingClientRect();
 const [x,y]=X.pt(r.left,r.top),[u,v]=X.pt(r.right,r.bottom);
 return {l:Math.min(x,u),r:Math.max(x,u),t:Math.min(y,v),b:Math.max(y,v)}
}
function union(a,b){
 a.l=Math.min(a.l,b.l);a.r=Math.max(a.r,b.r);a.t=Math.min(a.t,b.t);a.b=Math.max(a.b,b.b);return a
}
const collide=(a,b,x=0,y=0)=>a.l+x<b.r+4&&a.r+x>b.l-4&&a.t+y<b.b+4&&a.b+y>b.t-4;
export function arrangeText(){
 const flying=playing(shoutAnim),pr=praise.classList.contains('fly')&&praise.getAnimations()[0];
 const banner=cut.classList.contains('fly')&&cut.getAnimations().length;
 for(let i=spots.length-1;i>=0;i--)if(!playing(spots[i].el.anim))spots.splice(i,1);
 if(!layoutDirty&&!spots.length&&!flying&&!pr&&!banner&&!playing(comboAnim)&&!combo.style.visibility&&!msg.style.visibility)return;
 layoutDirty=false;
 if(!combo.classList.contains('on')&&combo.style.visibility&&!combo.getAnimations().length)unshiftText(combo);
 if(!msg.classList.contains('on')&&msg.style.visibility&&!msg.getAnimations().length)unshiftText(msg);
 const items=[],used=[];let extra=0;
 // 같은 외침의 두 줄, 연속 수와 단위는 각각 함께 움직인다.
 if(banner)used.push(bounds(cut));
 if(msg.classList.contains('on')||msg.getAnimations().length){
  const r=bounds(msg);r.b+=6;items.push([msg,r])
 }
 if(combo.classList.contains('on')||combo.getAnimations().length)items.push([combo,union(bounds(combo),bounds(combo.firstElementChild,true))]);
 if(flying){
  const r=bounds(link.firstElementChild,true);
  if(link.children.length>1){
   const sub=link.lastElementChild,line=bounds(sub);
   // 첫 확대 때 7도로 기운 제목 끝이 작은 글에 닿으면 두 줄 사이만 더 벌린다.
   if(r.b+4>line.t){
    const transform=getComputedStyle(link).transform;
    const m=new DOMMatrixReadOnly(transform==='none'?undefined:transform);
    extra=Math.ceil((r.b+4-line.t)/m.d);
    line.t+=extra*m.d;line.b+=extra*m.d;line.l+=extra*m.c;line.r+=extra*m.c
   }
   union(r,line)
  }
  items.push([link,r])
 }
 if(pr)items.push([praise,bounds(praise)]);
 // 먼저 모든 네모를 읽고, 배치 중에는 DOM 크기를 다시 읽지 않는다.
 for(const say of [true,false])for(const q of spots)if(q.say===say)items.push([q.el,bounds(q.el,true),q]);
 if(extra){
  const sub=link.lastElementChild;sub.lift=(sub.lift||0)+extra;
  sub.style.translate='0 '+sub.lift+'px'
 }
 let face;
 for(const [e,r,q] of items){
  if(r.r<=r.l){e.style.visibility='';continue}
  let dx=0,dy=0;
  if(used.some(a=>collide(r,a))){
   // 이미 사라지는 중인 글은 새 자리로 튀지 않게 바로 거둔다.
   if(q&&e.anim.currentTime>=q.fade){e.anim.cancel();continue}
   if(e===praise&&pr.currentTime>=pr.effect.getTiming().duration*.75){e.classList.remove('fly');continue}
   if(face===undefined)face=bossFace();
   let best=Infinity;
   function test(x,y){
    const cost=x*x+y*y;if(cost>=best||r.l+x<0||r.r+x>X.W||r.t+y<0||r.b+y>X.H)return;
    if(q&&(q.x+x<q.w+6||q.x+x>X.W-q.w-6||q.y+y<130||q.y+y>X.H-q.h-6))return;
    if(q?.nearby&&((q.x+x-q.px)**2+(q.y+y-q.py)**2>4900))return;
    if(face&&(q||e===link||e===praise)&&r.l+x<face.x+face.w&&r.r+x>face.x-face.w&&r.t+y<face.y+face.h&&r.b+y>face.y-face.h)return;
    if(used.some(a=>collide(r,a,x,y)))return;
    best=cost;dx=x;dy=y
   }
   for(const a of used){
    test(0,Math.ceil(a.b-r.t+5));
    if(q){
     if(a.t-(r.b-r.t)>130)test(0,Math.floor(a.t-r.b-5));
     test(Math.floor(a.l-r.r-5),0);test(Math.ceil(a.r-r.l+5),0)
    }
   }
   // 필살기 띠가 지나가거나 첫 확대가 줄면 원래 애니메이션에서 다시 빈자리를 찾는다.
   if(best===Infinity||banner&&(e===msg||e===combo)&&collide(r,used[0])){e.style.visibility='hidden';continue}
   if(q){
    q.x+=dx;q.y+=dy;e.style.left=q.x+'px';e.style.top=q.y+'px'
   }else{
    e.style.marginTop=((parseFloat(e.style.marginTop)||0)+dy)+'px';hudT=-9
   }
   r.l+=dx;r.r+=dx;r.t+=dy;r.b+=dy
  }
  if(e.style.visibility)e.style.visibility='';
  used.push(r)
 }
}
function unshiftText(e){e.style.marginTop='';e.style.visibility=''}
let bigT=-9,bigN=0,lastStop=-9,lastMs=0;
// 짧은 멈춤: 0.1초 안에는 가장 센 것 하나만
export function stop(ms){if(G.t-lastStop<.1&&ms<=lastMs)return;lastStop=G.t;lastMs=ms;G.stop=Math.max(G.stop,ms/1000)}
export function shake(v){if(!calm.on)G.shake=Math.min(1,G.shake+v)}
let lastFlash=-9;export function flash(c,o=.26,ms=240){if(calm.on||G.t-lastFlash<.5)return;lastFlash=G.t;const f=$('#flash');f.style.background=c;f.animate([{opacity:o},{opacity:0}],{duration:ms})}
export function slowmo(k,t){G.slow=k;G.slowT=Math.max(G.slowT,t)}
export function hit(f,dmg,{stopMs=26,kb=2,up=0,color='#fff',size=1.6,sh=.1,from=X.me.pos,big=false,ult=false,snd=true,quiet=false,auto=false}={}){
 if(!f.on)return 0;const fx=X.fx,yaw=dirTo(from,f.pos),p=V(f.pos.x,(f.y||0)+f.h*.5,f.pos.z);if(f===X.boss)p.set(f.pos.x-Math.sin(yaw)*f.r*.8,rnd(1.2,2.8),f.pos.z-Math.cos(yaw)*f.r*.8);
 if(G.fin>G.t){G.fin=0;G.chains++;if(G.charms.has('drum'))later(.15,()=>{const p=X.me.pos,c=X.me.H.g||X.me.H.c;S.heavy(.7);for(const i of[0,1,2])later(i*.06,()=>X.fx.ring(p,5+i*1.6,c,.4));for(const q of near(p,4.6))hit(q,10,{up:7,kb:3,color:'#ffc27a',stopMs:30,quiet:true})})} // 셋째 기술이 실제로 맞아야 연속기 완성
 const guard=f.guard?.(from,big,up),open=!guard&&f.open>0;if(guard)dmg*=.15;if(open){dmg*=1.5;if(G.t-(f.oT??-9)>.7){f.oT=G.t;num(p.clone().setY(p.y+1),'빈틈!','#ffe36b',1.2)}}
 f.flash=f===X.boss?(big?.32:.12):.95;f.shake=.5+Math.min(.5,dmg/40);f.punch?.(big?-6:-3);
 // 한꺼번에 여럿이 맞으면 큰 빛은 둘까지만. 겹치면 영웅과 몬스터가 빛에 묻힌다
 if(big){if(Math.abs(G.t-bigT)>.05){bigT=G.t;bigN=0}bigN++}const lit=big&&bigN<=2;
 fx.star(p,size*(lit?1.8:quiet?.8:1.05),guard?'#cfd6e6':color);if(!quiet)fx.burst(p,lit?18:big?9:6,[color,'#ffffff'],{sp:big?12:7,size:big?.5:.3});if(lit){fx.ball(p,size*.9,color,.22);if(!calm.on)fx.cut(p,rnd(-1,1),size*3.4,.34,color,.16)}
 stop(stopMs);shake(sh);if(big)G.fk=Math.max(G.fk,.8);
 const up1=G.time-(G.ct??-1)>=.07||G.time<(G.ct??0);if(!auto||G.combo)G.comboT=2.6;if((up1&&!auto)||ult){G.ct=G.time;G.combo++;if(G.combo>G.best)G.best=G.combo;comboUi()} // 한 번 휘둘러 여럿을 맞혀도 하나로 센다
 if(!ult&&!auto)G.ult=Math.min(1,G.ult+(f===X.boss?.0075:.0062)*(big?2:1));if(!auto&&(up1||ult)&&G.combo%20==0&&G.charms.has('thunder'))thunder();if(!auto&&(up1||ult)&&G.combo%10==0&&G.charms.has('pouch'))G.ult=Math.min(1,G.ult+.05);
 if(snd)big?S.heavy(.5):S.hit(Math.min(8,G.combo>>3),guard?.5:1);
 if(guard){if(X.me.st!='ult'&&(G.t<hardT||G.t-hardT>2.2)){hardT=G.t;num(p.clone().setY(p.y+.6),'단단해요! 뒤로 돌거나 띄워요','#e6ecff',1.05)}}
 else if(dmg>.05&&(!quiet||G.combo%3==0))num(p.clone().setY(p.y+.5),Math.round(dmg*rnd(9,11)),big?'#ffe36b':'#fff',big?1.75:(f.sz&&manyMobs() ? .9 : 1));
 if(f===X.boss){X.boss.hit(dmg,from,big);return dmg}
 f.take(dmg,yaw,kb,up,auto);return dmg}
// 몸마디나 쓰러진 적은 빼고, 같은 시각에 여러 번 맞아도 한 번만 센다.
let mobT=-9,many=false;
function manyMobs(){
 if(mobT!==G.t){mobT=G.t;many=false;let n=0;for(const f of X.foes)if(f.on&&f.sz&&++n>=5){many=true;break}}
 return many
}
let cT=0;export function comboUi(){layoutDirty=true;const c=combo,b=c.firstElementChild,n=G.combo;if(n===1)unshiftText(c);if(n==1||n==10||n==30||n==60||n==100)hudT=-9;b.textContent=n;c.classList.add('on');c.dataset.lv=n>=100?3:n>=60?2:n>=30?1:0;if(G.t-cT>.05){cT=G.t;comboAnim=b.animate([{transform:'scale(1.55) rotate(-4deg)'},{transform:'scale(1)'}],{duration:130})}
 const w={30:'신난다!',60:'멈출 수 없어!',100:'우르릉!!',150:'전설이야!!'}[n];if(w){S.chain(n>=100?2:1);const e=praise;hudT=-9;unshiftText(e);e.textContent=w;e.classList.remove('fly');void e.offsetWidth;e.classList.add('fly')}}
// 새 판은 시계가 0부터다. 앞 판의 자리와 중복 제한, 아직 재생 중인 글도 함께 거둔다.
export function resetCombat(){
 lastStop=lastFlash=bigT=cT=hardT=hudT=mobT=faceT=-9;lastMs=bigN=numI=0;G.ct=-1;
 spots.length=hudL.length=0;widths.clear();said={};faceBoss=faceBox=null;
 for(const e of [msg,combo,link,praise])unshiftText(e);praise.classList.remove('fly');
 clearTimeout(sayT);msg.classList.remove('on');shoutAnim?.cancel();fwdAnim?.cancel();
 clearTimeout(pfT);document.body.classList.remove('pf');
 for(const e of [combo.firstElementChild,$('#flash')])for(const a of e.getAnimations())a.cancel();
 for(const d of nums)d.anim?.cancel()
}
export function dropCombo(){G.combo=0;combo.classList.remove('on');hudT=-9}
export function shout(t,c='#ffd84d',sub=''){
 unshiftText(link);const e=link,fs=Math.min(1,7/[...t].length);e.innerHTML=`<b>${t}</b>${sub?`<span>${sub}</span>`:''}`;e.style.setProperty('--k',c);e.style.setProperty('--fs',fs);hudT=-9;
 fwdAnim?.cancel();fwdAnim=$('#fwd').animate([{opacity:0},{opacity:0}],{duration:1000});
 // 기울어진 제목과 작은 글을 한 덩어리로 옮기고, 숫자도 옮긴 자리를 피한다.
 const face=bossFace();
 if(face){
  const boxes=hud(true),lines=boxes.slice(-e.children.length);
  if(lines.some(q=>Math.abs(q.x-face.x)<q.w+face.w&&Math.abs(q.y-face.y)<q.h+face.h)){
   const top=lines[0].y-lines[0].h,end=lines.at(-1).y+lines.at(-1).h;
   const up=Math.floor(face.y-face.h-end-3),down=Math.ceil(face.y+face.h-top+3);
   const clear=top+up>=130&&boxes.slice(0,-lines.length).every(q=>top+up>q.y+q.h);
   const dy=clear&&(end+down>X.H||-up<down)?up:Math.min(down,X.H-end);
   e.style.marginTop=dy+'px';for(const q of lines)q.y+=dy
  }
 }
 // 첫 장면의 기울기(7도)와 테두리를 포함해 긴 외침도 화면 안에서 커진다.
 const font=(X.W>=700?92:X.W*.1)*fs;
 const width=Math.max(wordWidth(t,font/18)+8,sub?[...sub].length*15+28:0);
 const peak=Math.min(2.1,(X.W-12)/(width+.13*(font+(sub?(X.W>=700?70:44):0))));
 shoutAnim?.cancel();shoutAnim=e.animate([
  {opacity:0,transform:`scale(${peak}) rotate(-7deg)`,easing:'ease'},
  {opacity:1,transform:'scale(1) rotate(-4deg)',offset:.14,easing:'ease'},
  {opacity:1,transform:'scale(1.03) rotate(-4deg)',offset:.75,easing:'ease'},
  {opacity:0,transform:'translateY(-22px) rotate(-4deg)'}],950)
}
function thunder(){const l=X.foes.filter(f=>f.on&&f.pos.distanceTo(X.me.pos)<10).sort(()=>Math.random()-.5).slice(0,4);l.forEach((f,i)=>later(i*.1,()=>{if(!f.on)return;X.fx.bolt(f.pos,9,'#ffe36b');hit(f,9,{stopMs:30,up:6,color:'#ffe36b',size:2,from:f.pos})}))}
export function boom(p,r,k){const fx=X.fx;S.heavy(.55+.4*k);shake(.3+.3*k);fx.ring(p,r*1.5,'#fff1ab',.45);fx.ring(p,r,'#fff',.25);fx.crack(p,r*1.1,'#fff1ab',1.3);fx.rocks(p,8+k*12,ST?.rock||'#9a8f86',5+k*4,.24);fx.dust(p,14,r*.6)}
export function hurt(from,o={}){const me=X.me;if(G.mode!='fight'||me.hurtT>0||me.st=='ult')return;if(me.st=='dodge'&&me.inv>0){perfect();return}if(me.grd&&X.onGuard?.(from))return;if(me.inv>0){perfect();return}
 me.hp-=1;me.hurtT=1.2;G.hurt++;S.hurt();me.flash=1;me.shake=.6;shake(.45);stop(80);flash('#ff6a4a');const a=dirTo(from,me.pos);me.v.set(Math.sin(a)*9,0,Math.cos(a)*9);if(!me.armor){me.st='hurt';me.sT=.3;me.sk=null;me.y=0;me.play('hurt',me.H.mv.hurt)}dropCombo();
 if(me.hp<=0){me.hp=5;G.falls++;X.onFall?.();say(me.H.n+(me.k=='woong'?'가':'이')+' 숨을 고르고 다시 일어났어요',2.2);X.fx.pillar(me.pos,1.4,6,'#7ff5ea',.9);X.fx.ring(me.pos,6,'#7ff5ea',.5);me.hurtT=2.6;for(const f of near(me.pos,4))if(f!==X.boss)f.take(0,dirTo(me.pos,f.pos),9,6)}ui()}
export function perfect(){const me=X.me;if(me.pf)return;me.pf=1;G.perfects++;G.ult=Math.min(1,G.ult+.08);slowmo(.28,.7);S.perfect();X.fx.ring(me.pos,4,'#7ff5ea',.5);num(V(me.pos.x,2.4,me.pos.z),'아슬아슬!','#7ff5ea',1.4);for(const s of me.sl)s.cd=Math.max(0,s.cd-2);document.body.classList.add('pf');clearTimeout(pfT);pfT=setTimeout(()=>document.body.classList.remove('pf'),700);
 if(G.charms.has('bell')){X.fx.pillar(me.pos,2.6,5,'#cfe8ff',.5);for(const f of near(me.pos,4.5))hit(f,8,{up:8,kb:3,color:'#cfe8ff',stopMs:40})}}
let pfT,sayT;export function say(t,s=2){layoutDirty=true;unshiftText(msg);hudT=-9;msg.textContent=t;msg.classList.add('on');clearTimeout(sayT);sayT=setTimeout(()=>{msg.classList.remove('on');hudT=-9},s*1000)}
export function heal(n=1){const me=X.me;if(me.hp<5){me.hp=Math.min(5,me.hp+n);ui()}S.heal();X.fx.pillar(me.pos,.9,4,'#8dffb0',.6);X.fx.burst(V(me.pos.x,1,me.pos.z),12,['#8dffb0','#fff'],{sp:4,grav:-2})}
