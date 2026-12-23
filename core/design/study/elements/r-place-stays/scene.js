// 카메라는 한 자리. 사진 한 장의 빛만 바꾸고 딱 잘라 넘긴다
const L=[1.8,1.6,1.5,1.7,1.4,4],G=['brightness(1.02) saturate(.9)','brightness(1.12) saturate(1.25) hue-rotate(28deg)','brightness(.86) saturate(1.3) sepia(.35)','brightness(.36) saturate(.7) hue-rotate(175deg)','brightness(1.28) saturate(.18) contrast(.86)','brightness(1.05) saturate(1.05) sepia(.14)'];
FILM({title:'자리는 그대로 두고 빛만 바꿔 세월을 보낸다',note:'집도 나무도 한 치 움직이지 않는다. 낮, 여름, 저녁, 밤, 겨울이 지나고 다시 볕이 들 때 시간이 흐른 것을 안다.',dur:12,cuts:[1.8,3.4,4.9,6.6,8],shots:[1,2.6,4.2,5.8,7.3,10.5],
 beforeName:'흔한 방법: 철마다 다른 곳 사진 넘기기',before:(k,t)=>{const N=['blossom','sunflower-field','bench-autumn','stars','snow-road','path-trees'],i=Math.min(5,Math.floor(t/2)),q=k.cl((t-i*2)/.5);if(i)k.photo(N[i-1]);k.photo(N[i],{a:i?q:1})},
 draw:(k,t)=>{const s=k.shot(t,L);k.photo('old-house',{cy:.5,tone:G[s.i],z:1.02});
  if(s.i===2)k.glow(1180,120,900,'rgb(255,150,60)',.55);
  if(s.i===3){[[906,246],[948,246]].forEach(([x,y])=>k.glow(x,y,46,'rgb(255,190,90)',1));k.vig(.6)}
  if(s.i===4)for(let i=0;i<170;i++){const y=(k.rnd(i,1)*760+s.t*(60+60*k.rnd(i,3)))%760-20;k.g.fillStyle='rgba(255,255,255,'+(.5+.5*k.rnd(i,4))+')';k.g.beginPath();k.g.arc(k.rnd(i)*1280+14*Math.sin(s.t+i),y,1.5+2.6*k.rnd(i,2),0,7);k.g.fill()}
  if(s.i===5)k.glow(160,40,1000,'rgb(255,214,140)',.4*k.u(s.t,0,2.5,'out'))}});
