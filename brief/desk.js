/* 석스 브리프 코드 칸(boards) — 숫자 띠·일정·바늘·주도주·조건판 거리·Desk 탭 (2026-12-08 구성 개편, 석스님 지시)
   모두 자료 풀 파일을 화면이 직접 읽어 그린다(토큰 0). AI 글은 판(editions/<판>.json)의 front.cal_look·brief.ifthen·desk.reads만.
   읽는 곳: /seoks/data/series.json·latest.json·wind.json(풍향계) · core/series/us_cmdty.json·event_odds.json·us_macro_board.json
           · core/data/odds.json·earnings_cal.json · chart/data/sectors.json·market_turn.json */
(() => {
const B = {};
const SER = {
  spx:   {src: 's', col: 'spx',    label: 'S&P 500',      dp: 1, kind: 'pct'},
  ndx:   {src: 's', col: 'ndx',    label: '나스닥 100',    dp: 1, kind: 'pct'},
  vix:   {src: 's', col: 'vix',    label: 'VIX',          dp: 2, kind: 'pt'},
  us10y: {src: 's', col: 'us10y',  label: '미 10년물',     dp: 2, kind: 'bp', unit: '%', asof: 'us10y'},
  hy:    {src: 's', col: 'lq_hy',  label: '하이일드 스프레드', dp: 2, kind: 'bp', unit: '%', asof: 'hy'},
  dxy:   {src: 's', col: 'dxy',    label: '달러 지수',     dp: 2, kind: 'pct'},
  wti:   {src: 'c', col: 'wti',    label: 'WTI',          dp: 2, kind: 'pct', pre: '$'},
  gold:  {src: 'c', col: 'gold',   label: '금',           dp: 0, kind: 'pct', pre: '$'},
  kospi: {src: 's', col: 'kospi',  label: '코스피',        dp: 1, kind: 'pct'},
  dji:   {src: 's', col: 'dji',    label: '다우',          dp: 0, kind: 'pct'},
  ixic:  {src: 's', col: 'ixic',   label: '나스닥 종합',    dp: 1, kind: 'pct'},
  brent: {src: 'c', col: 'brent',  label: '브렌트',        dp: 2, kind: 'pct', pre: '$'},
  natgas:{src: 'c', col: 'natgas', label: '천연가스',      dp: 2, kind: 'pct', pre: '$'},
  silver:{src: 'c', col: 'silver', label: '은',           dp: 2, kind: 'pct', pre: '$'},
  copper:{src: 'c', col: 'copper', label: '구리',         dp: 2, kind: 'pct', pre: '$'},
  sox:   {src: 'x', col: 'sox',    label: '필라델피아 반도체', dp: 1, kind: 'pct'},   // Stock 수집 IDX_SOX(없으면 SOXX ETF로 대신 — 12/8 석스님)
  // 12/11 석스님 검수 '한국 독자 관점' — Stock 가격 파일(stock/data/px)에서 코드로(한국 날짜 종가)
  usdkrw:{src: 'p', col: 'FX_USDKRW', label: '원/달러',    dp: 1, kind: 'pct', unit: '원'},
  sec:   {src: 'p', col: '005930', label: '삼성전자',      dp: 0, kind: 'pct', unit: '원'},
  skh:   {src: 'p', col: '000660', label: 'SK하이닉스',    dp: 0, kind: 'pct', unit: '원'},
  // 12/15 석스님 "브렌트 빼고 메모리 스팟 가격 넣어줘" — DRAMeXchange DDR5 16Gb(2Gx8) 4800/5600 현물 평균(서버 feed-industry가 core/series/mem_spot.json으로 냄)
  // 12/20 석스님 "이 메모리 ssd 가격 카드를 넣어줘 … 메모리들끼리 붙여놔" — 중국 도매 채널 참고가(电脑报价网, 위안·세전) core/series/mem_cn.json(서버 feed-industry → feed_mem_cn)
  cnd5:  {src: 'n', col: 'ddr5_16g_px', label: '中 도매 DDR5 16GB', dp: 0, kind: 'pct', pre: '¥', src_note: '중국 도매 채널 참고가(电脑报价网, 위안·세전·소매가 아님) · DDR5 16GB 한 장 같은 품목 바구니 같은 비중 · 값은 오늘 바구니 중앙값'},
  cnd4:  {src: 'n', col: 'ddr4_16g_px', label: '中 도매 DDR4 16GB', dp: 0, kind: 'pct', pre: '¥', src_note: '중국 도매 채널 참고가(电脑报价网, 위안·세전·소매가 아님) · DDR4 16GB 한 장 같은 품목 바구니 같은 비중 · 값은 오늘 바구니 중앙값'},
  cnssd: {src: 'n', col: 'ssd_1t_px', label: '中 도매 SSD 1TB', dp: 0, kind: 'pct', pre: '¥', src_note: '중국 도매 채널 참고가(电脑报价网, 위안·세전·소매가 아님) · NVMe SSD 1TB 같은 품목 바구니 같은 비중 · 값은 오늘 바구니 중앙값'},
  cxmt:  {src: 'n', col: 'cxmt_16g', label: 'CXMT 할인폭(16GB)', dp: 2, kind: 'pt', unit: '%', src_note: '金百达 刃 DDR5 6000 16GB 같은 제품의 长鑫(CXMT) 칩판이 SK하이닉스 칩판보다 싼 정도 · 중국 도매 채널 참고가(电脑报价网)'},
  // 12/20 석스님(카드 B '한 줄 더 늘리기') — 메모리 선행 지표 줄. 서버 feed-industry mem_lead → core/series/mem_lead.json. freq = 점 하나의 간격(석 달 변화 계산용)
  ksemi: {src: 'l', col: 'kr_semi', label: '韓 반도체 수출 전년비', dp: 1, kind: 'pt', unit: '%', freq: 'M', src_note: '관세청 수출 주요품목 10일 단위 잠정치 — 그달 가장 늦게 나온 구간(1~10일·1~20일·한 달)을 작년 같은 구간과 비교 · 매월 11·21·다음 달 1일 발표, 메모리 실적보다 먼저 나오는 실물 숫자'},
  kmem:  {src: 'l', col: 'kr_mem', label: '韓 메모리 수출(월)', dp: 1, kind: 'pct', unit: '억$', freq: 'M', src_note: '관세청 품목별 수출 HS 854232(메모리) · 달마다(다음 달 중순 발표) · 단위 억 달러'},
  nanya: {src: 'l', col: 'nanya', label: '난야 월매출 전년비', dp: 1, kind: 'pt', unit: '%', freq: 'M', src_note: '대만 난야(2408) 월매출의 작년 같은 달 대비 · TWSE 공시(다음 달 10일 안) · 범용 DRAM 업황을 가장 먼저 보여 주는 회사'},
  cfmd:  {src: 'l', col: 'cfm_dram', label: 'CFM DRAM 지수', dp: 0, kind: 'pct', freq: 'W', src_note: 'CFM 闪存市场 DRAM 가격 지수 · 주간(화 11:00 베이징) · 중국 채널·현물 흐름'},
  cfmn:  {src: 'l', col: 'cfm_nand', label: 'CFM NAND 지수', dp: 0, kind: 'pct', freq: 'W', src_note: 'CFM 闪存市场 NAND 가격 지수 · 주간(화 11:00 베이징) · SSD 원가 흐름'},
  mem:   {src: 'm', col: 'ddr5', label: '메모리 현물(DDR5)', dp: 2, kind: 'pct', pre: '$', src_note: 'DRAMeXchange DDR5 16Gb(2Gx8) 4800/5600 현물 평균 · 대만 장 기준일 · 12/1까지는 TrendForce 계열을 리포트 그림에서 읽은 값(±0.2달러)'},
};
// 판에 잠긴 값(numfill — 시세 풀 공식값)이 있으면 마지막 값은 그것을 쓴다(풍향계 계열과 소수 둘째 자리가 어긋나는 일이 있어서 — 12/8 VIX 23.33 vs 23.24)
const LOCKTOK = {vix: 'vix|last', us10y: 'us10y|last', spx: 'spx|last', ndx: 'ndx|last', dxy: 'dxy|last'};
B.N = {};
function lockOf(k) { const t = LOCKTOK[k]; if (t) for (const n of Object.values(B.N)) if (n && String(n.tok || '').startsWith(t) && typeof n.v === 'number') return n; return null; }
function lastOf(k, a) { const n = lockOf(k); if (n) return n.v; return a.length ? a[a.length - 1][1] : null; }
// 12/10 그림 전수 점검(figure_check): 칸은 잠긴 값(20.6)을 적고 그림·하루 변화는 풍향계 계열 끝(20.74)으로 그려 어긋났다 →
// 칸·띠·Desk 카드도 큰 차트 창(B.chart)처럼 마지막 점을 잠긴 값으로 바꾼 계열로 그린다(그림 끝 = 적힌 숫자, 하루 변화도 같은 끝).
// 12/10 두 번째 시각(GPT·제미나이 같은 지적): 잠긴 값의 기준일(n.asof)과 계열 끝 날짜를 맞춘 뒤에만 바꾼다 — 지난 판을 열면 계열을 판 기준일까지 자르고,
// 계열 끝이 같은 날이면 끝 점을 바꾸고, 계열이 하루 늦으면 잠긴 점을 붙인다(다른 거래일 종가를 덮어쓰지 않음).
// 12/11 석스님 검수(10년물 하루 변화 본문 −1bp · 숫자 칸 −8bp): 풍향계 us10y 계열이 하루씩 밀려 쌓여(12/7~12/9 5.01 그대로) 하루 변화가 틀렸다 →
// 잠긴 값에 공동 풀 계열(mv.line, mv.from부터 거래일마다)이 있고 날짜 수가 꼭 맞으면 그 구간은 풀 값으로 덮는다(본문 숫자와 같은 원천).
// 두 번째 시각(GPT 12/11): 풀 계열엔 점마다 날짜가 없어 위치로 맞춘다 — 첫 점이 mv.from과 같은 날, 끝이 판 기준일, 점 수가 같을 때만. 숫자 형(유한)만 씀(빈 문자열→0 막기).
const fin = v => typeof v === 'number' && Number.isFinite(v);
function poolTail(a, n, d) { const mv = n.mv; if (!mv || !Array.isArray(mv.line) || !mv.from || !a.length || String(a[a.length - 1][0]).slice(0, 10) !== d) return a;
  const i0 = a.findIndex(p => String(p[0]).slice(0, 10) >= mv.from); if (i0 < 0 || String(a[i0][0]).slice(0, 10) !== mv.from || a.length - i0 !== mv.line.length) return a;
  return a.map((p, i) => i >= i0 && fin(mv.line[i - i0]) ? [p[0], mv.line[i - i0]] : p); }
// 잠긴 값이 하루 변화(d1) 토큰뿐인 계열(금·원유 등)도 같은 풀 계열(mv.line)이 있으면 그것으로 덮는다 — 끝 값은 바꾸지 않음(수준 값이 아니라서)
function poolOf(k) { for (const n of Object.values(B.N || {})) if (n && n.mv && Array.isArray(n.mv.line) && String(n.tok || '').split('|')[0] === k) return n; return null; }
function serL(k) { let a = ser(k).slice(); const n = lockOf(k); let q = n && n.mv ? n : poolOf(k); if (n && q && q !== n && String(q.asof || '') !== String(n.asof || '')) q = null; if (!n && !q) return a; const d = String((n || q).asof || '').slice(0, 10);
  if (!d) return a; a = a.filter(p => String(p[0]).slice(0, 10) <= d); if (!a.length) return a;
  // 12/11 두 번째 시각(제미나이 high, 수신기 판정 4): 계열이 하루 늦으면 잠긴 점을 먼저 붙인 뒤 풀 보정 — 예전엔 poolTail이 끝 날짜 ≠ d라 건너뜀
  const put = () => { const e = a[a.length - 1]; if (String(e[0]).slice(0, 10) === d) { if (Math.abs(n.v - e[1]) > 1e-9) a[a.length - 1] = [e[0], n.v]; } else a.push([d, n.v]); };
  if (n) put(); if (q) a = poolTail(a, q, d); if (n) put(); return a; }
const TAPE = ['spx', 'ndx', 'vix', 'us10y', 'hy', 'dxy', 'wti', 'gold', 'kospi'];
const NAME = {AVGO: '브로드컴', COST: '코스트코', ORCL: '오라클', MU: '마이크론', ADBE: '어도비', NKE: '나이키', ACN: '액센츄어', LEN: '레나', JBL: '자빌', CCL: '카니발', KMX: '카맥스', CASY: '케이시스', UNFI: '유나이티드 내추럴 푸즈', FDX: '페덱스', GIS: '제너럴 밀스', PAYX: '페이첵스', NVDA: '엔비디아', MSFT: '마이크로소프트', AAPL: '애플', GOOGL: '알파벳', AMZN: '아마존', META: '메타', TSLA: '테슬라', AMD: 'AMD', DELL: '델', PANW: '팔로알토', CRWD: '크라우드스트라이크', LLY: '일라이 릴리', AMGN: '암젠', TMO: '써모피셔', DIS: '디즈니', GILD: '길리어드', V: '비자'};
const AXIS = {semi: ['NVDA', 'AMD', 'MU', 'AVGO', 'TSM', 'ASML', 'AMAT', 'LRCX', 'KLAC', 'MRVL', 'ARM', 'INTC', 'QCOM', 'SMCI'], cyber: ['PANW', 'CRWD', 'ZS', 'FTNT', 'NET', 'S', 'OKTA', 'CYBR'], ai: ['MSFT', 'GOOGL', 'META', 'AMZN', 'ORCL', 'DELL', 'CRWV', 'PLTR', 'NOW', 'ADBE']};
const axOf = t => Object.keys(AXIS).find(k => AXIS[k].includes(t));
const AXK = {ai: 'AI', semi: '반도체', cyber: '보안'};
const kst = d => new Date(d.getTime() + 9 * 3600e3);
const ymd = d => d.toISOString().slice(0, 10);
const wdS = s => { const d = new Date(s + 'T12:00:00'); return `${sdate(s)}(${'일월화수목금토'[d.getDay()]})`; };

let P;
B.load = () => P = P || Promise.all([
  get('/seoks/data/series.json').catch(() => null), get('/seoks/data/latest.json').catch(() => null),
  get('../core/series/us_cmdty.json').catch(() => null), get('../core/data/odds.json').catch(() => null),
  get('../core/series/event_odds.json').catch(() => null), get('../core/series/us_macro_board.json').catch(() => null),
  get('../chart/data/sectors.json').catch(() => null), get('../chart/data/market_turn.json').catch(() => null),
  get('../core/data/earnings_cal.json').catch(() => null), get('/seoks/data/wind.json').catch(() => null),
  get('../stock/data/px/IDX_SOX.json').catch(() => get('../stock/data/px/SOXX.json').catch(() => null)),
  get('../chart/data/turn_stats.json').catch(() => null), get('../chart/data/index.json').catch(() => null),
  get('../core/data/earnings_season.json').catch(() => null),   // 12/12 석스님 "이번 분기 실적 누적" — 서버 fh-earnings가 넉 달 쌓음
  // 12/15 석스님 — 메모리 현물가(Desk 칸). mem_spot.json이 비었으면 feed-industry 상태 줄(core/data/feeds/status.json)의 같은 값
  get('../core/series/mem_spot.json').catch(() => null).then(m => m && m.hist && (m.hist.ddr5 || []).length ? m : get('../core/data/feeds/status.json').then(t => ((t || {})['feed-industry'] || {}).mem_spot || m).catch(() => m)),
  get('../core/series/mem_cn.json').catch(() => null),   // 12/20 중국 메모리 도매(채널) 시세
  get('../core/series/mem_lead.json').catch(() => null),   // 12/20 메모리 선행 지표 줄
]).then(([s, lat, c, o, ev, mb, sec, mt, ec, w, sx, ts, cix, es, ms, mc, ml]) => (B.d = {s, lat, c, o, ev, mb, sec, mt, ec, w, sx: pxSeries(sx), ts, cix, es, ms, mc, ml, p: {}}));
// 한국 칸(Desk 시장 탭)만 쓰는 가격 파일 — 12/12 2차 수정(석스님): 삼성전자·SK하이닉스 칸을 지표판에서 빼서 원/달러만 — Desk를 열 때만 받고, 받은 것만 남긴다(실패하면 다음에 다시 — 두 번째 시각 12/11)
B.loadKR = () => Promise.all(['FX_USDKRW'].map(async k => { const P0 = (B.d || {}).p; if (!P0 || P0[k]) return;
  const f = await get(`../stock/data/px/${k}.json`).catch(() => null), a = pxSeries(f); if (a && a.length) P0[k] = a; }));
// Stock 가격 파일(k·d0·dd 날짜 간격·c 종가) → [[날짜, 값]…], 최근 3년만
function pxSeries(f, keep = 800) {
  if (!f || !f.c || !f.dd) return null;
  let d = new Date(String(f.d0).replace(/(\d{4})(\d{2})(\d{2})/, '$1-$2-$3') + 'T12:00:00Z'); const out = [[ymd(d), f.c[0]]];
  for (let i = 0; i < f.dd.length; i++) { d = new Date(d.getTime() + f.dd[i] * 864e5); out.push([ymd(d), f.c[i + 1]]); }
  const a = out.slice(-keep).filter(p => p[1] != null); a.etf = f.k !== 'IDX_SOX'; return a;
}

// 계열 → [[날짜, 값]…] (빈 값 뺌)
// 12/10 전략실 판정(지난 판 그림): 지난 판(#front/2026-12-08 등)을 열면 app.js가 B.cut = 그 판 미국 종가 기준일 — 모든 계열을 그날까지 자른다
B.cut = '';
function ser(k) { const a = ser0(k); return B.cut ? a.filter(p => String(p[0]).slice(0, 10) <= B.cut) : a; }
function ser0(k) {
  const d = B.d || {}, def = SER[k]; if (!def) return [];
  if (def.src === 's' && d.s) { const col = d.s.cols[def.col] || []; return d.s.dates.map((x, i) => [x, col[i]]).filter(p => p[1] != null && !isNaN(p[1])); }
  if (def.src === 'c' && d.c && d.c.hist) return (d.c.hist[def.col] || []).filter(p => p[1] != null);
  if (def.src === 'x' && d.sx) return d.sx;
  if (def.src === 'p' && d.p && d.p[def.col]) return d.p[def.col];
  if (def.src === 'm' && d.ms && d.ms.hist) return (d.ms.hist[def.col] || []).filter(p => fin(p[1]));
  if (def.src === 'n' && d.mc && d.mc.hist) return (d.mc.hist[def.col] || []).filter(p => fin(p[1]));
  if (def.src === 'l' && d.ml && d.ml.hist) return (d.ml.hist[def.col] || []).filter(p => fin(p[1]));
  return [];
}
B.ser = ser;
const nf = (v, def) => v == null || isNaN(v) ? '–' : (def.pre || '') + fmt(v, def.dp) + (def.unit || '');
function chgOf(a, def, back = 1) {
  if (a.length <= back) return null;
  const x = a[a.length - 1][1], y = a[a.length - 1 - back][1];
  return def.kind === 'bp' ? (x - y) * 100 : def.kind === 'pt' ? x - y : (x / y - 1) * 100;
}
const chgTxt = (c, def) => c == null ? '' : def.kind === 'bp' ? `${c > 0 ? '+' : c < 0 ? '−' : ''}${fmt(Math.abs(c), 0)}bp` : def.kind === 'pt' ? `${c > 0 ? '+' : c < 0 ? '−' : ''}${fmt(Math.abs(c), 2)}` : pct(c, 1);
function asofOf(k, a) { const def = SER[k], lat = (B.d || {}).lat; return (def.asof && lat && lat.asof && lat.asof[def.asof]) || (a.length ? a[a.length - 1][0] : ''); }

/* ---------- 숫자 띠 ---------- */
B.tape = (N) => { if (N) B.N = N;
  const items = TAPE.map(k => { const a = serL(k), def = SER[k]; if (!a.length) return ''; const c = chgOf(a, def);
    return `<span role="listitem" data-ch="${k}" title="${esc(def.label)} · 기준일 ${esc(asofOf(k, a))} · 자료 풀"><i>${esc(def.label)}</i>${nf(lastOf(k, a), def)} <em class="${cls(c)}">${chgTxt(c, def)}</em></span>`; }).filter(Boolean);
  return items.length ? `<div class="bf-tape num" role="list">${items.join('')}</div>` : '';
};

/* ---------- 숫자 10칸 — 작은 그래프(12/8 12:25 석스님 "프론트에 수치들 작은 그래프로 채워줘, 10칸 정도") ---------- */
const TILES = ['spx', 'ndx', 'sox', 'vix', 'us10y', 'hy', 'dxy', 'wti', 'gold', 'kospi'];   // 12/8 석스님: 반도체 지수 넣음(구리는 Desk 원자재에 그대로)
function tileSpark(a, up) {
  const p = a.slice(-64); if (p.length < 3) return ''; const fg = `data-fig="tile" data-asof="${p[p.length - 1][0]}" data-v="${p[p.length - 1][1]}" data-v0="${p[0][1]}"`;
  const v = p.map(x => x[1]), lo = Math.min(...v), hi = Math.max(...v), W = 120, H = 34;
  const xy = v.map((y, i) => [i / (v.length - 1) * W, H - 3 - (hi === lo ? .5 : (y - lo) / (hi - lo)) * (H - 6)]);
  const pts = xy.map(q => q[0].toFixed(1) + ',' + q[1].toFixed(1)).join(' ');
  return `<svg ${fg} viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" class="tsp ${up}" aria-hidden="true"><polygon points="0,${H} ${pts} ${W},${H}" class="ar"/><polyline points="${pts}" class="ln"/><circle cx="${xy[xy.length - 1][0].toFixed(1)}" cy="${xy[xy.length - 1][1].toFixed(1)}" r="2.4" class="dt"/></svg>`;
}
B.tiles = (N) => { if (N) B.N = N;
  const items = TILES.map(k => { const a = serL(k), def = SER[k]; if (!a.length) return '';
    const c = chgOf(a, def), c3 = a.length > 63 ? chgOf(a, def, 63) : null;
    // 위험 지표(VIX·금리·하이일드·달러)는 오르면 나쁜 쪽 — 그래프 색은 '시장에 좋은 쪽'이 아니라 방향(오름·내림)만 보인다
    return `<div class="bf-tile" role="listitem" data-ch="${k}" title="${esc(def.label)} · 기준일 ${esc(asofOf(k, a))} · 누르면 큰 차트">
      <p class="n">${esc(k === 'sox' && a.etf ? '반도체(SOXX)' : def.label)}</p><p class="v num">${nf(lastOf(k, a), def)}</p><p class="c num ${cls(c)}">${chgTxt(c, def) || '–'}</p>
      ${tileSpark(a, c3 == null ? '' : c3 >= 0 ? 'u' : 'd')}<p class="p num">3개월 ${c3 == null ? '–' : chgTxt(c3, def)}</p></div>`; }).filter(Boolean);
  return items.length ? `<div class="bf-tiles" role="list" aria-label="오늘의 숫자 10">${items.join('')}</div>` : '';
};

/* ---------- 이번 주 볼 것(코드) + 볼 것 한 줄(판의 front.cal_look) ---------- */
B.cal = (look, opt) => { look = look || {}; opt = opt || {};
  // 12/9 석스님 1번: 요일 달력 — 월~일 칸(오늘 표시), 칸 안에 시각(한국)·무엇·왜 한 줄. 토·일 판은 다음 주를 보인다.
  const d = B.d || {}, now = kst(new Date()), today = ymd(now), wd = (now.getUTCDay() + 6) % 7;   // 월=0
  const mon = new Date(now.getTime() - wd * 864e5 + (wd >= 5 ? 7 * 864e5 : 0)), days = [...Array(7)].map((_, k) => ymd(new Date(mon.getTime() + k * 864e5)));
  const first = days[0], last = days[6], out = [];
  const lookOf = id => { const v = look[id]; return v == null ? '' : typeof v === 'string' ? v : v.text || v.why || v.line || ''; };
  Object.entries((d.ev && d.ev.events) || {}).forEach(([id, e]) => {
    if (!e.close) return; const t = kst(new Date(new Date(e.close).getTime() + 60e3)), day = ymd(t);
    if (day < first || day > last) return;
    out.push({k: day + t.toISOString().slice(11, 16), day, time: t.toISOString().slice(11, 16), what: e.title.replace(/\(.*?\)/, '').trim(), ids: [id]});
  });
  const ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {};
  (ec ? ec.rows : []).forEach(r => {
    const sym = r[ix.symbol], big = r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9; if (!big) return;
    const us = r[ix.date], h = r[ix.hour]; if (!us) return; let day = us, time = '';
    // 발표 시각 자료는 '장 마감 뒤(amc)·장 열기 전(bmo)'뿐 — 정확한 시각을 지어내지 않는다(두 번째 시각 12/9)
    if (h === 'amc') { day = ymd(new Date(new Date(us + 'T12:00:00Z').getTime() + 864e5)); time = '아침 · 미국 장 마감 뒤'; } else if (h === 'bmo') time = '밤 · 미국 장 열기 전';
    if (day < first || day > last) return;
    out.push({k: day + (h === 'amc' ? '06:00' : h === 'bmo' ? '22:00' : '12:00'), day, time, what: `${NAME[sym] || sym} 실적`, ids: [sym], tk: sym});
  });
  // 판이 when(YYYY-MM-DD[ HH:MM])을 준 볼 것은 자료에 없더라도 그 칸에 넣는다
  Object.entries(look).forEach(([id, v]) => { if (!v || typeof v !== 'object' || !v.when || out.some(o => o.ids.includes(id))) return;
    const m = /^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?/.exec(String(v.when)); if (!m || m[1] < first || m[1] > last) return;
    out.push({k: m[1] + (m[2] || '12:00'), day: m[1], time: m[2] || '', what: v.what || NAME[id] || id, ids: [id]}); });
  // 같은 시각 같은 발표(CPI 전월비·전년비)는 한 줄로
  const merged = []; out.sort((a, b) => a.k < b.k ? -1 : 1).forEach(o => { const key = o.k + o.what.replace(/\s*(전월비|전년비)/, ''), m = merged.find(x => x.key === key);
    if (m) { m.ids.push(...o.ids); m.what = m.what.replace(/\s*(전월비|전년비)/, ''); } else merged.push(Object.assign(o, {key})); });
  if (!merged.length) return '';
  // 12/12 16:56 석스님: Front는 월~금만, 장 전·장 뒤는 기호, 티커를 한 줄에 나란히 — 세로를 확 줄임(누르면 '무엇을 보나')
  if (opt.compact) {
    const tmk = t => /장 마감 뒤/.test(t) ? '<i class="tk-t aft" title="미국 장 마감 뒤(한국 아침)">후</i>' : /장 열기 전/.test(t) ? '<i class="tk-t bef" title="미국 장 열기 전(한국 밤)">전</i>' : t ? `<i class="tk-t tm">${esc(t)}</i>` : '';
    const cellC = day => { const L = merged.filter(o => o.day === day), dd = new Date(day + 'T12:00:00Z');
      return `<li class="${day === today ? 'is-today' : day < today ? 'past' : ''}${L.length ? '' : ' none'}"><p class="dh"><b>${'월화수목금토일'[(dd.getUTCDay() + 6) % 7]}</b><span class="num">${dd.getUTCMonth() + 1}/${dd.getUTCDate()}</span>${day === today ? '<em>오늘</em>' : ''}</p>
        <div class="evs">${L.length ? L.map(o => { const why = o.ids.map(lookOf).filter(Boolean)[0] || ''; return `<span class="ev${o.tk ? ' tk' : ''}" title="${esc(o.what)}">${tmk(o.time)}<b>${esc(o.tk || o.what)}</b>${why ? `<span class="why" data-g><b>${esc(o.what)}</b> ${esc(why)}</span>` : ''}</span>`; }).join('') : '<span class="no">큰 일정 없음</span>'}</div></li>`; };
    return `<h2 class="sec">이번 주 볼 것 <small>${wd >= 5 ? '다음 주 · ' : ''}한국 시각 · <i class="tk-t bef">전</i> 미국 장 열기 전(한국 밤) · <i class="tk-t aft">후</i> 미국 장 마감 뒤(한국 아침) · 누르면 무엇을 보나</small></h2><ol class="bf-week cmp">${days.slice(0, 5).map(cellC).join('')}</ol>`;
  }
  const cell = day => { const L = merged.filter(o => o.day === day), dd = new Date(day + 'T12:00:00Z');
    return `<li class="${day === today ? 'is-today' : day < today ? 'past' : ''}${L.length ? '' : ' none'}"><p class="dh"><b>${'월화수목금토일'[(dd.getUTCDay() + 6) % 7]}</b><span class="num">${dd.getUTCMonth() + 1}/${dd.getUTCDate()}</span>${day === today ? '<em>오늘</em>' : ''}</p>
      <div class="evs">${L.length ? L.map(o => { const why = o.ids.map(lookOf).filter(Boolean)[0] || ''; return `<div class="ev"><p class="wt"><span class="tm num">${esc(o.time || '시각 미정')}</span><b>${esc(o.what)}</b></p>${why ? `<p class="why" data-g>${esc(why)}</p>` : ''}</div>`; }).join('') : '<p class="no">큰 일정 없음</p>'}</div></li>`; };
  return `<h2 class="sec">이번 주 볼 것 <small>${wd >= 5 ? '다음 주 · ' : ''}한국 시각 · 큰 지표와 큰 회사 실적</small></h2><ol class="bf-week" style="--cols:${days.map(x => merged.some(o => o.day === x) && x >= today ? 'minmax(0,1.7fr)' : merged.some(o => o.day === x) ? 'minmax(0,1fr)' : 'minmax(58px,.6fr)').join(' ')}">${days.map(cell).join('')}</ol>`;
};

/* ---------- 지난 거래일 큰 실적(서프라이즈) ---------- */
B.earnRecent = () => {
  const ec = (B.d || {}).ec; if (!ec) return [];
  const ix = Object.fromEntries(ec.cols.map((c, i) => [c, i]));
  return ec.rows.filter(r => r[ix.epsActual] != null && (r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9)).map(r => ({
    sym: r[ix.symbol], date: r[ix.date], hour: r[ix.hour], eps: r[ix.epsActual], epsE: r[ix.epsEstimate], rev: r[ix.revenueActual], revE: r[ix.revenueEstimate],
    e2: ix.eps_surp2 != null ? r[ix.eps_surp2] : null, s2: ix.rev_surp2 != null ? r[ix.rev_surp2] : null, ag: (ix.surp_agree != null && r[ix.surp_agree]) || [null, null]}));
};
const surp = (a, e) => a == null || !e ? null : (a / e - 1) * 100 * (e < 0 ? -1 : 1);
// 12/11 석스님 검수: 예상치는 Finnhub 무료 집계라 LSEG·FactSet 컨센서스와 달라 부호까지 뒤집힌다(AVGO 매출 Finnhub 대비 −0.4%, LSEG 대비 +1.6%).
// 두 번째 집계로 맞춰 보기 전까지 ±3% 안쪽은 '예상 수준'으로만 적고, 날짜는 미국 발표일 + 장 전·장 뒤로 적는다.
const SURP_MIN = 3, HOUR_KO = {amc: '장 뒤', bmo: '장 전', dmh: '장중'};
const surpTxt = v => v == null ? '–' : Math.abs(v) < SURP_MIN ? '예상 수준' : pct(v, 1);
const surpCls = v => v == null || Math.abs(v) < SURP_MIN ? '' : cls(v);
// 12/11 두 번째 집계(야후 0분기 컨센서스, core/data/surp2.py): 부호가 엇갈리면 숫자 대신 '집계 엇갈림', 같으면 절댓값이 작은 쪽(±3% 규칙 그대로).
const surpCell = (v, v2, ag) => { if (ag === false) return '<i>집계 엇갈림</i>'; const x = ag === true && v2 != null && v != null && Math.abs(v2) < Math.abs(v) ? v2 : v; return `<i class="${surpCls(x)}">${surpTxt(x)}</i>`; };
const usWhen = (d, h) => `미국 ${sdate(d)}${HOUR_KO[h] ? ' ' + HOUR_KO[h] : ''}`;
const SURP_NOTE = '예상치는 Finnhub 무료 집계(조정 EPS 기준). 야후 컨센서스 발표 전 값이 있는 칸만 맞춰 봐 부호가 다르면 \'집계 엇갈림\', 같으면 작은 쪽을 적었고, 없는 칸은 Finnhub 기준. ±3% 안쪽은 \'예상 수준\'. 날짜는 미국 발표일.';
B.earnTable = (rows) => rows.length ? `<table class="bf-tbl num"><tr><th>종목</th><th>발표</th><th>EPS 예상 대비</th><th>매출 예상 대비</th></tr>${rows.map(r => { const a = surp(r.eps, r.epsE), b = surp(r.rev, r.revE); return `<tr><td><b>${esc(NAME[r.sym] || r.sym)}</b></td><td>${esc(usWhen(r.date, r.hour))}</td><td>${surpCell(a, r.e2, r.ag[0])}</td><td>${surpCell(b, r.s2, r.ag[1])}</td></tr>`; }).join('')}</table><p class="note">${SURP_NOTE}</p>` : '';

/* ---------- 바늘 둘(권고 노출 %는 싣지 않음) + 주도주 ---------- */
const ZONE_COL = ['#f3a9a3', '#f6bd83', '#d5dde1', '#a7dcc6', '#72c99d'];
const ZONE_READ = {'강한 역풍': '돈이 빠지고 겁이 커지는 날씨 — 주식에 가장 불리', '역풍': '바람이 주식 반대쪽으로 분다 — 서두를 이유가 적다', '무풍': '좋지도 나쁘지도 않은 날씨', '순풍': '돈과 심리가 주식 쪽으로 불기 시작했다', '강한 순풍': '돈과 심리가 함께 받쳐 주는 날씨 — 주식에 가장 유리',
  '도망가': '돈이 빠지고 겁이 커지는 날씨', '조심해': '바람이 약한 날씨 — 서두를 이유가 적다', '기다려': '좋지도 나쁘지도 않은 날씨', '천천히 사': '바람이 불기 시작한 날씨', '빨리 사': '돈과 심리가 함께 받쳐 주는 날씨'};
B.needles = (opt = {}) => {   // opt.noDir: 방향 바늘은 위의 풍향계 화면이 대신(12/8 A안) — 위험 바늘과 '두 바늘을 합치면'만
  const d = B.d || {}, w = d.w, t = turnNow(); if (!w && !t) return '';
  const last = a => Array.isArray(a) ? a[a.length - 1] : a;
  let dir = '', sc = null, zi = -1, zn = '';
  if (w) { sc = last(w.w); const p3 = last(w.pct3y), Z = (w.zones || []).slice().sort((a, b) => a.from - b.from), wk = Array.isArray(w.w) && w.w.length > 5 ? w.w[w.w.length - 6] : null;
    zi = Z.reduce((k, z, i) => sc >= z.from ? i : k, 0); zn = (Z[zi] || {}).name || '';
    const segs = Z.map((z, i) => ({to: i < Z.length - 1 ? Z[i + 1].from / 100 : 1, color: ZONE_COL[Math.round(i * (ZONE_COL.length - 1) / Math.max(1, Z.length - 1))], label: z.name.replace(' ', ' ')}));
    const mv = wk == null ? '' : sc - wk > 0.05 ? `<span class="mv up">1주 전 ${fmt(wk, 1)} → 지금 ${fmt(sc, 1)} ▲</span>` : sc - wk < -0.05 ? `<span class="mv down">1주 전 ${fmt(wk, 1)} → 지금 ${fmt(sc, 1)} ▼</span>` : `<span class="mv">1주 전과 같음</span>`;
    dir = `<article class="bf-ndl"><p class="q">방향 바늘 <small>시장에 부는 바람</small></p><div class="dial">${dial(segs, Math.max(0, Math.min(1, sc / 100)), true)}</div>
      <p class="t"><b>${esc(zn)}</b> <span class="num">${fmt(sc, 1)}점</span></p><p class="r">${esc(ZONE_READ[zn] || '')}</p>${mv}
      <p class="h"><b>무엇을 재나</b> 돈의 흐름(유동성)과 투자자 심리를 합친 풍향계 점수(0~100). 오른쪽일수록 주식에 순풍, 왼쪽일수록 역풍. ${POS3Y(last(w.pct3y)) ? `지금은 ${POS3Y(last(w.pct3y))}(최근 3년 날들과 견준 순위).` : ''}</p></article>`; }
  let risk = '', rb = '';
  if (t) { rb = t.top_band || ''; const TI = t.top_items || {}, top3 = Object.entries(TI).filter(([, v]) => v > 0).sort((a, b) => b[1] - a[1]).slice(0, 3);
    risk = `<article class="bf-ndl"><p class="q">위험 바늘 <small>꺾일 신호가 얼마나 쌓였나</small></p><div class="dial">${dial(RISK_SEGS, Math.max(0, Math.min(1, (t.top_score || 0) / 100)), true)}</div>
      <p class="t"><b>${esc(rb)}</b> <span class="num">${fmt(t.top_score, 0)}점</span></p><p class="r">${esc(RISK_LINE[rb] || '')}</p>
      ${top3.length ? `<span class="mv">지금 켜진 신호 · ${top3.map(([k, v]) => `${esc(k)} ${fmt(v, 0)}`).join(' · ')}</span>` : '<span class="mv">켜진 꺾임 신호 없음</span>'}
      <p class="h"><b>무엇을 재나</b> 큰손이 파는 날(분산일)·대장주 약화·시장 폭·방어주 쏠림·과열 심리를 점수로 더한 '꼭지 점수'(0~100). 오른쪽일수록 고점에서 꺾일 위험이 크다. 바닥 신호는 ${fmt(t.bottom_score, 0)}점(${esc(t.bottom_band || '')}).</p></article>`; }
  let both = '';
  if (dir && risk) { const good = zi >= 2, hi = (t.top_score || 0) >= 40;
    const B2 = good && !hi ? ['편한 날씨', '바람도 괜찮고 꺾일 신호도 적다. 흐름이 이어지는지만 본다.']
      : good && hi ? ['오른 만큼 조심할 날씨', '바람은 괜찮지만 꺾일 신호가 쌓이고 있다. 아래 조건판의 반증 줄이 켜지는지 본다.']
      : !good && hi ? ['지키며 지켜볼 날씨', '바람은 약하고 꺾일 신호도 많다. 새 판단보다 아래 문턱을 넘는지 먼저 본다.']
      : ['바닥을 다지는지 볼 날씨', '바람은 약하지만 꺾일 신호는 적다. 돈의 흐름이 돌아서는지 본다.'];
    both = `<p class="bf-both"><b>두 바늘을 합치면 — ${B2[0]}</b>${B2[1]}</p>`; }
  if (opt.noDir) return `<h2 class="sec">위험 바늘 <small>고점에서 꺾일 신호가 얼마나 쌓였나</small></h2><div class="bf-ndls one">${risk}</div>${both.replace('두 바늘을 합치면', '풍향계와 위험 바늘을 합치면')}`;
  return `<div class="bf-ndls">${dir}${risk}</div>${both}`;
};
B.leaders = () => {
  const t = turnNow(); if (!t || !(t.leaders || []).length) return '';
  const L = t.leaders, held = L.filter(x => !x.below50), lost = L.filter(x => x.below50), n = L.length, k = held.length;
  const word = k / n >= .75 ? '대장주가 아직 버틴다' : k / n >= .5 ? '대장주 일부가 꺾였다' : '대장주가 무너지고 있다';
  // 12/10 석스님 "마이크론 11% 올랐는데 꺾임" — 판정은 하루 등락이 아니라 50일 평균과의 거리(엔진 d50 = 종가 ÷ 50일 평균 − 1, 그날 종가 포함).
  // 버그는 아니지만 읽는 사람이 헷갈리지 않게: 칩에 그날 등락을 붙이고, 평균 아래인데 그날 +3% 넘게 오른 종목은 '반등 중'으로 표시.
  const cix = (B.d || {}).cix || {}, sameDay = String(cix.asof || '').slice(0, 10) === String(((B.d || {}).mt || {}).asof || '').slice(0, 10);   // 두 자료 날짜가 같을 때만 그날 등락을 붙임
  const D1 = sameDay ? Object.fromEntries((cix.list || []).filter(r => r.c != null && r.c !== '' && Number.isFinite(+r.c)).map(r => [r.t, +r.c])) : {};
  const chip = x => { const a = axOf(x.t), d1 = D1[x.t], reb = x.below50 && d1 >= 3;
    return `<a href="#chart/${encodeURIComponent(x.t)}" title="${x.below50 ? '50일 평균 아래' : '50일 평균 위'}${d1 == null ? '' : ` · 그날 ${pct(d1, 1)}`}"><b>${esc(x.t)}</b>${NAME[x.t] ? `<small>${esc(NAME[x.t])}</small>` : ''}${a ? `<i class="ax-${a}">${AXK[a]}</i>` : ''}${d1 == null ? '' : ` <small class="num ${cls(d1)}">${pct(d1, 1)}</small>`}${reb ? ' <small class="up">반등 중</small>' : ''}</a>`; };
  const ex = lost.find(x => D1[x.t] >= 3);
  const how = `<details class="bf-how" style="margin-top:10px;font-size:13.5px;line-height:1.7;color:var(--ink2)"><summary style="cursor:pointer;font-weight:800">어떻게 재나</summary><p style="margin:6px 0 0">대장주가 하나둘 꺾이면 시장 고점이 가깝다는 신호라 낙폭 경고등의 '주도주 약화' 점수에도 들어간다. 대장주 수는 정해진 값이 아니라 기준(상대 강도 90 이상)을 넘은 수다(최대 15). 대장주 = 시가총액 상위 100곳 가운데 최근 1년 상대 강도(RS) 등급 90 이상인 종목을 강한 순으로 최대 15개(5개가 안 되면 시총 상위 10개). 판정 = 그날 종가가 최근 50거래일 평균 종가보다 위면 '버팀', 아래면 '꺾임'. 하루 등락이 아니라 50일 평균과의 거리라서, 하루 크게 올라도 그동안 빠진 폭이 커 아직 평균 아래면 '꺾임'에 남는다${ex ? `(예: ${esc(ex.t)} 그날 ${pct(D1[ex.t], 1)}이지만 아직 50일 평균 아래 — '반등 중' 표시)` : ''}. 자료는 매일 미국장 마감 뒤 차트 엔진이 다시 계산한다.</p></details>`;
  return `<h2 class="sec">시장 체력 <small>대장주(시총 상위 100 중 1년 상대 강도 90 이상, 지금 ${n}곳)가 50일 평균 위에서 버티나</small></h2>
    <section class="bf-lead2">
      <p class="big"><b class="num">${k}</b><span>/ ${n}</span> <em>${word}</em></p>
      <div class="bar" aria-hidden="true">${held.concat(lost).map(x => `<i class="${x.below50 ? 'dn' : 'up'}"></i>`).join('')}</div>
      <div class="cols"><div><p class="lab up">버팀 ${k}</p><div class="chips">${held.map(chip).join('') || '<span class="none">없음</span>'}</div></div>
        <div><p class="lab dn">꺾임 ${lost.length} <small>50일 평균 아래</small></p><div class="chips">${lost.map(chip).join('') || '<span class="none">없음</span>'}</div></div></div>
      <p class="bf-so">${(() => { const ax = arr => arr.filter(x => ['ai', 'semi', 'cyber'].includes(axOf(x.t))).length, lA = ax(lost), hA = ax(held);
        const shift = lost.length && lA / lost.length >= .5 && hA / Math.max(1, held.length) < .5;
        return k / n >= .75 ? '대장주가 버틴다 → 조정이 얕고 반등도 이들이 먼저 이끄는 편' : k / n >= .5 ? (shift ? '꺾인 쪽은 대부분 AI·반도체·보안, 버티는 쪽은 대부분 그 밖 업종 → 시장을 이끄는 자리가 옮겨 가는 중' : '버팀과 꺾임이 갈렸다 → 반등은 버티는 종목에서 먼저')
          : '대장주가 무너졌다 → 지수 고점이 지났을 가능성, 사기보다 지키기'; })()}</p>
      ${how}
    </section>`;
};

/* ---------- 맥박 — 낙폭 경고등 + 시장 체력 (12/8 13:06 석스님: 위험 바늘은 '방향'이 아니라 '크게 빠질 확률'로 읽는다) ----------
   점수 = Picker 엔진 꼭지 점수(분산일·대장주 약화·시장 폭·방어 순환·추세·심리). 확률 = chart/data/turn_stats.json(2006~2026 주 1회 검증표) 그대로. */
const RISK_ORDER = ['정상', '주의', '경계', '위험', '심각'];
// 12/11 외부 검수(GPT) 2번: 지난 호에 최신 맥박이 섞였다 → 지난 호면 app.js가 B.snapTurn = 그 판 잠금 때 찍어 둔 turn(판 snap.turn)을 넣는다. 없으면 지금 값(화면에 '지금 데이터' 띠).
const turnNow = () => B.snapTurn || ((B.d || {}).mt || {}).turn;
B.snapTurn = null;
B.pulse = () => {
  const d = B.d || {}, t = turnNow(), S = d.ts; if (!t) return '';
  const band = t.top_band || '', st = S && S.top && S.top[band], base = S && S.all;
  let alarm = '';
  if (st && base) {
    const r = st.dd5 / base.dd5, lv = r < .9 ? ['평소보다 낮음', 'lo'] : r <= 1.2 ? ['평소 수준', 'mid'] : r <= 1.8 ? ['평소의 1.5배 — 주의', 'hi'] : ['평소의 2배 넘음 — 경고', 'xx'];
    const mx = Math.max(...RISK_ORDER.map(k => (S.top[k] || {}).dd5 || 0), base.dd5);
    const TI = t.top_items || {}, F = t.facts || {};
    alarm = `<h2 class="sec">낙폭 경고등 <small>한 달 안에 크게 빠질 위험이 얼마나 되나</small></h2>
    <section class="bf-alarm ${lv[1]}">
      <div class="lamp"><i></i><span>${esc(band)}</span></div>
      <div class="big"><p class="k">과거 이 구간에서 20거래일 안에 S&amp;P 500이 5% 넘게 빠진 비율</p>
        <p class="v"><b class="num">${fmt(st.dd5, 0)}%</b> <span>평소 ${fmt(base.dd5, 0)}% · <em>${lv[0]}</em></span></p>
        <p class="s num">이 구간 표본 ${fmt(st.n, 0)}주(전체 ${fmt(base.n, 0)}주, ${esc((S.from || '').slice(0, 4))}~${esc((S.to || '').slice(0, 4))}) · 20거래일 관측 창이 서로 겹쳐 독립 사건 수는 이보다 적다</p>
        <p class="s num">그때 평균 최대 낙폭 ${fmt(st.dd_avg, 1)}% · 20일 뒤 오른 비율 ${fmt(st.up20, 0)}%</p></div>
      <div class="bars" aria-label="구간별 급락 확률">${RISK_ORDER.map(k => { const x = S.top[k] || {}; return `<div class="${k === band ? 'on' : ''}"><span class="n">${k}</span><span class="tr"><i style="width:${(x.dd5 || 0) / mx * 100}%"></i></span><b class="num">${fmt(x.dd5, 0)}%</b></div>`; }).join('')}<div class="base"><span class="n">평소</span><span class="tr"><i style="width:${base.dd5 / mx * 100}%"></i></span><b class="num">${fmt(base.dd5, 0)}%</b></div></div>
      <div class="why"><p class="lab">지금 켜진 신호 · 점수 ${fmt(t.top_score, 0)}/100</p><div class="its">${Object.entries(TI).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<span class="${v > 0 ? 'on' : ''}">${esc(k)} <b class="num">${fmt(v, 0)}</b></span>`).join('')}</div>
        <p class="f num">${F['분산일(25일, SPY·QQQ 중 많은 쪽)'] != null ? `분산일 25일 중 ${fmt(F['분산일(25일, SPY·QQQ 중 많은 쪽)'], 0)}번 · ` : ''}${F['50일선 위 종목%'] != null ? `50일선 위 종목 ${fmt(F['50일선 위 종목%'], 0)}% · ` : ''}${F['방어−공격 섹터 20일%'] != null ? `방어−공격 섹터 20일 ${pct(F['방어−공격 섹터 20일%'], 1)} · ` : ''}SPY 50일선 ${F['SPY 50일선 위'] ? '위' : '아래'} · 바닥 신호 ${fmt(t.bottom_score, 0)}(${esc(t.bottom_band || '')})</p></div>
      <details class="bf-how" style="margin-top:8px;font-size:13.5px;line-height:1.7;color:var(--ink2)"><summary style="cursor:pointer;font-weight:800">어떻게 읽나</summary><p style="margin:6px 0 0">'심각'이 맨 위 단계라 확률은 ${fmt(mx, 0)}%가 최고다(점수만 ${fmt(t.top_score, 0)}/100에서 오르내림). 이 점수는 <b>오를지 내릴지는 맞히지 못한다</b>(20일 뒤 오른 비율이 어느 구간이든 61~74%). 대신 <b>과거 이 구간에서 20거래일 안에 −5% 넘게 빠진 비율</b>은 가른다 — 정상·주의·경계는 평소와 비슷하고, ${['위험', '심각'].every(k => S.top[k] && Number.isFinite(S.top[k].dd5)) ? `위험 ${fmt(S.top['위험'].dd5, 0)}%·심각 ${fmt(S.top['심각'].dd5, 0)}%로 평소 ${fmt(base.dd5, 0)}%의 ${fmt(S.top['위험'].dd5 / base.dd5, 1)}배·${fmt(S.top['심각'].dd5 / base.dd5, 1)}배다` : '위험·심각에서 평소보다 높다'}. 그래서 불은 위험·심각에서만 켜진다. 검증: ${esc((S.from || '').slice(0, 4))}~${esc((S.to || '').slice(0, 4))}년 주 1회 ${fmt(base.n, 0)}번(Picker 엔진).</p></details>
      <p class="bf-so">${['위험', '심각'].includes(band) ? `방향은 모른다 · 과거 이 구간에서 20거래일 안에 −5% 넘게 빠진 비율이 평소의 ${fmt(r, 1)}배 → ${band === '심각' ? '이 표시만으로 팔지는 않아요. 정해 둔 비중·종목 상한을 넘었는지 확인해요.' : '이 표시만으로 팔지는 않아요. 정해 둔 날 사던 건 계획대로.'}` : '급락 비율 평소 수준 → 이것만으로 비중을 바꿀 까닭은 적다'}</p>
    </section>`;
  }
  let both = '';
  const w = d.w;
  if (w && st && base) { const last = a => Array.isArray(a) ? a[a.length - 1] : a, sc = last(w.w), Z = (w.zones || []).slice().sort((a, b) => a.from - b.from), zi = Z.reduce((k, z, i) => sc >= z.from ? i : k, 0), good = zi >= 2, hi = st.dd5 / base.dd5 > 1.2;
    const B2 = good && !hi ? ['편한 날씨', '바람도 괜찮고 급락 위험도 평소 수준이다. 흐름이 이어지는지만 본다.']
      : good && hi ? ['오른 만큼 조심할 날씨', '바람은 괜찮지만 급락 확률이 평소보다 높다. 레이더의 반증 줄이 켜지는지 본다.']
      : !good && hi ? ['몸을 낮출 날씨', '바람은 약하고 급락 확률도 높다. 새 판단보다 레이더의 문턱을 넘는지 먼저 본다.']
      : ['바람은 약하지만 급락 위험은 평소 수준', '서두를 이유는 적지만 크게 무너질 신호도 아직 없다. 돈의 흐름이 돌아서는지 본다.'];
    both = `<p class="bf-both"><b>풍향계와 경고등을 합치면 — ${B2[0]}</b>${B2[1]}</p>`; }
  return alarm + both;
};
/* ---------- 섹터 흐름 — 작게, 기간 단추(1일~3년) ---------- */
const SEC_P = [['d1', '1일'], ['w1', '1주'], ['m1', '1개월'], ['m3', '3개월'], ['ytd', '연초'], ['y1', '1년'], ['y3', '3년']];
B.secPer = 'm1';
function secRows(per) {
  const sec = (B.d || {}).sec; if (!sec || !(sec.list || []).length) return '';
  const val = x => per === 'y3' ? (B.y3 || {})[x.etf] : x[per];
  const L = sec.list.slice().filter(x => val(x) != null).sort((a, b) => val(b) - val(a));
  if (!L.length) return `<p class="note">${per === 'y3' ? '3년 값을 계산하는 중입니다.' : '자료가 없습니다.'}</p>`;
  const M = Math.max(1, ...L.map(x => Math.abs(val(x))));
  return L.map(x => { const v = val(x), spy = x.etf === 'SPY'; return `<div class="r ${spy ? 'spy' : ''}" data-sec="${esc(x.etf)}"><span class="n">${esc(spy ? 'S&P 500' : x.s)}</span><span class="tr"><i class="${v >= 0 ? 'u' : 'd'}" style="width:${Math.abs(v) / M * 50}%;${v >= 0 ? 'left:50%' : 'right:50%'}"></i></span><b class="num ${cls(v)}">${pct(v, 1)}</b></div>`; }).join('');
}
B.secFlow = () => {
  const sec = (B.d || {}).sec; if (!sec) return '';
  return `<h2 class="sec">섹터 흐름 <small>11개 업종 수익률 · ${esc(sdate(sec.asof || ''))} 종가 · 줄을 누르면 기간별 막대</small></h2>
    <div class="bf-chips bf-per" role="tablist">${SEC_P.map(([k, n]) => `<button data-per="${k}" aria-pressed="${k === B.secPer}">${n}</button>`).join('')}</div>
    <div class="bf-secf">${secRows(B.secPer)}</div>`;
};
const SEC_ETF = ['SPY', 'XLB', 'XLC', 'XLE', 'XLF', 'XLI', 'XLK', 'XLP', 'XLRE', 'XLU', 'XLV', 'XLY'];
async function loadY3() {
  if (B.y3) return; B.y3 = {};
  await Promise.all(SEC_ETF.map(async k => { const f = await get(`../stock/data/px/${k}.json`).catch(() => null), a = pxSeries(f, 1e9); if (!a || a.length < 760) return;
    const last = a[a.length - 1], tgt = new Date(new Date(last[0] + 'T12:00:00Z').getTime() - 3 * 365.25 * 864e5).toISOString().slice(0, 10);
    const old = a.filter(p => p[0] <= tgt).pop(); if (old) B.y3[k] = (last[1] / old[1] - 1) * 100; }));
}
B.secBind = root => {
  const box = root.querySelector('.bf-secf'); if (!box) return;
  root.querySelectorAll('.bf-per [data-per]').forEach(b => b.onclick = async () => {
    B.secPer = b.dataset.per; root.querySelectorAll('.bf-per [data-per]').forEach(x => x.setAttribute('aria-pressed', x === b));
    if (B.secPer === 'y3' && !B.y3) { box.innerHTML = '<p class="note">3년 값을 계산하는 중입니다.</p>'; await loadY3(); }
    box.innerHTML = secRows(B.secPer); B.bind(box); });
};

/* ---------- 조건판: 줄마다 지금 값·문턱까지 거리·발동(코드) ---------- */
const OPS = {'>=': (a, b) => a >= b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '<': (a, b) => a < b};
// 12/11 외부 검수(GPT) 1번: 예전엔 '마지막 값 vs 문턱'만 봐서 기간 전·만기 뒤 값으로 발동하거나, 기간 중 넘었다 내려오면 발동이 사라졌다.
// 이제 관찰 기간 = (r.from 있으면 그날부터, 없으면 판 기준일 다음 날부터) ~ r.by. 기간 안 종가 중 처음 넘은 날을 남긴다.
// 상태: 발표 대기(from 전) · 관찰 중 · 발동(첫 충족일·값, 그 뒤 내려와도 유지) · 미발동 종료(by까지 자료가 찼는데 안 넘음) · 자료 없음/자료 대기.
function condState(r, ed) {
  const def = SER[r.series], all = def ? ser0(r.series) : [], f = OPS[r.op];
  const today = new Date(Date.now() + 9 * 36e5).toISOString().slice(0, 10);
  const start = r.from ? String(r.from).slice(0, 10) : '', after = start ? '' : String(ed || '').slice(0, 10), by = String(r.by || '').slice(0, 10);
  if (!def || !f) return {st: 'nodata'};
  if (!all.length) return {st: 'nodata'};
  if (start && today < start) return {st: 'wait', start};
  const win = all.filter(p => { const d = String(p[0]).slice(0, 10); return (!start || d >= start) && (!after || d > after) && (!by || d <= by); });
  const first = win.find(p => f(p[1], r.value));
  if (first) return {st: 'hit', d: String(first[0]).slice(0, 10), v: first[1]};
  const lastD = String(all[all.length - 1][0]).slice(0, 10);
  if (by && lastD >= by) return {st: 'miss'};
  if (by && today > by) return {st: 'late'};
  return {st: win.length ? 'watch' : 'pre'};
}
B.ifthen = (rows, N, ed) => { if (N) B.N = N;
  if (!(rows || []).length) return '';
  return `<h2 class="sec">조건판 <small>이렇게 되면 생각을 고친다</small></h2><div class="bf-ift">${rows.map(r => {
    const def = SER[r.series], a = def ? ser(r.series) : [], now = a.length ? lastOf(r.series, a) : null, prev = a.length > 1 ? a[a.length - 2][1] : null;
    const cs = condState(r, ed), hit = cs.st === 'hit';
    const yr = a.slice(-252).map(p => p[1]), rng = yr.length ? Math.max(...yr) - Math.min(...yr) : 0;
    const gap = now == null ? null : r.value - now, gp = gap != null && rng ? Math.abs(gap) / rng * 100 : null;
    const closer = prev != null && now != null ? Math.abs(r.value - now) < Math.abs(r.value - prev) : null;
    const gapTxt = gap == null ? '' : def.kind === 'bp' ? `${fmt(Math.abs(gap) * 100, 0)}bp` : `${fmt(Math.abs(gap), def.dp)}`;
    const near = gap == null ? '' : `문턱까지 ${gapTxt}${gp != null ? ` · 1년 폭의 ${fmt(gp, 0)}%` : ''}${closer == null ? '' : closer ? ' · 어제보다 가까워짐' : ' · 어제보다 멀어짐'}`;
    const st = cs.st === 'hit' ? `<span class="st hit">발동 · 처음 넘은 날 ${esc(sdate(cs.d))} ${def ? nf(cs.v, def) : esc(cs.v)}</span>`
      : cs.st === 'wait' ? `<span class="st">발표 대기 · ${esc(sdate(cs.start))}부터 관찰</span>`
      : cs.st === 'miss' ? `<span class="st end">미발동 종료 · ${esc(sdate(r.by))}까지 넘지 않음</span>`
      : cs.st === 'late' ? `<span class="st">만기 지남 · ${esc(sdate(r.by))} 자료를 기다리는 중</span>`
      : cs.st === 'nodata' ? '<span class="st">자료 없음</span>'
      : `<span class="st">${cs.st === 'pre' ? '관찰 시작 전 · ' : '관찰 중 · '}${near}</span>`;
    return `<div class="row ${r.kind === 'falsify' ? 'fals' : ''} ${hit ? 'on' : ''}" ${def ? `data-ch="${esc(r.series)}" data-th-op="${esc(r.op)}" data-th-v="${r.value}" data-th-by="${esc(r.by || '')}"` : ''}>
      <p class="k">${r.kind === 'falsify' ? '반증 줄' : '지켜볼 줄'}${r.by ? ` · ${esc(sdate(r.by))}까지` : ''}</p>
      <p class="c num"><b>${esc(def ? def.label : r.series)} ${esc(r.op.replace('>=', '≥').replace('<=', '≤'))} ${def ? nf(r.value, def) : esc(r.value)}</b>${now != null ? ` <small>지금 ${nf(now, def)}</small>` : ''}</p>
      ${r.if ? `<p class="if" data-g>${fillNums(r.if, N)}</p>` : ''}
      <p class="then" data-g>→ ${fillNums(r.then || '', N)}</p>${st}</div>`; }).join('')}</div>`;
};

function spark(a) {   // 12/10 그림 전수 점검: 예전엔 끝에서 125일 전부터 5일 간격이라 '6개월'(126일 전) 숫자와 구간이 달랐다(나스닥100 −5.8% vs 그림 −8.8%)
  const p = a.slice(-127).filter((_, i, x) => (x.length - 1 - i) % 6 === 0); if (p.length < 3) return '';
  const fg = `data-fig="desk-card" data-asof="${p[p.length - 1][0]}" data-v="${p[p.length - 1][1]}" data-v0="${p[0][1]}"`;
  const v = p.map(x => x[1]), lo = Math.min(...v), hi = Math.max(...v), W = 150, H = 40;
  const pts = v.map((y, i) => `${(i / (v.length - 1) * W).toFixed(1)},${(H - 3 - (hi === lo ? .5 : (y - lo) / (hi - lo)) * (H - 6)).toFixed(1)}`).join(' ');
  return `<svg ${fg} viewBox="0 0 ${W} ${H}" class="spk" role="img" aria-label="6개월 추이"><polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>`;
}
/* ---------- 차트 창: 숫자를 누르면 뜬다(조건판 문턱 선 포함) ---------- */
const PERS = [['3개월', 63], ['6개월', 126], ['1년', 252], ['3년', 756], ['전체', 1e9]];
function chartBox() {
  let o = document.getElementById('bf-chart');
  if (!o) { o = document.createElement('div'); o.id = 'bf-chart'; o.setAttribute('role', 'dialog'); o.setAttribute('aria-modal', 'true');
    o.onclick = ev => { if (ev.target === o || ev.target.closest('.x')) o.classList.remove('on'); };
    addEventListener('keydown', ev => { if (ev.key === 'Escape') o.classList.remove('on'); });
    document.body.appendChild(o); }
  return o;
}
// pts=[[날짜,값]…] · def={label,dp,unit,pre,kind} · th={op,value,by} 선택
B.chartOpen = (title, pts, def, th, note, read) => {   // read: 12/12 Desk 단순화 — 타일을 누르면 한 줄 풀이(판 desk_reads)를 차트 위에
  const o = chartBox(); let per = def.per0 || (def.kind === 'prob' ? 1e9 : 252);
  const draw = () => {
    const a = pts.slice(-per); if (a.length < 2) { o.innerHTML = `<div class="bx"><button class="x" aria-label="닫기">×</button><p>${esc(title)} — 그릴 자료가 모자랍니다.</p></div>`; o.classList.add('on'); return; }
    const W = Math.min(innerWidth - 40, 760), H = Math.min(300, Math.round(W * .56)), L = 52, R = 10, T = 12, Bm = 26;
    let v = a.map(p => p[1]); if (th) v = v.concat([th.value]);
    let lo = Math.min(...v), hi = Math.max(...v); if (hi === lo) { hi += 1; lo -= 1; } const pad = (hi - lo) * .06; lo -= pad; hi += pad;
    if (def.range) { lo = Math.min(lo, def.range[0]); hi = Math.max(hi, def.range[1]); }
    const X = i => L + i / (a.length - 1) * (W - L - R), Y = y => T + (1 - (y - lo) / (hi - lo)) * (H - T - Bm);
    const line = a.map((p, i) => `${X(i).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ');
    const ticks = [0, 1, 2, 3].map(k => lo + (hi - lo) * k / 3);
    const fv = y => def.kind === 'prob' ? fmt(y * 100, 0) + '%' : nf(y, def);
    const xl = [0, Math.floor((a.length - 1) / 2), a.length - 1];
    const first = a[0][1], last = a[a.length - 1][1], ch = def.kind === 'bp' ? `${last - first > 0 ? '+' : last - first < 0 ? '−' : ''}${fmt(Math.abs(last - first) * 100, 0)}bp` : def.kind === 'prob' ? `${last - first > 0 ? '+' : ''}${fmt((last - first) * 100, 1)}%p` : def.kind === 'pt' ? `${last - first > 0 ? '+' : ''}${fmt(last - first, 2)}` : pct((last / first - 1) * 100, 1);
    const mx = Math.max(...a.map(p => p[1])), mn = Math.min(...a.map(p => p[1]));
    o.innerHTML = `<div class="bx"><button class="x" aria-label="닫기">×</button>
      <p class="h"><b>${esc(title)}</b> <span class="num">${fv(last)}</span> <small class="num ${cls(last - first)}">${(PERS.find(x => x[1] === per) || [''])[0]} ${ch}</small></p>
      ${read ? `<p class="dk1-rdl" data-g>${read}</p>` : ''}
      ${def.kind !== 'prob' && pts.length > 21 ? `<p class="mvr num">${[[1, '1일'], [5, '1주'], [20, '1개월']].map(([k, t]) => { const c = chgOf(pts, def, k); return `<span><i>${t}</i> <b class="${cls(c)}">${chgTxt(c, def) || '–'}</b></span>`; }).join('')}</p>` : ''}
      <div class="pr">${PERS.map(([n, k]) => `<button data-p="${k}" aria-pressed="${k === per}">${n}</button>`).join('')}</div>
      <svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" class="ch" role="img" aria-label="${esc(title)} 추이">
        ${ticks.map(t => `<line x1="${L}" x2="${W - R}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}" class="g"/><text x="${L - 6}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${fv(t)}</text>`).join('')}
        ${xl.map(i => `<text x="${X(i).toFixed(1)}" y="${H - 6}" text-anchor="${i === 0 ? 'start' : i === a.length - 1 ? 'end' : 'middle'}">${esc(a[i][0].slice(2).replace(/-/g, '.'))}</text>`).join('')}
        ${(def.zones || []).filter(z => z.from > lo && z.from < hi).map(z => `<line x1="${L}" x2="${W - R}" y1="${Y(z.from).toFixed(1)}" y2="${Y(z.from).toFixed(1)}" class="zn"/>`).join('')}${(def.zones || []).map((z, k, Z) => { const a0 = Math.max(lo, z.from), a1 = Math.min(hi, (Z[k + 1] || {from: hi}).from); return a1 - a0 > (hi - lo) * .07 ? `<text x="${W - R - 4}" y="${(Y((a0 + a1) / 2) + 4).toFixed(1)}" text-anchor="end" class="znt">${esc(z.name)}</text>` : ''; }).join('')}
        ${th ? `<line x1="${L}" x2="${W - R}" y1="${Y(th.value).toFixed(1)}" y2="${Y(th.value).toFixed(1)}" class="th"/><text x="${W - R}" y="${(Y(th.value) - 5).toFixed(1)}" text-anchor="end" class="tht">문턱 ${esc(th.op.replace('>=', '≥').replace('<=', '≤'))} ${fv(th.value)}${th.by ? ' · ' + esc(sdate(th.by)) + '까지' : ''}</text>` : ''}
        <polyline points="${line}" class="ln"/><circle cx="${X(a.length - 1).toFixed(1)}" cy="${Y(last).toFixed(1)}" r="3.5" class="dot"/>
        <line class="cx" y1="${T}" y2="${H - Bm}" x1="-9" x2="-9"/><circle class="cd" r="4" cx="-9" cy="-9"/></svg>
      <p class="rd num" aria-live="polite">기간 최고 ${fv(mx)} · 최저 ${fv(mn)} — 선 위를 누르거나 움직이면 그날 값</p>
      ${note ? `<p class="nt">${esc(note)}</p>` : ''}</div>`;
    o.querySelectorAll('[data-p]').forEach(bt => bt.onclick = () => { per = +bt.dataset.p; draw(); });
    const svg = o.querySelector('svg.ch'), rd = o.querySelector('.rd'), cxl = svg.querySelector('.cx'), cd = svg.querySelector('.cd');
    const mv = ev => { const r = svg.getBoundingClientRect(), px = ((ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left) * W / r.width;
      const i = Math.max(0, Math.min(a.length - 1, Math.round((px - L) / (W - L - R) * (a.length - 1)))), x = X(i), y = Y(a[i][1]);
      cxl.setAttribute('x1', x); cxl.setAttribute('x2', x); cd.setAttribute('cx', x); cd.setAttribute('cy', y); rd.textContent = `${a[i][0]} · ${fv(a[i][1])}`; };
    svg.addEventListener('mousemove', mv); svg.addEventListener('touchstart', mv, {passive: true}); svg.addEventListener('touchmove', mv, {passive: true});
    o.classList.add('on');
  };
  draw();
};
B.chart = (k, th, read) => { const def = SER[k]; if (!def) return; const a = ser(k).slice(); const lv = lastOf(k, a);
  if (a.length && lv != null && Math.abs(lv - a[a.length - 1][1]) > 1e-9) a[a.length - 1] = [a[a.length - 1][0], lv];
  B.chartOpen(def.label, a, def, th, `${def.src_note || '자료 풀(풍향계 계열·원자재 계열)'} · 기준일 ${asofOf(k, a)}`, read); };
// 누를 수 있는 칸: data-ch="계열"(+ data-th-op·data-th-v·data-th-by) 또는 data-odds·data-sec
B.bind = root => {
  root.querySelectorAll('[data-ch]').forEach(el => { el.classList.add('clk'); el.setAttribute('tabindex', '0'); el.setAttribute('role', 'button');
    const go = () => B.chart(el.dataset.ch, el.dataset.thV ? {op: el.dataset.thOp, value: +el.dataset.thV, by: el.dataset.thBy} : null, el.dataset.rd != null ? B.readOf(el.dataset.ch) : '');
    el.onclick = ev => { if (ev.target.closest('a')) return; go(); }; el.onkeydown = ev => { if (ev.key === 'Enter') go(); }; });
  root.querySelectorAll('[data-odds]').forEach(el => { el.classList.add('clk'); el.onclick = () => oddsChart(el.dataset.odds, el.dataset.q); });
  root.querySelectorAll('[data-sec]').forEach(el => { el.classList.add('clk'); el.onclick = () => secChart(el.dataset.sec); });
};
function oddsChart(id, q) {
  const ev = (B.d || {}).ev, h = ev && ev.history && ev.history[id];
  if (!h || !h.length) { B.chartOpen(q, [], {kind: 'prob'}); return; }
  const lastK = h[h.length - 1][1] || h[h.length - 1][2] || {}, top = Object.keys(lastK).sort((x, y) => lastK[y] - lastK[x])[0];
  const pts = h.map(r => [r[0], (r[1] || {})[top] ?? (r[2] || {})[top]]).filter(p => p[1] != null);
  const OK = {hike25: '0.25%p 인상', 'hike50+': '0.5%p 이상 인상', hold: '동결', cut25: '0.25%p 인하', 'cut50+': '0.5%p 이상 인하', yes: '예'};
  B.chartOpen(`${q} — ${OK[top] || top}`, pts, {kind: 'prob', dp: 0}, null, '칼시(없으면 폴리마켓) 하루 한 번 기록 · core/series/event_odds.json');
}
function secChart(etf) {
  const s = (((B.d || {}).sec || {}).list || []).find(x => x.etf === etf), spy = (((B.d || {}).sec || {}).list || []).find(x => x.etf === 'SPY'); if (!s) return;
  const P = [['하루', 'd1'], ['1주', 'w1'], ['1달', 'm1'], ['3달', 'm3'], ['6달', 'm6'], ['연초', 'ytd'], ['1년', 'y1']];
  const vals = P.map(([, k]) => s[k]).concat(spy ? P.map(([, k]) => spy[k]) : []), M = Math.max(1, ...vals.map(v => Math.abs(v || 0)));
  const o = chartBox();
  o.innerHTML = `<div class="bx"><button class="x" aria-label="닫기">×</button><p class="h"><b>${esc(s.s)} (${esc(s.etf)})</b> <small>기간별 수익률 · 회색 = S&amp;P 500</small></p>
    <div class="bars">${P.map(([n, k]) => `<div class="br"><span class="n">${n}</span><span class="tr"><i class="${(s[k] || 0) >= 0 ? 'u' : 'd'}" style="width:${Math.abs(s[k] || 0) / M * 50}%;${(s[k] || 0) >= 0 ? 'left:50%' : `right:50%`}"></i>${spy ? `<i class="sp" style="width:${Math.abs(spy[k] || 0) / M * 50}%;${(spy[k] || 0) >= 0 ? 'left:50%' : 'right:50%'}"></i>` : ''}</span><b class="num ${cls(s[k])}">${pct(s[k], 1)}</b></div>`).join('')}</div>
    <p class="nt">200일선 ${s.above200 ? '위' : '아래'}(${pct(s.d200, 1)}) · ${esc(sdate(((B.d || {}).sec || {}).asof || ''))} 기준 · chart/data/sectors.json</p></div>`;
  o.classList.add('on');
}

// 현황판 작은 칸 모양 그대로(풍향계 assets/app.js indexCards mini) — 나스닥100 자리에 끼우는 필라델피아 반도체
B.soxMini = () => { const a = serL('sox'), def = SER.sox; if (!a.length) return '';
  const c = chgOf(a, def), v = lastOf('sox', a);
  return `<div class="card mini bf-soxm" data-ch="sox" title="${esc(def.label)} · 기준일 ${esc(asofOf('sox', a))} · 누르면 큰 차트"><span class="nm">${esc(a.etf ? '반도체(SOXX)' : '필라델피아 반도체')}</span><span class="v num">${nf(v, def)} <small class="${c == null ? 'flat' : c > 0 ? 'up' : c < 0 ? 'down' : 'flat'}">${chgTxt(c, def) || '–'}</small></span>${tileSpark(a, c == null ? '' : c >= 0 ? 'u' : 'd')}</div>`; };
/* ---------- Desk 한 쪽 (12/12 14:18 석스님 단순화 — 계획서 core/council/2026-12-12-brief-simplify/final.md 1·2·6절) ----------
   "데스크는 시장의 변화는 빼자(핫이슈로 처리). 다양한 지표들, 시장체력, 섹터 강도 … 한 페이지로. 사건 확률 빼고."
   왼쪽 2/3 = 지표판 4열×4줄(12/12 2차 수정 — '더 보기' 없앰) → 아래 '오늘 숫자 읽기' 3줄(판 front.desk_reads — pick이 있으면 그 셋).
   오른쪽 1/3 = 시장 체력(대장주 버팀 큰 숫자 + S&P 500 시장 폭 60거래일 선) · 섹터 강도(11업종 × 1일·1주·1달·6개월 색 표, 머리에 대장 업종 한 줄).
   사건 확률·오른 종목/내린 종목·'미국 증시 현황' 풍향계 판은 화면에서 뺐다(자료 수집은 그대로 — 여기서 읽지만 않음). 같은 숫자는 한 번만. */
// 12/12 15:54 2차 수정(석스님 5): 삼성전자·SK하이닉스·나스닥 종합을 빼고 '더 보기' 없이 4×4
// 12/15 석스님 "브렌트 빼고 메모리 스팟 가격 넣어줘 … 비슷한 분류군끼리 모아줘" — 줄마다 한 무리, 줄 앞에 세로 이름표
// 12/20 석스님 "메모리 ssd 가격 카드를 넣어줘 … 아이패드 기준 1페이지를 벗어나지 않게 … 메모리들끼리 붙여놔" — 4줄 그대로 5열(20칸), 둘째 줄을 메모리 한 무리로
// 12/20 석스님 카드 B '한 줄 더 늘리기' — 메모리 바로 아래 '메모리 선행' 줄(반도체·메모리 수출, 난야 월매출, CFM 지수)
const DK_ROWS = [['미국 주식', ['spx', 'ndx', 'dji', 'vix', 'sox']], ['메모리', ['mem', 'cnd5', 'cnd4', 'cnssd', 'cxmt']], ['메모리 선행', ['ksemi', 'kmem', 'nanya', 'cfmd', 'cfmn']],
  ['금리·달러·한국', ['us10y', 'hy', 'dxy', 'usdkrw', 'kospi']], ['에너지·금속', ['wti', 'natgas', 'gold', 'silver', 'copper']]];
const DK_GRID = DK_ROWS.flatMap(r => r[1]);
const DK_PICK0 = ['us10y', 'spx', 'kospi'];
B.RD = {};
B.readOf = k => { const v = B.RD[k]; return v ? fillNums(String(v), B.N || {}) : ''; };
// 시장 폭 선(S&P 500 종목 중 50일선 위 비율) — Desk를 열 때만 받는다
const loadKR0 = B.loadKR;
B.loadKR = () => Promise.all([loadKR0(), (async () => { const P0 = B.d; if (!P0 || P0.br) return; P0.br = await get('../core/series/us_breadth.json').catch(() => null); })()]);
function dkTile(k) {
  const a = serL(k), def = SER[k]; if (!def) return '';
  if (!a.length) return `<div class="dk-t emp" role="listitem"><p class="n">${esc(def.label)}</p><p class="v num">–</p><p class="p">자료 없음</p></div>`;
  const c = chgOf(a, def), rd = !!B.RD[k];
  // 석 달이 안 쌓인 계열(메모리 현물 — 12/2부터)은 첫 값부터의 변화를 그 날짜와 함께 적는다
  // 12/20 아스트라·네온: 달마다·주마다 계열은 하루 변화 대신 전월비·전주비, 아래 줄은 전년비(값 계열)·석 달 전보다(전년비 계열), 날짜 자리는 기준월
  const fq = def.freq, bk = fq === 'M' ? (def.kind === 'pt' ? 3 : 12) : fq === 'W' ? 13 : 63;
  const c3 = a.length > bk ? chgOf(a, def, bk) : a.length > 1 ? chgOf(a, def, a.length - 1) : null;
  const p3 = a.length > bk ? (fq === 'M' ? (def.kind === 'pt' ? '3개월' : '전년비') : '3개월') : `${sdate(String(a[0][0]).slice(0, 10))} 뒤`;
  const tag = fq === 'M' ? `${+String(a[a.length - 1][0]).slice(5, 7)}월분` : fq === 'W' ? `주 ${sdate(String(a[a.length - 1][0]).slice(0, 10))}` : '';
  return `<div class="dk-t${rd ? ' rd' : ''}" role="listitem" data-ch="${k}"${rd ? ' data-rd' : ''} title="${esc(def.label)} · 기준일 ${esc(asofOf(k, a))} · 누르면 ${rd ? '한 줄 풀이와 ' : ''}큰 차트">
    <p class="n">${esc(k === 'sox' && a.etf ? '반도체(SOXX)' : def.label)}${rd ? '<i class="rdm" aria-label="풀이 있음"></i>' : ''}</p>
    <p class="v num">${nf(lastOf(k, a), def)}<em class="${cls(c)}">${chgTxt(c, def) || '–'}</em></p>
    ${tileSpark(a, c3 == null ? '' : c3 >= 0 ? 'u' : 'd')}<p class="p num"><span>${p3} ${c3 == null ? '–' : chgTxt(c3, def)}</span><span>${esc(tag || sdate(String(asofOf(k, a)).slice(0, 10)))}</span></p></div>`;
}
const LEAD_WORD = (k, n) => k / n >= .75 ? '대장주가 아직 버틴다' : k / n >= .5 ? '대장주 일부가 꺾였다' : '대장주가 무너지고 있다';
function dkHealth(turn, past) {
  if (!turn || !(turn.leaders || []).length) return '';
  const L = turn.leaders, held = L.filter(x => !x.below50), lost = L.filter(x => x.below50), n = L.length, k = held.length;
  // 60거래일 선 — S&P 500 종목 중 50일선 위 비율(core/series/us_breadth.json, 판 기준일까지)
  const br = (B.d || {}).br, cut = B.cut || '9999';
  const pts = br && br.data ? Object.keys(br.data).sort().filter(dd => dd <= cut).map(dd => [dd, ((br.data[dd] || {}).spx || {}).a50]).filter(p => fin(p[1])).slice(-60) : [];
  let line = '';
  if (pts.length > 5) {
    const W = 300, H = 54, v = pts.map(p => p[1]), lo = Math.min(30, ...v), hi = Math.max(70, ...v), y = q => (H - 4 - (q - lo) / (hi - lo) * (H - 10)).toFixed(1);
    const xy = v.map((q, i) => `${(i / (v.length - 1) * W).toFixed(1)},${y(q)}`).join(' '), last = v[v.length - 1], up = last >= v[0];
    line = `<div class="dk-hl"><p class="k">S&amp;P 500 종목 중 50일선 위 <b class="num">${fmt(last, 0)}%</b> <small>60거래일 전 ${fmt(v[0], 0)}% · ${esc(sdate(pts[pts.length - 1][0]))}</small></p>
      <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none" class="tsp ${up ? 'u' : 'd'}" role="img" aria-label="시장 폭 60거래일"><line x1="0" x2="${W}" y1="${y(50)}" y2="${y(50)}" class="mid"/><polygon points="0,${H} ${xy} ${W},${H}" class="ar"/><polyline points="${xy}" class="ln"/></svg></div>`;
  }
  const chip = x => `<a href="#chart/${encodeURIComponent(x.t)}" class="${x.below50 ? 'dn' : 'up'}" title="${esc(NAME[x.t] || x.t)} · ${x.below50 ? '50일 평균 아래(꺾임)' : '50일 평균 위(버팀)'}">${esc(x.t)}</a>`;
  const ax = arr => arr.filter(x => ['ai', 'semi', 'cyber'].includes(axOf(x.t))).length, shift = lost.length && ax(lost) / lost.length >= .5 && ax(held) / Math.max(1, held.length) < .5;
  const so = k / n >= .75 ? '대장주가 버틴다 → 조정이 얕고 반등도 이들이 먼저 이끄는 편' : k / n >= .5 ? (shift ? '꺾인 쪽은 대부분 AI·반도체·보안 → 시장을 이끄는 자리가 옮겨 가는 중' : '버팀과 꺾임이 갈렸다 → 반등은 버티는 종목에서 먼저') : '대장주가 무너졌다 → 지수 고점이 지났을 가능성, 사기보다 지키기';
  return `<section class="dk-hp" aria-label="시장 체력"><h2 class="dk-h">시장 체력${past ? ' <span class="dk-now">지금 자료</span>' : ''} <small>대장주가 50일 평균 위에서 버티나</small></h2>
    <p class="big"><b class="num">${k}</b><span>/ ${n}</span><em>${LEAD_WORD(k, n)}</em></p>
    <div class="chips">${held.concat(lost).map(chip).join('')}</div>
    <p class="so">${so}</p>${line}
    <details class="dk-why"><summary>어떻게 재나</summary><div><p>대장주 = 시가총액 상위 100곳 가운데 최근 1년 상대 강도(RS) 90 이상을 강한 순으로 최대 15개. 그날 종가가 최근 50거래일 평균보다 위면 버팀(빨강), 아래면 꺾임(회색) — 하루 등락이 아니라 평균과의 거리다. 아래 선은 S&amp;P 500 종목 가운데 50일선 위에 있는 비율(시장 폭, 가운데 선 = 50%). 대장주는 Picker 엔진(chart/data/market_turn.json), 시장 폭은 공동 시세 풀로 계산(core/series/us_breadth.json).</p></div></details></section>`;
}
function dkLead(e, N) {
  // 12/15 고침: 판 snap.lead는 2판 묶음({v:2, lead, chase, streak, axes …}) — 예전엔 snap을 그대로 읽어 업종 이름이 비었다(대장 업종 칸이 빈 상자)
  const S0 = (e && e.snap) || {}, S = S0.lead && S0.lead.lead ? S0.lead : S0, L = S.lead || {}, R = L.rel || {};
  let T = ((((e || {}).front || {}).meaning || {}).lead) || {}; if (typeof T === 'string') T = {text: T};
  if (!L.name && !T.text) return '';
  const ax = Object.values(S.axes || {});
  const more = [T.text ? `<p data-g>${fillNums(T.text, N)}</p>` : '', T.talk ? `<p class="lk">이 업종에서 나오는 이야기</p><p data-g>${fillNums(T.talk, N)}</p>` : '',
    (S.chase || []).length ? `<p class="lk">뒤쫓는 업종 · ${S.chase.slice(0, 3).map(c => esc(c.name)).join(' · ')}${(S.dropped || []).length ? ` · 위에서 밀려난 업종 ${S.dropped.map(esc).join(' · ')}` : ''}</p>` : '',
    ax.length ? `<p class="lk">관심 업종 자리 · ${ax.map(a => `${esc(a.label)} ${esc(a.rank)}위${a.review ? ' 점검' : ''}`).join(' · ')}${S.groups_n ? ` (무리 ${esc(S.groups_n)}개 중)` : ''}</p>` : ''].join('');
  const why = more ? `<details class="dk-why"><summary>왜 대장인가</summary><div>${more}</div></details>` : '';
  if (!L.name) return `<div class="dk-lead"><p class="l1"><span class="t">대장 업종</span></p><div class="l2">${why}</div></div>`;
  const st = [`${esc(S.streak || 1)}거래일째 1위`, R.m1 == null ? '' : `S&amp;P 대비 1달 <b class="num ${cls(R.m1)}">${pct(R.m1, 1).replace('%', '%p')}</b>`].filter(Boolean).join(' · ');
  const lds = (L.leaders || []).slice(0, 4).map(x => `<a href="#chart/${encodeURIComponent(x.t)}" title="${esc(NAME[x.t] || x.n || x.t)}${x.act ? ' · ' + esc(x.act) : ''}">${esc(x.t)}</a>`).join('');
  return `<div class="dk-lead"><p class="l1"><span class="t">대장 업종</span><b class="nm">${esc(L.name)}</b><span class="st">${st}</span></p>
    <div class="l2">${lds ? `<span class="ld"><i>대장주</i>${lds}</span>` : '<span></span>'}${why}</div></div>`;
}
const DK_SP = [['d1', '1일'], ['w1', '1주'], ['m1', '1달'], ['m6', '6개월']];
// 12/20 석스님 "섹터 강도 1일, 1주, 1달 이거 클릭하면 오름차순 내림차순" — 머리를 누르면 그 기간 순, 한 번 더 누르면 반대(기기마다 기억하지 않음, 기본 1달 큰 순)
B.secSort = {k: 'm1', d: -1};
function dkSec(past, lead) {
  const sec = (B.d || {}).sec; if (!sec || !(sec.list || []).length) return '';
  const S = B.secSort, big = S.d < 0 ? -1e9 : 1e9;
  const all = sec.list, L = all.filter(x => x.etf !== 'SPY').sort((a, b) => S.d * ((a[S.k] ?? big) - (b[S.k] ?? big))), spy = all.find(x => x.etf === 'SPY');
  const mx = Object.fromEntries(DK_SP.map(([k]) => [k, Math.max(1e-9, ...all.map(x => Math.abs(x[k] || 0)))]));
  const td = (x, k) => { const v = x[k]; if (v == null) return '<td>–</td>'; const t = Math.min(1, Math.abs(v) / mx[k]), a = (.06 + .62 * t).toFixed(2);
    return `<td class="num${t > .6 ? ' w' : ''}" style="background:${v >= 0 ? `rgba(198,47,47,${a})` : `rgba(36,86,200,${a})`}">${pct(v, 1)}</td>`; };
  // S&P 500 줄의 1일은 왼쪽 지표판 S&P 500 칸과 같은 숫자라 싣지 않는다(같은 숫자 두 번 금지)
  const row = x => `<tr data-sec="${esc(x.etf)}" class="${x.etf === 'SPY' ? 'spy' : ''}"><th>${esc(x.etf === 'SPY' ? 'S&P 500' : x.s)}</th>${DK_SP.map(([k]) => x.etf === 'SPY' && k === 'd1' ? '<td class="ref" title="왼쪽 지표판 S&amp;P 500 칸">←</td>' : td(x, k)).join('')}</tr>`;
  const stale = past && String(sec.asof || '').slice(0, 10) > B.cut;
  return `<section class="dk-sec" aria-label="섹터 강도"><h2 class="dk-h">섹터 강도${stale ? ' <span class="dk-now">지금 자료</span>' : ''} <small>11업종 · ${esc(sdate(String(sec.asof || '').slice(0, 10)))} 종가 · 머리를 누르면 정렬 · 줄을 누르면 기간별 막대</small></h2>${lead || ''}
    <table class="dk-st" data-textfit="off"><colgroup><col class="c0"><col><col><col><col></colgroup><thead><tr><th></th>${DK_SP.map(([k, n]) => `<th class="srt${k === S.k ? ' on' : ''}" aria-sort="${k === S.k ? (S.d < 0 ? 'descending' : 'ascending') : 'none'}"><button type="button" data-ssort="${k}" title="누르면 이 기간 순 · 한 번 더 누르면 반대">${n}<i>${k === S.k ? (S.d < 0 ? '▼' : '▲') : '↕'}</i></button></th>`).join('')}</tr></thead><tbody>${L.map(row).join('')}${spy ? row(spy) : ''}</tbody></table></section>`;
}
B.desk = (e, sub) => {
  const N = (e && e.nums) || {}; B.N = N;
  const R = ((e && e.desk) || {}).reads || ((e && e.front) || {}).desk_reads || {};
  B.RD = {}; Object.entries(R).forEach(([k, v]) => { if (!SER[k]) return; const t = typeof v === 'string' ? v : v && (v.text || v.line) || ''; if (t) B.RD[k] = t; });   // odds(사건 확률 풀이)는 읽지 않음
  const past = !!B.cut, turn = past ? (e && e.snap && e.snap.turn) || null : turnNow();
  const pick = [...new Set((Array.isArray(R.pick) && R.pick.length ? R.pick : DK_PICK0).concat(DK_GRID))].filter(k => SER[k] && B.RD[k]).slice(0, 3);
  const reads = pick.length ? `<section class="dk-reads" aria-label="오늘 숫자 읽기"><h2 class="dk-h">오늘 숫자 읽기 <small>점 찍힌 칸을 누르면 그 숫자의 풀이와 큰 차트</small></h2>
    ${pick.map(k => `<p class="dk-rl"><b data-ch="${k}" data-rd>${esc(SER[k].label)}</b><span data-g>${B.readOf(k)}</span></p>`).join('')}</section>` : '';
  return `${e && typeof head === 'function' ? head(e) : ''}<div class="dk1">
    <div class="dk1-l">
      <div class="dk-g" role="list" aria-label="지표판" data-textfit="off">${DK_ROWS.map(([n, ks]) => `<p class="dk-gl" aria-hidden="true"><span>${esc(n)}</span></p>${ks.map(dkTile).join('')}`).join('')}</div>
      ${reads}
    </div>
    <div class="dk1-r"><div class="dk-secw">${dkSec(past, dkLead(e, N))}</div><div class="dk-flw0" id="dk-flow"><p class="note">심리·유동성 지표를 불러오는 중입니다.</p></div></div>
  </div>`;
};
// 12/20 석스님 "시장 체력을 맥박과 합치고" — 시장 체력 카드(dkHealth)는 Brief 맥박 '자세히'로 옮김(B.healthBox). Flow 탭을 없애고 심리·유동성 지표는 오른쪽 아래 목록(w1.js deskFlow)
B.healthBox = () => { const t = B.cut ? (B.snapTurn || null) : turnNow(); return dkHealth(t, false); };
B.deskAfter = (el, e) => {
  if (e && typeof archFill === 'function' && typeof edDate === 'function') { D.cur = edDate(e); archFill(D.cur); }
  const bindSort = () => el.querySelectorAll('[data-ssort]').forEach(b => b.onclick = ev => { ev.stopPropagation(); const k = b.dataset.ssort, S = B.secSort;
    B.secSort = {k, d: S.k === k ? -S.d : -1}; const w = el.querySelector('.dk-secw'); if (!w) return; w.innerHTML = dkSec(!!B.cut, dkLead(e, (e && e.nums) || {})); B.bind(w); bindSort(); });
  bindSort();
  const slot = el.querySelector('#dk-flow'), cut = B.cut;
  need('w1.js?v=12').then(() => window.BRIEF_W1 && window.BRIEF_W1.deskFlow ? window.BRIEF_W1.deskFlow(slot, cut) : false)
    .then(ok => { if (!ok && slot) slot.innerHTML = '<p class="note">심리·유동성 지표를 읽지 못했습니다.</p>'; else if (slot && typeof gloss === 'function') gloss(slot); })
    .catch(() => { if (slot) slot.innerHTML = '<p class="note">심리·유동성 지표를 읽지 못했습니다.</p>'; });
};

/* ---------- 실적 탭 한 쪽 (12/12 석스님 "데스크를 나눠서 실적 칸 하나 더. 다가오는 발표 캘린더를 위로. 매일 어닝콜이나 실적 자료 분석된 거 보여주고, 없음 말고(숨김)") ----------
   ① 다가오는 발표 달력(10거래일, 한국 시각) ② 그날 분석(최근 7일 어닝콜 — 실적 레이더 radar/briefs.json 핵심 + radar/handoff.json 판정, 없으면 줄째 숨김)
   ③ 이번 시즌 서프라이즈 | 미스 2단(12/12 2차 수정 — 최근 7일 표는 그 칸 '더 보기') ④ 링크 띠(실적 레이더 /radar/#티커 · TOP100 /top100/#co-티커). */
const HOUR_KR = {amc: '아침', bmo: '밤'}, HOUR_KR2 = {amc: '아침 · 미국 장 마감 뒤', bmo: '밤 · 미국 장 열기 전'};
const arriveKR = (us, h) => h === 'amc' ? ymd(new Date(new Date(us + 'T12:00:00Z').getTime() + 864e5)) : us;
function earnCal10(rows, ix, ref, K) {
  let t = new Date(ref + 'T12:00:00Z'); const days = [];
  for (let i = 0; days.length < 10 && i < 20; i++, t = new Date(t.getTime() + 864e5)) if (t.getUTCDay() % 6) days.push(ymd(t));
  const by = {};
  rows.forEach(r => { const h = r[ix.hour]; let day = arriveKR(r[ix.date], h); const dd = new Date(day + 'T12:00:00Z').getUTCDay();
    if (dd === 6) day = ymd(new Date(new Date(day + 'T12:00:00Z').getTime() + 2 * 864e5)); else if (dd === 0) day = ymd(new Date(new Date(day + 'T12:00:00Z').getTime() + 864e5));
    (by[day] = by[day] || []).push({sym: r[ix.symbol], h, done: r[ix.epsActual] != null, big: !!r[ix.top100]}); });
  const today = ymd(kst(new Date()));
  const cell = dd => { const L = (by[dd] || []).sort((a, b) => (a.h === 'amc' ? 0 : 1) - (b.h === 'amc' ? 0 : 1) || b.big - a.big), d0 = new Date(dd + 'T12:00:00Z');
    return `<div class="ec ${dd === today ? 'tdy' : ''} ${L.length ? '' : 'emp'}"><p class="dh"><b>${d0.getUTCMonth() + 1}/${d0.getUTCDate()}</b> ${'일월화수목금토'[d0.getUTCDay()]}${dd === today ? ' <i>오늘</i>' : ''}</p>
      <div class="evs">${L.map(x => `<a class="ev ${x.done ? 'done' : ''} ${x.big ? 'big' : ''}" href="${K.r(x.sym) || '/radar/v3/#f1'}" title="${esc(K.n(x.sym))}${HOUR_KR2[x.h] ? ' · 한국 ' + HOUR_KR2[x.h] : ''}${x.done ? ' · 발표 끝' : ''} · 실적 레이더"><b>${esc(x.sym)}</b><small>${esc(K.n(x.sym) !== x.sym ? K.n(x.sym) : '')}</small>${HOUR_KR[x.h] ? `<em>${HOUR_KR[x.h]}</em>` : ''}</a>`).join('') || '<p class="no">큰 회사 발표 없음</p>'}</div></div>`; };
  return `<div class="ea-cg">${days.map(cell).join('')}</div>`;
}
// ② 그날 분석 — 최근 7일 안 어닝콜만(미국 콜 날짜 기준). 레이더 핵심 줄(briefs) 우선, 없으면 어닝콜 묶음(handoff)의 남길 점·바뀐 점.
// 실적 탭 카드와 Front '최근 7일 어닝콜 N건' 링크가 같은 함수를 쓴다(12/20 석스님 B 결정 — Front에는 링크 한 줄만, 숫자가 두 곳에서 달라지지 않게).
// 판정 라벨은 12/15 결정으로 묶음에 없다(늘 빈칸). 주가 반응은 해석 문장(read)이 없어도 다음 날 등락이 있으면 싣는다(12/20 — read를 뺀 뒤 반응 줄이 통째로 사라졌음).
function earnCards(bf, ho, lo, ref) {
  const M = new Map();
  ((ho || {}).items || []).forEach(x => { const cd = String(x.call_date || ''); if (!(cd > lo && cd <= ref)) return; const v = x.verdict || {};
    M.set(x.t + '|' + cd, {t: x.t, ko: x.ko, cd, period: x.period, tag: v.label || '', line: v.line || '', lines: (x.left || []).concat((x.changed || []).map(c => c.text)).filter(Boolean), re: x.reaction && (x.reaction.read || fin(x.reaction.d1)) ? x.reaction : null}); });
  ((bf || {}).items || []).forEach(x => { const cd = String(x.call_date || ''); if (!(x.lines || []).length || !(cd > lo && cd <= ref)) return;
    const k = x.ticker + '|' + cd, o = M.get(k) || {t: x.ticker, ko: x.ko, cd, period: x.period, tag: '', line: '', lines: []}; o.lines = x.lines; M.set(k, o); });
  return [...M.values()].filter(o => o.lines.length || o.line).sort((a, b) => b.cd.localeCompare(a.cd));
}
let EX = null;
const exLoad = async () => EX || (EX = await Promise.all(['../radar/briefs.json', '../radar/handoff.json', '../radar/updates.json', '/top100/data/reports.json', '../radar/v3/pages.json', '../core/data/earnings_cal_ahead.json', '../core/data/index_members.json', '../core/pb/sp500.json', '../ta/data/index.json'].map(u => get(u).catch(() => null))));
// Front 링크용: 그 판(지난 호면 판 날짜, 오늘 판이면 오늘)까지 최근 7일 어닝콜 카드 수 — 실적 탭과 같은 기준
B.earnN = async ref => { ref = ref || ymd(kst(new Date())); const [bf, ho] = await exLoad(); const lo = ymd(new Date(new Date(ref + 'T12:00:00Z').getTime() - 7 * 864e5)); return earnCards(bf, ho, lo, ref).length; };
B.earnPage = async (el, e) => {
  if (e && typeof archFill === 'function' && typeof edDate === 'function') { D.cur = edDate(e); archFill(D.cur); }
  const cutNow = B.cut;
  if (!EX) { el.innerHTML = `${e && typeof head === 'function' ? head(e) : ''}<p class="note">불러오는 중입니다.</p>`; await exLoad(); }
  B.cut = cutNow;
  const [bf, ho, up, rp, v3] = EX, d = B.d || {}, ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {}, N = (e && e.nums) || {};
  const today = ymd(kst(new Date())), ref = B.cut ? String((e && (e.edition || e.date)) || B.cut).slice(0, 10) : today;
  const lo = ymd(new Date(new Date(ref + 'T12:00:00Z').getTime() - 7 * 864e5));
  // 회사 이름·링크 — 레이더 회사(updates.json seen + 어닝콜 묶음), TOP100 보고서(top100/data/reports.json)
  const RS = new Set([...Object.keys((up || {}).seen || {}), ...((ho || {}).items || []).map(x => x.t), ...((bf || {}).items || []).map(x => x.ticker)]);
  const KO = {}; Object.entries(rp || {}).forEach(([t, v]) => { if (v && v.ko) KO[t] = v.ko; }); ((bf || {}).items || []).forEach(x => { if (x.ko) KO[x.ticker] = x.ko; }); ((ho || {}).items || []).forEach(x => { if (x.ko) KO[x.t] = x.ko; });
  const V3 = new Set(Object.keys((v3 || {}).pages || {}));   // 12/19 실적 레이더 새 틀 하나로(earnings 편지 20261217-2100) — 회사 상세는 /radar/v3/c/<티커>.html, 어닝콜은 #p5
  const K = {n: t => NAME[t] || KO[t] || t, r: t => V3.has(t) ? `/radar/v3/c/${encodeURIComponent(t)}.html` : (RS.has(t) ? `/radar/#${encodeURIComponent(t)}` : ''), c: t => V3.has(t) ? `/radar/v3/c/${encodeURIComponent(t)}.html#p5` : (RS.has(t) ? `/radar/#${encodeURIComponent(t)}/call` : '/radar/v3/#f4'), t: t => rp && rp[t] ? `/top100/#co-${encodeURIComponent(t.toLowerCase())}` : ''};
  const big = (ec ? ec.rows : []).filter(r => r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9);
  const surpOf = (t, cd) => { const r = big.find(r => r[ix.symbol] === t && r[ix.epsActual] != null && Math.abs(new Date(r[ix.date]) - new Date(cd)) <= 4 * 864e5); if (!r) return null;
    const ag = (ix.surp_agree != null && r[ix.surp_agree]) || [null, null];
    return {r, eps: surpCell(surp(r[ix.epsActual], r[ix.epsEstimate]), ix.eps_surp2 != null ? r[ix.eps_surp2] : null, ag[0]), rev: surpCell(surp(r[ix.revenueActual], r[ix.revenueEstimate]), ix.rev_surp2 != null ? r[ix.rev_surp2] : null, ag[1])}; };
  const cards = earnCards(bf, ho, lo, ref);
  const card = o => { const s = surpOf(o.t, o.cd);
    return `<article class="ea-c"><header><a href="${K.r(o.t) || '/radar/v3/#f4'}"><b>${esc(o.ko || K.n(o.t))}</b></a><small>${esc(o.t)} · ${esc(o.period || '')} · 미국 ${esc(sdate(o.cd))}</small>${o.tag ? `<span class="tag">${esc(o.tag)}</span>` : ''}</header>
      ${s ? `<p class="sp num">예상 대비 EPS ${s.eps} · 매출 ${s.rev}</p>` : ''}${o.line ? `<p class="ln" data-g>${esc(o.line)}</p>` : ''}
      <ul>${o.lines.slice(0, 3).map(l => `<li data-g>${esc(l)}</li>`).join('')}</ul>
      ${o.lines.length > 3 || o.re ? `<details class="dk-why"><summary>더 보기</summary><div>${o.lines.length > 3 ? `<ul>${o.lines.slice(3).map(l => `<li data-g>${esc(l)}</li>`).join('')}</ul>` : ''}${o.re ? `<p class="lk">발표 뒤 주가 반응 · ${o.re.read ? esc(o.re.read) + (fin(o.re.d1) ? ` (다음 날 ${pct(o.re.d1, 1)})` : '') : `다음 날 ${pct(o.re.d1, 1)}${o.re.session ? '' : ' (발표 시각 몰라 장 마감 뒤로 셈)'}`}</p>` : ''}</div></details>` : ''}
      <p class="lks"><a href="${K.c(o.t)}">어닝콜 풀이 ›</a>${K.t(o.t) ? ` <a href="${K.t(o.t)}">TOP100 기업 분석 ›</a>` : ''}</p></article>`; };
  // ③ 들어온 실적 — 한국 시각 도착일 기준 최근 7일(분석 카드에 있는 회사는 카드에)
  const got = big.filter(r => { const a = arriveKR(r[ix.date], r[ix.hour]); return r[ix.epsActual] != null && a > lo && a <= ref; })
    .sort((a, b) => arriveKR(b[ix.date], b[ix.hour]).localeCompare(arriveKR(a[ix.date], a[ix.hour])) || (b[ix.revenueEstimate] || 0) - (a[ix.revenueEstimate] || 0));
  const gotRow = r => { const t = r[ix.symbol], ag = (ix.surp_agree != null && r[ix.surp_agree]) || [null, null];
    return `<tr><th><a href="${K.r(t) || '/radar/v3/#f1'}"><b>${esc(t)}</b> <small>${esc(K.n(t) !== t ? K.n(t) : '')}</small></a></th><td>${esc(usWhen(r[ix.date], r[ix.hour]))}</td><td class="num">${surpCell(surp(r[ix.epsActual], r[ix.epsEstimate]), ix.eps_surp2 != null ? r[ix.eps_surp2] : null, ag[0])}</td><td class="num">${surpCell(surp(r[ix.revenueActual], r[ix.revenueEstimate]), ix.rev_surp2 != null ? r[ix.rev_surp2] : null, ag[1])}</td></tr>`; };
  // ③' 12/12 15:54 2차 수정(석스님 6): '그 밖에 들어온 실적' 자리 → 어닝 서프라이즈(왼쪽·빨강) | 어닝 미스(오른쪽·회색) 2단.
  // 이번 시즌 누적 = 자료(earnings_cal.json)에 있는 큰 회사 발표 전부(판 기준일까지, 위 분석 카드 회사도 넣음), 미국 발표일의 달로 묶음.
  // 값은 표·카드와 같은 규칙(surpCell): 두 집계 부호가 같으면 절댓값이 작은 쪽, 엇갈리면 어느 쪽에도 넣지 않고 아래 줄에 센다. ±3% 안은 아래 '예상 수준 n곳'.
  // 누적 장부(earnings_season.json, 넉 달)를 같은 열 순서로 바꿔 합침 — 같은 회사·같은 날은 earnings_cal 줄(두 번째 집계 칸 있음) 먼저
  const ES = (B.d || {}).es, esSeen = new Set(big.map(r => r[ix.symbol] + '|' + r[ix.date]));
  const esRows = ES && ES.cols && ES.rows ? ES.rows.map(r0 => { const o = {}; ES.cols.forEach((c, i) => o[c] = r0[i]); const r = []; Object.entries(ix).forEach(([c, i]) => r[i] = c in o ? o[c] : null); return r; })
    .filter(r => (r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9) && !esSeen.has(r[ix.symbol] + '|' + r[ix.date])) : [];
  const seas = big.concat(esRows).filter(r => r[ix.epsActual] != null && arriveKR(r[ix.date], r[ix.hour]) <= ref).map(r => {
    const v = surp(r[ix.epsActual], r[ix.epsEstimate]), v2 = ix.eps_surp2 != null ? r[ix.eps_surp2] : null, ag = ((ix.surp_agree != null && r[ix.surp_agree]) || [null])[0];
    return {t: r[ix.symbol], d: r[ix.date], ag, x: ag === true && v2 != null && v != null && Math.abs(v2) < Math.abs(v) ? v2 : v}; });
  const SP = seas.filter(o => o.ag !== false && o.x != null && o.x >= SURP_MIN), MS = seas.filter(o => o.ag !== false && o.x != null && o.x <= -SURP_MIN);
  const MID = seas.filter(o => o.ag !== false && o.x != null && Math.abs(o.x) < SURP_MIN), MIX = seas.filter(o => o.ag === false);
  const monthCol = (arr, c) => { if (!arr.length) return '<p class="no">아직 없음</p>';
    const by = {}; arr.forEach(o => (by[o.d.slice(0, 7)] = by[o.d.slice(0, 7)] || []).push(o));
    return Object.keys(by).sort().reverse().map(m => `<h4>${+m.slice(5)}월 발표 <small>${by[m].length}곳</small></h4><p class="ea-sl">${by[m].sort((p, q) => Math.abs(q.x) - Math.abs(p.x)).map(o => `<a class="${c}" href="${K.r(o.t) || '/radar/v3/#f1'}" title="${esc(K.n(o.t))} · 미국 ${esc(sdate(o.d))} · EPS 예상 대비"><b>${esc(o.t)}</b> <span class="num">${pct(o.x, 1)}</span></a>`).join('')}</p>`).join(''); };
  const tks = arr => arr.map(o => esc(o.t)).join(' ');
  const seasHtml = `<section class="ea-got ea-sm" aria-label="이번 시즌 서프라이즈와 미스"><h2 class="dk-h">이번 시즌 실적 <small>시총 큰 회사 · EPS 예상 대비 · ±${SURP_MIN}% 밖만 · 미국 발표일의 달</small></h2>
    <div class="ea-sm2"><div class="sp"><h3>▲ 어닝 서프라이즈 <small>${SP.length}곳</small></h3><div class="sc">${monthCol(SP, 'sp')}</div></div>
      <div class="ms"><h3>▼ 어닝 미스 <small>${MS.length}곳</small></h3><div class="sc">${monthCol(MS, 'ms')}</div></div></div>
    <div class="ea-mid" data-textfit="off"><p>${MID.length ? `예상 수준(±${SURP_MIN}% 안) <b>${MID.length}곳</b> <small>${tks(MID)}</small>` : `예상 수준(±${SURP_MIN}% 안) 없음`}${MIX.length ? ` · 집계 엇갈림 <b>${MIX.length}곳</b> <small>${tks(MIX)}</small>` : ''}${seas.length ? ` · 자료 첫 발표 미국 ${esc(sdate(seas.map(o => o.d).sort()[0]))}` : ''}</p>
    ${got.length ? `<details class="dk-why ea-7"><summary>최근 7일 들어온 실적 표(매출 포함)</summary><div><table class="ea-t" data-textfit="off"><thead><tr><th>회사</th><th>발표</th><th>EPS</th><th>매출</th></tr></thead><tbody>${got.map(gotRow).join('')}</tbody></table><p>${SURP_NOTE}</p></div></details>` : `<details class="dk-why ea-7"><summary>예상치는 어디서</summary><div><p>${SURP_NOTE}</p></div></details>`}</div></section>`;
  /* 12/22 19:06 석스님: 시안의 세 칸 — 다가오는 발표(날짜마다) · 예상과 얼마나 달랐나(막대) · 경영진이 한 말(회사 고르기). S&P 500 회사만 */
  const [, , , , , ah, im, spx, tix] = EX, FR = window.BRIEF_FRONT, SPS = new Set((im || {}).sp500 || []);
  ((spx || {}).changes || []).filter(c => c.date >= ((im || {}).sp500_asof || '')).forEach(c => { c.in.forEach(t => SPS.add(t)); c.out.forEach(t => SPS.delete(t)); });
  const inS = t => !SPS.size || SPS.has(t), TAN = Object.fromEntries(((tix || {}).rows || []).map(r => [r[0], r[1]])), SH = {BLK: '블랙록', C: '씨티그룹', JPM: 'JP모건', MS: '모건스탠리', BAC: '뱅크오브아메리카', GIS: '제너럴 밀스', NTAP: '넷앱', FDS: '팩트셋', CTAS: '신타스', NDSN: '노드슨', DRI: '다든 레스토랑', CPRT: '코파트', CIEN: '시에나', HRL: '호멜'};
  const nm = t => SH[t] || NAME[t] || TAN[t] || KO[t] || t, lk = t => `<a href="${K.r(t) || '/radar/v3/#f1'}">${esc(nm(t))}</a>`;
  const ax = ah ? Object.fromEntries(ah.cols.map((c, i) => [c, i])) : {}, up2 = {}, put = (us, h, t, rv) => { const day = arriveKR(us, h); if (day < ref || !inS(t)) return; const g = up2[day] = up2[day] || []; if (!g.some(x => x[0] === t)) g.push([t, rv || 0, h]); };
  (ec ? ec.rows : []).forEach(r => put(r[ix.date], r[ix.hour], r[ix.symbol], r[ix.revenueEstimate])); if (ref >= today) ((ah || {}).rows || []).forEach(r => put(r[ax.date], r[ax.hour], r[ax.symbol], r[ax.revenueEstimate]));
  const dys = Object.entries(up2).map(([d0, a]) => [d0, a.sort((p, q) => q[1] - p[1])]).filter(([, a]) => a.some(x => x[1] > 1e9)).sort((a, b) => a[0] < b[0] ? -1 : 1).slice(0, 13), wk = d0 => '일월화수목금토'[new Date(d0 + 'T12:00:00Z').getUTCDay()];
  // 막대: 최근 넉 달 자료에서 S&P 500 회사의 마지막 발표, 가까운 달부터(적어도 12곳)
  const last = {}; const pool = (ES && ES.rows || []).map(r0 => { const o = {}; ES.cols.forEach((c, i) => o[c] = r0[i]); return o; }).filter(o => o.epsActual != null && inS(o.symbol) && Math.abs(o.epsEstimate || 0) >= .05 && arriveKR(o.date, o.hour) <= ref).map(o => ({t: o.symbol, d: o.date, x: surp(o.epsActual, o.epsEstimate), rv: o.revenueEstimate || 0}));
  seas.filter(o => o.x != null && inS(o.t)).forEach(o => { const q = pool.find(p0 => p0.t === o.t && p0.d === o.d); if (q) { if (o.ag === false) q.x = null; else q.x = o.x; } });
  pool.filter(o => o.x != null).forEach(o => { if (!last[o.t] || last[o.t].d < o.d) last[o.t] = o; });
  let from = ref.slice(0, 8) + '01', got2 = Object.values(last).filter(o => o.d >= from); if (got2.length < 12) { const p0 = new Date(from + 'T12:00:00Z'); p0.setUTCMonth(p0.getUTCMonth() - 1); from = ymd(p0); got2 = Object.values(last).filter(o => o.d >= from); }
  const many = got2.length, show = got2.sort((a, b) => b.rv - a.rv).slice(0, innerHeight < 860 ? 22 : 28).sort((a, b) => b.x - a.x), good = got2.filter(o => o.x > 0).length, mth = `${+from.slice(5, 7)}월${from.slice(0, 7) < ref.slice(0, 7) ? '부터' : '에'}`;
  // 어닝콜: 최근 7일 것이 없어도 그 앞의 S&P 500 회사 것을 이어서 고를 수 있다
  const cs = earnCards(bf, ho, '2000-01-01', ref).filter(o => inS(o.t)).slice(0, 7); let cur = 0;
  const callHtml = o => { const s0 = surpOf(o.t, o.cd), re = o.re && fin(o.re.d1) ? o.re.d1 : null; return `<p class="m">미국 ${esc(sdate(o.cd))} 설명회, ${esc(o.period || '')}</p><h3>${esc(o.ko || nm(o.t))}${o.tag ? ', ' + esc(o.tag) : ''}</h3>${s0 ? `<p class="sp num">예상과 견주면 순이익 ${s0.eps}, 매출 ${s0.rev}</p>` : ''}<ol>${(o.lines.length > 2 || !o.line ? o.lines : [o.line].concat(o.lines)).slice(0, 6).map((l, i) => `<li${i > 2 ? ' class="opt"' : ''}>${esc(l)}</li>`).join('')}</ol>${re == null ? '' : `<p class="re">발표 다음 날 주가 <span class="${cls(re)}">${pct(re, 1)}</span></p>`}<p class="ne-lk"><a href="${K.c(o.t)}">어닝콜 풀이</a>${K.t(o.t) ? `<a href="${K.t(o.t)}">기업 분석</a>` : ''}</p>`; };
  const d1 = dys[0], ttl = d1 ? (d1[0] === ref ? `오늘은 ${FR.josa(nm(d1[1][0][0]), '이', '가')} 실적을 냅니다` : `다음은 ${+d1[0].slice(5, 7)}월 ${+d1[0].slice(8)}일 ${nm(d1[1][0][0])}입니다`) : '다가오는 발표';
  el.innerHTML = `${e && typeof head === 'function' ? head(e) : ''}<div class="ne">
    <section aria-label="다가오는 발표"><h2 data-textfit="off">${esc(ttl)}</h2><p class="sb">S&amp;P 500 회사, 매출이 큰 순서. 한국 날짜이고 바뀔 수 있습니다.</p>${dys.length ? `<ul class="ne-d" data-textfit="off">${dys.map(([d0, a]) => `<li><b>${+d0.slice(5, 7)}/${+d0.slice(8)}<small>${wk(d0)}</small></b><span>${a.slice(0, 4).map(x => lk(x[0])).join(', ')}${a.length > 4 ? ` <span class="m">외 ${a.length - 4}곳</span>` : ''}</span></li>`).join('')}</ul>` : '<p class="note">날짜가 잡힌 큰 발표가 없습니다.</p>'}<p class="ne-lk"><a href="/radar/v3/#f1">발표 일정 전체</a><a href="/radar/">실적 레이더</a></p></section>
    <section aria-label="예상과 얼마나 달랐나"><h2 data-textfit="off">${mth} 낸 ${many}곳 가운데 ${good}곳이 예상을 넘었습니다</h2><p class="sb">주당순이익이 예상과 다른 정도. ${many > show.length ? `매출이 큰 ${show.length}곳, ` : ''}막대는 30%까지.</p>${show.length ? FR.ch('ne-b', '주당순이익이 예상과 다른 정도') : '<p class="note">이 기간에 나온 실적이 없습니다.</p>'}</section>
    <section aria-label="경영진이 한 말"><h2 data-textfit="off">경영진이 직접 한 말</h2>${cs.length ? `<div class="ne-p" role="group">${cs.map((o, i) => `<button type="button" data-c="${i}" aria-pressed="${!i}">${esc(o.ko || nm(o.t))}</button>`).join('')}</div><div class="ne-c" aria-live="polite"></div>` : '<p class="note">정리된 어닝콜이 아직 없습니다.</p>'}</section></div>`;
  if (show.length) el.querySelector('.ne-b').style.setProperty('--n', show.length);
  if (show.length) FR.plot(el.querySelector('.ne-b'), FR.bars(show.map(o => [nm(o.t), o.x]), {cap: 30, name: 122}));
  const box = el.querySelector('.ne-c'), pickC = i => { cur = i; box.innerHTML = callHtml(cs[i]); FR.glue(box); el.querySelectorAll('[data-c]').forEach((b, k) => b.setAttribute('aria-pressed', k === i)); if (typeof gloss === 'function') gloss(box); refit(); };
  const refit = FR.ask(() => { if (box && box.isConnected && innerWidth >= 1100) FR.fit(box, 17.5); });
  if (box) { el.querySelectorAll('[data-c]').forEach(b => b.onclick = () => pickC(+b.dataset.c)); pickC(0); new ResizeObserver(refit).observe(box); }
  B.bind(el); if (typeof gloss === 'function') gloss(el);
};
window.BRIEF_BOARDS = B;
})();
