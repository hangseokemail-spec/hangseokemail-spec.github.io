// 사진 한 장을 조각으로 먼저 보여 주고 마지막에 전체. 조각은 움직이지 않는다
const S=[[.36,.62,2.5],[.75,.70,2.5],[.24,.27,2.5],[.80,.40,2.6]],L=[2.4,2.4,2.4,2.4,4.4];
FILM({title:'한 장을 조각으로 보여 주고 마지막에 전체를 연다',note:'손, 그릇, 얼굴이 하나씩 온다. 보는 사람이 머릿속에서 식탁을 먼저 차린 뒤에 전체가 열린다.',dur:14,cuts:[2.4,4.8,7.2,9.6],shots:[1,3.4,6,8.4,9.8,13],
 beforeName:'흔한 방법: 전체를 보여 주며 천천히 다가가기',before:(k,t)=>k.photo('supper',{z:1+.06*t/14,tone:'brightness(1.28)'}),
 draw:(k,t)=>{const s=k.shot(t,L);if(s.i<4){const [cx,cy,z]=S[s.i];k.photo('supper',{cx,cy,z,tone:'brightness(1.28)'})}else k.photo('supper',{z:1,tone:'brightness(1.28)'})},
 sound:[{t:0,type:'pad',f:196,d:9.4,v:.25},{t:9.6,type:'pad',f:262,d:4.2,v:.35},{t:9.6,type:'pad',f:392,d:4.2,v:.2}]});
