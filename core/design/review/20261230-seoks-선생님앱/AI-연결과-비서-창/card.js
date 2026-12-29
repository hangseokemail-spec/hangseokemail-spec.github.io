// 눌러 보는 시안. 실제로 설치하거나 로그인하지 않고, 적은 키는 어디에도 두지 않습니다.
// ?s=Claude:check,ChatGPT:on,Gemini:key 로 상태를 바로 엽니다. 상태는 check none key login ing late on up off.
// ?gemini=login 은 Gemini도 브라우저 로그인으로 할 때의 모습. ?slow=1 이면 저절로 연결되지 않아 25초 뒤 '로그인 창 열기'가 나옵니다.
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],q=new URLSearchParams(location.search),st=$('#stage');
const fit=()=>{st.style.transform=`scale(${Math.min(innerWidth/1440,innerHeight/820)}) translate(-50%,-50%)`};fit();addEventListener('resize',fit);
if(q.get('still'))document.head.insertAdjacentHTML('beforeend','<style>*{transition:none!important;animation:none!important}</style>');
$('#coil').innerHTML=Array.from({length:13},(_,i)=>`<i style="top:${22+i*54}px"></i>`).join('');
const GL=q.get('gemini')=='login';
const C={Claude:{co:'Anthropic',app:'Claude Code',ac:'garam@example.com',pl:'Max',nd:'Claude Pro 이상을 쓰실 때 연결됩니다'},ChatGPT:{co:'OpenAI',app:'Codex',ac:'garam@example.com',pl:'Plus',nd:'ChatGPT Plus나 Pro를 쓰실 때 연결됩니다'},Gemini:{co:'Google',app:'Gemini CLI',ac:GL?'garam@example.com':'AI 스튜디오 키',pl:'무료 키',nd:'구글 계정으로 연결됩니다'}};
const S={Claude:'login',ChatGPT:'login',Gemini:GL?'login':'key'},T={};let OD=[],KD='모르겠음';
const NAME={check:'확인 중',none:'설치 안 됨',key:'키 필요',login:'로그인 필요',ing:'로그인하는 중',late:'로그인하는 중',on:'연결됨',up:'업데이트 필요',off:'이 앱에서 끔'};
const ga=(k,a,b)=>k+(k=='Gemini'?b:/[aeiou]$/i.test(k)||k=='ChatGPT'?b:a);
// 상태마다 [글, 큰 단추, 할 일, 작은 단추들]
const V={check:k=>['이 컴퓨터에 연결되어 있는지 보고 있습니다.<br>잠시만 기다려 주세요','확인하는 중','',[]],
none:k=>[`${ga(k,'을','를')} 쓰려면 ${C[k].co}의 ${C[k].app}가 필요합니다.<br>공식 설치 프로그램을 받아 설치합니다`,'설치하기','inst',k=='Claude'?[['직접 설치하는 법 보기','how']]:[]],
login:k=>[`누르시면 브라우저에 ${C[k].co} 로그인이 열립니다.<br>${C[k].nd}`,'로그인하기','login',[]],
ing:k=>['브라우저에서 허용을 눌러 주세요.<br>누르시면 이 화면이 저절로 바뀝니다','그만두기','stop',[]],
late:k=>['아직 허용을 기다리고 있습니다.<br>로그인 창이 보이지 않으면 다시 열어 주세요','로그인 창 열기','again',[['그만두기','stop']]],
on:k=>[`<b>${C[k].ac}</b><br>${k=='Gemini'&&!GL?KD=='모르겠음'?'무료 키로 보고 있습니다':KD:C[k].pl+' 요금제'}`,'이 앱에서 끄기','off',[[k=='Gemini'&&!GL?'다른 키로 바꾸기':'다른 계정으로 바꾸기','out']]],
up:k=>[`${C[k].app}가 오래되어 답을 받지 못할 수 있습니다.<br>업데이트해도 로그인은 그대로입니다`,'업데이트하기','upd',[['이 앱에서 끄기','off']]],
off:k=>['로그인은 그대로 두고 이 앱에서만 쓰지 않습니다.<br>맡기는 차례에서도 빠집니다','다시 켜기','back',[]]};
const FREE='<b>구글 직원이 볼 수 있습니다</b><p>무료 키로 보낸 글은 구글이 제품 개선에 씁니다. 학생 자료는 다른 AI에 맡겨 주세요</p>',PAID='<b>문제가 의심되는 글은 구글 직원이 볼 수 있습니다</b><p>결제를 켠 키로 보낸 글은 제품 개선에 쓰지 않습니다</p>';
const kinds=()=>`<div class="kd" role="radiogroup" aria-label="어떤 키인가요"><span>어떤 키인가요</span>${['무료 키','결제를 켠 키','모르겠음'].map(x=>`<button role="radio" aria-checked="${KD==x}" class="${KD==x?'on':''}" data-v="${x}">${x}</button>`).join('')}</div>`,note=()=>`<div class="fr ${KD=='결제를 켠 키'?'calm':''}">${KD=='결제를 켠 키'?PAID:FREE}</div>`;
function card(k){const s=S[k],e=$(`.cd[data-c=${k}]`),v=V[s]?V[s](k):0,g=k=='Gemini';e.dataset.s=s;let h=`<h3>${k}<small>${C[k].co}</small><em>${NAME[s]}</em></h3>`;
if(s=='key')h+=`<p>구독 로그인으로는 연결되지 않습니다.<br>AI 스튜디오에서 키를 만들어 붙여 넣으세요</p><div class="kl"><label for="gk">만드신 키</label><button class="sm" data-f="stu">AI 스튜디오 열기</button></div><div class="kr"><input id="gk" type="password" autocomplete="off" placeholder="여기에 붙여 넣기"><button class="go2" data-f="key" disabled>연결</button></div>${kinds()}${note()}`;
else{h+=`<p>${v[0]}</p><button class="go2 ${['stop','off'].includes(v[2])?'q':''}" data-f="${v[2]}" ${v[2]?'':'disabled'}>${v[1]}</button>`;if(g){if(!GL&&s=='on')h+=kinds();h+=GL?`<div class="fr"><b>구글 직원이 볼 수 있습니다</b><p>학생 자료는 다른 AI에 맡겨 주세요</p></div>`:s=='on'||s=='off'?note():''}
h+=`<div class="fx ${g?'b':''}">${v[3].map(x=>`<button class="sm" data-f="${x[1]}">${x[0]}</button>`).join('')}</div>`}
e.innerHTML=h;e.querySelectorAll('[data-f]').forEach(b=>b.onclick=()=>act(k,b.dataset.f));e.querySelectorAll('[data-v]').forEach(b=>b.onclick=()=>{const i=$('#gk'),t=i&&i.value;KD=b.dataset.v;card(k);if(t){$('#gk').value=t;$('#gk').oninput()}});const i=e.querySelector('#gk');if(i)i.oninput=()=>e.querySelector('[data-f=key]').disabled=!$('#gk').value.trim()}
function set(k,s){clearTimeout(T[k]);S[k]=s;if(s=='on'){if(!OD.includes(k))OD.push(k)}else OD=OD.filter(x=>x!=k||s=='up');card(k);ord();tell()}
function wait(k){set(k,'ing');const go=()=>set(k,'on');T[k]=setTimeout(q.get('slow')?()=>set(k,'late'):go,q.get('slow')?25000:2500)}
function act(k,f){({login:()=>wait(k),again:()=>wait(k),stop:()=>set(k,'login'),inst(){set(k,'check');T[k]=setTimeout(()=>wait(k),1500)},how(){location.href='../처음-켜기/index.html?still=1&s=conn&cc=block&gd=1'},off:()=>set(k,'off'),back(){set(k,'check');T[k]=setTimeout(()=>set(k,'on'),900)},out:()=>set(k,k=='Gemini'&&!GL?'key':'login'),upd(){set(k,'check');T[k]=setTimeout(()=>set(k,'on'),1500)},key(){$('#gk').value='';set(k,'check');T[k]=setTimeout(()=>set(k,'on'),900)},stu(){$('#sy').textContent='AI 스튜디오를 브라우저에 열었습니다'}})[f]()}
function ord(){$('#od').innerHTML=OD.length?OD.map((k,i)=>`<button data-k="${k}">${i?'':'먼저 '}${k}</button>`).join('<i>›</i>')+`<p>${OD.length>1?'앞의 AI가 한도에 막히면 다음 AI가 이어서 합니다. 누르면 맨 앞으로 옵니다':'하나 더 연결해 두면 한도에 막힐 때 이어서 합니다'}</p>`:'<p>아직 연결한 AI가 없습니다. 둘 이상 연결해 두면<br>한 곳이 한도에 막힐 때 다른 AI가 이어서 합니다</p>';$$('#od button').forEach(b=>b.onclick=()=>{OD=[b.dataset.k,...OD.filter(x=>x!=b.dataset.k)];ord()})}
function tell(){const v=Object.entries(S),f=x=>v.find(e=>e[1]==x);$('#sy').textContent=f('late')?'로그인 창을 찾지 못하셨나요?':f('ing')?'브라우저에서 허용을 눌러 주세요':f('up')?`${C[f('up')[0]].app}를 업데이트해 주세요`:OD.length?`${OD.at(-1)} 연결을 마쳤습니다`:v.every(e=>e[1]=='check')?'연결된 AI를 확인하고 있습니다':'하나만 연결하셔도 됩니다'}
(q.get('s')||'').split(',').filter(Boolean).forEach(x=>{const[k,s]=x.split(':');if(C[k])S[k]=s;if(s=='on'||s=='up')OD.push(k)});if(q.get('kd'))KD=q.get('kd');Object.keys(S).forEach(card);ord();tell();
