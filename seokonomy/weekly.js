/* 석코노미 — 일 07:00 주간 판정지(12/12 석스님 — 토 10:00에서 옮김, 판 키는 그 주 토요일)(S1 3절, 계약 1·11절). 브리프의 lib.js·brief.css를 같이 쓴다.
   읽는 곳: ../core/seokonomy/issues/index.json {issues:[{issue,date,headline,summary,reading,range}]} → ../core/seokonomy/issues/<토>.json
   호 원고 칸(S1 3절, 12/10까지 '선택'): story{one,threads[{title,path[],text,react[]}],eye{right[],wrong[],why},window[]} ·
   depth{axes_table[],industry{},report{},street_map[{sector,up,hold,down}],probe{},f13,balance} · verdict{axes[{axis,move,dist,evidence[]}],contra{text,would_show}} ·
   next{sectors[{name,why,frame,break,leader}],swap,watch[],preds[]} · nums{}. 칸이 없으면 그 칸째 숨긴다. 첫 호 전에는 빈 틀(표지 한 장)만.
   12/8 B 실행기(PLAN 1·3절, 계약 2판 13절): story.delta[3](바뀐 것 3 — 편집장) · depth.indepth{q,claim,chain[{num,why,src}],contra{text,nums},decides[{what,when}],means}
   (이번 주의 면 — Depth 맨 위) · depth.calls{frame,items[],carry[]}(어닝콜 검증대 — 인뎁스 바로 아래, 12/11) · depth.street{conclusions[3],split[],moved[],vs_ours,blind,reads[]}(옛 증권가 종합 — 있으면) · verdict.locked(잠금 자리 — 1호는 숨김).
   숫자 성적표·증권가 집계 표는 서버 표 ../core/seokonomy/week/<토>-tables.json을 화면이 직접 읽는다(코드 칸 — AI가 숫자를 쓰지 않음, 없으면 숨김). */
const ISS = '../core/seokonomy/issues/';
const AXK = {ai: 'AI', semi: '반도체', cyber: '보안'};
const MOVE = {strong: '강해짐', same: '그대로', weak: '약해짐'};
const ODK = {'hike50+': '50bp 이상 인상', hike25: '25bp 인상', hold: '동결', cut25: '25bp 인하', 'cut50+': '50bp 이상 인하', yes: '예', no: '아니오'};
const T = s => s == null ? '' : String(s);
let IDX = null; const CACHE = {}, TBL = {};
const WK = '../core/seokonomy/week/';
const box = (h, body) => body ? `<div class="wk-box">${h ? `<h3>${esc(h)}</h3>` : ''}${body}</div>` : '';
const para = (x, N) => lines(x).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('');

function cover(iss, x) {
  const d = iss && iss.date;
  return `<section class="wk-cover"><p class="mast">SEOK<i>ONOMY</i></p>
    <p class="sub">석코노미 · 일요일 주간 판정지${iss ? ` · 제${esc(iss.issue)}호 · ${esc(kdate(iss.pub || d))}${iss.range ? ' · ' + esc(iss.range) : ''}` : ' · 첫 호는 12월 13일(일) 07:00'}</p></section>`;
}
function three(x, N) {   // Story 맨 위 '3분 요약' — 한 문장(아래 머리) · 숫자 성적표(코드) · 바뀐 것 3(편집장)
  const T0 = x._t || {}, NS = ((T0.numbers || {}).series || []).filter(r => r.last != null), OD = ((T0.numbers || {}).odds || []).filter(o => o.to != null);
  const D = (x.story || {}).delta || [];
  if (!NS.length && !D.length) return '';
  const tbl = NS.length ? `<table class="board num" data-textfit="off"><thead><tr><th>한 주 숫자 성적표</th><th>지금</th><th>한 주</th></tr></thead><tbody>${NS.map(r => `<tr><td><b>${esc(r.label)}</b></td><td>${fmt(r.last, 2)}</td><td class="${r.d5 > 0 ? 'up' : r.d5 < 0 ? 'down' : ''}">${esc(r.d5_text || (r.d5 == null ? '–' : pct(r.d5, 2)))}</td></tr>`).join('')}</tbody></table>` : '';
  const odds = OD.length ? `<p class="note">예측시장 확률 1주 전 → 지금 · ${OD.map(o => `${esc(o.title || o.key)} '${esc(ODK[o.top] || o.top || '')}' ${o.from == null ? '–' : Math.round(o.from * 100) + '%'} → ${Math.round(o.to * 100)}%`).join(' · ')}</p>` : '';
  const dl = D.length ? `<h3>지난주와 달라진 것</h3><ul class="bf-todo">${D.slice(0, 3).map(d => `<li>${fillNums(T(d.text || d), N)}</li>`).join('')}</ul>` : '';
  // 넓은 화면: 바뀐 것(글) 왼쪽 · 숫자표 오른쪽(.wk-3m, 12/9 태블릿). 좁은 화면은 원래 순서(표 → 글)
  const body = `<div class="wk-3m">${tbl || odds ? `<div class="wk-3n">${tbl}${odds}</div>` : ''}${dl ? `<div class="wk-3t">${dl}</div>` : ''}</div>`;
  return `<h2 class="sec">3분 요약 <small>숫자는 코드가 풀에서${T0.asof ? ' · ' + esc(sdate(T0.asof)) + ' 마감' : ''}</small></h2>${box('', body)}`;
}
function story(x, N) {
  const S = x.story || {}, E = S.eye || {};
  return `${S.one ? `<p class="bf-kick" style="margin-top:22px">이번 주를 한 문장으로</p><h1 class="head">${fillNums(S.one, N)}</h1>` : ''}${three(x, N)}
    ${(S.threads || []).length ? `<h2 class="sec">이야기 지도 <small>크게 움직인 이야기 · 매크로 → 산업 → 기업</small></h2><div class="wk-grid">${S.threads.map(t => box(t.title, `${(t.path || []).length ? `<div class="wk-path">${t.path.map(p => `<span>${esc(p)}</span>`).join('')}</div>` : ''}${para(t.text, N)}${(t.react || []).length ? `<p class="note">시장 반응 ${t.react.map(k => fillNums(`{{${tokKey(k)}}}`, N)).join(' · ')}</p>` : ''}`)).join('')}</div>` : ''}
    ${E.right || E.wrong ? `<h2 class="sec">이번 주의 보는 눈 <small>맞은 것 · 틀린 것 · 틀린 이유</small></h2><div class="wk-grid">${box('맞은 것', (E.right || []).map(r => `<p>${fillNums(T(r.text || r), N)}</p>`).join(''))}${box('틀린 것', (E.wrong || []).map(r => `<p>${fillNums(T(r.text || r), N)}</p>`).join('') + (E.why ? `<p class="note">${fillNums(E.why, N)}</p>` : ''))}</div>` : ''}
    ${(S.window || []).length ? `<h2 class="sec">창문 밖 <small>세 축 밖에서 자라는 이야기</small></h2>${S.window.map(w => box(w.title, para(w.text || w, N))).join('')}` : ''}`;
}
function indepth(P, N) {   // Depth 맨 위 — 이번 주의 면(PLAN 1절 12/8 19:01): 질문 → 우리 주장 → 근거 사슬 → 반대 → 판가름 → 뜻
  const I = P.indepth;
  if (!I || !I.claim) return '';
  const ch = (I.chain || []).map(c => `<li>${fillNums(T(c.num || ''), N)}${c.why ? ` — ${fillNums(c.why, N)}` : ''}${c.src ? ` <small class="note">${esc(c.src)}</small>` : ''}</li>`).join('');
  return `<h2 class="sec">인뎁스 <small>여러 리포트를 이어야 보이는 것</small></h2>
    ${I.q ? `<p class="bf-kick">이번 주의 질문</p><p data-g><b>${fillNums(I.q, N)}</b></p>` : ''}<h3 class="head" style="font-size:1.25em">${fillNums(I.claim, N)}</h3>
    ${para(I.body, N)}${ch ? box('근거 사슬', `<ol class="bf-todo">${ch}</ol>`) : ''}
    ${I.contra && I.contra.text ? `<div class="bf-contra"><p data-g>${fillNums(I.contra.text, N)}</p>${I.contra.nums ? `<p class="ws">${fillNums(I.contra.nums, N)}</p>` : ''}</div>` : ''}
    ${(I.decides || []).length ? box('무엇이 판가름하나', `<ul class="bf-todo">${I.decides.map(d => `<li>${fillNums(T(d.what || d), N)}${d.when ? ` <small class="note">${esc(d.when)}</small>` : ''}</li>`).join('')}</ul>`) : ''}
    ${I.means ? box('세 축·미국 시장에 뜻하는 것', para(I.means, N)) : ''}`;
}
/* 어닝콜 검증대(12/11 20:52 석스님 "어닝콜에서 이런 말이 있는데 진짜인지 거짓인지는 이 기업의 실적으로 확인할 수 있다 … 실적 시즌에는 매주") —
   depth.calls{frame, items[{t,ko,said,why,check,status,evidence,when,url}], carry[{t,ko,said,status,evidence}]}. 재료 radar/crosscheck.json(코드). 칸이 없으면 숨김 */
const CST = {confirmed: ['확인됨', 'up'], refuted: ['반박됨', 'down'], open: ['아직', ''], mixed: ['엇갈림', ''], '확인됨': ['확인됨', 'up'], '반박됨': ['반박됨', 'down'], '아직': ['아직', ''], '엇갈림': ['엇갈림', '']};
const cst = v => { const k = CST[v] || [v || '', '']; return k[0] ? `<span class="wk-st ${k[1]}">${esc(k[0])}</span>` : ''; };
function calls(P, N) {
  const K = P.calls || {}; if (!(K.items || []).length && !(K.carry || []).length) return '';
  const card = it => box(`${it.ko || it.t || ''}${it.t && it.ko ? ' ' + it.t : ''}`, `${cst(it.status)}${it.said ? `<p><b>한 말</b> ${fillNums(T(it.said), N)}</p>` : ''}${it.why ? `<p><b>왜 중요한가</b> ${fillNums(T(it.why), N)}</p>` : ''}${it.check ? `<p><b>무엇으로 확인하나</b> ${fillNums(T(it.check), N)}</p>` : ''}${it.evidence ? `<p><b>지금까지 증거</b> ${fillNums(T(it.evidence), N)}</p>` : ''}${it.when ? `<p class="note">판가름: ${esc(it.when)}</p>` : ''}${it.t ? `<p class="note"><a href="/radar/#${encodeURIComponent(it.t)}/call">실적 레이더에서 이 콜 보기 ›</a></p>` : ''}`);
  return `<h2 class="sec">어닝콜 검증대 <small>회사가 콜에서 한 말 → 누구의 실적으로 진짜인지 확인하나</small></h2>${K.frame ? para(K.frame, N) : ''}`
    + `${(K.items || []).length ? `<div class="wk-grid">${K.items.map(card).join('')}</div>` : ''}`
    + `${(K.carry || []).length ? box('지난 주장 채점', `<ul class="bf-todo">${K.carry.map(c => `<li>${cst(c.status)} <b>${esc(c.ko || c.t || '')}</b> ${fillNums(T(c.said), N)}${c.evidence ? ` — ${fillNums(T(c.evidence), N)}` : ''}</li>`).join('')}</ul>`) : ''}`;
}
function street(P, x, N) {   // 옛 증권가 한 주 종합(있으면) + 코드 집계 표(인뎁스 아래 작은 표)
  // 12/13 GPT 검토 결정 17: depth.street는 편집 재료 — 12/19 판부터 공개는 인뎁스 아래 집계표만(옛 판은 그대로 보임)
  const S = (x.date || '') < '2026-12-19' ? (P.street || {}) : {}, RT = (x._t || {}).report_tally || {};
  const txt = (S.conclusions || []).length || (S.split || []).length ? `${(S.conclusions || []).length ? box('증권가가 모인 결론', `<ol class="bf-todo">${S.conclusions.map(c => `<li>${fillNums(T(c.text || c), N)}</li>`).join('')}</ol>`) : ''}${(S.split || []).length ? box('갈린 곳', S.split.map(c => `<p>${fillNums(T(c.text || c), N)}</p>`).join('')) : ''}${(S.moved || []).length ? box('시각이 움직인 곳', S.moved.map(c => `<p>${fillNums(T(c.text || c), N)}</p>`).join('')) : ''}${S.vs_ours ? box('우리 세 축 논리와', para(S.vs_ours, N)) : ''}${S.blind ? box('증권가가 안 보는 것', para(S.blind, N)) : ''}${(S.reads || []).length ? box('원문으로 읽을 만한 것', S.reads.map(r => `<p><b>${esc(r.broker || '')}</b> ${esc(r.title || '')}${r.why ? ` — ${fillNums(r.why, N)}` : ''}</p>`).join('')) : ''}` : '';
  const sec = (RT.sectors || []).slice(0, 10);
  const tbl = RT.n ? `<table class="board num" data-textfit="off"><thead><tr><th>산업</th><th>편</th><th>상향</th><th>유지</th><th>하향</th></tr></thead><tbody>${sec.map(r => `<tr><td><b>${esc(r.sector)}</b></td><td>${fmt(r.n)}</td><td class="up">${fmt(r.up)}</td><td>${fmt(r.keep)}</td><td class="down">${fmt(r.down)}</td></tr>`).join('')}</tbody></table><p class="note">이번 주 리포트 ${fmt(RT.n)}편 · 증권사 ${fmt(RT.brokers)}곳 · 목표가 올린 곳 ${fmt(RT.target_up)} − 내린 곳 ${fmt(RT.target_down)}${RT.vs_prev ? ` · 지난주 ${fmt(RT.vs_prev.n_prev)}편` : ''}</p>` : '';
  return txt || tbl ? `<h2 class="sec">증권가 한 주 <small>편수·방향은 코드 집계</small></h2>${txt}${tbl}` : '';
}
function depth(x, N) {
  const P = x.depth || {};
  const rep = P.report || {}, sm = P.street_map || [];
  return `${indepth(P, N)}${calls(P, N)}${street(P, x, N)}${(P.axes_table || []).length ? `<h2 class="sec">세 축 숫자표 <small>코드가 끼운 숫자</small></h2><table class="board num" data-textfit="off"><tbody>${P.axes_table.map(r => `<tr><td><b>${esc(AXK[r.axis] || r.axis || '')}</b> ${esc(r.label || '')}</td><td>${fillNums(T(r.tok || r.value), N)}</td><td class="opt">${fillNums(T(r.note || ''), N)}</td></tr>`).join('')}</tbody></table>` : ''}
    ${P.industry && P.industry.name ? `<h2 class="sec">이번 주의 산업 구조 <small>${esc(P.industry.name)}</small></h2>${para(P.industry.text, N)}` : ''}
    ${rep.title ? `<h2 class="sec">리포트 인뎁스 <small>${esc(rep.broker || '')}</small></h2>${box(rep.title, para(rep.text || rep.thesis, N))}` : ''}
    ${sm.length ? `<h2 class="sec">한 주 증권가 시각 지도 <small>상향 · 유지 · 하향 편수</small></h2><table class="board num" data-textfit="off"><thead><tr><th>섹터</th><th>상향</th><th>유지</th><th>하향</th></tr></thead><tbody>${sm.map(r => `<tr><td><b>${esc(r.sector)}</b></td><td class="up">${fmt(r.up)}</td><td>${fmt(r.hold)}</td><td class="down">${fmt(r.down)}</td></tr>`).join('')}</tbody></table>` : ''}
    ${P.probe && P.probe.text ? `<h2 class="sec">탐사 보고 <small>${esc(P.probe.title || '')}</small></h2>${para(P.probe.text, N)}` : ''}
    ${P.f13 ? `<h2 class="sec">분기 특집 — 13F <small>${esc(P.f13.quarter || '')} · 큰돈이 세 축과 후보 섹터에서 사고판 것</small></h2>${(P.f13.flows || []).length ? `<table class="board num" data-textfit="off"><thead><tr><th>축·섹터</th><th>산 쪽</th><th>판 쪽</th></tr></thead><tbody>${P.f13.flows.map(f => `<tr><td><b>${esc(AXK[f.axis] || f.axis)}</b></td><td>${esc([].concat(f.buy || []).join(' · '))}</td><td>${esc([].concat(f.sell || []).join(' · '))}</td></tr>`).join('')}</tbody></table>` : ''}${para(P.f13.text, N)}` : ''}`;
}
function verdict(x, N) {
  const V = x.verdict || {}, C = V.contra;
  return `${(V.axes || []).length ? `<h2 class="sec">내 논리 판정 <small>축마다 강해짐·그대로·약해짐 · 깨짐 조건까지 거리</small></h2><div class="wk-grid${V.axes.length === 3 ? ' three' : ''}">${V.axes.map(a => box(AXK[a.axis] || a.axis, `<p class="wk-move ${esc(a.move)}">${esc(MOVE[a.move] || a.move || '')}</p>${a.dist ? `<p>${fillNums(a.dist, N)}</p>` : ''}${(a.evidence || []).map(e => `<p class="note">${fillNums(T(e.text || e), N)}</p>`).join('')}`)).join('')}</div>` : ''}
    ${C && C.text ? `<h2 class="sec">반대편 최강 주장</h2><div class="bf-contra"><p data-g>${fillNums(C.text, N)}</p>${C.would_show ? `<p class="ws"><b>맞으려면 보여야 할 것</b>${fillNums(C.would_show, N)}</p>` : ''}</div>` : ''}`;
}
function next(x, N) {
  const X = x.next || {};
  return `${(X.sectors || []).length ? `<h2 class="sec">다음 주 후보 섹터 <small>왜 관심받나 · 뼈대 · 깨지는 조건 · 대장주</small></h2><div class="wk-grid">${X.sectors.map(s => box(s.name, `${s.why ? `<p><b>왜</b> ${fillNums(s.why, N)}</p>` : ''}${s.frame ? `<p><b>뼈대</b> ${fillNums(s.frame, N)}</p>` : ''}${s['break'] ? `<p><b>깨지는 조건</b> ${fillNums(s['break'], N)}</p>` : ''}${s.leader ? `<p class="note">대장주 ${esc(s.leader)}</p>` : ''}`)).join('')}</div>` : ''}
    ${X.swap ? `<h2 class="sec">물갈이</h2>${para(X.swap, N)}` : ''}
    ${(X.watch || []).length ? `<h2 class="sec">다음 주 볼 숫자</h2><ul class="bf-todo">${X.watch.map(w => `<li>${fillNums(T(w.text || w), N)}</li>`).join('')}</ul>` : ''}
    ${(X.preds || []).length ? `<h2 class="sec">예측 <small>코드가 채점</small></h2><ul class="bf-todo">${X.preds.map(p => `<li>${esc(p.claim || p)}</li>`).join('')}</ul>` : ''}`;
}
const VIEWS = {story, depth, verdict, next};
/* 12/13 재기획(final.md 결정 7): 호의 v 값으로 옛 틀(v1: Story·Depth·Verdict·Next — 1호)과 새 틀(v2: 한 주·깊이·검증대·포트 점검·다음 대장·공부 — 2호부터, v2.js)을 가려 그린다.
   탭 막대와 칸은 호를 읽은 뒤 그 틀로 다시 짠다. 옛 주소 꼬리는 넘김: v2에서 #story→#week · #verdict→#port, v1에서 #week→#story · #port→#verdict(#calls는 Depth, #study는 Next). */
const TABS1 = [['story', 'Story'], ['depth', 'Depth'], ['verdict', 'Verdict'], ['next', 'Next']];
const TO2 = {story: 'week', verdict: 'port'}, TO1 = {week: 'story', port: 'verdict', calls: 'depth', study: 'next'};
let MODE = 'v1';
let SIG3 = '';
function setMode(m, x) {
  document.body.classList.toggle('v2', m === 'v2');
  document.body.classList.toggle('v3', m === 'v3');
  const tabs3 = m === 'v3' ? (x.tabs || []).map(t => [t.id, t.name]) : null, sig = m === 'v3' ? 'v3:' + tabs3.map(t => t[0]).join(',') : m;
  if (MODE === sig) return;
  MODE = sig;
  const tabs = m === 'v3' ? tabs3 : m === 'v2' && window.SKV2 ? SKV2.TABS : TABS1;
  $('nav.tabs').innerHTML = tabs.map(([k, n]) => `<button class="tab" role="tab" data-v="${k}" aria-selected="false">${esc(n)}</button>`).join('');
  const hid = m === 'v2' && window.SKV2 ? (SKV2.HIDDEN || []) : [];   // v2.1: 공부(#study)는 탭 없이 다음 대장에서 여는 상세 읽기
  $('main').innerHTML = tabs.concat(hid).map(([k]) => `<section class="view" id="v-${k}" role="tabpanel"></section>`).join('');
  bindTabs();
}
function viewOf(v0, m, x) {
  if (m === 'v3') { const ids = (x.tabs || []).map(t => t.id); v0 = {story: 'week', verdict: 'port', study: 'next'}[v0] || v0; return ids.includes(v0) ? v0 : ids[0]; }
  if (m === 'v2') { v0 = TO2[v0] || v0; return window.SKV2 && SKV2.TABS.concat(SKV2.HIDDEN || []).some(t => t[0] === v0) ? v0 : 'week'; }
  v0 = TO1[v0] || v0; return VIEWS[v0] ? v0 : 'story';
}
let SEQ = 0;
async function show(v0, date) {
  const my = ++SEQ;
  if (!IDX) IDX = await get(ISS + 'index.json').catch(() => ({issues: []}));
  const list = (IDX.issues || []).slice().sort((a, b) => a.date < b.date ? 1 : -1);
  const iss = date ? list.find(i => i.date === date) : list[0];
  $('#arch').innerHTML = list.length ? list.map(i => `<option value="${esc(i.date)}" ${iss && i.date === iss.date ? 'selected' : ''}>제${esc(i.issue)}호 · ${sdate(i.date)}</option>`).join('') : '<option>첫 호 12/12</option>';
  let x = null;
  if (iss) {
    $('#isno').textContent = ` 제${iss.issue}호`;
    x = CACHE[iss.date];
    if (!x) x = CACHE[iss.date] = await get(ISS + iss.date + '.json').catch(() => null);
    if (x && !(iss.date in TBL)) TBL[iss.date] = await get(WK + iss.date + '-tables.json').catch(() => null);
    if (x) x._t = TBL[iss.date] || null;
    if (x && x.gloss && typeof addGloss === 'function') addGloss(x.gloss);   // 12/13 결정 9 — 그 호 용어 풀이(밑줄 클릭)를 공용 목록에 더함
  }
  if (my !== SEQ) return;   // 그사이 다른 탭·호를 눌렀으면 이 그리기는 버림
  const m = x && Number(x.v) >= 3 && window.SKV3 ? 'v3' : x && Number(x.v) >= 2 ? 'v2' : 'v1';
  setMode(m, x);
  const view = viewOf(v0, m, x);
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === (view === 'study' ? 'next' : view)));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  const el = $('#v-' + view);
  if (!iss) { el.innerHTML = cover(null); return; }  // 첫 호 전: 빈 틀(표지)만
  if (!x) { el.innerHTML = cover(iss) + `<div class="empty">이 호를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>`; return; }
  // v2는 표지를 '한 주'에만(다른 탭은 바로 본문 — 탭마다 한~두 화면, 결정 7)
  // v3(12/13 13:41 석스님 "처음에 바로 제목") — 표지 줄 없이 그 탭 글만. v2는 표지를 '한 주'에만
  el.innerHTML = m === 'v3' ? SKV3.render(view, x, x._t) : m === 'v2' ? (view === 'week' ? cover(iss) : '') + SKV2.render(view, x, x._t) : cover(iss) + VIEWS[view](x, x.nums || {});
  gloss(el);
  if (m === 'v3') { document.body.classList.toggle('wide', SKV3.MQ.matches); SKV3.fitWide(el); SKV3.fitTitle(el); setTimeout(() => { SKV3.fitTitle(el); SKV3.fitWide(el); }, 500); setTimeout(() => { SKV3.fitTitle(el); SKV3.fitWide(el); }, 1500); }
}
function curDate() { const a = location.hash.replace(/^#/, '').split('/')[1]; return /^\d{4}-\d{2}-\d{2}$/.test(a || '') ? a : ''; }
function route() {
  pop.classList.remove('on');
  const v0 = location.hash.replace(/^#/, '').split('/')[0];
  show(v0, curDate() || undefined);
}
function bindTabs() {
  document.querySelectorAll('.tab').forEach(b => b.onclick = () => { const d = curDate(); location.hash = b.dataset.v + (d ? '/' + d : ''); scrollTo(0, 0); });
}
bindTabs();
$('#arch').onchange = ev => { const v = location.hash.replace(/^#/, '').split('/')[0] || ''; location.hash = (v || (MODE !== 'v1' ? 'week' : 'story')) + '/' + ev.target.value; };
addEventListener('hashchange', route);
if (window.SKV3 && SKV3.MQ.addEventListener) SKV3.MQ.addEventListener('change', () => { if (MODE.startsWith('v3')) route(); });   // 가로 한 판 ↔ 세로 한 단 바뀌면 다시 그림
route();
