// 줄이 바로 터지는 규칙에서: 아무렇게나 두는 봇(급함)과 한 칸 홈을 남기는 봇(쌓기)의 차이
const {SHAPES,W,H,rng,rot}=require(require('path').resolve(process.argv[2]));
const names=Object.keys(SHAPES).filter(n=>SHAPES[n].w);
function pickr(r,w){let t=names.reduce((a,n)=>a+w[n],0),x=r()*t;for(const n of names)if((x-=w[n])<=0)return n;return names[0]}
const rots={};for(const n of names){let c=SHAPES[n].c,s=new Set;rots[n]=[];for(let i=0;i<4;i++){const k=c.map(q=>q.join()).sort().join('|');if(!s.has(k)){s.add(k);rots[n].push(c)}c=rot(c)}}
function run(seed,bot,w,N){const r=rng(seed);let g=Array.from({length:H+4},()=>0),R=H+4,F=(1<<W)-1,cl=[0,0,0,0,0],p=0,danger=0;const at=[];
 for(;p<N;p++){const n=pickr(r,w);let best=null;
  for(const c of rots[n]){const mw=Math.max(...c.map(q=>q[0])),mh=Math.max(...c.map(q=>q[1])),m=Array(mh+1).fill(0);c.forEach(([x,y])=>m[y]|=1<<x);
   for(let x=0;x+mw<W;x++){let y=0;const ok=y=>y+mh<R&&m.every((v,i)=>!(g[y+i]&(v<<x)));if(!ok(0))continue;while(ok(y+1))y++;
    const q=g.slice();m.forEach((v,i)=>q[y+i]|=v<<x);const L=q.filter(v=>v===F).length;const z=q.filter(v=>v!==F);while(z.length<R)z.unshift(0);
    let holes=0,agg=0,bump=0,hs=[],maxh=0;for(let k=0;k<W;k++){let h=0,s=0;for(let j=0;j<R;j++){if(z[j]>>k&1){if(!s){s=1;h=R-j}}else if(s)holes++}hs.push(h);agg+=h;maxh=Math.max(maxh,h)}
    for(let k=0;k<W-1-(bot==='쌓기'?1:0);k++)bump+=Math.abs(hs[k]-hs[k+1]);
    let sc=-7*holes-.35*agg-1*bump;if(bot==='급함')sc+=3*L;else{const high=maxh>7;sc+=high?4*L:[0,-5,-1,9,30][Math.min(4,L)];if(!high)sc-=hs[W-1]*3.5}
    if(!best||sc>best.sc)best={sc,z,L,maxh}}}
  if(!best)break;g=best.z;if(best.L){cl[Math.min(4,best.L)]++;at.push(p)}if(best.maxh>=9)danger++;if(best.maxh>H)break}
 return{p,cl,danger,gap:at.length>1?(at[at.length-1]-at[0])/(at.length-1):0}}
const base={};names.forEach(n=>base[n]=SHAPES[n].w);const s=Object.values(base).reduce((a,b)=>a+b);
const long={...base,scarf:base.scarf+s*.075};const no2={...long,two:8,sock3:12,corner:14,pad:14,hill:14,boot:7,boot2:7};
for(const[wn,w]of[['지금 조각',base],['긴 목도리 14%',long],['작은 조각 줄임',no2]])for(const b of['급함','쌓기']){const M=30,A=[];for(let i=0;i<M;i++)A.push(run(i+1,b,w,200));
 const c=[0,1,2,3,4].map(k=>A.reduce((a,v)=>a+v.cl[k],0)),t=c.reduce((a,b)=>a+b),lin=c.reduce((a,v,k)=>a+v*k,0),P=A.reduce((a,v)=>a+v.p,0);
 const sc=S=>c.reduce((a,v,k)=>a+v*S[k],0)/P;
 console.log(wn,b,'버틴 조각',(P/M).toFixed(0),'1/2/3/4줄 비율',c.slice(1).map(v=>(v/t*100).toFixed(0)+'%').join(' '),'터짐 간격(조각)',(P/t).toFixed(1),'조각당 점수 지금식',sc([0,100,240,420,640]).toFixed(0),'100/300/600/1000식',sc([0,100,300,600,1000]).toFixed(0),'위험(9줄↑)',(A.reduce((a,v)=>a+v.danger,0)/P*100).toFixed(0)+'%')}
