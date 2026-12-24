// 벽에 남은 액자 자국을 먼저 세 번 보이고, 같은 자리에 사진을 건다. 지나온 벽으로 되돌아가면 이번에는 다 차 있다
const X=490,Y=140,W=300,H=400;
const WALL=[['#7f9a86','#5d7a68','father-feed',{cx:.5,cy:.4}],['#8fb0bd','#6e93a3','girl-doll',{cx:.5,cy:.35}],['#cdb491','#b39770','boy-hat',{cx:.47,cy:.38}]];
const wall=(k,n,t,z)=>{const g=k.g,[a,b]=WALL[n];g.save();g.translate(640,340);g.scale(z,z);g.translate(-640,-340);
 k.rect(-80,-60,1440,840,a,1);
 for(let i=0;i<420;i++){const r=k.rnd(i,n);k.rect(-80+1440*k.rnd(i,n+3),-60+840*k.rnd(i,n+7),2+26*r,1.5,r>.5?'#ffffff':'#1c1a16',.05)}
 k.rect(-80,610,1440,170,b,1);k.rect(-80,604,1440,7,'#f2ead8',.35);
 g.save();g.filter='blur(16px)';g.globalAlpha=.34;g.fillStyle='#ffe9bd';const s=-60+26*t+n*90;for(const d of [0,235]){g.beginPath();g.moveTo(s+d+120,-80);g.lineTo(s+d+320,-80);g.lineTo(s+d+720,800);g.lineTo(s+d+430,800);g.fill()}g.restore()};
const mark=(k)=>{const g=k.g;g.save();g.filter='blur(3px)';g.strokeStyle='#2b2118';g.globalAlpha=.3;g.lineWidth=9;g.strokeRect(X-3,Y-3,W+6,H+6);g.restore();k.rect(X,Y,W,H,'#fff6e4',.34);
 g.save();g.fillStyle='#2a221b';g.beginPath();g.arc(X+W/2,Y+26,4.5,0,7);g.fill();g.globalAlpha=.28;g.fillRect(X+W/2+3,Y+28,16,3);g.restore()};
const frame=(k,n,u,sw)=>{const g=k.g,[, ,name,o]=WALL[n];g.save();g.translate(X+W/2,Y+26);g.rotate(sw);g.translate(-X-W/2,-Y-26+(1-u)*-46);g.globalAlpha=Math.min(1,u*2.2);
 g.save();g.shadowColor='rgba(20,12,4,.6)';g.shadowBlur=26+30*(1-u);g.shadowOffsetX=12+22*(1-u);g.shadowOffsetY=16+26*(1-u);g.fillStyle='#4a3121';g.fillRect(X-8,Y-8,W+16,H+16);g.restore();
 k.rect(X+6,Y+6,W-12,H-12,'#f4ecda',Math.min(1,u*2.2));k.photo(name,{box:[X+26,Y+26,W-52,H-52],...o,a:Math.min(1,u*2.2)});g.restore()};
const scene=(k,n,t,z,u,sw)=>{wall(k,n,t,z);mark(k);if(u>0)frame(k,n,u,sw||0);k.g.restore();k.vig(.4)};
FILM({title:'액자 뗀 자국을 먼저 보이고, 그 자리에 사진을 건다',note:'벽 셋에 빈 자국만 지나간다. 셋째 벽에서 사진이 걸리고, 지나온 벽으로 되돌아가면 거기에도 사진이 돌아와 있다.',dur:13,cuts:[2,3.8,8.4,10.4],shots:[1,2.8,5,6.6,9.4,12],
 beforeName:'흔한 방법: 처음부터 사진을 걸어 둔다',
 before:(k,t)=>{const s=k.shot(t,[2,1.8,4.6,2,2.6]);scene(k,[0,1,2,1,0][s.i],t,1+.012*s.t,1)},
 draw:(k,t)=>{const s=k.shot(t,[2,1.8,4.6,2,2.6]);
  if(s.i<2)scene(k,s.i,t,1.02,0);
  else if(s.i===2){const u=k.u(t,5.5,6.05,'out'),q=Math.max(0,t-6.05);scene(k,2,t,k.lerp(1.02,1.09,k.u(t,6.6,8.4,'soft')),u,t>6.05?.022*Math.exp(-3.2*q)*Math.sin(9*q):0)}
  else scene(k,s.i===3?1:0,t,s.i===3?1.05:k.lerp(1.05,1.12,k.u(t,10.4,13,'soft')),1)},
 sound:[{t:0,type:'pad',f:196,d:5.4,v:.16},{t:6.02,type:'tick',v:.6},{t:6.3,type:'pad',f:294,d:6,v:.3}]});
