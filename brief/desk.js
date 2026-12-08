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
    return `<span role="listitem" data-ch="${k}" title="${esc(def.label)} · 기준일 ${esc(asofOf(k, a))} · 자료 풀"><i>${esc(def.label)}</i>${nf(lastOf(k, a), def)} <em class="${cls(c)}">${chgTxt(c, def)}</em></span>`; }).filter(Boolean);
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
  return `<h2 class="sec">주도주 상태 <small>강도 상위 ${L.length}종목 · 50일선 아래 ${below}개 · 누르면 종목 차트</small></h2>
    <div class="bf-lead">${L.map(x => { const a = axOf(x.t); return `<a href="#chart/${encodeURIComponent(x.t)}" class="${x.below50 ? 'dn' : 'up'}"><b>${esc(x.t)}</b>${a ? `<i class="ax-${a}">${AXK[a]}</i>` : ''}<small>${x.below50 ? '50일선 아래' : '위'}</small></a>`; }).join('')}</div>`;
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
    return `<div class="row ${r.kind === 'falsify' ? 'fals' : ''} ${hit ? 'on' : ''}" ${def ? `data-ch="${esc(r.series)}" data-th-op="${esc(r.op)}" data-th-v="${r.value}" data-th-by="${esc(r.by || '')}"` : ''}>
      <p class="k">${r.kind === 'falsify' ? '반증 줄' : '지켜볼 줄'}${r.by ? ` · ${esc(sdate(r.by))}까지` : ''}</p>
      <p class="c num"><b>${esc(def ? def.label : r.series)} ${esc(r.op.replace('>=', '≥').replace('<=', '≤'))} ${def ? nf(r.value, def) : esc(r.value)}</b>${now != null ? ` <small>지금 ${nf(now, def)}</small>` : ''}</p>
      ${r.if ? `<p class="if" data-g>${fillNums(r.if, N)}</p>` : ''}
      <p class="then" data-g>→ ${fillNums(r.then || '', N)}</p>${st}</div>`; }).join('')}</div>`;
};

function spark(a) {
  const p = a.slice(-130).filter((_, i, x) => (x.length - 1 - i) % 5 === 0); if (p.length < 3) return '';
  const v = p.map(x => x[1]), lo = Math.min(...v), hi = Math.max(...v), W = 150, H = 40;
  const pts = v.map((y, i) => `${(i / (v.length - 1) * W).toFixed(1)},${(H - 3 - (hi === lo ? .5 : (y - lo) / (hi - lo)) * (H - 6)).toFixed(1)}`).join(' ');
  return `<svg viewBox="0 0 ${W} ${H}" class="spk" role="img" aria-label="6개월 추이"><polyline points="${pts}" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>`;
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
  const o = chartBox(); let per = def.kind === 'prob' ? 1e9 : 252;
  const draw = () => {
    const a = pts.slice(-per); if (a.length < 2) { o.innerHTML = `<div class="bx"><button class="x" aria-label="닫기">×</button><p>${esc(title)} — 그릴 자료가 모자랍니다.</p></div>`; o.classList.add('on'); return; }
    const W = Math.min(innerWidth - 40, 760), H = Math.min(300, Math.round(W * .56)), L = 52, R = 10, T = 12, Bm = 26;
    let v = a.map(p => p[1]); if (th) v = v.concat([th.value]);
    let lo = Math.min(...v), hi = Math.max(...v); if (hi === lo) { hi += 1; lo -= 1; } const pad = (hi - lo) * .06; lo -= pad; hi += pad;
    const X = i => L + i / (a.length - 1) * (W - L - R), Y = y => T + (1 - (y - lo) / (hi - lo)) * (H - T - Bm);
    const line = a.map((p, i) => `${X(i).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ');
    const ticks = [0, 1, 2, 3].map(k => lo + (hi - lo) * k / 3);
    const fv = y => def.kind === 'prob' ? fmt(y * 100, 0) + '%' : nf(y, def);
    const xl = [0, Math.floor((a.length - 1) / 2), a.length - 1];
    const first = a[0][1], last = a[a.length - 1][1], ch = def.kind === 'bp' ? `${last - first > 0 ? '+' : last - first < 0 ? '−' : ''}${fmt(Math.abs(last - first) * 100, 0)}bp` : def.kind === 'prob' ? `${last - first > 0 ? '+' : ''}${fmt((last - first) * 100, 1)}%p` : def.kind === 'pt' ? `${last - first > 0 ? '+' : ''}${fmt(last - first, 2)}` : pct((last / first - 1) * 100, 1);
    const mx = Math.max(...a.map(p => p[1])), mn = Math.min(...a.map(p => p[1]));
    o.innerHTML = `<div class="bx"><button class="x" aria-label="닫기">×</button>
      <p class="h"><b>${esc(title)}</b> <span class="num">${fv(last)}</span> <small class="num ${cls(last - first)}">${PERS.find(x => x[1] === per)[0]} ${ch}</small></p>
      <div class="pr">${PERS.map(([n, k]) => `<button data-p="${k}" aria-pressed="${k === per}">${n}</button>`).join('')}</div>
      <svg viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" class="ch" role="img" aria-label="${esc(title)} 추이">
        ${ticks.map(t => `<line x1="${L}" x2="${W - R}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}" class="g"/><text x="${L - 6}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${fv(t)}</text>`).join('')}
        ${xl.map(i => `<text x="${X(i).toFixed(1)}" y="${H - 6}" text-anchor="${i === 0 ? 'start' : i === a.length - 1 ? 'end' : 'middle'}">${esc(a[i][0].slice(2).replace(/-/g, '.'))}</text>`).join('')}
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

/* ---------- Desk 탭 — 세부 탭 5: 시장·확률·업종·실적·ETF (VIX·하이일드·유동성·심리 점수는 Wind만) ---------- */
const DESK_TABS = [['market', '시장'], ['odds', '확률'], ['sector', '업종'], ['earn', '실적'], ['etf', 'Active ETF']];
const GROUPS = [['금리·달러', ['us10y', 'dxy']], ['지수', ['spx', 'ndx', 'ixic', 'dji', 'kospi']], ['원자재', ['wti', 'brent', 'natgas', 'gold', 'silver', 'copper']]];
B.desk = (e, sub) => {
  const d = B.d || {}, N = (e && e.nums) || {}; B.N = N; const R = ((e && e.desk) || {}).reads || ((e && e.front) || {}).desk_reads || {};
  const card = k => { const a = ser(k), def = SER[k]; if (!a.length) return '';
    const c1 = chgOf(a, def), c5 = chgOf(a, def, 5), c6 = a.length > 126 ? chgOf(a, def, 126) : null;
    return `<article class="bf-mc" data-ch="${k}"><p class="n">${esc(def.label)} <small>${esc(sdate(asofOf(k, a)))}</small><span class="go">차트 ›</span></p><p class="v num">${nf(lastOf(k, a), def)} <em class="${cls(c1)}">${chgTxt(c1, def)}</em></p>
      <p class="s num">1주 ${chgTxt(c5, def)}${c6 != null ? ` · 6개월 ${chgTxt(c6, def)}` : ''}</p>${spark(a)}${R[k] ? `<p class="r" data-g>${fillNums(R[k], N)}</p>` : ''}</article>`; };
  const market = GROUPS.map(([g, ks]) => { const h = ks.map(card).join(''); return h ? `<h2 class="sec">${g}</h2><div class="bf-mcs">${h}</div>` : ''; }).join('')
    + `<p class="note">VIX·하이일드 스프레드·유동성·심리 지표와 그 점수는 <a href="#wind">Wind</a>에만 싣는다(같은 숫자를 두 번 싣지 않음). 카드를 누르면 3개월~전체 차트.</p>`;
  const oq = ((d.o || {}).questions || []).slice(0, 10).map(q => { const isP = q.unit === '확률', v = isP ? q.now * 100 : q.now, hasH = d.ev && d.ev.history && d.ev.history[q.id];
    return `<li ${hasH ? `data-odds="${esc(q.id)}" data-q="${esc(q.q.replace(/\s*\([A-Z0-9-]+\)\s*$/, '').replace(/\s—.*$/, ''))}"` : ''}><span>${esc(q.q.replace(/\s*\([A-Z0-9-]+\)\s*$/, ''))}</span><b class="num">${isP ? fmt(v, 0) + '%' : fmt(v, 2) + (q.unit || '')}</b>${q.chg_1d_pp != null && isP ? `<small class="num ${cls(q.chg_1d_pp)}">하루 ${q.chg_1d_pp > 0 ? '+' : ''}${fmt(q.chg_1d_pp, 1)}%p</small>` : ''}${hasH ? '<span class="go">차트 ›</span>' : ''}</li>`; }).join('');
  const odds = oq ? `${R.odds ? `<p class="bf-read" data-g>${fillNums(R.odds, N)}</p>` : ''}<ul class="bf-odds">${oq}</ul><p class="note">예측시장(칼시·폴리마켓) · ${esc(((d.o || {}).updated) || '')} · 점수에 쓰지 않음. 기록이 있는 질문은 눌러서 추이.</p>` : '<p class="note">사건 확률 자료를 읽지 못했다.</p>';
  const secR = ((d.sec || {}).list || []).map(s => `<tr data-sec="${esc(s.etf)}"><td>${esc(s.s)} <small>${esc(s.etf)}</small></td><td class="${cls(s.d1)}">${pct(s.d1, 1)}</td><td class="${cls(s.w1)}">${pct(s.w1, 1)}</td><td class="${cls(s.m1)}">${pct(s.m1, 1)}</td><td class="${cls(s.m3)}">${pct(s.m3, 1)}</td><td>${s.above200 ? '위' : '<span class="down">아래</span>'}</td></tr>`).join('');
  const sector = secR ? `<table class="bf-tbl num"><tr><th>업종</th><th>하루</th><th>1주</th><th>1달</th><th>3달</th><th>200일선</th></tr>${secR}</table><p class="note">${esc(sdate((d.sec || {}).asof || ''))} 기준 · 줄을 누르면 기간별 수익률 막대(S&amp;P 500과 비교). 종목 단위 흐름은 <a href="#chart">Chart</a>.</p>` : '';
  const ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {}, today = ymd(kst(new Date()));
  const up = (ec ? ec.rows : []).filter(r => r[ix.date] >= today && (r[ix.top100] || (r[ix.revenueEstimate] || 0) > 5e9)).slice(0, 12), rec = B.earnRecent();
  const earn = `${rec.length ? B.earnTable(rec) : '<p class="note">이번 주 들어 발표를 마친 큰 회사가 아직 없다.</p>'}
    ${up.length ? `<h2 class="sec">다가오는 발표 <small>TOP100·매출 예상 50억 달러 넘는 곳</small></h2><ul class="bf-cal num">${up.map(r => `<li><b>${esc(wdS(r[ix.date]))}</b><span>${esc(NAME[r[ix.symbol]] || r[ix.symbol])} ${r[ix.hour] === 'amc' ? '장 뒤' : r[ix.hour] === 'bmo' ? '장 전' : ''} · EPS 예상 ${fmt(r[ix.epsEstimate], 2)}</span></li>`).join('')}</ul>` : ''}
    <p class="note">Finnhub 실적 일정 · 어닝콜 해석은 <a href="/radar/">실적 레이더</a>.</p>`;
  const cur = DESK_TABS.some(t => t[0] === sub) ? sub : 'market';
  return `<div class="bf-chips bf-dtabs" role="tablist">${DESK_TABS.map(([k, n]) => `<button role="tab" data-dt="${k}" aria-pressed="${k === cur}">${n}</button>`).join('')}</div>
    <div class="bf-pane" data-pane="market" ${cur === 'market' ? '' : 'hidden'}>${market}</div>
    <div class="bf-pane" data-pane="odds" ${cur === 'odds' ? '' : 'hidden'}><h2 class="sec">사건 확률</h2>${odds}</div>
    <div class="bf-pane" data-pane="sector" ${cur === 'sector' ? '' : 'hidden'}><h2 class="sec">업종 흐름</h2>${sector}</div>
    <div class="bf-pane" data-pane="earn" ${cur === 'earn' ? '' : 'hidden'}><h2 class="sec">실적</h2>${earn}</div>`;
};
window.BRIEF_BOARDS = B;
})();
