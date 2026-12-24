// 사진은 처음부터 끝까지 같은 자리, 같은 크기다. 가려 둔 양옆만 한쪽씩 딱 열린다
const X=60,W=1160,Y=74,HH=572,A=.472,B=.648;
const strip=(k,a,b)=>k.clip(g=>g.rect(X+W*a,Y,W*(b-a),HH),()=>k.photo('fam-six',{box:[X,Y,W,HH],cy:.41}));
FILM({title:'가운데는 그대로 두고 양옆을 한쪽씩 연다',note:'사진은 움직이지도 커지지도 않는다. 오른쪽이 열리고 0.6초 뒤 왼쪽이 열린다. 겹쳐 넘기지 않고 딱 열린다.',dur:9,cuts:[2,3.6,4.2],shots:[1,2.6,3.5,3.8,4.4,7],
 beforeName:'흔한 방법: 전체를 바로 띄우고 조금씩 키우기',before:(k,t)=>{if(t<2)k.photo('supper',{z:1+.015*t,cy:.6});else k.photo('fam-six',{cy:.36,z:1+.018*(t-2),a:k.u(t,2,2.5)})},
 draw:(k,t)=>{if(t<2){k.photo('supper',{cy:.6});return}
  strip(k,t>=4.2?0:A,t>=3.6?1:B)},
 sound:[{t:3.6,type:'tick',v:.5},{t:4.2,type:'tick',v:.5},{t:4.2,type:'pad',f:220,d:4,v:.3}]});
