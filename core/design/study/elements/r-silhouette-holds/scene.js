// 뒷모습 그림자는 못 박아 두고 뒤의 하늘만 네 번 바꾼다. 마지막에 그날의 진짜 하늘이 돌아온다
const BG=[['blossom',{cx:.5,cy:.4,z:1.25}],['sea-dusk',{cx:.5,cy:.35,z:1.2}],['autumn-lane',{cx:.5,cy:.42,z:1.5}],['stars',{cx:.5,cy:.4,z:1.1}]],AT=[0,2.6,5,7.4];
const who={cx:.52,cy:.42,z:1.22};
FILM({title:'그림자는 그대로 두고 뒤의 하늘만 바꾼다',note:'두 사람의 뒷모습은 한 번도 움직이지 않는다. 봄, 저녁 바다, 가을, 밤하늘이 뒤로 지나가고 끝에 그날의 진짜 사진이 나온다.',dur:14,cuts:[2.6,5,7.4,9.8],shots:[1.5,4.2,6.6,9,10.7,13],
 beforeName:'흔한 방법: 풍경 사진을 따로 이어 붙인다',
 before:(k,t)=>{let i=0;while(i<3&&t>=AT[i+1])i++;if(t>=9.8)k.photo('bench-couple',{z:1.02+.01*(t-9.8)});else k.photo(BG[i][0],{...BG[i][1],z:1.02+.012*(t-AT[i])})},
 draw:(k,t)=>{const out=k.u(t,9.8,11.2,'soft');
  for(let i=0;i<4;i++){const a=i?k.u(t,AT[i],AT[i]+.9,'soft'):1;if(a<=0||t>AT[i+1]+1)continue;const [n,o]=BG[i],q=(t-AT[i])/3.4;k.photo(n,{...o,z:o.z*(1+.05*q),cx:o.cx+.03*(q-.5),a,tone:i===3?'brightness(1.35)':'brightness(1.12) saturate(1.05)'})}
  if(out<1)k.photo('bench-couple',{...who,mode:'multiply',tone:'grayscale(1) blur(1px) brightness(.8) contrast(6.5)'});
  if(out>0)k.photo('bench-couple',{...who,a:out});
  k.vig(.35)},
 sound:[{t:0,type:'pad',f:220,d:9.8,v:.2},{t:10.2,type:'pad',f:330,d:3.6,v:.3}]});
