// 화면 가득한 사진이 찰칵 하는 순간 벽의 액자가 된다. 물러나면 다음 세월이고, 먼저 걸린 사진은 그 벽에 그대로 있다
const F=[['fam-three',{cx:.5,cy:.36}],['siblings',{cx:.5,cy:.42}],['fam-six',{cx:.5,cy:.36}]],GAP=2150,ON=[0,4.2,8.4],SNAP=[2,6.2,10.4];
const WALL=[['#cfc2a6','#bdae8b','#7b684c'],['#8fa694','#7f9585','#4d5f53'],['#47526d','#525e7c','#262e40']],END=[.25,.2,.165];
FILM({title:'찍은 사진이 벽에 걸리고, 물러나면 다음 세월이다',note:'화면 가득한 장면이 찰칵 하고 액자가 된다. 물러날 때마다 먼저 걸린 사진이 하나씩 더 보인다.',dur:14,cuts:[2,4.2,6.2,8.4,10.4],shots:[1.5,2.1,3.8,5.8,7.9,13],
 beforeName:'흔한 방법: 1초 겹쳐 넘기기',before:(k,t)=>{const C=[0,4.6,9.2];let i=t<4.6?0:t<9.2?1:2;k.photo(F[i][0],{...F[i][1],z:1+.01*(t-C[i])});const n=C[i+1];if(n&&t>n-1)k.photo(F[i+1][0],{...F[i+1][1],a:t-n+1})},
 draw:(k,t)=>{const g=k.g,e=t<4.2?0:t<8.4?1:2,d=t-SNAP[e];
  if(d<0){k.photo(F[e][0],{...F[e][1],z:1+.014*(t-ON[e])});return}
  const p=k.u(d,0,e===2?1.7:1.15,'out'),s=.56*Math.pow(END[e]/.56,p)*(1-.008*Math.max(0,d-1)),cx=k.lerp(e*GAP,e*GAP/2,p),cy=k.lerp(0,170,p),W=WALL[e],X=x=>640+(x-cx)*s,Y=y=>360+(y-cy)*s;
  k.rect(0,0,1280,720,W[0]);g.fillStyle=W[1];
  for(let i=Math.floor((cx-640/s)/230)-1;i<=(cx+640/s)/230+1;i++)for(let j=Math.floor((cy-360/s)/230)-1;j<=(cy+360/s)/230+1;j++){const x=X(i*230+(j&1)*115),y=Y(j*230),r=30*s;g.beginPath();for(let q=0;q<5;q++){const a=q*1.2566+i;g.moveTo(x,y);g.ellipse(x+Math.cos(a)*r,y+Math.sin(a)*r,r*.75,r*.42,a,0,7)}g.fill()}
  k.rect(0,Y(1250),1280,1400,W[2]);k.rect(0,Y(1250),1280,30*s,'#fff',.2);
  for(let i=0;i<=e;i++){const x=X(i*GAP),y=Y(0),w=1280*s,h=720*s,m=100*s,b=62*s;
   g.save();g.shadowColor='rgba(0,0,0,.5)';g.shadowBlur=80*s;g.shadowOffsetY=34*s;g.fillStyle='#7d5a2b';g.fillRect(x-w/2-m-b,y-h/2-m-b,w+2*m+2*b,h+2*m+2*b);g.restore();
   k.rect(x-w/2-m-b*.6,y-h/2-m-b*.6,w+2*m+b*1.2,h+2*m+b*1.2,'#c79a55');k.rect(x-w/2-m,y-h/2-m,w+2*m,h+2*m,'#f3eee2');
   k.photo(F[i][0],{box:[x-w/2,y-h/2,w,h],...F[i][1],z:1.028})}
  k.glow(640,Y(-200),820,'rgba(255,205,135,.55)',e===2?1:.45,'soft-light');k.vig(e===2?.6:.35);
  if(d<.12)k.rect(0,0,1280,720,'#fff',.8*(1-d/.12))},
 sound:SNAP.flatMap(t=>[{t,type:'tick',v:.6},{t:t+.07,type:'noise',f:2500,d:.06,v:.35}])});
