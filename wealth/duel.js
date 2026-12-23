/* 자산관리사 내 계좌 탭 — 추천 포트와 내 계좌 수익률 비교(석스님 12/23). 자료는 서버 core/wealth/duel.py → 장부 거울 perf.duel.
   이 파일에 종목·숫자를 적지 않는다. 계산(고르기·모으기·기간·낙폭)은 순수 함수로, 시험은 core/wealth/test_duel.mjs. 줄 중간 // 주석 금지. */
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const OFF = 'data-textfit="off"';
const pc = (x, d = 1) => { const r = +Math.abs(x).toFixed(d); return `${r === 0 ? '' : x > 0 ? '+' : '−'}${r.toFixed(d)}%`; };
const pp = (x, d = 1) => `${Math.abs(x).toFixed(d)}%p`;
const even = (x) => Math.abs(x) < 0.05;
const cls = (x) => (+x.toFixed(1) > 0 ? 'td-up' : +x.toFixed(1) < 0 ? 'td-dn' : '');
const md = (d) => `${+d.slice(5, 7)}월 ${+d.slice(8, 10)}일`;
/* 받침에 따라 토씨 고르기 — 영문·숫자로 끝나면 받침 없음으로 */
const josa = (w, a, b) => { const c = String(w).replace(/[^가-힣A-Za-z0-9]+$/, '').slice(-1).charCodeAt(0); return `${w}${c >= 0xac00 && c <= 0xd7a3 && (c - 0xac00) % 28 ? a : b}`; };

export const ENOUGH = 63;
export const PERIODS = [['all', '처음부터', 0], ['1w', '1주', 5], ['1m', '1달', 21], ['3m', '3달', 63]];
const KEY = 'wealth.duel.v1';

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
  if (st.split && A.length > 1) for (const a of A) rows.push({ id: a.id, kind: 'acc', name: nameOf(a.id), ...run(merge([a]), start, end) });
  for (const p of all) rows.push({ id: p.id, kind: doc.bench.some((b) => b.id === p.id) ? 'bench' : 'port', name: p.name, ...run(p.s, start, end), chg: arr(p.chg) });
  for (const r of rows) r.gap = r.pct - m.pct;
  return { days: doc.days.slice(start, end + 1), n: end - start, rows, me: rows[0], ports: rows.filter((r) => r.kind === 'port'), total: end - from0, unsure: [lo.pct - m.pct, hi.pct - m.pct] };
}
/** 추천을 따를 만한가 — 셋이 다 맞아야 근거가 된다. v는 늘 '처음부터'로 만든 것(짧은 기간 성적에 긴 기록 도장을 찍지 않게) */
export function follow(v, p) {
  const win = p.pct > v.me.pct + v.unsure[1], close = !win && p.pct > v.me.pct, calm = p.dd >= v.me.dd - 0.05, long = v.n >= ENOUGH;
  return { win, calm, long, ok: win && calm && long, L: [
    [win, close ? '앞서지만, 매도 가격을 몰라 확실하지 않습니다' : '내 계좌보다 더 벌었나', even(p.gap) ? '거의 같음' : `${pp(p.gap)} ${p.gap > 0 ? '더' : '덜'} 벌었음`],
    [calm, '떨어질 때 내 계좌보다 덜 떨어졌나', `추천 ${pc(p.dd)}, 내 계좌 ${pc(v.me.dd)}`],
    [long, `기록이 ${ENOUGH}거래일(약 석 달) 쌓였나`, `${v.n}거래일`]] };
}
export function headline(v) {
  if (!v.ports.length) return ['비교할 추천 포트를 골라 주세요.', ''];
  const tie = v.ports.filter((p) => even(p.gap) || (p.gap > Math.min(0, v.unsure[0]) && p.gap < Math.max(0, v.unsure[1]))), up = v.ports.filter((p) => p.gap > 0 && !tie.includes(p)), one = v.ports.length === 1 ? v.ports[0] : null, who = v.me.name.replace('내 계좌', '내\u00a0계좌');
  const h = one && tie.length ? `추천 ${josa(one.name, '과', '와')} ${josa(who, '은', '는')} ${even(one.gap) ? '거의 똑같이 벌었습니다.' : '어느 쪽이 더 벌었는지 아직 가릴 수 없습니다.'}` : tie.length && !up.length ? `${who.replace('내 계좌', '내\u00a0계좌')}보다 확실히 더 번 추천은 없습니다. ${josa(tie.map((p) => p.name).join(', '), '은', '는')} 거의 비슷합니다.`
    : one ? `추천 ${josa(one.name, '이', '가')} ${who}보다 ${pp(one.gap)} ${one.gap >= 0 ? '더' : '덜'} 벌었습니다.`
    : !up.length ? `추천 ${v.ports.length}개 모두 ${who}보다 덜 벌었습니다.` : up.length === v.ports.length ? `추천 ${v.ports.length}개 모두 ${who}보다 더 벌었습니다.`
      : `추천 ${v.ports.length}개 가운데 ${up.map((p) => p.name).join(', ')}만 ${who}보다 더 벌었습니다.`;
  return [h, v.n < ENOUGH ? `아직 ${v.n}거래일 기록이라 운이 크게 섞여 있습니다. 어느 쪽이 나은지는 ${ENOUGH}거래일(약\u00a0석\u00a0달)치 기록이 쌓인 뒤에 판단하는 것이 안전합니다.` : `${v.n}거래일 동안의 기록입니다. 한 번 크게 오른 종목 덕분인지, 꾸준히 앞선 덕분인지 선의 모양도 함께 보세요.`];
}
export function defaults(doc) { return { ports: doc.ports.map((p) => p.id), accs: doc.acc.filter((a) => a.pnl.length).map((a) => a.id), bench: true, per: 'all', split: false, focus: null }; }
export function restore(doc, s) {
  const d = defaults(doc); if (!s || typeof s !== 'object') return d;
  const keep = (a, b) => { const x = arr(a).filter((i) => b.includes(i)); return x.length ? x : b; };
  return { ports: Array.isArray(s.ports) && !s.ports.length ? [] : keep(s.ports, d.ports), accs: keep(s.accs, d.accs), bench: s.bench !== false, per: isReady(doc, s.per) && s.per ? s.per : 'all', split: !!s.split, focus: s.focus || null };
}

/* ------------------------------------------------------------------ 그리기 */
const COL = { me: 'var(--gtext)', atk: 'var(--d-atk)', def: 'var(--d-def)', ret: 'var(--d-ret)', all: 'var(--d-all)', SPY: 'var(--d-b1)', QQQ: 'var(--d-b2)' };
const col = (r) => (r.kind === 'acc' ? 'var(--d-acc)' : COL[r.id] || 'var(--sub)');
function chart(v, W, H) {
  const nar = W < 560, fs = nar ? 13 : 15, L = nar ? 44 : 54, R = nar ? 124 : 176, T = 14, Bm = 30, n = v.n;
  const main = v.rows.filter((r) => r.kind !== 'acc'), vals = [...v.rows.flatMap((r) => r.line), ...v.me.lo, ...v.me.hi];
  let lo = Math.min(0, ...vals), hi = Math.max(0, ...vals); const span = Math.max(hi - lo, 1), st = [0.5, 1, 2, 5, 10, 20, 50].find((s) => span / s <= 6) || 100;
  lo = Math.floor(lo / st) * st; hi = Math.ceil(hi / st) * st;
  const x = (i) => L + (i / n) * (W - L - R), y = (p) => T + (1 - (p - lo) / (hi - lo)) * (H - T - Bm);
  const pt = (a) => a.map((p, i) => `${x(i).toFixed(1)},${y(p).toFixed(1)}`).join(' ');
  const grid = []; for (let g = lo; g <= hi + 1e-9; g += st) grid.push(+g.toFixed(2));
  const k = Math.max(1, Math.ceil(n / (nar ? 2 : 6))), xs = [...Array(n + 1).keys()].filter((i) => i === n || (i % k === 0 && n - i >= k * 0.7));
  const end = main.map((r) => ({ r, y: y(r.pct) })).sort((a, b) => a.y - b.y), gapY = fs * 1.45;
  for (let i = 1; i < end.length; i++) end[i].y = Math.max(end[i].y, end[i - 1].y + gapY);
  const over = end.length ? end.at(-1).y - (H - Bm + 4) : 0; if (over > 0) { end.at(-1).y -= over; for (let i = end.length - 2; i >= 0; i--) end[i].y = Math.min(end[i].y, end[i + 1].y - gapY); }
  const band = v.unsure[1] - v.unsure[0] > 0.05 ? `<polygon points="${pt(v.me.hi)} ${v.me.lo.map((p, i) => `${x(i).toFixed(1)},${y(p).toFixed(1)}`).reverse().join(' ')}" fill="var(--gtext)" opacity=".13"/>` : '';
  const ln = (r) => `<polyline points="${pt(r.line)}" fill="none" stroke="${col(r)}" stroke-width="${r.kind === 'me' ? 4.5 : r.kind === 'port' ? 2.8 : r.kind === 'acc' ? 1.6 : 2}"${r.kind === 'bench' ? ' stroke-dasharray="5 5"' : ''} stroke-linejoin="round" stroke-linecap="round"/>`;
  const dots = v.ports.flatMap((r) => r.chg.map((d) => v.days.indexOf(d)).filter((i) => i > 0).map((i) => `<circle cx="${x(i).toFixed(1)}" cy="${y(r.line[i]).toFixed(1)}" r="5" fill="var(--card)" stroke="${col(r)}" stroke-width="2.5"/>`)).join('');
  return `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(main.map((r) => `${r.name} ${pc(r.pct)}`).join(', '))}" font-size="${fs}">
    ${grid.map((g) => `<line x1="${L}" x2="${W - R}" y1="${y(g).toFixed(1)}" y2="${y(g).toFixed(1)}" stroke="var(--line)"${g === 0 ? ' stroke-width="2"' : ''}/><text x="${L - 8}" y="${(y(g) + 5).toFixed(1)}" text-anchor="end" fill="var(--sub)">${g === 0 ? '0' : pc(g, st < 1 ? 1 : 0)}</text>`).join('')}
    ${xs.map((i) => `<text x="${x(i).toFixed(1)}" y="${H - 8}" text-anchor="${i === 0 ? 'start' : 'middle'}" fill="var(--sub)">${+v.days[i].slice(5, 7)}/${+v.days[i].slice(8)}</text>`).join('')}
    ${band}${['acc', 'bench', 'port', 'me'].map((q) => v.rows.filter((r) => r.kind === q).map(ln).join('')).join('')}${dots}
    <line class="du-x" y1="${T}" y2="${H - Bm}" stroke="var(--ink)" stroke-width="1" visibility="hidden"/>
    ${end.map(({ r, y: q }) => `<line x1="${W - R + 2}" y1="${y(r.pct).toFixed(1)}" x2="${W - R + 12}" y2="${q.toFixed(1)}" stroke="${col(r)}"/><text x="${W - R + 16}" y="${(q + 5).toFixed(1)}" fill="${col(r)}" font-weight="${r.kind === 'me' ? 800 : 600}">${esc(r.kind === 'me' ? (nar ? '나' : '내 계좌') : nar && r.kind === 'bench' ? { SPY: 'S&P', QQQ: '나스닥' }[r.id] || r.name : r.name)} ${pc(r.pct)}</text>`).join('')}
  </svg>`;
}
const swatch = (r) => `<i class="du-sw${r.kind === 'bench' ? ' du-dash' : ''}" style="--c:${col(r)}"></i>`;
function table(v) {
  const M = Math.max(1, ...v.rows.map((r) => Math.abs(r.pct))), neg = Math.min(0, ...v.rows.map((r) => r.pct)), Z = neg < 0 ? (-neg / (M - neg)) * 100 : 0, U = (100 - Z) / M;
  const w = (r) => (r.pct >= 0 ? `left:${Z}%;width:${r.pct * U}%` : `left:${Z + r.pct * U}%;width:${-r.pct * U}%`);
  return `<ul class="du-tab" ${OFF}><li class="du-hd"><span></span><span></span><span class="td-r">수익률</span><span class="td-r">내 계좌와 차이</span><span class="td-r">최대 낙폭</span></li>${[...v.rows].sort((a, b) => b.pct - a.pct).map((r) => `<li class="du-${r.kind}"><span class="du-nm">${swatch(r)}${esc(r.name)}</span><span class="du-bar"><i style="${w(r)};background:${col(r)}"></i></span><b class="td-r ${cls(r.pct)}">${pc(r.pct)}</b><span class="td-r">${r.kind === 'me' ? '기준' : even(r.gap) ? '거의 같음' : `${r.gap > 0 ? '+' : '−'}${pp(r.gap)}`}</span><span class="td-r">${pc(r.dd)}</span></li>`).join('')}</ul>`;
}
function whyHtml(v, p, nameK) {
  const top = (r) => { const L = Object.entries(r.by).filter(([k]) => k !== '비용').sort((a, b) => Math.abs(b[1]) - Math.abs(a[1])); return [...L.slice(0, 5).map(([k, x]) => [nameK(k), x]), ['나머지 종목과 비용', r.pct - L.slice(0, 5).reduce((s, [, x]) => s + x, 0)]]; };
  const A = top(v.me), B = top(p), M = Math.max(0.1, ...[...A, ...B].map(([, x]) => Math.abs(x)));
  const box = (t, r, L) => `<div><h3 ${OFF}>${swatch(r)}${esc(t)} <span class="${cls(r.pct)}">${pc(r.pct)}</span></h3><ul class="du-why" ${OFF}>${L.map(([k, x]) => `<li><span>${esc(k)}</span><span class="du-bar"><i style="left:0;width:${(Math.abs(x) / M) * 100}%;background:${x >= 0 ? 'var(--up)' : 'var(--dn)'}"></i></span><b class="td-r ${cls(x)}">${pc(x)}</b></li>`).join('')}</ul></div>`;
  return `<div class="du-two du-same">${box(v.me.name, v.me, A)}${box(`추천 ${p.name}`, p, B)}</div>`;
}
/* 바뀐 추천 — 정해지는 순간 새 구성과 이유를 보이고, 수익률은 다음 미국 증시 종가부터 셈(거울 perf.duel.next) */
const when = (s) => { const [, m, d, h, i] = /-(\d\d)-(\d\d)T(\d\d):(\d\d)/.exec(s) || []; return m ? `${+m}월 ${+d}일 ${h}:${i}` : ''; };
export const waiting = (doc, c) => c.day > arr(doc.days).at(-1);
export function changeHtml(doc, c, nameK, now = Date.now()) {
  const wait = waiting(doc, c), done = Date.parse(c.close) <= now, was = Object.fromEntries(arr(c.moves).map((m) => [m.t, m]));
  const rows = [...Object.entries(c.now || {}).map(([t, b]) => ({ t, a: was[t] ? was[t].a : b, b })), ...arr(c.moves).filter((m) => !m.b).map((m) => ({ t: m.t, a: m.a, b: 0 }))];
  const M = Math.max(1, ...rows.flatMap((r) => [r.a, r.b])), n = (x) => `${+(+x).toFixed(1)}%`;
  const line = !wait ? `${when(c.close)} 미국 증시 종가에 교체한 것으로 보고, 그 뒤부터 새 구성으로 수익률을 계산합니다.`
    : done ? `${when(c.close)} 미국 증시 종가가 나와 새 구성의 수익률을 계산하고 있습니다.`
      : `수익률은 ${when(c.close)}에 나오는 미국 증시 종가부터 새 구성으로 계산합니다. 그때까지는 바꾸기 전 구성을 적용합니다.`;
  return `<div class="td-box du-full du-new${wait ? ' du-wait' : ''}"><h2>추천 ${esc(josa(c.port, '이', '가'))} 바뀌었습니다</h2><p class="td-cap" ${OFF}>${when(c.at)}에 정했습니다. ${line}</p>
    <div class="du-two du-chg"><div><ul class="du-mv" ${OFF}><li class="du-hd"><span></span><span>바꾸기 전</span><span>바꾼 뒤</span></li>${rows.map((r) => `<li${r.a === r.b ? '' : ' class="du-ch"'}><span>${esc(nameK(r.t)).replace(' (', ' <span class="du-tk">(').replace(/\)$/, ')</span>')}</span>${[[r.a, 0], [r.b, 1]].map(([x, af]) => `<span class="du-v${af ? ' du-af' : ''}"><span class="du-bar"><i style="left:0;width:${(x / M) * 100}%${af ? `;background:${COL[c.id]}` : ''}"></i></span><b class="td-r">${x ? n(x) : '없음'}</b></span>`).join('')}</li>`).join('')}</ul><p class="td-cap" ${OFF}>숫자는 추천 포트 안에서 차지하는 비중입니다. 바뀐 종목은 진하게 표시했습니다.</p></div>
    <div><h3>바꾼 이유</h3>${c.why ? `<p>${esc(c.why)}</p>` : '<p>이유를 정리하고 있습니다.</p>'}${c.check ? `<p class="du-warn">${esc(c.check)}</p>` : ''}</div></div></div>`;
}
const press = (on) => `aria-pressed="${!!on}"`;
export function duelHtml(doc, st, ctx) {
  if (!doc || !arr(doc.days).length || !arr(doc.acc).length) return `<div class="td"><div class="td-box"><h2>비교할 기록을 만들고 있습니다</h2><p>계산이 끝나면 이 자리에 추천 포트와 내 계좌의 수익률이 나옵니다.</p></div></div>`;
  const v = build(doc, st, ctx.nameOf), [h, sub] = v ? headline(v) : ['비교할 계좌를 골라 주세요.', ''];
  const foc = v && (v.ports.find((p) => p.id === st.focus) || v.ports.find((p) => p.id === 'all') || v.ports[0]);
  const v0 = foc && build(doc, { ...st, per: 'all' }, ctx.nameOf), f = foc && follow(v0, v0.ports.find((p) => p.id === foc.id));
  const known = doc.acc.filter((a) => a.pnl.length).map((a) => a.id), G = ctx.groups.map(([k, ids]) => [k, ids.filter((i) => known.includes(i))]).filter(([, ids]) => ids.length);
  const late = doc.acc.filter((a) => st.accs.includes(a.id) && doc.days.length - 1 - a.pnl.length > 1), same = (ids) => ids.length === st.accs.length && ids.every((i) => st.accs.includes(i)), ask = arr(doc.ask).filter((x) => st.accs.includes(x.account));
  const next = arr(doc.next), hot = next.filter((c) => waiting(doc, c)), old = next.filter((c, i) => !waiting(doc, c) && st.ports.includes(c.id) && next.findIndex((x) => x.id === c.id && !waiting(doc, x)) === i);
  return `<div class="td"><div class="du">${hot.map((c) => changeHtml(doc, c, ctx.nameK)).join('')}
    <div class="du-side"><div class="td-box"><h2>추천 포트</h2><div class="du-g2" ${OFF}>${doc.ports.map((p) => `<button type="button" data-dp="${p.id}" ${press(st.ports.includes(p.id))}><i class="du-sw" style="--c:${COL[p.id]}"></i>${esc(p.name)}</button>`).join('')}</div>
      <button type="button" class="du-wide" data-db="1" ${press(st.bench)} ${OFF}><i class="du-sw du-dash" style="--c:var(--d-b1)"></i>S&amp;P500·나스닥100도 함께</button></div>
      <div class="td-box td-grow td-flex"><h2>내 계좌</h2><div class="du-chips" ${OFF}>${G.map(([k, ids], i) => `<button type="button" data-dg="${i}" ${press(same(ids))}>${esc(k)}</button>`).join('')}</div>
      <div class="du-g2 du-accs td-grow" ${OFF}>${ctx.accounts.map((a) => `<button type="button" data-da="${esc(a.id)}" ${press(st.accs.includes(a.id))}${known.includes(a.id) ? '' : ' disabled'}><span class="du-ck" aria-hidden="true"></span>${esc(a.name)}</button>`).join('')}</div>
      <div class="du-seg" role="group" aria-label="보는 방법" ${OFF}><button type="button" data-ds="0" ${press(!st.split)}>모아서 보기</button><button type="button" data-ds="1" ${press(st.split)}>계좌마다 보기</button></div></div></div>
    <div class="td-box du-main td-flex"><div class="du-top"><h1 ${OFF}>${esc(h)}</h1><div class="du-seg" role="group" aria-label="기간" ${OFF}>${PERIODS.map(([k, n]) => `<button type="button" data-dt="${k}" ${press(st.per === k)}${isReady(doc, k) ? '' : ' disabled'}>${n}</button>`).join('')}</div></div>
      ${sub ? `<p>${esc(sub)}</p>` : ''}${v ? `<p class="td-cap" ${OFF}>${md(v.days[0])} ~ ${md(v.days.at(-1))} 종가 · 원화 기준${v.ports.some((p) => p.chg.some((d) => v.days.indexOf(d) > 0)) ? ' · ○ 추천 구성이 바뀐 날' : ''}${v.unsure[1] - v.unsure[0] > 0.05 ? ' · 옅은 띠는 매도 가격이 확인되지 않아 생기는 오차 범위' : ''}${isReady(doc, '3m') ? '' : '<br>1달과 3달은 기록이 그만큼 쌓이면 열립니다.'}${late.length ? `<br>${esc(late.map((a) => ctx.nameOf(a.id)).join(', '))} 계좌의 시세가 덜 와서 ${md(v.days.at(-1))}까지만 비교했습니다.` : ''}</p><div class="du-chart td-grow" ${OFF}></div>` : ''}</div>
    ${v ? `<div class="td-box du-full"><h2>누가 더 벌고, 덜 떨어졌나</h2>${table(v)}</div>` : ''}${old.map((c) => changeHtml(doc, c, ctx.nameK)).join('')}
    ${f ? `<div class="du-pair"><div class="td-box du-f"><h2>추천을 따를 만한가</h2>${v.ports.length > 1 ? `<div class="du-chips" ${OFF}>${v.ports.map((p) => `<button type="button" data-df="${p.id}" ${press(p.id === foc.id)}>${esc(p.name)}</button>`).join('')}</div>` : ''}
      <p class="du-verd${f.ok ? '' : ' du-no'}" ${OFF}>${f.ok ? `추천 ${esc(josa(foc.name, '은', '는'))} 따라 볼 근거가 갖춰졌습니다.` : `추천 ${esc(josa(foc.name, '은', '는'))} 아직 따를 근거가 부족합니다.`}</p>
      <ul class="du-chk" ${OFF}>${f.L.map(([ok, t, x]) => `<li><span class="du-m${ok ? ' du-y' : ''}" role="img" aria-label="${ok ? '맞음' : '아직'}">${ok ? '✓' : '✕'}</span><span>${esc(t)}</span><b>${esc(x)}</b></li>`).join('')}</ul>
      <div class="du-prog" role="img" aria-label="${v0.n}거래일, 필요한 ${ENOUGH}거래일"><i style="width:${Math.min(100, (v0.n / ENOUGH) * 100).toFixed(1)}%"></i></div>
      <p>셋이 모두 맞을 때 따라 볼 만합니다. 더 벌었어도 그만큼 크게 떨어졌거나 기록이 짧으면, 다음에도 그럴 것이라고 믿기 어렵기 때문입니다.</p></div>
    <div class="td-box du-w"><h2>무엇이 차이를 만들었나</h2>${whyHtml(v, foc, ctx.nameK)}<p class="td-cap" ${OFF}>종목마다 전체 수익률에 기여한 정도입니다. 모두 더하면 위의 수익률이 되고, 반올림 때문에 0.1%포인트쯤 다를 수 있습니다.</p></div></div>` : ''}
    <div class="td-box du-full"><h2>같은 조건으로 비교했습니다</h2><ul class="du-how"><li><b>입금과 출금</b><span>넣거나 뺀 돈, 계좌끼리 옮긴 돈은 수익에 넣지 않았습니다.</span></li><li><b>추천의 시작</b><span>추천이 나온 뒤 처음 마감한 미국 증시 종가에 산 것으로 봅니다. 구성이 바뀌면 새 구성은 바뀐 날부터만 적용합니다.</span></li><li><b>비용</b><span>사고팔 때마다 금액의 ${(doc.cost * 100).toFixed(1)}%를 양쪽 모두에서 뺐습니다. 세금과 남은 현금은 계산하지 않았습니다.</span></li></ul>
      ${ask.length ? `<details><summary>매도 가격을 알려 주시면 더 정확해집니다 (${ask.length}건)</summary><p>증권사 앱의 거래 내역에서 아래 매매가 보이도록 캡처해 대화창에 올려 주세요.</p><ul class="du-ask" ${OFF}>${ask.map((x) => `<li><b>${esc(ctx.nameOf(x.account))}</b><span>${esc(ctx.nameK(x.ticker))} ${x.qty}주 ${x.side === 'sell' ? '매도' : '매수'}</span><span>${x.from === x.to ? md(x.to) : `${md(x.from)} ~ ${md(x.to)}`}</span></li>`).join('')}</ul></details>` : ''}</div>
  </div></div>`;
}

/* ------------------------------------------------------------------ 누르기 */
let ST = null, RO = null;
const load = () => { try { return JSON.parse(localStorage.getItem(KEY) || 'null'); } catch { return null; } };
export function duelScreen(box, doc, ctx) {
  const ok = doc && arr(doc.days).length && arr(doc.acc).length;
  if (ok) ST = restore(doc, ST || load());
  const paint = () => {
    const y = scrollY;
    box.innerHTML = duelHtml(doc, ST, ctx); RO?.disconnect(); if (!ok) return;
    const el = box.querySelector('.du-chart'), v = el && build(doc, ST, ctx.nameOf);
    if (el) {
      const draw = () => { const w = Math.floor(el.clientWidth); if (!w || el.dataset.w === `${w}`) return; el.dataset.w = w; el.innerHTML = chart(v, w, w < 560 ? 300 : Math.max(380, Math.floor(el.clientHeight))); };
      draw(); RO = new ResizeObserver(draw); RO.observe(el);
    }
    scrollTo(0, y);
  };
  paint(); if (!ok) return;
  box.onclick = (e) => {
    const b = e.target.closest('.du button'); if (!b) return; const d = b.dataset, flip = (L, i) => (L.includes(i) ? L.filter((x) => x !== i) : [...L, i]);
    const key = Object.keys(d).find((k) => /^d[pbagstf]$/.test(k)); if (!key) return;
    if (key === 'dp') ST.ports = flip(ST.ports, d.dp);
    else if (key === 'db') ST.bench = !ST.bench;
    else if (key === 'da') { const n = flip(ST.accs, d.da); if (n.length) ST.accs = n; }
    else if (key === 'dg') { const known = doc.acc.filter((a) => a.pnl.length).map((a) => a.id); ST.accs = ctx.groups.map(([, ids]) => ids.filter((i) => known.includes(i))).filter((x) => x.length)[+d.dg]; }
    else if (key === 'ds') ST.split = d.ds === '1';
    else if (key === 'dt') ST.per = d.dt;
    else ST.focus = d.df;
    try { localStorage.setItem(KEY, JSON.stringify(ST)); } catch { /* 저장 못 해도 이번 화면엔 적용 */ }
    const v0 = b.dataset[key]; paint(); box.querySelector(`[data-${key}="${CSS.escape(v0)}"]`)?.focus({ preventScroll: true });
  };
}
