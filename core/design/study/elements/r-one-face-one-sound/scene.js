// 사람이 한 명 올 때마다 소리가 하나 는다. 한 사람이 빠지면 그 자리와 그 소리만 빈다. 소리는 두 화면이 같다
const B=.5,END=15,IN=[0,2,4,6],OUT=10,BACK=12,WHO=2,V=[[],[],[],[]],S=[];
const add=(i,t,o)=>{if(t<IN[i]-.001||t>=14||(i==WHO&&t>=OUT-.001&&t<BACK-.001))return;V[i].push(t);S.push({t,...o})};
const M=[784,659,587,659,784,880,784,587];
for(let n=0;n<28;n++){const t=n*B;if(n%2==0)add(0,t,{type:'tone',f:n%8<4?147:196,d:.6,v:.9});add(1,t+B/2,{type:'tick',v:.45});add(2,t,{type:'chime',f:M[n%8],d:.7,v:.6});if(n%2==1)add(3,t,{type:'tone',f:n%8<4?392:494,d:.3,v:.5})}
const P=[['father-feed2',{cx:.4,cy:.3,z:1.15}],['boy-hat',{cx:.47,cy:.4,z:1.05}],['girl-doll',{cx:.42,cy:.28,z:1.35}],['boy-corn',{cx:.47,cy:.3,z:1.2}]];
const W=272,H=430,X=i=>26+W/2+i*(W+45.3),Y=350;
const wall=k=>{const g=k.g,q=g.createLinearGradient(0,0,0,720);q.addColorStop(0,'#d9d0bf');q.addColorStop(1,'#bfb39d');g.fillStyle=q;g.fillRect(0,0,1280,720)};
const frame=(k,i,s,y,a,rot=0)=>{const g=k.g;g.save();g.translate(X(i),Y+y);g.rotate(rot);g.scale(s,s);g.globalAlpha=a;g.shadowColor='rgba(50,35,15,.45)';g.shadowBlur=26;g.shadowOffsetY=14;g.fillStyle='#fbf8f1';g.fillRect(-W/2,-H/2,W,H);g.shadowColor='transparent';k.photo(P[i][0],{...P[i][1],box:[-W/2+12,-H/2+12,W-24,H-24],a});g.restore()};
FILM({title:'한 사람이 올 때마다 소리가 하나 는다',note:'얼굴마다 제 소리가 있고, 제 음이 날 때 그 사진만 살짝 커진다. 10초에 한 사람이 빠지면 가락도 사라지고, 12초에 함께 돌아온다. 소리를 켜고 본다.',dur:END,cuts:[...IN.slice(1),OUT,BACK],
 shots:[1,3.03,5.02,8.02,11,12.53],beforeName:'흔한 방법: 넷이 처음부터 다 있고 소리만 는다',afterName:'이 수법: 얼굴과 소리가 함께 들고 난다',
 before:(k,t)=>{wall(k);for(let i=0;i<4;i++)frame(k,i,1+.0025*t,0,1)},
 draw:(k,t)=>{wall(k);for(let i=0;i<4;i++){
  let y=0,a=1;if(i>0){const u=k.u(t,IN[i]-.28,IN[i],'in');if(u<=0)continue;y=-620*(1-u)}
  if(i==WHO&&t>OUT-.05){const o=k.u(t,OUT-.05,OUT+.4,'in'),b=k.u(t,BACK-.28,BACK,'in');if(t<BACK-.28){y=620*o}else y=-620*(1-b);
   if(t>OUT+.1&&t<BACK){const g=k.g;g.save();g.globalAlpha=.55*k.u(t,OUT+.1,OUT+.5)*(1-b);g.strokeStyle='#8d7f66';g.lineWidth=2;g.strokeRect(X(i)-W/2,Y-H/2,W,H);g.restore()}}
  let last=-9;for(const q of V[i])if(q<=t)last=q;const d=t-last,p=d<.6?Math.exp(-d*7):0;frame(k,i,1+.075*p,y-10*p,a,(i%2?1:-1)*.012*p)}},sound:S});
