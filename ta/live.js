/* 장중 값: 지금 주가 하나로 답, 점수, 추세 단계, 순위를 다시 낸다(석스님 2026-12-23 06:17 "타점은 장중에도 바뀔 수 있다면 그게 좋겠다").
   재료는 하루 한 번 적는 data/live.json(intraday.py), 시세 받기와 판정은 석스 콜의 /pb/live.js(PBLive)를 함께 쓴다. AI는 부르지 않는다.
   규칙은 rules.py, score.py, stage.py가 주인이다. 고치면 node ta/tests/live.js와 python3 ta/tests/live_py.py를 돌린다. */
const taLive = (() => {
  const L = window.PBLive, r1 = x => Math.round((x + Number.EPSILON) * 10) / 10, clip = x => Math.max(0, Math.min(1, x)), FAR = 99;
  let D = null;                                            // data/live.json
  const load = asof => fetch('data/live.json', {cache: 'no-cache'}).then(r => r.ok ? r.json() : null).then(d => D = d?.asof === asof ? d : null).catch(() => null);
  const place = (x, K) => { let k = 0; while (k < K.length && K[k] <= x) k++; return !k ? 0 : k === K.length ? 1 : (k - 1 + (x - K[k - 1]) / (K[k] - K[k - 1])) / (K.length - 1) };
  const chance = (p, line, peak, on) => { const x = clip((p - line) / (peak - line)) * 10 - .5, t = D.table[on ? 1 : 0], i = Math.max(0, Math.min(8, Math.floor(x))); return clip(t[i] + (t[i + 1] - t[i]) * clip(x - i)) };

  /* 시장 스위치(stage.py market_on)에 오늘 값을 더한다 */
  const market = Q => { const m = D.market, v = m && Q[m.src], k = m && m.src === 'SPY' ? kind(m.close, v) : v && L.ny(v[2] * 1000).day === D.next ? 'today' : ''; if (k !== 'today') return null;
    const p = v[0], a = (m.s199 + p) / 200, on = p < .97 * a ? false : p > 1.01 * a ? true : m.on; return {...m, on, days: on === m.on ? m.days + 1 : 1, flip: a * (on ? .97 : 1.01), sma200: a, close: p} };
  const kind = (close, v) => L.kind(D, [close], v);

  /* 한 종목에 오늘 봉 하나를 더한 결과. q는 재료 한 줄, v는 시세. 붙일 수 없는 시세면 null */
  const step = (q, v, on) => {
    const z = Object.fromEntries(D.col.map((c, i) => [c, q[i]])); if (kind(z.close, v) !== 'today') return null;
    const p = v[0], t = L.tech(q, p, D.ta), state = t.state === 'wait' && !t.checks[0] ? 'edge' : t.state, hi = Math.max(z.h251, p), same = state === z.state;
    const o = {p, chg: p / (v[3] || z.close) - 1, state, checks: t.checks, ma: t.ma, slope: t.ma / z.ma20 - 1, mom: z.mom1, hi, line: t.line, sell: D.ta.sell * z.s199 / (200 - D.ta.sell), days: same ? z.days + 1 : 1, buy: t.buy, hold: t.sell, bad: t.days};
    if (state !== 'buy') [o.need, o.early] = z.need ? [z.need, z.early && z.early - 1] : [Math.max(z.s199 / 199, 200 * z.ma20 - z.s199, D.ta.near * z.h251), z.mom ? 0 : null];
    if (z.run == null) return o;
    /* 추세의 자리(stage.py find)를 하루 잇는다 */
    const g = o.g = {}, y = Math.log(p), n = 90, mx = (n - 1) / 2, Y = z.y + y, sxy = z.xy + 89 * y - mx * Y, sxx = n * (n * n - 1) / 12, syy = z.yy + y * y - Y * Y / n, b = sxy / sxx;
    g.vm = z.vm1; g.vf = b > 0 ? b * sxy / Math.max(syy, 1e-12) * (Math.exp(Math.min(252 * b, 5)) - 1) : 0;
    const a = g.atr = z.atr + (Math.max(v[5] ?? p, p, z.close) - Math.min(v[6] ?? p, p, z.close) - z.atr) / 20;
    let run = z.run, pk = z.pk, cd = z.cdays; g.more = !!z.more; g.days = z.tdays + 1; g.base = z.base; g.line = t.line; g.ten = z.m9; g.now = !run && state === 'buy';
    if (g.now) { run = 1; pk = null; cd = 0; g.days = 1; g.base = p; g.more = false }
    if (state === 'avoid') run = 0;
    if (!run) { g.stage = state === 'avoid' ? 'end' : 'seed'; g.days = !z.run && (z.state === 'avoid') === (state === 'avoid') ? z.tdays + 1 : 1; g.more = false; g.peak = hi; g.cut = hi - 3 * a; return o }
    if (pk == null) { if (p <= hi - 3 * a && z.near) { pk = hi; cd = 1 } } else if (p > pk) pk = null; else cd++;
    const dip = p < Math.max(z.m19, p) - 3 * a || p < (z.s49 + p) / 50 ? 0 : Math.min(z.dip + 1, FAR), back = state === 'buy' && p >= Math.max(z.m9, p) && dip <= 10 && p > z.close ? 0 : Math.min(z.back + 1, FAR);
    g.peak = pk ?? hi; g.cut = g.peak - 3 * a; g.gain = p / g.base - 1; g.room = p / t.line - 1;
    if (pk != null) Object.assign(g, {stage: cd <= 5 ? 'trim' : 'hold', cor_days: cd, drop: p / pk - 1, p: chance(p, t.line, pk, on)}); else Object.assign(g, {stage: g.days <= 20 && !g.more ? 'turn' : 'load', back: back < 3});
    return o;
  };

  /* 사는 값: 오늘 종가가 이 위면 "사기"가 되는 값(200일 평균 위, 평균이 한 달 전보다 위, 1년 최고가의 85% 위를 모두 채우는 가장 낮은 값).
     1년 흐름이 아직 아래거나 하루에 닿을 수 없는 값이면 door는 거짓이고, 날짜(early)로 말한다 */
  const gate = (t, p) => { const q = D?.q[t]; if (!q) return null; const z = Object.fromEntries(D.col.map((c, i) => [c, q[i]])), v = Math.max(z.s199 / 199, 200 * z.ma20 - z.s199, D.ta.near * z.h251); return {gate: v, door: !!z.mom && v < p * 1.2} };
  const dress = IX => { const C = Object.fromEntries(IX.cols.map((c, i) => [c, i])); return {...IX, cols: [...IX.cols, 'gate', 'door'], rows: IX.rows.map(r => { const g = gate(r[0], r[C.close]) || {gate: r[C.need] ?? r[C.sell] / .97, door: r[C.early] === 1}; return [...r, r[C.state] === 'buy' ? Math.min(g.gate, r[C.close]) : g.door ? g.gate : Math.max(r[C.need] ?? 0, r[C.sell]), g.door || r[C.state] === 'buy'] })} };

  /* 첫 화면의 목록 전체. rows는 종가로 낸 줄(열 이름 cols), 돌려주는 것은 같은 꼴의 새 줄 */
  const board = (IX, Q) => {
    const M = market(Q), on = (M || D.market || IX.market).on, C = Object.fromEntries(IX.cols.map((c, i) => [c, i])), R = new Map(); let at = 0;
    const rows = IX.rows.map(r0 => { const q = D.q[r0[0]], v = Q[r0[0]], s = q && v && step(q, v, on); if (!s) return r0; const r = [...r0]; at = Math.max(at, v[2]); R.set(r0[0], s);
      const put = (k, x) => { if (k in C) r[C[k]] = x }, two = x => x == null ? null : Math.round(x * 100) / 100, sp = r0[C.spark], w = r0[C.close] - r0[C.sell], g = s.g;
      put('state', s.state); put('close', two(s.p)); put('chg', two(s.chg * 100)); put('need', two(s.need)); put('early', s.early ?? null); put('sell', two(s.sell)); put('days', s.days); put('buy', s.buy); put('hold', s.hold);
      if ('gate' in C) { const g2 = gate(r0[0], s.p), d = s.state === 'buy' || g2.door; put('door', d); put('gate', d ? g2.gate : Math.max(s.need ?? 0, s.sell)) }
      if (sp && Math.abs(w) > 1e-9) put('spark', [...sp.slice(0, -1), Math.max(0, Math.min(99, Math.round(sp[0] + (s.p - r0[C.sell]) / w * (sp[sp.length - 1] - sp[0]))))]);
      if (g) { put('stage', g.stage); put('tdays', g.days); put('p', g.p ?? null); put('back', !!g.back); put('cut', two(g.cut)); put('peak', two(g.peak)); put('more', g.more) }
      return r });
    if (!R.size) return null;
    const I = Object.fromEntries(D.col.map((c, i) => [c, i]));      // 추세의 힘 순위(engine.py rank_trend): 회사는 회사끼리, ETF는 ETF끼리
    for (const etf of [false, true]) { const G = rows.filter(r => D.q[r[0]]?.[I.run] != null && r[C.tag].includes('e') === etf), n = Math.max(G.length - 1, 1), S = {};
      for (const k of ['vm', 'vf']) { const val = r => R.get(r[0])?.g?.[k] ?? D.q[r[0]][I[k]]; G.map(r => [r, val(r)]).sort((a, b) => a[1] - b[1]).forEach(([r], i) => (S[r[0]] ??= {})[k] = i / n) }
      G.forEach(r => { if (R.has(r[0])) r[C.trend] = r1(60 * S[r[0]].vm + 40 * S[r[0]].vf) }) }
    return {...IX, rows, market: M || IX.market, live: {at, done: done(), n: R.size}};
  };
  const done = () => !L.open() || L.ny(Date.now()).min >= 960;

  /* ── 종목 화면: 글까지 ── score.py scores, stage.py share·plan·say와 같은 말 */
  const scores = (s, vol) => {
    const S = D.ta, bad = s.state === 'avoid', wait = s.state === 'wait' || s.state === 'edge', gap = s.p / s.line - 1, v = place(vol, S.vol), g = place(gap, bad ? S.under : S.over), calm = wait ? 19 : 20;
    const move = `하루에 보통 ${(vol * 100).toFixed(1)}% 움직입니다.`, far = `지금 값이 파는 선보다 ${Math.abs(gap * 100).toFixed(1)}% ${gap >= 0 ? '위' : '아래'}입니다.`, one = (value, X) => ({value, parts: X.map(([name, pts, max, text]) => ({name, points: r1(pts), max, text}))});
    return {buy: one(s.buy, [['오름세 조건', s.state === 'buy' ? 70 : wait ? 40 : 0, 70, `네 조건 가운데 ${s.checks.filter(Boolean).length}가지가 맞습니다.`], ['조용한 움직임', calm * (1 - v), calm, move], [bad ? '선 바로 아래' : '파는 선까지 가까움', 10 * (bad ? g : 1 - g), 10, far]]),
      sell: one(s.hold, [['파는 선 이탈', bad ? 70 : 0, 70, far], ['거친 움직임', 20 * v, 20, move], bad ? ['선 아래에 머문 기간', 10 * Math.min(s.bad, 60) / 60, 10, `선 아래로 내려온 지 ${s.bad}거래일째입니다.`] : ['파는 선까지 가까움', 19 * (1 - g), 19, far]])};
  };
  const PART = x => x === 1 ? '전부' : x === .5 ? '절반' : '3분의 2';
  const share = (g, on, buy) => { if (g.stage === 'seed' || g.stage === 'end') return [0, 0]; const x = Math.min(on ? 1 : .5, g.stage === 'trim' || g.stage === 'hold' ? 2 / 3 : 1); return [x, buy ? x : 0] };
  const say = (g, [h, n]) => {
    if (g.stage === 'seed') return ['추세가 아직 시작하지 않았습니다. 기다립니다.', '추세가 시작하기 전입니다. 더 사지 않습니다.']; if (g.stage === 'end') return ['추세가 끝나 있습니다. 사지 않습니다.', '추세가 끝났습니다. 팝니다.'];
    const cor = g.stage === 'trim' || g.stage === 'hold', a = {turn: '막 시작한 추세입니다', load: '추세가 이어지고 있습니다', trim: '조정에 막 들어섰습니다', hold: '조정 중이고, 추세는 아직 살아 있습니다'}[g.stage];
    return [`${a}. ` + (!n ? '오름세 조건이 빠져 새로 사지는 않습니다.' : n === 1 ? '계획한 금액을 다 사도 됩니다.' : `사더라도 계획한 금액의 ${PART(n)}만 삽니다.`), `${a}. ` + (h === 1 ? '들고 갑니다.' : `${PART(h)}${h === .5 ? '은' : '는'} 들고 ${cor ? '버팁니다' : '갑니다'}.`)] };
  /* 값은 모두 오늘 종가가 넘거나 깨면 일이 바뀌는 값이다 */
  const plan = (s, on) => {
    const g = s.g, full = on ? '계획한 금액을 모두' : '계획한 금액의 절반만', sell = ['down', s.sell, '추세가 끝난 것입니다. 남은 것을 모두 팝니다.'], gone = ['down', s.sell, '오름세가 깨진 것입니다. 살 생각을 접고 다시 기다립니다.'];
    if (g.stage === 'end') return s.need > s.p ? [['up', s.need, `살 조건이 다시 채워지기 시작합니다. "사도 됨"으로 바뀌면 ${full} 삽니다.`]] : [];
    if (g.stage === 'seed') return [s.need > s.p * 1.0005 ? ['up', s.need, `나머지 조건까지 채워 "사도 됨"으로 바뀌면 다음 장에 ${full} 삽니다.`] : ['up', s.p, `가격 조건은 채웠습니다. 평균선까지 따라와 "사도 됨"으로 바뀌면 다음 장에 ${full} 삽니다.`], gone];
    if (g.stage === 'trim' || g.stage === 'hold') return [['up', g.peak, '조정이 끝난 것입니다. ' + (on ? '팔았던 3분의 1을 다시 삽니다.' : '팔았던 것은 시장이 상승 추세로 돌아선 뒤에 다시 삽니다.')], sell];
    return [...(!g.back && g.ten < g.peak && g.ten > s.p ? [['up', g.ten, '쉬었다가 다시 오르는 자리입니다. 계획보다 덜 샀다면 이때 더 삽니다.']] : []), ['down', g.cut, '조정에 들어선 것입니다. 이익 중이면 3분의 1을 팔고 나머지는 들고 갑니다.'], sell] };
  const SAY = {buy: ['지금 사도 됩니다', '계속 보유하세요'], wait: ['기다리세요', '계속 보유하세요'], edge: ['기다리세요', '팔 준비를 하세요'], avoid: ['사지 마세요', '파세요']}, LET = {buy: 'B', wait: 'W', edge: 'E', avoid: 'A'};
  const bar = (v, s) => ({t: L.ny(v[2] * 1000).day, o: v[4] ?? v[3], h: v[5], l: v[6], c: v[0], at: v[2], done: done(), s});
  /* 티커 파일 o(종가)를 지금 값으로 다시 낸 자료. 목록에 없는 새 종목은 차트와 값만 */
  const view = (o, Q) => {
    if (!D) return null; const t = o.subject.ticker, v = Q[t], q = D.q[t], n = o.detail.numbers; if (!v || o.inputs[0].as_of !== D.asof || kind(n.close, v) !== 'today') return null;
    const live = {at: v[2], done: done(), px: v[0], chg: v[0] / (v[3] || n.close) - 1}; if (!q) return {...o, today: bar(v), live: {...live, plain: true}};
    const M = market(Q) || D.market || o.detail.trend?.market, s = step(q, v, M?.on), z = Object.fromEntries(D.col.map((c, i) => [c, q[i]])), x = Math.log(s.p / z.close), m = (z.r + x) / 60, vol = Math.sqrt(Math.max((z.rr + x * x) / 60 - m * m, 1e-10));
    const N = {...n, close: s.p, chg: s.chg, state: s.state, checks: s.checks, sma200: s.ma, slope200: s.slope, mom: s.mom, high252: s.hi, since_days: s.days, since_more: s.state === n.state && n.since_more, need: s.need, earliest: s.early}, d = {...o.detail, numbers: N, live: null, holder_label: SAY[s.state][1]};
    if (s.g && o.detail.trend) { const sh = share(s.g, M.on, s.state === 'buy'), since = s.g.gain == null ? null : s.g.now ? bar(v).t : o.detail.trend.since; d.trend = {...s.g, line: s.sell, since, market: M, share: sh, say: say(s.g, sh), plan: plan(s, M.on)} }
    if (s.state !== n.state) live.was = SAY[n.state];
    return {...o, today: bar(v, LET[s.state]), scores: scores(s, vol), detail: d, verdict: {...o.verdict, label: SAY[s.state][0]}, live};
  };
  const spyBar = (spy, Q) => { const v = Q.SPY; if (spy && v && D && kind(spy.c[spy.c.length - 1], v) === 'today') spy.today = bar(v) };
  const clock = s => new Date(s * 1000).toLocaleTimeString('en-GB', {timeZone: 'Asia/Seoul', hour: 'numeric', minute: '2-digit'}).replace(/^0/, '');
  return {load, gate, dress, quotes: L ? L.quotes : async () => ({}), step, board, view, spyBar, clock, open: () => !!L?.open(), ready: () => !!(L && D), src: () => D?.market?.src, all: () => [...new Set([...Object.keys(D.q), 'SPY', D.market?.src].filter(t => t && !/\.K[SQ]$/.test(t)))], use: d => D = d};
})();
if (typeof module !== 'undefined') module.exports = taLive;
