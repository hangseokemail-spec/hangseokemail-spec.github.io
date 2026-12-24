// 음악이 뚝 끊긴다. 빈 0.9초. 그림이 0.13초 먼저 켜지고 소리가 뒤따라 친다. 두 화면의 소리는 같다
const LEAD=.13,HITS=[2.9,6.9],S=[];
const N=[196,247,294,247];
for(let i=0;i<4;i++){S.push({t:i*.5,type:'kick',v:.8},{t:i*.5+.25,type:'tick',v:.18},{t:i*.5,type:'tone',f:N[i],d:.42,v:.35})}
for(let i=0;i<6;i++){const t=HITS[0]+i*.5;if(t<5.95)S.push({t,type:'kick',v:i?.8:1},{t:t+.25,type:'tick',v:.18},{t,type:'tone',f:N[i%4]*1.12,d:.42,v:.35})}
S.push({t:HITS[0],type:'chime',f:588,v:.6},{t:HITS[1],type:'kick',v:1},{t:HITS[1],type:'chime',f:784,v:.7},{t:HITS[1],type:'pad',f:196,d:4,v:.45},{t:HITS[1],type:'pad',f:294,d:4,v:.35});
const P=[['footprint',{}],['tricycle',{cx:.5,cy:.5}],['steps-feet',{cx:.6,cy:.5}],['door',{}]],Q=[['girl-door',{cx:.7,cy:.5,z:1.5}],['boys-truck',{cy:.38}],['siblings',{cy:.42}]];
const run=(k,t,lead)=>{const a=HITS[0]-lead,b=HITS[1]-lead;
 if(t<2){const i=Math.min(3,Math.floor(t/.5));k.photo(P[i][0],P[i][1])}
 else if(t<a){}
 else if(t<6){const i=t<HITS[0]+1?0:t<HITS[0]+2?1:2;k.photo(Q[i][0],{...Q[i][1],z:(Q[i][1].z||1)*(1+.02*(t-a))})}
 else if(t<b){}
 else k.photo('jump-dusk',{z:k.lerp(1.1,1,k.u(t,b,b+3.4,'out')),cx:.5,cy:.45})};
FILM({title:'비운 뒤에는 그림이 먼저, 소리가 0.13초 뒤',note:'음악이 끊긴 뒤 돌아오는 두 곳(2.9초, 6.9초)을 본다. 소리는 두 화면이 같고, 오른쪽만 그림이 0.13초 먼저 켜진다. 소리를 켜고 본다.',dur:11,cuts:[2,2.9-LEAD,2.9,6,6.9-LEAD,6.9],
 shots:[1.7,2.4,2.82,2.95,6.82,8.5],beforeName:'흔한 방법: 그림과 소리를 같은 때에',afterName:'이 수법: 그림이 0.13초 먼저',
 before:(k,t)=>run(k,t,0),draw:(k,t)=>run(k,t,LEAD),sound:S});
