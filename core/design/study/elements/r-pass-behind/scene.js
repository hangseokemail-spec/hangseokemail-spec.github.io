// 앞을 가리는 검은 기둥이 지나가는 0.8초 사이에 뒤 사진이 바뀐다. 사람은 늘 같은 자리, 같은 크기
const N=[['father-feed',{cx:.61,cy:.42,z:1.35}],['girl-doll',{cx:.37,cy:.27,z:1.45}],['girl-map',{cx:.78,cy:.5,z:2.3}],['girl-field-sun',{cx:.45,cy:.5,z:1.12}]],C=[2.2,4.6,7],d=.8;
FILM({title:'기둥 뒤로 지나갈 때마다 몇 살씩 자란다',note:'자른 자국이 안 보인다. 가까운 기둥이 화면을 쓸고 가는 사이에 뒤의 사진이 바뀌고, 옆으로 흐르는 움직임은 멈추지 않는다.',dur:11,cuts:[2.6,5,7.4],shots:[1,2.6,3.6,5,6.2,9.5],
 beforeName:'흔한 방법: 0.5초 겹쳐 넘기기',before:(k,t)=>{let i=0;const c=[2.6,5,7.4];while(i<3&&t>=c[i])i++;const s=i?t-c[i-1]:9;if(i)k.photo(...N[i-1]);k.photo(N[i][0],{...N[i][1],a:k.cl(s/.5)})},
 draw:(k,t)=>{const pan=i=>{const a=i?C[i-1]:0,b=i<3?C[i]+d:11;return k.lerp(-.03,.03,k.cl((t-a)/(b-a)))},P=(i,x,w)=>{const[n,o]=N[i],q={...o,cx:o.cx+pan(i),z:o.z*1.06};k.clip(g=>g.rect(x,0,w,720),()=>k.photo(n,q))};
  let i=0;while(i<3&&t>=C[i]+d)i++;
  if(i<3&&t>=C[i]){const u=(t-C[i])/d,W=620,x=k.lerp(1280+W/2,-W/2,u);P(i,0,Math.max(0,x));P(i+1,Math.max(0,x),1280);const g=k.g,q=g.createLinearGradient(x-W/2,0,x+W/2,0);[[0,0],[.22,.97],[.5,1],[.78,.97],[1,0]].forEach(([p,a])=>q.addColorStop(p,`rgba(20,14,10,${a})`));g.fillStyle=q;g.fillRect(x-W/2,0,W,720)}else P(i,0,1280)}});
