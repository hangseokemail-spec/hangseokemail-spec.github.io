// 눌러 보는 시안. 공문은 모두 지어낸 것이고 업무포털에 연결하지 않습니다.
// ?s=first|find|list|get|done|none|cut 으로 장면을 바로 엽니다. ?cut=1 이면 받다가 한 번 끊깁니다.
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)],q=new URLSearchParams(location.search),st=$('#stage');
const fit=()=>{const k=Math.min(innerWidth/1440,innerHeight/820);st.style.transform=`scale(${k}) translate(-50%,-50%)`};fit();addEventListener('resize',fit);
if(q.get('still'))document.head.insertAdjacentHTML('beforeend','<style>*{transition:none!important;animation:none!important}</style>');
$('#coil').innerHTML=Array.from({length:13},(_,i)=>`<i style="top:${22+i*54}px"></i>`).join('');
const D=[['안전교육 실시 결과 제출 안내','가상교육청 과학교육과','12월 7일',['결과 보고서 양식.hwpx','작성 예시.pdf']],
['겨울방학 과학실 안전점검 계획','가상교육청 과학교육과','12월 7일',['안전점검표.hwpx']],
['2027학년도 방과후 프로그램 수요 조사','새벽교육지원청','12월 4일',['조사 양식.xlsx','작성 요령.hwpx']],
['실험실 안전교육 이수 현황 확인','가상교육청 과학교육과','12월 3일',['이수 현황 양식.xlsx']],
['교구 구입 정산서 제출 안내','새벽교육지원청','12월 2일',['정산서 양식.hwpx']],
['학교 생태 탐구 동아리 공모','가상환경교육센터','12월 1일',['공모 안내.pdf','신청서.hwpx']],
['교직원 안전교육 온라인 연수 안내','가상교육연수원','11월 26일',['연수 신청 방법.pdf']],
['학생 안전교육 자료 배포','새벽교육지원청','11월 18일',['교육 자료.pdf','활용 안내.hwpx','사용 동의서.hwpx']]
].map((x,i)=>({i,t:x[0],w:x[1],d:x[2],f:['공문 본문.pdf',...x[3]],n:0,s:''}));
// s: '' 안 받음, wait 차례 기다림, get 받는 중, ok 받음, cut 끊김, stop 그만둠
let word='',mode='first',cur=null,timer=0,brk=q.get('cut'),ft=0;
const esc=s=>s.replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])),nx=s=>s.replace(/\s/g,'');
const hit=d=>nx(d.t).includes(nx(word)),mk=t=>{const w=nx(word);if(!w)return t;const m=[...t].map((c,i)=>/\s/.test(c)?-1:i).filter(i=>i>=0),p=m.map(i=>t[i]).join('').indexOf(w);return p<0?t:t.slice(0,m[p])+'<mark>'+t.slice(m[p],m[p+w.length-1]+1)+'</mark>'+t.slice(m[p+w.length-1]+1)};
const say=t=>$('#sy').textContent=t,BT={'':'받기',wait:'차례 기다림',get:'받는 중',ok:'✓ 받음',cut:'이어 받기',stop:'이어 받기'},CL={wait:'wt',get:'wt',ok:'ok',cut:'no',stop:''};
function draw(){const none=mode=='none',fd=mode=='find',L=mode=='list'?D.filter(hit):D;
$('#lf').classList.toggle('nof',none);$('#nf').classList.toggle('hide',!none);$('#qb').textContent=fd?'그만두기':'찾기';$('#qb').disabled=!fd&&nx($('#qi').value).length<2;$('#qi').disabled=fd;
if(none){const c=[...new Set(word.split(/\s+/))].filter(x=>x.length>1&&x!=word);$('#nf').innerHTML=`<b>'${esc(word)}' 찾은 공문이 없습니다</b><p>${c.length?'낱말 하나로 다시 찾아 보세요':'한 글자만 달라도 찾지 못합니다. 더 짧게 적어 보세요'}</p><div>${c.slice(0,3).map(x=>`<button data-w="${esc(x)}">${esc(x)}</button>`).join('')}<button class="pt">업무포털에서 직접 찾기</button></div>`;$$('#nf [data-w]').forEach(b=>b.onclick=()=>{$('#qi').value=b.dataset.w;find()});$('#nf .pt').onclick=()=>say('업무포털을 브라우저에 열었습니다')}
$('#cp').innerHTML=mode=='list'?`'${esc(word)}' 찾은 공문 ${L.length}건<small>최근 것부터</small>`:fd?'업무포털에서 찾는 중':'최근에 온 공문<small>최근 것부터</small>';
const sc=$('#ls').scrollTop;$('#ls').innerHTML=fd?'<div class="gh"><i></i><i></i></div>'.repeat(4):L.map(d=>`<div class="${cur==d?'cur':''}"><span><b>${mode=='list'?mk(d.t):d.t}</b><small>${d.w}, ${d.d}, 붙임 ${d.f.length-1}개</small></span><button class="${CL[d.s]||''}" data-i="${d.i}" ${d.s=='wait'?'title="누르면 뺍니다"':''}>${BT[d.s]}</button></div>`).join('');$('#ls').scrollTop=sc;
$$('#ls button').forEach(b=>b.onclick=()=>{const d=D[b.dataset.i];if(d.s=='wait'){d.s='';return draw()}if(d.s=='ok'||d.s=='get'){cur=d;d.s=='ok'&&say('이미 받은 공문입니다');return draw()}get(d)});right()}
function right(){const d=cur;$('#rt').classList.toggle('at',!!d);$('#dn').classList.toggle('hide',!d);$('#rh').textContent=!d?'받은 공문':{get:'받는 중',ok:'다 받았습니다',cut:'받다가 끊겼습니다',stop:'그만 받았습니다'}[d.s]||'받은 공문';
if(!d){$('#bx').innerHTML='<b class="em">받은 공문이 여기에 담깁니다</b><span class="em">이미 받아 둔 파일은 여기에 놓으셔도 됩니다</span><button class="g2" type="button">파일 고르기</button>';return}
const N=d.f.length,S=i=>i<d.n?['y','✓ 받음','f']:d.s=='get'&&i==d.n?['n','받는 중','n']:d.s=='cut'&&i==d.n?['x','끊김','x']:['w','아직','w'];
$('#bx').innerHTML=`<div class="sheet"><div class="f">${d.w}, ${d.d}</div><h3>${d.t}</h3><div class="fls">${d.f.map((f,i)=>`<div class="fl ${S(i)[0]}"><i>${i?'붙임 '+i:'본문'}</i><u>${f}</u><em>${S(i)[1]}</em></div>`).join('')}</div></div>`;
const B=(t,f,c='')=>`<button class="${c}" data-f="${f}">${t}</button>`,left=N-d.n;
$('#dn').innerHTML=`<div class="ce">${d.f.map((_,i)=>`<i class="${S(i)[2]}"></i>`).join('')}</div>`+{
get:`<b>파일 ${N}개 가운데 ${d.n}개 받음</b><p>다른 공문도 누르시면 차례로 받습니다</p><div class="bt">${B('그만두기','stop')}</div>`,
ok:`<b>파일 ${N}개를 모두 받았습니다</b><p>문서 › seoks › 받은 공문 › ${d.t.length>16?d.t.slice(0,15)+'…':d.t}</p><div class="bt">${B('받은 폴더 열기','open','g')}${B('할 일로 넣기','todo')}</div>`,
cut:`<b>${d.n?`파일 ${N}개 가운데 ${d.n}개까지 받았습니다`:'받은 파일이 없습니다'}</b><p>업무포털 로그인이 풀렸는지 먼저 봐 주세요</p><div class="bt">${B(`나머지 ${left}개 이어 받기`,'more','g')}${d.n?B('받은 폴더 열기','open'):''}</div>`,
stop:`<b>${d.n?`파일 ${N}개 가운데 ${d.n}개까지 받았습니다`:'받은 파일이 없습니다'}</b><p>나머지는 언제든 이어 받으실 수 있습니다</p><div class="bt">${B(`나머지 ${left}개 이어 받기`,'more','g')}${d.n?B('받은 폴더 열기','open'):''}</div>`}[d.s];
$$('#dn button').forEach(b=>b.onclick=()=>({stop(){clearTimeout(timer);d.s='stop';say('그만두었습니다');next()||draw()},open(){say('받은 폴더를 열었습니다')},todo(){location.href='../처음-켜기/index.html?s=one'},more(){get(d)}})[b.dataset.f]())}
function get(d){if(D.some(x=>x.s=='get')){d.s='wait';say('지금 것 다음에 받습니다');return draw()}cur=d;d.s='get';say('업무포털에서 받고 있습니다');draw();step(d)}
function step(d){if(q.get('hold'))return;timer=setTimeout(()=>{if(brk&&d.n==d.f.length-1){brk='';d.s='cut';D.forEach(x=>x.s=='wait'&&(x.s=''));say('한 파일을 받다가 끊겼습니다');return draw()}if(++d.n<d.f.length){draw();return step(d)}d.s='ok';say('받은 폴더에 담았습니다');next()||draw()},900)}
function next(){const w=D.find(x=>x.s=='wait');if(!w)return 0;w.s='';get(w);return 1}
function find(){word=$('#qi').value.trim().replace(/\s+/g,' ');if(nx(word).length<2)return;mode='find';if(!D.some(x=>x.s=='get'))cur=null;say('업무포털에서 찾고 있습니다');draw();ft=setTimeout(()=>{const n=D.filter(hit).length;mode=n?'list':'none';say(n?'받을 공문을 골라 주세요':'제목에서 찾지 못했습니다');draw()},900)}
$('#fm').onsubmit=e=>{e.preventDefault();if(mode=='find'){clearTimeout(ft);mode='first';say('찾기를 그만두었습니다');return draw()}find()};
$('#qi').oninput=()=>{if(!$('#qi').value&&mode!='first'){mode='first';word='';say('어떤 공문을 찾아 드릴까요?')}draw()};
// 장면 바로 열기
const s=q.get('s')||'first',W='안전교육';say('어떤 공문을 찾아 드릴까요?');
if(s!='first'){$('#qi').value=word=W;mode='list';say('받을 공문을 골라 주세요')}
if(s=='find'){mode='find';say('업무포털에서 찾고 있습니다')}
if(s=='none'){$('#qi').value=word='안전교육 이수 보고';mode='none';say('제목에서 찾지 못했습니다')}
if(['get','done','cut'].includes(s)){cur=D[0];cur.n=s=='done'?3:2;cur.s={get:'get',done:'ok',cut:'cut'}[s];say({get:'업무포털에서 받고 있습니다',done:'받은 폴더에 담았습니다',cut:'한 파일을 받다가 끊겼습니다'}[s])}
draw();if(s=='first')$('#qi').focus();
