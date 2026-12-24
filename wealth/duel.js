/* 자산관리사 내 계좌 탭 — 추천 포트와 내 계좌 수익률 비교(석스님 12/23). 자료는 서버 core/wealth/duel.py → 장부 거울 perf.duel.
   이 파일에 종목·숫자를 적지 않는다. 계산(고르기·모으기·기간·낙폭)은 순수 함수로, 시험은 core/wealth/test_duel.mjs. 줄 중간 // 주석 금지. */
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const OFF = 'data-textfit="off"';
const pc = (x, d = 1) => { const r = +Math.abs(x).toFixed(d); return `${r === 0 ? '' : x > 0 ? '+' : '−'}${r.toFixed(d)}%`; };
const pp = (x, d = 1) => `${Math.abs(x).toFixed(d)}%p`;
/* 화면에 적힌 두 숫자를 그대로 뺀 차이 */
const seen = (a, b) => +(+a.toFixed(1) - +b.toFixed(1)).toFixed(1);
const even = (x) => Math.abs(x) < 0.05;
const cls = (x) => (+x.toFixed(1) > 0 ? 'td-up' : +x.toFixed(1) < 0 ? 'td-dn' : '');
const md = (d) => `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일`;
/* 받침에 따라 토씨 고르기 — 영문·숫자로 끝나면 받침 없음으로 */
/** 받침이 있으면 a, 없으면 b — 숫자(영·일·삼·육·칠·팔)와 영문 약자(엘·엠·엔·알)도 읽는 소리대로 */
export const josa = (w, a, b) => { const t = String(w).replace(/[^가-힣A-Za-z0-9]+$/, '').slice(-1), c = t.charCodeAt(0); return `${w}${(c >= 0xac00 && c <= 0xd7a3 ? (c - 0xac00) % 28 : /[013678LMNR]/.test(t)) ? a : b}`; };

export const ENOUGH = 63;
export const PERIODS = [['all', '처음부터', 0], ['1w', '1주', 5], ['1m', '1달', 21], ['3m', '3달', 63]];
const KEY = 'wealth.duel.v2';

/** 계좌 여럿을 한 덩어리로 — 날마다 번 돈의 합 ÷ 들고 있던 값의 합 */
export function merge(accs) {
  const n = Math.min(...accs.map((a) => a.pnl.length)), sum = (k, i) => accs.reduce((s, a) => s + a[k][i], 0);
  const held = (i) => sum('base', i) + Math.max(0, accs.reduce((s, a) => s + (a.flow?.[i] || 0), 0));
  const step = (k) => Array.from({ length: n }, (_, i) => { const b = held(i); return b > 0 ? (sum('pnl', i) + (k ? sum(k, i) : 0)) / b : 0; });
  const by = {};
  for (const a of accs) for (const [t, v] of Object.entries(a.by || {})) { by[t] ||= Array(n).fill(0); for (let i = 0; i < n; i++) { const b = held(i); if (b > 0) by[t][i] += (v[i] || 0) / b; } }
  const first = Array.from({ length: n }, (_, i) => held(i) > 0).indexOf(true);
  return { i0: 0, first: Math.max(0, first), r: step(), lo: step('lo'), hi: step('hi'), by };
}
/** 추천 포트·지수 → 날마다 수익률 */
export const steps = (s) => ({ i0: s.i0, r: s.v.slice(1).map((x, i) => x / s.v[i] - 1), by: s.by || {}, chg: s.chg });
/** [a, b] 칸의 누적선(%)·낙폭·종목별 보탠 몫 */
export function run(s, a, b, k = 'r') {
  let c = 1, top = 1, dd = 0; const line = [0], by = {};
  for (let i = a - s.i0; i < b - s.i0; i++) {
    for (const [t, v] of Object.entries(s.by || {})) by[t] = (by[t] || 0) + c * (v[i] || 0) * 100;
    c *= 1 + (s[k]?.[i] ?? 0); top = Math.max(top, c); dd = Math.min(dd, c / top - 1); line.push((c - 1) * 100);
  }
  return { line, pct: (c - 1) * 100, dd: dd * 100, by };
}
export const isReady = (doc, key) => { const n = PERIODS.find((p) => p[0] === key)?.[2]; return !n || arr(doc?.days).length - 1 >= n; };
/** 기록이 ENOUGH 거래일 쌓이는 날 — 앞으로 열리는 날(doc.ahead, 서버가 휴장일 표로 셈)에서 고름 */
function ripeOn(doc, from) {
  const d = [...doc.days, ...arr(doc.ahead)][from + ENOUGH]; if (!d) return '';
  const y = d.slice(0, 4) - doc.days.at(-1).slice(0, 4); return `${y === 1 ? '내년 ' : y > 1 ? `${d.slice(0, 4)}년 ` : ''}${md(d)}`;
}
/** 고른 것 → 화면에 그릴 것 전부. st = {ports, accs, bench, per, split, focus} */
export function build(doc, st, nameOf = (x) => x) {
  const A = st.accs.map((i) => doc.acc.find((a) => a.id === i)).filter((a) => a?.pnl.length);
  if (!A.length) return null;
  const P = doc.ports.filter((p) => st.ports.includes(p.id)), B = st.bench ? doc.bench : [];
  const me = merge(A), all = [...P, ...B].map((p) => ({ ...p, s: steps(p) }));
  const end = Math.min(me.r.length, ...all.map((p) => p.i0 + p.s.r.length));
  const from0 = Math.max(me.first, ...P.map((p) => p.i0)), n = PERIODS.find((p) => p[0] === st.per)?.[2] || 0;
  const start = Math.max(from0, n ? end - n : 0);
  if (end <= start) return null;
  const m = run(me, start, end), lo = run(me, start, end, 'lo'), hi = run(me, start, end, 'hi');
  const rows = [{ id: 'me', kind: 'me', name: A.length === 1 ? nameOf(A[0].id) : A.length === doc.acc.length && !arr(doc.bad).length ? '내 계좌 전체' : `내 계좌 ${A.length}개`, ...m, lo: lo.line, hi: hi.line }];
  for (const p of all) rows.push({ id: p.id, kind: doc.bench.some((b) => b.id === p.id) ? 'bench' : 'port', name: p.name, ...run(p.s, start, end), chg: arr(p.chg) });
  for (const r of rows) r.gap = seen(r.pct, m.pct);
  return { days: doc.days.slice(start, end + 1), n: end - start, rows, me: rows[0], ports: rows.filter((r) => r.kind === 'port'), total: end - from0, ripe: ripeOn(doc, from0), unsure: [lo.pct - m.pct, hi.pct - m.pct] };
}
/** 추천을 따를 만한가 — 셋이 다 맞아야 근거가 된다. v는 늘 '처음부터'로 만든 것(짧은 기간 성적에 긴 기록 도장을 찍지 않게) */
export function follow(v, p) {
  const win = p.pct > v.me.pct + v.unsure[1], close = !win && p.pct > v.me.pct, calm = p.dd >= v.me.dd - 0.05, long = v.n >= ENOUGH;
  return { win, calm, long, ok: win && calm && long, L: [
    [win, close ? '앞서지만 매도 가격을 몰라 불확실' : '내 계좌보다 더 벌었나', even(p.gap) ? '거의 같음' : `${pp(p.gap)} ${p.gap > 0 ? '더' : '덜'} 벌었음`],
    [calm, '떨어질 때 덜 떨어졌나', `추천 ${pc(p.dd)}, 내 계좌 ${pc(v.me.dd)}`],
    [long, '기록이 석 달 쌓였나', `${ENOUGH}거래일 가운데 ${Math.min(v.n, ENOUGH)}거래일`]] };
}
/** 고른 추천 하나와 내 계좌 — 큰 답 한 줄과, 그래서 지금 바꿀지 한 줄. v0는 늘 '처음부터' */
export function headline(v, p, v0 = v) {
  if (!p) return ['비교할 추천 포트가 없습니다.', ''];
  const who = v.me.name.replace('내 계좌', '내\u00a0계좌'), tie = even(p.gap) || (p.gap > Math.min(0, v.unsure[0]) && p.gap < Math.max(0, v.unsure[1]));
  const f = follow(v0, v0.ports.find((x) => x.id === p.id) || p), P = `추천 ${p.name}`;
  const fact = tie ? `${josa(P, '과', '와')} ${josa(who, '은', '는')} ${even(p.gap) ? '거의 똑같이 벌었습니다.' : '어느 쪽이 더 벌었는지 아직 가릴 수 없습니다.'}`
    : p.gap > 0 ? `${josa(P, '이', '가')} ${who}보다 ${pp(p.gap)} 더 벌었습니다.` : `${josa(who, '이', '가')} ${P}보다 ${pp(p.gap)} 더 벌었습니다.`;
  const ix = v.rows.filter((x) => x.kind === 'bench'), one = !ix.length ? '' : ix.every((x) => x.gap > 0) ? '덜' : ix.every((x) => x.gap < 0) ? '더' : '';
  const idx = one ? `${josa(who, '은', '는')} ${ix.map((x) => `${x.name}보다 ${pp(x.gap)}`).join(', ')} ${one} 벌었습니다.` : '';
  if (f.ok) return [`${josa(P, '은', '는')} 따라 볼 근거가 있습니다.`, `${fact} ${idx}`.trim()];
  const h = tie ? (even(p.gap) ? `${josa(P, '은', '는')} ${josa(who, '과', '와')} 거의 똑같이 벌었습니다.` : `${josa(P, '과', '와')} ${who} 가운데 어느 쪽이 더 벌었는지 아직 가릴 수 없습니다.`)
    : p.gap > 0 ? `${josa(P, '이', '가')} ${josa(who, '을', '를')} ${pp(p.gap)} 앞섰지만, 아직 바꿀 때는 아닙니다.` : `${josa(P, '은', '는')} ${who}보다 ${pp(p.gap)} 덜 벌었습니다. 바꿀 이유가 없습니다.`;
  const why = f.long ? (p.gap > 0 && !tie && !f.calm ? '떨어질 때는 더 크게 떨어졌습니다. ' : '') : `${v0.n}거래일 기록이라 운일 수 있습니다. ${ENOUGH}거래일이 쌓이는 ${v0.ripe ? `${v0.ripe}에` : '때'} 판단할 수 있습니다. `;
  return [h, `${why}${idx}`.trim()];
}
export function defaults(doc) { return { ports: doc.ports.map((p) => p.id), accs: doc.acc.filter((a) => a.pnl.length).map((a) => a.id), bench: true, per: 'all', focus: null }; }
export function restore(doc, s) {
  const d = defaults(doc); if (!s || typeof s !== 'object') return d;
  const x = arr(s.accs).filter((i) => d.accs.includes(i));
  return { ...d, accs: x.length ? x : d.accs, per: s.per && isReady(doc, '1m') && isReady(doc, s.per) ? s.per : 'all', focus: d.ports.includes(s.focus) ? s.focus : null, seen: s.seen || null, chg: 0 };
}
/** 어느 추천을 먼저 볼까 — 방금 바뀌어 아직 안 본 추천, 없으면 지난번에 본 추천. 많이 번 추천을 골라 주지 않는다 */
export const hotKey = (doc) => { const c = arr(doc.next).find((x) => waiting(doc, x)); return c ? `${c.id}|${c.at}` : null; };
export function pick(doc, st, v) {
  const k = hotKey(doc), id = k && st.seen !== k ? k.split('|')[0] : st.focus || arr(doc.next)[0]?.id;
  return v && (v.ports.find((p) => p.id === id) || v.ports.find((p) => p.id === 'all') || v.ports[0]);
}
/** 차이가 어디서 났나 — 종목마다 (추천에서 번 몫 − 내 계좌에서 번 몫). 다 더하면 두 수익률의 차이 */
export function gapBy(me, p) {
  const keys = [...new Set([...Object.keys(me.by), ...Object.keys(p.by)])].filter((k) => k !== '비용');
  const L = keys.map((k) => ({ k, d: (p.by[k] || 0) - (me.by[k] || 0), me: k in me.by, port: k in p.by }));
  const side = (g) => L.filter((x) => x.d * g >= 0.05).sort((a, b) => Math.abs(b.d) - Math.abs(a.d)).slice(0, 5);
  const up = side(1), dn = side(-1);
  return { up, dn, rest: p.pct - me.pct - [...up, ...dn].reduce((a, x) => a + x.d, 0) };
}

/* ------------------------------------------------------------------ 그리기 */
const REC = 'var(--d-rec)', ME = 'var(--gtext)';
/* 선은 둘만 — 고른 추천과 내 계좌. 사이를 칠해 벌어진 만큼이 보이게 */
function chart(v, p, W, H) {
  const nar = W < 560, fs = nar ? 14 : 16, L = nar ? 48 : 50, R = nar ? 92 : 112, T = 16, Bm = 30, n = v.n, me = v.me;
  const vals = [...me.line, ...p.line, ...me.lo, ...me.hi];
  let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals); const span = Math.max(hi - lo, 1), st = [0.5, 1, 2, 5, 10, 20, 50].find((s) => span / s <= 5) || 100;
  lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
  const x = (i) => L + (i / n) * (W - L - R), y = (q) => T + (1 - (q - lo) / (hi - lo)) * (H - T - Bm);
  const pts = (a) => a.map((q, i) => `${x(i).toFixed(1)},${y(q).toFixed(1)}`), poly = (a, b) => `${pts(a).join(' ')} ${pts(b).reverse().join(' ')}`;
  const grid = []; for (let g = lo; g <= hi + 1e-9; g += st) grid.push(+g.toFixed(2));
  const k = Math.max(1, Math.ceil(n / (nar ? 2 : 6))), xs = [...Array(n + 1).keys()].filter((i) => i === n || (i % k === 0 && n - i >= k * 0.7));
  const end = [{ r: me, c: ME, t: '내 계좌' }, { r: p, c: REC, t: p.name }].map((e) => ({ ...e, y: y(e.r.pct) })).sort((a, b) => a.y - b.y), need = fs * 2.7 - (end[1].y - end[0].y);
  if (need > 0) { end[0].y -= need / 2; end[1].y += need / 2; }
  const low = end[1].y + fs * 1.1 - (H - Bm); if (low > 0) { end[1].y -= low; end[0].y -= low; }
  const ln = (r, c) => `<polyline points="${pts(r.line).join(' ')}" fill="none" stroke="${c}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>`;
  const dots = arr(p.chg).map((d) => v.days.indexOf(d)).filter((i) => i > 0).map((i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(p.line[i]).toFixed(1)}" r="5.5" fill="var(--card)" stroke="${REC}" stroke-width="3"/>`).join('');
  return `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(`내 계좌 ${pc(me.pct)}, 추천 ${p.name} ${pc(p.pct)}`)}" font-size="${fs}">
    ${grid.map((g) => `<line x1="${L}" x2="${W - R}" y1="${y(g).toFixed(1)}" y2="${y(g).toFixed(1)}" stroke="var(--line)"${g === 0 ? ' stroke-width="2"' : ''}/><text x="${L - 8}" y="${(y(g) + 5).toFixed(1)}" text-anchor="end" font-size="14" fill="var(--sub)">${g === 0 ? '0' : pc(g, st < 1 ? 1 : 0)}</text>`).join('')}
    ${xs.map((i) => `<text x="${x(i).toFixed(1)}" y="${H - 8}" text-anchor="${i === 0 ? 'start' : 'middle'}" font-size="14" fill="var(--sub)">${+v.days[i].slice(5, 7)}/${+v.days[i].slice(8)}</text>`).join('')}
    <polygon points="${poly(p.line, me.line)}" fill="${p.gap >= 0 ? REC : ME}" opacity=".12"/>${v.unsure[1] - v.unsure[0] > 0.05 ? `<polygon points="${poly(me.hi, me.lo)}" fill="${ME}" opacity=".16"/>` : ''}
    ${ln(p, REC)}${ln(me, ME)}${dots}
    ${end.map((e) => `<text x="${W - R + 12}" y="${(e.y - 3).toFixed(1)}" fill="${e.c}" font-weight="700">${esc(e.t)}</text><text x="${W - R + 12}" y="${(e.y + fs * 1.15).toFixed(1)}" fill="${e.c}" font-size="${fs + 4}" font-weight="800">${pc(e.r.pct)}</text>`).join('')}
  </svg>`;
}
/* 가운데 선이 내 계좌. 오른쪽으로 뻗으면 그만큼 더 번 것 */
const mid = (d, M, c) => `<span class="du-mid"><i style="${d >= 0 ? 'left:50%' : `right:50%`};width:${(Math.abs(d) / M) * 50}%;background:${c}"></i></span>`;
const gapTitle = (v) => { const n = v.ports.length, up = v.ports.filter((p) => p.gap > 0 && p.gap >= v.unsure[1]).length; return up === n ? `추천 ${n}개 모두 내 계좌를 앞섰습니다` : up ? `추천 ${n}개 가운데 ${up}개가 내 계좌를 앞섰습니다` : '내 계좌를 확실히 앞선 추천은 없습니다'; };
function gaps(v, foc) {
  const L = v.rows.filter((r) => r.kind !== 'me').sort((a, b) => b.gap - a.gap), M = Math.max(0.5, ...L.map((r) => Math.abs(r.gap)));
  const cell = (r, on) => `<span class="du-nm"><b>${esc(r.name)}</b><small>${pc(r.pct)}</small></span>${mid(r.gap, M, r.kind === 'bench' ? 'var(--d-b1)' : on ? REC : 'var(--d-rec2)')}<span class="du-nm td-r"><b>${even(r.gap) ? '같음' : `${r.gap > 0 ? '+' : '−'}${pp(r.gap)}`}</b><small>낙폭 ${pc(r.dd)}</small></span>`;
  return `<div class="du-gap" ${OFF}><p class="du-ax2"><b>내 계좌 ${pc(v.me.pct)}</b><span>← 덜 벌었음</span><span>더 벌었음 →</span></p>
    ${L.map((r) => r.kind === 'bench' ? `<div class="du-ix">${cell(r)}</div>` : `<button type="button" data-df="${r.id}" aria-pressed="${r.id === foc.id}">${cell(r, r.id === foc.id)}</button>`).join('')}</div>`;
}
/** 종목 옆 표시 — 지금 내 계좌에 있는지는 「바뀐 추천」의 비중과 같은 보유 자료(weightOf)에서. 없으면 비교 기간의 손익 기록으로 */
export function holdTag(x, of) {
  const own = of ? of(x.k) >= 0.05 : x.me;
  if (x.port) return own ? '둘 다' : x.me ? '내 계좌는 팔았음' : x.d > 0 ? '추천에만' : '추천 손실';
  return !own ? '지금은 팔았음' : x.d < 0 ? '내 계좌에만' : '내 계좌 손실';
}
function whyHtml(v, p, nameK, of) {
  const g = gapBy(v.me, p), L = [...g.up.slice(0, 4), ...g.dn.slice(0, 3).reverse()], rest = p.pct - v.me.pct - L.reduce((a, x) => a + x.d, 0);
  const nm = (k) => { const m = /^(.*) \(([^)]*)\)$/.exec(nameK(k)); return m ? { n: m[1], c: m[2] } : { n: nameK(k) }; };
  const R = [...L.map((x) => ({ ...nm(x.k), d: x.d, t: holdTag(x, of) })), { n: '나머지 모두', d: rest, t: '비용 포함' }], M = Math.max(0.1, ...R.map((x) => Math.abs(x.d)));
  return `<div class="du-gap du-stk" ${OFF}><p class="du-ax2"><b></b><span>← 내 계좌가 더</span><span>추천이 더 →</span></p>${R.map((x) => `<div><span class="du-nm"><b>${esc(x.n)}</b><small>${x.c ? `${esc(x.c)} · ` : ''}${x.t}</small></span>${mid(x.d, M, x.d >= 0 ? REC : ME)}<b class="td-r">${pp(x.d)}</b></div>`).join('')}</div>`;
}
/** 「차이 난 이유」의 결론 — 차이를 가장 크게 만든 종목과, 추천을 앞선 계좌 수 */
export function whySay(v, p, nameK, A) {
  const me = v.me.name || '내 계좌', g = gapBy(v.me, p), T = (p.gap >= 0 ? g.up : g.dn).slice(0, 2), nm = (x) => nameK(x.k).replace(/ \([^)]*\)$/, ''), P = `추천 ${p.name}`;
  const h = !T.length || even(p.gap) ? `${josa(P, '과', '와')} ${me}의 수익률은 거의 같습니다.` : T.length === 2 ? `차이를 가장 크게 벌린 종목은 ${josa(nm(T[0]), '과', '와')} ${nm(T[1])}입니다.` : `차이를 가장 크게 벌린 종목은 ${nm(T[0])}입니다.`;
  const a = T.length && !even(p.gap) ? `${josa(p.gap >= 0 ? P : me, '이', '가')} ${T.map((x) => `${nm(x)}에서 ${pp(x.d)}`).join(', ')} 더 벌었습니다. ` : '', up = A.filter((x) => x.gap >= 0.05).length;
  const b = A.length < 2 ? '' : up === A.length ? `계좌 ${A.length}개 모두 ${josa(P, '을', '를')} 앞섰습니다.` : up ? `계좌 ${A.length}개 가운데 ${up}개가 ${josa(P, '을', '를')} 앞섰습니다.` : `계좌 ${A.length}개 가운데 ${josa(P, '을', '를')} 앞선 계좌는 없습니다.`;
  return [h, `${a}${b}`.trim()];
}
/* 계좌마다 — 세로선이 고른 추천의 수익률 */
const accRows = (doc, st, p, nameOf) => st.accs.map((i) => ({ i, v: build(doc, { ...st, accs: [i] }, nameOf) })).filter((x) => x.v).map((x) => ({ name: nameOf(x.i), pct: x.v.me.pct, gap: seen(x.v.me.pct, x.v.ports.find((q) => q.id === p.id)?.pct ?? p.pct) })).sort((a, b) => b.gap - a.gap);
function accsHtml(L, p) {
  const hi = Math.max(p.pct, 0.1, ...L.map((x) => x.pct)) * 1.05, lo = Math.min(0, p.pct, ...L.map((x) => x.pct)), at = (q) => ((q - lo) / (hi - lo)) * 100;
  return `<div class="td-box"><h2 ${OFF}>계좌별 수익률</h2>
    <div class="du-gap du-ac" ${OFF} style="--z:${at(p.pct) / 100}"><p class="du-axp"><span></span><span><b>추천 ${esc(p.name)} ${pc(p.pct)}</b></span><span></span></p>${L.map((x) => `<div><b>${esc(x.name)}</b><span class="du-mid"><i style="left:${at(Math.min(0, x.pct))}%;width:${at(Math.max(0, x.pct)) - at(Math.min(0, x.pct))}%;background:${ME}"></i></span><b class="td-r">${pc(x.pct)}</b></div>`).join('')}</div></div>`;
}
/* 바뀐 추천 — 정해지는 순간 새 구성과 이유를 보이고, 수익률은 다음 미국 증시 종가부터 셈(거울 perf.duel.next) */
const when = (s) => { const [, m, d, h, i] = /-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(s) || []; return m ? `${+m}월 ${+d}일 ${h}:${i}` : ''; };
export const waiting = (doc, c) => c.day > arr(doc.days).at(-1);
export function changeHtml(doc, c, nameK, now = Date.now(), mine = null) {
  const wait = waiting(doc, c), done = Date.parse(c.close) <= now, was = Object.fromEntries(arr(c.moves).map((m) => [m.t, m]));
  const rows = [...Object.entries(c.now || {}).map(([t, b]) => ({ t, a: was[t] ? was[t].a : b, b })), ...arr(c.moves).filter((m) => !m.b).map((m) => ({ t: m.t, a: m.a, b: 0 }))];
  const M = Math.max(1, ...rows.flatMap((r) => [r.a, r.b])), n = (x) => `${+(+x).toFixed(1)}%`;
  const line = !wait ? `${when(c.close)} 미국 증시 종가에 교체한 것으로 보고, 그 뒤부터 새 구성으로 수익률을 계산합니다.`
    : done ? `${when(c.close)} 미국 증시 종가가 나와 새 구성의 수익률을 계산하고 있습니다.`
      : `수익률은 ${when(c.close)}에 나오는 미국 증시 종가부터 새 구성으로 계산합니다. 그때까지는 바꾸기 전 구성을 적용합니다.`;
  const chg = rows.filter((r) => r.a !== r.b), keep = rows.filter((r) => r.a === r.b), whyOf = (t) => was[t]?.why;
  const tk = (t) => esc(nameK(t)).replace(' (', ' <span class="du-tk">(').replace(/\)$/, ')</span>');
  const bar = (x, af) => `<span class="du-v${af ? ' du-af' : ''}"><b>${x ? n(x) : '없음'}</b><span class="du-bar"><i style="left:0;width:${(x / M) * 100}%"></i></span></span>`;
  return `${sayHtml(moved(c, chg, nameK), `${when(c.at)}에 정했습니다. ${line}`)}
    <div class="du-body du-chg"><div class="td-box"><ul class="du-mv" ${OFF}><li class="du-hd"><span>바뀐 종목</span><span>바꾸기 전</span><span>바꾼 뒤</span><span></span></li>${chg.map((r) => `<li><span class="du-t">${tk(r.t)}${mine ? `<small class="du-own">${mine.of(r.t) >= 0.05 ? `${esc(mine.name)}에서 <b>${n(mine.of(r.t))}</b>` : `${esc(mine.name)}에는 <b>없음</b>`}</small>` : ''}</span>${bar(r.a, 0)}${bar(r.b, 1)}<em class="du-d">${+Math.abs(r.b - r.a).toFixed(1)}%p ${r.b > r.a ? '늘림' : '줄임'}</em>${whyOf(r.t) ? `<small>${esc(whyOf(r.t))}</small>` : ''}</li>`).join('')}${keep.length ? `<li class="du-hd du-kh"><span>그대로인 종목</span></li>${keep.map((r) => `<li class="du-kp"><span class="du-t">${tk(r.t)}</span>${bar(r.a, 0)}${bar(r.b, 1)}<em class="du-d">그대로</em></li>`).join('')}` : ''}</ul></div>
    <div class="td-box du-txt"><h3>바꾼 이유</h3>${c.why ? `<p ${OFF}>${esc(c.why)}</p>` : '<p>이유를 정리하고 있습니다.</p>'}${c.check && !(Date.parse(c.check_at) > now) ? `<h3>다른 의견${c.check_at ? ` <small>${md(c.check_at)}에 더함</small>` : ''}</h3><p ${OFF}>${esc(c.check)}</p>` : ''}</div></div>`;
}
/* 세 화면 맨 위의 결론 — 자리와 높이가 같다 */
const sayHtml = (h, sub, ul = '') => `<div class="td-say du-say"><div><h1 ${OFF}>${esc(h)}</h1><p ${OFF}>${esc(sub)}</p></div>${ul}</div>`;
/* 바뀐 것을 제목으로 — "추천 공격이 엔비디아를 6%p 줄이고, TSMC와 아리스타를 3%p씩 늘렸습니다" */
const diff = (c) => arr(c.moves).filter((m) => m.a !== m.b);
function moved(c, chg, nameK) {
  const nm = (r) => nameK(r.t).replace(/ \([^)]*\)$/, ''), part = (L) => { const d = L.map((r) => +Math.abs(r.b - r.a).toFixed(1)), eq = d.every((x) => x === d[0]); return L.length === 1 ? `${josa(nm(L[0]), '을', '를')} ${d[0]}%p` : L.length === 2 && eq ? `${josa(nm(L[0]), '과', '와')} ${josa(nm(L[1]), '을', '를')} ${d[0]}%p씩` : `${L.length}개 종목을`; };
  const dn = chg.filter((r) => r.b < r.a), up = chg.filter((r) => r.b > r.a), P = `추천 ${josa(c.port, '이', '가')}`;
  return dn.length && up.length ? `${P} ${part(dn)} 줄이고, ${part(up)} 늘렸습니다.` : dn.length ? `${P} ${part(dn)} 줄였습니다.` : up.length ? `${P} ${part(up)} 늘렸습니다.` : `${P} 바뀌었습니다.`;
}
/* 추천 화면 맨 위 한 줄 — 최근 2주에 바뀐 추천 가운데 아직 안 본 것 먼저. 누르면 바뀐 추천 화면이 그 변경을 연다. 바뀐 것이 없으면 줄도 없다 */
const SEEN = 'wealth.chg.seen', chgId = (c) => `${c.id}|${c.from}`;
const seenChg = () => { try { return arr(JSON.parse(localStorage.getItem(SEEN) || '[]')); } catch { return []; } };
const markChg = (doc, c) => { const old = seenChg(); try { localStorage.setItem(SEEN, JSON.stringify(arr(doc.next).map(chgId).filter((k) => k === chgId(c) || old.includes(k)))); } catch { /* 저장 못 하면 새 소식으로 남는다 */ } };
export function chgStrip(doc, nameK, old = seenChg()) {
  const N = arr(doc?.next), fresh = N.filter((c) => !old.includes(chgId(c))), c = fresh[0] || N[0];
  if (!c) return '';
  const sub = [`${when(c.at)}에 정함`, c.check ? '다른 의견 있음' : '', fresh.length > 1 ? `새 소식 ${fresh.length}개` : ''].filter(Boolean).join(' · ');
  return `<div class="td"><button type="button" class="du-note du-news" data-chg="${N.indexOf(c)}" ${OFF}>${fresh.length ? '<i>새 소식</i>' : ''}<b>${esc(moved(c, diff(c), nameK).replace(/^추천 \S+/, `${c.port} 추천 포트에서`))}</b><small>${esc(sub)}</small><span>바뀐 추천 보기</span></button></div>`;
}
/** 바뀐 추천 화면을 이 변경부터 열기 */
export const openChg = (i) => { OPENAT = i; };
const press = (on) => `aria-pressed="${!!on}"`;
export const VIEWS = [['duel', '추천과 비교'], ['why', '차이 난 이유'], ['chg', '바뀐 추천']];
/** 세 화면은 틀이 같다 — 고르는 줄, 결론, 상자 둘. 세로 길이는 duelScreen이 가장 긴 화면에 맞춘다 */
export function duelHtml(doc, st, ctx, view = 'duel') {
  if (!doc || !arr(doc.days).length || !arr(doc.acc).length) return `<div class="td"><div class="td-box"><h2>비교할 기록을 만들고 있습니다</h2><p>계산이 끝나면 이 자리에 추천 포트와 내 계좌의 수익률이 나옵니다.</p></div></div>`;
  const v = build(doc, st, ctx.nameOf), foc = pick(doc, st, v);
  if (!foc) return '<div class="td"><div class="td-box"><h2>비교할 기록이 아직 없습니다</h2></div></div>';
  const known = doc.acc.filter((a) => a.pnl.length).map((a) => a.id), G = ctx.groups.map(([k, ids]) => [k, ids.filter((i) => known.includes(i))]).filter(([, ids]) => ids.length);
  const same = (ids) => ids.length === st.accs.length && ids.every((i) => st.accs.includes(i)), N = arr(doc.next), c = N[st.chg] || N[0], of = ctx.weightOf && ((t) => ctx.weightOf(t, st.accs));
  const right = view !== 'chg' ? `<div class="du-chips du-rec" role="group" aria-label="비교할 추천"><span>비교할 추천</span>${v.ports.map((q) => `<button type="button" data-df="${q.id}" ${press(q.id === foc.id)}>${esc(q.name)}</button>`).join('')}</div>
      <div class="du-seg" role="group" aria-label="기간"${isReady(doc, '1m') ? '' : ' hidden'}>${PERIODS.map(([k, n]) => `<button type="button" data-dt="${k}" ${press(st.per === k)}${isReady(doc, k) ? '' : ' disabled'}>${n}</button>`).join('')}</div>`
    : c ? `<div class="du-chips du-rec" role="group" aria-label="바뀐 추천"><span>최근 2주에 바뀐 추천</span>${N.map((x, i) => `<button type="button" data-dc="${i}" ${press(x === c)}>${md(x.at)} ${esc(x.port)}</button>`).join('')}</div>` : '';
  const pickRow = `<div class="du-pick" ${OFF}><div class="du-chips" role="group" aria-label="내 계좌">${G.map(([k, ids], i) => `<button type="button" data-dg="${i}" ${press(same(ids))}>${i ? esc(k) : '내 계좌 전체'}</button>`).join('')}<button type="button" data-do="1" aria-expanded="${!!OPEN}">${G.some(([, ids]) => same(ids)) ? '계좌 고르기' : `고른 계좌 ${st.accs.length}개`}</button></div>${right}
      ${OPEN ? `<div class="du-accs">${ctx.accounts.map((a) => `<button type="button" data-da="${esc(a.id)}" ${press(st.accs.includes(a.id))}${known.includes(a.id) ? '' : ' disabled'}><span class="du-ck" aria-hidden="true"></span>${esc(a.name)}</button>`).join('')}</div>` : ''}</div>`;
  const body = view === 'why' ? whyView(doc, st, ctx, v, foc, of) : view === 'chg' ? (c ? changeHtml(doc, c, ctx.nameK, Date.now(), of && { name: st.accs.length === 1 ? ctx.nameOf(st.accs[0]) : same(G[0][1]) ? '내 계좌 전체' : `내 계좌 ${st.accs.length}개`, of })
    : sayHtml('최근 2주 동안 바뀐 추천이 없습니다.', '추천이 바뀌면 바꾸기 전과 바꾼 뒤의 비중, 바꾼 이유가 이 화면에 나옵니다.')) : duelView(doc, st, ctx, v, foc);
  return `<div class="td"><div class="du">${pickRow}${body}</div></div>`;
}
function duelView(doc, st, ctx, v, foc) {
  const v0 = build(doc, { ...st, per: 'all' }, ctx.nameOf), f = follow(v0, v0.ports.find((p) => p.id === foc.id)), [h, sub] = headline(v, foc, v0);
  const late = doc.acc.filter((a) => st.accs.includes(a.id) && doc.days.length - 1 - a.pnl.length > 1), hot = arr(doc.next).filter((c) => waiting(doc, c));
  const note = [`${md(v.days[0])}부터 ${md(v.days.at(-1))}까지 종가, 원화 기준, 비용 ${(doc.cost * 100).toFixed(1)}% 반영, 세금 제외`, arr(foc.chg).some((d) => v.days.indexOf(d) > 0) ? '○는 추천 구성이 바뀐 날' : '', v.unsure[1] - v.unsure[0] > 0.05 ? '내 계좌 둘레의 띠는 매도 가격을 몰라 생기는 오차' : ''].filter(Boolean).join(' · ');
  return `${hot.map((c) => `<button type="button" class="du-note" data-go="chg" ${OFF}><b>${esc(moved(c, diff(c), ctx.nameK))}</b><span>바뀐 내용 보기</span></button>`).join('')}
    ${sayHtml(h, sub, `<ul ${OFF}>${f.L.map(([ok, t, x]) => `<li><span class="du-m${ok ? ' du-y' : ''}" role="img" aria-label="${ok ? '채움' : '못 채움'}">${ok ? '✓' : '✕'}</span><span>${esc(t)}</span><b>${esc(x)}</b></li>`).join('')}</ul>`)}
    <div class="du-body"><div class="td-box du-main"><h2 ${OFF}>추천 ${esc(josa(foc.name, '과', '와'))} 내 계좌의 수익률</h2><div class="du-chart" ${OFF}></div><p class="td-cap" ${OFF}>${note}${late.length ? `<br>${esc(late.map((a) => ctx.nameOf(a.id)).join(', '))} 계좌의 시세가 덜 와서 ${md(v.days.at(-1))}까지만 비교했습니다.` : ''}</p></div>
    <div class="td-box du-l"><h2 ${OFF}>${gapTitle(v)}</h2>${gaps(v, foc)}<p class="td-cap" ${OFF}>낙폭은 가장 크게 떨어진 폭입니다. 내 계좌는 ${pc(v.me.dd)}입니다.</p></div></div>`;
}
function whyView(doc, st, ctx, v, foc, of) {
  const A = accRows(doc, st, foc, ctx.nameOf), ask = arr(doc.ask).filter((x) => st.accs.includes(x.account)), [h, sub] = whySay(v, foc, ctx.nameK, A);
  return `${sayHtml(h, sub)}
    <div class="du-body du-half"><div class="td-box"><h2 ${OFF}>종목별 차이</h2>${whyHtml(v, foc, ctx.nameK, of)}</div>${accsHtml(A, foc)}</div>
    <div class="td-box du-foot"><details name="du-foot"><summary>계산 기준</summary><ul class="du-how" ${OFF}><li><b>입금과 출금</b><span>넣거나 뺀 돈, 계좌끼리 옮긴 돈은 수익에 넣지 않았습니다.</span></li><li><b>추천의 시작</b><span>추천이 나온 뒤 처음 마감한 미국 증시 종가에 산 것으로 봅니다. 구성이 바뀌면 새 구성은 바뀐 날부터만 적용합니다.</span></li><li><b>비용</b><span>사고팔 때마다 금액의 ${(doc.cost * 100).toFixed(1)}%를 양쪽 모두에서 뺐습니다. 세금과 남은 현금은 계산하지 않았습니다.</span></li></ul></details>
      ${ask.length ? `<details name="du-foot"><summary>매도 가격을 알려 주세요 (${ask.length}건)</summary><div ${OFF}><p>매도 가격을 알면 수익률이 더 정확해집니다. 증권사 앱의 거래 내역에서 아래 매매가 보이도록 캡처해 대화창에 올려 주세요.</p><ul class="du-ask" ${OFF}>${ask.map((x) => `<li><b>${esc(ctx.nameOf(x.account))}</b><span>${esc(ctx.nameK(x.ticker))} ${x.qty}주 ${x.side === 'sell' ? '매도' : '매수'}</span><span>${x.from === x.to ? md(x.to) : `${md(x.from)} ~ ${md(x.to)}`}</span></li>`).join('')}</ul></div></details>` : ''}</div>`;
}

/* ------------------------------------------------------------------ 누르기 */
let ST = null, RO = null, OPEN = false, OPENAT = 0, TALL = {};
/** 네 화면·추천·계좌 선택 가운데 가장 긴 것의 자연 높이 — 모든 화면을 이 길이에 맞춘다. 화면(창)이 더 크면 창에 맞춘다 */
function tallest(box, doc, ctx) {
  const w = box.clientWidth, J = ctx.judges?.() || [], k = [w, innerWidth, J.map((x) => x.length).join(), doc && [doc.days.at(-1), arr(doc.next).map((c) => c.from + c.id).join(), ST.accs.join(), ST.per].join('|')].join('|');
  if (TALL.k === k) return TALL.h;
  const t = document.createElement('div'), was = OPEN; let h = 0; OPEN = false;
  t.setAttribute('data-textfit', 'off'); t.setAttribute('aria-hidden', 'true'); t.style.cssText = `position:absolute;visibility:hidden;left:0;top:0;width:${w}px`; box.append(t);
  const put = (html) => { t.innerHTML = html; h = Math.max(h, t.querySelector('.du')?.scrollHeight || 0); }, see = (st, view) => put(duelHtml(doc, st, ctx, view));
  J.forEach(put);
  if (doc) for (const accs of [restore(doc, null).accs, ST.accs]) { for (const p of doc.ports) for (const view of ['duel', 'why']) see({ ...ST, accs, focus: p.id, seen: hotKey(doc) }, view); (arr(doc.next).length ? doc.next : [0]).forEach((_, i) => see({ ...ST, accs, chg: i }, 'chg')); }
  t.remove(); OPEN = was; TALL = { k, h: Math.ceil(h) }; return TALL.h;
}
function fit(box, doc, ctx) {
  const du = box.querySelector('.du'); if (!du) return;
  const need = tallest(box, doc, ctx), y = scrollY; du.style.minHeight = `${innerHeight}px`;
  const b = du.getBoundingClientRect(), tail = document.documentElement.scrollHeight - b.bottom - scrollY;
  du.style.minHeight = `${Math.max(need, Math.floor(innerHeight - b.top - scrollY - tail))}px`; if (scrollY !== y) scrollTo(0, y);
}
const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { return null; } };
export function duelScreen(box, doc, ctx, view = 'duel') {
  const ok = doc && arr(doc.days).length && arr(doc.acc).length;
  if (ok) { ST = { ...restore(doc, ST || load()), chg: OPENAT }; OPENAT = 0; }
  const paint = () => {
    const y = scrollY;
    box.innerHTML = view === 'judge' ? ctx.judge() : duelHtml(doc, ST, ctx, view); RO?.disconnect();
    const el = box.querySelector('.du-chart'), v = el && build(doc, ST, ctx.nameOf), foc = el && pick(doc, ST, v); let was = '';
    const draw = () => {
      if (!box.isConnected) return; const now = `${box.clientWidth}x${innerHeight}`; if (now !== was) { was = now; fit(box, ok ? doc : null, ctx); }
      const w = el && Math.floor(el.clientWidth), h = el && Math.floor(el.clientHeight); if (!w || el.dataset.size === `${w}x${h}`) return; el.dataset.size = `${w}x${h}`; el.innerHTML = chart(v, foc, w, h);
    };
    draw(); RO = new ResizeObserver(draw); RO.observe(document.documentElement); RO.observe(box); if (el) RO.observe(el);
    scrollTo(0, y); if (ok && view === 'chg' && arr(doc.next).length) markChg(doc, doc.next[ST.chg] || doc.next[0]);
  };
  paint(); if (!ok) return;
  box.onclick = (e) => {
    const b = e.target.closest('.du button'); if (!b) return; const d = b.dataset, flip = (L, i) => (L.includes(i) ? L.filter((x) => x !== i) : [...L, i]);
    if (d.go) { ctx.go?.(d.go); return; }
    const key = Object.keys(d).find((k) => /^d[agotfc]$/.test(k)); if (!key) return;
    if (key === 'do') OPEN = !OPEN;
    else if (key === 'da') { const n = flip(ST.accs, d.da); if (n.length) ST.accs = n; }
    else if (key === 'dg') { const known = doc.acc.filter((a) => a.pnl.length).map((a) => a.id); ST.accs = ctx.groups.map(([, ids]) => ids.filter((i) => known.includes(i))).filter((x) => x.length)[+d.dg]; }
    else if (key === 'dt') ST.per = d.dt;
    else if (key === 'dc') ST.chg = +d.dc;
    else { ST.focus = d.df; ST.seen = hotKey(doc); }
    try { localStorage.setItem(KEY, JSON.stringify(ST)); } catch { /* 저장 못 해도 이번 화면엔 적용 */ }
    const v0 = b.dataset[key]; paint(); box.querySelector(`[data-${key}="${CSS.escape(v0)}"]`)?.focus({ preventScroll: true });
  };
}
