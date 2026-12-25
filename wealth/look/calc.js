/* 자산관리사 새 화면의 셈(화면은 view.js, 자료 모으기는 data.js). 종목·금액을 적지 않는다. 시험 core/wealth/test_look.mjs
   PX = {d:[YYYYMMDD…], s:{티커:[원화, 배당 포함 지수 또는 null]}} — 계좌마다 하나. 보유가 바뀌면 비중만 다시 넣는다 */
const DAY = 864e5;
const day = (n) => new Date(Date.UTC(Math.floor(n / 1e4), Math.floor(n / 100) % 100 - 1, n % 100));
const num = (t) => { const x = new Date(t); return x.getUTCFullYear() * 1e4 + (x.getUTCMonth() + 1) * 100 + x.getUTCDate(); };

/** 허브 stock/data/px 한 파일({d0, dd, c, dv}) → {d, v}. 배당을 다시 넣은 지수 */
export function series(f) {
  let t = +day(f.d0); const d = [f.d0], dv = new Map((f.dv || []).map(([k, a]) => [+k, a]));
  for (const g of f.dd) { t += g * DAY; d.push(num(t)); }
  const v = [1], late = [...dv.keys()].sort((a, b) => a - b); let j = 0;
  for (let i = 1; i < f.c.length; i++) { let add = 0; while (j < late.length && late[j] <= d[i]) { if (late[j] > d[i - 1]) add += dv.get(late[j]); j++; } v.push(v[i - 1] * (f.c[i] + add) / f.c[i - 1]); }
  return { d, v };
}
/** 달력 dates의 날마다 그날까지의 마지막 값. 시작 전은 null. lag=1이면 하루 전 값(미국 시세를 한국 날짜에 맞춤) */
export function onto(S, dates, lag = 0) { let i = -1; return dates.map((n) => { const x = lag ? num(+day(n) - DAY) : n; while (i + 1 < S.d.length && S.d[i + 1] <= x) i++; return i < 0 ? null : S.v[i]; }); }
const isKr = (t) => /^\d/.test(t);
/** 계좌 하나의 시세표. files = {티커: 파일}, fx = 원달러 파일, cal = 달력으로 쓸 파일({us, kr}) */
export function table(files, fx, cal, tickers, years = 5) {
  const T = tickers.filter((t) => files[t]), kr = T.some(isKr), C = (files.__s ||= {}), ser = (t, f) => (C[t] ||= series(f));
  const K = ser(kr ? '달력국내' : '달력미국', kr ? cal.kr : cal.us).d, end = Math.min(...T.map((t) => ser(t, files[t]).d.at(-1)), K.at(-1)), from = num(+day(end - years * 1e4) - 20 * DAY), d = K.filter((x) => x >= from && x <= end), R = ser('환율', { ...fx, dv: [] });
  const base = fx.c[0], won = (t, f, lag) => { const p = onto(ser(t, f), d, lag), r = onto(R, d, lag); return p.map((v, i) => (v == null || r[i] == null ? null : v * r[i] * base)); };
  const s = {}; for (const t of T) s[t] = isKr(t) ? onto(ser(t, files[t]), d) : won(t, files[t], kr ? 1 : 0);
  for (const b of ['QQQ', 'SPY']) s[b] ||= won(b, files[b], kr ? 1 : 0);
  return { d, s };
}

/* 고점에서 가장 많이 내린 폭과 그 날짜 */
const stat = (v, d) => { let hi = v[0], hd = d[0], dd = 0, a = d[0], b = d[0]; v.forEach((x, i) => { if (x > hi) { hi = x; hd = d[i]; } if (x / hi - 1 < dd) { dd = x / hi - 1; a = hd; b = d[i]; } });
  const cum = v[v.length - 1] / v[0] - 1, y = (day(d[d.length - 1]) - day(d[0])) / 31557600000; return { cum: cum * 100, year: y > 1.5 ? ((1 + cum) ** (1 / y) - 1) * 100 : null, mdd: dd * 100, hi: a, lo: b }; };
/* 정한 비중으로 사서 달이 바뀔 때마다 비중을 되돌린다 */
const path = (P, w, i0) => { const T = Object.keys(w), sum = T.reduce((s, t) => s + w[t], 0), out = [1]; let b = i0, v0 = 1;
  for (let i = i0 + 1; i < P.d.length; i++) { const v = v0 * T.reduce((s, t) => s + w[t] / sum * P.s[t][i] / P.s[t][b], 0); out.push(v); if (Math.floor(P.d[i] / 100) !== Math.floor(P.d[i - 1] / 100)) { b = i; v0 = v; } } return out; };
/** 비중 하나의 과거 모의 성과·상관·흔들림 몫. 시세가 없는 종목은 off에 이름을 남기고 뺀다 */
export function run(P, w0) {
  const all = Object.entries(w0).filter(([, v]) => v > 0), w = Object.fromEntries(all), has = (t) => P.s[t]?.some((v) => v != null), T = Object.keys(w).filter(has), n = P.d.length;
  if (!T.length || n < 2) return null;
  const first = Object.fromEntries(T.map((t) => [t, P.s[t].findIndex((v) => v != null)])), A = Object.keys(w), tot = A.reduce((s, t) => s + w[t], 0);
  const one = (ww, i0) => { const d = P.d.slice(i0), me = path(P, ww, i0), o = { d, me, st: stat(me, d), off: A.filter((t) => !(t in ww)), bench: {} }; o.offw = o.off.reduce((s, t) => s + w[t], 0) / tot * 100; for (const b of ['QQQ', 'SPY']) { const x = P.s[b].slice(i0).map((v, _, a) => v / a[0]); o.bench[b] = { v: x, st: stat(x, d) }; } return o; };
  const back = (y) => { const z = P.d[n - 1] - y * 1e4; let i = 0; while (i + 1 < n && P.d[i + 1] <= z) i++; return i; };
  const last = T.reduce((a, t) => (first[t] > first[a] ? t : a)), R = {}, y1 = back(1), part = (L) => Object.fromEntries(L.map((t) => [t, w[t]]));
  if (first[last] > y1 && first[last] < n - 1) R.all = { ...one(part(T), first[last]), from: T.filter((t) => first[t] === first[last]) };
  for (const y of [1, 3, 5]) { const i = back(y), L = T.filter((t) => first[t] <= i); if (L.length) R[y] = one(part(L), i); }
  const r = Object.fromEntries(T.map((t) => [t, P.s[t].slice(y1).map((v, i, a) => (i && a[i - 1] != null ? v / a[i - 1] - 1 : null))]));
  const both = (a, b) => r[a].map((v, i) => [v, r[b][i]]).filter(([x, y]) => x != null && y != null), mean = (q, k) => q.reduce((s, x) => s + x[k], 0) / q.length;
  const cross = (q) => { const x = mean(q, 0), y = mean(q, 1); return q.reduce((s, v) => s + (v[0] - x) * (v[1] - y), 0); };
  const cov = (a, b) => { const q = both(a, b); return q.length < 15 ? 0 : cross(q) / (q.length - 1); };
  const cor = (a, b) => { const q = both(a, b), sq = (k) => cross(q.map((v) => [v[k], v[k]])); return q.length < 15 ? 0 : cross(q) / Math.sqrt(sq(0) * sq(1)); };
  const m = Object.fromEntries(T.map((a) => [a, w[a] * T.reduce((s, b) => s + w[b] * cov(a, b), 0)])), M = T.reduce((s, t) => s + m[t], 0), zero = Object.fromEntries(A.map((t) => [t, 0]));
  const dd = { ...zero, ...Object.fromEntries(T.map((t) => { const i = Math.max(y1, first[t]); return [t, stat(P.s[t].slice(i), P.d.slice(i)).mdd]; })) };
  const pairs = T.flatMap((a, i) => T.slice(i + 1).map((b) => [a, b, cor(a, b)])).sort((x, y) => y[2] - x[2]);
  return { R, vol: Math.sqrt(Math.max(0, M) * 252) / tot * 100, risk: { ...zero, ...Object.fromEntries(T.map((t) => [t, M > 0 ? m[t] / M * 100 : 0])) }, dd, pairs, miss: A.filter((t) => !has(t)) };
}

/** ETF 속까지 따진 회사 비중. rows = [{id, w, etf?}], look = 장부 거울 etf_look.etfs. 돌려주는 w = 직접 + ETF 속, d = 직접 */
export function inside(rows, look = {}, same = {}) {
  const m = {}, put = (t, n, w, d) => { const k = same[t] || t, o = (m[k] ||= { t: k, n, w: 0, d: 0 }); o.w += w; o.d += d; };
  for (const r of rows) { const e = look[r.id]; if (e?.rows?.length) { for (const x of e.rows) if (/^[A-Z.\-]+$/.test(x.k)) put(x.k, x.n, r.w * x.w / 100, 0); } else if (!r.etf) put(r.id, r.nm, r.w, r.w); }
  return Object.values(m).sort((a, b) => b.w - a.w);
}

/** 은퇴 셈. 가정 b는 장부에서 온다: {need, add, rate, months, from, spans:[개월,개월], div, net, infl}. 금액은 만 원, 지금 돈의 가치 */
export function plan(b, ret) {
  const own = (need) => ret.segments.map((s) => Math.max(0, need - s.pension)), target = (need) => { const [x, y, z] = own(need); return (z * 12 / b.div + (x - z) * b.spans[0] + (y - z) * b.spans[1]) / b.net; };
  const grow = (r, add, stop = b.months) => { let v = ret.pool; const m = (1 + r / 100) ** (1 / 12), P = [v]; for (let i = 1; i <= stop; i++) { v = v * m + (i > b.from ? add : 0); P.push(v); } return P; }, real = (v, i) => v / b.infl ** (i / 12);
  const needRate = (goal, add, i) => { let lo = -5, hi = 60; for (let k = 0; k < 40; k++) { const m = (lo + hi) / 2; if (real(grow(m, add, i)[i], i) < goal) lo = m; else hi = m; } return hi; };
  const spendOf = (E) => { let lo = 0, hi = 20000; for (let k = 0; k < 50; k++) { const m = (lo + hi) / 2; if (target(m) < E) lo = m; else hi = m; } return hi; };
  return { own, target, grow, real, needRate, spendOf };
}
