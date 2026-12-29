// 눌러 보는 시안. 실제 AI에 보내지 않습니다. 부탁 세 가지만 흉내 냅니다.
// ?p=closed|idle|work|done|card|limit|warn|gemini 로 장면을 바로 엽니다. &w=420..600 너비, &side=left 왼쪽, &lim=1|2 는 일하다가 한도에 막힌 회사 수.
// &at=none 은 Claude가 다시 쓸 수 있는 시각을 알려 주지 않을 때. p=doc 은 ChatGPT가 학생 문서를 처음 열 때.
{const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],Q=new URLSearchParams(location.search),st=$('#stage'),pn=$('#pn');
const AC={Claude:'Anthropic',ChatGPT:'OpenAI',Gemini:'Google'},AT='오후 3시',NO=Q.get('at')||'';let lock=[];
let ON=['Claude','ChatGPT','Gemini'],use='자동',who='Claude',use_=62,lim=+Q.get('lim')||0,cv=[],qu=[],busy=0,hold='',look=1,stud=0,warned=0,W=+Q.get('w')||500,tm=0,cur=null;
const BT=$('.now .bubble')?.firstChild.textContent;const OLD={3:$$('.now .dr')[2].children[1].innerHTML,4:$$('.now .dr')[3].children[1].innerHTML,t:$('.now .draft .cap span').textContent,s3:$$('.now .dr')[2].children[2].textContent,s4:$$('.now .dr')[3].children[2].textContent};
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const J={edit:{q:'실시한 날은 12월 3일이에요. 붙임은 2부로 고쳐 주세요',st:['초안 다시 읽기','고칠 칸 찾기','두 칸 고치기'],a:'두 칸을 고쳤습니다. 나머지는 그대로입니다. 다이어리에는 12월 2일로 적혀 있으니 한 번 봐 주세요.',c:[['3번 실시한 날','2026. 12. 2.','2026. 12. 3.'],['4번 붙임','1부','2부']]},
title:{q:'제목을 짧게 줄여 주세요',st:['초안 다시 읽기','제목 고치기'],a:'제목을 줄였습니다.',c:[['제목','안전교육 실시 결과 회신','안전교육 결과 회신']]},
stud:{q:'안전교육을 못 받은 학생 명단을 붙임으로 만들어 줘. 학번도 적어 줘',st:['이수 명단 읽기','못 받은 학생 찾기','붙임 만들기'],a:'세 명을 찾아 붙임으로 만들었습니다. 새 문서로 열어 두었습니다.',c:0},
etc:{st:['부탁 읽기','답 쓰기'],a:'눌러 보는 시안이라 이 부탁은 흉내 내지 않습니다.',c:0}};
const kind=t=>/상담|학번|세특|생활기록부|명단/.test(t)?'stud':/제목/.test(t)?'title':/12월 3일|붙임/.test(t)?'edit':'etc';
const talk=n=>{const b=$('.now .bubble');if(b)b.firstChild.textContent=n?`말씀하신 ${n>1?'두':'한'} 곳을 고쳤습니다. 확인해 주세요`:BT};
const hot=e=>{e.classList.remove('hot');void e.offsetWidth;e.classList.add('hot')};
function paper(k,un){const r=$$('.now .dr');st.classList.toggle('chk',!un);if(k=='edit'){talk(un?0:2);r[2].children[1].innerHTML=un?OLD[3]:OLD[3].replace('12. 2.','12. 3.').replace(/<s>.*?<\/s>/,'<s>2026. 12. 2.</s>');r[3].children[1].innerHTML=un?OLD[4]:OLD[4].replace('1부','2부').replace(/<s>.*?<\/s>/,'<s>붙임 1부</s>');r[2].children[2].textContent=un?OLD.s3:'말씀대로 고침';r[3].children[2].textContent=un?OLD.s4:'말씀대로 고침';hot(r[2]);hot(r[3])}if(k=='title')$('.now .draft .cap span').textContent=un?OLD.t:'안전교육 결과 회신'}
const steps=(k,n,end)=>`<ol class="sp3">${J[k].st.map((s,i)=>`<li class="${i<n?'y':i==n&&!end?'n':''}">${s}${i==n&&!end?'<button class="tx" data-f="stop">그만두기</button>':''}</li>`).join('')}</ol>`;
const card=k=>{const o=ON.length?ON:Object.keys(AC).filter(x=>x!=k);const s=hold2;return `<div class="cd" data-s="${s}"><h3>${k}<small>${AC[k]}</small><em>${s=='ing'?'로그인하는 중':'로그인 필요'}</em></h3><p>${s=='ing'?'브라우저에서 허용을 눌러 주세요. 연결되면 쓰시던 부탁을 이어서 보냅니다':'한 번만 로그인하시면 쓰시던 부탁을 이어서 보냅니다'}</p><button class="go2 ${s=='ing'?'q':''}" data-f="${s=='ing'?'nolog':'log'}">${s=='ing'?'그만두기':'로그인하고 이어서 보내기'}</button>${s=='ing'?'':`<div class="oth">다른 AI로${Object.keys(AC).filter(x=>x!=k).map(x=>`<button class="tx" data-k="${x}">${x}</button>`).join('')}</div>`}</div>`};let hold2='login';
const row=m=>({me:()=>`<div class="me">${esc(m.t)}</div>`,ai:()=>`<div class="ai">${m.t}</div>`,sw:()=>`<div class="sw"><span>${m.t}</span>${m.s?`<small>${m.s}</small>`:''}</div>`,st:()=>steps(m.k,m.n,m.end),ch:()=>`<div class="ch ${m.un?'un':''}"><h4>${m.un?'되돌렸습니다':`바꾼 것 ${J[m.k].c.length}곳`}<button data-u="${m.id}">${m.un?'다시 고치기':'되돌리기'}</button></h4>${J[m.k].c.map(c=>`<div><small>${c[0]}</small><s>${c[1]}</s><em>${c[2]}</em></div>`).join('')}</div>`,cd:()=>card(m.k),re:()=>`<div class="re"><button data-f="redo">다시 하기</button></div>`})[m.y]();
function draw(){const fo=document.activeElement&&document.activeElement.id=='ti';pn.innerHTML=`<div class="gp" tabindex="0" role="separator" aria-orientation="vertical" aria-label="창 너비" aria-valuemin="420" aria-valuemax="600" aria-valuenow="${W}"></div><div class="ph"><img src="그림/새/right.webp" alt="">비서<button data-f="side">${st.classList.contains('lf')?'오른쪽으로 옮기기':'왼쪽으로 옮기기'}</button><button data-f="fold">접기</button></div>
<div class="cv" role="log">${cv.length?cv.map(row).join(''):`<div class="ai"><b>안전교육 결과 회신하기</b>를 보고 있습니다. 고칠 곳을 말씀해 주세요.</div><div class="sg">${[J.edit.q,J.title.q].map(t=>`<button data-t="${t}">${t}</button>`).join('')}</div>`}</div>
<div class="ft3">${qu.length?`<ul class="qu">${qu.map((t,i)=>`<li><b>기다리는 부탁 ${i+1}</b><span>${esc(t)}</span><button class="tx" data-q="${i}">부탁 취소</button></li>`).join('')}</ul>`:''}
${ON.length&&use_>=80&&who!='Gemini'&&!(who=='Claude'&&NO)?`<div class="us" style="--u:${use_}%"><span>${who} ${use_}% 사용, ${AT}에 다시 채워집니다</span><i></i></div>`:''}
<div class="bxi"><div class="now2 ${look?'':'off'}">${look?'<small>지금 보는 일</small>안전교육 결과 회신하기':'보는 일 없이 묻습니다'}<button class="tx" data-f="look">${look?'함께 보내지 않기':'함께 보내기'}</button></div><textarea id="ti" aria-label="비서에게 부탁할 일" placeholder="${busy?'더 쓰시면 차례를 기다렸다가 합니다':'부탁하실 일을 적어 주세요'}"></textarea><div class="pk2"><span>쓰는 AI</span>${['자동',...Object.keys(AC)].map(x=>`<button data-a="${x}" aria-pressed="${use==x}" class="${use==x?'on':''}">${x}</button>`).join('')}<button class="snd" data-f="send" disabled>${busy?'차례에 넣기':'보내기'}</button></div></div></div>${cur?warn():''}`;bind();if(fo&&!cur)$('#ti').focus();if(cur)$('.wn .g').focus({preventScroll:true});const c=$('.cv');c.scrollTop=c.scrollHeight}
const keep=f=>{const v=$('#ti')?$('#ti').value:'';f();if($('#ti')&&v){$('#ti').value=v;$('#ti').oninput()}};
// 풀리는 시각: ChatGPT는 늘 알려 주고, Claude는 알려 줄 때만, Gemini는 알려 주지 않음
const tells=k=>k=='ChatGPT'||k=='Claude'&&!NO,wt=()=>lock.find(tells),names=()=>lock.join('와 ');
let more=0;
const DOC='안전교육 이수 명단.hwpx',turns=()=>Math.max(0,cv.filter(x=>x.y=='me').length-(cur.y=='stu'?0:1));
function warn(){const y=cur.y,g=y=='gem',d=y=='doc',t=y=='stu'?cur.t:cv.findLast(x=>x.y=='me').t,m=esc(t).replace(/상담|학번|세특|생활기록부|명단/g,'<mark>$&</mark>'),w=wt(),f=lock[0],to=g?'Gemini':who,n=turns(),nx=use=='자동'?ON.filter(x=>x!=who&&!lock.includes(x)):[],cg=nx.includes('ChatGPT'),gm=nx.includes('Gemini');
const sub=y!='stu'||!nx.length?'':nx[0]=='Gemini'?'사용량을 다 써서 Gemini로 갈 때는 다시 여쭙습니다':`사용량을 다 쓰면 ${AC[nx[0]]}의 ${nx[0]}로 이어집니다. ${[cg?'ChatGPT가 학생 문서를 열 때':'',gm?'Gemini로 갈 때':''].filter(Boolean).join('와 ')}는 다시 여쭙습니다`;
const where=`${AC[to]}의 ${to}${sub?`<small>${sub}</small>`:''}${to=='Gemini'?'<small class="rd">구글 직원이 볼 수 있습니다. 구글도 비밀 자료는 넣지 말라고 합니다</small>':''}`;
const what=d?`${DOC}의 내용<small>학생 정보가 들어 있는 것 같습니다</small>`:`지금 쓰신 글${n?`, 앞 대화 ${n}번`:''}${g?', 그때 연 문서의 내용 일부':''}`;
return `<div class="wn" role="dialog" aria-modal="true" aria-labelledby="wh"><div><h3 id="wh">${g?'Gemini에 학생 정보를 보낼까요?':d?`${who}가 이 문서를 열어도 될까요?`:'학생 정보가 들어 있는 것 같습니다'}</h3>${g?`<p>${names()} 사용량을 다 썼습니다. ${w?`${AT}부터 ${w}를 다시 쓸 수 있습니다.`:`언제 다시 쓸 수 있는지는 ${f}가 알려 주지 않았습니다.`}</p>`:''}
<dl class="wh2"><dt>어디로</dt><dd>${where}</dd><dt>무엇이</dt><dd class="${d?'':'x'}">${what}${d?'':`<button class="tx" data-f="more" aria-expanded="${!!more}">${more?'접기':'펼쳐 보기'}</button>`}</dd></dl>${more&&!d?`<div class="see">${m}${look?'<small>지금 보는 일: 안전교육 결과 회신하기</small>':''}${g?`<small>그때 연 문서: ${DOC}</small>`:''}</div>`:''}
${g?`<div class="bt"><button class="g w" data-f="later">${w?`${AT}에 ${w}로 이어서 하기`:'나중에 다시 하기'}</button><button data-f="quit">지금은 그만두기</button><button data-f="gem">Gemini로 보내기</button></div><p class="hush">${w?'앱을 켜 두시면 저절로 이어서 합니다. 끄시면 이 부탁은 사라집니다':'부탁은 이 창에 남겨 둡니다. 앱을 끄시면 사라집니다'}</p>`:d?'<div class="bt"><button class="g" data-f="shut">열지 않기</button><button data-f="open">열어서 이어 하기</button></div>':'<div class="bt"><button class="g" data-f="edit">고쳐 쓰기</button><button data-f="ok">그대로 보내기</button></div>'}</div></div>`}
const rest=()=>{const w=wt();cv.push({y:'ai',t:w?`${AT}에 ${w}로 이어서 하겠습니다. 앱을 켜 두셔야 하고, 끄시면 이 부탁은 사라집니다.`:'부탁을 남겨 두었습니다. 나중에 [다시 하기]를 눌러 주세요. 앱을 끄시면 사라집니다.'});if(!w)cv.push({y:'re'})};
function send(t,again){t=t.trim();if(!t)return;if(busy){qu.push(t);return draw()}who=use=='자동'?ON.find(x=>!lock.includes(x))||ON[0]||'Claude':use;const k=kind(t);
if(k=='stud'&&!warned){cur={y:'stu',t};return draw()}if(k=='stud')stud=1;if(!again)cv.push({y:'me',t});
if(!ON.includes(who)){hold=t;hold2='login';cv=cv.filter(m=>m.y!='cd');cv.push({y:'cd',k:who});return draw()}run(k)}
function run(k){busy=1;const m={y:'st',k,n:0};cv.push(m);keep(draw);const go=()=>{if(Q.get('hold'))return;tm=setTimeout(()=>{if(m.n==1&&lim>0){lim--;return shift(m,go)}m.n++;if(m.n<J[k].st.length){keep(draw);return go()}m.end=1;busy=0;cv.push({y:'ai',t:J[k].a});if(J[k].c){cv.push({y:'ch',k,id:Date.now()+Math.random()});paper(k)}keep(draw);if(qu.length)tm=setTimeout(()=>send(qu.shift()),500)},1000)};m.go=go;go()}
const run2=m=>{tm=setTimeout(()=>{m.end=1;busy=0;cv.push({y:'ai',t:J[m.k].a});keep(draw)},2000)};
// 한도에 막히면 묻지 않고 다음 회사로. 다만 학생 정보가 든 대화를 Gemini가 이어받을 때만 한 번 더 여쭘
function shift(m,go){const from=who,to=(lock.push(from),ON.find(x=>!lock.includes(x)));if(!to){m.end=1;busy=0;cv.push({y:'ai',t:`${names()} 사용량을 다 썼습니다.`});rest();return keep(draw)}
if(to=='Gemini'&&stud){cur={y:'gem',m,go,from};return keep(draw)}pass(from,to);if(stud&&to=='ChatGPT')cur={y:'doc',m,go};keep(draw);if(!cur)go()}
const pass=(a,b)=>{who=b;use_=20;const i=cv.length-1;cv.splice(i,0,{y:'sw',t:`${a} 사용량을 다 써서 ${b}가 이어서 합니다`,s:stud&&b!='Gemini'?'앞 대화의 글만 넘어갑니다. 학생 문서는 열기 전에 여쭙습니다':''})};
const F={side(){st.classList.toggle('lf');keep(draw)},fold(){st.classList.remove('op');$('#ai0').focus()},look(){look=!look;keep(draw)},send(){const t=$('#ti').value;$('#ti').value='';send(t);$('#ti')?.focus()},
stop(){clearTimeout(tm);busy=0;const m=cv.findLast(x=>x.y=='st');m.end=1;cv.push({y:'ai',t:'그만두었습니다. 바꾼 것은 없습니다.'});keep(draw);if(qu.length)tm=setTimeout(()=>send(qu.shift()),500)},
log(){hold2='ing';keep(draw);tm=setTimeout(()=>{ON.push(who);cv=cv.filter(m=>m.y!='cd');cv.push({y:'sw',t:`${who} 연결됨, 쓰시던 부탁을 이어서 보냅니다`});send(hold,1)},2500)},nolog(){clearTimeout(tm);hold2='login';keep(draw)},
ok(){const t=cur.t;cur=null;warned=1;stud=1;send(t)},edit(){const t=cur.t;cur=null;draw();$('#ti').value=t;$('#ti').oninput();$('#ti').focus()},
gem(){const c=cur;cur=null;pass(c.from,'Gemini');draw();c.go()},more(){more=!more;keep(draw)},open(){const c=cur;cur=null;draw();c.go()},shut(){cur=null;busy=0;cv.findLast(x=>x.y=='st').end=1;cv.push({y:'ai',t:'문서를 열지 않고 멈췄습니다. 필요한 내용을 글로 적어 주시면 이어서 하겠습니다.'});draw()},quit(){cur=null;busy=0;cv.findLast(x=>x.y=='st').end=1;cv.push({y:'ai',t:'그만두었습니다. Gemini에는 아무것도 보내지 않았습니다.'});draw()},later(){cur=null;busy=0;const m=cv.findLast(x=>x.y=='st');m.end=1;rest();draw()},redo(){const t=cv.findLast(x=>x.y=='me').t;cv=cv.filter(x=>x.y!='re');who=lock[0];lock=[];send(t,1)}};
function size(w){W=Math.max(420,Math.min(600,Math.round(w)));st.style.setProperty('--w',W+'px');const g=$('.gp');g&&g.setAttribute('aria-valuenow',W)}
function bind(){$$('#pn [data-f]').forEach(b=>b.onclick=()=>F[b.dataset.f]());$$('#pn [data-t]').forEach(b=>b.onclick=()=>send(b.dataset.t));$$('#pn [data-q]').forEach(b=>b.onclick=()=>{qu.splice(b.dataset.q,1);keep(draw)});$$('#pn [data-a]').forEach(b=>b.onclick=()=>{use=b.dataset.a;if(!busy)who=use=='자동'?ON[0]||'Claude':use;keep(draw)});
$$('#pn [data-k]').forEach(b=>b.onclick=()=>{use=who=b.dataset.k;const t=hold;cv=cv.filter(m=>m.y!='cd');ON.includes(who)?send(t,1):(cv.push({y:'cd',k:who}),hold2='login',draw())});
$$('#pn [data-u]').forEach(b=>b.onclick=()=>{const m=cv.find(x=>x.id==b.dataset.u);m.un=!m.un;paper(m.k,m.un);keep(draw)});
const ti=$('#ti');ti.oninput=()=>$('.snd').disabled=!ti.value.trim();ti.onkeydown=e=>{if(e.key=='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();F.send()}};
const g=$('.gp'),lf=()=>st.classList.contains('lf')?-1:1;g.onpointerdown=e=>{g.setPointerCapture(e.pointerId);const x=e.clientX,w=W,k=st.getBoundingClientRect().width/1440;g.onpointermove=v=>size(w-(v.clientX-x)/k*lf());g.onpointerup=()=>g.onpointermove=null};g.onkeydown=e=>{const d={ArrowLeft:20,ArrowRight:-20}[e.key];if(d){e.preventDefault();size(W+d*lf())}}}
const open=()=>{st.classList.add('op');draw();$('#ti').focus()};$('#tb').onclick=open;$('#ask').onsubmit=e=>{e.preventDefault();const t=$('#ai0').value;$('#ai0').value='';open();send(t)};
// 장면 바로 열기
if(Q.get('still'))document.head.insertAdjacentHTML('beforeend','<style>*{transition:none!important;animation:none!important}</style>');
if(Q.get('on')!=null)ON=Q.get('on').split(',').filter(Boolean);if(Q.get('use'))use_=+Q.get('use');if(Q.get('side')=='left')st.classList.add('lf');size(W);
const p=Q.get('p')||'closed',E=J.edit.q,me=t=>cv.push({y:'me',t});
if(p!='closed'){st.classList.add('op');
if(p=='work'){me(E);busy=1;cv.push({y:'st',k:'edit',n:1});qu=[J.title.q]}
if(p=='done'){me(E);cv.push({y:'st',k:'edit',n:3,end:1},{y:'ai',t:J.edit.a},{y:'ch',k:'edit',id:1});paper('edit')}
if(p=='card'){ON=Q.get('on')?ON:[];me(E);who='Claude';hold=E;cv.push({y:'cd',k:'Claude'})}
if(p=='limit'){me(E);who='ChatGPT';busy=1;cv.push({y:'sw',t:'Claude 사용량을 다 써서 ChatGPT가 이어서 합니다'},{y:'st',k:'edit',n:1})}
if(p=='warn'){cur={y:'stu',t:J.stud.q}}
if(p=='doc'||p=='gemini'){me(E);cv.push({y:'ai',t:J.edit.a});me(J.title.q);cv.push({y:'ai',t:J.title.a});paper('edit');paper('title')}
if(p=='doc'){me(J.stud.q);stud=warned=1;lock=['Claude'];who='ChatGPT';busy=1;const m={y:'st',k:'stud',n:0};cv.push({y:'sw',t:'Claude 사용량을 다 써서 ChatGPT가 이어서 합니다',s:'앞 대화의 글만 넘어갑니다. 학생 문서는 열기 전에 여쭙습니다'},m);cur={y:'doc',m,go(){run2(m)}}}
if(p=='gemini'){me(J.stud.q);stud=warned=1;who='ChatGPT';busy=1;const m={y:'st',k:'stud',n:1};if(NO){ON=['Claude','Gemini'];lock=['Claude'];who='Claude'}else{lock=['Claude','ChatGPT'];cv.push({y:'sw',t:'Claude 사용량을 다 써서 ChatGPT가 이어서 합니다',s:'앞 대화의 글만 넘어갑니다. 학생 문서는 열기 전에 여쭙습니다'})}cv.push(m);cur={y:'gem',m,go(){run2(m)},from:who}}
draw()}}
