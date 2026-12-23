// 시대마다 색과 화면비를 같이 바꾼다. 넓어지는 일은 사진 한 장을 보고 있는 동안에 일어난다
const box=w=>[640-w/2,0,w,720];
FILM({title:'세월이 갈수록 화면이 넓어지고 색이 든다',note:'정사각 흑백에서 4:3 바랜 색으로, 다시 16:9 제 색으로. 넓어지는 동안 사진은 바뀌지 않는다.',dur:13,cuts:[2,4,6.6,8.6],shots:[1,3.2,5.6,7.6,9.2,12],
 beforeName:'흔한 방법: 처음부터 끝까지 같은 화면비',before:(k,t)=>{const N=[['father-feed2',{cy:.35}],['boy-hat',{cy:.35}],['siblings',{}],['jump-dusk',{}],['girl-field-sun',{}]],C=[0,2,4,6.6,8.6];let i=0;while(i<4&&t>=C[i+1])i++;k.photo(N[i][0],{...N[i][1],z:1+.012*(t-C[i])})},
 draw:(k,t)=>{const bw='grayscale(1) contrast(1.12) brightness(1.04)',old='saturate(.62) sepia(.28) contrast(.92) brightness(1.06)';
  if(t<2)k.photo('father-feed2',{box:box(720),cx:.55,cy:.36,tone:bw});
  else if(t<4){const u=k.u(t,2.9,3.8,'soft');k.photo('boy-hat',{box:box(k.lerp(720,960,u)),cx:.47,cy:.4,tone:`grayscale(${1-u*.45}) sepia(${.25*u}) contrast(1.05)`})}
  else if(t<6.6)k.photo('siblings',{box:box(960),cy:.45,tone:old});
  else if(t<8.6){const u=k.u(t,7.3,8.4,'soft');k.photo('jump-dusk',{box:box(k.lerp(960,1280,u)),tone:`saturate(${.62+.5*u}) sepia(${.28*(1-u)}) contrast(${.92+.1*u})`})}
  else k.photo('girl-field-sun',{z:k.lerp(1.06,1,k.u(t,8.6,13,'out')),tone:'saturate(1.1)'})
  if(t<4)for(let i=0;i<60;i++){const f=Math.floor(t*12);k.rect(280+720*k.rnd(i,f),720*k.rnd(i,f+9),1.6,1.6,'#fff',.35)}}});
