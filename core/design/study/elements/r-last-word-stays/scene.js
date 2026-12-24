// 끝말은 되풀이하다 끝에 '했'만 '한'으로 바꾼다. 끝말 하나를 못 박아 두고 앞말과 사진만 바꾼다. 마지막에 끝말이 옆으로 비키며 얼굴에 자리를 내준다
const L=[['밥을','supper',{cy:.45,z:1.12}],['노래를','kids-sing',{cy:.42,z:1.1}],['겨울을','skate-b',{cy:.5,z:1.35,cx:.4}],['하루를','fam-porch',{cy:.4,z:1.2}]],AT=[1,3,5,7,9];
const ty=386,S=74,X=664; // 끝말의 왼쪽 끝. 앞말은 여기서 오른쪽으로 맞춘다
FILM({title:'끝말은 못 박고 앞말과 사진만 바꾼다',note:'"함께했다"는 9초 동안 한 번도 움직이지 않는다. 마지막에 한쪽으로 비켜 가족에게 자리를 내주고, 한 글자만 바뀌어 지금 이야기가 된다.',dur:13.5,cuts:[1,3,5,7,9],shots:[.6,2.2,4.2,6.2,10.5,12.6],
 beforeName:'흔한 방법: 문장을 통째로 바꾼다',
 before:(k,t)=>{if(t<1)return k.rect(0,0,1280,720,'#0d0b0a');let i=0;while(i<4&&t>=AT[i+1])i++;const q=t-AT[i];
  if(i<4){k.photo(L[i][1],{...L[i][2],tone:'brightness(.55)'});k.text(L[i][0]+' 함께했다',640,[560,180,600,300][i],{size:S,w:500,al:'center',a:Math.min(1,q/.4),col:'#fff'})}
  else{k.photo('fam-six',{cy:.42,z:1.05});k.text('가족',640,600,{size:S,w:500,al:'center',col:'#fff'})}},
 draw:(k,t)=>{k.rect(0,0,1280,720,'#0d0b0a');const m=k.u(t,9,10.4,'soft');
  for(let i=0;i<4;i++){const a=k.u(t,AT[i]+.35,AT[i]+.95,'soft')*(1-k.u(t,AT[i+1]-.3,AT[i+1]+.1,'io'));if(a>0)k.photo(L[i][1],{...L[i][2],z:L[i][2].z+.02*(t-AT[i]),a:a*.8,tone:'brightness(.7) saturate(.9)'})}
  if(m>0){const w=820,h=620;k.photo('fam-six',{box:[60,50,w,h],cy:.42,z:k.lerp(1.1,1.03,k.u(t,9,13.5,'out')),a:m})}
  const a0=k.u(t,.1,.7),x=k.lerp(X,925,k.u(t,9,10.2,'soft'));
  for(let i=0;i<4;i++){const a=k.u(t,AT[i],AT[i]+.45,'out')*(1-k.u(t,AT[i+1]-.35,AT[i+1]-.02,'in'));if(a>0)k.text(L[i][0],X-20,ty,{size:S,w:500,al:'right',a,col:'#fff',shadow:1})}
  const c=k.u(t,10.9,11.5,'soft');k.text('함께했다',x,ty,{size:S,w:700,al:'left',a:a0*(1-c),col:'#ffe3b0',shadow:1});if(c>0)k.text('함께한다',x,ty,{size:S,w:700,al:'left',a:c,col:'#ffe3b0',shadow:1})},
 sound:[{t:0,type:'pad',f:196,d:9,v:.18},{t:1,type:'tick',v:.4},{t:3,type:'tick',v:.4},{t:5,type:'tick',v:.4},{t:7,type:'tick',v:.4},{t:9.3,type:'pad',f:294,d:4,v:.3}]});
