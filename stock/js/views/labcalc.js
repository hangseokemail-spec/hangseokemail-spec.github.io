// 전략 실험실 새 화면의 계산 — 화면과 떨어져 있어 node에서 시험할 수 있다. core의 계산식은 부르기만 한다.
import { runBacktest } from '../core/engine.js';
import { drawdown } from '../core/metrics.js';
import { monteCarlo } from '../core/montecarlo.js';
import { assetInfo } from '../core/data.js';
import { dayToYm, ymDiff, ymAdd, ymToIso } from '../core/dates.js';

/** 크게 빠졌던 때(시작 달 ~ 끝 달) */
export const CRISES = [
  { t: '2008 금융위기', a: 200710, b: 200903 }, { t: '2018 연말 급락', a: 201809, b: 201812 },
  { t: '2020 코로나', a: 202002, b: 202004 }, { t: '2022 금리 인상', a: 202201, b: 202212 }, { t: '2025 관세 충격', a: 202502, b: 202504 },
];
export const idxOfYm = (days, ym) => { for (let i = 0; i < days.length; i++) if (dayToYm(days[i]) >= ym) return i; return days.length - 1; };

/** 날마다 잰 낙폭: {dd, mdd, at} */
export const dailyDD = (twr) => drawdown(Array.from(twr));
/** 위기 때 가장 깊었던 낙폭. 자료가 위기 한 달 전부터 없으면 null */
export function crisisDepths(run) {
  const { dd } = dailyDD(run.twr), ym0 = dayToYm(run.days[0]), out = [];
  const ym = Array.from(run.days, dayToYm);
  for (const c of CRISES) {
    if (ym0 >= c.a) { out.push(null); continue; }
    let m = 0; for (let i = 0; i < ym.length; i++) if (ym[i] >= c.a && ym[i] <= c.b && dd[i] < m) m = dd[i];
    out.push(m);
  }
  return out;
}
/** 시작 달마다 N년 뒤까지의 수익(전체). 반환 [{ym(시작), v, b}] */
export function rollingWins(A, B, years) {
  const H = years * 12, mb = new Map(B.map((m) => [m.ym, m.t])), rows = [];
  for (let i = 0; i + H < A.length; i++) {
    const a = A[i], z = A[i + H]; if (!mb.has(a.ym) || !mb.has(z.ym)) continue;
    rows.push({ ym: a.ym, end: z.ym, v: Math.pow(z.t / a.t, 1 / years) - 1, b: Math.pow(mb.get(z.ym) / mb.get(a.ym), 1 / years) - 1 });
  }
  return { rows, win: rows.filter((r) => r.v > r.b).length, n: rows.length };
}
export const monthlyRets = (M) => { const r = []; for (let i = 1; i < M.length; i++) r.push(M[i].t / M[i - 1].t - 1); return r; };
/** 앞으로 years년: 지난 월수익을 열두 달씩 이어 뽑아 2,000번 */
export function forecast(M, { years = 10, initial, flow = null }) {
  const rets = monthlyRets(M);
  if (rets.length < 36) return { why: '지난 자료가 3년보다 짧아 앞날을 가늠하기 어려워요.' };
  return { ...monteCarlo(rets, { years, initial, flow }), months: rets.length };
}
/** 적립·인출(엔진 flow) → monteCarlo flow */
export function mcFlow(f) { return f?.amount && f.type !== 'withdrawPct' ? { amount: f.amount, freq: f.freq, growth: +f.growth || 0 } : null; }

/** 시간가중 지수와 입출금 → 평가액 */
export function applyFlows(twr, flows, initial) {
  const v = new Float64Array(twr.length); v[0] = initial;
  for (let i = 1; i < twr.length; i++) v[i] = Math.max(0, v[i - 1] * (twr[i] / twr[i - 1]) + (flows?.[i] || 0));
  return v;
}
/** 월말만 뽑기(엔진 monthly와 같은 모양) */
export function toMonthly(days, twr, value) {
  const out = [];
  for (let i = 0; i < days.length; i++) if (i === days.length - 1 || dayToYm(days[i + 1]) !== dayToYm(days[i])) out.push({ ym: dayToYm(days[i]), t: twr[i], v: value[i] });
  return out;
}
/** 처음 돈의 절반은 바로, 나머지 절반은 석 달 뒤에 넣기(그동안은 이자 없는 현금) */
export function halfFirst(res, initial) {
  const n = res.days.length, t0 = res.twr[0], ym3 = ymAdd(dayToYm(res.days[0]), 3);
  let k = 0; while (k < n - 1 && dayToYm(res.days[k + 1]) <= ym3) k++;
  const h = initial / 2, twr = new Float64Array(n), value = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    const g = res.twr[i] / t0, late = i < k ? 1 : res.twr[i] / res.twr[k];
    twr[i] = 0.5 * g + 0.5 * late;
    value[i] = Math.max(0, res.value[i] - h * g + h * late);
  }
  return { days: res.days, twr, value, startYm: res.startYm, endYm: res.endYm, monthly: toMonthly(res.days, twr, value) };
}
/** 시작 달마다 1년 뒤, 한 번에 산 쪽이 나누어 산 쪽보다 나았던 횟수 */
export function lumpBetter(M) {
  let win = 0, n = 0;
  for (let i = 0; i + 12 < M.length; i++) { const a = M[i + 12].t / M[i].t, b = 0.5 * a + 0.5 * (M[i + 12].t / M[i + 3].t); n++; if (a > b) win++; }
  return { win, n };
}
/** 두 지수를 w:1−w로 섞고 달마다 비중 맞추기 */
export function blend(A, B, w) {
  const n = A.days.length, twr = new Float64Array(n), bAt = new Map(Array.from(B.days, (d, i) => [d, B.twr[i]]));
  let b = B.twr[0], a0 = A.twr[0], b0 = null, base = 1;
  const bv = Array.from(A.days, (d) => { if (bAt.has(d)) b = bAt.get(d); return b; });
  b0 = bv[0]; twr[0] = 1;
  for (let i = 1; i < n; i++) {
    twr[i] = base * ((1 - w) * (A.twr[i] / a0) + w * (bv[i] / b0));
    if (i < n - 1 && dayToYm(A.days[i + 1]) !== dayToYm(A.days[i])) { base = twr[i]; a0 = A.twr[i]; b0 = bv[i]; }
  }
  return twr;
}

const REB_TO = { M: ['A', '해마다 한 번만 맞추기', '지금은 매달 맞춰요. 해마다 한 번이면 이렇게 돼요'] };
/** '이렇게 바꿨다면' 넷 중 하나를 계산한다. ctx = {strat, res} (같은 기간) → {run} 또는 {why} */
export function whatIfList(strat, th = -15) {
  const one = strat.kind !== 'rank' && strat.assets.filter((a) => +a.w > 0).length < 2;
  const krOnly = strat.kind === 'rank' ? /^KR/.test(strat.rank?.group) : strat.assets.every((a) => assetInfo(a.key)?.m === 'KR');
  const low = krOnly ? '279540' : 'USMV', lowName = krOnly ? '국내 최소변동성 ETF' : '미국 최소변동성 ETF(USMV)';
  const rankM = strat.kind === 'rank' && strat.rebalance === 'M';
  const [rb, rn, rd] = rankM ? ['Q', '석 달마다 바꾸기', '종목을 달마다 대신 석 달에 한 번 바꿔요'] : strat.rebalance === 'M' ? REB_TO.M : strat.kind === 'rank' ? ['M', '매달 새로 고르기', '종목을 달마다 다시 골라 담아요'] : ['M', '비중을 매달 맞추기', '비중이 틀어지면 달마다 처음대로 돌려놔요'];
  return [
    { id: 'reb', name: rn, desc: rd, why: one ? '한 종목만 담아서 맞출 비중이 없어요' : null, strat: { ...strat, rebalance: rb } },
    { id: 'sell', name: '빠질 때 팔기', desc: `${Math.abs(th)}% 빠지면 팔고, 10개월 평균을 넘으면 다시 사요`,
      strat: { ...strat, timing: { kind: 'switch', signal: 'self', sell: { type: 'dd', th, op: 'below' }, buy: { type: 'ma', n: 10, unit: 'm', op: 'above' }, to: krOnly ? '153130' : 'BIL', check: 'D' } } },
    { id: 'half', name: '절반만 먼저 사기', desc: '처음 돈의 나머지 절반은 석 달 뒤에 사요', why: strat.flow?.type === 'withdrawPct' ? '비율로 꺼내 쓰는 조건에서는 계산하지 않아요' : null, half: true },
    { id: 'low', name: '변동성이 작은 주식 섞기', desc: `${lowName}를 20% 섞어요`, low },
  ];
}
export async function runWhatIf(w, strat, res) {
  if (w.why) return { why: w.why };
  if (w.half) return { run: halfFirst(res, strat.initial), extra: lumpBetter(res.monthly) };
  if (w.low) {
    const a = assetInfo(w.low), have = strat.kind !== 'rank' && strat.assets.length === 1 && strat.assets[0].key === w.low;
    if (!a) return { why: '최소변동성 ETF 자료를 찾지 못했어요' };
    if (have) return { why: '이미 최소변동성 ETF만 담고 있어요' };
    const lowStrat = { ...strat, kind: 'static', rank: null, timing: null, assets: [{ key: w.low, w: 100 }], rebalance: 'none', start: ymToIso(res.startYm), end: ymToIso(res.endYm), flow: { amount: 0, freq: 'M', growth: 0 } };
    const B = await runBacktest(lowStrat);
    if (B.startYm > res.startYm) return { why: `${w.low === 'USMV' ? 'USMV' : a.n}가 ${Math.floor(B.startYm / 100)}년에 나와 이 기간은 시험할 수 없어요` };
    const twr = blend(res, B, 0.2), value = applyFlows(twr, res.flows, strat.initial);
    return { run: { days: res.days, twr, value, startYm: res.startYm, endYm: res.endYm, monthly: toMonthly(res.days, twr, value) } };
  }
  const run = await runBacktest({ ...w.strat, start: ymToIso(res.startYm), end: ymToIso(res.endYm) });
  if (run.startYm > res.startYm) return { why: `${Math.floor(run.startYm / 100)}년부터만 시험할 수 있어 기간이 맞지 않아요` };
  return { run };
}
/** 시세가 있는 처음부터 다시 돌리기(위기·시작 달·앞날 물음의 재료) */
export async function longRun(strat, flowless = true) {
  return runBacktest({ ...strat, start: '1985-02', flow: flowless ? { amount: 0, freq: 'M', growth: 0 } : strat.flow });
}
/** 자료가 늦게 시작하는 이유: 가장 늦게 나온 종목 */
export function lateBy(strat) {
  if (strat.kind === 'rank') return null;
  const l = strat.assets.map((a) => ({ k: a.key, a: assetInfo(a.key) })).filter((x) => x.a?.s).sort((p, q) => q.a.s - p.a.s)[0];
  return l ? { k: l.k, n: l.a.m === 'US' ? l.k : l.a.n, y: Math.floor(l.a.s / 10000) } : null;
}
export const yearsOf = (res) => ymDiff(res.startYm, res.endYm) / 12;
