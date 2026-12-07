/* 석코노미 — 토 10:00 주간 판정지(S1 3절, 계약 1·11절). 브리프의 lib.js·brief.css를 같이 쓴다.
   읽는 곳: ../core/seokonomy/issues/index.json {issues:[{issue,date,headline,summary,reading,range}]} → ../core/seokonomy/issues/<토>.json
   호 원고 칸(S1 3절, 12/10까지 '선택'): story{one,threads[{title,path[],text,react[]}],eye{right[],wrong[],why},window[]} ·
   depth{axes_table[],industry{},report{},street_map[{sector,up,hold,down}],probe{},f13,balance} · verdict{axes[{axis,move,dist,evidence[]}],contra{text,would_show}} ·
   next{sectors[{name,why,frame,break,leader}],swap,watch[],preds[]} · nums{}. 칸이 없으면 그 칸째 숨긴다. 첫 호 전에는 빈 틀(표지 한 장)만. */
const ISS = '../core/seokonomy/issues/';
const AXK = {ai: 'AI', semi: '반도체', cyber: '보안'};
const MOVE = {strong: '강해짐', same: '그대로', weak: '약해짐'};
const T = s => s == null ? '' : String(s);
let IDX = null; const CACHE = {};
const box = (h, body) => body ? `<div class="wk-box">${h ? `<h3>${esc(h)}</h3>` : ''}${body}</div>` : '';
const para = (x, N) => lines(x).map(l => `<p data-g>${fillNums(l, N)}</p>`).join('');

function cover(iss, x) {
  const d = iss && iss.date;
  return `<section class="wk-cover"><p class="mast">SEOK<i>ONOMY</i></p>
    <p class="sub">석코노미 · 토요일 주간 판정지${iss ? ` · 제${esc(iss.issue)}호 · ${esc(kdate(d))}${iss.range ? ' · ' + esc(iss.range) : ''}` : ' · 첫 호는 12월 12일(토) 10:00'}</p></section>`;
}
function story(x, N) {
  const S = x.story || {}, E = S.eye || {};
  return `${S.one ? `<p class="bf-kick" style="margin-top:22px">이번 주를 한 문장으로</p><h1 class="head">${fillNums(S.one, N)}</h1>` : ''}
    ${(S.threads || []).length ? `<h2 class="sec">이야기 지도 <small>크게 움직인 실 · 매크로 → 산업 → 기업</small></h2><div class="wk-grid">${S.threads.map(t => box(t.title, `${(t.path || []).length ? `<div class="wk-path">${t.path.map(p => `<span>${esc(p)}</span>`).join('')}</div>` : ''}${para(t.text, N)}${(t.react || []).length ? `<p class="note">시장 반응 ${t.react.map(k => fillNums(`{{${tokKey(k)}}}`, N)).join(' · ')}</p>` : ''}`)).join('')}</div>` : ''}
    ${E.right || E.wrong ? `<h2 class="sec">이번 주의 보는 눈 <small>맞은 것 · 틀린 것 · 틀린 이유</small></h2><div class="wk-grid">${box('맞은 것', (E.right || []).map(r => `<p>${fillNums(T(r.text || r), N)}</p>`).join(''))}${box('틀린 것', (E.wrong || []).map(r => `<p>${fillNums(T(r.text || r), N)}</p>`).join('') + (E.why ? `<p class="note">${fillNums(E.why, N)}</p>` : ''))}</div>` : ''}
    ${(S.window || []).length ? `<h2 class="sec">창문 밖 <small>세 축 밖에서 자라는 이야기</small></h2>${S.window.map(w => box(w.title, para(w.text || w, N))).join('')}` : ''}`;
}
function depth(x, N) {
  const P = x.depth || {};
  const rep = P.report || {}, sm = P.street_map || [];
  return `${(P.axes_table || []).length ? `<h2 class="sec">세 축 숫자표 <small>코드가 끼운 숫자</small></h2><table class="board num"><tbody>${P.axes_table.map(r => `<tr><td><b>${esc(AXK[r.axis] || r.axis || '')}</b> ${esc(r.label || '')}</td><td>${fillNums(T(r.tok || r.value), N)}</td><td class="opt">${fillNums(T(r.note || ''), N)}</td></tr>`).join('')}</tbody></table>` : ''}
    ${P.industry && P.industry.name ? `<h2 class="sec">집중 산업 <small>${esc(P.industry.name)}</small></h2>${para(P.industry.text, N)}` : ''}
    ${rep.title ? `<h2 class="sec">리포트 인뎁스 <small>${esc(rep.broker || '')}</small></h2>${box(rep.title, para(rep.text || rep.thesis, N))}` : ''}
    ${sm.length ? `<h2 class="sec">한 주 증권가 시각 지도 <small>상향 · 유지 · 하향 편수</small></h2><table class="board num"><thead><tr><th>섹터</th><th>상향</th><th>유지</th><th>하향</th></tr></thead><tbody>${sm.map(r => `<tr><td><b>${esc(r.sector)}</b></td><td class="up">${fmt(r.up)}</td><td>${fmt(r.hold)}</td><td class="down">${fmt(r.down)}</td></tr>`).join('')}</tbody></table>` : ''}
    ${P.probe && P.probe.text ? `<h2 class="sec">탐사 보고 <small>${esc(P.probe.title || '')}</small></h2>${para(P.probe.text, N)}` : ''}
    ${P.f13 ? `<h2 class="sec">분기 특집 — 13F <small>${esc(P.f13.quarter || '')} · 큰돈이 세 축과 후보 섹터에서 사고판 것</small></h2>${(P.f13.flows || []).length ? `<table class="board num"><thead><tr><th>축·섹터</th><th>산 쪽</th><th>판 쪽</th></tr></thead><tbody>${P.f13.flows.map(f => `<tr><td><b>${esc(AXK[f.axis] || f.axis)}</b></td><td>${esc([].concat(f.buy || []).join(' · '))}</td><td>${esc([].concat(f.sell || []).join(' · '))}</td></tr>`).join('')}</tbody></table>` : ''}${para(P.f13.text, N)}` : ''}`;
}
function verdict(x, N) {
  const V = x.verdict || {}, C = V.contra;
  return `${(V.axes || []).length ? `<h2 class="sec">내 논리 판정 <small>축마다 강해짐·그대로·약해짐 · 깨짐 조건까지 거리</small></h2><div class="wk-grid">${V.axes.map(a => box(AXK[a.axis] || a.axis, `<p class="wk-move ${esc(a.move)}">${esc(MOVE[a.move] || a.move || '')}</p>${a.dist ? `<p>${fillNums(a.dist, N)}</p>` : ''}${(a.evidence || []).map(e => `<p class="note">${fillNums(T(e.text || e), N)}</p>`).join('')}`)).join('')}</div>` : ''}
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
async function show(view, date) {
  const el = $('#v-' + view);
  if (!IDX) IDX = await get(ISS + 'index.json').catch(() => ({issues: []}));
  const list = (IDX.issues || []).slice().sort((a, b) => a.date < b.date ? 1 : -1);
  const iss = date ? list.find(i => i.date === date) : list[0];
  $('#arch').innerHTML = list.length ? list.map(i => `<option value="${esc(i.date)}" ${iss && i.date === iss.date ? 'selected' : ''}>제${esc(i.issue)}호 · ${sdate(i.date)}</option>`).join('') : '<option>첫 호 12/12</option>';
  if (!iss) { el.innerHTML = cover(null); return; }  // 첫 호 전: 빈 틀(표지)만
  $('#isno').textContent = ` 제${iss.issue}호`;
  let x = CACHE[iss.date];
  if (!x) x = CACHE[iss.date] = await get(ISS + iss.date + '.json').catch(() => null);
  if (!x) { el.innerHTML = cover(iss) + `<div class="empty">이 호를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>`; return; }
  el.innerHTML = cover(iss) + VIEWS[view](x, x.nums || {});
  gloss(el);
}
function route() {
  pop.classList.remove('on');
  const [v0, a] = location.hash.replace(/^#/, '').split('/'), view = VIEWS[v0] ? v0 : 'story';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === view));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + view));
  show(view, /^\d{4}-\d{2}-\d{2}$/.test(a || '') ? a : undefined);
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
$('#arch').onchange = ev => { const v = location.hash.replace(/^#/, '').split('/')[0] || 'story'; location.hash = (VIEWS[v] ? v : 'story') + '/' + ev.target.value; };
addEventListener('hashchange', route);
route();
