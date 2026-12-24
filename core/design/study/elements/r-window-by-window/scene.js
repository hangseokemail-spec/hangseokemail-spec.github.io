// 어두운 벽에 창이 줄지어 있고 창마다 사진 한 장. 벽을 따라 옆으로 가다가 마지막 창으로 들어간다
const N=[['boy-hat',{cx:.46,cy:.38}],['girl-map',{cx:.8,cy:.45,z:1.5}],['father-feed',{cx:.6,cy:.42,z:1.05}],['supper',{cx:.72,cy:.35,z:1.35}],['fam-three',{cy:.42}]],GAP=720;
FILM({title:'어두운 벽의 창을 하나씩 지나 마지막 창으로 들어간다',note:'창 안은 따뜻하고 벽은 차다. 지날수록 벽이 밝아지고, 마지막 창만 화면 가득 열린다.',dur:13,cuts:[2,3.9,5.8,7.7,9.6],shots:[1,3,5.2,8.9,10.4,12.5],
 beforeName:'흔한 방법: 화면 가득한 사진을 옆으로 밀기',before:(k,t)=>{let x=0;[2,3.9,5.8,7.7].forEach(a=>x+=1280*k.u(t,a,a+.5,'io'));N.forEach(([n,o],i)=>{const a=i*1280-x;if(a>-1280&&a<1280)k.photo(n,{...o,box:[a,0,1280,720]})})},
 draw:(k,t)=>{const g=k.g;let x=0;[1.7,3.6,5.5,7.4].forEach(a=>x+=GAP*k.u(t,a,a+1.1,k.bez(.6,0,.2,1)));const l=k.u(t,0,9,'lin'),z=k.u(t,9.4,11,k.bez(.7,0,.15,1));
  const c=(a,b)=>Math.round(k.lerp(a,b,l));k.rect(0,0,1280,720,`rgb(${c(9,92)},${c(13,112)},${c(19,122)})`);k.rect(0,560,1280,46,`rgb(${c(6,22)},${c(10,38)},${c(22,84)})`);k.glow(640,120,900,'rgb(150,175,190)',.05+.2*l);
  N.forEach(([n,o],i)=>{const last=i===4,m=last?z:0,w=k.lerp(430,1280,m),h=k.lerp(330,720,m),X=k.lerp(640+i*GAP-x-215,0,m),Y=k.lerp(170,0,m),r=k.lerp(84,0,m),p=e=>q=>q.roundRect(X-e,Y-e,w+2*e,h+2*e,r+e);if(X>1300||X+w<-20)return;
   const near=1-Math.min(1,Math.abs(640+i*GAP-x-640)/GAP);
   if(m<1)k.clip(p(12*(1-m)),()=>k.rect(X-20,Y-20,w+40,h+40,`rgb(${c(26,150)},${c(31,166)},${c(38,172)})`));
   k.clip(p(0),()=>{k.photo(n,{...o,box:[X,Y,w,h],noclip:true,tone:`brightness(${.4+.62*near}) saturate(1.05)`});if(m<1){g.strokeStyle='rgba(0,0,0,.55)';g.lineWidth=16*(1-m);g.beginPath();p(0)(g);g.stroke()}})})}});
