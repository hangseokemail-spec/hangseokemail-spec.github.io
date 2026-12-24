/* 장중 계산: 지금 주가 하나로 오늘 봉을 붙여 기술적 분석, 회사 가치, 종합한 답과 점수를 다시 낸다.
   재료는 core/pb/live.py가 하루 한 번 적는 live.json, 시세는 서버의 /quote(1분 묶음). AI는 부르지 않는다.
   규칙은 파이썬(ta/rules.py, ta/score.py, fund/engine, core/pb/policy.py)이 주인이고, core/pb/test_live.py가 두 계산이 같은지 견준다. */
{
const SRC = 'https://picker-api.3-34-169-45.sslip.io/quote?t=', ONCE = 120;
const clip = x => Math.max(0, Math.min(1, x)), r1 = x => Math.round((x + Number.EPSILON) * 10) / 10;
const NY = new Intl.DateTimeFormat('en-CA', {timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23', weekday: 'short'});
const ny = ms => { const o = Object.fromEntries(NY.formatToParts(new Date(ms)).map(p => [p.type, p.value])); return {day: `${o.year}-${o.month}-${o.day}`, min: +o.hour * 60 + +o.minute, off: /Sat|Sun/.test(o.weekday)} };
const open = (ms = Date.now()) => { const n = ny(ms); return !n.off && n.min >= 570 && n.min <= 980 };   // 장 마감 뒤 20분까지는 마지막 값을 받는다

/* x가 과거 분포에서 몇 번째 자리인가(ta/score.py place) */
const place = (x, K) => { let k = 0; while (k < K.length && K[k] <= x) k++; if (!k) return 0; if (k === K.length) return 1; return (k - 1 + (x - K[k - 1]) / (K[k] - K[k - 1])) / (K.length - 1) };

const tech = (q, p, S) => {                                // q: 어제까지의 합계, p: 오늘 값 → 오늘 이 값으로 마감했을 때의 판정과 점수
  const [close, was, days, s199, ma20, mom, h251, s198, r, rr] = q, ma = (s199 + p) / 200, hi = Math.max(h251, p);
  const checks = [p > ma, ma > ma20, !!mom, p >= S.near * hi], state = checks.every(Boolean) ? 'buy' : p < S.sell * ma ? 'avoid' : 'wait';
  const line = S.sell * (s198 + p) / (200 - S.sell), x = Math.log(p / close), m = (r + x) / 60, vol = Math.sqrt(Math.max((rr + x * x) / 60 - m * m, 1e-10));
  const under = state === 'avoid', n = under ? (was === 'avoid' ? days : 0) + 1 : 0, v = place(vol, S.vol), g = place(p / line - 1, under ? S.under : S.over), calm = state === 'wait' ? 19 : 20;
  return {state, checks, ma, line, days: n,
    buy: r1([{buy: 70, wait: 40, avoid: 0}[state], calm * (1 - v), 10 * (under ? g : 1 - g)].reduce((a, b) => a + r1(b), 0)),
    sell: r1((under ? [70, 20 * v, 10 * Math.min(n, 60) / 60] : [0, 20 * v, 19 * (1 - g)]).reduce((a, b) => a + r1(b), 0))};
};
const settled = q => ({state: q[1], days: q[2], buy: q[10], sell: q[11]});     // 종가로 확정된 값

const BUY = .09, AVOID = .065, RF = .05, W = [.30, .20, .25, .25];             // fund/engine/score.py
const BAND = {buy: {buy: [70, 100, BUY, .15], wait: [40, 70, AVOID, BUY], avoid: [0, 40, .02, AVOID]}, sell: {sell: [70, 100, RF, .02], trim: [40, 70, RF, .02], hold: [0, 40, .12, RF]}};
const fund = (q, p) => {
  const [pts, buy, avoid, rf, over, ar] = q, L = Math.log(p); let i = 1; while (i < pts.length - 1 && pts[i][0] < p) i++;
  const [a, b] = [pts[i - 1] || pts[0], pts[i] || pts[0]], er = a === b ? a[1] : a[1] + (b[1] - a[1]) * (L - Math.log(a[0])) / (Math.log(b[0]) - Math.log(a[0]));
  const entry = buy != null && p <= buy ? 'buy' : avoid == null || p <= avoid ? 'wait' : 'avoid', holder = rf != null && p > rf ? over : 'hold';
  const score = (side, v) => { const [lo, hi, x, y] = BAND[side][v], half = (hi - lo) / 2;
    const s = r1(lo + half * clip((er - x) / (y - x))) + W.reduce((t, w, k) => t + r1(half * w * (side === 'buy' ? ar[k] : 100 - ar[k]) / 100), 0);
    return r1(['wait', 'trim', 'avoid', 'hold'].includes(v) ? Math.min(s, hi - .1) : s) };
  return {er, entry, holder, buy: score('buy', entry), sell: score('sell', holder)};
};

const soon = (date, today, n) => { if (!date) return false; const d = (Date.parse(date) - Date.parse(today)) / 864e5; return d >= 0 && d <= n };
/* 한 회사의 답. t는 tech나 settled의 결과. today는 한국 날짜 */
const decide = (J, f, t, next, today) => {
  let e = J.answers.entry[f.entry + t.state]; if (e === 'buy' && soon(next, today, J.event_days)) e = 'wait';
  return {entry: e, holder: J.answers.holder[f.holder + t.state]};
};
/* 지금 값에서 gap만큼 떨어진 값에 한 달 안에 닿은 과거 비율(core/pb/watch.py reach) */
const reach = (J, gap, vol) => {
  if (gap <= -1 || !(vol > 0)) return 0; const P = J.reach[gap > 0 ? 'up' : 'down'], z = Math.abs(Math.log1p(gap)) / vol / Math.sqrt(J.span);
  if (z <= P[0][0]) return P[0][1]; for (let i = 1; i < P.length; i++) if (z <= P[i][0]) { const [a, p] = P[i - 1], [b, q] = P[i]; return p + (q - p) * (z - a) / (b - a) } return P[P.length - 1][1];
};

/* 시세 받기: [가격, 전일 대비 %, 시각(초), 전일 종가, 시가, 고가, 저가]. 묶음 하나가 실패해도 나머지는 쓴다 */
const quotes = async list => {
  const parts = []; for (let i = 0; i < list.length; i += ONCE) parts.push(list.slice(i, i + ONCE));
  const got = await Promise.all(parts.map(p => fetch(SRC + encodeURIComponent(p.join(',')), {cache: 'no-store'}).then(r => r.ok ? r.json() : null).catch(() => null)));
  return Object.assign({}, ...got.map(g => g?.q || {}));
};
/* 이 시세로 다시 계산해도 되는가. today: 오늘 봉을 붙인다, close: 이미 종가로 확정된 날의 값, stale: 재료가 하루 넘게 밀림, odd: 전일 종가가 달라 분할 등이 의심됨 */
const kind = (J, q, v) => {
  if (!v || !(v[0] > 0) || !v[2]) return null; const d = ny(v[2] * 1000).day;
  if (d <= J.asof) return 'close'; if (d !== J.next) return 'stale';
  return v[3] && Math.abs(v[3] / q[0] - 1) > .02 ? 'odd' : 'today';
};
const PBLive = {tech, settled, fund, decide, reach, quotes, kind, ny, open};
if (typeof module !== 'undefined') module.exports = PBLive; else window.PBLive = PBLive;
}
