/* 석스 브리프 — Front 한 장(2026-12-22 19:06 석스님: 시안의 일간 첫 장 형식으로 교체)
   차트(답이 바뀌는 두 선) → 번호로 이어진 일정 → 오른쪽 고른 일정의 갈림 → 아래 셋(어제 움직인 것 · 총평 핵심 셋 · 지금 값에 살 만한 회사).
   날마다 손대지 않아도 채워진다. 읽는 곳: 판 json(front.meaning·cal_look·nums, brief.ifthen) · desk.js가 읽어 둔 S&P 500 계열·일정 확률·실적 달력
   · regime/verdict.json(답이 바뀌는 선, 최신 호만). 지난 호는 그 판에 적힌 것만 쓴다.
   추천은 브리프가 짓지 않는다(12/22 19:14 석스님 "형식과 로직은 다른거야"): 살지는 pb/board.json(core/pb/policy.py)의 답과 순위 그대로,
   실을 몫과 파는 선은 ta/data/index.json(ta/stage.py share)의 값 그대로, 추세 쪽은 ta/data/team.json(열 규칙)의 차례 그대로. S&P 500 안에서만.
   판이 주면 먼저 쓰는 칸(없어도 됨): front.meaning.headline(두 문장 45자 안) · front.meaning.keys[3]{h,t} · cal_look.<키>.branch[]{if,then} */
(() => {
const DAY = 864e5, dn = s => Date.parse(s + 'T00:00:00Z') / DAY, iso = d => new Date(d).toISOString().slice(0, 10), kst = t => new Date(t.getTime() + 9 * 36e5);
const C = {ink: '#14232e', mute: '#5b6b75', up: '#c62f2f', dn: '#2456c8', rule: '#cbd5d9', hair: '#e6ecee'};
const n0 = v => Math.round(v).toLocaleString('en-US'), sg = (v, d = 1) => pct(v, d);

/* ---------- 그림 도우미(실적·ETF도 같이 씀) ---------- */
const T = (x, y, t, o = {}) => `<text x="${(+x).toFixed(1)}" y="${(+y).toFixed(1)}" font-size="${o.s || 14}" font-weight="${o.w || 600}" fill="${o.f || C.ink}" text-anchor="${o.a || 'start'}"${o.h ? ` stroke="${o.h === 1 ? '#fff' : o.h}" stroke-width="5" paint-order="stroke" stroke-linejoin="round"` : ''}>${esc(t)}</text>`;
const L = (x1, y1, x2, y2, c = C.ink, w = 1.5, x = '') => `<line x1="${x1.toFixed(1)}" y1="${y1.toFixed(1)}" x2="${x2.toFixed(1)}" y2="${y2.toFixed(1)}" stroke="${c}" stroke-width="${w}" ${x}/>`;
// 칸 크기가 정해지는 순간마다 다시 그린다 — 처음 열 때도, 글꼴이 늦게 와도 빈 그림이 남지 않는다
const RO = new ResizeObserver(es => es.forEach(x => { const f = x.target.__draw; if (f) f(); }));
function plot(host, fn) {
  if (!host) return; const s = host.querySelector('svg');
  host.__draw = () => { const w = host.clientWidth, h = host.clientHeight; if (w < 40 || h < 30) return; s.setAttribute('viewBox', `0 0 ${w} ${h}`); s.innerHTML = fn(w, h); };
  RO.observe(host); host.__draw();
}
const ch = (cl, label) => `<div class="nu-ch ${cl}" data-textfit="off"><svg role="img" aria-label="${esc(label)}"></svg></div>`;
// 0을 가운데 둔 가로 막대: rows = [이름, 값, 굵게?]
function bars(rows, o = {}) {
  return (W, H) => {
    const cap = o.cap || Infinity, s = Math.min(H / rows.length, 46), v = rows.map(r => Math.max(-cap, Math.min(cap, r[1]))), mx = Math.max(0, ...v), mn = Math.min(0, ...v);
    const NL = Math.min(o.name || 112, W * .36), pad = 64, room = W - NL - (mn < 0 ? pad : 0) - (mx > 0 ? pad : 0), k = room / ((mx - mn) || 1), z = NL + (mn < 0 ? pad : 0) - mn * k, fs = Math.min(15, Math.max(13, s * .62));
    return rows.map(([n, x, b], i) => { const y = s * (i + .5), w = Math.max(1.5, Math.abs(v[i]) * k), c = x > 0 ? C.up : x < 0 ? C.dn : C.mute;
      return T(0, y + 5, n, {s: fs, w: b ? 800 : 600}) + `<rect x="${(x < 0 ? z - w : z).toFixed(1)}" y="${(y - s * .3).toFixed(1)}" width="${w.toFixed(1)}" height="${(s * .6).toFixed(1)}" rx="2" fill="${c}" fill-opacity="${b ? 1 : .78}"/>` + T(x < 0 ? z - w - 6 : z + w + 6, y + 5, sg(x, o.dp ?? 1), {a: x < 0 ? 'end' : 'start', w: 760, f: c, s: fs}); }).join('') + L(z, 0, z, s * rows.length, C.ink, 1);
  };
}
// 글이 넘치면 글자를 한 단씩 줄이고(lo까지), 그래도 넘치면 덜 급한 것(.opt)을 뒤에서부터 숨기고, 끝으로 14px까지 줄인다 — 칸 안 스크롤을 만들지 않는다
function fit(box, hi = 17, lo = 14) {
  if (!box || !box.clientHeight) return; const over = () => box.scrollHeight > box.clientHeight + 1;
  box.querySelectorAll('.opt').forEach(x => x.hidden = false);
  const size = f => box.style.setProperty('--fs', f + 'px');
  for (let f = hi; f >= lo; f -= .5) { size(f); if (!over()) return; }
  for (const x of [...box.querySelectorAll('.opt')].reverse()) { const h = box.scrollHeight; x.hidden = true; if (!over()) return; if (box.scrollHeight === h) x.hidden = false; }   // 숨겨도 높이가 안 줄면(옆 단이 더 길면) 그대로 보인다
  for (let f = lo - .5; f >= 14; f -= .5) { size(f); if (!over()) return; }
}
const ask = fn => { let t; const go = () => { clearTimeout(t); t = setTimeout(fn, 60); }; return go; };

// 글자에서 줄을 바꾸는 좁은 칸(index.html data-chars): '12월'이 '12|월'로 갈라지지 않게 숫자와 바로 뒤 한글을 붙인다
const glue = root => { if (!root) return; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), a = []; while (w.nextNode()) if (/\d[가-힣]/.test(w.currentNode.data)) a.push(w.currentNode); a.forEach(n => n.data = n.data.replace(/(\d)(?=[가-힣])/g, '$1\u2060')); };

/* ---------- 말 다듬기 ---------- */
function josa(w, a, b) { // 받침 있으면 a, 없으면 b
  const c = String(w).replace(/[)\]'"’”%]+$/, '').slice(-1), k = c.charCodeAt(0);
  const has = k >= 0xac00 && k <= 0xd7a3 ? (k - 0xac00) % 28 > 0 : /\d/.test(c) ? '013678'.includes(c) : /[lmnrLMNR]/.test(c); return w + (has ? a : b); }
const sents = s => String(s || '').split(/(?<=[다요까][.?!])\s+/).map(x => x.trim()).filter(Boolean);
const branchOf = s => { const m = /^((?:.{0,90}?[가-힣])?[가-힣]면),?\s+(.{6,})$/.exec(s); return m && !/(^|[^가-힣])[가-힣]?(반|화|측|국|장|표|전|정|지|이)면$/.test(m[1]) ? {if: m[1], then: m[2]} : null; };
const dayWord = (d, now) => { const k = dn(d) - dn(now); return k === 0 ? '오늘' : k === 1 ? '내일' : k === 2 ? '모레' : `${+d.slice(5, 7)}월 ${+d.slice(8)}일`; };
const hourWord = t => { if (!/^\d\d:\d\d$/.test(t || '')) return ''; const h = +t.slice(0, 2), m = +t.slice(3), w = h < 6 ? '새벽' : h < 12 ? '아침' : h < 18 ? '낮' : h < 21 ? '저녁' : '밤'; return `${w} ${h % 12 || 12}시${m ? ` ${m}분` : ''}`; };
const wkd = d => '일월화수목금토'[new Date(d + 'T00:00:00Z').getUTCDay()];

/* ---------- 다가오는 일정 ---------- */
const NM = {AVGO: '브로드컴', COST: '코스트코', ORCL: '오라클', MU: '마이크론', ADBE: '어도비', NKE: '나이키', LEN: '레나', FDX: '페덱스', ACN: '액센츄어'};
function cpiRows(p) { // 누적 확률('+3.3% 위') → 값마다의 확률
  const a = Object.entries(p || {}).map(([k, v]) => [parseFloat(k.replace(/[^\d.+-]/g, '')), v]).filter(x => isFinite(x[0])).sort((x, y) => x[0] - y[0]); if (a.length < 3) return [];
  const out = a.slice(1).map((x, i) => [x[0], Math.max(0, a[i][1] - x[1])]); out.unshift([a[0][0], Math.max(0, 1 - a[0][1])]);
  const top = out.reduce((m, x, i) => x[1] > out[m][1] ? i : m, 0), lo = Math.max(0, top - 2), hi = Math.min(out.length - 1, top + 2), mid = out.slice(lo, hi + 1).map(x => x.slice());
  mid[0][1] += out.slice(0, lo).reduce((s, x) => s + x[1], 0); mid[mid.length - 1][1] += out.slice(hi + 1).reduce((s, x) => s + x[1], 0);
  return mid.map(([v, q], i) => [`${v.toFixed(1)}%${i === 0 && lo > 0 ? ' 아래' : i === mid.length - 1 ? ' 위' : ''}`.replace('% 아래', '% 이하').replace('% 위', '% 이상'), q]); }
const avg = (a, b) => a == null ? b : b == null ? a : (a + b) / 2;
function oddsOf(id, ev, hist) {
  const k = (ev.kalshi || {}).p, p = (ev.polymarket || {}).p;
  if (/^fomc/.test(id)) { const f = (x, y) => { const g = r => r ? Object.entries(r).reduce((s, [n, v]) => s + (n.startsWith(x) ? v : 0), 0) : null; return avg(g(y[0]), g(y[1])); };
    const now = [k, p], old = (hist || []).slice(-6)[0], up = f('hike', now), was = old ? f('hike', [old[1], old[2]]) : null;
    return {rows: [['올림', up], ['그대로', f('hold', now)], ['내림', f('cut', now)]], tag: `올릴 확률 ${Math.round(up * 100)}%`, say: was != null && old[0] !== (hist || []).slice(-1)[0][0] ? `예측 시장은 이번에 금리를 올릴 확률을 ${Math.round(up * 100)}%로 봅니다. ${sdate(old[0])}에는 ${Math.round(was * 100)}%였습니다.` : `예측 시장은 이번에 금리를 올릴 확률을 ${Math.round(up * 100)}%로 봅니다.`}; }
  const rows = cpiRows(k || p); if (!rows.length) return null; const top = rows.reduce((a, b) => b[1] > a[1] ? b : a);
  return {rows, tag: `${top[0]} ${Math.round(top[1] * 100)}%`, say: `1년 전보다 얼마나 올랐는지를 봅니다. 예측 시장이 가장 높게 보는 값은 ${top[0]}입니다.`};
}
function events(F, BB, ed, latest, fork, now) {
  const out = [], look = F.cal_look || {}, d = BB && BB.d || {}, from = ed, add = o => { if (!out.some(x => x.d === o.d && (x.what === o.what || x.id === o.id))) out.push(o); };
  const ec = d.ec, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {};
  const korDay = r => r[ix.hour] === 'amc' ? iso((dn(r[ix.date]) + 1) * DAY) : r[ix.date];
  Object.entries(look).forEach(([id, v]) => {
    const text = typeof v === 'string' ? v : (v && (v.text || v.why)) || '', when = v && v.when; let day = '', t = '', what = v && v.what || '';
    const m = /^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?/.exec(when || ''); if (m) { day = m[1]; t = m[2] || ''; }
    let body = text; const m2 = /^한국 시각 (\d{1,2})\/(\d{1,2})\([월화수목금토일]\)\s*(아침|밤|새벽)?,?\s*([^.]*\.)\s*/.exec(text);
    if (!day && m2) { day = `${ed.slice(0, 4)}-${m2[1].padStart(2, '0')}-${m2[2].padStart(2, '0')}`; t = m2[3] === '밤' ? '밤' : '아침'; body = text.slice(m2[0].length); }
    if (!day && ec && /^[A-Z.]{1,5}$/.test(id)) { const r = ec.rows.find(r => r[ix.symbol] === id && korDay(r) >= from); if (r) { day = korDay(r); t = r[ix.hour] === 'amc' ? '아침' : '밤'; } }
    if (!day || day < from) return;
    if (!what) what = `${NM[id] || (typeof NAMES === 'object' && NAMES[id]) || id} 실적`;
    const S = sents(body), br = v && Array.isArray(v.branch) ? v.branch : S.map(branchOf).filter(Boolean);
    add({id, d: day, t, what, main: 1, lead: S.filter(s => !branchOf(s)).join(' '), br: br.slice(0, 2)});
  });
  if (latest) Object.entries((d.ev || {}).events || {}).forEach(([id, e]) => { if (!e.close || !/^(fomc_next|cpi_yoy_next)$/.test(id)) return;
    const k = kst(new Date(new Date(e.close).getTime() + 6e4)), day = iso(k), o = oddsOf(id, e, ((d.ev || {}).history || {})[id]); if (!o || day < from) return;
    const same = out.find(x => x.d === day && /금리|FOMC|물가|CPI/.test(x.what)); if (same) { same.odds = o; return; }
    add({id, d: day, t: k.toISOString().slice(11, 16), what: /^fomc/.test(id) ? '연준 금리 결정' : `${e.month ? +e.month.slice(5) + '월 ' : ''}소비자물가(CPI)`, lead: o.say, br: [], odds: o}); });
  out.sort((a, b) => a.d + (/^\d/.test(a.t) ? a.t : a.t === '아침' ? '07:00' : '22:00') < b.d + (/^\d/.test(b.t) ? b.t : b.t === '아침' ? '07:00' : '22:00') ? -1 : 1);
  const L5 = out.slice(0, 5);
  // 판의 '내일 갈림길'은 그 판 다음 종가 이야기다 — 갈림이 적히지 않은 첫 일정에 붙인다
  const e0 = L5[0]; if (e0 && !e0.br.length && fork && fork.text && dn(e0.d) - dn(ed) <= 1) { const b = sents(fork.text).map(branchOf).filter(Boolean).slice(0, 2); if (b.length) e0.br = b; }
  L5.forEach(e => e.gone = dn(e.d) < dn(now));
  return L5;
}

/* ---------- 답이 바뀌는 선 ---------- */
function gates(V, e, latest, close) {
  if (latest && V && Array.isArray(V.flips) && Math.abs(dn(V.asof) - dn(String(e.asof).slice(0, 10))) <= 4) {
    const up = V.flips.filter(f => f.side === '위' && f.price > close).sort((a, b) => a.price - b.price)[0], lo = V.flips.filter(f => f.side === '아래' && f.price < close).sort((a, b) => b.price - a.price)[0], st = V.stance || {};
    const buy = f => f && (f.id === 'bottom' || f.id === 'up') && f.n_alarm < 3, d = f => f.days > 1 ? ` ${['', '', '이틀', '사흘'][f.days] || f.days + '일'}` : ' 하루';
    return {V, st, up: up && {p: up.price, h: up.id === 'bottom' ? '바닥 확인' : '추세 상승', a: buy(up) ? (st.entry === 'buy' ? '계속 삽니다' : '새로 삽니다') : '계속 기다립니다', n: `위에서${d(up)}`, buy: buy(up)},
      lo: lo && {p: lo.price, h: lo.id === 'deadcat' ? '헛반등' : '추세 하락', a: lo.n_alarm >= 3 ? '줄입니다' : st.entry === 'buy' ? '새로 사기를 멈춥니다' : '계속 기다립니다', n: `아래에서${d(lo)}`}, mid: st.entry === 'buy' ? '이 사이에서는 그대로 삽니다' : st.entry === 'avoid' ? '이 사이에서는 사지 않습니다' : '이 사이에서는 기다립니다'};
  }
  const R = ((e.brief || {}).ifthen || []).filter(r => r && r.series === 'spx' && r.value), up = R.filter(r => /^>/.test(r.op) && r.value > close).sort((a, b) => a.value - b.value)[0], lo = R.filter(r => /^</.test(r.op) && r.value < close).sort((a, b) => b.value - a.value)[0];
  const g = r => r && {p: r.value, h: '생각을 고칠 선', a: '', n: `${sdate(r.by)}까지`}; return {up: g(up), lo: g(lo), mid: ''};
}

/* ---------- 큰 그림 ---------- */
function mainChart(px, G, EV, pick) {
  return (W, H) => {
    const sm = W < 620, B = 30, R = sm ? 0 : 0, all = px.slice(sm ? -34 : -58), close = all[all.length - 1][1], vs = all.map(p => p[1]).concat([G.up && G.up.p, G.lo && G.lo.p].filter(Boolean));
    let lo = Math.min(...vs), hi = Math.max(...vs); const pad = (hi - lo) * .1; lo -= pad * 1.7; hi += pad * 1.3;
    const nx = W * (sm ? .52 : .63), yb = H - B, GL = sm ? 0 : 46, X = i => GL + i / (all.length - 1) * (nx - GL), Y = v => 8 + (hi - v) / (hi - lo) * (yb - 8), ny = Y(close); let g = '';
    const step = [50, 100, 200, 250, 500].find(s => (hi - lo) / s <= 6) || 1000;
    for (let v = Math.ceil(lo / step) * step; v < hi; v += step) { const y = Y(v); if (y > 14 && y < yb - 8) g += L(GL, y, nx, y, C.hair, 1) + T(0, sm ? y - 4 : y + 5, n0(v), {s: 14, w: 500, f: '#6d7d86'}); }
    if (G.up) g += `<rect x="${nx}" y="0" width="${W - nx}" height="${Y(G.up.p).toFixed(1)}" fill="#fbecea"/>`;
    if (G.lo) g += `<rect x="${nx}" y="${Y(G.lo.p).toFixed(1)}" width="${W - nx}" height="${(yb - Y(G.lo.p)).toFixed(1)}" fill="#e9effb"/>`;
    // 달 표시
    let mo = ''; all.forEach((p, i) => { const m = p[0].slice(5, 7); if (m !== mo) { if (mo && X(i) < nx - 40) g += L(X(i), yb, X(i), yb + 5, '#9aa7ae', 1) + T(X(i) + 4, yb + 19, +m + '월', {f: C.mute}); mo = m; } });
    // 일정 자리: 오늘 뒤는 날짜 간격이 아니라 차례대로 같은 간격, 아래 카드와 같은 번호
    const cw = (W - nx) / Math.max(1, EV.length); EV.forEach((q, i) => { const x = nx + cw * (i + .5), on = i === pick; g += L(x, 0, x, yb, on ? C.ink : '#b9c5ca', on ? 1.5 : 1, on ? '' : 'stroke-dasharray="2 5"'); });
    g += L(0, yb, W, yb, '#9aa7ae', 1) + L(nx, 0, nx, yb, C.ink, 1);
    // 답이 바뀌는 선은 지난 흐름 위로도 끝까지 그어 어디쯤이었는지 보인다
    const gate = (q, c, top) => { if (!q) return; const y = Y(q.p), r = (q.p / close - 1) * 100; g += L(GL, y, nx, y, c, 1.4, 'stroke-dasharray="6 5"') + L(nx, y, W, y, c, 2.6);
      const t1 = q.a ? `${q.h}. ${q.a}` : q.h, t2 = `${n0(q.p)} ${q.n}, ${sg(r)}`, s1 = sm ? 14.5 : 18, bg = c === C.up ? (top ? '#fbecea' : 1) : top ? 1 : '#e9effb', a = top ? [y - 34, y - 12] : [y + 25, y + 47];
      if (sm && q.a) { g += T(W - 8, a[0] - (top ? 18 : 0), q.h, {a: 'end', s: s1, w: 800, f: c}) + T(W - 8, a[0] + (top ? 0 : 18), q.a, {a: 'end', s: 14, w: 700, f: c}) + T(W - 8, a[1] + (top ? 0 : 18), `${n0(q.p)}, ${sg(r)}`, {a: 'end', s: 14, f: c}); return; }
      g += T(W - 12, a[0], t1, {a: 'end', s: s1, w: 800, f: c, h: bg}) + T(W - 12, a[1], t2, {a: 'end', s: 15, f: c, h: bg}); };
    const roomUp = G.up && Y(G.up.p) > (sm ? 58 : 46), hp = `<path d="M${all.map((p, i) => X(i).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('L')}" fill="none" stroke="${C.ink}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>`;
    const gateIn = (q, c, top) => { gate(q, c, top); };
    gateIn(G.up, C.up, roomUp || !G.up); gateIn(G.lo, C.dn, G.lo && yb - Y(G.lo.p) < (sm ? 78 : 64));   // 바닥에 붙은 선은 글을 선 위에
    if (G.mid && G.up && G.lo && Y(G.lo.p) - Y(G.up.p) > 40) g += T(W - 12, (Y(G.up.p) + Y(G.lo.p)) / 2 + 5, G.mid, {a: 'end', s: sm ? 14 : 15.5, w: 650, f: '#2c3d48', h: 1});
    g += hp;
    const val = all.map(p => p[1]), ih = val.indexOf(Math.max(...val)), il = val.indexOf(Math.min(...val)), lab = i => `${+all[i][0].slice(5, 7)}월 ${+all[i][0].slice(8, 10)}일 ${n0(val[i])}`, an = i => X(i) < 70 ? 'start' : X(i) > nx - 70 ? 'end' : 'middle';
    if (ih < all.length - 3) g += `<circle cx="${X(ih)}" cy="${Y(val[ih])}" r="3.5" fill="${C.ink}"/>` + T(X(ih), Y(val[ih]) - 10, lab(ih), {a: an(ih), h: 1, f: '#2c3d48'});
    if (il < all.length - 1) g += `<circle cx="${X(il)}" cy="${Y(val[il])}" r="3.5" fill="${C.ink}"/>` + T(X(il), Y(val[il]) + 21, lab(il), {a: an(il), h: 1, f: '#2c3d48'});
    g += `<circle cx="${nx}" cy="${ny.toFixed(1)}" r="7" fill="${C.ink}" stroke="#fff" stroke-width="3"/>` + (sm ? T(nx - 14, ny - 13, n0(close), {a: 'end', s: 15, w: 800, h: 1}) : T(nx + 14, ny + 2, n0(close), {s: 17, w: 800, h: 1}) + T(nx + 14, ny + 19, `${sdate(all[all.length - 1][0])} 종가`, {s: 14, w: 650, h: 1, f: C.mute}));
    EV.forEach((q, i) => { const x = nx + cw * (i + .5), on = i === pick; g += `<g data-e="${i}" style="cursor:pointer"><circle cx="${x.toFixed(1)}" cy="${yb}" r="${on ? 13 : 11}" fill="${on ? C.ink : '#fff'}" stroke="${on ? C.ink : '#7a8992'}" stroke-width="1.5"/>` + T(x, yb + 5, i + 1, {a: 'middle', w: 800, f: on ? '#fff' : C.ink}) + '</g>'; });
    return g;
  };
}

/* ---------- 총평 핵심 셋 ---------- */
function keysOf(M, N) {
  if (Array.isArray(M.keys) && M.keys.length) return M.keys.slice(0, 3).map(k => typeof k === 'string' ? {h: k, t: ''} : {h: k.h || k.t || '', t: k.h ? k.t || '' : ''});
  const P = lines(M.why), pick = P.filter(p => /^(첫째|둘째|셋째),/.test(p)), src = pick.length >= 3 ? pick : P.slice(1, 4);
  return src.slice(0, 3).map(p => { const S = sents(p.replace(/^(첫째|둘째|셋째|먼저|결론부터 말하면|그래서),?\s*/, '')); return {h: S[0] || '', t: S[1] || ''}; });
}
/* ---------- 어제 움직인 것 — 총평과 핫이슈에 나온 숫자 가운데 하루 등락만 ---------- */
const TKN = {NVDA: '엔비디아', MSFT: '마이크로소프트', AAPL: '애플', GOOGL: '알파벳', AMZN: '아마존', META: '메타', TSLA: '테슬라', AMD: 'AMD', AVGO: '브로드컴', MU: '마이크론', AMAT: '어플라이드', LRCX: '램리서치', KLAC: 'KLA', ASML: 'ASML', TSM: 'TSMC', ORCL: '오라클', PANW: '팔로알토', CRWD: '크라우드스트라이크', FTNT: '포티넷', OKTA: '옥타', NFLX: '넷플릭스', CAT: '캐터필러', GEV: 'GE 버노바', GM: 'GM', SPCX: '스페이스X', INTC: '인텔', DELL: '델', KKR: 'KKR', BX: '블랙스톤', APO: '아폴로', LEN: '레나', NKE: '나이키', LLY: '일라이 릴리', XLF: '금융 업종', XLU: '유틸리티 업종', XLE: '에너지 업종', XLV: '헬스케어 업종', XLK: '정보기술 업종', CIBR: '보안 업종', IWM: '중소형주', RSP: 'S&P 동일가중', ANT: '앤트로픽', FXI: '중국 대형주', ICE: '인터컨티넨탈익스체인지', LMT: '록히드 마틴'};
function movesOf(N) {
  const seen = new Set(), all = Object.values(N).filter(n => n && typeof n.v === 'number' && /^(px:[A-Z.]+|spx|sox|ndx|iwm|smh)\|d1\|pct/.test(n.tok || '')).map(n => { const k = n.tok.split('|')[0].replace('px:', ''); return [k === 'spx' ? 'S&P 500' : k === 'sox' ? '반도체 지수' : k === 'ndx' ? '나스닥 100' : k === 'iwm' ? '중소형주' : k === 'smh' ? '' : TKN[k] || k, n.v, k === 'spx']; }).filter(r => r[0] && !seen.has(r[0]) && seen.add(r[0]));
  const spx = all.find(r => r[2]), rest = all.filter(r => !r[2]).sort((a, b) => b[1] - a[1]); if (rest.length < 3) return null;
  const k = rest.length > 7 ? [...rest.slice(0, 3), ...rest.slice(-4)] : rest, rows = (spx ? [...k, spx] : k).sort((a, b) => b[1] - a[1]), hi = rows[0], lo = rows[rows.length - 1];
  const t = hi[1] > 0 && lo[1] < 0 ? `${josa(hi[0], '이', '가')} 끌고 ${josa(lo[0], '이', '가')} 밀렸습니다` : hi[1] > 0 ? `${josa(hi[0], '이', '가')} 가장 많이 올랐습니다` : `${josa(lo[0], '이', '가')} 가장 많이 내렸습니다`;
  return {rows, t};
}

/* ---------- 살 회사 — 답은 앱들이 이미 낸 것을 옮기기만 한다 ---------- */
let RP = null;
const recLoad = () => RP = RP || Promise.all(['../pb/board.json', '../ta/data/index.json', '../ta/data/team.json'].map(u => get(u).catch(() => null)));
function recOf(PB, TA, TM) {
  if (!PB || !Array.isArray(PB.rows)) return null;
  const A = Object.fromEntries(PB.rows.map(r => [r.t, r])), K = Object.fromEntries((PB.later || []).map(r => [r.t, r])), ok = TA && TA.cols && String(TA.asof) === String(PB.asof), X = ok ? Object.fromEntries(TA.rows.map(r => [r[0], Object.fromEntries(TA.cols.map((c, i) => [c, r[i]]))])) : {}, on = !!(TA && TA.market && TA.market.on);
  // ta/stage.py share()와 같은 규칙: 조정이면 3분의 2, 시장이 꺼지면 절반(겹치면 적은 쪽), 초록불(state buy)이 아니면 0
  const part = t => { const x = X[t]; if (!x || x.state !== 'buy' || x.stage === 'seed' || x.stage === 'end') return 0; return Math.min(on ? 1 : .5, x.stage === 'trim' || x.stage === 'hold' ? 2 / 3 : 1); };
  const PN = {1: '전부', .5: '절반'}, pn = v => PN[v] || '3분의 2', row = (t, n, sub) => ({t, n, sub, part: part(t) ? pn(part(t)) : '', sell: X[t] && X[t].sell});
  const buy = PB.rows.filter(r => r.buy && r.buy.a === 'buy').sort((a, b) => a.buy.rank - b.buy.rank);
  const team = TM && ok && TM.asof === TA.asof ? TM.rows.filter(r => (A[r[0]] || K[r[0]]) && part(r[0])) : [];
  return {on, asof: PB.asof, n: buy.length, all: PB.rows.length, val: buy.map(r => row(r.t, r.n, Math.round(r.buy.v) + '점')), trd: team.map(r => row(r[0], (A[r[0]] || K[r[0]]).n, A[r[0]] ? ({buy: '값 맞음', wait: '값 확인 필요', avoid: '값 비쌈'})[A[r[0]].f] || '' : '값 못 잼')), rules: TM && TM.rules};
}

/* ---------- 그리기 ---------- */
let ST = null, seq = 0;
async function show(el, e, o) { // o = {date, active, head, ev, ift, fby, earnN, BB}
  const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], ed = String(e.edition || e.date).slice(0, 10), asof = String(e.asof || '').slice(0, 10), my = ++seq;
  const latest = !D.bidx || !D.bidx.latest || ed >= D.bidx.latest, BB = o.BB;
  const V = latest ? await get('../regime/verdict.json').catch(() => null) : null;
  if (!o.active() || my !== seq) return;
  const px = (BB ? BB.ser('spx') : []).filter(p => String(p[0]).slice(0, 10) <= asof).map(p => [String(p[0]).slice(0, 10), p[1]]), close = px.length ? px[px.length - 1][1] : 0;
  const now = latest ? iso(kst(new Date())) : ed, EV = events(F, BB, ed, latest, M.fork, now), G = px.length ? gates(V, e, latest, close) : {}, K = keysOf(M, N), mv = movesOf(N);
  let pick = EV.findIndex(x => !x.gone && x.main && x.br.length && x.id !== EV[0].id); if (pick < 0) pick = EV.findIndex(x => !x.gone); if (pick < 0) pick = 0;
  const hb = EV[pick], short = w => String(w).replace(/^미국\s*/, '').replace(/\s*\([^)]*\)/g, '');
  // 제목: 판이 주면 그대로, 오늘 호는 규칙(고비가 될 일정 + 답이 바뀌는 선), 지난 호는 그 판의 첫 문장
  const line = String(M.line || ''), s0 = sents(line.replace(/\s[—–]\s/, '. ')), h1 = M.headline ? fillNums(M.headline, N)
    : latest && hb && G.V && G.up ? `${esc(dayWord(hb.d, now))} ${/새벽|아침/.test(hourWord(hb.t)) ? '아침' : /^\d|밤/.test(hb.t) && !/낮/.test(hourWord(hb.t)) ? '밤' : ''} ${esc(josa(short(hb.what), '이', '가'))} 고비입니다.<br>${G.st.entry === 'buy' ? (G.lo ? `${josa(n0(G.lo.p), '이', '가')} 깨지기 전에는 지수를 사도 됩니다` : '지금은 지수를 새로 사도 됩니다') : G.up.buy ? `${josa(n0(G.up.p), '을', '를')} 넘기 전에는 지수를 새로 사지 않습니다` : '아직은 지수를 새로 사지 않습니다'}`
    : fillNums(s0[0] || line, N);
  const EN = {buy: '삽니다', wait: '새로 사지 않고 기다립니다', avoid: '사지 않습니다'}, HO = {hold: '그대로 둡니다', trim: '줄입니다', sell: '팝니다'};
  const todo = G.V ? [['지수', EN[G.st.entry] || '기다립니다'], ['값이 맞는 회사', '<span data-part>아래 표의 몫만큼</span>'], ['가진 주식', HO[G.st.holder] || '그대로 둡니다'], ['다시 볼 때', hb ? `${dayWord(/^\d/.test(hb.t) && +hb.t.slice(0, 2) > 7 || hb.t === '밤' ? iso((dn(hb.d) + 1) * DAY) : hb.d, now)} 아침, 새 종가로` : '내일 아침, 새 종가로']]
    : [['그날의 눈', ({bullish: '강세', bull: '강세', positive: '긍정', neutral: '중립', bearish: '약세', bear: '약세', negative: '부정', cautious: '조심'})[M.stance] || M.stance || '중립'], ['S&P 500', close ? n0(close) : '–'], ['그날의 국면', esc(String(((e.brief || {}).regime || {}).name || '–').split(/\s[—–]\s/)[0])]];
  const cn = F.contra && (F.contra.text || F.contra);
  const usd = v => '$' + Number(v).toLocaleString('en-US', {minimumFractionDigits: v >= 1000 ? 0 : 2, maximumFractionDigits: v >= 1000 ? 0 : 2});
  const day = o.date ? '/' + ed : '';
  const hd = o.earnN ? o.head.replace(/<\/p>\s*$/, ` <a class="fr-hot" href="#earn${day}">최근 7일 어닝콜 ${o.earnN}건 ›</a></p>`) : o.head;
  el.innerHTML = `${hd}<div class="nf">
    <header class="nf-lead"><h1 class="nf-h" data-textfit="off">${h1 || '총평 빠짐'}</h1><dl class="nf-do">${todo.map(([a, b]) => `<div><dt>${a}</dt><dd>${b}</dd></div>`).join('')}</dl></header>
    <div class="nf-mid">
      <section class="nf-main" aria-label="S&amp;P 500과 다가오는 일정">${px.length ? ch('nf-ch', 'S&P 500 석 달 흐름과 답이 바뀌는 선') : '<div class="empty">지수 흐름을 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'}
        ${EV.length ? `<ol class="nf-ev" style="--n:${EV.length}">${EV.map((q, i) => `<li><button type="button" data-e="${i}" aria-pressed="false"${q.gone ? ' class="gone"' : ''} data-textfit="off"><span class="a"><i>${i + 1}</i><b class="num">${+q.d.slice(5, 7)}/${+q.d.slice(8)}</b><em>${wkd(q.d)}</em><u>${q.gone ? '지남' : ['오늘', '내일', '모레'][dn(q.d) - dn(now)] || `${dn(q.d) - dn(now)}일 뒤`}</u></span><span class="w">${esc(short(q.what))}</span></button></li>`).join('')}</ol>` : ''}</section>
      <aside class="nf-side" aria-live="polite"></aside>
    </div>
    <div class="nf-low">
      <section class="nf-c nf-mv"><h2 data-textfit="off">${mv ? esc(mv.t) : '어제 움직인 것'}</h2>${mv ? ch('nf-bar', '하루 등락률') : '<p class="note">이 판에는 하루 등락 숫자가 모자랍니다.</p>'}</section>
      <section class="nf-c nf-key"><div class="hd"><h2 data-textfit="off">총평, 세 가지만</h2><button type="button" class="nu-btn" data-why>총평 전문 읽기</button></div><ol>${K.map((k, i) => `<li><i>${i + 1}</i><p><b>${fillNums(k.h, N)}</b>${k.t ? ` <span class="opt">${fillNums(k.t, N)}</span>` : ''}</p></li>`).join('')}</ol></section>
      ${latest ? '<section class="nf-c nf-buy" aria-live="polite"><h2 data-textfit="off">석스 콜</h2><p>답을 불러오는 중입니다.</p></section>'
        : cn ? `<section class="nf-c nf-con"><h2 data-textfit="off">반대로 보면</h2><p>${fillNums(sents(cn).slice(0, 4).join(' '), N)}</p><a class="lk" href="#hot${day}">핫이슈에서 이어 읽기</a></section>` : ''}
    </div></div>
  <div class="nf-ov" hidden><div class="bx" role="dialog" aria-modal="true" aria-label="총평 전문" tabindex="-1"><button type="button" class="x" aria-label="닫기">닫기</button>
    <div class="l"><h2>${fillNums(line, N) || '총평 빠짐'}</h2>${M.fork && M.fork.text ? '<div class="tb" role="group" aria-label="나눠 읽기"><button type="button" data-w="0" aria-pressed="true">총평 전문</button><button type="button" data-w="1" aria-pressed="false">내일 갈림길</button></div>' : ''}<button type="button" class="nx" hidden></button></div>
    ${M.fork && M.fork.text ? `<div class="fk" hidden><p data-g>${fillNums(M.fork.text, N)}</p>${o.fby || o.ift >= 0 ? `<div class="gx">${o.fby ? `<small>${sdate(o.fby)} 종가로 채점합니다</small>` : ''}${o.ift >= 0 ? `<button type="button" class="nu-btn fr-go" data-ift="${o.ift}">Brief 조건에서 보기</button>` : ''}</div>` : ''}</div>` : ''}
    <div class="fr-body" tabindex="0">${M.why ? lines(M.why).map((l, i) => { const k = o.ev(l); return `<p class="lede" data-g data-p="${i}">${fillNums(l, N)}${k >= 0 ? ` <button type="button" class="fr-ev" data-h="${k}" aria-label="근거 — 핫이슈 ${esc(H[k].rank || k + 1)}위 자세히">근거 ${esc(H[k].rank || k + 1)}위 ›</button>` : ''}</p>`; }).join('') : '<p class="miss-t">총평 빠짐</p>'}</div></div></div>`;
  if (latest) recLoad().then(a => { const q = recOf(...a), box = el.querySelector('.nf-buy'); if (!box || my !== seq) return;
    if (!q) { RP = null; box.innerHTML = '<h2>석스 콜</h2><p>답을 읽지 못했습니다. <a href="/pb/">순위 화면에서 보기</a></p>'; return; }
    const dp = el.querySelector('[data-part]'); if (dp) dp.textContent = q.on ? '계획한 몫을 다 싣습니다' : '계획한 몫의 절반까지만';
    const draw = k => { const L4 = q[k].slice(0, innerWidth >= 1100 && innerHeight < 860 ? 3 : 4), v = k === 'val';
      box.innerHTML = `<div class="hd"><h2 data-textfit="off">석스 콜</h2><div role="group">${[['val', '값이 맞는'], ['trd', '추세를 탄']].map(([x, n]) => `<button type="button" data-k="${x}" aria-pressed="${x === k}">${n}</button>`).join('')}</div></div>
        ${L4.length ? `<table data-textfit="off"><thead><tr><th>${v ? `사세요 ${q.n}곳, 점수 순` : `열 규칙이 고른 ${q.trd.length}곳`}</th><th>실을 몫</th><th>파는 선</th></tr></thead><tbody>${L4.map(r => `<tr><th><a href="/${v ? 'pb' : 'ta'}/#${encodeURIComponent(r.t)}">${esc(r.n)}</a> <small>${esc(r.sub)}</small></th>${r.part ? `<td>${r.part}</td><td class="num dn">${usd(r.sell)}</td>` : '<td colspan="2" class="rk">급락 위험 높음</td>'}</tr>`).join('')}</tbody></table>` : '<p>오늘은 여기에 드는 회사가 없습니다.</p>'}
        <p class="ft" data-textfit="off">${v ? '값이 실적에 견줘 맞다는 뜻이고, 더 오른다는 증거는 아직 없습니다.' : '과거 시험은 통과했지만 최근 5년은 아직 확인되지 않았습니다.'} <a href="/${v ? 'pb' : 'ta'}/">순위 모두 보기</a></p>`;
      box.querySelectorAll('[data-k]').forEach(b => b.onclick = () => { draw(b.dataset.k); box.querySelector(`[data-k="${b.dataset.k}"]`).focus({preventScroll: true}); }); };
    draw('val'); });
  const side = el.querySelector('.nf-side'), main = el.querySelector('.nf-ch');
  const sideHtml = q => { if (!q) return '<p>이번 주에 적힌 큰 일정이 없습니다.</p>'; const w = [dayWord(q.d, now), hourWord(q.t) || q.t].filter(Boolean).join(' '), od = q.odds;
    return `<p class="wh">${esc(w)}${q.gone ? ', 지난 일정' : ''}</p><h2 data-textfit="off">${esc(q.what.replace(/^미국\s*/, ''))}</h2>${q.lead ? `<p class="ld${q.br.length ? ' opt' : ''}">${fillNums(q.lead, N)}</p>` : ''}
      ${od ? `<div class="od" data-textfit="off">${od.rows.map(([n, p]) => `<div${p === Math.max(...od.rows.map(x => x[1])) ? ' class="t"' : ''}><span>${esc(n)}</span><i><b style="width:${(p * 100).toFixed(0)}%"></b></i><em class="num">${p < .005 ? '0' : p < .01 ? '1 미만' : Math.round(p * 100)}%</em></div>`).join('')}</div><p class="ft">예측 시장(칼시, 폴리마켓)의 값${od.rows.length > 3 ? '' : ' 평균'}</p>` : ''}
      ${q.br.length ? `<div class="br">${q.br.map(b => `<div><b>${fillNums(b.if, N)}</b><p>${fillNums(b.then, N)}</p></div>`).join('')}</div>` : ''}`; };
  const paint = ask(() => { if (el.classList.contains('on')) { if (innerWidth >= 1100) { fit(side, 18); fit(el.querySelector('.nf-key ol'), 17.5); const c = el.querySelector('.nf-con'); if (c) fit(c, 16); } } });
  const go = i => { pick = i; el.querySelectorAll('.nf-ev button').forEach((b, k) => b.setAttribute('aria-pressed', k === i)); side.innerHTML = sideHtml(EV[i]); glue(side); if (typeof mvBind === 'function') mvBind(side, N, e.asof); if (main) { plot(main, mainChart(px, G, EV, i)); } paint(); };
  go(pick); if (mv) plot(el.querySelector('.nf-bar'), bars(mv.rows, {name: 118}));
  el.querySelector('.nf-main').addEventListener('click', ev => { const b = ev.target.closest('[data-e]'); if (b) go(+b.dataset.e); });
  if (ST) ST.ro.disconnect(); ST = {el, ro: new ResizeObserver(paint)}; ST.ro.observe(side); ST.ro.observe(el.querySelector('.nf-key'));
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(paint);
  /* 전문 */
  const ov = el.querySelector('.nf-ov'), body = ov.querySelector('.fr-body');
  const close2 = () => { ov.hidden = true; document.documentElement.classList.remove('hx-lock'); const b = el.querySelector('[data-why]'); if (b) b.focus({preventScroll: true}); };
  const page = i => { ov.querySelectorAll('[data-w]').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.w === i))); body.hidden = innerWidth >= 1100 && i === 1; const k = ov.querySelector('.fk'); if (k) k.hidden = innerWidth >= 1100 && i !== 1; fitWhy(); };
  ov.querySelectorAll('[data-w]').forEach(b => b.onclick = () => page(+b.dataset.w)); glue(body);
  /* 가장 작은 글자로도 두 단에 다 안 들어가면 쪽을 넘긴다 */
  const nx = ov.querySelector('.nx'), step = () => body.clientWidth + 44, last = () => Math.max(0, Math.ceil((body.scrollWidth - body.clientWidth - 4) / step()));
  const turn = i => { const n = last(); body.scrollLeft = i * step(); nx.hidden = body.hidden || !n; nx.dataset.i = i; nx.textContent = i < n ? `다음 쪽 (${i + 1}/${n + 1})` : '첫 쪽으로'; };
  nx.onclick = () => turn(+nx.dataset.i < last() ? +nx.dataset.i + 1 : 0);
  const open2 = () => { ov.hidden = false; document.documentElement.classList.add('hx-lock'); ov.querySelector('.bx').focus({preventScroll: true}); page(0); setTimeout(fitWhy, 400); };
  const fitWhy = ask(() => { if (!ov.hidden && innerWidth >= 1100) { for (let f = 19; f >= 14; f -= .5) { body.style.setProperty('--fs', f + 'px'); if (body.scrollHeight <= body.clientHeight + 1 && body.scrollWidth <= body.clientWidth + 1) break; } turn(0); } }); new ResizeObserver(fitWhy).observe(ov);
  el.querySelector('[data-why]').onclick = open2; ov.querySelector('.x').onclick = close2; ov.onclick = ev => { if (ev.target === ov) close2(); };
  ov.onkeydown = ev => { if (ev.key === 'Escape') { ev.preventDefault(); close2(); } };
  el.querySelectorAll('.fr-ev').forEach(b => b.onclick = () => { window.__bfReturn = {hash: location.hash || '#front', top: body.scrollTop, p: +b.closest('[data-p]').dataset.p}; window.__hxOpenAfter = {i: +b.dataset.h, hash: '#hot' + day}; document.documentElement.classList.remove('hx-lock'); location.hash = '#hot' + day; });
  el.querySelectorAll('.fr-go').forEach(b => b.onclick = () => { document.documentElement.classList.remove('hx-lock'); window.__bfFocus = {ift: +b.dataset.ift, hash: '#brief' + day}; location.hash = '#brief' + day; });
  const R0 = window.__bfRestore; window.__bfRestore = null;
  if (R0) { open2(); body.scrollTop = R0.top || 0; const p = body.querySelector(`[data-p="${R0.p}"]`); if (p) { setTimeout(() => { if (innerWidth >= 1100 && last()) turn(Math.max(0, Math.floor((p.offsetLeft - body.offsetLeft) / step()))); }, 500); p.classList.add('fr-back'); setTimeout(() => p.classList.remove('fr-back'), 1600); } }
}
window.BRIEF_FRONT = {show, plot, bars, ch, fit, glue, T, L, C, josa, ask};
})();
