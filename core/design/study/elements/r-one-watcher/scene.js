// 올려다보는 아이 한 장을 갈수록 가까이 잘라 사이사이에 끼운다. 얼굴은 그대로인데 장면마다 마음이 달라 보인다
const B=[{z:1.3,cx:.5,cy:.45},{z:2.3,cx:.47,cy:.45},{z:3.7,cx:.462,cy:.445}],S=[['ferris',{cx:.5,cy:.5}],['balloon',{cx:.6,cy:.4}],['stars',{cx:.5,cy:.45}]],L=[1.7,2.5,1.4,2.7,1.5,4.2];
FILM({title:'한 아이의 눈으로 장면들을 꿴다',note:'서로 상관없던 사진 사이에 바라보는 얼굴을 넣는다. 같은 사진 한 장을 세 번, 갈수록 가까이 쓴다.',dur:14,cuts:[1.7,4.2,5.6,8.3,9.8],shots:[1,3,5,7,9.2,12.5],
 beforeName:'흔한 방법: 장면만 차례로',before:(k,t)=>{const s=k.shot(t,[3.4,3.4,2.9,4.3]),N=[['kids-sing',{}],...S][s.i];k.photo(N[0],{...N[1],z:1+.02*s.u})},
 draw:(k,t)=>{const s=k.shot(t,L),i=s.i>>1;
  if(s.i%2===0){const b=B[i];k.photo('kids-sing',{...b,z:b.z*(1+.03*s.u),tone:'brightness(1.12)'});k.vig(.35)}
  else{const [n,o]=S[i];k.photo(n,{...o,z:(i===2?1.14:1.05)-(i===2?.14*k.u(s.t,0,4.2,'soft'):.03*s.u)})}}});
