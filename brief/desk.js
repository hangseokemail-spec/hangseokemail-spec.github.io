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
};
// 판에 잠긴 값(numfill — 시세 풀 공식값)이 있으면 마지막 값은 그것을 쓴다(풍향계 계열과 소수 둘째 자리가 어긋나는 일이 있어서 — 12/8 VIX 23.33 vs 23.24)
const LOCKTOK = {vix: 'vix|last', us10y: 'us10y|last', spx: 'spx|last', ndx: 'ndx|last', dxy: 'dxy|last'};
B.N = {};
function lastOf(k, a) { const t = LOCKTOK[k]; if (t) for (const n of Object.values(B.N)) if (n && String(n.tok || '').startsWith(t) && typeof n.v === 'number') return n.v; return a.length ? a[a.length - 1][1] : null; }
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
]).then(([s, lat, c, o, ev, mb, sec, mt, ec, w]) => (B.d = {s, lat, c, o, ev, mb, sec, mt, ec, w}));

// 계열 → [[날짜, 값]…] (빈 값 뺌)
function ser(k) {
  const d = B.d || {}, def = SER[k]; if (!def) return [];
  if (def.src === 's' && d.s) { const col = d.s.cols[def.col] || []; return d.s.dates.map((x, i) => [x, col[i]]).filter(p => p[1] != null && !isNaN(p[1])); }
  if (def.src === 'c' && d.c && d.c.hist) return (d.c.hist[def.col] || []).filter(p => p[1] != null);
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
  const items = TAPE.map(k => { const a = ser(k), def = SER[k]; if (!a.length) return ''; const c = chgOf(a, def);
    return `<span role="listitem" title="${esc(def.label)} · 기준일 ${esc(asofOf(k, a))} · 자료 풀"><i>${esc(def.label)}</i>${nf(lastOf(k, a), def)} <em class="${cls(c)}">${chgTxt(c, def)}</em></span>`; }).filter(Boolean);
  return items.length ? `<div class="bf-tape num" role="list">${items.join('')}</div>` : '';
};

/* ---------- 7일 일정(코드) + 볼 것 한 줄(판의 front.cal_look) ---------- */
B.cal = (look = {}) => {
  const d = B.d || {}, now = kst(new Date()), today = ymd(now), end = ymd(new Date(now.getTime() + 7 * 864e5)), out = [];
  Object.entries((d.ev && d.ev.events) || {}).forEach(([id, e]) => {
    if (!e.close) return; const t = kst(new Date(new Date(e.close).getTime() + 60e3)), day = ymd(t);
    if (day < today || day > end) return;
    out.push({k: day + t.toISOString().slice(11, 16), day, time: t.toISOString().slice(11, 16), what: e.title.replace(/\(.*?\)/, '').trim(), id});
  });
  const ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {};
  (ec ? ec.rows : []).forEach(r => {
    const sym = r[ix.symbol], big = r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9; if (!big) return;
    const us = r[ix.date], h = r[ix.hour]; let day = us, time = '';
    if (h === 'amc') { day = ymd(new Date(new Date(us + 'T12:00:00Z').getTime() + 864e5)); time = '아침'; } else if (h === 'bmo') time = '밤';
    if (day < today || day > end) return;
    out.push({k: day + (h === 'amc' ? '06:00' : h === 'bmo' ? '21:00' : '12:00'), day, time, what: `${NAME[sym] || sym} 실적${h ? ` (미국 ${sdate(us)} ${h === 'amc' ? '장 뒤' : '장 전'})` : ` (미국 ${sdate(us)})`}`, id: sym});
  });
  out.sort((a, b) => a.k < b.k ? -1 : 1);
  if (!out.length) return '';
  return `<h2 class="sec">7일 일정 <small>한국 시각 · 코드가 일정표에서</small></h2><ul class="bf-cal num">${out.map(c => `<li><b>${esc(wdS(c.day))}${c.time ? ' ' + esc(c.time) : ''}</b><span>${esc(c.what)}${look[c.id] ? `<em class="look">${esc(look[c.id])}</em>` : ''}</span></li>`).join('')}</ul>`;
};

/* ---------- 지난 거래일 큰 실적(서프라이즈) ---------- */
B.earnRecent = () => {
  const ec = (B.d || {}).ec; if (!ec) return [];
  const ix = Object.fromEntries(ec.cols.map((c, i) => [c, i]));
  return ec.rows.filter(r => r[ix.epsActual] != null && (r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9)).map(r => ({
    sym: r[ix.symbol], date: r[ix.date], eps: r[ix.epsActual], epsE: r[ix.epsEstimate], rev: r[ix.revenueActual], revE: r[ix.revenueEstimate]}));
};
const surp = (a, e) => a == null || !e ? null : (a / e - 1) * 100 * (e < 0 ? -1 : 1);
B.earnTable = (rows) => rows.length ? `<table class="bf-tbl num"><tr><th>종목</th><th>발표</th><th>EPS 서프라이즈</th><th>매출 서프라이즈</th></tr>${rows.map(r => { const a = surp(r.eps, r.epsE), b = surp(r.rev, r.revE); return `<tr><td><b>${esc(NAME[r.sym] || r.sym)}</b></td><td>${esc(sdate(r.date))}</td><td class="${cls(a)}">${a == null ? '–' : pct(a, 1)}</td><td class="${cls(b)}">${b == null ? '–' : pct(b, 1)}</td></tr>`; }).join('')}</table>` : '';

/* ---------- 바늘 둘(권고 노출 %는 싣지 않음) + 주도주 ---------- */
B.needles = () => {
  const d = B.d || {}, w = d.w, t = (d.mt || {}).turn; if (!w && !t) return '';
  const last = a => Array.isArray(a) ? a[a.length - 1] : a;
  let dir = '';
  if (w) { const sc = last(w.w), p3 = last(w.pct3y), z = (w.zones || []).filter(z => sc >= z.from).pop() || {}, wk = Array.isArray(w.w) && w.w.length > 5 ? w.w[w.w.length - 6] : null;
    dir = `<div class="bf-ndl"><div class="dial">${dial(WIND_SEGS, Math.max(0, Math.min(1, sc / 100)))}</div><p class="t">방향 바늘 <b>${esc(z.name || '')}</b></p><p class="v num">풍향계 ${fmt(sc, 1)}점${wk != null ? ` (1주 전 ${fmt(wk, 1)})` : ''} · 3년 백분위 ${fmt(p3, 0)}</p></div>`; }
  let risk = '';
  if (t) risk = `<div class="bf-ndl"><div class="dial">${dial(RISK_SEGS, Math.max(0, Math.min(1, (t.top_score || 0) / 100)))}</div><p class="t">위험 바늘 <b>꼭지 ${esc(t.top_band || '')}</b></p><p class="v num">꼭지 점수 ${fmt(t.top_score, 0)} · 바닥 점수 ${fmt(t.bottom_score, 0)}(${esc(t.bottom_band || '')}) · 국면 ${esc(t.phase || '')}</p></div>`;
  return `<div class="bf-ndls">${dir}${risk}</div>`;
};
B.leaders = () => {
  const t = ((B.d || {}).mt || {}).turn; if (!t || !(t.leaders || []).length) return '';
  const L = t.leaders, below = L.filter(x => x.below50).length;
  return `<h2 class="sec">주도주 상태 <small>강도 상위 ${L.length}종목 · 50일선 아래 ${below}개 · 코드</small></h2>
    <div class="bf-lead">${L.map(x => { const a = axOf(x.t); return `<span class="${x.below50 ? 'dn' : 'up'}"><b>${esc(x.t)}</b>${a ? `<i class="ax-${a}">${AXK[a]}</i>` : ''}<small>${x.below50 ? '50일선 아래' : '위'}</small></span>`; }).join('')}</div>`;
};

/* ---------- 조건판: 줄마다 지금 값·문턱까지 거리·발동(코드) ---------- */
const OPS = {'>=': (a, b) => a >= b, '<=': (a, b) => a <= b, '>': (a, b) => a > b, '<': (a, b) => a < b};
B.ifthen = (rows, N) => { if (N) B.N = N;
  if (!(rows || []).length) return '';
  return `<h2 class="sec">조건판 <small>만약 ~면 → 본다 · 지금 거리와 발동은 코드가 매일 잰다</small></h2><div class="bf-ift">${rows.map(r => {
    const def = SER[r.series], a = def ? ser(r.series) : [], now = a.length ? lastOf(r.series, a) : null, prev = a.length > 1 ? a[a.length - 2][1] : null;
    const hit = now != null && OPS[r.op] && OPS[r.op](now, r.value);
    const yr = a.slice(-252).map(p => p[1]), rng = yr.length ? Math.max(...yr) - Math.min(...yr) : 0;
    const gap = now == null ? null : r.value - now, gp = gap != null && rng ? Math.abs(gap) / rng * 100 : null;
    const closer = prev != null && now != null ? Math.abs(r.value - now) < Math.abs(r.value - prev) : null;
    const gapTxt = gap == null ? '' : def.kind === 'bp' ? `${fmt(Math.abs(gap) * 100, 0)}bp` : `${fmt(Math.abs(gap), def.dp)}`;
    const st = hit ? '<span class="st hit">발동</span>' : gap == null ? '' : `<span class="st">문턱까지 ${gapTxt}${gp != null ? ` · 1년 폭의 ${fmt(gp, 0)}%` : ''}${closer == null ? '' : closer ? ' · 어제보다 가까워짐' : ' · 어제보다 멀어짐'}</span>`;
    return `<div class="row ${r.kind === 'falsify' ? 'fals' : ''} ${hit ? 'on' : ''}">
      <p class="k">${r.kind === 'falsify' ? '반증 줄' : '지켜볼 줄'}${r.by ? ` · ${esc(sdate(r.by))}까지` : ''}</p>
      <p class="c num"><b>${esc(def ? def.label : r.series)} ${esc(r.op.replace('>=', '≥').replace('<=', '≤'))} ${def ? nf(r.value, def) : esc(r.value)}</b>${now != null ? ` <small>지금 ${nf(now, def)}</small>` : ''}</p>
      ${r.if ? `<p class="if" data-g>${fillNums(r.if, N)}</p>` : ''}
      <p class="then" data-g>→ ${fillNums(r.then || '', N)}</p>${st}</div>`; }).join('')}</div>`;
};

/* ---------- Desk 탭 ---------- */
function spark(a) {
  const p = a.slice(-130).filter((_, i, x) => (x.length - 1 - i) % 5 === 0); if (p.length < 3) return '';
  const v = p.map(x => x[1]), lo = Math.min(...v), hi = Math.max(...v), W = 150, H = 40;
  const pts = v.map((y, i) => `${(i / (v.length - 1) * W).toFixed(1)},${(H - 3 - (hi === lo ? .5 : (y - lo) / (hi - lo)) * (H - 6)).toFixed(1)}`).join(' ');
  return `<svg viewBox="0 0 ${W} ${H}" class="spk" role="img" aria-label="6개월 추이"><polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>`;
}
B.desk = (e) => {
  const d = B.d || {}, N = (e && e.nums) || {}; B.N = N; const R = ((e && e.desk) || {}).reads || ((e && e.front) || {}).desk_reads || {};
  const mac = ['us10y', 'hy', 'vix', 'dxy', 'wti', 'gold', 'spx', 'kospi'].map(k => { const a = ser(k), def = SER[k]; if (!a.length) return '';
    const c1 = chgOf(a, def), c5 = chgOf(a, def, 5), c6 = a.length > 126 ? chgOf(a, def, 126) : null;
    return `<article class="bf-mc"><p class="n">${esc(def.label)} <small>${esc(sdate(asofOf(k, a)))}</small></p><p class="v num">${nf(lastOf(k, a), def)} <em class="${cls(c1)}">${chgTxt(c1, def)}</em></p>
      <p class="s num">1주 ${chgTxt(c5, def)}${c6 != null ? ` · 6개월 ${chgTxt(c6, def)}` : ''}</p>${spark(a)}${R[k] ? `<p class="r" data-g>${fillNums(R[k], N)}</p>` : ''}</article>`; }).join('');
  const mb = ((d.mb || {}).cards || []).slice(0, 6).map(c => `<li><b>${esc(c.name)}</b><span class="num">${fmt(c.value, Math.abs(c.value) < 10 ? 2 : 1)}${c.unit === '%' ? '%' : ''} <small>3년 위치 ${fmt(c.pos_3y, 0)}</small></span><p>${esc(c.read || '')}</p></li>`).join('');
  const oq = ((d.o || {}).questions || []).slice(0, 8).map(q => { const isP = q.unit === '확률', v = isP ? q.now * 100 : q.now;
    return `<li><span>${esc(q.q.replace(/\s*\([A-Z0-9-]+\)\s*$/, ''))}</span><b class="num">${isP ? fmt(v, 0) + '%' : fmt(v, 2) + (q.unit || '')}</b>${q.chg_1d_pp != null && isP ? `<small class="num ${cls(q.chg_1d_pp)}">하루 ${q.chg_1d_pp > 0 ? '+' : ''}${fmt(q.chg_1d_pp, 1)}%p</small>` : ''}</li>`; }).join('');
  const sec = ((d.sec || {}).list || []).map(s => `<tr><td>${esc(s.s)}</td><td class="${cls(s.d1)}">${pct(s.d1, 1)}</td><td class="${cls(s.w1)}">${pct(s.w1, 1)}</td><td class="${cls(s.m1)}">${pct(s.m1, 1)}</td><td>${s.above200 ? '위' : '<span class="down">아래</span>'}</td></tr>`).join('');
  const ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {}, today = ymd(kst(new Date()));
  const up = (ec ? ec.rows : []).filter(r => r[ix.date] >= today && (r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9)).slice(0, 10);
  const rec = B.earnRecent();
  return `<p class="dateline"><b>Desk</b> · 숫자판 — 모두 코드가 자료 풀에서 그린다. 한 줄 읽기만 판에서 온다</p>
    ${mac ? `<h2 class="sec">매크로와 시장 <small>지금 값 · 하루·1주·6개월 · 6개월 선</small></h2><div class="bf-mcs">${mac}</div>` : ''}
    ${oq ? `<h2 class="sec">사건 확률 <small>예측시장(칼시·폴리마켓) · ${esc(((d.o || {}).updated) || '')}</small></h2>${R.odds ? `<p class="bf-read" data-g>${fillNums(R.odds, N)}</p>` : ''}<ul class="bf-odds">${oq}</ul>` : ''}
    ${mb ? `<h2 class="sec">보조 지표 <small>점수 밖 · 뜻은 코드 설명</small></h2><ul class="bf-mb">${mb}</ul>` : ''}
    ${sec ? `<h2 class="sec">업종 흐름 <small>${esc(sdate((d.sec || {}).asof || ''))} · 하루·1주·1달 · 200일선</small></h2><table class="bf-tbl num"><tr><th>업종</th><th>하루</th><th>1주</th><th>1달</th><th>200일선</th></tr>${sec}</table>` : ''}
    <h2 class="sec">실적 <small>큰 회사(TOP100·매출 예상 50억 달러 넘는 곳) · Finnhub</small></h2>
    ${rec.length ? B.earnTable(rec) : '<p class="note">이번 주 들어 발표를 마친 큰 회사가 아직 없다.</p>'}
    ${up.length ? `<ul class="bf-cal num">${up.map(r => `<li><b>${esc(wdS(r[ix.date]))}</b><span>${esc(NAME[r[ix.symbol]] || r[ix.symbol])} ${r[ix.hour] === 'amc' ? '장 뒤' : r[ix.hour] === 'bmo' ? '장 전' : ''} · EPS 예상 ${fmt(r[ix.epsEstimate], 2)}</span></li>`).join('')}</ul>` : ''}
    <h2 class="sec">Active ETF <small>국내 액티브 ETF의 미국 주식 보유 변화</small></h2>`;
};
window.BRIEF_BOARDS = B;
})();
