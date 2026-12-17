/* 석스 브리프 Chart 탭 — 종목을 고르는 곳 (2026-12-08 12:25·12:29 석스님 지시로 다시 짬)
   "오늘의 top10은 좀 더 보기 편한 구조로, 10개만, 종목 화면 열기는 위에 바로, 차트 탭이 어떤 정보를 줘야 할지 고민해서 다시"
   "차트는 매수 매도 top10을 같이 알려줘"
   순서: ① 종목 화면 열기 ② 매수·매도 TOP10 작은 카드(티커·등락·6개월 그래프, 누르면 종목 화면 — 스크롤 없이 한 화면, 12/8 21:19) ③ 확인된 특이 사항만(추정 뺌).
   12/8 13:06 석스님: 섹터 흐름·산업 풍향계는 Brief '산업 풍향계' 탭으로(증시 풍향계 옆에서 같이 보게).
   시장 전체 판정(꼭지·바닥 점수)은 Brief 위험 바늘이 맡아 여기서는 뺐다(같은 숫자를 두 번 싣지 않음).
   읽는 곳(처음 누를 때만): ../chart/data/top10.json · index.json · why.json · sectors.json · live.json(장중 15분) — 옛 Seok's Picker 엔진 자료, chart/ 파일은 고치지 않음.
   12/9 05:37 석스님 "정량 데이터 적용이라 코드화해서 빠르게": 내부자 매수 꼬리표·'내부자 매수 상위' — 허브 core/data/insider_signal.json
   (서버 fv-insider, 매수 4배 가중 점수). 참고 표시만 — TOP10 순서·판정은 바꾸지 않음(팩터 I1 시험 2027-01-03 뒤 편입).
   종목 화면은 다시 만들지 않는다 — iframe으로 ../chart/view.html#티커를 열고 Picker 머리를 숨긴다. */
(() => {
  const C = {};
  const DIR = '../chart/data/';
  const VCLS = {'매수': 'up', '분할매수': 'up', '관망': '', '매도': 'down', '분할매도': 'down', '손절': 'down'};
  const SELL = ['손절', '매도', '분할매도'];
  const money = x => x == null || isNaN(x) ? '–' : fmt(x, 2);
  // 미국 정규장(한국 시각, 서머타임 무시한 넓은 창 22:30~06:00, 주말 제외)
  const usOpen = () => { const k = new Date(Date.now() + 9 * 3600e3), h = k.getUTCHours() + k.getUTCMinutes() / 60, d = k.getUTCDay(); return (h >= 22.5 && d >= 1 && d <= 5) || (h < 6 && d >= 2 && d <= 6); };

  async function load() {
    if (C.t10 || C.idx) return;
    const [t10, idx, why, sec, live] = await Promise.all(['top10.json', 'index.json', 'why.json', 'sectors.json', 'live.json'].map(f => get(DIR + f).catch(() => null)));
    const ins = await get('../core/data/insider_signal.json').catch(() => null);
    Object.assign(C, {t10, idx, why, sec, live, ins});
    await Promise.all([loadDD(), loadXS()]);
  }
  // 12/10 10:59 석스님 "기업들의 mdd·52주 신고가 대비 하락률… 3년 최대 하락과 평균 하락 값에 선을 연하게" — 숫자는 서버 코드
  // (core/data/drawdown.py, 풀 조정가)가 계산한 core/data/drawdown.json을 읽기만. dd52 = 52주 고점 대비, mdd3 = 3년 최대 낙폭,
  // avgdd3 = 3년 평균 낙폭(−5%보다 깊은 하락 구간 바닥 평균), n_ep = 구간 수, dd_w = 1년 주간 물속 그래프(끝 = dd52).
  // 12/13 석스님 "chart 전체에 일괄 반영 … 새로운 거 들어오면 팝업이나 링크로" — Picker와 같은 파일(../chart/xsig.js, 등록부 chart/data/xsig_registry.json)을 그대로 쓴다.
  const loadXS = () => C.xsp = C.xsp || (window.XSIG ? XSIG.ready : new Promise(res => { const s = document.createElement('script'); s.src = '../chart/xsig.js?v=20261214r';
    s.onload = () => (window.XSIG ? XSIG.ready : Promise.resolve()).then(res); s.onerror = () => res(); document.head.appendChild(s); }));
  const xsTags = t => { if (!window.XSIG) return ''; const x = ((C.idx || {}).list || []).find(r => r.t === t); return x ? XSIG.tags(x.xs, 'dot') + XSIG.refDot(x.rf, t) : ''; };   // 12/14 참고(검증 미달) 축소 도형(chart/TURNPTS.md 14절)
  const loadDD = () => C.ddp = C.ddp || get('../core/data/drawdown.json').then(d => C.dd = d).catch(() => null);
  const ddOf = t => { const x = C.dd && C.dd[t]; return x && x.dd52 != null ? x : null; };
  const ddCell = t => { const x = ddOf(t); if (!x) return '';
    return `<i class="ddv${x.dd52 >= -3 ? ' nh' : ''}" title="52주 고점 대비${x.mdd3 != null ? ` · 3년 최대 낙폭 ${pct(x.mdd3, 0)}` : ''}${x.avgdd3 != null && x.n_ep >= 2 ? ` · 보통 ${pct(x.avgdd3, 0)}` : ''}">${x.dd52 >= -3 ? '신고가 근처' : `고점 ${pct(x.dd52, 0)}`}</i>`; };
  // 지금 값을 뜻으로 — 백분위 같은 말은 쓰지 않음(12/10 석스님 '3년 중 87%가 무슨 말?')
  function ddWord(x) {
    const avg = x.n_ep >= 2 ? x.avgdd3 : null;
    if (x.dd52 >= -3) return '52주 고점 근처 — 거의 빠지지 않았다';
    if (x.mdd3 != null && x.mdd3 < -3 && x.dd52 <= x.mdd3 * 0.9) return '3년 최대 수준까지 빠져 있다';
    if (avg != null && x.dd52 < avg) return '보통보다 깊게 빠져 있다';
    if (avg != null) return '보통 빠지는 폭 안에 있다';
    return '';
  }
  // 물속 그래프 — 0선이 위, 아래로 갈수록 깊이. 연한 가로 점선 두 줄(3년 최대·평균 낙폭)은 Brief 맥박·Flow 보조판(.bf-msp b3)과 같은 색·굵기
  function ddSvg(x) {
    const w = (x.dd_w || []).filter(v => v != null); if (w.length < 2) return '';
    const avg = x.n_ep >= 2 ? x.avgdd3 : null, W = 600, H = 150, L = 6, R = 92, T = 10, B = 12;
    const lo = Math.min(-5, ...w, x.mdd3 != null ? x.mdd3 : 0) * 1.08;
    const X = i => (L + i / (w.length - 1) * (W - L - R)).toFixed(1), Y = v => (T + (v / lo) * (H - T - B)).toFixed(1);
    const pts = w.map((v, i) => `${X(i)},${Y(v)}`).join(' ');
    const ln = (v, k, cl) => v == null ? '' : `<line x1="${L}" x2="${W - R + 4}" y1="${Y(v)}" y2="${Y(v)}" class="b3"/><text x="${W - R + 8}" y="${(+Y(v) + 4).toFixed(1)}" class="${cl}">${k} ${pct(v, 0)}</text>`;
    const near = x.mdd3 != null && avg != null && Math.abs(+Y(x.mdd3) - +Y(avg)) < 14;   // 두 글이 겹치면 '보통'을 위로 조금
    return `<svg data-fig="dd" data-v="${w[w.length - 1]}" class="bf-msp ch-ddg" viewBox="0 0 ${W} ${H}" role="img" aria-label="최근 1년 52주 고점 대비 하락률">
      <line x1="${L}" x2="${W - R + 4}" y1="${Y(0)}" y2="${Y(0)}" class="z0"/><text x="${W - R + 8}" y="${(+Y(0) + 4).toFixed(1)}" class="t0">고점 0%</text>
      ${ln(x.mdd3, '최대', 'tm')}${near ? ln(avg, '보통', 'ta').replace(/y="([\d.]+)" class="ta"/, (m, y) => `y="${(+y - 9).toFixed(1)}" class="ta"`) : ln(avg, '보통', 'ta')}
      <polygon points="${X(0)},${Y(0)} ${pts} ${X(w.length - 1)},${Y(0)}" class="ar"/><polyline points="${pts}"/>
      <circle cx="${X(w.length - 1)}" cy="${Y(w[w.length - 1])}" r="4"/></svg>`;
  }
  function ddPanel(t) {
    const x = ddOf(t); if (!x) return C.dd ? `<p class="note ch-dd-none">${esc(t)} 낙폭 자료가 아직 없습니다(다음 아침 계산에 들어감).</p>` : '';
    const word = ddWord(x), avg = x.n_ep >= 2 ? x.avgdd3 : null, yrs = x.short ? `상장 ${fmt(x.yrs, 1)}년치` : '3년';
    return `<section class="ch-dd"><p class="h" data-g><b>${esc(t)}</b> 지금 52주 고점 대비 <b class="${x.dd52 < 0 ? 'down' : ''}">${pct(x.dd52, 1)}</b>${word ? ` — ${esc(word)}` : ''}</p>
      ${ddSvg(x)}
      <p class="bf-msp-l" data-g>최근 1년 물속 그래프(위가 고점) · 점선 = ${esc(yrs)} 최대·평균 낙폭${avg != null ? `(5% 넘는 하락 ${x.n_ep}번의 평균)` : ' · 평균 낙폭은 표본 적음'} · ${esc(sdate(x.asof))} 종가</p></section>`;
  }
  // 내부자 점수(30일, 매수 4배 가중) 3 이상·시총 3억$ 이상만 꼬리표 — 숫자는 서버 코드가 계산, 화면은 읽기만
  const insOf = t => { const s = C.ins && C.ins.data && C.ins.data[t]; return s && s.score >= 3 && !s.small ? s : null; };
  const usd = v => v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e7 ? 0 : 1)}M` : `$${Math.round(v / 1e3)}K`;
  const insLabel = s => s.cluster ? `내부자 ${s.buyers}명 매수` : s.top_buy ? '경영진 매수' : '내부자 매수';
  const insTip = s => `${insLabel(s)} · 30일 ${usd(s.buy_usd)}${s.sell_usd ? ` · 매도 ${usd(s.sell_usd)}` : ''} · 점수 ${s.score} (참고 — 순위에 안 씀)`;
  const insBadge = t => { const s = insOf(t); return s ? `<i class="ins" title="${esc(insTip(s))}">${esc(insLabel(s))}</i>` : ''; };
  /* 12/12 2차 11번: 내부자 매수 상위는 아래 띠에. 12/17 20:25 석스님 "내부자 매수 상위를 조금 줄이고" — 8개 4줄 → 6개 2줄(3단),
     점수·업종은 줄에 대면(title) 보임. 줄인 높이만큼 위 세 칸(매수·차트·매도)이 길어진다. */
  function insList() {
    const I = C.ins; if (!I || !(I.picks || []).length) return '';
    const L = I.picks.slice(0, 6).map(t => [t, I.data[t]]).filter(x => x[1]);
    return `<section class="ch-insb"><h2 class="sec">내부자 매수 상위 <small>최근 30일 · ${esc(sdate(String(I.at || '').slice(0, 10)))} · SEC 공시(Form 4) · 참고(TOP10 순서에 안 씀)</small></h2><ul class="ch-odd ch-ins">${L.map(([t, s]) => `<li title="${esc(`${s.ind ? s.ind + ' · ' : ''}점수 ${fmt(s.score, 1)}(매수 4배 가중·여럿이면 가점)`)}"><a href="#chart/${encodeURIComponent(t)}"><b>${esc(t)}</b><i class="up">${esc(insLabel(s))}</i></a><span>${esc(usd(s.buy_usd))} 매수${s.sell_usd ? ` · 매도 ${esc(usd(s.sell_usd))}` : ''} · ${esc(sdate(s.last))}</span></li>`).join('')}</ul></section>`;
  }
  const liveQ = t => C.live && C.live.q && C.live.q[t];
  function pxCell(t, close, d1) {
    const q = liveQ(t), lv = q && Math.abs(q[0] - close) > 1e-6;
    return `<span class="px num"><b>${money(lv ? q[0] : close)}</b><small class="${cls(lv ? q[1] : d1)}">${(lv ? q[1] : d1) == null ? '' : pct(lv ? q[1] : d1, 1)}${lv ? ' 장중' : ''}</small></span>`;
  }
  // 카드 그래프 — Picker 종목 파일(chart/data/h/<티커>.json)의 주봉 26개 + 어제 종가 + 오늘 값. 매수 카드는 손절선, 매도 카드는 40주선(≈200일선)
  // 12/10 09:56 석스님 "OKTA −6.7%인데 그림은 횡보": 예전엔 주봉 끝(지난 금요일)에 오늘 종가만 이어 붙여 이번 주 하루 움직임이 안 보였다.
  // 이제 마지막 구간 = 어제 종가(오늘 값 ÷ (1+카드 변화율)) → 오늘 값 — 그림 마지막 구간의 변화율이 카드 숫자와 같다(잠금 전 checks.chart_check가 같은 식으로 확인).
  // 이번 주(오늘 이후 날짜) 주봉은 빼서 겹치지 않게. 마지막 구간은 오르면 빨강·내리면 파랑 굵게.
  const H = {};
  const getH = t => H[t] = H[t] || get(`${DIR}h/${encodeURIComponent(t)}.json`).catch(() => null);
  function series(h, now, d1, asof) {
    const w = h && h.w; if (!w || !(w.c || []).length) return null;
    const T = w.t || [], keep = w.c.map((v, i) => (!asof || !T[i] || T[i] < asof) ? v : null).filter(v => v != null);
    const prev = now != null && d1 != null && d1 > -100 ? now / (1 + d1 / 100) : null;
    return {all: keep, c: keep.slice(-26).concat(prev != null ? [prev] : [], now != null ? [now] : []), prev};
  }
  function cardSvg(h, now, z, d1, asof) {
    const S = series(h, now, d1, asof); if (!S || S.c.length < 2) return '';
    const cAll = S.all, c = S.c, n = c.length, base = cAll.length - Math.min(26, cAll.length);
    const ma = k => c.map((_, i) => { const j = base + i; if (j >= cAll.length) return null; const sl = cAll.slice(Math.max(0, j - k + 1), j + 1); return sl.length >= k ? sl.reduce((x, y) => x + y, 0) / k : null; });
    const W = 200, Hh = 46, P = 3;
    let vals = c.slice(); const m40 = z ? null : ma(40);
    if (z) vals = vals.concat([z.stop].filter(v => v != null)); else vals = vals.concat((m40 || []).filter(v => v != null));
    let lo = Math.min(...vals), hi = Math.max(...vals); if (hi === lo) hi = lo + 1; const pad = (hi - lo) * .06; lo -= pad; hi += pad;
    const X = i => (i / (n - 1) * (W - 2 * P) + P).toFixed(1), Y = v => (P + (1 - (v - lo) / (hi - lo)) * (Hh - 2 * P)).toFixed(1);
    const line = c.map((v, i) => `${X(i)},${Y(v)}`).join(' ');
    let g = '';
    if (z) { if (z.stop != null) g += `<line x1="0" x2="${W}" y1="${Y(z.stop)}" y2="${Y(z.stop)}" class="sl"/>`; }
    else { const ml = a => a.map((v, i) => v == null ? null : `${X(i)},${Y(v)}`).filter(Boolean).join(' '); g += `<polyline points="${ml(m40)}" class="m40"/>`; }
    const last = S.prev != null && now != null ? `<line x1="${X(n - 2)}" y1="${Y(c[n - 2])}" x2="${X(n - 1)}" y2="${Y(c[n - 1])}" style="stroke:var(${now >= S.prev ? '--up' : '--down'});stroke-width:2.6;vector-effect:non-scaling-stroke"/>` : '';
    return `<svg data-fig="chart-card" data-v="${c[n - 1]}" viewBox="0 0 ${W} ${Hh}" preserveAspectRatio="none" class="cs">${g}<polyline points="${line}" class="ln"/>${last}<circle cx="${X(n - 1)}" cy="${Y(c[n - 1])}" r="3" class="dt"/></svg>`;
  }
  const d1Of = t => { const x = ((C.idx || {}).list || []).find(r => r.t === t); return x ? x.c : null; };
  /* 12/12 15:54 석스님 2차 11번 "가장 부실한 쪽이 차트 — 전혀 설득이 안 됨. 매수·매도 TOP10은 예전 Seok's Picker 차트 화면을 띄우고 구분선" —
     왼쪽 매수 목록 | 가운데 고른 종목의 Picker 차트(../chart/app.js renderChart와 같은 모양: 일봉 캔들 6개월·20/50/200일선·거래량·매수 구간·매도·손절선)
     + Picker 판정 근거(다각도 모델 단계·과거 적중·추세·SEPA·RSI·각도별 힘·볼 것) | 오른쪽 매도 목록. 줄을 누르면 가운데가 바뀐다.
     자료는 Picker 종목 파일 ../chart/data/t/<티커>.json(고를 때만 읽음) — 화면은 읽어 그리기만, 숫자를 적어 넣지 않는다. */
  const row = (t, i, kind, title, d1, close, sub) => { const q = liveQ(t), lv = q && close != null && Math.abs(q[0] - close) > 1e-6, ch = lv ? q[1] : d1;
    return `<button type="button" class="cr-row ${kind}" data-h="${esc(t)}" data-kind="${kind}" title="${esc(title)}" aria-pressed="false">
      <span class="rk">${i + 1}</span><span class="cr-tk"><b class="tk">${esc(t)}</b>${sub ? `<small>${esc(sub)}</small>` : ''}${insBadge(t)}${xsTags(t)}</span><span class="gx" data-kind="${kind}"></span>${ch == null ? '<small class="num cr-c"></small>' : `<small class="num cr-c ${cls(ch)}">${pct(ch, 1)}</small>`}${ddCell(t) || '<i class="ddv"></i>'}</button>`; };
  /* 12/12 석스님 "매수 매도 top10 이거 맞지? 잘 확인해" — 옛 화면은 종가 선정(picks_close)이 10개가 안 되면 가격 조건(1차 매수가 + ATR 1배 이하·손절가 위)을
     못 넘은 '확신 높음' 종목까지 붙여 10개를 채웠다(12/11: P가 가격 조건 탈락인데 10위로 보임). top10.py 5) 규칙 그대로 지금 가격(없으면 종가)으로
     다시 거르고, 통과한 것만 확신 높음 → 후보 순(점수 순)으로 최대 10개. 모자라면 모자란 대로(11/25 석스님 "있는 것만"). */
  function okAt(z, px) {
    const b1 = (z.buy || []).filter(v => v != null)[0];
    if (px == null) return false;
    if (z.stop != null && px <= z.stop) return false;
    return !!z.now_buy || (b1 != null && px <= b1 + (((C.t10 || {}).rule || {}).atr_k ?? 1) * (z.atr || 0));
  }
  function buyList() {
    const T = C.t10; if (!T || !(T.pool || []).length) return [];
    const P = T.pool.slice().sort((a, b) => ((a.tier === 'cand') - (b.tier === 'cand')) || ((b.pct || 0) - (a.pct || 0)));
    return P.filter(z => { const q = liveQ(z.t); return okAt(z, q ? q[0] : z.close); }).slice(0, 10);
  }
  function buyRows() {
    const L = buyList(); if (!L.length) return '<p class="empty">오늘의 매수 TOP10이 아직 없습니다.</p>';
    return `<div class="cr-list">${L.map((z, i) => { const b = (z.buy || []).filter(v => v != null);
      return row(z.t, i, 'buy', `${z.n || z.t} · ${z.tier === 'cand' ? `후보(판정 ${z.v || '-'})` : `판정 ${z.v || '-'}`}${b.length ? ` · 매수 ${b.map(money).join('~')}` : ''}${z.stop != null ? ` · 손절 ${money(z.stop)}` : ''}`, d1Of(z.t), z.close, z.tier === 'cand' ? '후보' : '확신 높음'); }).join('')}</div>`;
  }
  const sellL = () => ((C.idx || {}).list || []).filter(x => !x.auto && SELL.includes(x.v) && x.pr != null)   /* 자동 차트 종목(ETF 등, 12/11)은 매도 목록 밖 */
    .sort((a, b) => (SELL.indexOf(a.v) - SELL.indexOf(b.v)) || ((a.pct ?? 50) - (b.pct ?? 50))).slice(0, 10);
  function sellRows() {
    const L = sellL(); if (!L.length) return '<p class="empty">오늘 매도 판정 종목이 없습니다.</p>';
    return `<div class="cr-list">${L.map((x, i) => row(x.t, i, 'sell', `${x.n || x.t} · 판정 ${x.v}${x.r1 != null ? ` · 1달 ${pct(x.r1, 1)}` : ''}`, x.c, x.pr, x.v)).join('')}</div>`;
  }
  // 줄의 작은 6개월 선(예전 카드 그림 cardSvg 그대로 — checks.chart_check가 같은 식으로 확인)
  function drawRows(el) {
    const T = C.t10, by = T ? Object.fromEntries((T.pool || []).map(z => [z.t, z])) : {}, ix = Object.fromEntries((((C.idx || {}).list) || []).map(x => [x.t, x]));
    el.querySelectorAll('.cr-row[data-h]').forEach(async a => { const t = a.dataset.h, g = a.querySelector('.gx'); if (!g || g.dataset.done) return; g.dataset.done = 1;
      const h = await getH(t), buy = g.dataset.kind === 'buy', z = buy ? by[t] : null, q = liveQ(t), close = buy ? (z || {}).close : (ix[t] || {}).pr,
        lv = q && close != null && Math.abs(q[0] - close) > 1e-6, now = lv ? q[0] : close, d1 = lv ? q[1] : (ix[t] || {}).c,  // 줄 숫자(row)와 같은 값
        asof = String((buy ? (T || {}).asof || (C.idx || {}).asof : (C.idx || {}).asof || (T || {}).asof) || '').slice(0, 10);
      g.innerHTML = cardSvg(h, now, z, d1, asof) || '<span class="nog">–</span>'; });
  }

  /* ---- 가운데: Picker 차트(../chart/app.js renderChart의 주 판과 같은 것 — 캔들·이동평균·거래량·계획선) ---- */
  const PK = {up: '#e03131', dn: '#1c7ed6', ma20: '#f59f00', ma50: '#7950f2', ma200: '#212529', buy: '#d6336c', sell: '#1971c2', stop: '#495057'};   // chart/app.js COL과 같은 색
  const TD = {};
  const getT = t => TD[t] = TD[t] || get(`${DIR}t/${encodeURIComponent(t)}.json`).catch(() => null);
  const sma = (a, n) => { const o = Array(a.length).fill(null); let s = 0; for (let i = 0; i < a.length; i++) { s += a[i]; if (i >= n) s -= a[i - n]; if (i >= n - 1) o[i] = s / n; } return o; };
  const levOf = d => (d.view && d.view.src === 'ai' && d.ai && d.ai.final && d.ai.final.levels) || d.levels || {};   // Picker levelsOf와 같게
  function pkSvg(d, W, Hh) {
    const c = d.chart || {}, n0 = (c.t || []).length; if (n0 < 5) return '';
    const N = Math.min(130, n0), s0 = n0 - N, ix = [...Array(N).keys()].map(i => i + s0);   // Picker 일봉 기본 범위 130봉
    const m20 = sma(c.c, 20), m50 = sma(c.c, 50), m200 = c.ma200 && c.ma200.length === n0 ? c.ma200 : sma(c.c, 200);
    const L = levOf(d), buys = (L.buy || []).filter(v => v != null), sells = (L.sell || []).filter(v => v != null), stop = L.stop;
    const P = {l: 6, r: 74, t: 8, b: 20}, VH = Math.round((Hh - P.t - P.b) * 0.16), PH = Hh - P.t - P.b - VH - 4;
    let lo = Infinity, hi = -Infinity; ix.forEach(i => { lo = Math.min(lo, c.l[i]); hi = Math.max(hi, c.h[i]); });
    [...buys, ...sells, stop].filter(v => v != null).forEach(v => { lo = Math.min(lo, v); hi = Math.max(hi, v); });
    const pad = (hi - lo) * 0.04 || 1; lo -= pad; hi += pad;
    const bw = (W - P.l - P.r) / N, X = k => P.l + (k + 0.5) * bw, Y = v => P.t + (hi - v) / (hi - lo) * PH;
    const f = v => v.toFixed(1);
    // 가로 눈금(가격) — 4~5줄
    const st = (() => { const r = (hi - lo) / 4, m = Math.pow(10, Math.floor(Math.log10(r))), k = r / m; return (k > 5 ? 10 : k > 2 ? 5 : k > 1 ? 2 : 1) * m; })();
    let g = ''; for (let v = Math.ceil(lo / st) * st; v <= hi; v += st) g += `<line x1="${P.l}" x2="${W - P.r}" y1="${f(Y(v))}" y2="${f(Y(v))}" class="pk-g"/><text x="${W - P.r + 6}" y="${f(Y(v) + 4)}" class="pk-ax">${fmt(v, st < 1 ? 2 : 0)}</text>`;
    // 달 눈금
    let mo = ''; ix.forEach((i, k) => { const t = c.t[i], p = k ? c.t[i - 1] : ''; if (k && t.slice(5, 7) !== p.slice(5, 7)) mo += `<line x1="${f(X(k))}" x2="${f(X(k))}" y1="${P.t}" y2="${Hh - P.b}" class="pk-g"/><text x="${f(X(k))}" y="${Hh - 5}" class="pk-ax c">${+t.slice(5, 7)}월</text>`; });
    // 매수 구간(매수가 사이)·계획선 — 이름만(값은 아래 계획 칸에)
    const band = buys.length ? `<rect x="${P.l}" width="${W - P.l - P.r}" y="${f(Y(Math.max(...buys)))}" height="${f(Math.max(2, Y(Math.min(...buys)) - Y(Math.max(...buys))))}" class="pk-bz"/>` : '';
    const lab = [];
    const hl = (v, col, name, dash, w) => { if (v == null) return ''; lab.push({y: Y(v), col, name}); return `<line x1="${P.l}" x2="${W - P.r}" y1="${f(Y(v))}" y2="${f(Y(v))}" stroke="${col}" stroke-width="${w}"${dash ? ` stroke-dasharray="${dash}"` : ''}/>`; };
    const lines = buys.map((v, k) => hl(v, PK.buy, `매수${k + 1}`, '', 1.2)).join('') + sells.map((v, k) => hl(v, PK.sell, `매도${k + 1}`, '4 3', 1.2)).join('') + hl(stop, PK.stop, '손절', '6 4', 1.6);   // 12/17 디자인 점검(아스트라·제미나이): 선 이름·값은 아래 가격 직선에 한 번만 — 차트에는 선만, 매도는 점선으로 하락 봉 파랑과 구분
    lab.sort((a, b) => a.y - b.y); for (let k = 1; k < lab.length; k++) if (lab[k].y - lab[k - 1].y < 13) lab[k].y = lab[k - 1].y + 13;   // 이름표 겹치지 않게
    const labs = lab.map(o => `<text x="${W - P.r - 4}" y="${f(o.y - 3)}" class="pk-lab" fill="${o.col}">${o.name}</text>`).join('');
    // 이동평균
    const ml = (a, col, w) => { const pts = ix.map((i, k) => a[i] == null ? null : `${f(X(k))},${f(Y(a[i]))}`).filter(Boolean); return pts.length > 1 ? `<polyline points="${pts.join(' ')}" fill="none" stroke="${col}" stroke-width="${w}"/>` : ''; };
    // 캔들·거래량
    let cd = '', vo = ''; const vmax = Math.max(...ix.map(i => c.v[i] || 0)) || 1, vb = Hh - P.b;
    ix.forEach((i, k) => { const up = c.c[i] >= (i ? c.c[i - 1] : c.o[i]) ? c.c[i] >= c.o[i] : c.c[i] >= c.o[i], col = c.c[i] >= c.o[i] ? PK.up : PK.dn, x = X(k), w = Math.max(1, bw * 0.62);
      cd += `<line x1="${f(x)}" x2="${f(x)}" y1="${f(Y(c.h[i]))}" y2="${f(Y(c.l[i]))}" stroke="${col}"/><rect x="${f(x - w / 2)}" y="${f(Y(Math.max(c.o[i], c.c[i])))}" width="${f(w)}" height="${f(Math.max(1, Math.abs(Y(c.o[i]) - Y(c.c[i]))))}" fill="${col}"/>`;
      const vh = (c.v[i] || 0) / vmax * VH; vo += `<rect x="${f(x - w / 2)}" y="${f(vb - vh)}" width="${f(w)}" height="${f(vh)}" fill="${(i && c.c[i] >= c.c[i - 1]) || (!i && up) ? 'rgba(224,49,49,.25)' : 'rgba(28,126,214,.25)'}"/>`; });
    // 검증된 보조 신호(표시 중인 것만) — Picker 차트와 같은 색(◆), 이름은 범례(cp-lg)
    let xm = ''; if (window.XSIG) XSIG.marks(d.xsig).forEach(m => { const pos = new Map(ix.map((i, k) => [c.t[i], k])); m.days.forEach((dt, j) => { const k = pos.get(dt); if (k == null) return; const i = ix[k];
      const y = m.side === 'warn' ? Y(c.h[i]) - 8 : Y(c.l[i]) + 8, x = X(k);
      xm += `<path d="M${f(x)} ${f(y - 4)}L${f(x + 4)} ${f(y)}L${f(x)} ${f(y + 4)}L${f(x - 4)} ${f(y)}Z" fill="${m.color}"><title>${esc(m.name)} ${dt}</title></path>`
; }); });   // 이름은 그림 위에 쓰지 않고 아래 범례에(계획선 이름표와 겹치지 않게)
    // 참고(검증 미달) — 속 빈 무채색 ◇ 봉 아래·□ 봉 위 + '참고'(Picker 차트와 같은 부품 xsig.js refSvg, chart/TURNPTS.md 14절)
    if (window.XSIG) { const pos = new Map(ix.map((i, k) => [c.t[i], k])), rc = XSIG.refColor(), rb = XSIG.refBg ? XSIG.refBg() : '#fff'; XSIG.refMarks(d.ref, d.ticker).forEach(m => { const k = pos.get(m.day); if (k == null) return; const i = ix[k];
      xm += XSIG.refSvg(m, X(k), m.pos === 'above' ? Y(c.h[i]) : Y(c.l[i]), rc, `${m.title} ${m.day}`, rb); }); }
    // 12/17 21:49 석스님 "고점끼리 연결한 선, 저점 연결한 선 — 추세 흐름 쉽게 탁" — 기본 일봉 6개월에도 추세선(주봉과 같은 규칙, 일봉 눈금: 앞뒤 5일 꼭짓점, 두 달 넘게 이어진 선)
    const DB = ix.map(i => ({o: c.o[i], h: c.h[i], l: c.l[i], c: c.c[i]})), tlo = {K: 5, gap: 10, len: 40, back: N};
    const tld = (q, col, nm) => { if (!q) return ''; const at = k => Y(Math.exp(q.y0 + q.s * (k - q.a))), e = N - 1;
      return `<line x1="${f(X(q.a))}" y1="${f(at(q.a))}" x2="${f(X(e))}" y2="${f(at(e))}" stroke="${col}" stroke-width="2.2" opacity=".9"/><text x="${f(X(e) - 2)}" y="${f(at(e) + (nm === '지지선' ? 14 : -6))}" class="pk-tl" fill="${col}">${nm}</text>`; };
    const tlines = tld(trendLine(DB, true, tlo), '#12b886', '지지선') + tld(trendLine(DB, false, tlo), '#f03e3e', '저항선');
    const last = c.c[n0 - 1];
    const lastTag = `<rect x="${W - P.r + 2}" y="${f(Y(last) - 9)}" width="${P.r - 4}" height="18" rx="4" fill="${c.c[n0 - 1] >= c.c[n0 - 2] ? PK.up : PK.dn}"/><text x="${W - P.r + 6}" y="${f(Y(last) + 4)}" class="pk-last">${fmt(last, 2)}</text>`;
    return `<svg class="pk" viewBox="0 0 ${W} ${Hh}" width="${W}" height="${Hh}" role="img" aria-label="${esc(d.ticker)} 일봉 6개월 · 이동평균 · 매수 구간 · 손절선">${g}${mo}${band}${vo}${ml(m200, PK.ma200, 2)}${ml(m50, PK.ma50, 1.5)}${ml(m20, PK.ma20, 1.5)}${cd}${xm}${lines}${tlines}${lastTag}</svg>`;
  }
  /* ---- 주봉 5년 · 추세선(12/17 21:30 석스님 "이런 가상의 지지선 그려줄 수 있어? 핀비즈에서도 그런 기능") ----
     Finviz는 추세선을 그림(이미지)으로만 보여 주고 선의 좌표는 내보내지 않는다(스크리너에는 '패턴 이름'만) → 선은 우리 코드가 긋는다.
     · 재료: Picker 주봉(../chart/data/h/<티커>.json w, 약 5.7년) + 그 뒤 일봉으로 이번 주까지 이어 붙임. 로그 눈금.
     · 꼭짓점(피벗): 앞뒤 5주 안에서 가장 낮은 저가·가장 높은 고가.
     · 지지 추세선: 피벗 저점 두 개를 잇고, 그 뒤 모든 주의 저가가 선보다 3% 넘게 아래로 가지 않으며 종가가 1.5% 넘게 깨지지 않은 선 가운데
       ① 선에 3% 안으로 닿은 저점 수 ② 길이 ③ 최근성 점수가 가장 높은 것. 저항 추세선은 고점으로 똑같이(위아래만 반대).
     · 가로선: Picker가 이미 계산한 지지·저항(닿은 횟수)과 52주 최저·사상 최고. 숫자를 적어 넣지 않고 읽어 그리기만.
     · 앞보기는 최대 3개월(13주, 석스님 12/9 규칙) — 두 선이 13주 안에 만나면 꼭짓점까지 점선, 아니면 13주까지만. */
  const wkFri = s => { const d = new Date(s + 'T00:00:00Z'), k = (5 - d.getUTCDay() + 7) % 7; d.setUTCDate(d.getUTCDate() + k); return d.toISOString().slice(0, 10); };
  function weekly(h, d) {
    const w = h && h.w; if (!w || !(w.t || []).length) return null;
    const B = w.t.map((t, i) => ({t, o: w.o[i], h: w.h[i], l: w.l[i], c: w.c[i]})).filter(b => b.c != null && b.h != null && b.l != null);
    const last = B.length ? B[B.length - 1].t : '', c = d.chart || {};
    (c.t || []).forEach((t, i) => { if (t <= last) return; const k = wkFri(t), b = B[B.length - 1];
      if (b && b.t === k) { b.h = Math.max(b.h, c.h[i]); b.l = Math.min(b.l, c.l[i]); b.c = c.c[i]; }
      else B.push({t: k, o: c.o[i], h: c.h[i], l: c.l[i], c: c.c[i]}); });
    return B;
  }
  function trendLine(B, lo, o = {}) {   // lo = true 지지(저점), false 저항(고점) · o = 일봉용 {K, gap, len, back}
    const n = B.length, K = o.K || 5, v = B.map(b => Math.log(lo ? b.l : b.h)), cl = B.map(b => Math.log(b.c)), sg = lo ? 1 : -1;
    const piv = []; for (let i = K; i < n - 2; i++) { const a = Math.max(0, i - K), z = Math.min(n - 1, i + K); let ok = true;
      for (let j = a; j <= z; j++) if (j !== i && sg * (v[j] - v[i]) < 0) { ok = false; break; } if (ok) piv.push(i); }
    let best = null; const from = Math.max(0, n - (o.back || 170)), GAP = o.gap || 8, LEN = o.len || 26;
    for (let x = 0; x < piv.length; x++) for (let y = x + 1; y < piv.length; y++) { const a = piv[x], b = piv[y];
      if (a < from || b - a < GAP || n - 1 - a < LEN) continue;   // 반년 넘게 이어진 선만(최근 몇 주 꺾임은 빼고)
      const s = (v[b] - v[a]) / (b - a), Y = i => v[a] + s * (i - a);
      let bad = false; for (let i = a; i < n; i++) if (sg * (v[i] - Y(i)) < -0.03 || sg * (cl[i] - Y(i)) < -0.015) { bad = true; break; }
      if (bad) continue;
      const now = Y(n - 1); if (Math.abs(cl[n - 1] - now) > 0.35) continue;   // 지금 가격에서 너무 먼 선은 뺌
      const touch = piv.filter(i => i >= a && Math.abs(v[i] - Y(i)) < 0.03).length;
      const score = touch * 2 + (b - a) / 26 + (b - from) / 52;
      if (!best || score > best.score) best = {a, b, s, y0: v[a], score, touch}; }
    return best;
  }
  function pkWSvg(d, B, W, Hh) {
    const n0 = B.length, N = Math.min(262, n0), s0 = n0 - N, L = d.levels || {}, T = d.trend || {}, AH = 13;
    const sup = trendLine(B, true), res = trendLine(B, false);
    const lnAt = (q, i) => Math.exp(q.y0 + q.s * (i - q.a));
    let apex = null; if (sup && res && sup.s > res.s) { const k = (res.y0 - res.s * res.a - sup.y0 + sup.s * sup.a) / (sup.s - res.s); if (k > n0 - 1) apex = {k, p: lnAt(sup, k)}; }
    const ahead = apex && apex.k - (n0 - 1) <= AH ? apex.k - (n0 - 1) : AH;
    const P = {l: 6, r: 168, t: 10, b: 20}, VW = N + AH, bw = (W - P.l - P.r) / VW, X = k => P.l + (k + 0.5) * bw;
    const ath = Math.max(...B.map(b => b.h)), hz = [];
    (L.resistances || []).slice(0, 2).forEach(r => hz.push({p: r.price, c: '#4dabf7', t: `저항 ${money(r.price)}${r.touches > 1 ? ` · ${r.touches}번 막힘` : ''}`}));
    (L.supports || []).slice(0, 2).forEach(r => hz.push({p: r.price, c: '#69db7c', t: `지지 ${money(r.price)}${r.touches > 1 ? ` · ${r.touches}번 받침` : ''}`}));
    if (ath && !hz.some(z => Math.abs(z.p / ath - 1) < 0.01)) hz.push({p: ath, c: '#e599f7', t: `5년 최고 ${money(ath)}`});
    let lo = Infinity, hi = -Infinity; for (let i = s0; i < n0; i++) { lo = Math.min(lo, B[i].l); hi = Math.max(hi, B[i].h); }
    hz.forEach(z => { lo = Math.min(lo, z.p); hi = Math.max(hi, z.p); });
    const LL = Math.log(lo) - 0.04, LH = Math.log(hi) + 0.04, Y = v => P.t + (LH - Math.log(v)) / (LH - LL) * (Hh - P.t - P.b), f = v => v.toFixed(1);
    let g = ''; [10, 20, 50, 100, 200, 300, 500, 1000, 2000, 5000].forEach(v => { if (v > Math.exp(LL) && v < Math.exp(LH)) g += `<line x1="${P.l}" x2="${f(X(N - 1))}" y1="${f(Y(v))}" y2="${f(Y(v))}" class="pk-g"/><text x="${f(X(N - 1) + 4)}" y="${f(Y(v) + 4)}" class="pk-ax">${v}</text>`; });
    let yr = ''; for (let k = 1; k < N; k++) { const a = B[s0 + k - 1].t, b = B[s0 + k].t; if (a.slice(0, 4) !== b.slice(0, 4)) yr += `<line x1="${f(X(k))}" x2="${f(X(k))}" y1="${P.t}" y2="${Hh - P.b}" class="pk-g"/><text x="${f(X(k))}" y="${Hh - 5}" class="pk-ax c">${b.slice(0, 4)}</text>`; }
    const fut = `<rect x="${f(X(N - 1) + bw / 2)}" y="${P.t}" width="${f(AH * bw)}" height="${Hh - P.t - P.b}" class="pk-fut"/>`;
    let cd = ''; const w = Math.max(1, bw * 0.6);
    for (let k = 0; k < N; k++) { const b = B[s0 + k], col = b.c >= b.o ? PK.up : PK.dn, x = X(k);
      cd += `<line x1="${f(x)}" x2="${f(x)}" y1="${f(Y(b.h))}" y2="${f(Y(b.l))}" stroke="${col}" stroke-width=".8"/><rect x="${f(x - w / 2)}" y="${f(Y(Math.max(b.o, b.c)))}" width="${f(w)}" height="${f(Math.max(.8, Math.abs(Y(b.o) - Y(b.c))))}" fill="${col}"/>`; }
    const wma = (m) => { const o = []; for (let k = 0; k < N; k++) { const i = s0 + k; if (i < m - 1) continue; let t = 0; for (let j = i - m + 1; j <= i; j++) t += B[j].c; o.push(`${f(X(k))},${f(Y(t / m))}`); } return o.length > 1 ? `<polyline points="${o.join(' ')}" fill="none" stroke-width="1.4" stroke="` : ''; };
    const m40 = wma(40), m10 = wma(10);
    const hzl = hz.map(z => `<line x1="${P.l}" x2="${f(X(N - 1 + AH))}" y1="${f(Y(z.p))}" y2="${f(Y(z.p))}" stroke="${z.c}" stroke-width="1.2" stroke-dasharray="5 4"/>`).join('');
    const tl = (q, col) => { if (!q) return ''; const a = Math.max(q.a, s0), e = n0 - 1, x2 = e + ahead;
      return `<line x1="${f(X(a - s0))}" y1="${f(Y(lnAt(q, a)))}" x2="${f(X(e - s0))}" y2="${f(Y(lnAt(q, e)))}" stroke="${col}" stroke-width="2.4"/><line x1="${f(X(e - s0))}" y1="${f(Y(lnAt(q, e)))}" x2="${f(X(x2 - s0))}" y2="${f(Y(lnAt(q, x2)))}" stroke="${col}" stroke-width="2" stroke-dasharray="3 4"/>`; };
    const last = B[n0 - 1].c;
    const labs = [...hz.map(z => ({y: Y(z.p), c: z.c, t: z.t})),
      ...(res ? [{y: Y(lnAt(res, n0 - 1)), c: '#ff6b6b', t: `${res.s > 0 ? '오르는' : '내리는'} 저항선 ${money(lnAt(res, n0 - 1))}`}] : []),
      ...(sup ? [{y: Y(lnAt(sup, n0 - 1)), c: '#38d9a9', t: `${sup.s >= 0 ? '오르는' : '내리는'} 지지선 ${money(lnAt(sup, n0 - 1))}`}] : [])].sort((a, b) => a.y - b.y);
    for (let k = 1; k < labs.length; k++) if (labs[k].y - labs[k - 1].y < 14) labs[k].y = labs[k - 1].y + 14;
    const lx = W - P.r + 8, labT = labs.map(o => `<text x="${lx}" y="${f(o.y + 4)}" class="pk-wl" fill="${o.c}">${esc(o.t)}</text>`).join('');
    const dot = `<circle cx="${f(X(N - 1))}" cy="${f(Y(last))}" r="3.5" fill="#212529"/>`;
    const ap = apex && apex.k - (n0 - 1) <= AH ? `<circle cx="${f(X(apex.k - s0))}" cy="${f(Y(apex.p))}" r="4" fill="#fff" stroke="#212529" stroke-width="1.5"/>` : '';
    const svg = `<svg class="pk pkw" viewBox="0 0 ${W} ${Hh}" width="${W}" height="${Hh}" role="img" aria-label="${esc(d.ticker)} 주봉 5년 로그 눈금 · 추세선 · 지지·저항">${fut}${g}${yr}${hzl}${m40 ? m40 + PK.ma200 + '"/>' : ''}${m10 ? m10 + PK.ma50 + '"/>' : ''}${cd}${tl(res, '#ff6b6b')}${tl(sup, '#38d9a9')}${ap}${dot}${labT}</svg>`;
    let note = '';
    if (sup && res && apex) { const wk = Math.round(apex.k - (n0 - 1)); note = wk <= AH ? `지지선과 저항선이 좁혀지는 삼각형 — 꼭짓점이 약 ${wk}주 뒤 ${money(apex.p)} 부근, 그 전에 한쪽으로 빠져나올 가능성이 크다.` : `지지선과 저항선이 좁혀지는 중 — 꼭짓점은 3개월 넘게 남았다(약 ${wk}주 뒤).`; }
    else if (sup && res) note = '지지선과 저항선이 벌어지는 중 — 변동 폭이 커지는 모양.';
    return {svg, note, sup, res};
  }
  // 근거 — Picker 화면의 판정 머리(render)·지금 차트 읽기(renderChartRead)·각도(renderWhy)에서 쓰는 칸 그대로
  function pkWhy(d, kind, extra) {
    const v = d.view || {}, m = d.model || {}, t = d.trend || {}, S = d.sepa || {}, p = d.price, out = [];
    if (m.dec_up != null) out.push(`<b>Picker 판정 ${esc(v.verdict || m.verdict || '')}</b> — ${v.src === 'ai' ? '판정자 A·B·C 합의 · ' : ''}다각도 모델 점수 ${m.dec_up >= 6 ? `상위 ${11 - m.dec_up}0%` : `하위 ${m.dec_up}0%`} 구간(10단계 중 ${m.dec_up})${m.hist && m.hist.hit != null ? ` · 과거 같은 구간 20거래일 뒤 시장보다 잘 간 비율 ${fmt(m.hist.hit, 0)}%` : ''}`);
    const rel = (x, nm) => x == null || !p ? null : `${nm} ${p >= x ? '위' : '아래'}(${pct((p / x - 1) * 100, 1)})`;
    const mas = [rel(t.ma20, '20일선'), rel(t.ma50, '50일선'), rel(t.ma200, '200일선')].filter(Boolean);
    out.push(`<b>추세 ${esc(d.phase || '')}</b>${d.phase_note ? ` — ${esc(d.phase_note)}` : ''}${mas.length ? ` · 가격이 ${mas.join(', ')}` : ''}`);
    if (S.ok !== false && S.verdict) out.push(`<b>미너비니 SEPA ${esc(S.verdict)}</b> — ${S.stage != null ? `${S.stage}단계 · ` : ''}트렌드 템플릿 ${S.tt_pass ?? '–'}/8${S.rs_rating != null ? ` · RS 등급 ${fmt(S.rs_rating, 0)}` : ''}${(S.tt_missing || []).length ? ` · 못 넘은 것 ${esc(S.tt_missing.join(', '))}` : ''}`);
    if (t.rsi14 != null) out.push(`<b>RSI ${fmt(t.rsi14, 0)}</b> — ${t.rsi14 >= 70 ? '과열 구간' : t.rsi14 <= 30 ? '과매도 구간' : t.rsi14 >= 55 ? '사는 힘이 조금 더 센 중립 위쪽' : t.rsi14 <= 45 ? '파는 힘이 조금 더 센 중립 아래쪽' : '중립'}`);
    (extra || []).forEach(x => out.push(x));
    return `<ul class="cp-why">${out.map(x => `<li>${x}</li>`).join('')}</ul>`;
  }
  function pkAng(d) {
    const A = (d.model || {}).angles || []; if (!A.length) return '';
    return `<ul class="cp-ang" data-textfit="off">${A.map(a => { const s = a.score || 0, w = Math.min(50, Math.abs(s) * 50), why = [a.pos.length ? '＋ ' + a.pos.join(', ') : '', a.neg.length ? '− ' + a.neg.join(', ') : ''].filter(Boolean).join(' · ') || '영향 작음';
      return `<li title="${esc(why)}"><span class="nm">${esc(a.angle)}</span><span class="bar"><i class="${s >= 0 ? 'p' : 'n'}" style="width:${w.toFixed(0)}%"></i></span></li>`; }).join('')}</ul>
      ${((d.view || {}).watch || []).length ? `<ul class="cp-why cp-wt">${d.view.watch.map(x => `<li>${esc(x)}</li>`).join('')}</ul>` : ''}`;
  }
  /* 12/17 20:37 석스님 "일부 매수·1차 매수 … 직선으로 그어서 거기에 표시해서 한 줄로, 시각적으로": 계획 칩 줄 → 가격 직선 한 줄.
     왼쪽 = 낮은 값(손절·매수), 오른쪽 = 높은 값(매도), 검은 눈금 = 지금. 이름표는 값 순서대로 위·아래 번갈아(겹치지 않게).
     값은 Picker 계획(view.plan, 없으면 levels) 그대로 — 화면은 읽어 그리기만. */
  function pkPlan(d) {
    const L = levOf(d), p = d.price; let rows = ((d.view || {}).plan || []).slice();
    if (!rows.length) { (L.buy || []).forEach((x, i) => rows.push({do: `${i + 1}차 매수`, price: x})); if (L.stop) rows.push({do: '손절', price: L.stop}); (L.sell || []).forEach((x, i) => rows.push({do: `${i + 1}차 매도`, price: x})); }
    rows = rows.filter(r => r.price != null && isFinite(r.price)); if (!rows.length || !p) return '';
    const k = s => /매수/.test(s) ? 'buy' : /손절/.test(s) ? 'stop' : /매도|정리|줄이기/.test(s) ? 'sell' : '';
    const near = r => Math.abs(r.price / p - 1) < 5e-4;
    const pts = rows.map(r => ({x: r.price, k: k(r.do), t: near(r) ? `지금 · ${r.do}` : r.do, now: near(r), when: r.when}));
    if (!pts.some(q => q.now)) pts.push({x: p, k: 'now', t: '지금', now: true});
    const xs = pts.map(q => q.x), lo = Math.min(...xs), hi = Math.max(...xs), pad = (hi - lo) * 0.04 || 1;
    const X = v => (v - lo + pad) / (hi - lo + 2 * pad) * 100;
    const by = c => rows.filter(r => k(r.do) === c).map(r => r.price);
    const zone = (a, b2, c) => `<span class="cl-z ${c}" style="left:${X(Math.min(a, b2)).toFixed(2)}%;width:${Math.max(1, Math.abs(X(b2) - X(a))).toFixed(2)}%"></span>`;
    const bu = by('buy'), se = by('sell'), st = by('stop');
    let z = '';
    if (st.length) z += zone(lo - pad, Math.max(...st), 'stop');
    if (bu.length) z += zone(Math.min(...bu), Math.max(...bu), 'buy');
    if (se.length) z += zone(Math.min(...se), Math.max(...se), 'sell');
    pts.sort((a, b2) => a.x - b2.x);
    const m = pts.map((q, i) => { const x = X(q.x), al = x < 12 ? 'l' : x > 88 ? 'r' : 'c';
      return `<span class="cl-m ${q.k}${q.now ? ' now' : ''} ${i % 2 ? 'dn' : 'up'} ${al}" style="left:${x.toFixed(2)}%" title="${esc([q.when, q.now ? '' : `지금에서 ${pct((q.x / p - 1) * 100, 1)}`].filter(Boolean).join(' · '))}"><i></i><em>${esc(q.t)}${q.now ? '' : ` <b class="num">${money(q.x)}</b> <small>${pct((q.x / p - 1) * 100, 1)}</small>`}</em></span>`; }).join('');
    return `<div class="cp-line" data-textfit="off" role="img" aria-label="가격 계획 직선 — 손절·매수·지금·매도 위치"><span class="cl-t"></span>${z}${m}</div>`;
  }
  // 직선 이름표 겹침 풀기 — 값 순서대로 위·아래·위 둘째·아래 둘째 줄 가운데 비어 있는 첫 줄에(그려진 뒤 실제 폭으로 잼)
  function layLine(box) {
    const ln = box.querySelector('.cp-line'); if (!ln) return;
    const ms = [...ln.querySelectorAll('.cl-m')], S = ['up', 'dn', 'up2', 'dn2'];
    const once = () => { const end = [-1e9, -1e9, -1e9, -1e9]; let used = 0, ok = true;
      ms.forEach(m => { m.classList.remove(...S); m.classList.add('up'); const r = m.querySelector('em').getBoundingClientRect();
        let k = [0, 1, 2, 3].find(j => end[j] + 8 <= r.left); if (k == null) { ok = false; k = end.indexOf(Math.min(...end)); }
        m.classList.remove('up'); m.classList.add(S[k]); end[k] = r.right; used = Math.max(used, k); });
      ln.classList.toggle('two', used >= 2); return ok; };
    ln.classList.remove('np');
    if (!once()) { ln.classList.add('np'); once(); }   // 좁은 화면: % 를 빼고(대면 보임) 다시 — 그래도 안 되면 겹침 최소 줄
  }
  async function pick(el, t, kind) {
    el.querySelectorAll('.cr-row').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.h === t && b.dataset.kind === kind)));
    C.sel = {t, kind};
    const box = el.querySelector('.cp'); if (!box) return;
    box.className = 'cp ' + kind; box.innerHTML = `<p class="empty">${esc(t)} Picker 차트를 불러오는 중입니다.</p>`;
    const d = await getT(t);
    if (!C.sel || C.sel.t !== t || !box.isConnected) return;
    if (!d || !d.chart) { box.innerHTML = `<p class="empty">${esc(t)} Picker 자료가 없습니다. <a class="ch-open" href="#chart/${encodeURIComponent(t)}">종목 화면 열기 ›</a></p>`; return; }
    const v = d.view || {}, vc = VCLS[v.verdict] || '';
    const z = kind === 'buy' ? ((C.t10 || {}).pool || []).find(x => x.t === t) : null, x = kind === 'sell' ? ((C.idx || {}).list || []).find(y => y.t === t) : null;
    const extra = [];
    if (z) extra.push(`<b>TOP10 ${z.tier === 'cand' ? '후보' : '확신 높음'}</b> — 가격 조건 통과(지금 가격이 1차 매수가 + ATR 1배 안, 손절가 위)`);
    if (x && (x.sig || []).length) extra.push(`<b>매도 신호</b> — ${esc(x.sig.join(', '))}${x.r1 != null ? ` · 1달 ${pct(x.r1, 1)}` : ''}`);
    box.innerHTML = `<header class="cp-h"><b class="cp-tk">${esc(t)}</b><span class="cp-n">${esc(d.name || '')}${d.sector ? ` · ${esc(d.sector)}` : ''}</span><span class="cp-v ${vc}">${esc(v.verdict || '')}</span>${window.XSIG ? XSIG.tags(d.xsig) + XSIG.refChip(d.ref, t) : ''}
        <span class="cp-px num">${money(d.price)} <small>${esc(sdate(d.asof))} 종가</small></span><a class="ch-open" href="#chart/${encodeURIComponent(t)}">종목 화면 ›</a></header>
      ${v.headline ? `<p class="cp-hl" data-g>${esc(v.headline)}</p>` : ''}
      <div class="cp-tf" role="group" aria-label="차트 기간"><button type="button" data-tf="d"${C.tf !== 'w' ? ' class="on"' : ''}>일봉 6개월</button><button type="button" data-tf="w"${C.tf === 'w' ? ' class="on"' : ''}>주봉 5년 · 추세선</button></div>
      <div class="cp-chart"></div>
      <p class="cp-wn" data-g hidden></p>
      <p class="cp-lg" data-textfit="off"><span><i style="border-color:${PK.ma20}"></i>20일선</span><span><i style="border-color:${PK.ma50}"></i>50일선</span><span><i style="border-color:${PK.ma200}"></i>200일선</span><span><i style="border-color:#12b886"></i>지지선(저점 이음)</span><span><i style="border-color:#f03e3e"></i>저항선(고점 이음)</span>${window.XSIG ? XSIG.marks(d.xsig).map(m => `<span class="xsig-lg" data-xsig="${esc(m.id)}" role="button" tabindex="0" style="color:${m.color}">◆ ${esc(m.short)}</span>`).join('') : ''}${window.XSIG ? XSIG.refLegend(d.ref, t) : ''}</p>
      ${pkPlan(d)}
      <div class="cp-ev"><div><h4>왜 ${kind === 'buy' ? '매수' : '매도'} 후보인가</h4>${pkWhy(d, kind, extra)}</div><div><h4>각도별 힘 <small>빨강 = 시장보다 잘 갈 쪽 · 파랑 = 못 갈 쪽 · 막대에 대면 항목</small></h4>${pkAng(d)}</div></div>`;
    const cv = box.querySelector('.cp-chart'), wn = box.querySelector('.cp-wn'), lg = box.querySelector('.cp-lg');
    const draw = async () => { if (!cv.isConnected) return; const w = Math.round(cv.clientWidth), h = Math.round(cv.clientHeight); if (w <= 50 || h <= 50) return;
      if (C.tf === 'w') { const B = weekly(await getH(t), d); if (!cv.isConnected || C.tf !== 'w') return;
        const R = B && B.length > 30 ? pkWSvg(d, B, w, h) : null;
        cv.innerHTML = R ? R.svg : '<p class="empty">주봉 자료가 없습니다.</p>'; wn.hidden = !(R && R.note); wn.textContent = R && R.note || '';
        lg.innerHTML = '<span><i style="border-color:#ff6b6b"></i>저항 추세선</span><span><i style="border-color:#38d9a9"></i>지지 추세선</span><span><i class="st"></i>가로 지지·저항</span><span><i style="border-color:' + PK.ma50 + '"></i>10주선</span><span><i style="border-color:' + PK.ma200 + '"></i>40주선</span><span class="h">로그 눈금 · 오른쪽 회색 = 앞으로 3개월</span>'; }
      else { cv.innerHTML = pkSvg(d, w, h); wn.hidden = true; lg.innerHTML = lg0; if (window.XSIG) XSIG.bind(cv); }
      layLine(box); };
    const lg0 = lg.innerHTML;
    box.querySelectorAll('.cp-tf button').forEach(b => b.onclick = () => { C.tf = b.dataset.tf; box.querySelectorAll('.cp-tf button').forEach(x => x.classList.toggle('on', x === b)); draw(); });
    draw(); if (C.ro) C.ro.disconnect(); C.ro = new ResizeObserver(() => { clearTimeout(C.rt); C.rt = setTimeout(draw, 60); }); C.ro.observe(cv);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { if (box.isConnected) layLine(box); });
    if (typeof gloss === 'function') gloss(box);
    if (window.XSIG) XSIG.bind(box);
    if (window.TextFit && window.TextFit.run) window.TextFit.run(box);
  }
  // 신고가·신저가 가운데 원인이 기사·회사 발표로 확인된 것만(‘뚜렷한 개별 뉴스 없음’·‘추정’은 뺌) — 12/8 21:19 석스님
  function moves() {
    const W = C.why; if (!W) return '';
    const sure = x => x && x.line && !/뚜렷한 개별 뉴스 없음|추정/.test(x.line);
    const L = [...(W.nh || []).filter(sure).map(x => ({...x, k: 'up', w: '신고가'})), ...(W.nl || []).filter(sure).map(x => ({...x, k: 'down', w: '신저가'}))];
    if (!L.length) return '';
    return `<h2 class="sec">확인된 특이 사항 <small>${esc(sdate(W.asof))}</small></h2><ul class="ch-odd">${L.map(x => `<li><a href="#chart/${encodeURIComponent(x.t)}"><b>${esc(x.t)}</b><i class="${x.k}">${x.w}</i></a><span data-g>${esc(x.line)}</span></li>`).join('')}</ul>`;
  }
  function form() {
    return `<form class="ch-find" autocomplete="off"><label for="ch-q">종목 화면 열기</label><input id="ch-q" name="q" placeholder="티커 (예: NVDA)" maxlength="12" autocapitalize="characters" spellcheck="false"><button type="submit">열기</button></form>`;
  }
  /* 12/17 20:25 석스님 "개별 종목을 치면 mdd가 위에 보이는데 그걸 아래쪽 어딘가에 넣어주고 … 아래쪽에 물어보기 없애주고":
     낙폭(물속 그래프) 칸을 종목 화면 위에서 빼서 Picker 화면 안 차트 칸 바로 아래(근거 접는 칸 위)에 넣는다(같은 출처 iframe).
     '물어보기'는 브리프 안에서만 숨긴다(Picker 단독 화면은 그대로). 숫자는 그대로 core/data/drawdown.json을 읽기만. */
  const DD_CSS = `header.top{display:none!important}#ask-card{display:none!important}
    .ch-ddc{padding:16px 20px 12px}.ch-ddc h2{display:flex;align-items:baseline;gap:8px;margin:0 0 6px}.ch-ddc h2 small{font-size:12.5px;color:#8a929c;font-weight:500}
    .ch-ddc .ch-dd{border:0;padding:0;margin:0;background:none}.ch-ddc .h{margin:0 0 4px;font-size:15px;text-align:left}.ch-ddc .h b.down{color:#2456c8}.ch-ddc .note{margin:0;font-size:13px;color:#8a929c}
    .ch-ddc .bf-msp{display:block;width:100%;height:auto;max-height:170px}.ch-dd .b3{stroke:#a3b1b8;stroke-width:1;stroke-dasharray:3 3;vector-effect:non-scaling-stroke}
    .ch-dd polyline{fill:none;stroke:#2456c8;stroke-width:1.6;vector-effect:non-scaling-stroke}.ch-dd .z0{stroke:#a3b1b8;stroke-width:1;vector-effect:non-scaling-stroke}
    .ch-dd .ar{fill:rgba(36,86,200,.08);stroke:none}.ch-dd circle{fill:#9a7420}.ch-dd text{font-size:13px;fill:#6b7b85}
    .ch-ddc .bf-msp-l{display:block;font-size:12px;color:#52616d;margin:2px 0 0}
    .ch-tlc .pk{display:block;width:100%;height:auto}.ch-tlc .pk-g{stroke:#eef0f2;stroke-width:1}.ch-tlc .pk-ax{font-size:11px;fill:#6b7280}.ch-tlc .pk-ax.c{text-anchor:middle}
    .ch-tlc .pk-fut{fill:#f1f3f5}.ch-tlc .pk-wl{font-size:12px;font-weight:800}.ch-tlc .h{margin:6px 0 0;font-size:14px;font-weight:700}
    @media (max-width:640px){.ch-dd text{font-size:17px}}`;
  function ddInto(f, t) {
    let d; try { d = f.contentDocument; } catch (e) { return; }
    if (!d || !d.body) return;
    if (!d.getElementById('brief-embed-css')) { const s = d.createElement('style'); s.id = 'brief-embed-css'; s.textContent = DD_CSS; (d.head || d.body).appendChild(s); }
    const html = ddPanel(t); if (!html) return;
    let box = d.getElementById('brief-dd');
    if (!box) { box = d.createElement('section'); box.id = 'brief-dd'; box.className = 'card ch-ddc';
      const at = d.getElementById('more') || d.getElementById('ask-card'), host = (at && at.parentNode) || d.getElementById('app') || d.body;
      host.insertBefore(box, at && at.parentNode === host ? at : null); }
    box.innerHTML = `<h2>고점 대비 하락(MDD) <small>최근 1년 · 3년 최대·평균 낙폭</small></h2>${html}`;
    // 12/17 21:44 석스님 "그어진 선이 안 보이는데?" — 종목 화면에도 '주봉 5년 · 추세선' 칸(MDD 칸 바로 위, Chart 탭과 같은 코드)
    Promise.all([getT(t), getH(t)]).then(([td, h]) => { if (!td || !box.isConnected) return; const B = weekly(h, td); if (!B || B.length < 30) return;
      let tb = d.getElementById('brief-tl'); if (!tb) { tb = d.createElement('section'); tb.id = 'brief-tl'; tb.className = 'card ch-ddc ch-tlc'; box.parentNode.insertBefore(tb, box); }
      const put = () => { const w = Math.round((tb.clientWidth || 900) - 40), R = pkWSvg(td, B, Math.max(320, w), 360);
        tb.innerHTML = `<h2>추세선 <small>주봉 5년 · 로그 눈금 · 오른쪽 회색 = 앞으로 3개월</small></h2>${R.svg}${R.note ? `<p class="h">${esc(R.note)}</p>` : ''}<p class="bf-msp-l">초록 = 저점을 이은 지지선 · 빨강 = 고점을 이은 저항선 · 점선 = 여러 번 받치거나 막힌 가로 가격 · 선은 코드가 고점·저점을 이어 그은 것</p>`; };
      put(); if (d.defaultView && d.defaultView.ResizeObserver) new d.defaultView.ResizeObserver(() => { clearTimeout(tb._t); tb._t = setTimeout(put, 80); }).observe(tb); });
    if (d.defaultView && d.defaultView.TextFit && d.defaultView.TextFit.run) d.defaultView.TextFit.run(box);
  }
  function stock(el, t) {
    t = String(t).toUpperCase().replace(/[^A-Z0-9.\-^=]/g, '');
    el.innerHTML = `<p class="dateline ch-back"><a href="#chart">‹ Chart</a> · <b>${esc(t)}</b> 종목 화면 <a class="ch-new" href="../chart/view.html#${encodeURIComponent(t)}" target="_blank" rel="noopener">새 창으로</a></p>
      <iframe class="ch-frame" title="${esc(t)} 종목 화면" src="../chart/view.html#${encodeURIComponent(t)}" loading="eager"></iframe>`;
    const f = el.querySelector('iframe');
    const put = () => loadDD().then(() => { if (f.isConnected) ddInto(f, t); });
    f.addEventListener('load', put);  // 같은 출처라 Picker 머리·물어보기를 숨기고 낙폭 칸을 차트 아래에 넣는다(S1 2-4)
  }
  async function show(el, t) {
    if (t) { stock(el, t); return; }
    if (!C.t10 && !C.idx) el.innerHTML = '<div class="empty">차트 자료를 불러오는 중입니다.</div>';
    await load();
    if (!C.t10 && !C.idx) { el.innerHTML = '<div class="empty">차트 자료를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'; return; }
    const asof = (C.t10 || {}).asof || (C.idx || {}).asof;
    const lv = C.live && C.live.at ? ` · 장중 ${new Date(C.live.at).toLocaleTimeString('ko-KR', {hour: '2-digit', minute: '2-digit'})}` : '';
    const mv = moves(), ins = insList();
    el.innerHTML = `<div class="ch-bar">${form()}<p class="ch-date">${esc(sdate(asof))} 종가 판정${esc(lv)}</p>${window.XSIG ? XSIG.link() : ''}</div>
      <div class="ch-main">
        <section class="cr-side buy"><h2 class="sec">매수 TOP10</h2>${buyRows()}${mv ? `<div class="ch-mv">${mv}</div>` : ''}</section>
        <section class="cp" aria-live="polite"></section>
        <section class="cr-side sell"><h2 class="sec">매도 TOP10</h2>${sellRows()}</section>
      </div>
      ${ins ? `<div class="ch-band">${ins}</div>` : ''}
      <p class="note bf-foot">규칙(추세·상대 강도·변동성)으로 낸 기술적 신호, 권유 아님. 줄을 누르면 가운데에 그 종목의 Picker 차트와 근거, '종목 화면'에서 Picker 전체.</p>`;
    el.querySelector('.ch-find').onsubmit = ev => { ev.preventDefault(); const q = ev.target.q.value.trim(); if (q) location.hash = 'chart/' + encodeURIComponent(q.toUpperCase()); };
    el.querySelectorAll('.cr-row').forEach(b => b.onclick = () => { pick(el, b.dataset.h, b.dataset.kind); if (innerWidth < 1100) { const cp = el.querySelector('.cp'); if (cp) cp.scrollIntoView({behavior: 'smooth', block: 'start'}); } });
    gloss(el);
    if (window.XSIG) XSIG.bind(el);
    drawRows(el);
    const keep = C.sel && el.querySelector(`.cr-row[data-h="${CSS.escape(C.sel.t)}"][data-kind="${C.sel.kind}"]`), first = keep || el.querySelector('.cr-row');
    if (first) pick(el, first.dataset.h, first.dataset.kind);
    else el.querySelector('.cp').innerHTML = '<p class="empty">오늘 TOP10이 없습니다.</p>';
    if (!C.timer) C.timer = setInterval(async () => {  // 장중 15분 — Chart가 보이고 미국 장중일 때만
      if (document.hidden || !$('#v-chart').classList.contains('on') || location.hash.startsWith('#chart/') || !usOpen()) return;
      C.live = await get(DIR + 'live.json').catch(() => C.live);
      show($('#v-chart'));
    }, 15 * 60e3);
  }
  window.BRIEF_CHART = {show};
})();
