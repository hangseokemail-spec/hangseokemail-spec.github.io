/* 장중 값: 종목 화면의 가격, 오늘 봉, 선까지의 거리를 지금 값으로 바꾸고, 이대로 마감하면 답이 바뀌는지를 따로 알린다.
   큰 답과 점수와 순위는 확정 종가로만 낸다(석스님 2026-12-23 05:22 "매수매도 판단은 미리 해둔게 좋으니").
   시세 받기와 판정 계산은 석스 콜의 /pb/live.js(PBLive)를 그대로 써서 두 앱의 답이 같다. 재료 숫자도 /pb/live.json에 있으면 그것을 쓰고,
   거기 없는 종목(ETF와 S&P 500 바깥)만 티커 파일의 종가로 같은 합계를 만든다. AI는 부르지 않는다. */
const taLive = (() => {
  const L = window.PBLive; let J;
  const load = () => J ??= fetch('/pb/live.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).catch(() => null);
  const sum = a => a.reduce((x, y) => x + y, 0);
  /* core/pb/live.py tech()와 같은 합계 */
  const sums = o => { const c = o.chart.c, k = c.length, n = o.detail.numbers; if (k < 252 || !o.scores) return null;
    const r = c.slice(-60).slice(1).map((v, i) => Math.log(v / c[k - 60 + i])), bad = n.state === 'avoid';
    return [c[k - 1], n.state === 'edge' ? 'wait' : n.state, bad ? n.since_days : 0, sum(c.slice(-199)), sum(c.slice(k - 219, k - 19)) / 200, +(c[k - 21] > c[k - 252]), Math.max(...c.slice(-251)), sum(c.slice(-198)), sum(r), sum(r.map(v => v * v)), o.scores.buy.value, o.scores.sell.value] };
  const bar = (v, done) => ({t: L.ny(v[2] * 1000).day, o: v[4] ?? v[3], h: v[5], l: v[6], c: v[0], at: v[2], done});
  const SAY = {buy: ['지금 사도 됩니다', '계속 보유하세요'], wait: ['기다리세요', '계속 보유하세요'], edge: ['기다리세요', '팔 준비를 하세요'], avoid: ['사지 마세요', '파세요']};
  /* 어제까지의 티커 자료 o + 시세 v → 오늘 봉과, 이 값으로 마감하면 나올 답 say [없는 사람, 가진 사람]. 붙일 수 없는 시세면 null */
  const view = (o, v, J) => {
    const n = o.detail.numbers; if (!J || J.asof !== o.inputs[0].as_of || !v) return null;
    const q = J.q[o.subject.ticker]?.[0] || sums(o); if (L.kind(J, q || [n.close], v) !== 'today') return null;
    const done = !L.open() || L.ny(Date.now()).min >= 960, live = {at: v[2], done, px: v[0], chg: v[0] / (v[3] || n.close) - 1};
    if (q) { const t = L.tech(q, v[0], J.ta); live.state = t.state === 'wait' && !t.checks[0] ? 'edge' : t.state; live.say = SAY[live.state] }      // 상장한 지 1년이 안 된 종목은 차트와 값만
    return {...o, today: bar(v, done), live};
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
