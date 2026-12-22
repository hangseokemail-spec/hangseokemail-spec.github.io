/* 만약에 셈: 화면을 모른다. 다른 앱의 탭에서도 이 파일과 data/만 있으면 같은 답이 나온다.
     const W = WhatIf('/whatif/'); await W.open(); await W.ready(['spx', -.1]);
     W.est(W.by.get('NVDA'), 'spx', -.1, true)  → {m: 가운데, h: 폭의 반, b: 민감도}
   k: rate·oil·fx·spx·sox, v: 충격(금리만 %p, 나머지는 비율), w: 미국 자산을 원화로. 규칙과 성적은 core/whatif/PROTOCOL.md */
window.WhatIf = (base = '') => {
let I, by; const D = {}, side = v => v > 0 ? 'up' : 'dn';
const open = () => fetch(`${base}data/index.json`, {cache: 'no-cache'}).then(r => { if (!r.ok) throw Error(r.status); return r.json() }).then(j => { I = j; by = new Map(j.t.map((r, i) => [r[0], i])); return j });

/* ── 자료: 민감도는 충격마다 하나, 사례는 충격과 방향마다 하나. 필요할 때 받는다 ── */
const wait = {}, need = name => D[name] ? null : wait[name] ??= fetch(`${base}data/${name}.json?v=${encodeURIComponent(I.made)}`).then(r => { if (!r.ok) throw Error(r.status); return r.json() }).then(j => { D[name] = j }).finally(() => delete wait[name]);
const ready = (...ks) => Promise.all(ks.flatMap(([k, v]) => [need(k), need(`${k}_${side(v)}`)]));

/* ── 셈: 가운데 = 민감도 × 충격, 폭은 설명되지 않는 출렁임(PROTOCOL.md) ── */
const wmul = (k, v) => 1 + .24 * (Math.min(4, Math.max(1, Math.abs(v) / I.least[k])) - 1), wide = () => I.wide || 1;   // wide: 시험에서 덜 들어온 만큼 넓힌 배수
const est = (i, k, v, w) => {                              // w: 미국 자산을 원화로
  const d = D[k], us = I.t[i][2] === 'US', b = (w && us ? d.bw : d.b)[i], s = (w && us ? d.sw : d.s)[i];
  return b == null || s == null ? null : {m: Math.max(-1, b * v), h: s * wmul(k, v) * wide(), b};
};
const lo = e => Math.max(-1, e.m - e.h), hi = e => e.m + e.h;
const EP = (k, v) => I.eps[k][side(v)];
const near = (k, v) => EP(k, v).map((e, j) => [e, j]).filter(([e]) => { const q = e[2] / v; return q >= 2 / 3 && q <= 1.5 });
const past = (i, k, v, j, w) => {                          // 그 사례 때 실제로 움직인 폭
  const a = D[`${k}_${side(v)}`][i], x = j < a[0] ? null : a[j - a[0] + 1]; if (x == null) return null;
  const f = EP(k, v)[j][3]; return w && I.t[i][2] === 'US' ? (f == null ? null : (1 + x / 1000) * (1 + f / 1000) - 1) : x / 1000;
};
const basket = (L, k, v, w) => {                           // L: [[종목 번호, 비중]] — 폭은 서로 다르게 움직인 만큼 줄이고, 넓힌 배수는 한 종목에 쏠린 만큼만 준다
  const E = L.map(([i, q]) => [i, q, est(i, k, v, w)]).filter(x => x[2]), Q = E.reduce((a, x) => a + x[1], 0); if (!Q) return null;
  const m = E.reduce((a, x) => a + x[1] * x[2].m, 0) / Q, one = E.reduce((a, x) => a + (x[1] / Q) ** 2, 0), h = E.reduce((a, x) => a + x[1] * x[2].h, 0) / Q / wide() * (1 + (wide() - 1) * one), ep = EP(k, v);
  const U = E.map(([i, q, e]) => ep.map((x, j) => { const y = past(i, k, v, j, w); return y == null ? null : y - e.b * x[2] }));
  const rms = U.map(u => { const z = u.filter(x => x != null); return z.length ? Math.sqrt(z.reduce((a, x) => a + x * x, 0) / z.length) : 0 });
  let n = 0, A = 0, B = 0;
  ep.forEach((_, j) => { let q = 0, a = 0, b = 0; E.forEach((x, r) => { if (U[r][j] != null) { q += x[1]; a += x[1] * U[r][j]; b += x[1] * rms[r] } }); if (q) { n++; A += (a / q) ** 2; B += (b / q) ** 2 } });
  return {m, h: h * (n >= 8 && B ? Math.min(1, Math.sqrt(A / B)) : 1)};
};
const has = (k, v) => !!(D[k] && D[`${k}_${side(v)}`]);
return {open, ready, has, est, lo, hi, near, past, basket, side, events: EP, get I() { return I }, get by() { return by }};
};
