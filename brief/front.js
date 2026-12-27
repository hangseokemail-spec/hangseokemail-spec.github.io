/* 석스 브리프 — Front 한 장(2026-12-22 19:06 석스님: 시안의 일간 첫 장 형식으로 교체)
   차트(답이 바뀌는 두 선) → 번호로 이어진 일정 → 오른쪽 고른 일정의 갈림 → 아래 셋(어제 움직인 것 · 총평 핵심 셋 · 지금 값에 살 만한 회사).
   날마다 손대지 않아도 채워진다. 읽는 곳: 판 json(front.meaning·cal_look·nums, brief.ifthen) · desk.js가 읽어 둔 S&P 500 계열·일정 확률·실적 달력
   · regime/verdict.json(답이 바뀌는 선, 최신 호만). 지난 호는 그 판에 적힌 것만 쓴다.
   추천은 브리프가 짓지 않는다(12/22 19:14 석스님 "형식과 로직은 다른거야"): 살지는 pb/board.json(core/pb/policy.py)의 답과 순위 그대로,
   실을 몫과 파는 선은 ta/data/t/<티커>.json detail.trend의 share[1](새로 살 때의 몫)과 line 그대로, 추세 쪽은 ta/data/team.json(열 규칙)의 차례 그대로. S&P 500 안에서만.
   기준일이 어긋나거나 읽지 못한 값은 짐작하지 않고 '–'와 '몫 미확인'으로 둔다.
   판이 주면 먼저 쓰는 칸(없어도 됨): front.meaning.headline(두 문장 45자 안) · front.meaning.keys[3]{h,t} · cal_look.<키>.branch[]{if,then} */
(() => {
const DAY = 864e5, dn = s => Date.parse(s + 'T00:00:00Z') / DAY, iso = d => new Date(d).toISOString().slice(0, 10), kst = t => new Date(t.getTime() + 9 * 36e5);
const C = {ink: '#14232e', mute: '#5b6b75', up: '#c62f2f', dn: '#2456c8', rule: '#cbd5d9', hair: '#e6ecee'};
// 답의 색 [글자와 선, 구역 바탕]: 산다 초록, 기다린다 노랑, 줄이거나 사지 않는다 빨강(석스님 2026-12-24, 타점과 펀더멘털 저울도 같다). 오름과 내림은 C.up·C.dn 그대로
const ANS = {buy: ['#0b8a4b', '#e6f4ec'], wait: ['#8a5f00', '#fdf3da'], stop: ['#d6332a', '#fbecea']};
const n0 = v => Math.round(v).toLocaleString('en-US'), sg = (v, d = 1) => pct(v, d);

/* ---------- 그림 도우미(실적·ETF도 같이 씀) ---------- */
// 흰 테두리(o.h)는 같은 글을 한 번 더 깔아서 만든다 — paint-order는 아이패드 사파리에서 글자 획을 지우는 일이 있었다(12/22 석스님)
const T = (x, y, t, o = {}) => { const a = `x="${(+x).toFixed(1)}" y="${(+y).toFixed(1)}" font-size="${o.s || 14}" font-weight="${o.w || 600}" text-anchor="${o.a || 'start'}"`, hc = o.h === 1 ? '#fff' : o.h;
  return (o.h ? `<text ${a} fill="${hc}" stroke="${hc}" stroke-width="5" stroke-linejoin="round" aria-hidden="true">${esc(t)}</text>` : '') + `<text ${a} fill="${o.f || C.ink}">${esc(t)}</text>`; };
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
    const cap = o.cap || Infinity, s = Math.min(H / rows.length, o.max || 46), v = rows.map(r => Math.max(-cap, Math.min(cap, r[1]))), mx = Math.max(0, ...v), mn = Math.min(0, ...v);
    const NL = Math.min(o.name || 112, W * .36), pad = 64, room = W - NL - (mn < 0 ? pad : 0) - (mx > 0 ? pad : 0), k = room / ((mx - mn) || 1), z = NL + (mn < 0 ? pad : 0) - mn * k, fs = Math.min(o.max && s > 44 ? 17 : 15, Math.max(13, s * .62));
    return rows.map(([n, x, b, tk, ko], i) => { const y = s * (i + .5), w = Math.max(1.5, Math.abs(v[i]) * k), c = x > 0 ? C.up : x < 0 ? C.dn : C.mute;
      const nm = T(0, y + 5, n, {s: fs, w: b ? 800 : 600}), CL = window.CoLink, co = !CL ? '' : tk && CL.has(tk) ? tk : CL.of(n);
      return (co ? `<a class="co-s" href="${CL.url(co)}" target="_blank" rel="noopener" aria-label="${esc(ko || n)}, TOP100에서 보기"><rect x="0" y="${(y - s / 2).toFixed(1)}" width="${NL.toFixed(1)}" height="${s.toFixed(1)}" fill="transparent"/>${nm}</a>` : nm) + `<rect x="${(x < 0 ? z - w : z).toFixed(1)}" y="${(y - s * .3).toFixed(1)}" width="${w.toFixed(1)}" height="${(s * .6).toFixed(1)}" rx="2" fill="${c}" fill-opacity="${b ? 1 : .78}"/>` + (Math.abs(x) > cap ? `<path d="M${(z + (x < 0 ? -1 : 1) * (w - 12)).toFixed(1)} ${(y + s * .36).toFixed(1)}l5 ${(-s * .72).toFixed(1)}M${(z + (x < 0 ? -1 : 1) * (w - 12) + 5).toFixed(1)} ${(y + s * .36).toFixed(1)}l5 ${(-s * .72).toFixed(1)}" stroke="#fff" stroke-width="2.4"/>` : '') + T(x < 0 ? z - w - 6 : z + w + 6, y + 5, sg(x, o.dp ?? 1), {a: x < 0 ? 'end' : 'start', w: 760, f: c, s: fs}); }).join('') + L(z, 0, z, s * rows.length, C.ink, 1);
  };
}
// 글이 넘치면 글자를 한 단씩 줄이고(lo까지), 그래도 넘치면 덜 급한 것(.opt)을 뒤에서부터 숨기고, 끝으로 14px까지 줄인다 — 칸 안 스크롤을 만들지 않는다
// 줄 맞춤(evenfit)이 줄을 굳혀 둔 채 글자 크기를 바꾸면 옆이 잘린다: 풀고 → 크기를 정하고 → 다시 맞춘다.
// 칸 전체의 글자 크기를 조금씩(2px 안) 바꿔 보고, 넘치지 않으면서 낱말 사이가 가장 덜 벌어지는 크기를 쓴다(문단마다 크기가 달라지지 않게)
function fit(box, hi = 17, lo = 14) {
  if (!box || !box.clientHeight) return; const TF = window.TextFit && TextFit.on && TextFit.run ? TextFit : null; if (!TF) return fit0(box, hi, lo);
  const loosen = () => box.querySelectorAll('[data-ef]').forEach(TF.reset), over = () => box.scrollHeight > box.clientHeight + 1, worst = () => window.EvenFit && EvenFit.loose ? Math.max(0, ...[...box.querySelectorAll('p,li')].map(EvenFit.loose)) : 0;
  loosen(); fit0(box, hi, lo); if (box.classList.contains('spill') || box.classList.contains('tight')) return TF.run(box);
  const f0 = parseFloat(box.style.getPropertyValue('--fs')) || hi; let top = null, f = f0;
  const go = x => { loosen(); f = x; box.style.setProperty('--fs', x + 'px'); TF.run(box); };
  for (let x = f0; x >= Math.max(lo, f0 - 2); x -= .25) { go(x); if (over()) continue; const v = worst() * 100 + (f0 - x) * 1.2; if (!top || v < top[0]) top = [v, x]; if (v < 3) break; }
  if (!top) { loosen(); fit0(box, Math.max(lo, f0 - 1), lo); TF.run(box); } else if (top[1] !== f) go(top[1]);
}
function fit0(box, hi, lo) {
  if (!box || !box.clientHeight) return; const over = () => box.scrollHeight > box.clientHeight + 1;
  box.classList.remove('spill', 'tight'); box.querySelectorAll('.opt').forEach(x => x.hidden = false);
  const size = f => box.style.setProperty('--fs', f + 'px');
  for (let f = hi; f >= lo; f -= .5) { size(f); if (!over()) return; }
  for (const x of [...box.querySelectorAll('.opt')].reverse()) { const h = box.scrollHeight; x.hidden = true; if (!over()) return; if (box.scrollHeight === h) x.hidden = false; }   // 숨겨도 높이가 안 줄면(옆 단이 더 길면) 그대로 보인다
  for (let f = lo - .5; f >= 14; f -= .5) { size(f); if (!over()) return; }
  box.classList.add('tight'); if (!over()) return;   // 먼저 줄 사이와 칸 여백을 줄인다
  box.classList.add('spill');   // 끝내 안 들어가는 날: 못 읽는 글이 생기느니 그 칸만 굴린다
}
const ask = fn => { let t; const go = () => { clearTimeout(t); t = setTimeout(fn, 60); }; return go; };

// 글자에서 줄을 바꾸는 좁은 칸(index.html data-chars): '12월'이 '12|월'로 갈라지지 않게 숫자와 바로 뒤 한글을 붙인다
const glue = root => { if (!root) return; const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT), a = []; while (w.nextNode()) a.push(w.currentNode);
  a.forEach((n, i) => { let s = n.data.replace(/([\d%])(?=[가-힣])/g, '$1\u2060'); const p = a[i - 1]; if (p && /^[가-힣]/.test(s) && /[\d%]$/.test(p.data) && p.parentElement.closest('p,li,h1,h2,h3,dd,td,div') === n.parentElement.closest('p,li,h1,h2,h3,dd,td,div')) s = '\u2060' + s; if (s !== n.data) n.data = s; }); };

/* ---------- 말 다듬기 ---------- */
function josa(w, a, b) { // 받침 있으면 a, 없으면 b
  const c = String(w).replace(/[)\]'"’”%]+$/, '').slice(-1), k = c.charCodeAt(0);
  const has = k >= 0xac00 && k <= 0xd7a3 ? (k - 0xac00) % 28 > 0 : /\d/.test(c) ? '013678'.includes(c) : /[lmnrLMNR]/.test(c); return w + (has ? a : b); }
const sents = s => String(s || '').split(/(?<=[다요까][.?!])\s+/).map(x => x.trim()).filter(Boolean);
const branchOf = s => { const m = /^((?:.{0,90}?[가-힣])?[가-힣]면),?\s+(.{6,})$/.exec(s); return m && !/(^|[^가-힣])[가-힣]?(반|화|측|국|장|표|전|정|지|이)면$/.test(m[1]) ? {if: m[1], then: m[2]} : null; };
const dayWord = (d, now) => { const k = dn(d) - dn(now); return k === 0 ? '오늘' : k === 1 ? '내일' : k === 2 ? '모레' : `${+d.slice(5, 7)}월 ${+d.slice(8)}일`; };
const hourWord = t => { if (t === '00:00' || !/^\d\d:\d\d$/.test(t || '')) return ''; const h = +t.slice(0, 2), m = +t.slice(3), w = h < 6 ? '새벽' : h < 12 ? '아침' : h < 18 ? '낮' : h < 21 ? '저녁' : '밤'; return `${w} ${h % 12 || 12}시${m ? ` ${m}분` : ''}`; };
const wkd = d => '일월화수목금토'[new Date(d + 'T00:00:00Z').getUTCDay()];

/* ---------- 다가오는 일정 ---------- */
const NM = {AVGO: '브로드컴', COST: '코스트코', ORCL: '오라클', MU: '마이크론', ADBE: '어도비', NKE: '나이키', LEN: '레나', FDX: '페덱스', ACN: '액센츄어'};
function cpiRows(p) { // 누적 확률('+3.3% 위') → 값마다의 확률
  const a = Object.entries(p || {}).map(([k, v]) => [parseFloat(k.replace(/[^\d.+-]/g, '')), +v]).filter(x => isFinite(x[0]) && isFinite(x[1])).sort((x, y) => x[0] - y[0]); if (a.length < 3) return [];
  const out = a.slice(1).map((x, i) => [x[0], Math.max(0, a[i][1] - x[1])]); out.unshift([a[0][0], Math.max(0, 1 - a[0][1])]); const z = a[a.length - 1]; out.push([z[0] + .1, Math.max(0, z[1])]);   // 맨 끝 값보다 위일 확률도 한 칸
  const top = out.reduce((m, x, i) => x[1] > out[m][1] ? i : m, 0), lo = Math.max(0, top - 2), hi = Math.min(out.length - 1, top + 2), mid = out.slice(lo, hi + 1).map(x => x.slice());
  mid[0][1] += out.slice(0, lo).reduce((s, x) => s + x[1], 0); mid[mid.length - 1][1] += out.slice(hi + 1).reduce((s, x) => s + x[1], 0);
  return mid.map(([v, q], i) => [`${v.toFixed(1)}%${i === 0 ? ' 이하' : i === mid.length - 1 ? ' 이상' : ''}`, q]); }
const avg = (a, b) => a == null ? b : b == null ? a : (a + b) / 2;
function oddsOf(id, ev, hist) {
  const k = (ev.kalshi || {}).p, p = (ev.polymarket || {}).p;
  if (/^fomc/.test(id)) { const f = (x, y) => { const g = r => r ? Object.entries(r).reduce((s, [n, v]) => s + (n.startsWith(x) ? v : 0), 0) : null; return avg(g(y[0]), g(y[1])); };
    const now = [k, p], old = (hist || []).slice(-6)[0], up = f('hike', now), was = old ? f('hike', [old[1], old[2]]) : null; if (up == null || !isFinite(up)) return null;
    return {rows: [['올림', up], ['그대로', f('hold', now)], ['내림', f('cut', now)]], say: was != null && old[0] !== (hist || []).slice(-1)[0][0] ? `예측 시장은 이번에 금리를 올릴 확률을 ${Math.round(up * 100)}%로 본다. ${sdate(old[0])}에는 ${Math.round(was * 100)}%였다.` : `예측 시장은 이번에 금리를 올릴 확률을 ${Math.round(up * 100)}%로 본다.`}; }
  const rows = cpiRows(k || p); if (!rows.length) return null; const top = rows.reduce((a, b) => b[1] > a[1] ? b : a);
  return {rows, say: `1년 전보다 얼마나 올랐는지를 본다. 예측 시장에서 가능성을 가장 높게 보는 값은 ${top[0]}다.`};
}
function events(F, BB, ed, latest, fork, now) {
  const out = [], look = F.cal_look || {}, d = BB && BB.d || {}, from = ed, add = o => { if (!out.some(x => x.d === o.d && (x.what === o.what || x.id === o.id))) out.push(o); };
  const ec = latest && d.ec && Array.isArray(d.ec.cols) && Array.isArray(d.ec.rows) ? d.ec : null, ix = ec ? Object.fromEntries(ec.cols.map((c, i) => [c, i])) : {};
  const korDay = r => r[ix.hour] === 'amc' ? iso((dn(r[ix.date]) + 1) * DAY) : r[ix.date];
  Object.entries(look).forEach(([id, v]) => {
    const text = typeof v === 'string' ? v : (v && (v.text || v.why)) || '', when = v && v.when; let day = '', t = '', what = v && v.what || '';
    const m = /^(\d{4}-\d{2}-\d{2})(?:[ T](\d{2}:\d{2}))?/.exec(when || ''); if (m) { day = m[1]; t = m[2] || ''; }
    let body = text; const m2 = /^한국 시각 (\d{1,2})\/(\d{1,2})\([월화수목금토일]\)\s*(아침|밤|새벽)?,?\s*([^.]*\.)\s*/.exec(text);
    if (!day && m2) { day = `${+ed.slice(0, 4) + (ed.slice(5, 7) === '12' && +m2[1] === 1 ? 1 : 0)}-${m2[1].padStart(2, '0')}-${m2[2].padStart(2, '0')}`; t = m2[3] === '밤' ? '밤' : '아침'; body = text.slice(m2[0].length); }
    if (!day && ec && /^[A-Z.]{1,5}$/.test(id)) { const r = ec.rows.find(r => r[ix.symbol] === id && korDay(r) >= from); if (r) { day = korDay(r); t = r[ix.hour] === 'amc' ? '아침' : '밤'; } }
    if (!day || day < from) return;
    if (!what) what = `${NM[id] || (typeof NAMES === 'object' && NAMES[id]) || id} 실적`;
    const S = sents(body), br = v && Array.isArray(v.branch) ? v.branch : S.map(branchOf).filter(Boolean);
    add({id, d: day, t, what, main: 1, ex: v && (v.expect || v.prev) ? [v.expect && ['예상', v.expect], v.prev && ['지난번', v.prev]].filter(Boolean) : null, lead: S.filter(s => !branchOf(s)).join(' '), br: br.slice(0, 2)});
  });
  if (latest) Object.entries((d.ev || {}).events || {}).forEach(([id, e]) => { if (!e || !isFinite(Date.parse(e.close)) || !/^(fomc_next|cpi_yoy_next)$/.test(id)) return;
    const k = kst(new Date(new Date(e.close).getTime() + 6e4)), day = iso(k), o = oddsOf(id, e, ((d.ev || {}).history || {})[id]); if (!o || day < from) return;
    const same = out.find(x => x.d === day && !x.odds && (/^fomc/.test(id) ? /금리|FOMC/ : /소비자물가|CPI/).test(x.what)); if (same) { same.odds = o; return; }
    add({id, d: day, t: k.toISOString().slice(11, 16), what: /^fomc/.test(id) ? '연준 금리 결정' : `${e.month ? +e.month.slice(5) + '월 ' : ''}소비자물가(CPI)`, lead: o.say, br: [], odds: o}); });
  out.sort((a, b) => a.d + (/^\d/.test(a.t) ? a.t : a.t === '아침' ? '07:00' : '22:00') < b.d + (/^\d/.test(b.t) ? b.t : b.t === '아침' ? '07:00' : '22:00') ? -1 : 1);
  const L5 = out.slice(0, 5);
  // 판의 '내일 갈림길'은 그 판 다음 종가 이야기다 — 갈림이 적히지 않은 첫 일정의 이름이 그 글에 나올 때만 붙인다
  const e0 = L5[0]; if (e0 && !e0.br.length && fork && fork.text && dn(e0.d) - dn(ed) <= 1 && String(e0.what).replace(/\([^)]*\)/g, ' ').split(/\s+/).some(w => w.length > 1 && !/^(미국|발표|실적|\d+월)$/.test(w) && fork.text.includes(w))) { const b = sents(fork.text).map(branchOf).filter(Boolean).slice(0, 2); if (b.length) e0.br = b; }
  L5.forEach(e => e.gone = dn(e.d) < dn(now));
  return L5;
}

/* ---------- 답이 바뀌는 선 ---------- */
// 그 선을 넘으면 매크로 앱의 답이 무엇이 되나: 자료(flip.stance)가 있으면 그대로, 없으면 core/regime/engine.py stance()와 같은 규칙
const stOf = f => f.stance && f.stance.entry ? f.stance : f.n_alarm == null ? {entry: 'wait', holder: 'hold'} : /^(down|deadcat|hold)$/.test(f.id) ? (f.n_alarm >= 3 ? {entry: 'avoid', holder: 'trim'} : {entry: 'wait', holder: 'hold'}) : {entry: f.n_alarm >= 3 ? 'wait' : 'buy', holder: 'hold'};
function gates(V, e, latest, close) {
  if (latest && V && Array.isArray(V.flips) && Math.abs(dn(V.asof) - dn(String(e.asof).slice(0, 10))) <= 4) {
    const up = V.flips.filter(f => f.side === '위' && f.price > close).sort((a, b) => a.price - b.price)[0], lo = V.flips.filter(f => f.side === '아래' && f.price < close).sort((a, b) => b.price - a.price)[0], st = V.stance || {};
    const buy = f => !!f && stOf(f).entry === 'buy', act = f => { const n = stOf(f); return n.holder !== 'hold' && n.holder !== st.holder ? '줄인다' : n.entry === 'buy' ? (st.entry === 'buy' ? '계속 산다' : '새로 산다') : n.entry === 'avoid' ? '사지 않는다' : st.entry === 'buy' ? '새로 사기를 멈춘다' : '계속 기다린다'; }, tone = s => /줄인다|사지 않는다/.test(s) ? 'stop' : /(새로|계속) 산다/.test(s) ? 'buy' : 'wait', d = f => f.days > 1 ? ` ${['', '', '이틀', '사흘'][f.days] || f.days + '일'}` : ' 하루';
    return {V, st, up: up && {p: up.price, h: up.id === 'bottom' ? '바닥 확인' : '추세 상승', a: act(up), k: tone(act(up)), n: `위에서${d(up)}`, buy: buy(up)},
      lo: lo && {p: lo.price, h: lo.id === 'deadcat' ? '헛반등' : '추세 하락', a: act(lo), k: tone(act(lo)), n: `아래에서${d(lo)}`}, mid: st.entry === 'buy' ? '이 사이에서는 그대로 산다' : st.entry === 'avoid' ? '이 사이에서는 사지 않는다' : '이 사이에서는 기다린다'};
  }
  const R = ((e.brief || {}).ifthen || []).filter(r => r && r.series === 'spx' && r.value), up = R.filter(r => /^>/.test(r.op) && r.value > close).sort((a, b) => a.value - b.value)[0], lo = R.filter(r => /^</.test(r.op) && r.value < close).sort((a, b) => b.value - a.value)[0];
  const g = r => r && {p: r.value, h: '판단을 바꿀 선', a: '', n: `${sdate(r.by)}까지`}; return {up: g(up), lo: g(lo), mid: ''};
}

/* ---------- 큰 그림 ---------- */
function mainChart(px, G, EV, pick) {
  return (W, H) => {
    const sm = W < 720, B = 30, all = px.slice(sm ? -34 : -58), close = all[all.length - 1][1], vs = all.map(p => p[1]).concat([G.up && G.up.p, G.lo && G.lo.p].filter(Boolean));
    let lo = Math.min(...vs), hi = Math.max(...vs); if (hi === lo) { hi += Math.max(1, hi * .01); lo -= Math.max(1, lo * .01); } const pad = (hi - lo) * .1, low = H - B < 250;   // 낮은 창: 선의 이름과 답과 값을 한 줄로 붙여 서로 겹치지 않게 한다
    if (low) { const k = (hi - lo) / Math.max(20, H - B - 8 - 54); lo -= k * 30; hi += k * 24; } else { lo -= pad * 1.7; hi += pad * 1.3; }
    const cu = ANS[G.up && G.up.k] || [C.up, '#fbecea'], cl = ANS[G.lo && G.lo.k] || [C.dn, '#e9effb'];   // 답이 없는 지난 호의 선은 오름과 내림의 색
    const nx = W * (sm ? .52 : .63), yb = H - B, GL = 46, X = i => GL + i / (all.length - 1) * (nx - GL), Y = v => 8 + (hi - v) / (hi - lo) * (yb - 8), ny = Y(close); let g = '';
    const step = [50, 100, 200, 250, 500].find(s => (hi - lo) / s <= Math.min(6, (H - B) / 26)) || 1000;
    for (let v = Math.ceil(lo / step) * step; v < hi; v += step) { const y = Y(v); if (y > 14 && y < yb - 8) g += L(GL, y, nx, y, C.hair, 1) + T(0, y + 5, n0(v), {s: 14, w: 500, f: '#6d7d86'}); }
    if (G.up) g += `<rect x="${nx}" y="0" width="${W - nx}" height="${Y(G.up.p).toFixed(1)}" fill="${cu[1]}"/>`;
    if (G.lo) g += `<rect x="${nx}" y="${Y(G.lo.p).toFixed(1)}" width="${W - nx}" height="${(yb - Y(G.lo.p)).toFixed(1)}" fill="${cl[1]}"/>`;
    // 달 표시
    let mo = ''; all.forEach((p, i) => { const m = p[0].slice(5, 7); if (m !== mo) { if (mo && X(i) < nx - 40) g += L(X(i), yb, X(i), yb + 5, '#9aa7ae', 1) + T(X(i) + 4, yb + 19, +m + '월', {f: C.mute}); mo = m; } });
    // 일정 자리: 오늘 뒤는 날짜 간격이 아니라 차례대로 같은 간격, 아래 카드와 같은 번호
    const cw = (W - nx) / Math.max(1, EV.length), x0 = nx + Math.max(cw / 2, sm ? 0 : 94), ex = i => EV.length > 1 ? x0 + (W - Math.min(cw / 2, 40) - x0) * i / (EV.length - 1) : x0;   // 첫 줄이 지금 값의 글을 가르지 않게
    const box = [], TB = (x, y, t, o) => { const s = o.s || 14, w = [...String(t)].reduce((a, c) => a + (/[가-힣]/.test(c) ? .9 : c === ' ' ? .28 : .6), 0) * s; box.push([o.a === 'end' ? x - w : x, o.a === 'end' ? x : x + w, y - s, y + s * .35]); return T(x, y, t, o); };   // 일정의 세로선은 글이 있는 자리에서 끊는다
    g += '<!--ev-->';
    g += L(0, yb, W, yb, '#9aa7ae', 1) + L(nx, 0, nx, yb, C.ink, 1);
    // 답이 바뀌는 선은 지난 흐름 위로도 끝까지 그어 어디쯤이었는지 보인다
    const gate = (q, up, top) => { if (!q) return; const [c, tint] = up ? cu : cl, dir = up ? C.up : C.dn; const y = Y(q.p), r = (q.p / close - 1) * 100; g += L(GL, y, nx, y, c, 1.4, 'stroke-dasharray="6 5"') + L(nx, y, W, y, c, 2.6);
      const t1 = q.a ? `${q.h}. ${q.a}` : q.h, t2 = `${n0(q.p)} ${q.n}`, s1 = sm ? 14.5 : 18, bg = up === top ? tint : 1, a = top ? [y - 34, y - 12] : [y + 25, y + 47];
      // 지금 값에서 그 선까지 남은 거리: 점에서 선까지 굵은 막대와 값
      if (Math.abs(y - ny) > 12) g += L(nx, ny, nx, y, dir, 5, 'stroke-opacity=".85"'); g += TB(nx + 12, low ? top ? y - 9 : y + 19 : top ? y - 12 : y + 25, sg(r), {s: sm || low ? 15 : 18, w: 820, f: dir, h: bg});
      if (low) { g += TB(W - 8, top ? y - 9 : y + 19, `${t1} ${n0(q.p)}`, {a: 'end', s: 14, w: 750, f: c, h: bg}); return; }
      if (sm && q.a) { g += TB(W - 8, a[0] - (top ? 18 : 0), q.h, {a: 'end', s: s1, w: 800, f: c}) + TB(W - 8, a[0] + (top ? 0 : 18), q.a, {a: 'end', s: 14, w: 700, f: c}) + TB(W - 8, a[1] + (top ? 0 : 18), n0(q.p), {a: 'end', s: 14, f: c}); return; }
      g += TB(W - 12, a[0], t1, {a: 'end', s: s1, w: 800, f: c, h: bg}) + TB(W - 12, a[1], t2, {a: 'end', s: 15, f: c, h: bg}); };
    const roomUp = G.up && Y(G.up.p) > (sm ? 58 : 46), hp = `<path d="M${all.map((p, i) => X(i).toFixed(1) + ' ' + Y(p[1]).toFixed(1)).join('L')}" fill="none" stroke="${C.ink}" stroke-width="2.8" stroke-linejoin="round" stroke-linecap="round"/>`;
    gate(G.up, true, low || roomUp || !G.up); gate(G.lo, false, !low && !!G.lo && yb - Y(G.lo.p) < (sm ? 78 : 64));   // 바닥에 붙은 선은 글을 선 위에
    if (G.mid && G.up && G.lo && Y(G.lo.p) - Y(G.up.p) > (low ? 24 : 40)) g += TB(W - (sm ? 8 : 12), sm && !low ? ny + 20 : (Y(G.up.p) + Y(G.lo.p)) / 2 + 5, G.mid, {a: 'end', s: sm ? 14 : 15.5, w: 650, f: '#2c3d48', h: 1});
    g += hp;
    const val = all.map(p => p[1]), ih = val.indexOf(Math.max(...val)), il = val.indexOf(Math.min(...val)), lab = i => `${+all[i][0].slice(5, 7)}월 ${+all[i][0].slice(8, 10)}일 ${n0(val[i])}`, an = i => X(i) < 70 ? 'start' : X(i) > nx - 70 ? 'end' : 'middle';
    if (ih < all.length - 3) g += `<circle cx="${X(ih)}" cy="${Y(val[ih])}" r="3.5" fill="${C.ink}"/>` + T(X(ih), Y(val[ih]) - 10, lab(ih), {a: an(ih), h: 1, f: '#2c3d48'});
    if (il < all.length - 1) g += `<circle cx="${X(il)}" cy="${Y(val[il])}" r="3.5" fill="${C.ink}"/>` + T(X(il), Y(val[il]) + 21, lab(il), {a: an(il), h: 1, f: '#2c3d48'});
    const up2 = G.lo && Y(G.lo.p) > ny ? Math.max(0, Math.min(25 - (Y(G.lo.p) - ny), G.up ? ny - Y(G.up.p) - 18 : 99)) : 0;   // 아래 선에 바짝 붙은 날은 값과 날짜를 위로 올린다
    const dn2 = !up2 && G.up ? Math.max(0, Math.min(19 - (ny - Y(G.up.p)), G.lo ? Y(G.lo.p) - ny - 25 : 99)) : 0;   // 위 선에 바짝 붙은 날은 아래로 내린다
    g += `<circle cx="${nx}" cy="${ny.toFixed(1)}" r="7" fill="${C.ink}" stroke="#fff" stroke-width="3"/>` + (low && G.up && G.lo ? TB(nx + 12, Math.max(Y(G.up.p) + 16, Math.min(Y(G.lo.p) - 5, ny + 5)), n0(close), {s: 15, w: 800, h: 1}) : sm ? TB(nx + 12, ny - 3 + Math.min(8, dn2), n0(close), {s: 15, w: 800, h: 1}) : TB(nx + 14, ny + 2 - up2 + dn2, n0(close), {s: 17, w: 800, h: 1}) + TB(nx + 14, ny + 19 - up2 + dn2, `${sdate(all[all.length - 1][0])} 종가`, {s: 14, w: 650, h: 1, f: C.mute}));
    if (!sm && EV[pick]) { const a = ex(pick), b = W / EV.length * (pick + .5), m = H + 6; g += `<path d="M${a.toFixed(1)} ${yb}V${m}H${b.toFixed(1)}V${H + 22}" fill="none" stroke="${C.ink}" stroke-width="2" stroke-linejoin="round"/>`; }   // 고른 번호와 아래 카드를 한 줄로 잇는다
    EV.forEach((q, i) => { const x = ex(i), on = i === pick; g += `<g data-e="${i}" style="cursor:pointer"><circle cx="${x.toFixed(1)}" cy="${yb}" r="${on ? 13 : 11}" fill="${on ? C.ink : '#fff'}" stroke="${on ? C.ink : '#7a8992'}" stroke-width="1.5"/>` + T(x, yb + 5, i + 1, {a: 'middle', w: 800, f: on ? '#fff' : C.ink}) + '</g>'; });
    let ev = ''; EV.forEach((q, i) => { const x = ex(i), on = i === pick; let y = 0; box.filter(b => b[0] - 5 < x && x < b[1] + 5).map(b => [b[2] - 3, b[3] + 3]).concat([[yb, yb]]).sort((a, b) => a[0] - b[0]).forEach(([a, b]) => { if (a > y + 2) ev += L(x, y, x, a, on ? C.ink : '#b9c5ca', on ? 1.5 : 1, on ? '' : 'stroke-dasharray="2 5"'); y = Math.max(y, b); }); });
    return g.replace('<!--ev-->', ev);
  };
}

/* ---------- 총평 핵심 셋 ---------- */
function keysOf(M) {
  const given = Array.isArray(M.keys) ? M.keys.filter(Boolean) : []; if (given.length) return given.slice(0, 3).map(k => typeof k === 'string' ? {h: k, t: ''} : {h: k.h || k.t || '', t: k.h ? k.t || '' : ''});
  const P = lines(M.why), pick = P.filter(p => /^(첫째|둘째|셋째),/.test(p)), src = pick.length >= 3 ? pick : P.slice(1, 4);
  return src.slice(0, 3).map(p => { const S = sents(p.replace(/^(첫째|둘째|셋째|먼저|결론부터 말하면|그래서),?\s*/, '')); return {h: S[0] || '', t: S[1] || ''}; });
}
/* ---------- 어제 움직인 것 — 총평과 핫이슈에 나온 숫자 가운데 하루 등락만 ---------- */
// 막대의 이름은 티커로 통일한다(12/27 10:05 석스님 "티커로 통일"). 한국말 이름은 읽어 주는 글에만 쓴다
const TKN = {NVDA: '엔비디아', MSFT: '마이크로소프트', AAPL: '애플', GOOGL: '알파벳', AMZN: '아마존', META: '메타', TSLA: '테슬라', AMD: 'AMD', AVGO: '브로드컴', MU: '마이크론', AMAT: '어플라이드', LRCX: '램리서치', KLAC: 'KLA', ASML: 'ASML', TSM: 'TSMC', ORCL: '오라클', PANW: '팔로알토', CRWD: '크라우드스트라이크', FTNT: '포티넷', OKTA: '옥타', NFLX: '넷플릭스', CAT: '캐터필러', GEV: 'GE 버노바', GM: 'GM', SPCX: '스페이스X', INTC: '인텔', DELL: '델', KKR: 'KKR', BX: '블랙스톤', APO: '아폴로', LEN: '레나', NKE: '나이키', LLY: '일라이 릴리', XLF: '금융 업종', XLU: '유틸리티 업종', XLE: '에너지 업종', XLV: '헬스케어 업종', XLK: '정보기술 업종', CIBR: '보안 업종', IWM: '중소형주', RSP: 'S&P 동일가중', ANT: '앤트로픽', FXI: '중국 대형주', ICE: '인터컨티넨탈익스체인지', LMT: '록히드 마틴', CDNS: '케이던스', SNPS: '시놉시스', SNDK: '샌디스크', S: '센티넬원', ZS: '지스케일러', NET: '클라우드플레어', MRVL: '마벨', QCOM: '퀄컴', TXN: '텍사스 인스트루먼트', WDC: '웨스턴디지털', STX: '시게이트', ARM: 'Arm', ANET: '아리스타', VRT: '버티브', PLTR: '팔란티어', CSCO: '시스코', CRM: '세일즈포스', NOW: '서비스나우', ADBE: '어도비', IBM: 'IBM', COST: '코스트코', WMT: '월마트', HD: '홈디포', UNH: '유나이티드헬스', JPM: 'JP모건', GS: '골드만삭스', BAC: '뱅크오브아메리카', XOM: '엑손모빌', CVX: '셰브론', BA: '보잉', GE: 'GE 에어로', CRWV: '코어위브', COIN: '코인베이스', MRNA: '모더나', ACN: '액센츄어', LITE: '루멘텀', COHR: '코히어런트', CIEN: '시에나', GLW: '코닝', DDOG: '데이터독', SNOW: '스노우플레이크', HPE: 'HPE', SMCI: '슈퍼마이크로'};
function movesOf(N) {
  const seen = new Set(), all = Object.values(N).filter(n => n && typeof n.v === 'number' && /^(px:[A-Z.]+|spx|sox|ndx|iwm|smh)\|d1\|pct/.test(n.tok || '')).map(n => { const k = n.tok.split('|')[0].replace('px:', ''); return [k === 'spx' ? 'S&P 500' : k === 'sox' ? '반도체 지수' : k === 'ndx' ? '나스닥 100' : k === 'iwm' ? '중소형주' : k === 'smh' ? '' : k, n.v, k === 'spx', k, TKN[k] || k]; }).filter(r => r[0] && !seen.has(r[0]) && seen.add(r[0]));
  const spx = all.find(r => r[2]), rest = all.filter(r => !r[2]).sort((a, b) => b[1] - a[1]); if (rest.length < 3) return null;
  const k = rest.length > 7 ? [...rest.slice(0, 3), ...rest.slice(-4)] : rest, rows = (spx ? [...k, spx] : k).sort((a, b) => b[1] - a[1]), hi = rows[0], lo = rows[rows.length - 1];
  const t = hi[1] > 0 && lo[1] < 0 ? `${josa(hi[0], '이', '가')} 끌고 ${josa(lo[0], '이', '가')} 밀렸다` : hi[1] > 0 ? `${josa(hi[0], '이', '가')} 가장 많이 올랐다` : `${josa(lo[0], '이', '가')} 가장 많이 내렸다`;
  return {rows, t};
}

/* ---------- 석스 콜 — 사세요와 파세요, 티커만 10개까지(12/27 석스님) ----------
   답과 순서는 석스 콜(pb/app.js)의 '사세요', '파세요' 목록을 그대로 옮긴다. 여기서 새로 판단하지 않는다.
   mt(두 AI 확인이 남은 회사)는 사세요가 아니고, hc(확인 중)는 아직 답이 없는 회사라 뺀다. 파세요에는 '일부 파세요'도 들어 있다. */
let RP = null;
const recLoad = () => RP = RP || get('../pb/board.json').catch(() => null).then(x => { if (!x) RP = null; return x; });   // 못 읽었으면 다음에 다시 읽는다
function recOf(PB) {
  if (!PB || !Array.isArray(PB.rows) || !validDay(PB.asof)) return null;
  const by = (k, f) => PB.rows.filter(r => r[k] && f(r)).sort((a, b) => a[k].rank - b[k].rank);
  return {asof: PB.asof, buy: by('buy', r => r.buy.a === 'buy' && !r.mt), sell: by('sell', r => !r.hc && ['sell', 'trim'].includes(r.sell.a))};
}

/* ---------- 타점 차트 크게(12/22 석스님 카드 B: Front 차트는 그대로, 누르면 타점 앱의 차트 부품으로 S&P 500(SPY) 봉 차트) ----------
   부품은 ta/chart.js 그대로 빌려 쓴다. 판 날짜(asof)까지만 잘라 그려 지난 호는 그날 차트로 남는다. */
let TA = null;
const taLib = () => TA = TA || new Promise((ok, no) => { if (window.seoksChart) return ok(); const x = document.createElement('script'); x.src = '/ta/chart.js?v=' + Date.now().toString(36).slice(0, -4); x.onload = ok; x.onerror = () => { TA = null; no(new Error('ta/chart.js')); }; document.head.append(x); });
async function taOpen(asof) {
  try {
    const [, j] = await Promise.all([taLib(), get('/ta/data/t/SPY.json')]); const c = j && j.chart; if (!c || !Array.isArray(c.t)) throw new Error('SPY 자료 없음');
    const n = c.t.filter(d => String(d).slice(0, 10) <= asof).length, o = {}; Object.keys(c).forEach(k => o[k] = Array.isArray(c[k]) && c[k].length === c.t.length ? c[k].slice(0, n) : c[k]);
    const box = document.createElement('div'); box.style.cssText = 'position:fixed;left:-9999px;top:0;width:600px;height:300px'; document.body.append(box);
    const k = window.seoksChart(box, {...j, chart: o, subject: {...j.subject, name: 'S&P 500'}}, {size: 'mini', spy: o}); k.open();
    const d = document.querySelector('dialog.skc-d:last-of-type'); const bye = () => { k.destroy(); box.remove(); }; if (d) d.addEventListener('close', bye, {once: true}); else bye();
  } catch (err) { console.warn('[첫 장] 타점 차트', err); location.href = '/ta/#SPY'; }
}

/* ---------- 한 쪽 ---------- */
// 한 쪽으로 보이는 창: 컴퓨터와 아이패드(가로, 세로). 휴대폰은 읽을 만한 글자 크기로 다 담을 수 없어 아래로 이어 읽는다
const onePage = () => innerWidth >= 1100 || innerWidth >= 760 && innerHeight >= 900;

/* ---------- 그리기 ---------- */
let ST = null, seq = 0;
async function show(el, e, o) { // o = {date, active, head, ev, ift, fby, earnN, BB}
  const F = e.front || {}, N = e.nums || {}, M = F.meaning || {}, H = F.hot || [], ed = String(e.edition || e.date).slice(0, 10), asof = String(e.asof || '').slice(0, 10), my = ++seq;
  const latest = D.bidx && D.bidx.latest ? ed >= D.bidx.latest : !o.date, BB = o.BB;
  const V = latest ? await get('../regime/verdict.json').catch(() => null) : null;
  if (!o.active() || my !== seq) return;
  const px = (BB ? (BB.serL ? BB.serL('spx', N) : BB.ser('spx')) : []).filter(p => Array.isArray(p) && isFinite(p[1]) && p[1] > 0 && String(p[0]).slice(0, 10) <= asof).map(p => [String(p[0]).slice(0, 10), +p[1]]), okPx = px.length > 1, close = px.length ? px[px.length - 1][1] : 0;
  const now = latest ? iso(kst(new Date())) : ed, EV = events(F, BB, ed, latest, M.fork, now), G = okPx ? gates(V, e, latest, close) : {}, K = keysOf(M), mv = movesOf(N);
  let pick = EV.findIndex(x => !x.gone && x.main && x.br.length && x.id !== EV[0].id); if (pick < 0) pick = EV.findIndex(x => !x.gone); if (pick < 0) pick = 0;
  const hb = EV[pick], short = w => String(w).replace(/^미국\s*/, '').replace(/\s*\([^)]*\)/g, '');
  // 제목: 판이 주면 그대로, 오늘 호는 규칙(고비가 될 일정 + 답이 바뀌는 선), 지난 호는 그 판의 첫 문장
  const line = String(M.line || ''), s0 = sents(line.replace(/\s[—–]\s/, '. ')), h1 = M.headline ? fillNums(M.headline, N)
    : latest && hb && G.V && G.up ? `${esc(dayWord(hb.d, now))} ${/새벽|아침/.test(hourWord(hb.t)) ? '아침' : /^\d|밤/.test(hb.t) && !/낮/.test(hourWord(hb.t)) ? '밤' : ''} ${esc(josa(short(hb.what), '이', '가'))} 고비다.<br>${G.st.entry === 'buy' ? (G.lo ? `${josa(n0(G.lo.p), '이', '가')} 깨지기 전에는 지수를 사도 된다` : '지금은 지수를 새로 사도 된다') : G.up.buy ? `${josa(n0(G.up.p), '을', '를')} 넘기 전에는 지수를 새로 사지 않는다` : '아직은 지수를 새로 사지 않는다'}`
    : fillNums(s0[0] || line, N);
  const EN = {buy: '새로 산다', wait: '새로 사지 않고 기다린다', avoid: '사지 않는다'}, HO = {hold: '그대로 둔다', trim: '줄인다', sell: '매도한다'};
  const todo = G.V ? [...(M.headline || !hb || !G.up ? [['지수', EN[G.st.entry] || '기다린다']] : []), ['새로 살 회사', '석스 콜을 불러오는 중', 1], ['보유 주식', HO[G.st.holder] || '그대로 둔다'], ['다시 볼 때', hb ? `${dayWord(/^\d/.test(hb.t) && +hb.t.slice(0, 2) > 7 || hb.t === '밤' ? iso((dn(hb.d) + 1) * DAY) : hb.d, now)} 아침, 새 종가로` : '내일 아침, 새 종가로']]
    : [['그날의 전망', ({bullish: '강세', bull: '강세', positive: '긍정', neutral: '중립', bearish: '약세', bear: '약세', negative: '부정', cautious: '조심'})[M.stance] || esc(M.stance || '중립')], ['S&P 500', close ? n0(close) : '–'], ['그날의 국면', esc(String(((e.brief || {}).regime || {}).name || '–').split(/\s[—–]\s/)[0])]];
  const cn = F.contra && (F.contra.text || F.contra);
  const fkD = /(\d{1,2}\/\d{1,2})\([월화수목금토일]\)/.exec((M.fork && M.fork.text) || ''), fkN = fkD ? `${fkD[1]} 종가의 갈림길` : '다음 갈림길';
  const day = o.date && validDay(ed) ? '/' + ed : '';
  let cal = ''; try { cal = latest && BB && BB.cal ? BB.cal(F.cal_look) : ''; } catch (err) { console.warn('[첫 장] 일정 달력', err); }   // 이번 주 큰 지표와 실적 전부는 창으로
  const hx = (okPx ? '<button type="button" class="fr-hot" data-ta>S&amp;P 500 봉 차트 ›</button>' : '') + (cal ? '<button type="button" class="fr-hot" data-cal>이번 주 일정 전체 ›</button>' : '') + (o.earnN ? `<a class="fr-hot" href="#earn${day}">최근 7일 어닝콜 ${o.earnN}건 ›</a>` : ''), hd = hx ? o.head.replace(/<\/p>\s*$/, `<span class="fr-hs">${hx}</span></p>`) : o.head;
  el.innerHTML = `${hd}<div class="nf">
    <header class="nf-lead"><h1 class="nf-h" data-textfit="off">${String(h1 || '총평 빠짐').replace(/<br>/g, ' <br>')}</h1></header>
    <dl class="nf-do">${todo.map(([a, b, c]) => `<div><dt>${a}</dt><dd${c ? ' data-call' : ''}>${b}</dd></div>`).join('')}</dl>
    <div class="nf-mid">
      <section class="nf-main" aria-label="S&amp;P 500과 다가오는 일정">${okPx ? ch('nf-ch', 'S&P 500 석 달 흐름과 판단이 바뀌는 선') : '<div class="empty">지수 흐름을 읽지 못했습니다. 잠시 뒤 다시 열어 주세요.</div>'}
        ${EV.length ? `<ol class="nf-ev" style="--n:${EV.length}">${EV.map((q, i) => `<li><button type="button" data-e="${i}" aria-pressed="false"${q.gone ? ' class="gone"' : ''} data-textfit="off"><span class="a"><i>${i + 1}</i><b class="num">${+q.d.slice(5, 7)}/${+q.d.slice(8)}</b><em>${wkd(q.d)}</em><u>${q.gone ? '지남' : ['오늘', '내일', '모레'][dn(q.d) - dn(now)] || `${dn(q.d) - dn(now)}일 뒤`}</u></span><span class="w">${esc(short(q.what)).replace(/·(?=\S)/g, '\u2060·\u200b')}</span>${q.odds && q.odds.rows.length ? (r => `<span class="o num">${esc(r[0])} 확률 ${Math.round(r[1] * 100)}%</span>`)(q.odds.rows.reduce((a, b) => b[1] > a[1] ? b : a)) : ''}</button></li>`).join('')}</ol>` : ''}</section>
      <div class="nf-r"><aside class="nf-side" aria-live="polite"></aside></div>
    </div>
    <div class="nf-low">
      <div class="nf-tb" role="group" aria-label="오른쪽 칸에서 볼 것">${[['key', '총평'], ['side', '고른 일정'], ['buy', latest ? '석스 콜' : '반대로 보면'], ['mv', '어제 움직인 것']].filter(x => x[1]).map(([k, n]) => `<button type="button" data-tab="${k}" data-one="${n}" data-two="${k === 'side' ? '일정과 총평' : `${latest ? '석스 콜' : '반대로 보면'}, 어제 움직인 것`}" aria-pressed="false">${n}</button>`).join('')}</div>
      <section class="nf-c nf-mv"><h2 data-textfit="off">${mv ? esc(mv.t) : '어제 움직인 것'}</h2>${mv ? `<p class="sb">${esc(sdate(asof))} 하루 등락률</p>` + ch('nf-bar', '하루 등락률') : '<p class="note">이 판에는 하루 등락률 자료가 부족하다.</p>'}</section>
      <section class="nf-c nf-key"><div class="hd"><h2 data-textfit="off">총평, 세 가지만</h2><button type="button" class="nu-btn" data-why>총평 전문 읽기</button></div><ol>${K.map((k, i) => `<li><i>${i + 1}</i><p><b>${fillNums(k.h, N)}</b>${k.t ? ` <span class="opt">${fillNums(k.t, N)}</span>` : ''}</p></li>`).join('')}</ol></section>
      ${latest ? '<section class="nf-c nf-buy" aria-live="polite"><h2 data-textfit="off">석스 콜</h2><p>답을 불러오는 중입니다.</p></section>'
        : cn ? `<section class="nf-c nf-con"><h2 data-textfit="off">반대로 보면</h2><p>${fillNums(sents(cn).slice(0, 4).join(' '), N)}</p><a class="lk" href="#hot${day}">핫이슈에서 이어 읽기</a></section>` : ''}
    </div></div>
  <div class="nf-ov" hidden><div class="bx" role="dialog" aria-modal="true" aria-label="총평 전문" tabindex="-1"><button type="button" class="x" aria-label="닫기">닫기</button>
    <div class="l"><h2>${fillNums(line, N) || '총평 빠짐'}</h2>${M.fork && M.fork.text ? `<div class="tb" role="group" aria-label="나눠 읽기"><button type="button" data-w="0" aria-pressed="true">총평 전문</button><button type="button" data-w="1" aria-pressed="false">${fkN}</button></div>` : ''}<button type="button" class="nx" hidden></button></div>
    ${M.fork && M.fork.text ? `<div class="fk" hidden><p data-g>${fillNums(M.fork.text, N)}</p>${o.fby || o.ift >= 0 ? `<div class="gx">${o.fby ? `<small>${sdate(o.fby)} 종가로 채점한다</small>` : ''}${o.ift >= 0 ? `<button type="button" class="nu-btn fr-go" data-ift="${o.ift}">Brief 조건에서 보기</button>` : ''}</div>` : ''}</div>` : ''}
    <div class="fr-body" tabindex="0">${M.why ? lines(M.why).map((l, i, A) => { if (i && i === A.length - 1 && fkD && /^내일 갈림길/.test(l)) return ''; /* 옆 탭에 같은 이야기가 더 자세히 있다 */ const k = o.ev(l), S = sents(l), lead = S.length > 2 ? S[0] : ''; return `<p class="lede" data-g data-p="${i}">${lead ? `<strong>${fillNums(lead, N)}</strong> ${fillNums(l.slice(l.indexOf(lead) + lead.length).trim(), N)}` : fillNums(l, N)}${k >= 0 ? ` <button type="button" class="fr-ev" data-h="${k}" aria-label="근거 — 핫이슈 ${esc(H[k].rank || k + 1)}위 자세히">핫이슈 ${esc(H[k].rank || k + 1)}위 ›</button>` : ''}</p>`; }).join('') : '<p class="miss-t">총평 빠짐</p>'}</div></div></div>${cal ? `<div class="nf-ov nf-cal" hidden><div class="bx" role="dialog" aria-modal="true" aria-label="이번 주 일정" tabindex="-1"><button type="button" class="x">닫기</button>${cal}</div></div>` : ''}`;
  let refit = () => {};   // 석스 콜이 채워지면 칸 높이를 한 번 다시 정한다
  if (latest) { const box = el.querySelector('.nf-buy'), live = () => my === seq && box.isConnected;
    const fail = err => { if (err) console.warn('[석스 콜]', err); RP = null; if (live()) box.innerHTML = '<h2>석스 콜</h2><p>답을 읽지 못했습니다. <a href="/pb/">석스 콜에서 직접 보기</a></p>'; };
    recLoad().then(PB => { if (!live()) return; const q = recOf(PB), dd = el.querySelector('[data-call]'); if (!q) { if (dd) dd.textContent = '석스 콜에서 확인'; return fail(); }
      if (dd) dd.textContent = q.buy.length ? `'사세요' ${q.buy.length}곳 외에는 기다린다` : '아직 사지 않고 기다린다';
      const colsOf = n => n <= 5 ? n : Math.ceil(n / 2), grp = (k, n, none) => { const R = q[k]; return `<div class="cg ${k}"><h3>${n}${R.length ? ` <small>${R.length > 10 ? `${R.length}곳 가운데 10곳` : `${R.length}곳`}</small>` : ''}</h3>${R.length ? `<div style="--c:${colsOf(Math.min(10, R.length))}">${R.slice(0, 10).map(r => `<a href="/pb/#${encodeURIComponent(r.t)}" title="${esc(r.n)}" aria-label="${esc(r.n)}, 석스 콜에서 보기">${esc(r.t)}</a>`).join('')}</div>` : `<p>${none}</p>`}</div>`; };
      box.innerHTML = `<div class="hd"><h2 data-textfit="off">석스 콜</h2><a href="/pb/">모두 보기</a></div>${grp('buy', '사세요', '지금은 없다.')}${grp('sell', '파세요', '지금은 없다.')}
        <p class="ft" data-textfit="off">${esc(sdate(q.asof))} 종가 기준${q.sell.some(r => r.sell.a === 'trim') ? ", '일부 파세요' 포함" : ''}</p>`; refit(); }).catch(fail); }
  const side = el.querySelector('.nf-side'), main = el.querySelector('.nf-ch');
  const sideHtml = q => { if (!q) return '<p>이번 주에 예정된 큰 일정이 없다.</p>'; const w = [dayWord(q.d, now), hourWord(q.t) || (q.t === '00:00' ? '' : q.t)].filter(Boolean).join(' '), od = q.odds;
    return `<p class="wh">${esc(w)}${q.gone ? ', 지난 일정' : ''}</p><h2 data-textfit="off">${esc(q.what.replace(/^미국\s*/, ''))}</h2>${q.lead ? `<p class="ld${q.br.length ? ' opt' : ''}">${fillNums(q.lead, N)}</p>` : ''}
      ${q.ex ? `<dl class="ex" data-textfit="off">${q.ex.map(([a, b]) => `<div><dt>${a}</dt><dd>${fillNums(b, N)}</dd></div>`).join('')}</dl>` : ''}
      ${od ? `<div class="od" data-textfit="off">${od.rows.map(([n, p]) => `<div${p === Math.max(...od.rows.map(x => x[1])) ? ' class="t"' : ''}><span>${esc(n)}</span><i><b style="width:${(p * 100).toFixed(0)}%"></b></i><em class="num">${p > 0 && p < .01 ? '1% 미만' : Math.round(p * 100) + '%'}</em></div>`).join('')}</div><p class="ft">예측 시장(칼시, 폴리마켓)의 값${od.rows.length > 3 ? '' : ' 평균'}</p>` : ''}
      ${q.br.length ? `<div class="br">${q.br.map(b => `<div><b data-textfit="off">${fillNums(b.if, N)}</b><p>${fillNums(b.then, N)}</p></div>`).join('')}</div>` : ''}`; };
  const fill = i => { side.innerHTML = sideHtml(EV[i]); glue(side); if (typeof mvBind === 'function') mvBind(side, N, e.asof); };
  /* 한 쪽에 맞추기(12/25 석스님 "스크롤 내리지 않게 … 한페이지로 딱"): 창 크기에서 칸 높이를 먼저 정하고 글을 그 안에 앉힌다.
     글을 자르거나 숨기지 않는다. 15px보다 작아져야 들어가는 창이면 아래 셋과 일정 풀이를 한 칸에 모으고 단추로 고르게 한다(tabs).
     다시 맞추는 때는 창 크기와 글꼴이 바뀔 때뿐이다. 글이 칸 높이를 바꾸고 그 높이가 다시 글을 바꾸면 화면이 끝없이 오르내린다(12/25에 겪음). */
  const nf = el.querySelector('.nf'), hh = el.querySelector('.nf-h'), key = el.querySelector('.nf-key'), con = el.querySelector('.nf-con'), evs = el.querySelector('.nf-ev'), tie = x => { if (window.TextFit && TextFit.nowrap) TextFit.nowrap(x); }, loosen = x => { if (x && window.TextFit && TextFit.on) x.querySelectorAll('p,b,h2').forEach(TextFit.reset); }, all = i => { fill(i); tie(side); return side.scrollHeight; };
  /* 빈 데 없이 채우기(12/27 석스님 "비어보이는 공간 없게 잘 재치해"): 모든 칸에 같은 글자 크기를 정한 뒤, 칸마다 남는 높이를 글자 크기(20.5px까지) → 줄 간격(1.8까지) → 안쪽 상자와 항목 사이 순서로 채운다.
     글을 늘리지 않는다. 비슷한 크기 가운데서는 낱말 사이가 가장 덜 벌어지는 크기를 고른다(양쪽 맞춤이 헐거워 보이지 않게). */
  // 일정 단추: 가장 긴 이름이 정한 높이 안에서 짧은 이름은 글자를 키워 아래가 비지 않게
  const growEv = () => { if (!evs) return; const B = [...evs.querySelectorAll('button')]; B.forEach(b => { b.querySelector('.w').style.fontSize = ''; }); if (!nf.classList.contains('one')) return; const h = evs.offsetHeight; B.forEach(b => { const w = b.querySelector('.w'), f0 = parseFloat(getComputedStyle(w).fontSize); for (let f = f0 + .5; f <= 18; f += .5) { w.style.fontSize = f + 'px'; if (evs.offsetHeight > h || w.scrollWidth > w.clientWidth + 1 || b.scrollHeight > b.clientHeight + 1) { w.style.fontSize = f - .5 + 'px'; break; } } }); };
  const over = x => x.scrollHeight > x.clientHeight + 1, TF1 = () => window.TextFit && TextFit.on && TextFit.run ? TextFit : null;
  const setBox = (x, f, h) => { if (TF1()) x.querySelectorAll('[data-ef]').forEach(TextFit.reset); x.style.setProperty('--fs', f + 'px'); x.style.setProperty('--lh', h); };
  const looseOf = x => window.EvenFit && EvenFit.loose ? Math.max(0, ...[...x.querySelectorAll('p,li,b')].map(EvenFit.loose)) : 0;
  const grow = x => { if (!x || !x.offsetParent || !nf.classList.contains('one') || nf.classList.contains('spill')) return; const T0 = TF1(), f0 = parseFloat(nf.style.getPropertyValue('--fs')) || 15.5, H = [1.8, 1.75, 1.7, 1.65, 1.6, 1.55, 1.5]; x.classList.add('full'); setBox(x, f0, 1.5); if (over(x)) { x.classList.remove('full'); x.style.removeProperty('--fs'); x.style.removeProperty('--lh'); return; }
    let hi = f0; for (let f = f0 + .25; f <= 20.5; f += .25) { setBox(x, f, 1.5); if (over(x)) break; hi = f; }
    let best = null; for (let f = hi; f >= Math.max(f0, hi - 3); f -= .25) { let h = 1.5; for (const q of H) { setBox(x, f, q); if (!over(x)) { h = q; break; } } setBox(x, f, h); if (T0) T0.run(x); if (over(x)) { if (h > 1.5) { h = 1.5; setBox(x, f, h); if (T0) T0.run(x); } if (over(x)) continue; } const v = looseOf(x) * 100 + (hi - f) * .8; if (!best || v < best[0]) best = [v, f, h]; }
    if (!best) best = [0, f0, 1.5]; setBox(x, best[1], best[2]); if (T0) T0.run(x); };
  let fontN = 0, fitKey = '', tab = 'key', cap = 18, wt = 0;
  const PAIR = {key: 'side', side: 'side', buy: 'buy', mv: 'buy'};
  const show1 = t => { tab = t; const two = nf.classList.contains('two'), on = two ? PAIR[t] : t; nf.dataset.tab = on; nf.querySelectorAll('.nf-tb [data-tab]').forEach(b => { const k = b.dataset.tab; b.hidden = two && PAIR[k] !== k; b.textContent = b.dataset[two ? 'two' : 'one']; b.setAttribute('aria-pressed', String(k === on)); }); };
  nf.querySelectorAll('.nf-tb [data-tab]').forEach(b => b.onclick = () => show1(b.dataset.tab)); show1(tab);
  // 글자 사이를 고르는 일(textfit)이 끝난 뒤 한 줄이 늘어 넘치면 글자를 한 단 낮춘다. 낮추기만 하므로 오르내리지 않는다
  let again = false; const check = () => { if (!nf.isConnected || !nf.classList.contains('one') || cap <= 14.5) return; const X = [side, key, con].filter(x => x && over(x)); if (!X.length) return; const G = X.filter(x => x.style.getPropertyValue('--fs')); if (G.length) { G.forEach(x => { x.classList.remove('full'); x.style.removeProperty('--fs'); x.style.removeProperty('--lh'); }); clearTimeout(wt); wt = setTimeout(check, 400); return; } cap = Math.max(14, parseFloat(nf.style.getPropertyValue('--fs')) - .5); again = true; fitKey = ''; paint(); };
  const layout = () => {
    const fk = [innerWidth, innerHeight, fontN].join(); if (fk === fitKey || !el.classList.contains('on')) return; if (!again) cap = 18; again = false; fitKey = fk; clearTimeout(wt); wt = setTimeout(check, 500); [key, con, side].forEach(loosen); tie(key); if (con) tie(con);
    nf.className = 'nf'; nf.style.cssText = ''; hh.style.fontSize = ''; side.style.cssText = key.style.cssText = ''; if (con) con.style.cssText = ''; [side, key, con].forEach(x => x && x.classList.remove('full')); if (!onePage()) return;
    const tall = innerWidth < 1100, size = f => nf.style.setProperty('--fs', f + 'px'), rows = (a, b) => { nf.style.setProperty('--mid', a); nf.style.setProperty('--low', b); };
    nf.classList.add('one'); nf.classList.toggle('tall', tall);
    if (!tall) for (let f = 33; f > 20 && hh.scrollWidth > hh.clientWidth + 1; f--) hh.style.fontSize = f - 1 + 'px';
    const H = innerHeight - nf.getBoundingClientRect().top - scrollY - 16; nf.style.height = H + 'px';
    const g = parseFloat(getComputedStyle(nf).rowGap) || 0, room = H - nf.querySelector('.nf-lead').offsetHeight - nf.querySelector('.nf-do').offsetHeight - 2 * g;
    const sideH = () => { let m = 0; for (let i = 0; i < Math.max(1, EV.length); i++) m = Math.max(m, all(i)); return m; }, bar = 34, evH = () => 26 + 12 + (evs ? evs.offsetHeight + 8 : 0), MV = mv ? 62 + mv.rows.length * 21 : 120, call = nf.querySelector('.nf-buy'), conH = () => con ? con.scrollHeight : call ? Math.max(214, call.scrollHeight) : 0;
    const W = tall ? [0] : [351, 430, 510, 590].filter(w => nf.clientWidth - w >= 820), F = [18, 17, 16, 15.5, 15].filter(f => f <= Math.max(15, cap)), put = (a, b) => { rows(a, b); fill(pick); growEv(); [side, key, con].forEach(grow); };
    // 1. 모든 칸을 한꺼번에. 오른쪽 칸을 넓혀 가며 글이 들어가는 가장 큰 글자를 찾는다
    for (const f of F) for (const w of W) { size(f); nf.style.setProperty('--sw', w + 'px'); rows('1px', '1px'); const s1 = sideH(), k1 = key.scrollHeight, c1 = conH(), m1 = evH() + (tall ? 260 : 236);
      if (tall) { const a = Math.max(s1, k1) + 2, b = Math.max(MV, c1) + 2, left = room - 2 * g - a - b - m1; if (left >= 0) return put(a + 'px', Math.round(b + left * .25) + 'px'); continue; }
      const low = Math.max(k1, c1, MV) + 2, left = room - g - low - Math.max(s1, m1) - 2; if (left >= 0) return put('minmax(0,1fr)', Math.round(low + Math.min(left * .3, 80)) + 'px'); }
    // 2. 둘씩 묶어 단추로: 일정과 총평, 석스 콜과 움직인 것
    nf.style.removeProperty('--sw'); nf.classList.add('tabs', 'two'); show1(tab);
    for (const f of F) { size(f); rows('1px', '1px'); const s1 = sideH() + 2, k1 = key.scrollHeight + 2;
      if (tall) { const a = Math.max(s1, k1, MV, conH()); if (a + bar + 2 * g + evH() + 250 <= room) return put(a + 'px', '0px'); continue; }
      const left = room - bar - 2 * g - s1 - k1; if (left >= 0) return put(Math.round(s1 + left / 2) + 'px', 'minmax(0,1fr)'); }
    // 3. 하나씩 단추로
    nf.classList.remove('two'); show1(tab);
    for (let f = cap; ; f -= .5) { size(f); if (!tall && f < 15.5) nf.style.setProperty('--rw', '46%'); rows('1px', '1px'); const n = Math.max(sideH(), key.scrollHeight, con ? con.scrollHeight : 0) + 2, box = room - bar - (tall ? 2 * g + evH() + (f > 14.5 ? 230 : 170) : g);
      if (n > box && f > 14) continue; nf.classList.toggle('spill', n > box); return put(tall ? Math.min(n, Math.max(box, 200)) + 'px' : 'minmax(0,1fr)', '0px'); }
  };
  const paint = ask(() => { layout(); }); refit = () => { fitKey = ''; paint(); };
  const go = i => { pick = i; el.querySelectorAll('.nf-ev button').forEach((b, k) => b.setAttribute('aria-pressed', k === i)); fill(i); if (fitKey) grow(side); if (main) plot(main, mainChart(px, G, EV, i)); };
  go(pick); layout(); if (mv) { const pb = () => plot(el.querySelector('.nf-bar'), bars(mv.rows, {name: mv.rows.some(r => /[가-힣]/.test(r[0])) ? 100 : 74, max: 84})); pb(); if (window.CoLink && CoLink.ready) CoLink.ready.then(() => { if (my === seq && nf.isConnected) pb(); }); }
  el.querySelector('.nf-main').addEventListener('click', ev => { const b = ev.target.closest('[data-e]'); if (b) { go(+b.dataset.e); return show1('side'); } if (ev.target.closest('.nf-ch')) taOpen(asof); });
  const tb = el.querySelector('[data-ta]'); if (tb) tb.onclick = () => taOpen(asof);
  if (ST) { ST.ros.forEach(x => x.disconnect()); removeEventListener('resize', ST.fn); } ST = {ro: new ResizeObserver(paint), fn: paint}; ST.ros = [ST.ro]; ST.ro.observe(el); addEventListener('resize', paint);   // el: 다른 탭에 있다가 돌아온 때
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(() => { fontN++; paint(); });
  el.querySelectorAll('.nf-key,.nf-con').forEach(x => glue(x));
  const cv = el.querySelector('.nf-cal'); if (cv) { const b = el.querySelector('[data-cal]'), shut = () => { cv.hidden = true; document.documentElement.classList.remove('hx-lock'); b.focus({preventScroll: true}); };
    b.onclick = () => { cv.hidden = false; document.documentElement.classList.add('hx-lock'); cv.querySelector('.bx').focus({preventScroll: true}); }; cv.querySelector('.x').onclick = shut; cv.onclick = ev => { if (ev.target === cv) shut(); }; cv.onkeydown = ev => { if (ev.key === 'Escape') { ev.preventDefault(); shut(); } }; glue(cv); }
  /* 전문 */
  const ov = el.querySelector('.nf-ov'), body = ov.querySelector('.fr-body');
  const close2 = () => { ov.hidden = true; document.documentElement.classList.remove('hx-lock'); const b = el.querySelector('[data-why]'); if (b) b.focus({preventScroll: true}); };
  const page = i => { ov.querySelectorAll('[data-w]').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.w === i))); ov.querySelector('.bx').classList.toggle('short', i === 1); body.hidden = innerWidth >= 1100 && i === 1; const k = ov.querySelector('.fk'); if (k) k.hidden = innerWidth >= 1100 && i !== 1; fitWhy(); };
  ov.querySelectorAll('[data-w]').forEach(b => b.onclick = () => page(+b.dataset.w)); glue(body);
  /* 가장 작은 글자로도 두 단에 다 안 들어가면 쪽을 넘긴다 */
  const nx = ov.querySelector('.nx'), step = () => body.clientWidth + 44, last = () => Math.max(0, Math.ceil((body.scrollWidth - body.clientWidth - 4) / step()));
  const turn = i => { const n = last(); body.scrollLeft = i * step(); nx.hidden = body.hidden || !n; nx.dataset.i = i; nx.textContent = i < n ? `다음 쪽 (${i + 1}/${n + 1})` : '첫 쪽으로'; };
  nx.onclick = () => turn(+nx.dataset.i < last() ? +nx.dataset.i + 1 : 0);
  const open2 = () => { ov.hidden = false; document.documentElement.classList.add('hx-lock'); ov.querySelector('.bx').focus({preventScroll: true}); page(0); setTimeout(fitWhy, 400); };
  let whyKey = ''; const fitWhy = ask(() => { if (!ov.isConnected || ov.hidden || innerWidth < 1100) return; const k = [innerWidth, innerHeight, fontN, body.hidden, body.clientHeight].join(); if (k === whyKey) return turn(0); whyKey = k; const P = [...body.querySelectorAll('.lede')], TF = window.TextFit && TextFit.on ? TextFit : null; if (TF) P.forEach(TF.reset);   // 줄을 맞춘 자리를 풀고 재야 글자 크기마다 줄이 새로 나뉜다
    // 한 쪽에 다 들어가는 가장 큰 글자를 찾고, 16px로도 안 들어가면 더 줄이지 않고 17px로 쪽을 넘긴다
    let f = 19; for (; f >= 16; f -= .5) { body.style.setProperty('--fs', f + 'px'); if (body.scrollHeight <= body.clientHeight + 1 && body.scrollWidth <= body.clientWidth + 1) break; } if (f < 16) body.style.setProperty('--fs', '17px'); if (TF) TF.run(body); turn(0); }); const ro2 = new ResizeObserver(fitWhy); ro2.observe(ov); ST.ros.push(ro2);
  el.querySelector('[data-why]').onclick = open2; ov.querySelector('.x').onclick = close2; ov.onclick = ev => { if (ev.target === ov) close2(); };
  ov.onkeydown = ev => { if (ev.key === 'Escape') { ev.preventDefault(); close2(); } };
  el.querySelectorAll('.fr-ev').forEach(b => b.onclick = () => { window.__bfReturn = {hash: location.hash || '#front', top: body.scrollTop, p: +b.closest('[data-p]').dataset.p}; window.__hxOpenAfter = {i: +b.dataset.h, hash: '#hot' + day}; document.documentElement.classList.remove('hx-lock'); location.hash = '#hot' + day; });
  el.querySelectorAll('.fr-go').forEach(b => b.onclick = () => { document.documentElement.classList.remove('hx-lock'); window.__bfFocus = {ift: +b.dataset.ift, hash: '#brief' + day}; location.hash = '#brief' + day; });
  const R0 = window.__bfRestore; window.__bfRestore = null;
  if (R0) { open2(); body.scrollTop = R0.top || 0; const p = body.querySelector(`[data-p="${R0.p}"]`); if (p) { setTimeout(() => { if (p.isConnected && innerWidth >= 1100 && last()) turn(Math.max(0, Math.floor((p.offsetLeft - body.offsetLeft) / step()))); }, 500); p.classList.add('fr-back'); setTimeout(() => p.classList.remove('fr-back'), 1600); } }
}
window.BRIEF_FRONT = {show, plot, bars, ch, fit, glue, T, L, C, josa, ask};
})();
