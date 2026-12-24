// 눈밭이 하얗게 지워지고, 그 흰 바탕에서 얼굴이 천천히 떠오른다. 까만 바탕끼리도 같은 방법으로 잇는다
const N=[['snow-road',{cy:.5}],['boy-hat',{cx:.5,cy:.4}],['sparkler',{cy:.5}],['fam-porch',{cx:.5,cy:.42}]],C=[0,3.4,7.4,10.2];
FILM({title:'흰 바탕에서 다음 얼굴이 떠오른다',note:'눈밭이 하얗게 지워지고 그 흰 자리에서 얼굴이 떠오른다. 뒤는 까만 바탕으로 바꾼 것. 바탕이 같으니 사람만 바뀐다.',dur:14,cuts:[7.4],shots:[.8,2.8,4.3,6.6,9.9,13],
 beforeName:'흔한 방법: 1초 겹쳐 넘기기',before:(k,t)=>{let i=0;while(i<3&&t>=C[i+1])i++;k.photo(N[i][0],{...N[i][1],z:1+.01*(t-C[i])});if(i<3&&t>C[i+1]-1)k.photo(N[i+1][0],{...N[i+1][1],a:t-C[i+1]+1})},
 draw:(k,t)=>{
  if(t<7.4){const w=k.u(t,1,2.5,'io'),a=k.u(t,3.1,5.3,'io'),v=k.u(t,4.2,6.4,'io');
   k.rect(0,0,1280,720,'#f1f3f4');k.photo('snow-road',{cy:.5,z:1+.012*t,a:1-.93*w});
   k.photo('boy-hat',{cx:.5,cy:.4,z:1.09-.01*t,a,mode:'multiply',tone:`brightness(${k.lerp(1.75,1.04,v)}) contrast(${k.lerp(1.25,1,v)}) saturate(${k.lerp(.35,1,v)})`});
   if(t>5.2)k.photo('boy-hat',{cx:.5,cy:.4,z:1.09-.01*t,a:k.u(t,5.2,6.7,'io')})}
  else{const s=t-7.4,a=k.u(s,1.2,4,'io');
   k.photo('sparkler',{cx:.93,cy:.5,free:true,z:1+.006*s,tone:'contrast(1.75) brightness(1.02)'});
   k.photo('fam-porch',{cx:.5,cy:.42,z:1.07-.008*s,mode:'lighten',a,tone:`contrast(1.15) brightness(${k.lerp(.7,1.05,a)})`})}}});
