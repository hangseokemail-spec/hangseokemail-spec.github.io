// 칸들이 옆으로 이어진 띠. 한 칸씩 밀리며 멈추고, 뒤로 가면 위아래 두 줄로 갈라졌다가 한 장으로 합친다
const T=[['tricycle',560,{cx:.48,cy:.6,z:1.1}],['boy-hat',440,{cx:.46,cy:.4}],['steps-feet',400,{cx:.62,cy:.4}],['station',620,{cx:.5}],['girl-camera',420,{cx:.5}]],X=[0];T.forEach(a=>X.push(X[X.length-1]+a[1]+6));
const ST=[0,1.5,2.9,4.2,5.4,6.6];
FILM({title:'칸이 이어진 긴 띠를 한 칸씩 민다',note:'앞 칸이 다 나가기 전에 다음 칸이 들어와 있다. 살아온 시간이 끊기지 않고, 어른이 되면 길이 두 줄로 갈라졌다가 하나로 만난다.',dur:14,cuts:ST.slice(1).concat([9.6]),shots:[.6,1.8,4.6,7.6,9.9,12.5],
 beforeName:'흔한 방법: 한 장씩 화면 가득 넘기기',before:(k,t)=>{const N=['tricycle','boy-hat','steps-feet','station','girl-camera','back-city','bench-couple'],i=Math.min(6,Math.floor(t/2));k.photo(N[i],{z:1+.05*(t/2-i)})},
 draw:(k,t)=>{let x=0;for(let i=1;i<ST.length;i++)x+=k.u(t,ST[i],ST[i]+.75,k.bez(.6,0,.1,1))*(i<5?X[i]-X[i-1]:T[4][1]+6);x-=40*k.u(t,0,1.2,'out')-40;
  T.forEach(([n,w,o],i)=>{const a=X[i]-x;if(a<1280&&a+w>-10)k.photo(n,{...o,box:[a,0,w,720]})});
  const a=X[5]-x,m=k.u(t,9.6,10.7,k.bez(.7,0,.1,1));
  if(a<1280){const sh=(t-6.6)*46*(t>6.6?1:0),W=1280;
   k.photo('back-city',{box:[a,0,Math.max(700-sh,300),357],cx:.45,cy:.6});k.photo('road',{box:[a+Math.max(700-sh,300)+6,0,W,357],cx:.5,cy:.55});
   k.photo('man-lake',{box:[a,363,Math.min(420+sh,980),357],cx:.5,cy:.65});k.photo('sea-dusk',{box:[a+Math.min(420+sh,980)+6,363,W,357],cx:.5,cy:.5});
   if(m>0)k.photo('bench-couple',{box:[0,360-360*m,1280,720*m+.01],cy:.52,z:1.04})}}});
