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
]).then(([s, lat, c, o, ev, mb, sec, mt, ec, w, sx, ts, cix]) => (B.d = {s, lat, c, o, ev, mb, sec, mt, ec, w, sx: pxSeries(sx), ts, cix, p: {}}));
// 한국 칸(Desk 시장 탭)만 쓰는 가격 파일 — Desk를 열 때만 받고, 받은 것만 남긴다(실패하면 다음에 다시 — 두 번째 시각 12/11)
B.loadKR = () => Promise.all(['FX_USDKRW', '005930', '000660'].map(async k => { const P0 = (B.d || {}).p; if (!P0 || P0[k]) return;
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
B.cal = (look) => { look = look || {};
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
      <div class="big"><p class="k">앞으로 20거래일 안에 S&amp;P 500이 5% 넘게 빠진 확률(과거 같은 구간)</p>
        <p class="v"><b class="num">${fmt(st.dd5, 0)}%</b> <span>평소 ${fmt(base.dd5, 0)}% · <em>${lv[0]}</em></span></p>
        <p class="s num">이 구간 표본 ${fmt(st.n, 0)}주(전체 ${fmt(base.n, 0)}주, ${esc((S.from || '').slice(0, 4))}~${esc((S.to || '').slice(0, 4))}) · 20거래일 관측 창이 서로 겹쳐 독립 사건 수는 이보다 적다</p>
        <p class="s num">그때 평균 최대 낙폭 ${fmt(st.dd_avg, 1)}% · 20일 뒤 오른 비율 ${fmt(st.up20, 0)}%</p></div>
      <div class="bars" aria-label="구간별 급락 확률">${RISK_ORDER.map(k => { const x = S.top[k] || {}; return `<div class="${k === band ? 'on' : ''}"><span class="n">${k}</span><span class="tr"><i style="width:${(x.dd5 || 0) / mx * 100}%"></i></span><b class="num">${fmt(x.dd5, 0)}%</b></div>`; }).join('')}<div class="base"><span class="n">평소</span><span class="tr"><i style="width:${base.dd5 / mx * 100}%"></i></span><b class="num">${fmt(base.dd5, 0)}%</b></div></div>
      <div class="why"><p class="lab">지금 켜진 신호 · 점수 ${fmt(t.top_score, 0)}/100</p><div class="its">${Object.entries(TI).sort((a, b) => b[1] - a[1]).map(([k, v]) => `<span class="${v > 0 ? 'on' : ''}">${esc(k)} <b class="num">${fmt(v, 0)}</b></span>`).join('')}</div>
        <p class="f num">${F['분산일(25일, SPY·QQQ 중 많은 쪽)'] != null ? `분산일 25일 중 ${fmt(F['분산일(25일, SPY·QQQ 중 많은 쪽)'], 0)}번 · ` : ''}${F['50일선 위 종목%'] != null ? `50일선 위 종목 ${fmt(F['50일선 위 종목%'], 0)}% · ` : ''}${F['방어−공격 섹터 20일%'] != null ? `방어−공격 섹터 20일 ${pct(F['방어−공격 섹터 20일%'], 1)} · ` : ''}SPY 50일선 ${F['SPY 50일선 위'] ? '위' : '아래'} · 바닥 신호 ${fmt(t.bottom_score, 0)}(${esc(t.bottom_band || '')})</p></div>
      <details class="bf-how" style="margin-top:8px;font-size:13.5px;line-height:1.7;color:var(--ink2)"><summary style="cursor:pointer;font-weight:800">어떻게 읽나</summary><p style="margin:6px 0 0">'심각'이 맨 위 단계라 확률은 ${fmt(mx, 0)}%가 최고다(점수만 ${fmt(t.top_score, 0)}/100에서 오르내림). 이 점수는 <b>오를지 내릴지는 맞히지 못한다</b>(20일 뒤 오른 비율이 어느 구간이든 61~74%). 대신 <b>크게 빠질 확률</b>은 가른다 — 정상·주의·경계는 평소와 비슷하고, 위험·심각에서 두세 배로 뛴다. 그래서 불은 위험·심각에서만 켜진다. 검증: ${esc((S.from || '').slice(0, 4))}~${esc((S.to || '').slice(0, 4))}년 주 1회 ${fmt(base.n, 0)}번(Picker 엔진).</p></details>
      <p class="bf-so">${['위험', '심각'].includes(band) ? `방향은 모른다 · 크게 빠질 확률만 평소의 ${fmt(r, 1)}배 → 빚·추격 매수 줄이고, 나눠 사기` : '급락 확률 평소 수준 → 이것만으로 비중을 바꿀 까닭은 적다'}</p>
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
B.chartOpen = (title, pts, def, th, note) => {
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
B.chart = (k, th) => { const def = SER[k]; if (!def) return; const a = ser(k).slice(); const lv = lastOf(k, a);
  if (a.length && lv != null && Math.abs(lv - a[a.length - 1][1]) > 1e-9) a[a.length - 1] = [a[a.length - 1][0], lv];
  B.chartOpen(def.label, a, def, th, `자료 풀(풍향계 계열·원자재 계열) · 기준일 ${asofOf(k, a)}`); };
// 누를 수 있는 칸: data-ch="계열"(+ data-th-op·data-th-v·data-th-by) 또는 data-odds·data-sec
B.bind = root => {
  root.querySelectorAll('[data-ch]').forEach(el => { el.classList.add('clk'); el.setAttribute('tabindex', '0'); el.setAttribute('role', 'button');
    const go = () => B.chart(el.dataset.ch, el.dataset.thV ? {op: el.dataset.thOp, value: +el.dataset.thV, by: el.dataset.thBy} : null);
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

/* ---------- Desk 탭 — 세부 탭 3: 시장(지수·금리·원자재·사건 확률) · 업종·실적 · Active ETF (12/8 12:25 석스님) ---------- */
const DESK_TABS = [['market', '시장'], ['sector', '실적'], ['etf', 'Active ETF']];   // 12/8 21:19 업종 흐름은 Brief 산업 풍향계에 있어 뺌 — 주소 #desk/sector는 그대로
const DESK_OLD = {odds: 'market', earn: 'sector'};   // 옛 주소 #desk/odds·#desk/earn
/* 다가오는 발표 달력 — 이번 주·다음 주 월~금 칸, 한국 시각 기준 날짜(장 뒤 발표는 다음 날 아침) */
function earnCal(rows, ix) {
  const now = kst(new Date()), dow = now.getUTCDay(), mon = new Date(now.getTime() - ((dow + 6) % 7) * 864e5);
  const days = []; for (let w = 0; w < 2; w++) for (let i = 0; i < 5; i++) days.push(ymd(new Date(mon.getTime() + (w * 7 + i) * 864e5)));
  const today = ymd(now), by = {};
  rows.forEach(r => { const us = r[ix.date], h = r[ix.hour]; let day = us, tm = '';
    if (h === 'amc') { day = ymd(new Date(new Date(us + 'T12:00:00Z').getTime() + 864e5)); tm = '아침'; } else if (h === 'bmo') tm = '밤';
    const dd = new Date(day + 'T12:00:00Z').getUTCDay(); if (dd === 6) day = ymd(new Date(new Date(day + 'T12:00:00Z').getTime() + 2 * 864e5)); else if (dd === 0) day = ymd(new Date(new Date(day + 'T12:00:00Z').getTime() + 864e5));
    (by[day] = by[day] || []).push({sym: r[ix.symbol], tm, done: r[ix.epsActual] != null, big: !!r[ix.top100]}); });
  const cell = (dd, wk) => { const L = (by[dd] || []).sort((a, b) => (a.tm === '아침' ? 0 : 1) - (b.tm === '아침' ? 0 : 1) || b.big - a.big), d0 = new Date(dd + 'T12:00:00');
    return `<div class="dc ${dd === today ? 'tdy' : ''} ${dd < today ? 'past' : ''} ${L.length ? '' : 'emp'}"><p class="dh"><b>${d0.getMonth() + 1}/${d0.getDate()}</b> ${'일월화수목금토'[d0.getDay()]}${dd === today ? ' <i>오늘</i>' : ''}</p>
      ${L.map(x => `<span class="ev ${x.done ? 'done' : ''} ${x.big ? 'big' : ''}" title="${esc(NAME[x.sym] || x.sym)}${x.tm ? ' · 한국 ' + x.tm : ''}${x.done ? ' · 발표 끝' : ''}"><b>${esc(x.sym)}</b>${NAME[x.sym] ? `<small>${esc(NAME[x.sym])}</small>` : ''}${x.tm ? `<em>${x.tm}</em>` : ''}</span>`).join('')}</div>`; };
  return `<div class="bf-ecal"><p class="wk">이번 주</p><div class="row">${days.slice(0, 5).map(cell).join('')}</div><p class="wk">다음 주</p><div class="row">${days.slice(5).map(cell).join('')}</div></div>
    <p class="note">한국 시각 기준 날짜 — 미국 장 뒤 발표는 다음 날 <b>아침</b>, 장 전 발표는 그날 <b>밤</b>. 굵은 테두리 = TOP100, 흐린 칸 = 발표 끝. 회사를 누르면 이름.</p>`;
}
// 12/9 석스님 27번: 사건 확률은 시장이 가장 중요하게 보는 서로 다른 5건만 — 거래대금(24시간) 순, 같은 사건 다른 날짜·같은 회의 여러 결과는 하나로, 주제(kind)가 겹치면 다음 순번으로 미룸
function oddsTop5(qs) {
  const fam = q => { const k = (q.kalshi || {}).event, sl = (q.poly || {}).slug; return k ? String(k).split('-')[0] : sl ? String(sl).replace(/-?\d{6,}$/, '').replace(/-(in|by|before|on)-.*$/, '').replace(/-20\d{2}$/, '') : q.id; };
  const vol = q => +q.vol24 || ((+(q.kalshi || {}).vol24 || 0) + (+(q.poly || {}).vol24 || 0));
  const seen = new Set(), L = qs.slice().sort((a, b) => vol(b) - vol(a)).filter(q => { const f = fam(q); if (seen.has(f)) return false; seen.add(f); return true; });
  const kinds = new Set(), pick = [];
  L.forEach(q => { if (pick.length < 5 && (!q.kind || !kinds.has(q.kind))) { pick.push(q); if (q.kind) kinds.add(q.kind); } });
  L.forEach(q => { if (pick.length < 5 && !pick.includes(q)) pick.push(q); });
  return pick;
}
// 12/12 12:31 석스님: 위 '미국 증시 현황'(풍향계 현황판)에 S&P·나스닥 종합·다우·VIX·달러·10년물이 이미 있으니 아래에서 지수·금리·달러 칸은 뺀다(같은 숫자 두 번 금지).
// 위 칸의 나스닥100 자리엔 필라델피아 반도체(B.soxMini — wind.js tidy가 끼움), 한국은 아래 칸에 두니 위 코스피는 뺀다.
const GROUPS = [['한국', ['kospi', 'usdkrw', 'sec', 'skh']], ['원자재', ['wti', 'brent', 'natgas', 'gold', 'silver', 'copper']]];
// 현황판 작은 칸 모양 그대로(풍향계 assets/app.js indexCards mini) — 나스닥100 자리에 끼우는 필라델피아 반도체
B.soxMini = () => { const a = serL('sox'), def = SER.sox; if (!a.length) return '';
  const c = chgOf(a, def), v = lastOf('sox', a);
  return `<div class="card mini bf-soxm" data-ch="sox" title="${esc(def.label)} · 기준일 ${esc(asofOf('sox', a))} · 누르면 큰 차트"><span class="nm">${esc(a.etf ? '반도체(SOXX)' : '필라델피아 반도체')}</span><span class="v num">${nf(v, def)} <small class="${c == null ? 'flat' : c > 0 ? 'up' : c < 0 ? 'down' : 'flat'}">${chgTxt(c, def) || '–'}</small></span>${tileSpark(a, c == null ? '' : c >= 0 ? 'u' : 'd')}</div>`; };
B.desk = (e, sub) => {
  const d = B.d || {}, N = (e && e.nums) || {}; B.N = N; const R = ((e && e.desk) || {}).reads || ((e && e.front) || {}).desk_reads || {};
  const card = k => { const a = serL(k), def = SER[k]; if (!a.length) return '';
    const c1 = chgOf(a, def), c5 = chgOf(a, def, 5), c6 = a.length > 126 ? chgOf(a, def, 126) : null;
    return `<article class="bf-mc" data-ch="${k}"><p class="n">${esc(def.label)} <small>${esc(sdate(asofOf(k, a)))}</small><span class="go">차트 ›</span></p><p class="v num">${nf(lastOf(k, a), def)} <em class="${cls(c1)}">${chgTxt(c1, def)}</em></p>
      <p class="s num">1주 ${chgTxt(c5, def)}${c6 != null ? ` · 6개월 ${chgTxt(c6, def)}` : ''}</p>${spark(a)}${R[k] ? `<p class="r" data-g>${fillNums(R[k], N)}</p>` : ''}</article>`; };
  const market = GROUPS.map(([g, ks]) => { const h = ks.map(card).join(''); return h ? `<h2 class="sec">${g}</h2><div class="bf-mcs">${h}</div>` : ''; }).join('')
    + `<p class="note">S&amp;P 500·나스닥 종합·다우·필라델피아 반도체·VIX·달러·미 10년물은 위 현황판에, 한국·원자재는 이 아래에 한 번씩만 싣는다. 하이일드 스프레드·유동성·심리 지표와 그 점수는 <a href="#flow">Flow</a>·<a href="#brief">Brief</a> 풍향계. 카드를 누르면 3개월~전체 차트.</p>`;
  const oq = oddsTop5((d.o || {}).questions || []).map(q => { const isP = q.unit === '확률', v = isP ? q.now * 100 : q.now, hasH = d.ev && d.ev.history && d.ev.history[q.id];
    return `<li ${hasH ? `data-odds="${esc(q.id)}" data-q="${esc(q.q.replace(/\s*\([A-Z0-9-]+\)\s*$/, '').replace(/\s—.*$/, ''))}"` : ''}><span>${esc(q.q.replace(/\s*\([A-Z0-9-]+\)\s*$/, ''))}</span><b class="num">${isP ? fmt(v, 0) + '%' : fmt(v, 2) + (q.unit || '')}</b>${q.chg_1d_pp != null && isP ? `<small class="num ${cls(q.chg_1d_pp)}">하루 ${q.chg_1d_pp > 0 ? '+' : ''}${fmt(q.chg_1d_pp, 1)}%p</small>` : ''}${hasH ? '<span class="go">차트 ›</span>' : ''}</li>`; }).join('');
  const odds = oq ? `${R.odds ? `<p class="bf-read" data-g>${fillNums(R.odds, N)}</p>` : ''}<ul class="bf-odds">${oq}</ul><p class="note">예측시장(칼시·폴리마켓) · ${esc(((d.o || {}).updated) || '')} · 점수에 쓰지 않음. 기록이 있는 질문은 눌러서 추이.</p>` : '<p class="note">사건 확률 자료를 읽지 못했다.</p>';
  const ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {}, today = ymd(kst(new Date()));
  const big = (ec ? ec.rows : []).filter(r => r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9), rec = B.earnRecent();
  // 들어온 실적 — 최근 7일, 한국 시각 도착일 기준, 간단히(예상 대비만). 어닝콜 해석이 들어오면 아래 '어닝콜 핵심'에.
  const arrive = r => { const us = r[ix.date]; return r[ix.hour] === 'amc' ? ymd(new Date(new Date(us + 'T12:00:00Z').getTime() + 864e5)) : us; };
  const wk = ymd(new Date(kst(new Date()).getTime() - 7 * 864e5));
  const got = big.filter(r => r[ix.epsActual] != null && arrive(r) >= wk && arrive(r) <= today).sort((a, b) => arrive(b).localeCompare(arrive(a)) || (b[ix.revenueEstimate] || 0) - (a[ix.revenueEstimate] || 0));
  const gotRow = r => { const a = surp(r[ix.epsActual], r[ix.epsEstimate]), b = surp(r[ix.revenueActual], r[ix.revenueEstimate]), dd = arrive(r), ag = (ix.surp_agree != null && r[ix.surp_agree]) || [null, null];
    return `<li data-tk="${esc(r[ix.symbol])}"><b class="tk">${esc(r[ix.symbol])}</b><span class="nm">${esc(NAME[r[ix.symbol]] || '')}</span><span class="dd">${esc(usWhen(r[ix.date], r[ix.hour]))}</span>
      <span class="num">EPS ${surpCell(a, ix.eps_surp2 != null ? r[ix.eps_surp2] : null, ag[0])}</span><span class="num">매출 ${surpCell(b, ix.rev_surp2 != null ? r[ix.rev_surp2] : null, ag[1])}</span></li>`; };
  const earn = `<h2 class="sec">들어온 실적 <small>최근 7일 · 예상 대비</small></h2>${got.length ? `<ul class="bf-got">${got.map(gotRow).join('')}</ul><p class="note">${SURP_NOTE}</p>` : '<p class="note">최근 7일 들어온 큰 회사 실적이 없다.</p>'}
    <h2 class="sec">어닝콜 핵심</h2><div class="bf-calls"><p class="note">불러오는 중…</p></div>
    <h2 class="sec">다가오는 발표</h2>${earnCal(big, ix)}`;
  const cur = DESK_TABS.some(t => t[0] === sub) ? sub : DESK_OLD[sub] || 'market';
  return `<div class="bf-chips bf-dtabs" role="tablist">${DESK_TABS.map(([k, n]) => `<button role="tab" data-dt="${k}" aria-pressed="${k === cur}">${n}</button>`).join('')}</div>
    <div class="bf-pane" data-pane="market" ${cur === 'market' ? '' : 'hidden'}><h2 class="sec">미국 증시 현황 <small>풍향계가 정리한 어제 미국 증시 — 지수·금리·달러·원자재·오른 종목과 내린 종목</small></h2><div class="bf-wslot" data-wt="board"></div>${market}<h2 class="sec">사건 확률 <small>예측시장이 매긴 가능성 · 거래대금이 큰 서로 다른 5건</small></h2>${odds}</div>
    <div class="bf-pane" data-pane="sector" ${cur === 'sector' ? '' : 'hidden'}>${earn}</div>`;
};
/* 어닝콜 핵심 — 실적 레이더가 콜을 정리한 공개본(radar/briefs.json). 회사마다 핵심 3줄, 나머지는 접음 */
B.calls = async root => {
  const box = root.querySelector('.bf-calls'); if (!box) return;
  let R = null; try { R = await get('../radar/briefs.json'); } catch (e) {}
  const cut = '2026-12-01';   // 12/8 21:26 석스님: 12월 발표분부터 모은다(1월 시즌에 많아짐) — 너무 많아지면 그때 기간을 줄인다
  const L = ((R || {}).items || []).filter(x => (x.lines || []).length && String(x.call_date || '') >= cut).sort((a, b) => String(b.call_date).localeCompare(String(a.call_date)));
  if (!L.length) { box.innerHTML = '<p class="note">12월 들어 정리된 어닝콜이 아직 없다.</p>'; return; }
  box.innerHTML = L.map(x => `<article class="bf-call" data-g><header><b>${esc(x.ko || x.ticker)}</b><small>${esc(x.ticker)} · ${esc(x.period || '')} · ${esc(sdate(x.call_date))}</small>${x.tag ? `<span class="tag">${esc(x.tag)}</span>` : ''}</header>
    <ul>${x.lines.slice(0, 3).map(l => `<li>${esc(l)}</li>`).join('')}</ul>${x.lines.length > 3 ? `<details><summary>더 보기</summary><ul>${x.lines.slice(3).map(l => `<li>${esc(l)}</li>`).join('')}</ul></details>` : ''}</article>`).join('')
    + `<p class="note"><a href="/radar/">실적 레이더</a>에서 전체 해석.</p>`;
  if (typeof gloss === 'function') gloss(box.parentNode);
};
window.BRIEF_BOARDS = B;
})();
