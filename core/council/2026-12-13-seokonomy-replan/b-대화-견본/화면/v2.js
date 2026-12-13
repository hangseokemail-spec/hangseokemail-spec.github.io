/* 석코노미 새 틀(v2) 견본 화면 — 12/13 석스님 지시 재기획(core/council/2026-12-13-seokonomy-replan/final.md 4-1절 틀).
   탭 여섯: week·depth·calls·port·next·study. 숫자는 {{nN}} 토큰을 nums에서 채운다(코드 칸). 숫자 성적표는 주간 표(tables)를 직접 읽는다.
   읽는 곳: ?d=<호 파일 경로> 또는 기본 견본 ../../core/seokonomy/sample/2026-12-12-v2.json. 12/20 2호부터 본 화면(seokonomy/)으로 옮긴다. */
const SAMPLE = '../sample-2026-12-12-v2.json';
const WK = '../../../../seokonomy/week/';
const AXK = {ai: 'AI', semi: '반도체', cyber: '보안', common: '공통'};
const VD = {up: '강해짐', same: '그대로', down: '약해짐', hold: '보류'};
const VA = {up: '▲', same: '―', down: '▼', hold: '·'};
const STS = {ok: '확인됨', no: '반박됨', mixed: '엇갈림', wait: '아직'};
const KIND = {call: '어닝콜', report: '리포트', filing: '공시', data: '숫자'};
const TABN = {week: '한 주', depth: '깊이', calls: '검증대', port: '포트 점검', next: '다음 대장', study: '공부'};
const GETS = {
  week: '이번 주에 우리 판단이 무엇이 바뀌었고, 숫자들이 서로 무슨 말을 했는지 1분에 안다.',
  depth: '따로 나온 어닝콜·리포트·숫자를 이어야만 보이는 연결 하나를 질문에서 판가름까지 따라간다.',
  calls: '회사가 콜에서 한 말 가운데 다른 회사의 숫자로 맞아 가는 말과 엇갈리는 말을 가른다.',
  port: '포트가 기대는 전제 열둘 가운데 이번 주 어디가 굳고 어디에 금이 갔는지, 언제 판가름 나는지 본다.',
  next: '세 축 밖에서 올라오는 업종과 앞장선 종목을 미리 공부한다. 무엇이 확인되면 진짜인지도 같이 본다.',
  study: '후보 업종 하나가 어떻게 돈을 버는지 한 장으로 익혀 다음 주에도 쓴다.',
};
const T = s => s == null ? '' : String(s);
const P = (x, N) => lines(x).map(l => `<p class="g">${fillNums(l, N)}</p>`).join('');
const F = (x, N) => fillNums(T(x), N);
const noId = s => T(s).replace(/^[A-Z]\d+\s*/, '');
const when = (d, est) => d ? `${sdate(d)}${est ? '쯤' : ''}` : '';
let X = null, TB = null;

function cover(x, v) {
  if (v !== 'week') return `<p class="gets v2-gets"><b>${esc(TABN[v])}</b> — ${esc(GETS[v])}</p>`;
  return `<div class="v2-cover"><p class="mast">SEOK<i>ONOMY</i></p>
    <p class="sub">제${esc(x.issue)}호 견본 · ${esc(x.range || '')} · 새 틀(12/13 재기획)</p>
    <p class="gets"><b>${esc(TABN[v])}</b> — ${esc(GETS[v])}</p></div>`;
}
const rest = (o, N) => o && o.rest ? `<div class="empty">이번 호 쉼 — ${F(o.rest, N)}</div>` : '';

function week(x, N) {
  const w = x.week || {};
  if (w.rest) return rest(w, N);
  const S = ((TB && TB.numbers && TB.numbers.series) || []);
  const rows = (w.scorecard && w.scorecard.rows || []).map(k => S.find(r => r.key === k)).filter(Boolean);
  const tbl = rows.length ? `<table class="v2t" data-textfit="off"><thead><tr><th>지표</th><th class="r">지금</th><th class="r">한 주</th></tr></thead><tbody>${rows.map(r => `<tr><td><b>${esc(r.label)}</b></td><td class="r">${fmt(r.last, 2)}</td><td class="r ${r.d5 > 0 ? 'up' : r.d5 < 0 ? 'down' : ''}">${esc(r.d5_text || (r.d5 == null ? '–' : pct(r.d5, 2)))}</td></tr>`).join('')}</tbody></table><p class="note" style="margin:6px 0 0">기준 ${sdate(x.asof)} 미국장 마감</p>` : '<p class="note">숫자표를 읽지 못했습니다.</p>';
  return `<h1 class="q" data-textfit="off">${F(x.headline, N)}</h1>
  <div class="pair">
    <div class="box"><h3>지난주와 달라진 것</h3><ul class="chg">${(w.changed || []).map(c => `<li>${F(c.text, N)} <a class="chip" href="#${esc(c.tab)}">${esc(TABN[c.tab] || c.tab)} ›</a></li>`).join('')}</ul></div>
    <div class="box"><h3>한 주 숫자 성적표</h3>${tbl}</div>
  </div>
  ${w.read ? `<div class="box"><h3>숫자로 본 한 주</h3>${lines(w.read).map(l => `<p>${F(l, N)}</p>`).join('')}</div>` : ''}
  ${(w.first || []).length ? `<h2 class="sec">이번 호에서 처음 나오는 것</h2><ul class="chg" style="gap:12px">${w.first.map(c => `<li>${F(c.text, N)} <a class="chip" href="#${esc(c.tab)}">${esc(TABN[c.tab] || c.tab)} ›</a></li>`).join('')}</ul>` : ''}`;
}

function depth(x, N) {
  const d = x.depth || {};
  if (d.rest) return rest(d, N);
  return `<h1 class="q" data-textfit="off">${F(d.q, N)}</h1>
  <h2 class="sec">이번 주 새로 드러난 사실</h2>
  ${(d.facts || []).map((f, i) => `<div class="fact"><span class="no">${i + 1}</span><div><p>${F(f.text, N)}</p><p class="src">${esc(KIND[f.kind] || '')} · ${esc(f.src || '')}${f.fresh ? '<span class="tag new">이번 호 처음</span>' : f.seen ? `<span class="tag old">${esc(f.seen)}에서</span>` : ''}</p></div></div>`).join('')}
  <h2 class="sec">어떻게 이어지나</h2>${P(d.link, N)}
  ${d.see ? `<div class="see"><p class="line">${F(d.see.line, N)}</p>${P(d.see.text, N)}</div>` : ''}
  ${d.contra ? `<div class="contra"><h3>반대로 보는 쪽</h3>${lines(d.contra).map(l => `<p>${F(l, N)}</p>`).join('')}</div>` : ''}
  ${(d.decides || []).length ? `<h2 class="sec">무엇이 판가름하나</h2><table class="v2t dec"><thead><tr><th>무엇을</th><th>언제</th><th>이렇게 나오면 맞음</th><th>저렇게 나오면 틀림</th></tr></thead><tbody>${d.decides.map(r => `<tr><td><b>${F(r.what, N)}</b></td><td class="r" data-h="언제">${esc(when(r.when, r.est))}</td><td data-h="맞으면">${F(r.if_yes, N)}</td><td data-h="틀리면">${F(r.if_no, N)}</td></tr>`).join('')}</tbody></table>` : ''}`;
}

function calls(x, N) {
  const c = x.calls || {};
  if (c.rest) return rest(c, N);
  const tone = (c.tone && c.tone.rows || []);
  return `${tone.length ? `<h2 class="sec">이번 시즌 콜이 함께 한 말</h2><table class="v2t" data-textfit="off"><tbody>${tone.map(r => `<tr><td><b>${esc(r.label)}</b></td><td>${F(r.v, N)}</td><td class="r note">표본 ${esc(r.n)}</td></tr>`).join('')}</tbody></table>` : ''}
  ${c.frame ? `<div class="box" style="margin-top:16px">${lines(c.frame).map(l => `<p>${F(l, N)}</p>`).join('')}</div>` : ''}
  <h2 class="sec">주장 카드</h2>
  <div class="cards">${(c.items || []).map(it => `<div class="box"><div class="card-h"><b>${esc(it.ko || it.t)}</b><small>${esc(it.t)}</small>${it.fresh ? '<span class="tag new">이번 호 처음</span>' : ''}<span class="st ${esc(it.status)}">${esc(STS[it.status] || it.status)}</span></div>
    <dl class="kv"><dt>한 말</dt><dd>${F(it.said, N)}</dd><dt>확인할 숫자</dt><dd>${F(it.check, N)}</dd><dt>지금까지</dt><dd>${F(it.evidence, N)}</dd><dt>판가름</dt><dd>${esc(when(it.when, it.est))}</dd></dl></div>`).join('')}</div>
  ${(c.carry || []).length ? `<h2 class="sec">지난 주장 채점</h2><table class="v2t"><tbody>${c.carry.map(r => `<tr><td><b>${esc(r.ko || r.t)}</b></td><td>${F(r.said, N)}</td><td>${F(r.evidence, N)}</td><td class="r"><span class="st ${esc(r.status)}">${esc(STS[r.status] || r.status)}</span></td></tr>`).join('')}</tbody></table>` : ''}`;
}

function port(x, N) {
  const p = x.port || {};
  if (p.rest) return rest(p, N);
  const prem = p.premises || [];
  const axes = ['ai', 'semi', 'cyber', 'common'].filter(a => prem.some(r => r.axis === a));
  const row = r => `<details class="pr" ${r.flag || r.verdict === 'down' ? 'open' : ''}><summary><span class="st ${esc(r.verdict)}">${VA[r.verdict] || ''} ${esc(VD[r.verdict] || r.verdict)}</span><span class="ptx">${F(noId(r.premise), N)}</span>${r.flag === 'warn' ? '<span class="flag">깨질 조짐</span>' : r.flag === 'check' ? '<span class="flag">깨짐 검토</span>' : ''}</summary>
    <div class="body"><p>${F(r.why, N)}</p>${r.code && (r.code.ind || r.code.line) ? `<p class="note">${F(r.code.ind || '', N)}${r.code.now ? ` — 지금 ${F(r.code.now, N)}` : ''}${r.code.line ? ` · ${F(r.code.line, N)}` : ''}</p>` : ''}${r.when ? `<p class="note">판가름 ${esc(when(r.when, r.est))}</p>` : ''}</div></details>`;
  return `<h2 class="sec">세 축 한 줄씩</h2>
  ${(p.axes || []).map(a => `<div class="axis"><b>${esc(AXK[a.axis] || a.axis)}</b><span class="st ${esc(a.verdict)}">${VA[a.verdict] || ''} ${esc(VD[a.verdict] || '')}</span><div><p>${F(a.line, N)}</p>${a.crack || a.when ? `<span class="when">${a.crack ? `금 간 곳: ${esc(noId(a.crack))}` : ''}${a.crack && a.when ? ' · ' : ''}${a.when ? `판가름 ${esc(sdate(a.when))}` : ''}</span>` : ''}</div></div>`).join('')}
  <h2 class="sec">전제 열둘 <small>금이 간 전제만 펼침 · 누르면 근거</small></h2>
  ${axes.map(a => `<h3 style="margin:18px 0 4px;font-size:16px;color:var(--wine)">${esc(AXK[a])}</h3>${prem.filter(r => r.axis === a).map(row).join('')}`).join('')}
  ${p.market_vote && p.market_vote.line ? `<div class="box"><h3>시장의 반대표</h3><p>${F(p.market_vote.line, N)}</p></div>` : ''}
  ${p.contra ? `<div class="contra"><h3>반대측 주장</h3>${lines(p.contra.text).map(l => `<p>${F(l, N)}</p>`).join('')}${p.contra.would_show ? `<p><b>이 주장이 맞다면 먼저 보일 것</b> — ${F(p.contra.would_show, N)}</p>` : ''}</div>` : ''}
  ${(p.scored || []).length ? `<h2 class="sec">채점된 예측</h2><table class="v2t"><tbody>${p.scored.map(s => `<tr><td>${F(s.claim, N)}</td><td class="r">${s.result === 'hit' ? '맞음' : '틀림'}</td></tr>`).join('')}</tbody></table>` : ''}`;
}

function next(x, N) {
  const n = x.next || {};
  if (n.rest) return rest(n, N);
  const sig = s => s ? `<div class="sig" data-textfit="off"><div>상대강도 순위<b>${esc(s.rs_from)} → ${esc(s.rs_to)}</b></div><div>석 달 초과수익<b>${F(s.ex63, N)}</b></div><div>한 주 초과수익<b>${F(s.ex5, N)}</b></div><div>50일선 위<b>${esc(s.above50)}%</b></div><div>거래대금<b>${esc(s.dv)}배</b></div></div>` : '';
  const ln = (h, arr, f) => (arr || []).length ? `<div><b>${esc(h)}</b>${arr.map(f).join(' · ')}</div>` : '';
  return `${(n.cands || []).length ? n.cands.map(c => `<div class="cand"><div class="hd"><b>${esc(c.sector)}</b><span class="chip">${esc(c.weeks)}주 연속</span><span class="chip g">이번 주 ${esc(c.rank)}위</span><span class="chip g">점수 ${esc(c.score)}</span></div>
    <p class="note" style="margin:0 0 4px">앞장선 종목: ${(c.leaders || []).map(l => `<b style="color:var(--ink)">${esc(l.ko)}</b>(${esc(l.t)})`).join(' · ')}</p>
    ${sig(c.sig)}
    <dl class="kv"><dt>왜 지금</dt><dd>${F(c.why, N)}</dd>${c.cross ? `<dt>돈과 추정</dt><dd>${F(c.cross, N)}</dd>` : ''}<dt>진짜라면</dt><dd>${F(c.real_if, N)}${c.when ? ` <span class="note">(${esc(when(c.when, c.est))})</span>` : ''}</dd><dt>반대 근거</dt><dd>${F(c.against, N)}</dd>${(c.missing || []).length ? `<dt>빠진 입력</dt><dd class="note">${esc(c.missing.join(' · '))}</dd>` : ''}</dl></div>`).join('') : `<div class="empty">${esc(n.none || '이번 호 통과 후보 없음')}</div>`}
  ${n.link ? `<div class="box"><h3>같이 보면</h3>${lines(n.link).map(l => `<p>${F(l, N)}</p>`).join('')}</div>` : ''}
  <div class="lines">
    ${ln('이미 대장', n.already, s => esc(s))}
    ${ln('새로 올라옴', n.fresh_in, s => esc(s))}
    ${ln('곁가지', n.side, s => `${esc(s.sector)} <span class="note">${F(s.note || '', N)}</span>`)}
    ${ln('피난처일 수도', n.shelter, s => `${esc(s.sector)} <span class="note">${F(s.note || '', N)}</span>`)}
  </div>
  <p class="note">세 축(AI·반도체·보안) 업종·종목은 후보에서 뺐다 · 기준 ${esc(sdate(n.asof))}${n.universe ? ` · 채점 ${esc(n.universe.scored)}개 업종` : ''}</p>`;
}

function study(x, N) {
  const s = x.study || {};
  if (s.rest) return rest(s, N);
  return `<h1 class="q" data-textfit="off">${esc(s.name)}</h1>${s.why_this ? `<p class="g"><b>${F(s.why_this, N)}</b></p>` : ''}
  ${(s.parts || []).map(p => `<h2 class="sec">${esc(p.h)}</h2>${P(p.text, N)}`).join('')}
  ${(s.signals || []).length ? `<div class="box"><h3>볼 신호</h3>${s.signals.map(t => `<p>${F(t, N)}</p>`).join('')}</div>` : ''}`;
}

const VIEWS = {week, depth, calls, port, next, study};
async function load() {
  const q = new URLSearchParams(location.search).get('d');
  X = await get(q || SAMPLE).catch(() => null);
  if (X) TB = await get(WK + X.date + '-tables.json').catch(() => null);
}
async function route() {
  pop.classList.remove('on');
  const v = VIEWS[location.hash.slice(1)] ? location.hash.slice(1) : 'week';
  document.querySelectorAll('.tab').forEach(b => b.setAttribute('aria-selected', b.dataset.v === v));
  document.querySelectorAll('.view').forEach(s => s.classList.toggle('on', s.id === 'v-' + v));
  if (!X) await load();
  const el = $('#v-' + v);
  if (!X) { el.innerHTML = '<div class="empty">견본을 읽지 못했습니다.</div>'; return; }
  el.innerHTML = cover(X, v) + VIEWS[v](X, X.nums || {}) + `<p class="sample-note">견본 — 1호 주(12/6~12/12) 자료를 새 틀로 다시 엮은 판이다. 12/20 2호부터 이 틀로 낸다.</p>`;
  if (typeof gloss === 'function') gloss(el);
}
document.querySelectorAll('.tab').forEach(b => b.onclick = () => { location.hash = b.dataset.v; scrollTo(0, 0); });
addEventListener('hashchange', route);
route();
