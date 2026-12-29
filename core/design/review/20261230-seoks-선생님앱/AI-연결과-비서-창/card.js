// 눌러 보는 시안. 실제로 설치하거나 로그인하지 않습니다.
// ?s=Claude:check,ChatGPT:on,Gemini:login 로 상태를 바로 엽니다. 상태는 check none login ing late on up off. 세 회사가 같습니다.
// ?slow=1 이면 저절로 연결되지 않아 25초 뒤 '로그인 창 열기'가 나옵니다.
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],q=new URLSearchParams(location.search),st=$('#stage');
const fit=()=>{st.style.transform=`scale(${Math.min(innerWidth/1440,innerHeight/820)}) translate(-50%,-50%)`};fit();addEventListener('resize',fit);
if(q.get('still'))document.head.insertAdjacentHTML('beforeend','<style>*{transition:none!important;animation:none!important}</style>');
$('#coil').innerHTML=Array.from({length:13},(_,i)=>`<i style="top:${22+i*54}px"></i>`).join('');
const C={Claude:{co:'Anthropic',app:'Claude Code',ac:'garam@example.com',pl:'Max',nd:'Claude Pro 이상을 쓰실 때 연결됩니다'},ChatGPT:{co:'OpenAI',app:'Codex',ac:'garam@example.com',pl:'Plus',nd:'ChatGPT Plus나 Pro를 쓰실 때 연결됩니다'},Gemini:{co:'Google',app:'Antigravity CLI',ac:'garam@example.com',pl:'',nd:'구글 계정으로 연결됩니다'}};
const S={Claude:'login',ChatGPT:'login',Gemini:'login'},T={};let OD=[];
const NAME={check:'확인 중',none:'설치 안 됨',login:'로그인 필요',ing:'로그인하는 중',late:'로그인하는 중',on:'연결됨',up:'업데이트 필요',off:'이 앱에서 끔'};
const ga=(k,a,b)=>k+(k=='Gemini'?b:/[aeiou]$/i.test(k)||k=='ChatGPT'?b:a);
// 상태마다 [글, 큰 단추, 할 일, 작은 단추들]
const V={check:k=>['이 컴퓨터에 연결되어 있는지 보고 있습니다.<br>잠시만 기다려 주세요','확인하는 중','',[]],
none:k=>[`${ga(k,'을','를')} 쓰려면 ${C[k].co}의 ${C[k].app}가 필요합니다.<br>공식 설치 프로그램을 받아 설치합니다`,'설치하기','inst',k=='Claude'?[['직접 설치하는 법 보기','how']]:[]],
login:k=>[`누르시면 브라우저에 ${C[k].co} 로그인이 열립니다.<br>${C[k].nd}`,'로그인하기','login',[]],
ing:k=>['브라우저에서 허용을 눌러 주세요.<br>누르시면 이 화면이 저절로 바뀝니다','그만두기','stop',[]],
late:k=>['아직 허용을 기다리고 있습니다.<br>로그인 창이 보이지 않으면 다시 열어 주세요','로그인 창 열기','again',[['그만두기','stop']]],
on:k=>[`<b>${C[k].ac}</b><br>${C[k].pl?C[k].pl+' 요금제':'구글 계정으로 연결됨'}`,'이 앱에서 끄기','off',[['다른 계정으로 바꾸기','out']]],
up:k=>[`지금 설치된 ${C[k].app}에는 이 앱에 필요한 기능이 없습니다.<br>업데이트해도 로그인은 그대로입니다`,'업데이트하기','upd',[['이 앱에서 끄기','off']]],
off:k=>['로그인은 그대로 두고 이 앱에서만 쓰지 않습니다.<br>맡기는 차례에서도 빠집니다','다시 켜기','back',[]]};
function card(k){const s=S[k],e=$(`.cd[data-c=${k}]`),v=V[s]?V[s](k):0,g=k=='Gemini';e.dataset.s=s;let h=`<h3>${k}<small>${C[k].co}</small><em>${NAME[s]}</em></h3>`;
h+=`<p>${v[0]}</p><button class="go2 ${['stop','off'].includes(v[2])?'q':''}" data-f="${v[2]}" ${v[2]?'':'disabled'}>${v[1]}</button>`;if(g)h+='<div class="fr"><b>구글 직원이 볼 수 있습니다</b><p>구글도 비밀 자료는 넣지 말라고 합니다. 학생 자료는 다른 AI에 맡겨 주세요</p></div>';
h+=`<div class="fx ${g?'b':''}">${v[3].map(x=>`<button class="sm" data-f="${x[1]}">${x[0]}</button>`).join('')}</div>`;
e.innerHTML=h;e.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>act(k,b.dataset.f));}
function set(k,s){clearTimeout(T[k]);S[k]=s;if(s=='on'){if(!OD.includes(k))OD.push(k)}else OD=OD.filter(x=>x!=k||s=='up');card(k);ord();tell()}
function wait(k){set(k,'ing');const go=()=>set(k,'on');T[k]=setTimeout(q.get('slow')?()=>set(k,'late'):go,q.get('slow')?25000:2500)}
function act(k,f){({login:()=>wait(k),again:()=>wait(k),stop:()=>set(k,'login'),inst(){set(k,'check');T[k]=setTimeout(()=>wait(k),1500)},how(){location.href='../처음-켜기/index.html?still=1&s=conn&cc=block&gd=1'},off:()=>set(k,'off'),back(){set(k,'check');T[k]=setTimeout(()=>set(k,'on'),900)},out:()=>set(k,'login'),upd(){set(k,'check');T[k]=setTimeout(()=>set(k,'on'),1500)}})[f]()}
function ord(){$('#od').innerHTML=OD.length?`<ol>${OD.map((k,i)=>`<li><i>${i+1}</i>${k}${i?`<button data-k="${k}">먼저 쓰기</button>`:''}</li>`).join('')}${Object.keys(S).filter(k=>!OD.includes(k)).map(k=>`<li class="off2"><i></i>${k}<span>${S[k]=='off'?'꺼 둠':'연결 전'}</span></li>`).join('')}</ol><p>${OD.length>1?'앞의 AI가 한도에 막히면 다음 AI가 이어서 합니다':'하나 더 연결해 두면 한도에 막힐 때 이어서 합니다'}</p>`:'<p>아직 연결한 AI가 없습니다. 둘 이상 연결해 두면<br>한 곳이 한도에 막힐 때 다른 AI가 이어서 합니다</p>';$$('#od button').forEach(b=>b.onclick=()=>{OD=[b.dataset.k,...OD.filter(x=>x!=b.dataset.k)];ord()})}
function tell(){const v=Object.entries(S),f=x=>v.find(e=>e[1]==x);$('#sy').textContent=f('late')?'로그인 창을 찾지 못하셨나요?':f('ing')?'브라우저에서 허용을 눌러 주세요':f('up')?`${C[f('up')[0]].app}를 업데이트해 주세요`:OD.length?`${OD.at(-1)} 연결을 마쳤습니다`:v.every(e=>e[1]=='check')?'연결된 AI를 확인하고 있습니다':'하나만 연결하셔도 됩니다'}
(q.get('s')||'').split(',').filter(Boolean).forEach(x=>{const[k,s]=x.split(':');if(C[k])S[k]=s;if(s=='on'||s=='up')OD.push(k)});Object.keys(S).forEach(card);ord();tell();
