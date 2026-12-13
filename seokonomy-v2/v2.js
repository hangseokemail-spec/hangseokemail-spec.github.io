/* 석코노미 v2 — 새 틀 견본(2026-12-13 재기획 회의, core/council/2026-12-13-seokonomy-replan/final.md 4-1 JSON 틀).
   탭 다섯(12/13 Astra 반영): 한 주 #week · 깊이 #depth · 검증대 #calls · 포트 점검 #port · 다음 대장 #next(공부는 #next/study 상세 읽기).
   읽는 곳: 견본 ./sample-2026-12-12.json(?f=파일 이름으로 바꿀 수 있음) + 숫자 성적표 ../core/seokonomy/week/<date>-tables.json(코드 칸).
   숫자는 글 속 {{nN}} 토큰 → nums(코드가 풀에서). 칸이 없으면 그 칸째 숨긴다. lib.js(esc·fillNums·sdate…)를 같이 쓴다. */
const SRC = new URLSearchParams(location.search).get('f') || 'sample-2026-12-12.json';
const WKT = '../core/seokonomy/week/';
const TABS = ['week', 'depth', 'calls', 'port', 'next'];   // 12/13 Astra 반영: 공부는 다음 대장 안 '이 산업 깊게 공부하기'(#next/study)
const T = s => s == null ? '' : String(s);
const F = (s, N) => fillNums(T(s), N);
const P = (x, N) => lines(x).map(l => `<p>${F(l, N)}</p>`).join('');
const sec = (h, small) => `<h2 class="sec">${esc(h)}${small ? ` <small>${esc(small)}</small>` : ''}</h2>`;
const ST = {ok: ['확인됨', 'up'], no: ['반박됨', 'down'], mixed: ['엇갈림', ''], wait: ['아직', ''],
  confirmed: ['확인됨', 'up'], refuted: ['반박됨', 'down'], open: ['아직', '']};
const VD = {up: ['강해짐', 'up'], same: ['그대로', ''], watch: ['주의', 'warn'], down: ['약해짐', 'down'], hold: ['보류', '']};
const STATE = {latent: ['잠재 후보', 'new'], early: ['초기 주도', 'up'], established: ['확립된 주도', ''], warn: ['경계 후보', 'warn'], price_only: ['가격만', '']};
const AX = {ai: 'AI', semi: '반도체', cyber: '사이버보안', macro: '공통(금리)'};
const KIND = {call: '어닝콜', report: '리포트', filing: '공시', data: '숫자'};
const tag = (t, c) => t ? `<span class="sk-tag ${c || ''}">${esc(t)}</span>` : '';
const st = v => { const k = ST[v] || [v || '', '']; return tag(k[0], k[1]); };
const vd = v => { const k = VD[v] || [v || '', '']; return tag(k[0], k[1]); };
const sv = (v, N) => typeof v === 'number' ? esc(pct(v, 1)) : F(v, N);   // 코드 칸 값: 숫자면 %로, 글("+18.3%p"·{{nN}})이면 그대로
const when = (w, est) => w ? `${/^\d{4}-\d{2}-\d{2}$/.test(w) ? kdate(w) : esc(w)}${est ? ' 무렵' : ''}` : '';
let X = null, TB = null;

function cover(x) {
  const smp = x.state === 'sample';   // 12/13: 견본 띠는 견본 판에만 — 공개 1호(새 틀로 고친 판)에는 안 붙임
  return `${smp ? '<p class="sk-sample">견본 — 1호 주(12/6~12/12)를 새 틀로 다시 엮은 판입니다. 12/20(일) 07:00 2호부터 이 틀로 나갑니다.</p>' : ''}
  <section class="sk-cover"><p class="mast">SEOK<i>ONOMY</i></p>
  <p class="sub">석코노미 · 일요일 주간지 · ${smp ? `견본(제${esc(x.issue)}호 주)` : `제${esc(x.issue)}호`} · ${esc(x.range || '')}</p></section>`;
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
    ${W.rethink ? `<div class="sk-see"><p class="sk-kick" style="margin-top:0">이번 주 우리가 다시 생각하게 된 것</p>${P(W.rethink.text, N)}${W.rethink.tab ? `<p style="margin:0"><a href="#${esc(W.rethink.tab)}">${esc(TABNAME[W.rethink.tab] || '')}에서 따라가기 ›</a></p>` : ''}</div>` : ''}`;
}
const TABNAME = {week: '한 주', depth: '깊이', calls: '검증대', port: '포트 점검', next: '다음 대장', study: '공부'};

/* ---------- 깊이: 질문 → 새로 드러난 사실 → 어떻게 이어지나 → 새로 보이는 것 → 반대로 보는 쪽 → 무엇이 판가름하나 ---------- */
function depth(x, N) {
  const D = x.depth || {}; if (D.rest) return `<p class="sk-lock">${esc(D.rest)}</p>`;
  const facts = (D.facts || []).map((f, i) => `<div class="sk-fact"><p class="sk-tags" data-textfit="off" style="margin:0 0 4px">${tag(KIND[f.kind] || f.kind)}${f.fresh ? tag('이번 호 처음', 'new') : f.seen ? tag(f.seen) : ''}</p><p>${F(f.text, N)}</p><p class="sk-src" data-textfit="off">${esc(f.src || '')}</p></div>`).join('');
  const dec = (D.decides || []).length ? `<table class="sk-tbl"><thead><tr><th style="width:24%">무엇을</th><th style="width:15%">언제</th><th>이렇게 나오면</th><th>저렇게 나오면</th></tr></thead><tbody>${D.decides.map(d =>
    `<tr><td><p>${F(d.what, N)}</p></td><td style="white-space:nowrap">${when(d.when, d.est)}</td><td><p>${F(d.if_yes, N)}</p></td><td><p>${F(d.if_no, N)}</p></td></tr>`).join('')}</tbody></table>` : '';
  return `${D.q ? `<p class="sk-kick">이번 주의 질문</p><h1 class="head" data-textfit="off">${F(D.q, N)}</h1>` : ''}
    ${D.calc ? `<div class="sk-box"><h3>${F(D.calc.title, N)} <small class="note">${esc(D.calc.note || '')}</small></h3><table class="sk-tbl" data-textfit="off"><thead><tr>${(D.calc.cols || []).map((c, i) => `<th${i ? ' class="r"' : ''}>${esc(c)}</th>`).join('')}</tr></thead><tbody>${(D.calc.rows || []).map(r => `<tr>${r.map((c, i) => `<td${i ? ' class="r"' : ''}>${i ? esc(c) : `<b>${esc(c)}</b>`}</td>`).join('')}</tr>`).join('')}</tbody></table>${D.calc.text ? `<div style="margin-top:10px">${P(D.calc.text, N)}</div>` : ''}</div>` : ''}
    ${facts ? `${sec('이번 주 새로 드러난 사실')}${facts}` : ''}
    ${(D.chain || []).length ? `${sec('비용은 어디서 멈추나', '공급망을 따라 층마다')}<table class="sk-tbl dec"><thead><tr><th style="width:17%">층</th><th>이번 주 확인된 것</th><th style="width:34%">아직 모르는 것</th></tr></thead><tbody>${D.chain.map(c => `<tr><td data-h="층"><b>${esc(c.layer)}</b></td><td data-h="확인"><p>${F(c.seen, N)}</p>${c.src ? `<span class="sk-src">${esc(c.src)}</span>` : ''}</td><td data-h="모름"><p>${F(c.gap, N)}</p></td></tr>`).join('')}</tbody></table>` : ''}
    ${(D.hyp || []).length ? `${sec('두 해석', '다음 실적에서 서로 다른 것을 예상한다')}<div class="sk-two">${D.hyp.map(h => `<div class="sk-card"><h3>${esc(h.name)}</h3>${P(h.says, N)}<p class="note" style="margin-top:6px"><b>그러면 보일 것</b> — ${F(h.predicts, N)}</p></div>`).join('')}</div>` : ''}
    ${(D.link || []).length ? `${sec('어떻게 이어지나')}${P(D.link, N)}` : ''}
    ${D.see ? `<div class="sk-see"><p class="sk-kick" style="margin-top:0">새로 보이는 것</p><p class="line" data-textfit="off">${F(D.see.line, N)}</p>${P(D.see.text, N)}</div>` : ''}
    ${D.contra ? `<div class="sk-contra"><h3>반대로 보는 쪽</h3>${P(D.contra, N)}</div>` : ''}
    ${dec ? `${sec('무엇이 판가름하나')}${dec}` : ''}
    ${D.novelty ? `<details class="sk-fold"><summary>이 글로 새로 이해하는 것 — 이미 알던 것과 무엇이 다른가</summary><div><dl class="sk-dl"><dt>이미 알던 것</dt><dd>${F(D.novelty.knew, N)}</dd><dt>새로 이해한 것</dt><dd>${F(D.novelty.learned, N)}</dd><dt>두 해석이 갈리는 곳</dt><dd>${F(D.novelty.differ, N)}</dd><dt>무엇으로 확인</dt><dd>${F(D.novelty.test, N)}</dd><dt>내 투자 논리에</dt><dd>${F(D.novelty.port, N)}</dd></dl></div></details>` : ''}`;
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
  const axes = (Q.axes || []).length ? `<div class="sk-box">${Q.axes.map(a => `<div class="sk-axis"><b>${esc(AX[a.axis] || a.axis)}</b><p>${vd(a.verdict)}${a.crack ? tag('볼 곳: ' + a.crack, 'warn') : ''}${F(a.line, N)}${a.when ? ` <span class="note">판가름 ${when(a.when, a.est)}</span>` : ''}</p></div>`).join('')}</div>` : '';
  const pr = p => `<div class="sk-prem"><h4>${F(p.premise, N)}</h4><p>${vd(p.verdict)}${p.flag === 'warn' ? tag('깨질 조짐', 'warn') : p.flag === 'check' ? tag('깨짐 검토', 'down') : ''}${F(p.why, N)}</p>${p.code && (p.code.ind || p.code.line) ? `<p class="note">코드 근거 · ${esc(p.code.ind || '')}${p.code.now ? ' ' + F(p.code.now, N) : ''}${p.code.line ? ' — ' + F(p.code.line, N) : ''}</p>` : ''}${p.when ? `<p class="note">판가름 ${when(p.when, p.est)}</p>` : ''}</div>`;
  const P0 = Q.premises || [], isHot = p => p.flag || p.verdict === 'watch' || p.verdict === 'down', hot = P0.filter(isHot), cold = P0.filter(p => !isHot(p));
  const byAx = {}; cold.forEach(p => (byAx[p.axis] = byAx[p.axis] || []).push(p));
  const prem = P0.length ? `${sec('전제 점검', '주의·약해짐만 펼침 — 판정은 미리 정한 경보 조건이 기준')}${hot.length ? `<div class="sk-box">${hot.map(pr).join('')}</div>` : '<p>이번 주 바뀐 전제 없음.</p>'}
    ${Object.keys(byAx).map(k => `<details class="sk-fold"><summary>${esc(AX[k] || k)} — 그대로·강해짐·보류 ${byAx[k].length}개</summary><div>${byAx[k].map(pr).join('')}</div></details>`).join('')}` : '';
  const C0 = Q.common, common = C0 ? `<div class="sk-see"><p class="sk-kick" style="margin-top:0">${esc(C0.q || '')}</p>${P(C0.answer, N)}${(C0.rows || []).length ? `<table class="sk-tbl dec" data-textfit="off"><thead><tr><th>공통 전제</th><th>AI</th><th>반도체</th><th>보안</th><th>이번 주</th></tr></thead><tbody>${C0.rows.map(r => `<tr><td data-h="전제"><b>${esc(r.premise)}</b></td><td data-h="AI">${F(r.ai, N)}</td><td data-h="반도체">${F(r.semi, N)}</td><td data-h="보안">${F(r.cyber, N)}</td><td data-h="이번 주">${F(r.now, N)}</td></tr>`).join('')}</tbody></table>` : ''}${C0.note ? `<p class="note" style="margin-top:8px">${esc(C0.note)}</p>` : ''}</div>` : '';
  const rv = (Q.review || []).length ? `<details class="sk-fold"><summary>지난 판단 복기 ${Q.review.length}건 — 당시 판단은 고치지 않고 남긴다</summary><div>${Q.review.map(r => `<div class="sk-prem"><p class="note" style="margin:0 0 4px">${esc(sdate(r.from))} 호 · 판가름 ${when(r.due)}</p><dl class="sk-dl"><dt>당시 판단</dt><dd>${F(r.claim, N)}</dd><dt>반대 가설</dt><dd>${F(r.alt, N)}</dd><dt>확인 기준</dt><dd>${F(r.test, N)}</dd><dt>결과</dt><dd>${r.result ? F(r.result, N) : '<span class="note">아직 — 판가름 뒤에 적는다</span>'}</dd>${r.missed ? `<dt>놓친 것</dt><dd>${F(r.missed, N)}</dd>` : ''}${r.lesson ? `<dt>다음에 반영</dt><dd>${F(r.lesson, N)}</dd>` : ''}</dl></div>`).join('')}</div></details>` : '';
  return `${sec('포트 점검', '세 축의 전제가 이번 주 증거로 굳었나, 금이 갔나')}${common}${axes}${prem}
    ${Q.market_vote && Q.market_vote.line ? `<div class="sk-box"><h3>시장의 반대표</h3>${P(Q.market_vote.line, N)}</div>` : ''}
    ${Q.contra && Q.contra.text ? `<div class="sk-contra"><h3>반대측 주장</h3>${P(Q.contra.text, N)}${Q.contra.would_show ? `<p class="note">이 주장이 맞다면 먼저 보일 것 — ${F(Q.contra.would_show, N)}</p>` : ''}</div>` : ''}
    ${(Q.scored || []).length ? `<p class="note">채점된 예측 · ${Q.scored.map(s => `${F(s.claim, N)} ${s.result === 'hit' ? '맞음' : '틀림'}`).join(' / ')}</p>` : ''}
    ${rv}
    ${Q.locked ? `<p class="sk-lock">🔒 보유와 맞댄 줄은 자산관리사(로그인)에서 — ${esc(Q.locked)}</p>` : ''}`;
}

/* ---------- 다음 대장(12/13 Astra 반영): 상태 넷(잠재·초기가 카드) · 대표 기업 + 위협하는 경쟁사 · 재현 기록 · 공부는 카드에서 여는 상세 읽기 ---------- */
function next(x, N, sub) {
  const Q = x.next || {}; if (Q.rest) return `<p class="sk-lock">${esc(Q.rest)}</p>`;
  if (sub === 'study') return study(Q.study, N, x.date);
  const sx = s => { const k = STATE[s] || [s || '', '']; return tag(k[0], k[1]); };
  const sig = s => s ? `<div class="sk-sig">${s.ex4_med != null ? `<span>넉 주 초과수익 중앙값 ${sv(s.ex4_med, N)}</span>` : ''}${s.ex4_wo_top != null ? `<span>1위 종목 빼면 ${sv(s.ex4_wo_top, N)}</span>` : ''}${s.breadth != null ? `<span>시장보다 오른 종목 ${esc(Math.round(s.breadth))}%</span>` : ''}${s.rev_net != null ? `<span>추정 순상향 ${esc(s.rev_net)} · 표본 ${esc(s.rev_n)}</span>` : ''}</div>` : '';
  const co = (h, c) => c ? `<dt>${h}</dt><dd><b>${esc(c.ko || c.t)}</b>${c.t && c.ko ? ` <span class="note">${esc(c.t)}</span>` : ''} — ${F(c.why, N)}</dd>` : '';
  const card = (c, i) => `<div class="sk-box"><h3>${esc(c.sector)} <small class="note">${c.entered ? `처음 든 날 ${esc(sdate(c.entered))}` : ''}${c.rank ? ` · 전체 ${esc(c.rank)}위` : ''}</small></h3>
    <p>${sx(c.state)}${F(c.check, N)}</p>${sig(c.sig)}
    <dl class="sk-dl"><dt>왜 지금</dt><dd>${F(c.why, N)}</dd>${co('대표 후보', c.leader)}${co('위협하는 경쟁사', c.rival)}<dt>진짜라면</dt><dd>${F(c.real_if, N)}${c.when ? ` <span class="note">${when(c.when, c.est)}</span>` : ''}</dd><dt>반대 근거</dt><dd>${F(c.against, N)}</dd>${(c.missing || []).length ? `<dt>빠진 입력</dt><dd class="note">${esc(c.missing.join(' · '))}</dd>` : ''}</dl>
    ${Q.study && Q.study.for === c.sector ? `<p style="margin:10px 0 0"><a class="sk-go" href="#study/${esc(x.date || '')}">이 산업 깊게 공부하기 ›</a></p>` : ''}</div>`;
  const rows = (h, arr) => (arr || []).length ? `<li><b>${esc(h)}</b>${arr.map(a => typeof a === 'string' ? esc(a) : `${esc(a.sector)}${a.note ? ` — ${F(a.note, N)}` : ''}`).join(typeof arr[0] === 'string' ? ' · ' : '<br>')}</li>` : '';
  const log = (Q.log || []).length ? `<details class="sk-fold"><summary>선정 기록 — 전체 순위·지난주·제외/선정 사유(같은 입력이면 같은 결과)</summary><div><table class="sk-tbl dec" data-textfit="off"><thead><tr><th>업종</th><th class="r">지난주</th><th class="r">이번 주</th><th>상태</th><th>사유</th></tr></thead><tbody>${Q.log.map(r => `<tr><td data-h="업종"><b>${esc(r.sector)}</b>${r.card ? ` ${tag('카드 ' + r.card, 'new')}` : ''}</td><td class="r" data-h="지난주">${esc(r.prev ?? '–')}</td><td class="r" data-h="이번 주">${esc(r.rank ?? '–')}</td><td data-h="상태">${sx(r.state)}</td><td data-h="사유"><p>${F(r.reason, N)}</p></td></tr>`).join('')}</tbody></table>${Q.src ? `<p class="note">${esc(typeof Q.src === 'string' ? Q.src : '')}</p>` : ''}</div></details>` : '';
  return `${sec('다음 대장', '세 축 밖 — 아직 덜 오른 곳(잠재)과 막 올라오는 곳(초기)을 먼저')}${Q.card_rule ? `<p class="note">카드 고르는 법 · ${esc(Q.card_rule)}${Q.asof ? ` · ${esc(sdate(Q.asof))} 기준` : ''}</p>` : ''}
    ${Q.none ? `<p>${esc(Q.none)}</p>` : (Q.cands || []).map(card).join('')}
    <ul class="sk-rows">${rows('잠재 후보(줄)', Q.latent)}${rows('확립된 주도', Q.estab)}${rows('경계 후보', Q.warn)}${rows('가격만 강해짐', Q.price_only)}</ul>
    ${log}`;
}

/* 공부 — 다음 대장 카드에서 여는 상세 읽기(#next/study) */
function study(S, N, d) {
  if (!S || S.rest || !(S.for || S.name)) return `<p class="sk-lock">${esc((S && S.rest) || '이번 호 공부 쉼')}</p>`;
  return `<p style="margin:18px 0 0"><a href="#next/${esc(d || '')}">‹ 다음 대장으로</a></p><p class="sk-kick">이 산업 깊게 공부하기</p><h1 class="head" data-textfit="off">${F(S.for || S.name, N)}</h1>${S.why_this ? `<p class="note" style="margin-top:8px">${F(S.why_this, N)}</p>` : ''}
    ${(S.parts || []).map(p => `${sec(p.h)}${P(p.text, N)}`).join('')}
    ${(S.signals || []).length ? `<div class="sk-box"><h3>앞으로 볼 신호</h3><ol class="sk-list">${S.signals.map(s => `<li>${F(s, N)}</li>`).join('')}</ol></div>` : ''}`;
}

const VIEWS = {week, depth, calls, port, next};
async function show(view, sub) {
  const el = $('#v-' + view);
  if (!X) X = await get(SRC).catch(() => null);
  if (X && TB == null) TB = await get(WKT + X.date + '-tables.json').catch(() => false);
  if (!X) { el.innerHTML = '<p class="sk-lock">견본 원고를 읽지 못했습니다.</p>'; return; }
  el.innerHTML = (view === 'week' ? cover(X) : '') + VIEWS[view](X, X.nums || {}, sub);   // 표지는 '한 주'에만 — 다른 탭은 바로 본문(탭마다 한~두 화면)
  if (typeof gloss === 'function') gloss(el);
}
function route() {
  if (typeof pop !== 'undefined') pop.classList.remove('on');
  let [v, sub] = location.hash.replace(/^#/, '').split('/');
  if (v === 'study') { v = 'next'; sub = 'study'; } else if (/^\d{4}-/.test(sub || '')) sub = undefined;
  v = {story: 'week', verdict: 'port'}[v] || v; if (!VIEWS[v]) v = 'week';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === v));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + v));
  show(v, sub);
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
addEventListener('hashchange', route);
route();
