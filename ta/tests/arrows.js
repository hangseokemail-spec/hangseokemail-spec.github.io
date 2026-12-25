// 지표 화살표 시험: node ta/tests/arrows.js [몇 번째 묶음/묶음 수]
// ① 뒤의 봉을 잘라도 그 앞 화살표가 같다(앞날을 보지 않음)  ② 화면 파일의 창이 하루씩 밀려도 지난 화살표가 그대로다
// ③ 앞 값(carry.py)으로 이어 셈한 선이 긴 시세 전체로 셈한 선과 같다  ④ 규칙을 따로 짠 셈과 같다
const path = require('path'), {execFileSync} = require('child_process'); global.window = {}; require('../chart.js');
const S = window.seoksChart, KEYS = Object.keys(S.RULE), P = process.argv[2] || '0/1', nz = v => v != null && Number.isFinite(v);
const cut = (C, a, b) => Object.fromEntries(['t', 'o', 'h', 'l', 'c', 'v'].map(k => [k, C[k].slice(a, b)]));
const run = (C, tf) => { const I = S.calc(C); return [I, Object.fromEntries(KEYS.map(k => [k, S.arrows(k, C, I, tf).map(e => C.t[e.i] + (e.u ? '매수' : '매도'))]))] };
const R = {종목기간: 0, 화살표: 0, 앞날봄: 0, 지난화살표바뀜: 0, 이은값다름: 0, 앞값어긋남: 0, 규칙다름: 0}; let worst = 0;
const plain = (I, C, end) => { const X = {}, g = (k, f) => X[k] = C.t.map((t, i) => i && i < C.t.length - end ? [t, f(i)] : 0).filter(e => e && e[1]).map(([t, u]) => t + (u > 0 ? '매수' : '매도'));
  const cr = (a, b) => i => { let p = i - 1; while (p >= 0 && nz(a[p]) && nz(b[p]) && a[p] === b[p]) p--; if (p < 0 || !nz(a[p]) || !nz(b[p]) || !nz(a[i]) || !nz(b[i])) return 0; return a[p] < b[p] && a[i] > b[i] ? 1 : a[p] > b[p] && a[i] < b[i] ? -1 : 0 };
  const lv = (a, lo, hi) => i => !nz(a[i - 1]) ? 0 : a[i - 1] < lo && a[i] >= lo ? 1 : a[i - 1] > hi && a[i] <= hi ? -1 : 0;
  g('macd', cr(I.macd, I.sig)); g('obv', cr(I.obv, I.obvm)); g('rsi', lv(I.rsi, 30, 70)); g('mfi', lv(I.mfi, 20, 80));
  g('sto', i => { const x = cr(I.k, I.d)(i); return x > 0 && I.k[i - 1] < 20 || x < 0 && I.k[i - 1] > 80 ? x : 0 }); g('adx', i => I.adx[i] > 20 ? cr(I.pdi, I.mdi)(i) : 0); return X };
execFileSync('python3', [path.join(__dirname, 'arrows_cases.py'), P], {maxBuffer: 2 ** 30}).toString().trim().split('\n').forEach(line => { const {f, tf, days, full} = JSON.parse(line), end = tf === 'd' ? 0 : 1; R.종목기간++;
  const F = S.calc(full), out = days.map(C => run(C, tf)), [I, A] = out[3], C = days[3], L = full.t.length, n = C.t.length;
  KEYS.forEach(k => R.화살표 += A[k].length);
  for (const x of ['macd', 'sig', 'rsi', 'pdi', 'mdi', 'adx']) I[x].forEach((v, i) => { const e = Math.abs(v - F[x][L - n + i]) / Math.max(1e-9, Math.abs(F[x][L - n + i]), x === 'macd' || x === 'sig' ? C.c[i] * .001 : 1); worst = Math.max(worst, e); if (!(e < 1e-5)) R.앞값어긋남++ });
  for (const m of [1, 9, 40]) { const B = run({...cut(C, 0, n - m), z: C.z}, tf)[1], stop = C.t[n - m - end]; KEYS.forEach(k => { if (A[k].filter(x => x.slice(0, 10) < stop).join() !== B[k].join()) R.앞날봄++ }) }
  // 지난 파일의 화살표와 오늘 파일의 화살표를 겹치는 날짜에서 견준다. 앞의 25봉은 20봉 평균이 아직 없는 자리다
  days.slice(0, 3).forEach((O, q) => { const from = C.t[25], to = O.t[O.t.length - 1 - end], w = X => X.filter(x => x.slice(0, 10) >= from && x.slice(0, 10) <= to).join(); KEYS.forEach(k => { if (w(out[q][1][k]) !== w(A[k])) R.지난화살표바뀜++ }) });
  days.slice(1).forEach(D => { if (!D.next) return R.이은값다름++; for (const k in D.z) if (Math.abs(D.next[k] / (k === 'adx' ? 1 : D.k) - D.z[k]) > 1e-5 * Math.max(Math.abs(D.z[k]), D.c[0] * .001)) R.이은값다름++ });
  const p = plain(I, C, end); KEYS.forEach(k => { if (p[k].join() !== A[k].join()) R.규칙다름++ }) });
console.log(JSON.stringify(R), '선의 가장 큰 차이', worst.toExponential(1));
process.exit(R.종목기간 && !(R.앞날봄 || R.지난화살표바뀜 || R.이은값다름 || R.앞값어긋남 || R.규칙다름) ? 0 : 1);
