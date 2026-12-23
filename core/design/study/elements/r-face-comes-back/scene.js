// 같은 얼굴 컷이 되풀이된다. 그 사이의 아이만 자란다. 마지막에 그 얼굴 컷이 넓어져 처음부터 곁에 있었음을 안다
const M={cx:.45,cy:.43,z:2.3},L=[1.8,1.5,1.3,1.5,1.3,1.5,5.1],K2=[['fam-three',{cx:.19,cy:.5,z:2.6}],['father-feed',{cx:.62,cy:.42,z:1.25}],['girl-map',{cx:.8,cy:.45,z:1.6}]];
FILM({title:'같은 얼굴로 돌아올 때마다 아이가 자라 있다',note:'얼굴 컷은 네 번 모두 같은 사진, 같은 자르기다. 마지막에만 화면이 넓어지며 그 품에 처음의 아기가 보인다.',dur:14,cuts:[1.8,3.3,4.6,6.1,7.4,8.9],shots:[1,2.6,4,5.4,8.2,13],
 beforeName:'흔한 방법: 자란 차례대로만 보여 주기',before:(k,t)=>{const N=[...K2,['fam-three',{cy:.4}]],i=Math.min(3,Math.floor(t/3.5));k.photo(N[i][0],{...N[i][1],z:(N[i][1].z||1)*(1+.05*(t/3.5-i))})},
 draw:(k,t)=>{const s=k.shot(t,L);if(s.i===6){const u=k.u(s.t,1.2,4.2,k.bez(.5,0,.15,1));k.photo('fam-three',{cx:k.lerp(M.cx,.5,u),cy:k.lerp(M.cy,.4,u),z:k.lerp(M.z,1,u)})}else if(s.i%2===0)k.photo('fam-three',M);else k.photo(...K2[(s.i-1)/2])}});
