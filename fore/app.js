'use strict';
const $ = s => document.querySelector(s), main = $('#main'), tip = $('#tip');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pct = p => Math.round(p * 100) + '%', num = x => x.toLocaleString('ko-KR', { maximumFractionDigits: x >= 200 ? 0 : 2 });
const md = s => { const [, m, d] = s.split('-'); return `${+m}월 ${+d}일`; }, short = s => { const [, m, d] = s.split('-'); return `${+m}/${+d}`; };
const H = { '1m': '1개월', '3m': '3개월', '6m': '6개월' }, HS = Object.keys(H), HL = { '1w': '1주', ...H, ye: '연말' }, HA = Object.keys(HL);
const whole = a => { const f = a.map(x => Math.floor(x * 100)), k = 100 - f.reduce((x, y) => x + y, 0); a.map((x, i) => [x * 100 - f[i], i]).sort((x, y) => y[0] - x[0]).slice(0, k).forEach(x => f[x[1]]++); return f; };     // 더해서 100이 되는 반올림
const TONE = { good: '좋은 일', bad: '위험', flat: '중간' };
let D, I, Q, S = { f: 'all', page: 0, q: null, h: '3m' };

/* 같은 질문의 1·3·6개월을 한 줄로 묶는다. 매주 똑같이 다시 묻는 물음(pin_)은 채점에만 쓴다. 점수는 셋 가운데 가장 높은 것 */
function group(items) {
  const g = {};
  for (const i of items) { if (i.q.startsWith('pin_')) continue; const x = g[i.q] ??= { q: i.q, short: i.short, tone: i.tone, group: i.group, ev: i.fam === 'event', by: {}, score: 0 }; x.by[i.h] = i; x.score = Math.max(x.score, i.score); }
  return Object.values(g).sort((a, b) => b.score - a.score);
}
const cell = i => i ? `<span class="pc">${pct(i.p)}<u><i style="width:${i.p * 100}%"></i></u></span>` : '<span class="pc" aria-label="해당 없음"></span>';

/* ── 지금 ── */
function vNow() {
  const top = k => (I.themes?.[k] || []).map(t => `<li><a class="row ${k}" href="#sector" style="text-decoration:none"><b>${esc(t.name)}</b></a></li>`).join('');
  main.innerHTML = `<div class="now"><section class="hero"><h1>${esc(I.headline)}</h1><p class="lead">${esc(I.lead)}</p>${three()}<h2>지금 준비할 것<small>급한 순서</small></h2><ol class="todo">${[...(I.actions || [])].sort((a, b) => a.due < b.due ? -1 : 1).map(a =>
    `<li><button data-q="${esc(a.q)}"><b>${esc(a.do)}</b><small>${esc(a.when)}</small><span class="n">${esc(a.by || short(a.due) + '까지')}</span></button></li>`).join('')}</ol></section>
  <section class="view"><div class="chart"><div class="head"><h2>S&amp;P 500, 앞으로 6개월</h2><span class="sub">띠는 과거의 출렁임으로 그린 폭(짙은 곳 절반, 옅은 곳 열에 아홉). 확률은 이번 호의 예보</span></div><div class="plot" id="plot"></div></div>
  <div><div class="head" style="margin-bottom:8px"><h2 style="font-size:17px">6개월 시나리오</h2></div>${bar()}</div>
  <div class="two"><div class="good"><h2>좋아 보이는 것</h2><ul>${top('good')}</ul></div><div class="bad"><h2>위험해 보이는 것</h2><ul>${top('bad')}</ul></div></div></section></div>`;
  main.querySelectorAll('[data-q]').forEach(b => b.onclick = () => { [S.q, S.h] = b.dataset.q.split('.'); S.h ||= '3m'; S.f = 'all'; S.page = Math.floor(Q.findIndex(x => x.q === S.q) / 10); location.hash = 'list'; });
  main.querySelectorAll('.bar button').forEach(b => b.onclick = () => location.hash = 'scene');
  fan();
}
/* 세 기한의 핵심 확률 넷. 오르는 일은 빨강, 내리는 일은 파랑 */
const three = () => `<table class="tri"><thead><tr><th></th>${HS.map(h => `<th>${H[h]}</th>`).join('')}</tr></thead><tbody>${[['spx_up', '그날 올라 있음'], [0, '그 안에 한 번이라도'], ['spx_ath', '새 최고를 씀'], ['spx_newlow', '최근 저점을 깸'], ['semi_dd20', '반도체 20% 하락']].map(([q, n]) => { if (!q) return `<tr class="gr"><th colspan="4">${n}</th></tr>`; const x = Q.find(x => x.q === q); return x ? `<tr class="${x.tone}"><th>${n}</th>${HS.map(h => `<td>${x.by[h] ? pct(x.by[h].p) : ''}</td>`).join('')}</tr>` : ''; }).join('')}</tbody></table>`;
const bar = () => `<div class="bar">${I.scenarios.map((s, i, a) => `<button class="${s.tone}" style="flex:${Math.max(s.p, .2)} 1 0"><b>${whole(a.map(x => x.p))[i]}%</b><i>${esc(s.name)}</i></button>`).join('')}</div>`;

/* 앞날의 폭: 지난 반년의 종가 + 앞으로 126거래일의 분위수 */
function fan() {
  const el = $('#plot'); if (!el) return;
  const W = el.clientWidth, Hh = el.clientHeight, past = D.spx.filter(x => x[0] <= I.asof).slice(-110), F = I.fan, after = D.spx.filter(x => x[0] > I.asof);
  const small = W < 560, L = small ? 4 : 50, R = small ? 4 : 176, T = 26, B = small ? 28 : 96, P = past.length - 1, N = 126, x0 = L + (W - L - R) * (small ? .3 : .34);
  const X = n => n < 0 ? x0 + n * (x0 - L) / P : x0 + n * (W - R - x0) / N;
  const all = [...past.map(p => p[1]), ...F.map(f => f[1]), ...F.map(f => f[5])], lo = Math.min(...all) * .995, hi = Math.max(...all) * 1.005, Y = v => T + (hi - v) * (Hh - T - B) / (hi - lo);
  const line = (a, m = 'M') => a.map(([x, y], i) => (i ? 'L' : m) + x.toFixed(1) + ' ' + y.toFixed(1)).join('');
  const band = (a, b) => line(F.map(f => [X(f[0]), Y(f[a])])) + line(F.slice().reverse().map(f => [X(f[0]), Y(f[b])]), 'L') + 'Z';
  const it = (q, h) => I.items.find(i => i.q === q && i.h === h), sess = d => { let n = 0; const e = new Date(d + 'T00:00Z'); for (let t = new Date(I.asof + 'T00:00Z'); t < e;) { t.setUTCDate(t.getUTCDate() + 1); n += t.getUTCDay() % 6 > 0; } return Math.round(n * 126 / 130); };
  let s = '';
  HS.forEach(h => { const n = { '1m': 21, '3m': 63, '6m': 126 }[h], i = it('spx_up', h); s += `<line x1="${X(n)}" x2="${X(n)}" y1="${T}" y2="${Hh - B}" stroke="var(--line)"/>`; if (i) s += `<text x="${X(n) - 6}" y="16" text-anchor="end" class="hd">${H[h]}${small ? '' : ' 뒤'}</text>`; });
  if (!small) for (let v = Math.ceil(lo / 500) * 500; v < hi; v += 500) if (Y(v) < Hh - B - 4 && Y(v) > T + 4) s += `<line x1="${L}" x2="${W - R}" y1="${Y(v)}" y2="${Y(v)}" stroke="var(--line)" stroke-width=".7"/><text x="0" y="${Y(v) + 5}">${num(v)}</text>`;
  s += `<path d="${band(1, 5)}" fill="var(--fan)" opacity=".16"/><path d="${band(2, 4)}" fill="var(--fan)" opacity=".28"/><path d="${line(F.map(f => [X(f[0]), Y(f[3])]))}" fill="none" stroke="var(--fan)" stroke-width="2" stroke-dasharray="2 5" stroke-linecap="round"/>`;
  const lv = [['spx_ath', '새 최고', 'up'], ['spx_newlow', '최근 저점', 'dn'], ['spx_dd10', '10% 하락', 'dn']].map(([q, n, c]) => ({ i: it(q, '6m'), n, c })).filter(a => a.i);
  let ys = lv.map(a => ({ ...a, y: Y(a.i.resolve.level) })).sort((a, b) => a.y - b.y), last = -99;
  for (const a of ys) { s += `<line x1="${x0}" x2="${W - R}" y1="${a.y}" y2="${a.y}" stroke="var(--${a.c})" stroke-width="1.5"/>`; const y = Math.max(a.y, last + 40); last = y; if (!small) s += `<text x="${W - R + 10}" y="${y - 2}" class="${a.c}">${a.n} ${num(a.i.resolve.level)}</text><text x="${W - R + 10}" y="${y + 16}">6개월 안에 ${pct(a.i.p)}</text>`; else s += `<text x="${x0 + 6}" y="${a.y - 5}" class="${a.c}">${a.n} ${pct(a.i.p)}</text>`; }
  s += `<path d="${line(past.map((p, i) => [X(i - P), Y(p[1])]))}" fill="none" stroke="var(--ink)" stroke-width="2" stroke-linejoin="round"/>`;
  if (after.length) s += `<path d="${line([past[P], ...after].map((p, i) => [X(i), Y(p[1])]))}" fill="none" stroke="var(--ink)" stroke-width="2.5"/>`;
  s += `<circle cx="${x0}" cy="${Y(past[P][1])}" r="5" fill="var(--ink)" stroke="var(--bg)" stroke-width="2"/><text x="${x0 + 10}" y="${Y(past[P][1]) + 24}" class="hd halo">${short(I.asof)} ${num(past[P][1])}</text>`;
  if (!small) {      // 오른쪽부터 놓고, 빈 줄이 나올 때까지 내려서, 세로선이 남의 글자를 가르지 않게 한다. 자리가 모자라면 앞 일정에 가장 바짝 붙은 것을 하나씩 뺀다
    const place = L => {
      const free = [W, W, W, W]; let right = W, o = '';
      for (const c of [...L].reverse()) {
        const x = X(sess(c.d)), t = short(c.d) + ' ' + c.name.split('·')[0].replace('12월 ', '').replace(' 실적 주간', '').replace(' 실적', ''), w = 9 + t.length * 11, edge = x + w > W - R + 20;
        let r = edge || x + w < right ? 0 : free.findIndex((f, k) => k && x + w < f), left = edge; if (r < 0) { if (c !== L[0]) return; r = 0; left = true; }
        free[r] = right = left ? x - w : x; o += `<path d="M${x} ${Hh - B}V${Hh - B + 20 + r * 22}" stroke="var(--line)"/><circle cx="${x}" cy="${Hh - B}" r="4" fill="var(--fan)"/><text x="${x + (left ? -5 : 5)}" y="${Hh - B + 22 + r * 22}"${left ? ' text-anchor="end"' : ''}>${esc(t)}</text>`;
      }
      return o;
    };
    let C = (I.calendar || []).filter(c => c.impact >= 5 && X(sess(c.d)) <= W - R), o;
    while ((o = place(C)) == null) { const g = C.map((c, k) => k ? sess(c.d) - sess(C[k - 1].d) : 999); C.splice(g.indexOf(Math.min(...g)), 1); }
    s += o;
  }
  s += `<line id="cx" y1="${T}" y2="${Hh - B}" stroke="var(--ink)" visibility="hidden"/>`;
  el.innerHTML = `<svg viewBox="0 0 ${W} ${Hh}" role="img" aria-label="S&P 500 지난 종가와 앞으로 6개월의 폭. 6개월 뒤 열에 아홉은 ${num(F.at(-1)[1])}에서 ${num(F.at(-1)[5])} 사이.">${s}</svg>`;
  const svg = el.firstChild, cx = svg.querySelector('#cx');
  svg.onpointermove = ev => {
    const r = svg.getBoundingClientRect(), x = ev.clientX - r.left; if (x < L || x > W - R) return svg.onpointerleave();
    let t; if (x <= x0) { const i = Math.round((x - L) / (x0 - L) * P); t = `${md(past[i][0])}\n${num(past[i][1])}`; } else { const n = (x - x0) / (W - R - x0) * N, j = Math.max(1, F.findIndex(f => f[0] >= n)), a = F[j - 1], b = F[j], k = (n - a[0]) / (b[0] - a[0]), v = i => num(a[i] + (b[i] - a[i]) * k); t = `${Math.max(1, Math.round(n / 5))}주 뒤\n열에 아홉  ${v(1)} ~ ${v(5)}\n절반  ${v(2)} ~ ${v(4)}\n가운데  ${v(3)}`; }
    cx.setAttribute('x1', x); cx.setAttribute('x2', x); cx.setAttribute('visibility', 'visible'); show(t, ev);
  };
  svg.onpointerleave = () => { cx.setAttribute('visibility', 'hidden'); tip.hidden = true; };
}
function show(t, ev) { tip.textContent = t; tip.hidden = false; const w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.min(innerWidth - w - 8, ev.clientX + 16) + 'px'; tip.style.top = Math.max(8, ev.clientY - h - 14) + 'px'; }

/* ── 예보 ── */
const FILT = [['all', '전체', () => 1], ['bad', '위험', x => x.tone === 'bad'], ['good', '좋은 일', x => x.tone === 'good'], ['ev', '정해진 사건', x => x.ev]];
function vList() {
  const rows = Q.filter(FILT.find(f => f[0] === S.f)[2]), per = 10, np = Math.ceil(rows.length / per); S.page = Math.min(Math.max(S.page, 0), np - 1);
  const seen = rows.slice(S.page * per, S.page * per + per), col = HA.filter(h => seen.some(x => x.by[h]));      // 묻지 않은 기한의 칸은 만들지 않는다
  const cur = Q.find(x => x.q === S.q) || rows[0]; S.q = cur.q; if (!cur.by[S.h]) S.h = HA.find(h => cur.by[h]);
  main.innerHTML = `<div class="split"><section class="body" style="--n:${col.length}"><div class="tabs" role="tablist">${FILT.map(([k, n, f]) => `<button role="tab" data-f="${k}" aria-selected="${k === S.f}">${n}<small>${Q.filter(f).length}</small></button>`).join('')}</div>
  <div class="q cols"><span>100점</span><span>무슨 일</span>${col.map(h => `<span>${HL[h]}</span>`).join('')}</div>
  <div class="qs" style="grid-template-rows:repeat(${per},minmax(54px,1fr))">${seen.map(x => `<button class="q ${x.tone}" data-q="${x.q}" aria-current="${x === cur}"><span class="s">${Math.round(x.score)}</span><span class="t">${esc(x.short)}<small>${TONE[x.tone]}</small></span>${col.map(h => cell(x.by[h])).join('')}</button>`).join('')}</div>
  <div class="pn">${np > 1 ? Array.from({ length: np }, (_, i) => `<button data-p="${i}" aria-current="${i === S.page}" aria-label="${i + 1}쪽">${i + 1}</button>`).join('') : ''}</div></section>${detail(cur)}</div>`;
  const on = (s, f) => main.querySelectorAll(s).forEach(b => b.onclick = () => { f(b.dataset); vList(); });
  on('[data-f]', d => { S.f = d.f; S.page = 0; S.q = null; }); on('.qs [data-q]', d => { S.q = d.q; }); on('[data-p]', d => { S.page = +d.p; S.q = null; S.q = Q.filter(FILT.find(f => f[0] === S.f)[2])[S.page * per].q; }); on('[data-h]', d => { S.h = d.h; });
}
function detail(x) {
  const i = x.by[S.h], st = i.state, r = i.resolve;
  const way = r.how || (r.b ? '배당을 넣은 수익률을 기한의 종가로 견줌' : r.kind.startsWith('touch') ? '기한까지 하루라도 종가가 닿으면 맞음' : '기한 날의 종가로 가름');
  const base = i.base != null ? `아무 때나 물으면 ${pct(i.base)}` : i.by.market != null ? `시장은 ${pct(i.by.market)}` : '견줄 과거 빈도 없음';
  return `<aside class="side pick ${x.tone}"><h2>${esc(i.title)}</h2>${x.ev ? '' : `<div class="hs">${HA.map(h => x.by[h] ? `<button data-h="${h}" aria-pressed="${h === S.h}">${HL[h]}</button>` : '').join('')}</div>`}
  <div class="big"><b>${pct(i.p)}</b><span>${base}<br>중요도 ${Math.round(i.score)}점 = ${i.parts.map((x, k) => `${['영향', '확률', i.base == null ? '견줄 평소가 없어' : '평소와 다른 정도'][k]} ${Math.round(x[1])}/${x[2]}`).join(' + ')}</span></div>
  ${i.done ? `<p class="done">${i.done.hit ? '일어남' : '일어나지 않음'} · ${md(i.done.at)}</p>` : ''}
  ${seats(i)}
  <dl><div class="do"><dt>준비할 것</dt><dd>${esc(i.prepare)}</dd></div><div><dt>이렇게 보는 까닭</dt><dd>${esc(i.why)}</dd></div><div><dt>예보를 바꿀 신호</dt><dd>${esc(i.flip)}</dd></div>
  <div><dt>채점</dt><dd>${md(i.due)}. ${esc(way)}${st?.gap != null ? `. 지금 ${num(st.now)}, ${Math.abs(st.gap)}${r.s === '^TNX' ? '%p' : '%'} 남음` : ''}</dd></div></dl></aside>`;
}
/* 누가 몇 %라고 했나. 기자 여덟은 한 줄에 점으로, 나머지는 한 줄에 하나씩 */
function seats(i) {
  const pr = Object.entries(i.by).filter(([k]) => D.seats[k]?.press).sort((a, b) => a[1] - b[1]), L = Object.entries(i.by).filter(([k]) => !D.seats[k]?.press && (k !== 'avg' || pr.length > 1)).sort((a, b) => a[1] - b[1]); if (L.length + pr.length < 2) return '';
  const rows = [...L.map(([k, p]) => ({ n: D.seats[k]?.label || k, d: [[k, p]], t: pct(p) })), ...(pr.length ? [{ n: `기자 ${pr.length}명`, d: pr, t: `${Math.round(pr[0][1] * 100)}~${pct(pr.at(-1)[1])}`, press: 1 }] : [])], h = rows.length * 27 + 6, x = p => 178 + p * 250;
  return `<svg class="seats" viewBox="0 0 500 ${h}" role="img" aria-label="예보자마다 매긴 확률"><line x1="${x(i.p)}" x2="${x(i.p)}" y1="0" y2="${h}" stroke="var(--c)" stroke-width="2"/>${rows.map((q, n) => { const y = n * 27 + 16; return `<line x1="${x(0)}" x2="${x(1)}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="0" y="${y + 5}" style="font-size:15px">${esc(q.n)}</text>${q.d.map(([k, p]) => `<circle cx="${x(p)}" cy="${y}" r="6" fill="var(--ink)" ${q.press ? 'opacity=".45"' : ''} stroke="var(--panel)" stroke-width="${q.press ? 1 : 2}"><title>${esc(D.seats[k]?.label || k)} ${pct(p)}</title></circle>`).join('')}<text x="500" y="${y + 5}" text-anchor="end" class="hd" style="font-size:15px">${q.t}</text>`; }).join('')}</svg>${pr.length ? `<p class="sub">${i.desk ? `데스크는 ${esc(D.seats[i.desk.lead]?.label)} 기자를 더 믿었습니다. ${esc(i.desk.why)}` : `가장 높게 본 기자는 ${esc(D.seats[pr.at(-1)[0]].label)}, 가장 낮게 본 기자는 ${esc(D.seats[pr[0][0]].label)}입니다.`}</p>` : ''}`;
}

/* ── 업종 ── */
function vSector() {
  const mx = Math.max(.5, ...I.sectors.map(s => s.p_drop));
  const th = k => (I.themes?.[k] || []).map(t => `<article><div>${esc(t.name)}<b>${t.score}</b></div><p>${esc(t.why)}</p><p class="sub">볼 것: ${esc(t.check)}</p></article>`).join('');
  main.innerHTML = `<div class="split"><section class="sec"><div class="head"><h2>업종 순위</h2><span class="sub">${md(I.sectors[0].due)}까지 석 달</span></div><table><thead><tr><th>점수</th><th>업종</th><th>시장보다 더 벌 확률</th><th>15% 빠질 확률</th></tr></thead><tbody>${I.sectors.map(s => { const d = (s.p_beat - .5) * 100 * 2.5, w = Math.min(50, Math.abs(d)); return `<tr><td>${Math.round(s.score)}</td><td><b>${esc(s.name)}</b><small>${s.s}</small></td><td><span class="m mid ${d >= 0 ? 'good' : 'bad'}"><u><i style="width:${w}%;left:${d >= 0 ? 50 : 50 - w}%"></i></u><em>${pct(s.p_beat)}</em></span></td><td><span class="m bad"><u><i style="left:0;width:${s.p_drop / mx * 100}%"></i></u><em>${pct(s.p_drop)}</em></span></td></tr>`; }).join('')}</tbody></table></section>
  <aside class="side"><div class="th good"><h2>좋아 보이는 것</h2>${th('good')}</div><div class="th bad"><h2>위험해 보이는 것</h2>${th('bad')}</div></aside></div>`;
}

/* ── 시나리오 ── */
function way(s) {
  if (!s.way?.length) return '';
  const lv = ['spx_ath', 'spx_newlow', 'spx_dd10'].map(q => I.items.find(i => i.q === q && i.h === '6m')?.resolve.level).filter(Boolean), v = [...lv, ...I.scenarios.flatMap(x => (x.way || []).map(p => p[1]))];
  const lo = Math.min(...v) * .99, hi = Math.max(...v) * 1.01, X = n => 4 + n / s.way.at(-1)[0] * 236, Y = p => 8 + (hi - p) / (hi - lo) * 144, e = s.way.at(-1);
  return `<svg class="way" viewBox="0 0 300 160" role="img" aria-label="${esc(s.name)}, 6개월 뒤 가운데 ${num(e[1])}">${lv.map((l, i) => `<line x1="4" x2="240" y1="${Y(l)}" y2="${Y(l)}" stroke="var(--${i ? 'dn' : 'up'})" opacity=".45"/>`).join('')}<path d="${s.way.map((p, i) => (i ? 'L' : 'M') + X(p[0]).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('')}" fill="none" stroke="var(--ink)" stroke-width="2.5" stroke-linejoin="round"/><circle cx="${X(e[0])}" cy="${Y(e[1])}" r="5" fill="var(--ink)"/><text x="250" y="${Y(e[1]) + 5}" class="hd" style="font-size:16px">${num(e[1])}</text></svg>`;
}
function vScene() {
  main.innerHTML = `<div class="scene"><div class="head"><h2>6개월 뒤, 네 갈래 가운데 하나</h2><span class="sub">확률을 모두 더하면 100%. 선은 과거에 그 갈래로 간 때의 가운데 길</span></div><div class="four">${I.scenarios.map((s, i, a) => `<section class="${s.tone}"><h2>${esc(s.name)}</h2><p class="big"><b>${whole(a.map(x => x.p))[i]}%</b></p>${way(s)}<p class="rule">${esc(s.rule)}</p><p>${esc(s.look)}</p><dl><div><dt>할 일</dt><dd>${esc(s.good)}</dd></div><div><dt>조심할 것</dt><dd>${esc(s.risk)}</dd></div><div><dt>첫 신호</dt><dd>${esc(s.sign)}</dd></div></dl></section>`).join('')}</div></div>`;
}

/* ── 달력 ── */
function vCal() {
  const t = new Date().toISOString().slice(0, 10);
  main.innerHTML = `<div class="cal"><div class="head"><h2>주요 시장 일정</h2><span class="sub">점이 많을수록 시장을 크게 움직입니다. 미국 날짜이고, 밤에 나오는 소식은 한국에서 다음 날 새벽일 수 있습니다</span></div>${(I.caution || []).some(c => c.d >= t) ? `<div class="warn"><h3>이번 주<br>조심할 것</h3>${I.caution.filter(c => c.d >= t).map(c => `<p><time>${short(c.d)}</time><b>${esc(c.what)}</b>${(I.calendar || []).some(x => x.d === c.d) ? '' : `<br>${esc(c.why)}`}</p>`).join('')}</div>` : ''}<ol>${(I.calendar || []).map(c => `<li class="${c.d < t ? 'past' : ''}"><time datetime="${c.d}">${c.when ? esc(c.when) : short(c.d)}</time><div><b>${esc(c.name)}</b><p>${esc(c.watch)}</p></div><span class="dots" role="img" aria-label="영향 ${c.impact}/5">${[1, 2, 3, 4, 5].map(n => `<i class="${n <= c.impact ? 'on' : ''}"></i>`).join('')}</span></li>`).join('')}</ol></div>`;
}

/* ── 성적 ── */
function vScore() {
  const r = D.record, first = I.items.filter(i => !i.done).map(i => i.due).sort()[0], pf = D.proof || {}, w = D.weights, f1 = x => x.toFixed(3);
  const seat = fam => Object.entries(w[fam] || {}).filter(([k]) => fam !== 'event' || k !== 'climo').sort((a, b) => b[1] - a[1]).map(([k, v], j, a) => `<div class="m flat"><span class="nf">${esc(D.seats[k]?.label || k)}</span><u><i style="left:0;width:${v * 100}%;background:var(--fan)"></i></u><em>${whole(a.map(x => x[1]))[j]}%</em></div>`).join('');
  main.innerHTML = `<div class="rec"><section>${r.n ? `<h2>낸 예보의 성적</h2><p class="big"><b>${r.n}</b><span>건 채점<br>${D.history.reduce((a, h) => a + h.n, 0)}건을 냈습니다</span></p>` : `<h2>아직 채점 전입니다</h2>`}
  ${r.n ? `<p>브라이어 점수 ${f1(r.brier)}${r.brier_base != null ? `. 같은 질문에서 과거에 일어난 비율은 ${f1(r.brier_base)}, 이 예보는 ${f1(r.brier_same)}` : ''}. 낮을수록 잘 맞힌 것입니다.</p><ul>${r.last.slice(0, 8).map(x => `<li>${pct(x.p)}로 본 일이 ${x.hit ? '일어남' : '일어나지 않음'}<br><small>${esc(I.items.find(i => i.id === x.id)?.title || x.q)}</small></li>`).join('')}</ul>` : `<p>물음 ${Q.length}개를 기한마다 나눠 ${D.history.reduce((a, h) => a + h.n, 0)}건을 냈고 첫 채점은 ${md(first)}입니다. 그때까지 잘 맞는다고 말할 근거는 없습니다.</p>`}
  <article><h3>낸 예보는 고치지 않습니다</h3><p>생각이 바뀌면 새 예보를 내고, 옛 예보도 그대로 채점합니다.</p></article><article><h3>견주는 상대는 과거에 실제로 일어난 비율</h3><p>1985년부터 아무 날에나 물었을 때 그 일이 일어난 비율입니다. 이보다 못 맞히면 이 예보는 쓸모가 없습니다.</p></article><article><h3>데스크도 채점받습니다</h3><p>${(() => { const a = (r.seats || []).find(x => x.id === 'avg'); return a ? `여덟 기자의 평균은 ${f1(a.brier)}, 같은 질문에서 데스크는 ${f1(a.mix)}입니다.` : '상대는 여덟 기자의 확률을 그냥 평균 낸 값입니다. 26호 뒤에도 그보다 못하면 데스크의 확률을 버리고 평균을 씁니다.'; })()}</p></article><p class="sub">자료: ${(I.sources || []).map(s => `<a href="${esc(s.url)}">${esc(s.name)}</a>`).join(', ')}</p></section>
  <section><h2>과거로 해 본 시험</h2>${(pf.lines || ['시험을 마치면 여기에 결과를 적습니다.']).map(t => `<p>${esc(t)}</p>`).join('')}${(pf.rows || []).length ? `${pf.rows.map(x => `<article><h3>${esc(x.name)}</h3><p>${esc(x.text)}</p></article>`).join('')}` : ''}<h2>조심해서 볼 점</h2><ul>${(I.flaws || []).map(t => `<li>${esc(t)}</li>`).join('')}</ul></section>
  <section><h2>최종 확률에 반영한 비율</h2><p>예보자마다 확률을 따로 냅니다. 채점이 쌓이면 잘 맞힌 쪽의 비율이 커지고 못 맞힌 쪽은 줄어듭니다.</p><div><h3>그 안에 한 번이라도 닿을까</h3>${seat('touch')}</div><div><h3>마지막 날에 어디 있을까</h3>${seat('end')}</div><div><h3>정해진 사건</h3>${seat('event')}</div></section></div>`;
}

const V = { now: vNow, list: vList, sector: vSector, scene: vScene, cal: vCal, score: vScore };
function go() {
  const k = location.hash.slice(1) in V ? location.hash.slice(1) : 'now'; tip.hidden = true;
  document.querySelectorAll('nav a').forEach(a => a.hash === '#' + k ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  V[k](); if (innerWidth <= 1100) scrollTo(0, 0);
}
addEventListener('hashchange', go);
let rt; addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(fan, 120); });
fetch('data.json', { cache: 'no-cache' }).then(r => { if (!r.ok) throw r; return r.json(); }).then(d => {
  D = d; I = d.issue; Q = group(I.items); $('#asof').textContent = `${md(I.asof)} 종가로 낸 예보`; go();
}).catch(e => { console.error(e); main.innerHTML = '<p class="load">예보를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>'; });
