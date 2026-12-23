// 왼쪽과 오른쪽에 두 사람의 같은 나이 사진. 얼굴 크기와 눈높이를 맞춘다. 마지막은 둘이 함께 찍힌 한 장
const L=[2.2,1.6,1.4,1.2,4.6],P=[
 [['father-feed',{cx:.62,cy:.44,z:1.9}],['boy-hat',{cx:.46,cy:.36,z:1.15}]],
 [['girl-doll',{cx:.40,cy:.24,z:1.75}],['boy-corn',{cx:.47,cy:.22,z:1.5}]],
 [['girl-map',{cx:.80,cy:.52,z:1.75}],['fam-porch',{cx:.76,cy:.52,z:1.7}]],
 [['fam-six',{cx:.12,cy:.36,z:2.3}],['boys-truck',{cx:.27,cy:.32,z:1.8}]]];
FILM({title:'둘이 만날 때까지 화면을 반으로 나눈다',note:'앞의 네 번은 가운데 금이 남아 있다. 둘이 함께 찍힌 사진에서 처음으로 금이 사라진다.',dur:11,cuts:[2.2,3.8,5.2,6.4],shots:[1,3,4.5,5.8,6.8,9.8],
 beforeName:'흔한 방법: 한 사람씩 차례로 겹쳐 넘기기',
 before:(k,t)=>{const N=[['father-feed',{cy:.4}],['boy-hat',{cy:.35}],['girl-doll',{cy:.3}],['boy-corn',{cy:.3}],['siblings',{}]],d=2.2,i=Math.min(4,Math.floor(t/d)),u=k.cl((t-i*d)/.5);if(i)k.photo(...(([n,o])=>[n,{...o,z:1.06}])(N[i-1]));k.photo(N[i][0],{...N[i][1],a:i?u:1,z:1+.06*k.cl((t-i*d)/d)})},
 draw:(k,t)=>{const s=k.shot(t,L);if(s.i<4){P[s.i].forEach(([n,o],j)=>k.photo(n,{...o,box:[j*643,0,637,720]}))}else k.photo('siblings',{cx:.5,cy:.45,z:k.lerp(1.1,1,k.u(s.t,0,4.6,'out'))})}});
