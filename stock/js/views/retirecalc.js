// 노후 설계 새 화면의 계산 — core/plan.js의 결과(computePlan)를 재료로 확률과 '나쁜 일'만 따로 돌린다. node에서 시험할 수 있다.
import { computePlan, defaultPensionYear, legacyNominal } from '../core/plan.js';
import { mulberry } from '../core/montecarlo.js';

const mr = (pct) => Math.pow(1 + (+pct || 0) / 100, 1 / 12) - 1;
const segRate = (segs, y) => +(segs.find((s) => s.from <= y && (s.to == null || y <= s.to)) || segs[segs.length - 1]).rate || 0;
/** 모으는 동안 수익률의 평균(%, 해마다 같은 무게) */
export function avgRate(p) { const n = Math.max(1, Math.round(p.retireAge - p.age)); let t = 0; for (let y = 1; y <= n; y++) t += segRate(p.accSegs, y); return t / n; }
/** 눈금 넷을 계획에 얹기. rate는 평균을 이만큼으로(구간이 여럿이면 모두 같은 폭으로 올리고 내림) */
export function withSliders(p, w) {
  const q = { ...p, monthly: w.monthly, retireAge: w.retireAge, expenseToday: w.expenseToday };
  const d = w.rate - avgRate(p);
  q.accSegs = Math.abs(d) < 0.005 ? p.accSegs : p.accSegs.map((s) => ({ ...s, rate: +(+s.rate + d).toFixed(2) }));
  if (w.retireAge !== p.retireAge) q.pensions = (p.pensions || []).map((x) => (x.yearAuto ? { ...x, startYear: defaultPensionYear(x.kind, p.age, w.retireAge).year } : x));
  if (q.endAge <= q.retireAge) q.endAge = q.retireAge + 1;
  return q;
}
export const quick = (p) => computePlan({ ...p, _noAlt: true });
export const lasts = (p) => quick(p).lp.depletionAge == null && quick(p).gap >= -1;

/** 달마다 넣고 꺼내는 돈과 계획 수익률(computePlan 경로에서 되짚어 규칙이 어긋날 수 없게) */
export function flowsOf(p, r = quick(p)) {
  const Mr = Math.round((p.retireAge - p.age) * 12), path = r.lp.accPath, rows = r.lp.rows, inR = new Float64Array(Mr), add = new Float64Array(Mr);
  for (let m = 1; m <= Mr; m++) { inR[m - 1] = mr(segRate(p.accSegs, Math.floor((m - 1) / 12) + 1)); add[m - 1] = path[m] - path[m - 1] * (1 + inR[m - 1]); }
  const outR = Float64Array.from(rows, (x) => mr(segRate(p.decSegs, Math.floor(x.k / 12) + 1))), net = Float64Array.from(rows, (x) => x.net);
  return { Mr, B0: path[0], inR, add, outR, net, rows };
}
/** 월별로 한 번 돌리기(from·start를 주면 그 달 그 금액에서 이어서). rAt(달 번호 0부터, 계획 수익률) → 그달 수익률. 반환 {end, dep(은퇴 뒤 몇째 달에 바닥, 없으면 null), path} */
export function run(F, { rAt = (_, r) => r, addAt = null, netAt = null, keep = false, from = 0, start = F.B0 } = {}) {
  let B = start; const path = keep ? [B] : null;
  for (let m = from; m < F.Mr; m++) { B = B * (1 + rAt(m, F.inR[m])) + (addAt ? addAt(m, F.add[m]) : F.add[m]); if (B < 0) B = 0; if (keep) path.push(B); }
  for (let k = Math.max(0, from - F.Mr); k < F.net.length; k++) { const n = netAt ? netAt(k, F.net[k]) : F.net[k]; if (B < n) { if (keep) path.push(0); return { end: 0, dep: k, path }; } B = (B - n) * (1 + rAt(F.Mr + k, F.outR[k])); if (keep) path.push(B); }
  return { end: B, dep: null, path };
}
/** 바닥나는 나이(소수, 끝까지 남으면 null) */
export const ageOf = (p, o) => (o.dep == null ? null : p.retireAge + o.dep / 12);

/** 나쁜 일 셋. 반환 [{id, name, age(null=끝까지), end}] — 계획 그대로, 하나씩, 셋 다 */
export function badDays(p) {
  const F = flowsOf(p), infl = (+p.inflation || 0) / 100;
  const crash = Math.pow(1 - 0.37, 1 / 12) - 1;
  const restAge = p.age < 50 && p.retireAge > 50 ? 50 : p.age, r0 = Math.round((restAge - p.age) * 12);
  const rAt = (m, r) => (m >= F.Mr && m < F.Mr + 12 ? crash : r);
  const addAt = (m, a) => (m >= r0 && m < r0 + 12 ? Math.min(0, a) - (+p.expenseToday || 0) * Math.pow(1 + infl, Math.floor(m / 12)) : a);
  const netAt = (k, n) => (p.retireAge + k / 12 >= 75 - 1e-9 ? n + 500000 * Math.pow(1 + infl, F.Mr / 12 + Math.floor(k / 12)) : n);
  const mk = (id, name, o) => { const x = run(F, o); return { id, name, age: ageOf(p, x), end: x.end }; };
  return [mk('plan', '계획 그대로', {}), mk('crash', '은퇴 첫해에 37% 하락', { rAt }), mk('rest', `${restAge}세에 한 해 쉬기`, F.Mr > r0 ? { addAt } : {}), mk('sick', '75세부터 병원비 매달 50만원', { netAt }), mk('all', '셋이 모두 겹치면', { rAt, addAt: F.Mr > r0 ? addAt : null, netAt })];
}

/** S&P 500 월수익을 열두 달씩 이어 뽑아, 넣은 수익률에 평균을 맞춘 뒤 끝까지 남은 비율 */
export function lastProb(p, rets, n = 600, seed = 7, F = flowsOf(p)) {
  const L = rets.map((r) => Math.log(1 + r)), mean = L.reduce((t, x) => t + x, 0) / L.length, H = F.Mr + F.net.length, rnd = mulberry(seed), N = L.length;
  const plan = new Float64Array(H); for (let m = 0; m < H; m++) plan[m] = Math.log(1 + (m < F.Mr ? F.inR[m] : F.outR[m - F.Mr]));
  const need = legacyNominal(p) || 0; let ok = 0;
  const x = new Float64Array(H);
  for (let i = 0; i < n; i++) {
    let j = 0, left = 0;
    for (let m = 0; m < H; m++) { if (!left) { j = Math.floor(rnd() * N); left = 12; } x[m] = Math.exp(L[j % N] - mean + plan[m]) - 1; j++; left--; }
    const o = run(F, { rAt: (m) => x[m] });
    if (o.dep == null && o.end >= need) ok++;
  }
  return ok / n;
}
/** 열에 여덟은 끝까지 남는 생활비(5만원 단위 내림). 없으면 null */
export function safeSpend(p, rets, hi) {
  let lo = 0, h = Math.max(hi || 0, 1e5) * 1.1;
  const ok = (e) => lastProb({ ...p, expenseToday: e }, rets, 200) >= 0.8;
  if (!ok(0)) return null;
  for (let k = 0; k < 8; k++) { const mid = (lo + h) / 2; if (ok(mid)) lo = mid; else h = mid; }
  return Math.floor(lo / 5e4) * 5e4;
}
/** 다른 셋은 그대로 두고 이 눈금만 움직여 끝까지 남게 하는 값. 없으면 null */
export function fit(p, w, key) {
  const ok = (v) => quick(withSliders(p, { ...w, [key]: v })).gap >= -1;
  if (key === 'retireAge') { for (let a = Math.max(p.age + 1, 50); a <= Math.min(75, p.endAge - 1); a++) if (ok(a)) return a; return null; }
  if (key === 'expenseToday') { const s = 1e4; let lo = 0, hi = 3000; if (!ok(0)) return null; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (ok(m * s)) lo = m; else hi = m; } return lo * s || null; }
  const s = key === 'monthly' ? 1e4 : 0.1, max = key === 'monthly' ? 1000 : 150;
  if (!ok(max * s)) return null; let lo = -1, hi = max; while (hi - lo > 1) { const m = (lo + hi) >> 1; if (ok(m * s)) hi = m; else lo = m; }
  return +(hi * s).toFixed(1);
}
