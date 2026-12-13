/* 석코노미 v2 — 새 틀 견본(2026-12-13 재기획 회의, core/council/2026-12-13-seokonomy-replan/final.md 4-1 JSON 틀).
   탭 여섯(순서 고정): 한 주 #week · 깊이 #depth · 검증대 #calls · 포트 점검 #port · 다음 대장 #next · 공부 #study.
   읽는 곳: 견본 ./sample-2026-12-12.json(?f=파일 이름으로 바꿀 수 있음) + 숫자 성적표 ../core/seokonomy/week/<date>-tables.json(코드 칸).
   숫자는 글 속 {{nN}} 토큰 → nums(코드가 풀에서). 칸이 없으면 그 칸째 숨긴다. lib.js(esc·fillNums·sdate…)를 같이 쓴다. */
const SRC = new URLSearchParams(location.search).get('f') || 'sample-2026-12-12.json';
const WKT = '../core/seokonomy/week/';
const TABS = ['week', 'depth', 'calls', 'port', 'next', 'study'];
const T = s => s == null ? '' : String(s);
const F = (s, N) => fillNums(T(s), N);
const P = (x, N) => lines(x).map(l => `<p>${F(l, N)}</p>`).join('');
const sec = (h, small) => `<h2 class="sec">${esc(h)}${small ? ` <small>${esc(small)}</small>` : ''}</h2>`;
const ST = {ok: ['확인됨', 'up'], no: ['반박됨', 'down'], mixed: ['엇갈림', ''], wait: ['아직', ''],
  confirmed: ['확인됨', 'up'], refuted: ['반박됨', 'down'], open: ['아직', '']};
const VD = {up: ['강해짐', 'up'], same: ['그대로', ''], down: ['약해짐', 'down'], hold: ['보류', '']};
const AX = {ai: 'AI', semi: '반도체', cyber: '사이버보안', macro: '공통(금리)'};
const KIND = {call: '어닝콜', report: '리포트', filing: '공시', data: '숫자'};
const tag = (t, c) => t ? `<span class="sk-tag ${c || ''}">${esc(t)}</span>` : '';
const st = v => { const k = ST[v] || [v || '', '']; return tag(k[0], k[1]); };
const vd = v => { const k = VD[v] || [v || '', '']; return tag(k[0], k[1]); };
const sv = (v, N) => typeof v === 'number' ? esc(pct(v, 1)) : F(v, N);   // 코드 칸 값: 숫자면 %로, 글("+18.3%p"·{{nN}})이면 그대로
const when = (w, est) => w ? `${/^\d{4}-\d{2}-\d{2}$/.test(w) ? kdate(w) : esc(w)}${est ? ' 무렵' : ''}` : '';
let X = null, TB = null;

function cover(x) {
  return `<p class="sk-sample">견본 — 1호 주(12/6~12/12)를 새 틀로 다시 엮은 판입니다. 12/20(일) 07:00 2호부터 이 틀로 나갑니다.</p>
  <section class="sk-cover"><p class="mast">SEOK<i>ONOMY</i></p>
  <p class="sub">석코노미 · 일요일 주간지 · 견본(제${esc(x.issue)}호 주) · ${esc(x.range || '')}</p></section>`;
}

/* ---------- 한 주: 달라진 것 | 숫자 성적표(같은 높이) → 전폭 '숫자로 본 한 주 평' → 이번 호에서 처음 ---------- */
function week(x, N) {
  const W = x.week || {}, S = (TB && TB.numbers && TB.numbers.series) || [], want = ((W.scorecard || {}).rows) || S.map(r => r.key);
  const rows = want.map(k => S.find(r => r.key === k)).filter(r => r && r.last != null);
  const tbl = rows.length ? `<table class="sk-tbl" data-textfit="off"><thead><tr><th>이름</th><th class="r">지금</th><th class="r">한 주</th></tr></thead><tbody>${rows.map(r =>
    `<tr><td>${esc(r.label)}</td><td class="r">${fmt(r.last, 2)}</td><td class="r ${r.d5 > 0 ? 'up' : r.d5 < 0 ? 'down' : ''}">${esc(r.d5_text || pct(r.d5, 2))}</td></tr>`).join('')}</tbody></table>` : '';
  const ch = (W.changed || []).length ? `<ol class="sk-list">${W.changed.map(c => `<li>${F(c.text || c, N)}</li>`).join('')}</ol>` : '';
  return `${x.headline ? `<p class="sk-kick">이번 주를 한 문장으로</p><h1 class="head" data-textfit="off">${F(x.headline, N)}</h1>` : ''}
    ${ch || tbl ? `<div class="sk-two">${ch ? `<div class="sk-box"><h3>지난주와 달라진 것</h3>${ch}</div>` : ''}${tbl ? `<div class="sk-box"><h3>한 주 숫자 성적표${TB && TB.asof ? ` <small class="note">${esc(sdate(TB.asof))} 마감</small>` : ''}</h3>${tbl}</div>` : ''}</div>` : ''}
    ${W.read ? `<div class="sk-box"><h3>숫자로 본 한 주</h3>${P(W.read, N)}</div>` : ''}
    ${(W.first || []).length ? `${sec('이번 호에서 처음 나오는 것')}<ul class="sk-rows">${W.first.map(f => `<li><b>${esc(TABNAME[f.tab] || '')}</b>${F(f.text || f, N)}</li>`).join('')}</ul>` : ''}`;
}
const TABNAME = {week: '한 주', depth: '깊이', calls: '검증대', port: '포트 점검', next: '다음 대장', study: '공부'};

/* ---------- 깊이: 질문 → 새로 드러난 사실 → 어떻게 이어지나 → 새로 보이는 것 → 반대로 보는 쪽 → 무엇이 판가름하나 ---------- */
function depth(x, N) {
  const D = x.depth || {}; if (D.rest) return `<p class="sk-lock">${esc(D.rest)}</p>`;
  const facts = (D.facts || []).map((f, i) => `<div class="sk-fact"><p>${tag(KIND[f.kind] || f.kind)}${f.fresh ? tag('이번 호 처음', 'new') : f.seen ? tag(f.seen) : ''}${F(f.text, N)}<span class="sk-src">${esc(f.src || '')}</span></p></div>`).join('');
  const dec = (D.decides || []).length ? `<table class="sk-tbl"><thead><tr><th style="width:24%">무엇을</th><th style="width:15%">언제</th><th>이렇게 나오면</th><th>저렇게 나오면</th></tr></thead><tbody>${D.decides.map(d =>
    `<tr><td><p>${F(d.what, N)}</p></td><td style="white-space:nowrap">${when(d.when, d.est)}</td><td><p>${F(d.if_yes, N)}</p></td><td><p>${F(d.if_no, N)}</p></td></tr>`).join('')}</tbody></table>` : '';
  return `${D.q ? `<p class="sk-kick">이번 주의 질문</p><h1 class="head" data-textfit="off">${F(D.q, N)}</h1>` : ''}
    ${facts ? `${sec('이번 주 새로 드러난 사실')}${facts}` : ''}
    ${(D.link || []).length ? `${sec('어떻게 이어지나')}${P(D.link, N)}` : ''}
    ${D.see ? `<div class="sk-see"><p class="sk-kick" style="margin-top:0">새로 보이는 것</p><p class="line" data-textfit="off">${F(D.see.line, N)}</p>${P(D.see.text, N)}</div>` : ''}
    ${D.contra ? `<div class="sk-contra"><h3>반대로 보는 쪽</h3>${P(D.contra, N)}</div>` : ''}
    ${dec ? `${sec('무엇이 판가름하나')}${dec}` : ''}`;
}

/* ---------- 검증대: 콜들이 함께 한 말(코드) → 그림 → 주장 카드 → 지난 주장 채점 ---------- */
function calls(x, N) {
  const C = x.calls || {}; if (C.rest) return `<p class="sk-lock">${esc(C.rest)}</p>`;
  const tone = (C.tone || {}).rows || [];
  const tt = tone.length ? `<div class="sk-box"><h3>이번 시즌 콜이 함께 한 말${C.tone.n ? ` <small class="note">콜 ${esc(C.tone.n)}건</small>` : ''}</h3><table class="sk-tbl"><tbody>${tone.map(r =>
    `<tr><td>${F(r.label, N)}</td><td class="r">${F(r.value, N)}</td></tr>${r.note ? `<tr><td colspan="2"><p class="note">${F(r.note, N)}</p></td></tr>` : ''}`).join('')}</tbody></table></div>` : '';
  const card = it => `<div class="sk-card"><h3>${esc(it.ko || it.t || '')}${it.t && it.ko ? ` <small class="note">${esc(it.t)}</small>` : ''}</h3>
    <p>${st(it.status)}${it.fresh ? tag('이번 호 처음', 'new') : ''}</p>
    <dl class="sk-dl"><dt>한 말</dt><dd>${F(it.said, N)}</dd><dt>무엇으로 확인</dt><dd>${F(it.check, N)}</dd>${it.evidence ? `<dt>지금까지 증거</dt><dd>${F(it.evidence, N)}</dd>` : ''}${it.when ? `<dt>판가름</dt><dd>${when(it.when, it.est)}</dd>` : ''}</dl></div>`;
  const cards = (C.items || []).length ? `<div class="sk-two">${C.items.map(card).join('')}</div>` : '';
  const carry = (C.carry || []).length ? `${sec('지난 주장 채점')}<table class="sk-tbl"><thead><tr><th>회사</th><th>한 말</th><th>상태</th><th>증거</th></tr></thead><tbody>${C.carry.map(c =>
    `<tr><td style="white-space:nowrap">${esc(c.ko || c.t)}</td><td><p>${F(c.said, N)}</p></td><td>${st(c.status)}</td><td><p>${F(c.evidence, N)}</p></td></tr>`).join('')}</tbody></table>` : '';
  return `${sec('어닝콜 검증대', '회사가 콜에서 한 말 → 누구의 숫자로 진짜인지 확인하나')}${tt}${C.frame ? `<div class="sk-box"><h3>이번 주 콜들이 함께 그린 그림</h3>${P(C.frame, N)}</div>` : ''}${cards}${carry}`;
}

/* ---------- 포트 점검: 세 축 한 줄씩 → 전제(바뀐 것·깃발은 펼침, 나머지 접음) → 시장의 반대표 → 반대측 주장 → 잠금 ---------- */
function port(x, N) {
  const Q = x.port || {}; if (Q.rest) return `<p class="sk-lock">${esc(Q.rest)}</p>`;
  const axes = (Q.axes || []).length ? `<div class="sk-box">${Q.axes.map(a => `<div class="sk-axis"><b>${esc(AX[a.axis] || a.axis)}</b><p>${vd(a.verdict)}${a.crack ? tag('금: ' + a.crack, 'warn') : ''}${F(a.line, N)}${a.when ? ` <span class="note">판가름 ${when(a.when, a.est)}</span>` : ''}</p></div>`).join('')}</div>` : '';
  const pr = p => `<div class="sk-prem"><h4>${esc(p.id ? p.id + ' ' : '')}${F(p.premise, N)}</h4><p>${vd(p.verdict)}${p.flag === 'warn' ? tag('깨질 조짐', 'warn') : p.flag === 'check' ? tag('깨짐 검토', 'down') : ''}${F(p.why, N)}</p>${p.code && (p.code.ind || p.code.line) ? `<p class="note">코드 근거 · ${esc(p.code.ind || '')}${p.code.now ? ' ' + F(p.code.now, N) : ''}${p.code.line ? ' — ' + F(p.code.line, N) : ''}</p>` : ''}${p.when ? `<p class="note">판가름 ${when(p.when, p.est)}</p>` : ''}</div>`;
  const P0 = Q.premises || [], hot = P0.filter(p => p.changed || p.flag), cold = P0.filter(p => !(p.changed || p.flag));
  const byAx = {}; cold.forEach(p => (byAx[p.axis] = byAx[p.axis] || []).push(p));
  const prem = P0.length ? `${sec('전제 점검', '바뀌었거나 금이 간 전제만 펼침')}${hot.length ? `<div class="sk-box">${hot.map(pr).join('')}</div>` : '<p>이번 주 바뀐 전제 없음.</p>'}
    ${Object.keys(byAx).map(k => `<details class="sk-fold"><summary>${esc(AX[k] || k)} — 그대로인 전제 ${byAx[k].length}개</summary><div>${byAx[k].map(pr).join('')}</div></details>`).join('')}` : '';
  return `${sec('포트 점검', '세 축의 전제가 이번 주 증거로 굳었나, 금이 갔나')}${axes}${prem}
    ${Q.market_vote && Q.market_vote.line ? `<div class="sk-box"><h3>시장의 반대표</h3>${P(Q.market_vote.line, N)}</div>` : ''}
    ${Q.contra && Q.contra.text ? `<div class="sk-contra"><h3>반대측 주장</h3>${P(Q.contra.text, N)}${Q.contra.would_show ? `<p class="note">이 주장이 맞다면 먼저 보일 것 — ${F(Q.contra.would_show, N)}</p>` : ''}</div>` : ''}
    ${(Q.scored || []).length ? `<p class="note">채점된 예측 · ${Q.scored.map(s => `${F(s.claim, N)} ${s.result === 'hit' ? '맞음' : '틀림'}`).join(' / ')}</p>` : ''}
    ${Q.locked ? `<p class="sk-lock">🔒 보유와 맞댄 줄은 자산관리사(로그인)에서 — ${esc(Q.locked)}</p>` : ''}`;
}

/* ---------- 다음 대장: 세 축 밖 차기 대장 업종·대장주의 싹(코드가 먼저 뽑음) ---------- */
function next(x, N) {
  const Q = x.next || {}; if (Q.rest) return `<p class="sk-lock">${esc(Q.rest)}</p>`;
  const sig = s => s ? `<div class="sk-sig">${s.rs_from != null ? `<span>상대강도 순위 ${esc(s.rs_from)} → ${esc(s.rs_to)}</span>` : ''}${s.ex63 != null ? `<span>석 달 초과수익 ${sv(s.ex63, N)}</span>` : ''}${s.ex5 != null ? `<span>한 주 초과 ${sv(s.ex5, N)}</span>` : ''}${s.above50 != null ? `<span>50일선 위 ${esc(s.above50)}%</span>` : ''}${s.dv != null ? `<span>거래대금 ×${esc(s.dv)}</span>` : ''}</div>` : '';
  const card = c => `<div class="sk-box"><h3>${esc(c.sector)}${c.weeks ? ` <small class="note">${esc(c.weeks)}주 연속${c.rank ? ` · ${esc(c.rank)}위` : ''}${c.score != null ? ` · 점수 ${esc(c.score)}` : ''}</small>` : ''}</h3>
    <p>${(c.leaders || []).map(l => tag(`${l.ko || l.t}${l.ko && l.t ? ' ' + l.t : ''}`)).join('')}</p>${sig(c.sig)}
    <dl class="sk-dl"><dt>왜 지금</dt><dd>${F(c.why, N)}</dd>${c.cross ? `<dt>돈과 추정</dt><dd>${F(c.cross, N)}</dd>` : ''}<dt>진짜라면</dt><dd>${F(c.real_if, N)}${c.when ? ` <span class="note">${when(c.when, c.est)}</span>` : ''}</dd><dt>반대 근거</dt><dd>${F(c.against, N)}</dd>${(c.missing || []).length ? `<dt>빠진 입력</dt><dd class="note">${esc(c.missing.join(' · '))}</dd>` : ''}</dl></div>`;
  const row = (h, arr) => (arr || []).length ? `<li><b>${esc(h)}</b>${arr.map(a => typeof a === 'string' ? esc(a) : `${esc(a.sector)}${a.note ? ` — ${F(a.note, N)}` : ''}`).join(' · ')}</li>` : '';
  const uni = Q.universe ? `세 축을 뺀 ${esc(Q.universe.scored || '')}개 업종을 코드가 채점 · 두 주 연속 상위 10위만 카드` : '';
  return `${sec('다음 대장', '차기 대장 업종·대장주의 싹 — 지금 세 축 밖에서')}${uni ? `<p class="note">${uni}${Q.asof ? ` · ${esc(sdate(Q.asof))} 기준` : ''}</p>` : ''}
    ${Q.none ? `<p>${esc(Q.none)}</p>` : (Q.cands || []).map(card).join('')}
    ${Q.link ? `<div class="sk-box"><h3>같이 보면</h3>${P(Q.link, N)}</div>` : ''}
    <ul class="sk-rows">${row('이미 대장', Q.already)}${row('새로 올라옴', Q.fresh_in)}${row('곁가지', Q.side)}${row('피난처일 수 있음', Q.shelter)}</ul>`;
}

/* ---------- 공부: 후보 업종 하나의 구조 ---------- */
function study(x, N) {
  const S = x.study || {}; if (S.rest || !S.name) return `<p class="sk-lock">${esc(S.rest || '이번 호 쉼')}</p>`;
  return `<p class="sk-kick">이번 주 공부</p><h1 class="head" data-textfit="off">${F(S.name, N)}</h1>${S.why_this ? `<p class="note" style="margin-top:8px">${F(S.why_this, N)}</p>` : ''}
    ${(S.parts || []).map(p => `${sec(p.h)}${P(p.text, N)}`).join('')}
    ${(S.signals || []).length ? `<div class="sk-box"><h3>앞으로 볼 신호</h3><ol class="sk-list">${S.signals.map(s => `<li>${F(s, N)}</li>`).join('')}</ol></div>` : ''}`;
}

const VIEWS = {week, depth, calls, port, next, study};
async function show(view) {
  const el = $('#v-' + view);
  if (!X) X = await get(SRC).catch(() => null);
  if (X && TB == null) TB = await get(WKT + X.date + '-tables.json').catch(() => false);
  if (!X) { el.innerHTML = '<p class="sk-lock">견본 원고를 읽지 못했습니다.</p>'; return; }
  el.innerHTML = (view === 'week' ? cover(X) : '') + VIEWS[view](X, X.nums || {});   // 표지는 '한 주'에만 — 다른 탭은 바로 본문(탭마다 한~두 화면)
  if (typeof gloss === 'function') gloss(el);
}
function route() {
  if (typeof pop !== 'undefined') pop.classList.remove('on');
  let v = location.hash.replace(/^#/, '').split('/')[0];
  v = {story: 'week', verdict: 'port'}[v] || v; if (!VIEWS[v]) v = 'week';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === v));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + v));
  show(v);
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
addEventListener('hashchange', route);
route();
