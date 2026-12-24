// 기억은 옆으로 끌린 잔상으로만 보이다가, 잔상 스물두 겹이 한 점으로 모이며 또렷해진다
const smear=(k,name,o,sp,t,tone)=>{ // sp: 퍼진 폭(0이면 또렷)
 if(sp<.002){k.photo(name,{...o,tone});return}
 const N=22;for(let i=0;i<N;i++){const p=i/(N-1)*2-1,w=Math.sin(p*2.4+t*.9)*.6+p*.4; // 곧은 줄이 아니라 고개를 돌린 듯 휜 길
  k.photo(name,{...o,cx:o.cx+sp*w,cy:o.cy+sp*.22*Math.cos(p*3+t*.7),z:o.z*(1+.05*sp*8*Math.abs(p)),a:1/(i+1),tone,blur:sp*26})}};
const old='sepia(.6) saturate(1.35) brightness(.86) contrast(1.3)',P={cx:.47,cy:.3,z:1.5};
FILM({title:'끌린 잔상이 한 얼굴로 모인다',note:'처음엔 누군지 모른다. 잔상의 폭이 줄며 얼굴이 모이고, 다 모인 순간 제 색이 든다.',dur:12,cuts:[3.2,5.2],shots:[1.5,4.2,6.2,7.7,8.9,11],
 beforeName:'흔한 방법: 초점만 흐렸다가 맞춘다',
 before:(k,t)=>{if(t<3.2)k.photo('siblings',{cx:.5,cy:.42,z:1.3,blur:16});else if(t<5.2)k.photo('supper',{z:1.04});else k.photo('boy-hat',{...P,blur:16*(1-k.u(t,6.4,9.2,'io'))})},
 draw:(k,t)=>{
  if(t<3.2)smear(k,'siblings',{cx:.5,cy:.42,z:1.3},.085-.004*t,t,old);
  else if(t<5.2)k.photo('supper',{z:k.lerp(1.03,1.06,k.u(t,3.2,5.2)),tone:'brightness(1.05)'});
  else{const u=k.u(t,6.4,9,k.bez(.6,0,.2,1)),c=k.u(t,8.7,10,'soft');smear(k,'boy-hat',{...P,z:k.lerp(1.56,1.5,k.u(t,5.2,12,'out'))},.1*(1-u),t,`sepia(${.6*(1-c)}) saturate(${1.35-.3*c}) brightness(${.86+.16*c}) contrast(${1.3-.25*c})`)}
  k.vig(.45)},
 sound:[{t:0,type:'noise',d:3.2,v:.05},{t:5.2,type:'noise',d:3.4,v:.06},{t:8.9,type:'tone',f:392,d:2.6,v:.25}]});
