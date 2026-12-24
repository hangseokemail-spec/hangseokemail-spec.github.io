// 지금의 빈 식탁은 조용하고 그때는 시끄럽다. 소리와 그림을 같은 프레임에서 함께 자른다. 줄이거나 녹이지 않는다
const LOUD=[[1.9,3.4],[5.4,6.9],[9.4,10.6]],S=[],R=[[0,.5,1],[0,.5,1],[0,.6]];
S.push(...[.5,1.4,3.9,4.8,7.5,8.6,11.2,12.2].map(t=>({t,type:'tick',v:.05})));
LOUD.forEach(([a,b],j)=>{const d=b-a;S.push({t:a,type:'noise',f:900,d,v:.3},{t:a,type:'noise',f:2300,d,v:.2});
 for(let i=0;i<d/.25-.01;i++){const t=a+i*.25;S.push({t,type:'tone',f:[392,494,587,494,659,587][(i+j)%6],d:.24,v:.55});if(i%2==0)S.push({t,type:'kick',v:.9})}});
const G=[[['supper',{cy:.42}],['fam-six',{cy:.42,z:1.05}],['boys-truck',{cy:.4}]],[['kids-sing',{cy:.42}],['supper',{cx:.24,cy:.4,z:1.9}],['fam-three',{cy:.4,z:1.1}]],[['fam-six',{cx:.75,cy:.42,z:1.9}],['supper',{cy:.42}]]];
const NOW={cx:.5,cy:.55,tone:'saturate(.45) brightness(.8)'};
const L=[['table-chairs',NOW],['supper',{cy:.42}],['table-chairs',NOW],['kids-sing',{cy:.42}],['fam-six',{cy:.42}]];
FILM({title:'지금은 조용하고 그때는 시끄럽다. 소리도 컷으로 자른다',note:'빈 식탁은 꼼짝하지 않고 조용하다. 소리가 터지는 1.5초 동안만 그때 사진이 나온다. 소리는 두 화면이 같다.',dur:13,cuts:[1.9,3.4,5.4,6.9,9.4,10.6],
 shots:[1.2,2.1,2.6,4.4,5.6,9.6],beforeName:'흔한 방법: 소리와 따로 2.6초마다 녹이며 넘기기',afterName:'이 수법: 소리와 그림을 한 프레임에서 자르기',
 before:(k,t)=>{const D=2.6,i=Math.min(4,Math.floor(t/D)),u=i&&k.u(t,i*D,i*D+1,'io');const p=j=>k.photo(L[j][0],{...L[j][1],z:(L[j][1].z||1)*(1+.012*(t-j*D))});if(i&&u<1)p(i-1);k.g.save();if(i&&u<1){const [n,o]=L[i];k.photo(n,{...o,z:(o.z||1)*(1+.012*(t-i*D)),a:u})}else p(i);k.g.restore()},
 draw:(k,t)=>{const j=LOUD.findIndex(([a,b])=>t>=a&&t<b);if(j<0)return k.photo('table-chairs',NOW);const s=t-LOUD[j][0];let i=0;while(i<R[j].length-1&&s>=R[j][i+1])i++;const [n,o]=G[j][i];k.photo(n,{...o,z:(o.z||1)*(1.05+.03*(s-R[j][i])),tone:'saturate(1.1) brightness(1.12)'})},sound:S});
