/* 새 한 마리가 내려와 종이를 물고 하늘로 갑니다. 값은 모두 여기 V에 있습니다. */
const V={fly:1150,rise:320,riseAt:600,bird:110,sky:30,flk:270,   // 밀리초, 화면 px(칸 한 변)
  foot:[.52,.74],beak:[.705,.35],                               // 칸 안의 발끝, 부리 끝(0~1)
  frames:['앉음','웅크림','도약','위','내림1','수평','아래','접음','올림','내려앉음'],
  flap:[3,4,5,6,7,8],                                           // 되풀이하는 여섯 장, 한 장 45ms
  // [시작(ms), 장면]. 비운 구간은 flap을 돌립니다
  plan:[[0,7],[60,8],[105,3],[150,4],[195,9],[300,0],[340,1],[520,2],[590,'flap'],[1060,3]]};
const ez=t=>t*t*(3-2*t),mix=(a,b,t)=>a+(b-a)*t,cl=t=>Math.max(0,Math.min(1,t));
const frameAt=ms=>{let c=V.plan[0];for(const p of V.plan)if(ms>=p[0])c=p;return c[1]==='flap'?V.flap[Math.floor((ms-c[0])/(V.flk/6))%6]:c[1]};
const bez=(a,b,c,d,t)=>{const u=1-t;return[0,1].map(i=>u*u*u*a[i]+3*u*u*t*b[i]+3*u*t*t*c[i]+t*t*t*d[i])};
/* corner: 종이 위 모서리의 발 자리, slot: 하늘의 자리(새 칸 한가운데) */
function pose(ms,corner,slot,last){
  const F=V.foot,end=[slot[0]+(F[0]-.5)*V.sky,slot[1]+(F[1]-.5)*V.sky],s1=V.sky/V.bird;
  let p,rot=0,s=1;
  if(ms<300){const t=ms/300,e=1-(1-t)**2.2;p=bez([corner[0]-24,corner[1]-62],[corner[0]-44,corner[1]-52],[corner[0]-34,corner[1]-24],corner,e);s=mix(.3,1,ez(t));rot=mix(26,0,ez(cl(ms/210)))}
  else if(ms<520){p=corner.slice()}
  else{const t=cl((ms-520)/(V.fly-520)),k=t*(1.45-.45*t*t),W=[corner[0]>720?Math.min(Math.max(corner[0],905),1000):806,84];   // W: 보기 단추 바로 아래. 오른쪽 종이에서는 단추 오른쪽으로 비켜 감
    const g=.46;p=k<g?bez(corner,[corner[0]+34,corner[1]-46],[W[0]-86,W[1]-3],W,k/g):bez(W,[W[0]+90,W[1]+3],[end[0]-60,end[1]+22],end,(k-g)/(1-g));
    s=mix(1,s1,cl((t-.06)/.84)**.72);rot=k<g?mix(0,20,Math.sin(Math.PI*k/g*.5)):mix(20,0,(k-g)/(1-g))}
  return{p,rot,s,f:last!=null&&ms>=1090?last:frameAt(ms)}}
/* 남는 새의 자리(칸 한가운데, 책 왼쪽 위가 0). 앞에서부터 채움 */
const SEAT=[[1040,30],[1006,50],[1068,54],[1009,14],[1076,13],[963,20],[1033,51],[1069,31],[978,41],[926,33],[1010,34],[919,59],[1036,14],[988,25],[979,58],[938,15],[897,32],[913,18],[896,50],[612,17],[640,24],[668,14],[688,33]];
