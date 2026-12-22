/* 장중 값: 지금 주가를 오늘 봉으로 붙여 종목 화면의 판정과 점수를 다시 낸다.
   시세 받기와 판정 계산은 석스 콜의 /pb/live.js(PBLive)를 그대로 써서 두 앱의 답이 같다. 재료 숫자도 /pb/live.json에 있으면 그것을 쓰고,
   거기 없는 종목(ETF와 S&P 500 바깥)만 티커 파일의 종가로 같은 합계를 만든다. AI는 부르지 않는다. */
const taLive = (() => {
  const L = window.PBLive; let J;
  const load = () => J ??= fetch('/pb/live.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null);
  const sum = a => a.reduce((x, y) => x + y, 0), r1 = x => Math.round((x + Number.EPSILON) * 10) / 10;
  /* core/pb/live.py tech()와 같은 합계 */
  const sums = o => { const c = o.chart.c, k = c.length, n = o.detail.numbers; if (k < 252 || !o.scores) return null;
    const r = c.slice(-60).slice(1).map((v, i) => Math.log(v / c[k - 60 + i])), bad = n.state === 'avoid';
    return [c[k - 1], n.state === 'edge' ? 'wait' : n.state, bad ? n.since_days : 0, sum(c.slice(-199)), sum(c.slice(k - 219, k - 19)) / 200, +(c[k - 21] > c[k - 252]), Math.max(...c.slice(-251)), sum(c.slice(-198)), sum(r), sum(r.map(v => v * v)), o.scores.buy.value, o.scores.sell.value] };
  const place = (x, K) => { let k = 0; while (k < K.length && K[k] <= x) k++; return !k ? 0 : k === K.length ? 1 : (k - 1 + (x - K[k - 1]) / (K[k] - K[k - 1])) / (K.length - 1) };
  /* 점수의 속(ta/score.py parts, scores). 합은 PBLive.tech가 낸 점수와 같아야 하고 ta/tests/live.js가 견준다 */
  const scores = (t, q, p, S) => {
    const x = Math.log(p / q[0]), m = (q[8] + x) / 60, vol = Math.sqrt(Math.max((q[9] + x * x) / 60 - m * m, 1e-10)), bad = t.state === 'avoid', gap = p / t.line - 1, v = place(vol, S.vol), g = place(gap, bad ? S.under : S.over), calm = t.state === 'wait' ? 19 : 20;
    const move = `하루에 보통 ${(vol * 100).toFixed(1)}% 움직입니다.`, far = `지금 값이 파는 선보다 ${Math.abs(gap * 100).toFixed(1)}% ${gap >= 0 ? '위' : '아래'}입니다.`, one = (value, L) => ({value, parts: L.map(([name, pts, max, text]) => ({name, points: r1(pts), max, text}))});
    return {buy: one(t.buy, [['오름세 조건', {buy: 70, wait: 40, avoid: 0}[t.state], 70, `네 조건 가운데 ${t.checks.filter(Boolean).length}가지가 맞습니다.`], ['조용한 움직임', calm * (1 - v), calm, move], [bad ? '선 바로 아래' : '파는 선까지 가까움', 10 * (bad ? g : 1 - g), 10, far]]),
      sell: one(t.sell, [['파는 선 이탈', bad ? 70 : 0, 70, far], ['거친 움직임', 20 * v, 20, move], bad ? ['선 아래에 머문 기간', 10 * Math.min(t.days, 60) / 60, 10, `이대로 마감하면 선 아래로 내려온 지 ${t.days}거래일째입니다.`] : ['파는 선까지 가까움', 19 * (1 - g), 19, far]])};
  };
  const bar = (v, done, s) => ({t: L.ny(v[2] * 1000).day, o: v[4] ?? v[3], h: v[5], l: v[6], c: v[0], at: v[2], s, done});
  /* 어제까지의 티커 자료 o + 시세 v → 지금 값으로 본 자료. 붙일 수 없는 시세면 null */
  const view = (o, v, J) => {
    const n = o.detail.numbers, asof = o.inputs[0].as_of; if (!J || J.asof !== asof || !v) return null;
    const q = J.q[o.subject.ticker]?.[0] || sums(o); if (L.kind(J, q || [n.close], v) !== 'today') return null;
    const p = v[0], done = !L.open() || L.ny(Date.now()).min >= 960, chg = p / (v[3] || n.close) - 1;
    if (!q) return {...o, today: bar(v, done), live: {at: v[2], done, plain: true, px: p, chg}};      // 상장한 지 1년이 안 된 종목: 차트와 값만
    const t = L.tech(q, p, J.ta), state = t.state === 'wait' && !t.checks[0] ? 'edge' : t.state, c = o.chart.c, k = c.length;
    const N = {...n, close: p, chg, state, checks: t.checks, sma200: t.ma, slope200: t.ma / q[4] - 1, high252: Math.max(q[6], p), since_days: state === n.state ? n.since_days + 1 : 1};
    if (k >= 252) N.mom = c[k - 21] / c[k - 252] - 1;
    if (state !== 'buy') Object.assign(N, n.need ? {earliest: n.earliest ? n.earliest - 1 : n.earliest} : {need: Math.max(q[3] / 199, 200 * q[4] - q[3], J.ta.near * q[6]), earliest: q[5] ? 0 : null});
    return {...o, today: bar(v, done, {buy: 'B', wait: 'W', edge: 'E', avoid: 'A'}[state]), scores: scores(t, q, p, J.ta), detail: {...o.detail, numbers: N, live: null,
      holder_label: {avoid: '파세요', edge: '팔 준비를 하세요'}[state] || '계속 보유하세요'}, verdict: {...o.verdict, label: {buy: '지금 사도 됩니다', avoid: '사지 마세요'}[state] || '기다리세요'}, live: {at: v[2], done, px: p, chg, was: state === n.state ? null : o}};
  };
  const now = async (o, spy) => {                          // 지금 시세를 한 번 받아 붙인 자료. 없으면 null
    if (!L || /\.K[SQ]$/.test(o.subject.ticker)) return null; const j = await load(); if (!j) return null;
    const t = o.subject.ticker, Q = await L.quotes([...new Set([t, 'SPY'])]), s = Q.SPY;
    if (spy && s && L.kind(j, [spy.c[spy.c.length - 1]], s) === 'today') spy.today = bar(s, !L.open());
    return view(o, Q[t], j);
  };
  const clock = s => new Date(s * 1000).toLocaleTimeString('en-GB', {timeZone: 'Asia/Seoul', hour: 'numeric', minute: '2-digit'}).replace(/^0/, '');
  return {now, view, sums, clock, open: () => !!L?.open()};
})();
if (typeof module !== 'undefined') module.exports = taLive;
