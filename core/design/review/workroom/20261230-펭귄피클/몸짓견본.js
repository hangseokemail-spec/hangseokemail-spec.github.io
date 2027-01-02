// 고양이 몸짓. 각도는 라디안, 앞은 z, 위는 y. 뼈: hip body head earL/R armL/R foreL/R handL/R legL/R footL/R tail0~3 glasses
const S=Math.sin,PI=Math.PI,cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),ss=(a,b,x)=>{x=cl((x-a)/(b-a));return x*x*(3-2*x)};
export const zero=c=>{for(const k in c.B){c.B[k].position.copy(c.P0[k]);c.B[k].rotation.set(0,0,0);c.B[k].scale.set(1,1,1)}c.root.rotation.set(0,0,0);c.root.position.set(0,0,0);c.U.up.value=0};
const r=(c,k,x=0,y=0,z=0)=>c.B[k].rotation.set(x,y,z);
const tail=(c,t,a=.16,w=2.2)=>{for(let i=0;i<4;i++)r(c,'tail'+i,S(t*w-i*.7)*a*.4,S(t*w-i*.7)*a,S(t*w-i*.8)*a*.5)};
// 팔 마디를 바라는 쪽으로 겨눔(몸통 기준 방향, 오른팔 값으로 적으면 왼팔은 좌우를 뒤집음)
import {Vector3 as V,Quaternion as Q} from 'three';
const arm=(c,s,k,u,f,h)=>{const m=s=='L'?-1:1,b=c.P0['hand'+s].clone().normalize();let P=new Q();for(const[n,d]of[['arm',u],['fore',f],['hand',h]]){const w=new Q().setFromUnitVectors(b,new V(d[0]*m,d[1],d[2]).normalize()),B=c.B[n+s],q=P.clone().invert().multiply(w);B.quaternion.slerp(q,k);P=w}};
// 팔을 내린 편안한 자세
const dz=c=>{const p=c.P0.foreR;return 1.1-Math.atan2(-p.y,p.x)};
export const rest=(c,t)=>{zero(c);const b=S(t*2)*.012;c.B.body.scale.set(1-b*.4,1+b,1+b*.4);for(const[d,s]of[[-1,'L'],[1,'R']]){r(c,'arm'+s,.05,0,-d*dz(c));r(c,'fore'+s,-.15,0,-d*.12)}tail(c,t)};
export function walk(c,t){rest(c,t);const f=t*2*PI*1.7,q=S(f);c.B.hip.position.y+=Math.abs(Math.cos(f))*.022-.008;r(c,'hip',.04,q*.10,0);r(c,'body',.05,-q*.18,Math.cos(f)*.05);r(c,'head',-.05,q*.09,-Math.cos(f)*.035);
  for(const[d,s,p]of[[-1,'L',0],[1,'R',PI]]){const a=S(f+p),up=cl(Math.cos(f+p));r(c,'leg'+s,-a*.62-up*.12,0,0);c.B['leg'+s].position.y+=up*.035;r(c,'foot'+s,a*.38+up*.25,0,0);r(c,'arm'+s,a*.55,0,-d*(dz(c)+.05));r(c,'fore'+s,-.32-cl(-a)*.35,0,-d*.1)}
  for(const s of'LR')r(c,'ear'+s,S(f*2-.6)*.05,0,0);tail(c,t,.13,2*PI*1.7);c.face('calm')}
export function think(c,t){rest(c,t);const k=ss(0,.35,t);r(c,'body',0,-.10*k,.03*k);r(c,'head',-.05*k,.16*k,.13*k+S(t*1.6)*.03);arm(c,'R',k,[.22,-.05,.97],[-.42,.62,.66],[-.70,.62+S(t*6)*.12,.10]);arm(c,'L',k,[.45,-.85,.45],[-.55,-.10,.85],[-.95,.15,.25]);
  tail(c,t,.1,1.5);r(c,'earL',0,0,.10*k);c.face('think')}
export function sleepy(c,t){rest(c,t);const T=2.6,u=(t%T)/T,d=u<.8?ss(0,.8,u):1-ss(.8,.88,u);r(c,'head',.42*d-.02,0,.10*d);r(c,'body',.10*d,0,S(t*1.4)*.03);c.B.hip.position.y-=.012*d;for(const s of'LR')r(c,'ear'+s,.12*d,0,(s=='L'?1:-1)*.22*d);tail(c,t,.05,1);c.face(u>.82&&u<.96?'drowsy':'sleepy')}
export function hello(c,t){rest(c,t);const k=ss(0,.3,t),h=Math.max(0,S(t*2*PI*1.1))*.05*k;c.B.hip.position.y+=h;c.U.up.value=0;{const a=S(t*11)*.42;arm(c,'R',k,[.92,.30,.22],[.62+a*.5,.78,.22],[.30+a,.95,.15])}r(c,'head',-.05,0,-.11*k+S(t*5)*.03);r(c,'body',0,0,-.05*k);tail(c,t,.3,7);for(const s of'LR'){r(c,'ear'+s,-h*2,0,0);r(c,'leg'+s,0,0,(s=='L'?-1:1)*h*1.5)}
  c.face(t%2.2>2.08?{e:'shut',m:'big',c:.6}:'hello')}
// 앉기: 다리를 앞으로, 발끝은 위로. 엉덩이가 바닥에 닿게 내림
export function sit(c,t){rest(c,t);c.B.hip.position.y-=.115;for(const[d,s]of[[-1,'L'],[1,'R']]){r(c,'leg'+s,-1.32,d*.16,d*.10);c.B['leg'+s].position.z+=.055;c.B['leg'+s].position.y+=.03;r(c,'foot'+s,.10,0,0);r(c,'arm'+s,-.42,d*-.1,-d*.62);r(c,'fore'+s,-.5,0,0)}r(c,'body',-.03,0,0);r(c,'tail0',.35,.2,0);c.face('calm')}
// 눕기: 몸 전체를 등 쪽으로 눕힘
export function lie(c,t){rest(c,t);c.root.rotation.x=-PI/2+.06;c.root.position.set(0,.12,.45);for(const[d,s]of[[-1,'L'],[1,'R']]){r(c,'leg'+s,-.12,0,d*.16);arm(c,s,1,[.55,-.75,.42],[-.35,-.45,.85],[-.90,-.10,.12])}r(c,'head',.16,0,.14);r(c,'tail0',.25,-.75,0);r(c,'tail1',.1,-.35,0);c.face('sleepy')}
