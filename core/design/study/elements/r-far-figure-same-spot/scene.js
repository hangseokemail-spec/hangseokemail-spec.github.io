// 멀리 찍힌 작은 사람을 늘 같은 자리, 같은 키로 맞춘다. 컷마다 세상만 바뀐다. 발끝이 기준점
const S=[2.6,2.4,2.4,3.6],FX=.6,FY=.7,HT=.3;
// [이름, 사람 가운데 x, 발끝 y, 사람 키(사진 높이의 몫), 사진 세로/가로, 색 손질]
const P=[['dusk-figure',.607,.656,.182,854/1280,''],['skate-b',.3535,.705,.128,616/894,'contrast(1.05)'],['sunflower-field',.486,.75,.137,854/1280,''],['bike-beach',.619,.642,.242,854/1280,'']];
const put=(k,p,x)=>{const[n,px,foot,ht,r,tone]=p,vis=.5625/r,z=Math.max(1,HT/(ht/vis))*x;   // vis: 배율 1일 때 화면에 드는 사진 높이의 몫
 k.photo(n,{z,cx:px-(FX-.5)/z,cy:foot-(FY-.5)*vis/z,tone})};
FILM({title:'작은 사람은 그 자리에 두고 세상만 바꾼다',note:'사람의 발끝과 키를 화면의 같은 자리에 맞춘다. 밤, 겨울, 여름, 저녁으로 세상만 넘어간다. 네 장 모두 다른 사진이다.',dur:11,cuts:[2.6,5,7.4],shots:[1,2.5,2.7,5.2,7.2,8],
 beforeName:'흔한 방법: 찍힌 자리 그대로 1초씩 겹쳐 넘기기',before:(k,t)=>{const s=k.shot(t,S);k.photo(P[s.i][0],{z:1+.02*s.t});if(s.i<3&&s.d-s.t<1)k.photo(P[s.i+1][0],{a:1-(s.d-s.t)})},
 draw:(k,t)=>{const s=k.shot(t,S);put(k,P[s.i],1)}});
