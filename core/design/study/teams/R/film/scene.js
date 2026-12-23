const B=60/72,b=x=>x*B;                       // 72박, 한 박 0.8333초
const M={cx:.45,cy:.43,z:2.3},BW='grayscale(1) contrast(1.12) brightness(1.34)',OLD='saturate(.62) sepia(.28) contrast(.94) brightness(1.08)';
const box=w=>[640-w/2,0,w,720],pick=(t,A)=>{let i=0;while(i<A.length-1&&t>=b(A[i+1][0]))i++;return{i,s:t-b(A[i][0]),v:A[i]}};
const F0={cx:.55,cy:.36};
function draw(k,t){const q=t/B;
 if(q<4){const s='그날 무엇을 먹었더라';const n=Math.ceil(s.length*k.cl((t-.5)/1));if(n>0)k.text(s.slice(0,n),640,374,{size:44,w:500,col:'#ece7dc',al:'center',a:1-k.u(q,2.7,3)})}
 else if(q<8)k.photo('father-feed2',{...F0,box:box(720),tone:BW});
 else if(q<12){const u=k.u(q,9.3,10.8,'soft');k.photo('boy-hat',{box:box(k.lerp(720,960,u)),cx:.47,cy:.4,tone:`grayscale(${1-u*.42}) sepia(${.26*u}) contrast(1.06)`})}
 else if(q<16)k.photo('siblings',{box:box(960),cy:.45,tone:OLD});
 else if(q<20){const u=k.u(q,17,18.6,'soft');k.photo('boys-truck',{box:box(k.lerp(960,1280,u)),cx:.5,cy:.36,z:1.02,tone:`saturate(${.62+.43*u}) sepia(${.28*(1-u)}) contrast(${.94+.08*u}) brightness(1.06)`})}
 else if(q<42){const C=[[20,'m'],[23,['fam-three',{cx:.19,cy:.5,z:2.6}]],[25,'m'],[27,['father-feed',{cx:.62,cy:.42,z:1.3}]],[29,'m'],[31,['girl-map',{cx:.79,cy:.47,z:1.9}]],[33,'e']],{v}=pick(t,C);
  if(v[1]==='m')k.photo('fam-three',M);else if(v[1]==='e'){const u=k.u(q,34.5,39,k.bez(.5,0,.15,1));k.photo('fam-three',{cx:k.lerp(M.cx,.5,u),cy:k.lerp(M.cy,.4,u),z:k.lerp(M.z,1,u)})}else k.photo(...v[1])}
 else if(q<62){const T=[['girl-doll',460,{cx:.42,cy:.3,z:1.02}],['skate-a',640,{cx:.42,cy:.45}],['boy-corn',430,{cx:.48,cy:.3}],['fishing-kids',600,{cx:.72,cy:.6,z:1.15}],['girl-map',440,{cx:.8,cy:.5,z:1.1}]].slice(0,4),X=[0];T.forEach(a=>X.push(X[X.length-1]+a[1]+6));
  const ST=[44,46.5,49,51.5];let x=0;ST.forEach((s,i)=>x+=k.u(q,s-.45,s+.55,k.bez(.6,0,.1,1))*(i<3?X[i+1]-X[i]:X[4]-X[3]));
  T.forEach(([n,w,o],i)=>{const a=X[i]-x;if(a<1280&&a+w>0)k.photo(n,{...o,box:[a,0,w,720]})});
  const a=X[4]-x,m=k.u(q,56,57.6,k.bez(.7,0,.1,1)),sh=Math.max(0,q-51)*16;
  if(a<1280){k.photo('kids-sing',{box:[a,0,1280,357],cx:.5,cy:.42+.004*Math.max(0,q-51),z:1.1});const w=500+sh;k.photo('skate-b',{box:[a,363,w,357],cx:.46,cy:.52,z:1.25});k.photo('girl-door',{box:[a+w+6,363,1280-w,357],cx:.72,cy:.55,z:1.25});
   if(m>0)k.photo('fam-porch',{box:[0,360-360*m,1280,720*m+.01],cy:.45})}}
 else if(q<74){const G=['brightness(1.04) saturate(.95)','brightness(1.12) saturate(1.25) hue-rotate(26deg)','brightness(1.3) saturate(.16) contrast(.86)','brightness(1.08) saturate(1.1) sepia(.12)','brightness(.88) saturate(1.3) sepia(.35)','brightness(.34) saturate(.7) hue-rotate(175deg)'],i=Math.min(5,Math.floor((q-62)/2)),s=t-b(62+2*i);k.photo('old-house',{tone:G[i],z:2,cx:.58,cy:.36});
  if(i===2)for(let j=0;j<220;j++){const y=(k.rnd(j,1)*760+s*(60+60*k.rnd(j,3)))%760-20;k.g.fillStyle='rgba(255,255,255,'+(.45+.5*k.rnd(j,4))+')';k.g.beginPath();k.g.arc(k.rnd(j)*1280+14*Math.sin(s+j),y,1.2+2.4*k.rnd(j,2),0,7);k.g.fill()}
  if(i===3)k.glow(160,40,1000,'rgb(255,214,140)',.35);if(i===4)k.glow(1180,120,900,'rgb(255,150,60)',.5);
  if(i===5){[[671,518],[868,520]].forEach(([x,y])=>{const g=k.g;g.save();g.globalCompositeOperation='screen';g.filter='blur(2px)';g.fillStyle='rgb(255,178,84)';[[-26,-55],[1,-55],[-26,1],[1,1]].forEach(([a,b])=>g.fillRect(x+a,y+b,24,53));g.restore();k.glow(x,y,150,'rgb(255,170,80)',.5)});k.vig(.55)}}
 else if(q<90){const S=[[.36,.62,2.5],[.75,.70,2.5],[.24,.27,2.5],[.80,.40,2.6]],tone='brightness(1.3)';if(q<84){const[cx,cy,z]=S[Math.floor((q-74)/2.5)];k.photo('supper',{cx,cy,z,tone})}else k.photo('supper',{z:1,tone})}
 else if(q<104){const R=[[0,0],[643,0],[0,363],[643,363]],E=[[90,92,[[0,{cx:.13,cy:.38,z:3.6}]]],[92,93.5,[[3,{cx:.86,cy:.52,z:3.6}]]],[93.5,95,[[1,{cx:.31,cy:.32,z:3.3}],[2,{cx:.72,cy:.32,z:3.3}]]],[95,96,[[0,{cx:.565,cy:.50,z:3.8}]]],[96,97,[[1,{cx:.53,cy:.24,z:3.4}],[3,{cx:.41,cy:.42,z:3.6}]]]];
  if(q<98){for(const[a,z,c]of E)if(q>=a&&q<z)c.forEach(([i,o])=>k.photo('fam-six',{...o,box:[...R[i],637,357]}))}
  else{k.photo('fam-six',{cy:.42});const w=6*(1-k.u(q,100,101.2,'io'));if(w>0){k.rect(640-w/2,0,w,720,'#000');k.rect(0,360-w/2,1280,w,'#000')}}}
 else if(q<112){const u=k.u(q,105,107.5,'io');k.photo('father-feed2',{...F0,box:box(720),tone:`grayscale(${1-u}) contrast(${1.12-.1*u}) brightness(${1.34-.14*u})`,a:1-k.u(q,110.4,111.8,'io')})}
 else k.text('사진 미국 의회도서관(공공 영역), 1939~1944년',640,372,{size:24,w:500,col:'#a9a398',al:'center',a:k.u(q,112,112.5)*(1-k.u(q,115,115.8))});
}
