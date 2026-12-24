// 한 문장을 셋으로 쪼개 검은 화면에 하나씩 건다. 조각 사이에는 사진 두 장. 문장이 끝나야 이야기도 끝난다
const T=[['p','snow-road',{},1.8],['w','겨울이 오면',0,1.4],['p','skate-a',{z:1.5,cx:.42,cy:.55},2.1],['p','fam-six-far',{cy:.55},2.1],['w','우리는 늘',0,1.4],['p','skate-b',{z:1.5,cx:.55,cy:.55},2.1],['p','supper',{cy:.5},2.1],['w','한 화면에 모였다',0,1.7],['p','fam-six',{cy:.45,z:1.04},2.9]];
const L=T.map(x=>x[3]),C=L.map((_,i)=>+L.slice(0,i+1).reduce((a,b)=>a+b,0).toFixed(2));
const P=T.filter(x=>x[0]==='p'),PL=[3,2.9,2.9,2.9,2.9,3];
FILM({title:'한 문장을 셋으로 나눠 끝까지 붙든다',note:'글이 적힌 검은 화면 셋을 이으면 한 문장이 된다. 뒷말이 궁금해서 사이에 놓인 사진을 기다리며 본다.',dur:17.6,cuts:C.slice(0,-1),shots:[.9,2.6,4.4,8.1,9.8,13.5,16.6],
 beforeName:'흔한 방법: 첫 사진에 문장을 다 얹기',before:(k,t)=>{const s=k.shot(t,PL);k.photo(P[s.i][1],P[s.i][2]);if(s.i===0)k.text('겨울이 오면 우리는 늘 한 화면에 모였다',640,630,{size:44,al:'center',shadow:12})},
 draw:(k,t)=>{const s=k.shot(t,L),x=T[s.i];
  if(x[0]==='p')k.photo(x[1],x[2]);
  else{k.rect(0,0,1280,720,'#0b0b0b');k.text(x[1],640,360,{size:46,w:500,al:'center',col:'#e9c46a',a:k.u(s.t,0,.15)})}}});
