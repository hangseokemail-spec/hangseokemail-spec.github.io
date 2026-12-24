// 사진이 책상에 닿는 순간이 음이다. 보는 자리를 바꾸는 컷은 음과 음 사이에 둔다
const B=.6,T0=.6,F=[392,494,587,784,659,587,494,659,784,988],N=F.length,H=F.map((_,i)=>T0+i*B),S=[];
H.forEach((t,i)=>S.push({t,type:'chime',f:F[i],d:1.3,v:.6},{t,type:'tick',v:.12}));S.push({t:H[N-1],type:'pad',f:196,d:3,v:.4});
const C=['tricycle','boy-hat','girl-map','puppy','siblings','boys-truck','skate-b','fam-porch','supper','fam-three'],O={'boy-hat':{cy:.35},'girl-map':{cx:.8,cy:.45,z:1.6},'boys-truck':{cy:.38},'fam-porch':{cy:.4},'supper':{cy:.42},'fam-three':{cy:.4}};
// 책상 위 자리(가로 1280 기준), 기울기
const X=[[170,190,-.07],[415,170,.05],[660,200,-.03],[905,175,.06],[1120,215,-.05],[190,500,.06],[430,520,-.06],[675,500,.03],[915,525,-.04],[640,355,.015]];
const table=k=>{const g=k.g;g.fillStyle='#3a2a1f';g.fillRect(-900,-600,3100,2000);for(let i=0;i<90;i++){g.fillStyle=`rgba(${i%2?'255,220,180':'0,0,0'},${.02+.035*k.rnd(i)})`;g.fillRect(-900,-600+i*22+k.rnd(i,2)*12,3100,2+6*k.rnd(i,3))}};
const card=(k,i,t)=>{const u=k.u(t,H[i]-.2,H[i],'in');if(u<=0)return;const [x,y,r]=X[i],w=i==9?400:236,h=w*.72,g=k.g,d=1-u,z=1+.5*d;
 g.save();g.translate(x,y-150*d);g.rotate(r+.12*d);g.scale(z,z);g.globalAlpha=k.cl(u*25);g.shadowColor='rgba(0,0,0,.6)';g.shadowBlur=8+50*d;g.shadowOffsetY=4+60*d;g.fillStyle='#f4efe4';g.fillRect(-w/2,-h/2,w,h);g.shadowColor='transparent';k.photo(C[i],{...O[C[i]],box:[-w/2+9,-h/2+9,w-18,h-18],a:k.cl(u*25)});g.restore()};
// 보는 자리: [시작, 가운데x, 가운데y, 배율]. 바뀌는 때는 모두 음과 음의 한가운데
const V=[[0,300,190,2.1],[H[1]+B/2,780,190,1.9],[H[3]+B/2,1000,230,2.3],[H[4]+B/2,330,500,2.1],[H[6]+B/2,790,500,1.9],[H[8]+B/2,640,360,1]];
FILM({title:'손이 닿는 순간이 음이고 컷은 그 사이에 쉰다',note:'사진이 책상에 닿을 때마다 음이 난다. 보는 자리를 바꾸는 컷은 음에서 0.3초 비켜 있다. 소리를 켜고 본다.',dur:9,cuts:V.slice(1).map(v=>v[0]),
 shots:[1.1,1.75,2.35,3.7,5.3,8],beforeName:'흔한 방법: 음마다 사진을 갈아 끼우기',afterName:'이 수법: 음은 움직임이, 컷은 음 사이에',
 before:(k,t)=>{let i=0;while(i<N-1&&t>=H[i+1])i++;k.photo(C[i],O[C[i]]||{})},
 draw:(k,t)=>{let v=V[0];for(const q of V)if(t>=q[0])v=q;const g=k.g;g.save();g.translate(640,360);const last=v[3]==1,z=last?1.12-.06*k.u(t,v[0],9,'out'):v[3];g.scale(z,z);g.translate(-v[1],-v[2]);table(k);for(let i=0;i<N;i++)card(k,i,t);g.restore();k.vig(.45)},sound:S});
