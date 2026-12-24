// 옛 사진 넉 장을 음화로 스치듯 보이고, 검은 화면으로 쉰 뒤, 그 가운데 한 장부터 제 색으로 돌아온다
const N=[['boys-truck',{cx:.45,cy:.4}],['siblings',{cy:.45}],['supper',{cy:.5}],['fam-six',{cy:.42}]],neg='grayscale(1) invert(1) contrast(1.15) brightness(.86)',T0=2.2,D=.2,B=3.0,C=4.2;
const film=(k,t)=>{for(let i=0;i<26;i++){const f=Math.floor(t*12),x=1280*k.rnd(i,f),y=720*k.rnd(i,f+7);k.rect(x,y,1.5,3+22*k.rnd(i,f+3),'#fff',.28)}};
FILM({title:'음화로 먼저 스치고 제 색으로 돌아온다',note:'0.2초씩 넉 장이 필름 음화로 지나간다. 검은 화면으로 1.2초 쉰다. 마지막에 스친 사진부터 같은 자리, 같은 크기, 제 색으로 돌아온다.',dur:14,cuts:[2.2,2.4,2.6,2.8,3,4.2,8,10,12],shots:[1.2,2.3,2.7,2.9,3.6,5.2],
 beforeName:'흔한 방법: 처음부터 다 보이며 겹쳐 넘기기',before:(k,t)=>{const L=[['camera',{}],...N],s=k.shot(t,[2.2,3,3,3,2.8]);k.photo(L[s.i][0],{...L[s.i][1],z:1+.02*s.t});if(s.i<4&&s.d-s.t<1)k.photo(L[s.i+1][0],{...L[s.i+1][1],a:1-(s.d-s.t)})},
 draw:(k,t)=>{if(t<T0)k.photo('camera',{z:k.lerp(1,1.05,t/T0)});
  else if(t<B){const i=Math.min(3,Math.floor((t-T0)/D+1e-6)),n=N[i];k.photo(n[0],{...n[1],z:1.04,tone:neg});film(k,t)}
  else if(t>=C){const s=k.shot(t-C,[3.8,2,2,2]),n=N[[3,0,1,2][s.i]];k.photo(n[0],{...n[1],z:s.i?1.04:k.lerp(1.04,1,k.u(s.t,1.2,3.8,'soft')),tone:'saturate(1.08) brightness(1.12)'})}}});
