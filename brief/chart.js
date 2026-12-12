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
    await loadDD();
  }
  // 12/10 10:59 석스님 "기업들의 mdd·52주 신고가 대비 하락률… 3년 최대 하락과 평균 하락 값에 선을 연하게" — 숫자는 서버 코드
  // (core/data/drawdown.py, 풀 조정가)가 계산한 core/data/drawdown.json을 읽기만. dd52 = 52주 고점 대비, mdd3 = 3년 최대 낙폭,
  // avgdd3 = 3년 평균 낙폭(−5%보다 깊은 하락 구간 바닥 평균), n_ep = 구간 수, dd_w = 1년 주간 물속 그래프(끝 = dd52).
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
      <p class="bf-msp-l" data-g>최근 1년 물속 그래프(위가 고점) · 연한 선 = ${esc(yrs)} 최대 낙폭 ${x.mdd3 != null ? pct(x.mdd3, 0) : '–'}${avg != null ? ` · ${esc(yrs)} 평균 낙폭 ${pct(avg, 0)}(하락 ${x.n_ep}번)` : ' · 평균 낙폭은 표본 적음'} · ${esc(sdate(x.asof))} 종가</p></section>`;
  }
  // 내부자 점수(30일, 매수 4배 가중) 3 이상·시총 3억$ 이상만 꼬리표 — 숫자는 서버 코드가 계산, 화면은 읽기만
  const insOf = t => { const s = C.ins && C.ins.data && C.ins.data[t]; return s && s.score >= 3 && !s.small ? s : null; };
  const usd = v => v >= 1e6 ? `$${(v / 1e6).toFixed(v >= 1e7 ? 0 : 1)}M` : `$${Math.round(v / 1e3)}K`;
  const insLabel = s => s.cluster ? `내부자 ${s.buyers}명 매수` : s.top_buy ? '경영진 매수' : '내부자 매수';
  const insTip = s => `${insLabel(s)} · 30일 ${usd(s.buy_usd)}${s.sell_usd ? ` · 매도 ${usd(s.sell_usd)}` : ''} · 점수 ${s.score} (참고 — 순위에 안 씀)`;
  const insBadge = t => { const s = insOf(t); return s ? `<i class="ins" title="${esc(insTip(s))}">${esc(insLabel(s))}</i>` : ''; };
  function insList() {
    const I = C.ins; if (!I || !(I.picks || []).length) return '';
    const L = I.picks.slice(0, 8).map(t => [t, I.data[t]]).filter(x => x[1]);
    return `<h2 class="sec">내부자 매수 상위 <small>최근 30일 · ${esc(sdate(String(I.at || '').slice(0, 10)))}</small></h2><ul class="ch-odd ch-ins">${L.map(([t, s]) => `<li><a href="#chart/${encodeURIComponent(t)}"><b>${esc(t)}</b><i class="up">${esc(insLabel(s))}</i></a><span>${esc(usd(s.buy_usd))} 매수${s.sell_usd ? ` · 매도 ${esc(usd(s.sell_usd))}` : ''} · 마지막 ${esc(sdate(s.last))}${s.ind ? ` · ${esc(s.ind)}` : ''} · 점수 ${s.score}</span></li>`).join('')}</ul>
      <p class="note">SEC 내부자 공시(Form 4)를 서버가 매일 두 번 모아 계산 — 매수를 매도보다 4배 무겁게, 여러 명이 함께 사면 가점. 참고용이며 TOP10 순서에는 아직 쓰지 않습니다.</p>`;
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
  /* 12/12 14:50 석스님 "차트는 그대로(내용) — 한 쪽으로": 카드 → 한 줄 요약(순위·티커·내부자·6개월 선·등락·고점 대비).
     줄을 누르면 지금 카드의 상세(이름·판정·매수 구간·손절 또는 판정·1달, 내부자·낙폭 풀이, 큰 그래프, 종목 화면 열기)가 그 줄 위에 뜬다 — 쪽 높이는 그대로. */
  const ddTip = t => { const x = ddOf(t); return x ? `52주 고점 대비${x.mdd3 != null ? ` · 3년 최대 낙폭 ${pct(x.mdd3, 0)}` : ''}${x.avgdd3 != null && x.n_ep >= 2 ? ` · 보통 ${pct(x.avgdd3, 0)}` : ''}` : ''; };
  const tiny = (t, i, kind, title, d1, close) => { const q = liveQ(t), lv = q && close != null && Math.abs(q[0] - close) > 1e-6, ch = lv ? q[1] : d1, s = insOf(t), dt = ddTip(t);
    const info = String(title).split(' · ').filter(Boolean);
    return `<details class="ch-card ch-r ${kind}" data-h="${esc(t)}">
      <summary class="hd"><span class="rk">${i + 1}</span><b class="tk">${esc(t)}</b><span class="insw">${insBadge(t)}</span><span class="gx" data-kind="${kind}"></span>${ch == null ? '<small class="num"></small>' : `<small class="num ${cls(ch)}">${pct(ch, 1)}</small>`}${ddCell(t) || '<i class="ddv"></i>'}</summary>
      <div class="ch-det"><p class="ch-dn"><b>${esc(info[0] || t)}</b>${info.slice(1).map(x => `<span>${esc(x)}</span>`).join('')}</p>
        ${s || dt ? `<p class="ch-dx">${s ? `<span class="up">${esc(insTip(s))}</span>` : ''}${dt ? `<span>${esc(dt)}</span>` : ''}</p>` : ''}
        <div class="gx2"></div><p class="ch-dx">6개월 주봉 + 오늘 · 점선 = ${kind === 'buy' ? '손절가' : '40주 이동평균(≈200일선)'}</p><a class="ch-open" href="#chart/${encodeURIComponent(t)}">${esc(t)} 종목 화면 열기 ›</a></div></details>`; };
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
  function buyCards() {
    const L = buyList(); if (!L.length) return '<p class="empty">오늘의 매수 TOP10이 아직 없습니다.</p>';
    return `<div class="ch-cards ch-rows">${L.map((z, i) => { const b = (z.buy || []).filter(v => v != null);
      return tiny(z.t, i, 'buy', `${z.n || z.t} · ${z.tier === 'cand' ? `후보(판정 ${z.v || '-'})` : `판정 ${z.v || '-'}`}${b.length ? ` · 매수 ${b.map(money).join('~')}` : ''}${z.stop != null ? ` · 손절 ${money(z.stop)}` : ''}`, d1Of(z.t), z.close); }).join('')}</div>`;
  }
  function sellCards() {
    const L0 = ((C.idx || {}).list || []).filter(x => !x.auto && SELL.includes(x.v) && x.pr != null);   /* 자동 차트 종목(ETF 등, 12/11)은 매도 목록 밖 */
    if (!L0.length) return '<p class="empty">오늘 매도 판정 종목이 없습니다.</p>';
    const L = L0.sort((a, b) => (SELL.indexOf(a.v) - SELL.indexOf(b.v)) || ((a.pct ?? 50) - (b.pct ?? 50))).slice(0, 10);
    return `<div class="ch-cards ch-rows">${L.map((x, i) => tiny(x.t, i, 'sell', `${x.n || x.t} · 판정 ${x.v}${x.r1 != null ? ` · 1달 ${pct(x.r1, 1)}` : ''}`, x.c, x.pr)).join('')}</div>`;
  }
  function drawCards(el) {
    const T = C.t10, by = T ? Object.fromEntries((T.pool || []).map(z => [z.t, z])) : {}, ix = Object.fromEntries((((C.idx || {}).list) || []).map(x => [x.t, x]));
    el.querySelectorAll('.ch-card[data-h]').forEach(async a => { const t = a.dataset.h, g = a.querySelector('.gx'); if (!g || g.dataset.done) return; g.dataset.done = 1;
      const h = await getH(t), buy = g.dataset.kind === 'buy', z = buy ? by[t] : null, q = liveQ(t), close = buy ? (z || {}).close : (ix[t] || {}).pr,
        lv = q && close != null && Math.abs(q[0] - close) > 1e-6, now = lv ? q[0] : close, d1 = lv ? q[1] : (ix[t] || {}).c,  // 카드 숫자(tiny)와 같은 값
        asof = String((buy ? (T || {}).asof || (C.idx || {}).asof : (C.idx || {}).asof || (T || {}).asof) || '').slice(0, 10);
      g.innerHTML = cardSvg(h, now, z, d1, asof) || '<span class="nog">그래프 자료 없음</span>';
      const g2 = a.querySelector('.gx2'); if (g2) g2.innerHTML = g.innerHTML; });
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
  function stock(el, t) {
    t = String(t).toUpperCase().replace(/[^A-Z0-9.\-^=]/g, '');
    el.innerHTML = `<p class="dateline ch-back"><a href="#chart">‹ Chart</a> · <b>${esc(t)}</b> 종목 화면 <a class="ch-new" href="../chart/view.html#${encodeURIComponent(t)}" target="_blank" rel="noopener">새 창으로</a></p>
      <div class="ch-ddw"></div>
      <iframe class="ch-frame" title="${esc(t)} 종목 화면" src="../chart/view.html#${encodeURIComponent(t)}" loading="eager"></iframe>`;
    loadDD().then(() => { const b = el.querySelector('.ch-ddw'); if (b && b.isConnected) { b.innerHTML = ddPanel(t); gloss(b); } });
    const f = el.querySelector('iframe');
    f.addEventListener('load', () => {  // 같은 출처라 Picker 머리를 숨긴다(S1 2-4)
      try { const d = f.contentDocument, s = d.createElement('style'); s.textContent = 'header.top{display:none!important}'; d.head.appendChild(s); } catch (e) {}
    });
  }
  async function show(el, t) {
    if (t) { stock(el, t); return; }
    if (!C.t10 && !C.idx) el.innerHTML = '<div class="empty">차트 자료를 불러오는 중입니다.</div>';
    await load();
    if (!C.t10 && !C.idx) { el.innerHTML = '<div class="empty">차트 자료를 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'; return; }
    const asof = (C.t10 || {}).asof || (C.idx || {}).asof;
    const lv = C.live && C.live.at ? ` · 장중 ${new Date(C.live.at).toLocaleTimeString('ko-KR', {hour: '2-digit', minute: '2-digit'})}` : '';
    const side = moves() + insList();
    el.innerHTML = `<div class="ch-bar">${form()}<p class="ch-date">${esc(sdate(asof))} 종가 판정${esc(lv)}</p></div>
      <div class="bf-chips ch-side" role="tablist"><button data-side="buy" aria-pressed="true">매수 TOP10</button><button data-side="sell" aria-pressed="false">매도 TOP10</button></div>
      <div class="ch-one${side ? '' : ' noside'}">
        <div class="ch-two" data-side="buy">
          <section class="buy"><h2 class="sec">매수 TOP10</h2>${buyCards()}</section>
          <section class="sell"><h2 class="sec">매도 TOP10</h2>${sellCards()}</section>
        </div>
        ${side ? `<aside class="ch-aside">${side}</aside>` : ''}
      </div>
      <p class="note bf-foot">규칙(추세·상대 강도·변동성)으로 낸 기술적 신호, 권유 아님. 줄을 누르면 상세, 상세에서 종목 화면.</p>`;
    // 상세는 한 번에 하나만 — 다른 줄을 열거나 바깥을 누르면 닫힘
    el.querySelectorAll('details.ch-r').forEach(d => d.addEventListener('toggle', () => { if (d.open) el.querySelectorAll('details.ch-r[open]').forEach(x => { if (x !== d) x.open = false; }); }));
    if (!C.outside) { C.outside = 1; document.addEventListener('click', ev => { if (!ev.target.closest('details.ch-r')) document.querySelectorAll('#v-chart details.ch-r[open]').forEach(x => x.open = false); }); }
    el.querySelector('.ch-find').onsubmit = ev => { ev.preventDefault(); const q = ev.target.q.value.trim(); if (q) location.hash = 'chart/' + encodeURIComponent(q.toUpperCase()); };
    gloss(el);
    drawCards(el);
    el.querySelectorAll('.ch-side [data-side]').forEach(b => b.onclick = () => { el.querySelectorAll('.ch-side [data-side]').forEach(x => x.setAttribute('aria-pressed', x === b)); el.querySelector('.ch-two').dataset.side = b.dataset.side; });
    if (!C.timer) C.timer = setInterval(async () => {  // 장중 15분 — Chart가 보이고 미국 장중일 때만
      if (document.hidden || !$('#v-chart').classList.contains('on') || location.hash.startsWith('#chart/') || !usOpen()) return;
      C.live = await get(DIR + 'live.json').catch(() => C.live);
      show($('#v-chart'));
    }, 15 * 60e3);
  }
  window.BRIEF_CHART = {show};
})();
