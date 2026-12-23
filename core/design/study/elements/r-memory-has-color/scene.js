// 지금은 흰 종이, 기억은 살구색 종이. 사진 처리는 그대로 두고 둘레의 종이색만 바꾼다
FILM({title:'기억으로 들어갈 때만 종이에 색이 든다',note:'사진에 필터를 씌우지 않는다. 둘레의 흰 종이가 0.8초 동안 살구색으로 물들면 옛날이고, 희어지면 지금이다.',dur:13,cuts:[3,5.4,7.6,10],shots:[1.2,2.9,4.2,6.4,9.6,12],
 beforeName:'흔한 방법: 옛 사진에 갈색 필터 씌우기',before:(k,t)=>{const N=[['bench-couple',0],['father-feed',1],['siblings',1],['boys-truck',1],['bench-couple',0]],C=[0,3,5.4,7.6,10];let i=0;while(i<4&&t>=C[i+1])i++;k.photo(N[i][0],{cy:.4,tone:N[i][1]?'sepia(.85)':''})},
 draw:(k,t)=>{const u=k.u(t,2.2,3,'io')*(1-k.u(t,9.2,10,'io')),mix=(a,b)=>Math.round(k.lerp(a,b,u));k.rect(0,0,1280,720,`rgb(${mix(252,250)},${mix(251,221)},${mix(249,184)})`);
  const N=[['bench-couple',[330,150,620,414],{cx:.6,cy:.5,z:1.15}],['father-feed',[455,100,370,520],{cx:.55,cy:.42}],['siblings',[290,110,700,486],{}],['boys-truck',[290,110,700,488],{}],['bench-couple',[330,150,620,414],{cx:.6,cy:.5,z:1.15}]],C=[0,3,5.4,7.6,10,99];let i=0;while(t>=C[i+1])i++;
  const s=t-C[i],[n,b,o]=N[i],a=(i===0?1:k.u(s,0,.35))*(i<4?1-k.u(t,C[i+1]-(i===0||i===3?.75:.25),C[i+1]-(i===0||i===3?.35:0)):1);k.photo(n,{...o,box:b,a})}});
