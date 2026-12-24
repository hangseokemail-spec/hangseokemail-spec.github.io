// 사람을 멀리서 → 그 사람이 보고 있는 것만 → 같은 사람을 가까이. 사진 한 장을 세 번 잘라 만든다
const V=[
 {n:'man-lake',far:{z:1,cx:.5,cy:.5},see:{z:2.5,cx:.2,cy:.36},near:{z:2.7,cx:.5,cy:.52},tone:'none'},
 {n:'bench-couple',far:{z:1,cx:.5,cy:.55},see:{z:3.1,cx:.17,cy:.36},near:{z:2.5,cx:.6,cy:.47},tone:'none'}];
const L=[1.9,2.4,1.9,1.9,2.4,2.5];
FILM({title:'그 사람이 본 것을 사이에 끼운다',note:'멀리 선 사람, 그 사람이 보고 있는 풍경, 가까이 본 사람. 사진 한 장을 세 번 잘랐다. 가운데 컷에는 사람이 없다.',dur:13,cuts:[1.9,4.3,6.2,8.1,10.5],shots:[1,3.2,5.4,7.2,9.4,12],
 beforeName:'흔한 방법: 한 장을 천천히 당기기',before:(k,t)=>{const i=t<6.2?0:1,v=V[i],u=i?k.u(t,6.2,13):k.u(t,0,6.2);k.photo(v.n,{...v.far,z:1+.12*u})},
 draw:(k,t)=>{const s=k.shot(t,L),v=V[s.i<3?0:1],j=s.i%3;
  if(j===0)k.photo(v.n,v.far);
  else if(j===1)k.photo(v.n,{...v.see,z:v.see.z*(1+.015*s.u),cx:v.see.cx+.012*s.u});
  else k.photo(v.n,v.near)}});
