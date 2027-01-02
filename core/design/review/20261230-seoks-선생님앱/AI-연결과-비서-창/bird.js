/* 새의 움직임. 그림과 장면 차례는 다이어리의 새날기.js(허브 29ef24b2)와 같고, 길만 이 앱에 맞춤.
   다이어리에서는 새가 멀리서 오지만 여기서는 종이 위에 앉아 있던 비서가 그대로 떠납니다. 시각은 밀리초. */
const B={cell:110,sky:30,foot:[.52,.74],beak:[.705,.35],flap:[3,4,5,6,7,8],one:45,crouch:180,leap:70};
const SEAT=[[1040,30],[1006,50],[1068,54],[1009,14],[1076,13],[963,20],[1033,51],[1069,31]];
const mix=(a,b,t)=>a+(b-a)*t,cl=t=>Math.max(0,Math.min(1,t)),ez=t=>t*t*(3-2*t);
const bez=(a,b,c,d,t)=>{const u=1-t;return[0,1].map(i=>u*u*u*a[i]+3*u*u*t*b[i]+3*u*t*t*c[i]+t*t*t*d[i])};
const still=()=>new URLSearchParams(location.search).get('still')||matchMedia('(prefers-reduced-motion:reduce)').matches;
const book=()=>document.querySelector('.book');
function at(el){const k=book().getBoundingClientRect(),z=document.querySelector('#stage').getBoundingClientRect().width/1440,r=el.getBoundingClientRect();return{x:(r.left-k.left)/z,y:(r.top-k.top)/z,w:r.width/z,h:r.height/z}}
/* 앉은 그림의 발끝 */
const footOf=el=>{const r=at(el);return[r.x+r.w*.6,r.y+r.h*(/right/.test(el.src)?.885:.985)]};
function sprite(){const e=document.createElement('div');e.className='fb';book().append(e);return e}
function put(e,p,s,rot,f,flip){e.style.transform=`translate(${p[0]-B.foot[0]*B.cell}px,${p[1]-B.foot[1]*B.cell}px) scale(${flip?-s:s},${s}) rotate(${rot}deg)`;e.style.backgroundPositionX=-f*B.cell+'px'}
const beakAt=(p,s,flip)=>[p[0]+(flip?-1:1)*(B.beak[0]-B.foot[0])*B.cell*s,p[1]+(B.beak[1]-B.foot[1])*B.cell*s];
function run(ms,step,end){const t0=performance.now();(function f(){const t=performance.now()-t0;step(Math.min(t,ms));t<ms?requestAnimationFrame(f):end&&end()})()}
const flapAt=t=>B.flap[Math.floor(t/B.one)%6];
/* 끝낸 일의 종이를 물고 하늘의 n번째 자리로 */
function toSky(el,paper,n,done){if(still())return done();const a=footOf(el),e=sprite(),c=document.createElement('div'),r=at(paper),q=SEAT[n],end=[q[0]+(B.foot[0]-.5)*B.sky,q[1]+(B.foot[1]-.5)*B.sky],W=[760,96],L=B.crouch+B.leap,T=L+860;
c.className='fp';book().append(c);el.style.visibility='hidden';paper.style.visibility='hidden';const card=paper.closest('.now');if(card)card.animate([{opacity:1,transform:'none'},{opacity:0,transform:'translateY(26px)'}],{delay:800,duration:260,easing:'ease-in',fill:'both'});
run(T,t=>{let p=a,s=1,rot=0,f=t<B.crouch?1:2;if(t>=L){const k=ez(cl((t-L)/860))*.55+cl((t-L)/860)*.45,g=.6;p=k<g?bez(a,[a[0]+90,a[1]-60],[W[0]-190,W[1]-6],W,k/g):bez(W,[W[0]+90,W[1]+4],[end[0]-60,end[1]+22],end,(k-g)/(1-g));s=mix(1,B.sky/B.cell,cl((k-.4)/.6));rot=k<g?14*Math.sin(Math.PI*k/g):0;f=t>T-60?B.flap[n%6]:flapAt(t-L)}
put(e,p,s,rot,f);const m=ez(cl((t-60)/300)),b=beakAt(p,s),w=mix(r.w,30*s,m),h=mix(r.h,21*s,m);c.style.cssText=`left:${mix(r.x,b[0]-4*s,m)}px;top:${mix(r.y,b[1]-3*s,m)}px;width:${w}px;height:${h}px;opacity:${cl((T-t)/140)}`},()=>{c.remove();seats(n+1);e.remove();setTimeout(done,60)})}
/* 날짜 쪽지를 달력에 놓고 말할 자리로 돌아옴 */
function toDay(el,cell,text,drop,home,done){const a=footOf(el),r=at(cell),c=[r.x+r.w*.42,r.y+14],e=sprite(),b=document.createElement('b'),L=B.crouch+B.leap,T=L+700;b.className='ft';b.textContent=text;book().append(b);el.style.visibility='hidden';
run(T,t=>{let p=a,rot=0,f=t<B.crouch?1:2;if(t>=L){const k=ez(cl((t-L)/700));p=bez(a,[a[0]+120,a[1]-110],[c[0]-160,c[1]-110],c,k);rot=mix(12,0,k);f=flapAt(t-L)}put(e,p,1,rot,f);const m=beakAt(p,1);b.style.left=m[0]-6+'px';b.style.top=m[1]-4+'px';b.style.opacity=cl((t-90)/120)},()=>{b.remove();el.style.visibility='';drop();
run(620,t=>{const k=ez(t/620),p=bez(c,[c[0]-50,c[1]-90],[home[0]+110,home[1]-60],home,k);put(e,p,mix(1,.82,k),0,t>520?9:flapAt(t),t<=520)},()=>{e.remove();done()})})}
/* 하늘의 작은 새는 오늘 끝낸 일의 수와 같음 */
function seats(n){document.querySelectorAll('.sb').forEach(x=>x.remove());SEAT.slice(0,n).forEach((q,i)=>{const e=document.createElement('i');e.className='sb';e.style.cssText=`left:${q[0]-15}px;top:${q[1]-15}px;background-position-x:${-(i%4)*30}px`;book().append(e)})}
