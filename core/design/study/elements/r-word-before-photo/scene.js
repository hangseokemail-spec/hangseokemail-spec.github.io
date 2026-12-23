// 글이 먼저 혼자 뜬다. 글이 사라지고 빈 화면 0.5초 뒤에 사진이 온다
const Q=[['처음 물가에 앉았던 날','fishing-kids',{cx:.68,cy:.75,z:1.7}],['모자를 벗지 않던 해','boy-hat',{cy:.35}],['둘이 나란히 앉아','siblings',{cy:.45}]],D=4.6;
FILM({title:'글이 먼저 뜨고 사진이 나중에 온다',note:'글만 있는 동안 보는 사람이 제 기억을 떠올린다. 빈 화면 0.5초가 지나야 사진이 온다.',dur:13.8,cuts:[2.1,4.6,6.7,9.2,11.3],shots:[1.2,1.9,3,5.8,7.6,12.6],
 beforeName:'흔한 방법: 사진 위에 글을 같이 얹기',before:(k,t)=>{const i=Math.min(2,Math.floor(t/D)),q=Q[i];k.photo(q[1],{...q[2],z:(q[2].z||1)*(1+.05*(t/D-i))});k.rect(0,560,1280,160,'#000',.35);k.text(q[0],640,650,{size:44,al:'center'})},
 draw:(k,t)=>{const i=Math.min(2,Math.floor(t/D)),s=t-i*D,q=Q[i];k.rect(0,0,1280,720,'#fbfaf7');
  if(s<1.6){const n=Math.ceil(q[0].length*k.cl(s/.8));k.text(q[0].slice(0,n),640,372,{size:58,w:500,col:'#26241f',al:'center',a:1-k.u(s,1.35,1.6)})}
  const a=k.u(s,2.1,2.5,'out')*(i<2?1-k.u(s,4.3,4.6):1);if(a>0)k.photo(q[1],{...q[2],box:[240,90,800,540],a})}});
