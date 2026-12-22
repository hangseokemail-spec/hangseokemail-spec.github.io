{
const $ = (s, el = document) => el.querySelector(s), $$ = (s, el = document) => [...el.querySelectorAll(s)], main = $('#main');
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'}[c]));
const keep = {get(k, d) { try { return JSON.parse(localStorage.getItem('whatif.' + k)) ?? d } catch { return d } }, set(k, v) { try { v == null ? localStorage.removeItem('whatif.' + k) : localStorage.setItem('whatif.' + k, JSON.stringify(v)) } catch {} }};
const num = (v, d = 1) => Math.abs(v).toFixed(d), pct = (v, d = 1) => (num(v * 100, d) == 0 ? '' : v > 0 ? '+' : '−') + num(v * 100, d) + '%';
const cls = v => num(v * 100) == 0 ? 'ze' : v > 0 ? 'up' : 'dn', ym = s => `${s.slice(0, 4)}년 ${+s.slice(5, 7)}월`, md = s => `${+s.slice(5, 7)}월 ${+s.slice(8)}일`;
const wide = matchMedia('(min-width:1000px)');
const fine = (...x) => x.some(v => Math.abs(v) >= .0995) ? 0 : 1, big = v => pct(v, fine(v)), rng = e => { const a = lo(e), b = hi(e), d = fine(a, b); return `${pct(a, d)}에서 ${pct(b, d)}` };   // 큰 숫자는 정수로
const won = v => Math.round(v).toLocaleString('en-US') + '원';

/* ── 충격 다섯: 크기 단위는 금리만 %p, 나머지는 비율 ── */
const S = {
  rate: {n: '금리', min: -1.5, max: 1.5, step: .05, first: .5, std: .5, h: v => `금리가 ${num(v, 2)}%p ${v > 0 ? '오르면' : '내리면'}`, f: v => `${v > 0 ? '+' : '−'}${num(v, 2)}%p`, now: (a, v) => `미국 10년물 <b>${a.toFixed(2)}%</b>에서 <b>${(a + v).toFixed(2)}%</b>로`},
  oil: {n: '유가', min: -.5, max: .6, step: .01, first: .3, std: .3, h: v => `유가가 ${num(v * 100, 0)}% ${v > 0 ? '뛰면' : '떨어지면'}`, now: (a, v) => `서부텍사스유 <b>${a.toFixed(0)}달러</b>에서 <b>${(a * (1 + v)).toFixed(0)}달러</b>로`},
  fx: {n: '환율', min: -.12, max: .2, step: .005, first: .05, std: .05, h: v => `환율이 ${num(v * 100)}% ${v > 0 ? '오르면' : '내리면'}`, now: (a, v) => `1달러 <b>${won(a)}</b>에서 <b>${won(a * (1 + v))}</b>으로`},
  spx: {n: '주가', min: -.3, max: -.05, step: .01, first: -.1, std: -.1, h: v => `미국 주가가 ${num(v * 100, 0)}% 빠지면`, now: (a, v) => `S&amp;P 500 <b>${Math.round(a).toLocaleString('en-US')}</b>에서 <b>${Math.round(a * (1 + v)).toLocaleString('en-US')}</b>로`},
  sox: {n: '반도체', min: -.4, max: -.1, step: .01, first: -.2, std: -.2, h: v => `반도체가 ${num(v * 100, 0)}% 빠지면`, now: (a, v) => `반도체 지수 <b>${Math.round(a).toLocaleString('en-US')}</b>에서 <b>${Math.round(a * (1 + v)).toLocaleString('en-US')}</b>로`},
};
const solo = document.documentElement.hasAttribute('data-solo');   // seoks.app 밖에 혼자 놓인 화면: 장부와 다른 앱으로 가는 길이 없다
const K = Object.keys(S), size = (k, v) => S[k].f ? S[k].f(v) : pct(v, k === 'fx' ? 1 : 0);
const GRADE = {good: ['쓸 만함', 3], weak: ['약함', 2], poor: ['믿기 어려움', 1]};
const dots = g => `<span class="lv" aria-hidden="true">${[1, 2, 3].map(i => `<i class="${i <= GRADE[g][1] ? 'on' : ''}"></i>`).join('')}</span>`;
const W = WhatIf(), {ready, has, est, lo, hi, near, past, basket, side, events: EP} = W;
let I, by, st = {k: 'spx', v: -.1}, krw = keep.get('krw', false), draw = () => {}, view = '';

/* ── 화면 틀 ── */
let eyes = [];
const sweep = () => { eyes = eyes.filter(([el, o]) => el.isConnected || o.disconnect()) };
const tabs = (root, name, list) => {                       // list: [이름, 그리는 함수(칸)]. 충격을 바꾸면 열린 탭만 다시 그린다
  root.insertAdjacentHTML('beforeend', `<div class="tabs" role="tablist">${list.map(([l], i) => `<button type="button" role="tab" id="tab${i}" aria-controls="panel">${l}</button>`).join('')}</div><div class="panel" id="panel" role="tabpanel"></div>`);
  const all = $$('.tabs button', root), P = $('.panel', root); let at = 0;
  const open = i => { at = i; all.forEach((b, j) => { b.setAttribute('aria-selected', i === j); b.tabIndex = i === j ? 0 : -1 }); P.setAttribute('aria-labelledby', 'tab' + i); keep.set('tab.' + name, i); P.innerHTML = ''; P.scrollTop = 0; P.page = 0; list[i][1](P); sweep() };
  all.forEach((b, i) => { b.onclick = () => open(i); b.onkeydown = e => { const d = {ArrowRight: 1, ArrowLeft: -1}[e.key]; if (d) { const j = (i + d + all.length) % all.length; open(j); all[j].focus() } } });
  open(Math.min(keep.get('tab.' + name, 0), list.length - 1));
  return {open, again: () => { list[at][1](P); sweep() }};
};
const pages = (box, items, h, P, cols = 1, kind = '') => {            // 들어갈 만큼만 보이고 나머지는 쪽 넘김. 쪽 번호는 충격을 바꿔도 그대로
  const lay = () => {
    const H = box.clientHeight, fit = x => Math.max(1, Math.floor(x / h)) * cols, per = fit(H) >= items.length ? fit(H) : fit(H - 48), n = Math.max(1, Math.ceil(items.length / per)); P.page = Math.min(P.page || 0, n - 1); const p = P.page;
    const hh = n > 1 ? Math.floor((H - 48) / (per / cols)) : Math.min(h * 1.25, H / Math.ceil(items.length / cols || 1));
    box.innerHTML = `<div class="${kind}" style="display:grid;grid-template-columns:repeat(${cols},minmax(0,1fr));grid-auto-rows:${hh}px">${items.slice(p * per, (p + 1) * per).map((x, i) => x(p * per + i)).join('')}</div>${n > 1 ? `<div class="pn"><button type="button" data-g="-1" aria-label="앞 쪽" ${p ? '' : 'disabled'}>‹</button><span aria-live="polite">${p + 1} / ${n}</span><button type="button" data-g="1" aria-label="다음 쪽" ${p < n - 1 ? '' : 'disabled'}>›</button></div>` : ''}`;
    $$('.pn button', box).forEach(b => b.onclick = () => { P.page += +b.dataset.g; lay(); ($(`[data-g="${b.dataset.g}"]:not([disabled])`, box) || $('.pn button:not([disabled])', box))?.focus() });
  };
  box.lay = lay; lay();
  if (!box.eye) { let was = box.clientHeight; box.eye = new ResizeObserver(() => { if (box.clientHeight !== was) { was = box.clientHeight; box.lay() } }); box.eye.observe(box); eyes.push([box, box.eye]) }
};

/* ── 왼쪽 조절판: 어느 화면에서도 같은 자리, 같은 충격 ── */
const snap = (k, v) => { const s = S[k], q = I.least[k]; v = Math.round(v / s.step) * s.step; if (Math.abs(v) < q - 1e-9) v = v >= 0 && s.max > 0 ? q : -q; return +Math.min(s.max, Math.max(s.min, v)).toFixed(4) };
const years = (k, v, w) => {                             // 같은 방향 충격을 해마다 막대로, 비슷한 크기는 진하게
  const E = EP(k, v), H = 92, t = s => +s.slice(0, 4) + (s.slice(5, 7) - 1) / 12 + s.slice(8) / 365, a = Math.floor(t(E[0][0])), b = t(I.asof) + .3, X = x => (x - a) / (b - a) * w, top = Math.max(...E.map(e => Math.abs(e[2]))), cap = Math.min(top, S[k].max > 0 && v > 0 ? S[k].max : -S[k].min), hit = new Set(near(k, v).map(x => x[1]));
  return `<svg class="yrs" width="${w}" height="${H}" role="img" aria-label="비슷한 충격이 있던 때">${E.map((e, j) => { const h = Math.max(4, Math.min(1, Math.abs(e[2]) / cap) * (H - 24)); return `<rect x="${X(t(e[1])).toFixed(1)}" y="${(H - 20 - h).toFixed(1)}" width="3" height="${h.toFixed(1)}" rx="1.5" class="${hit.has(j) ? 'on' : ''}"/>` }).join('')}<line x1="0" x2="${w}" y1="${H - 19.5}" y2="${H - 19.5}"/>${[1990, 2000, 2010, 2020].filter(y => y > a + 1).map(y => `<text x="${X(y)}" y="${H - 3}" text-anchor="middle">${y}</text>`).join('')}</svg>`;
};
const facts = () => {
  const {k, v} = st, g = I.test.shocks[k][side(v)], N = near(k, v), last = N[N.length - 1];
  const told = g.grade === 'poor' ? `2016년 뒤 ${g.cases}번 가운데, 많이 빠진다고 셈한 종목이 실제로 더 빠지지는 않았습니다. 참고로만 보세요.`
    : `2016년 뒤 ${g.cases}번을 미리 셈해 견줬습니다. 가장 ${k === 'spx' || k === 'sox' ? '많이 빠진다던' : '약하다던'} 5분의 1은 실제로 평균 ${pct(g.low)}, 가장 ${k === 'spx' || k === 'sox' ? '잘 버틴다던' : '강하다던'} 5분의 1은 ${pct(g.high)}였습니다.`;
  $('#say').innerHTML = `<h1 data-textfit="off">${S[k].h(v)}</h1><p>한 달 동안 ${S[k].now(I.now[k], v)}</p>`;
  $('#facts').innerHTML = `<div class="fact wd"><h2>${N.length ? `비슷한 일은 ${N.length}번 있었습니다` : '이만한 일은 없었습니다'}</h2><p class="sub">${N.length ? `${EP(k, v)[0][0].slice(0, 4)}년 뒤로 한 달 변화가 이 크기의 3분의 2에서 1.5배 사이였던 때입니다. 가장 최근은 ${ym(last[0][1])}입니다.${N.length < 8 ? ' 사례가 적어 실제와 크게 다를 수 있습니다.' : ''}` : '겪어 보지 않은 크기라, 아래 셈은 작은 충격에서 넓혀 본 값입니다.'}</p>${wide.matches ? years(k, v, $('#say').clientWidth) : ''}</div>
    <div class="fact"><div class="n"><h2 data-textfit="off">이 셈의 믿을 만한 정도: ${GRADE[g.grade][0]}</h2>${dots(g.grade)}</div><p class="sub wd">${told}</p></div>`;
  const r = $('#dial'), s = S[k], pos = x => (x - s.min) / (s.max - s.min) * 100, z = pos(Math.min(s.max, Math.max(s.min, 0))), p = pos(v), a = Math.min(z, p), l = Math.abs(p - z);
  r.value = v; r.style.setProperty('--len', l + '%'); r.style.setProperty('--from', l > 99.5 ? '0%' : a / (100 - l) * 100 + '%'); r.setAttribute('aria-valuetext', S[k].h(v));
};
const move = v => { st.v = snap(st.k, v); keep.set('v.' + st.k, st.v); facts(); paint() };
let raf = 0; const paint = () => { cancelAnimationFrame(raf); raf = requestAnimationFrame(async () => { const {k, v} = st; if (!has(k, v)) { try { await ready([k, v]) } catch { return oops() } if (st.k !== k || side(st.v) !== side(v)) return } draw() }) };
const oops = () => { const p = $('.panel'); if (p) p.innerHTML = '<p class="load">자료를 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' };
const board = () => {
  const s = S[st.k];
  $('.side').innerHTML = `<div class="pick" role="group" aria-label="충격 고르기">${K.map(k => `<button type="button" data-k="${k}" aria-pressed="${k === st.k}">${S[k].n}</button>`).join('')}</div>
    <div class="say" id="say" aria-live="polite"></div>
    <div class="dial"><button type="button" data-d="-1" aria-label="왼쪽으로 조금">‹</button><input id="dial" type="range" min="${s.min}" max="${s.max}" step="${s.step}" value="${st.v}" aria-label="충격의 크기"><button type="button" data-d="1" aria-label="오른쪽으로 조금">›</button><div class="ends"><span>${size(st.k, s.min)}</span><span>${size(st.k, s.max)}</span></div></div>
    <div id="facts" style="display:contents"></div>`;
  $$('.pick button').forEach(b => b.onclick = () => { st.k = b.dataset.k; st.v = snap(st.k, keep.get('v.' + st.k, S[st.k].first)); keep.set('k', st.k); board(); paint(); $(`.pick [data-k="${st.k}"]`).focus() });
  $('#dial').oninput = e => move(+e.target.value);
  $$('.dial button').forEach(b => b.onclick = () => { const s = S[st.k], d = +b.dataset.d, q = I.least[st.k]; let v = st.v + d * s.step; if (Math.abs(v) < q - 1e-9) v = d > 0 && s.max > 0 ? q : d < 0 && st.v > 0 ? -q : st.v; move(v) });
  facts();
};
const shell = () => { if (!$('.split')) main.innerHTML = '<section class="split"><div class="side"></div><div class="body"></div></section>'; board(); const b = $('.body'); b.className = 'body'; b.innerHTML = ''; return b };

/* ── 한 줄: 이름, 범위 막대, 가운데 값 ── */
const nice = x => [.05, .1, .2, .3, .4, .6, .8, 1, 1.5, 2].find(q => x <= q) || 3;
const span = L => { const q = (a, p) => a.sort((x, y) => x - y)[Math.floor((a.length - 1) * p)]; const l = nice(-Math.min(0, q(L.map(lo), .04))), h = nice(Math.max(0, q(L.map(hi), .96))); return [-Math.max(l, h / 3), Math.max(h, l / 3)] };
const at = (x, R) => ((x - R[0]) / (R[1] - R[0]) * 100).toFixed(2) + '%';
const track = (e, R) => `<span class="tr" style="--z:${at(0, R)}"><u style="--l:${at(lo(e), R)};--w:${((hi(e) - lo(e)) / (R[1] - R[0]) * 100).toFixed(2)}%"></u><i style="--m:${at(e.m, R)}"></i></span>`;
const axis = R => { const s = [.025, .05, .1, .2, .5, 1].find(x => (R[1] - R[0]) / x <= 6.5) || 1, t = []; for (let x = Math.ceil(R[0] / s + .15) * s; x < R[1] - s * .1; x += s) t.push(x); return `<div class="axis"><i></i><span></span><span class="tk">${t.map(x => `<s style="left:${at(x, R)}">${Math.abs(x) < 1e-9 ? '0' : pct(x, s < .05 ? 1 : 0)}</s>`).join('')}</span><em>가운데 값</em></div>` };
const line = (e, R, o) => i => `<${o.href ? `a href="${esc(o.href)}"` : o.g ? `button type="button" data-g="${esc(o.g)}"` : 'div'} class="row ${cls(e.m)}" aria-label="${esc(o.n)} 가운데 ${pct(e.m)}, 범위 ${pct(lo(e))}에서 ${pct(hi(e))}"><i class="rk">${i + 1}</i><span class="nm"><b>${esc(o.n)}</b><small>${o.s}</small></span>${track(e, R)}<span class="v">${pct(e.m)}</span></${o.href ? 'a' : o.g ? 'button' : 'div'}>`;
const stage = (P, head) => { if (!$('.fill', P)) P.innerHTML = '<div class="hdr"></div><div class="fill"></div>'; $('.hdr', P).innerHTML = head; return $('.fill', P) };
const wonBtn = () => `<button type="button" data-c aria-pressed="${krw}">원화로 보기</button>`;
const bindWon = (P, f) => { const b = $('[data-c]', P); if (b) b.onclick = () => { krw = !krw; keep.set('krw', krw); f(); $('[data-c]', P)?.focus() } };

/* ── 충격 화면 ── */
const SET = {us: ['미국 주식', r => r[2] === 'US' && r[3] === 'stock'], ndx100: ['나스닥100'], top50: ['시총 50위'], use: ['미국 ETF', r => r[2] === 'US' && r[3] === 'etf'], kr: ['국내 주식', r => r[2] === 'KR' && r[3] === 'stock'], kre: ['국내 ETF', r => r[2] === 'KR' && r[3] === 'etf']};
let grp = null, T;
const idx = f => { const ok = SET[f][1] || (s => r => s.has(r[0]))(new Set(I.sets[f])); return I.t.map((r, i) => i).filter(i => ok(I.t[i])) };
const byGroup = () => { const g = new Map(); I.t.forEach((r, i) => { const n = r[3] === 'stock' ? (r[2] === 'KR' ? '국내 ' + r[4] : r[4]) : null; if (n) g.set(n, [...(g.get(n) || []), i]) }); return [...g].filter(([, a]) => a.length >= 3) };
const names = P => {
  const {k, v} = st, f = keep.get('set', 'us'), rev = keep.get('rev', false), us = !['kr', 'kre'].includes(f) || (grp && !grp.startsWith('국내'));
  const ids = grp ? (byGroup().find(g => g[0] === grp) || [0, []])[1] : idx(f);
  const L = ids.map(i => [i, est(i, k, v, krw)]).filter(x => x[1]).sort((a, b) => (a[1].m - b[1].m) * (rev ? -1 : 1)), R = L.length ? span(L.map(x => x[1])) : [-.1, .1];
  const box = stage(P, `<div class="filt" role="group" aria-label="범위">${grp ? `<button type="button" data-x aria-pressed="true" aria-label="${esc(grp)} 묶음 풀기">${esc(grp)} ✕</button>` : ''}${grp ? '' : Object.entries(SET).map(([a, [n]]) => `<button type="button" data-f="${a}" aria-pressed="${a === f}">${n}</button>`).join('')}<span class="r"><button type="button" data-r>${rev ? '많이 오르는 순' : '많이 빠지는 순'}</button></span>${us ? wonBtn() : ''}</div>${axis(R)}`);
  pages(box, L.map(([i, e]) => { const r = I.t[i]; return line(e, R, {href: '#' + r[0], n: r[1], s: esc(`${r[0]} · ${r[4]}`)}) }), 58, P);
  $$('[data-f]', P).forEach(b => b.onclick = () => { grp = null; keep.set('set', b.dataset.f); P.page = 0; names(P); $(`[data-f="${b.dataset.f}"]`, P).focus() });
  $('[data-r]', P).onclick = () => { keep.set('rev', !rev); P.page = 0; names(P); $('[data-r]', P).focus() };
  if (grp) $('[data-x]', P).onclick = () => { grp = null; P.page = 0; names(P) };
  bindWon(P, () => names(P));
};
const groups = P => {
  const {k, v} = st, L = byGroup().map(([n, a]) => [n, a, basket(a.map(i => [i, 1]), k, v, krw)]).filter(x => x[2]).sort((a, b) => a[2].m - b[2].m), R = span(L.map(x => x[2]));
  const box = stage(P, `<div class="filt"><p class="sub">묶음 안 종목을 똑같이 나눠 가졌을 때입니다.</p><span style="margin-left:auto"></span>${wonBtn()}</div>${axis(R)}`);
  pages(box, L.map(([n, a, e]) => line(e, R, {g: n, n, s: `${a.length}곳`})), 58, P);
  box.onclick = e => { const b = e.target.closest('[data-g].row'); if (b) { grp = b.dataset.g; T.open(0) } }; bindWon(P, () => groups(P));
};
const then = P => {
  const {k, v} = st, N = near(k, v).reverse(), G = byGroup().filter(g => !g[0].startsWith('국내'));
  const mean = (a, j) => { const x = a.map(i => past(i, k, v, j)).filter(y => y != null); return x.length >= 3 ? x.reduce((p, q) => p + q, 0) / x.length : null };
  if (!N.length) { P.innerHTML = '<p class="lead">한 달 동안 이만큼 움직인 적이 없습니다. 충격을 조금 줄이면 비슷했던 때가 나옵니다.</p>'; return }
  const box = stage(P, `<div class="case hd"><span>한 달의 끝</span><span>${S[k].n}</span><span>${k === 'spx' ? '원/달러 환율' : 'S&amp;P 500'}</span><span>가장 많이 빠진 미국 업종</span><span>가장 잘 버틴 미국 업종</span></div>`);
  pages(box, N.map(([e, j]) => () => { const g = G.map(([n, a]) => [n, mean(a, j)]).filter(x => x[1] != null).sort((a, b) => a[1] - b[1]), w = x => x ? `<p class="${cls(x[1])}">${esc(x[0])} <b>${pct(x[1])}</b></p>` : '<p class="sub">기록 모자람</p>'; const o = e[k === 'spx' ? 3 : 4], s = (o ?? 0) / 1000; return `<div class="case"><span><b>${ym(e[1])}</b><small>${md(e[0])}부터 ${md(e[1])}</small></span><span class="v">${size(k, e[2])}</span><span class="v ${cls(s)}">${o == null ? '' : pct(s)}</span>${w(g[0])}${w(g[g.length - 1])}</div>` }), 66, P);
};
const now = () => { document.title = '만약에'; T = tabs(shell(), 'now', [['종목', names], ['업종', groups], ['그때는', then]].map(([n, f]) => [n, P => has(st.k, st.v) ? f(P) : paint()])); draw = T.again; paint() };

/* ── 종목 하나 ── */
const strip = (box, e, C, k, v) => {                       // 위에는 셈한 범위, 아래에는 비슷했던 때의 실제 값을 점으로
  const W = box.clientWidth, H = box.clientHeight, phone = W < 560, xs = C.map(c => c[1]), a = Math.min(lo(e), ...xs, 0), b = Math.max(hi(e), ...xs, 0), p = (b - a) * .05, R = [a - p, b + p], X = x => (x - R[0]) / (R[1] - R[0]) * W;
  const s = [.05, .1, .2, .5, 1].find(q => (R[1] - R[0]) / q <= (phone ? 5 : 9)) || 1, tk = []; for (let x = Math.ceil(R[0] / s) * s; x <= R[1]; x += s) tk.push(x);
  const bar = phone ? 22 : 38, y0 = bar + (phone ? 40 : 66), room = H - 34 - y0; let d = phone ? 14 : 26, O, n;
  for (; ; d -= 1) { const lane = []; O = [...C].sort((x, y) => x[1] - y[1]).map(c => { let l = 0; while (lane[l] != null && X(c[1]) - lane[l] < d) l++; lane[l] = X(c[1]); return [...c, l] }); n = lane.length; if ((n - 1) * d <= room || d < 8) break }
  const lab = O.length ? [O[0]] : []; if (O.length > 1 && X(O[O.length - 1][1]) - X(O[0][1]) > 190) lab.push(O[O.length - 1]);
  box.innerHTML = `<svg width="${W}" height="${H}" role="img" aria-label="셈한 범위 ${pct(lo(e))}에서 ${pct(hi(e))}, 비슷했던 때 ${C.length}번의 실제 값"><g>${tk.map(x => `<line x1="${X(x)}" x2="${X(x)}" y1="0" y2="${H - 24}" stroke="var(--line)" stroke-width="${Math.abs(x) < 1e-9 ? 2.5 : 1}"/><text x="${X(x)}" y="${H - 4}" text-anchor="middle">${Math.abs(x) < 1e-9 ? '0' : pct(x, 0)}</text>`).join('')}</g>
    <g class="${cls(e.m)}"><rect x="${X(lo(e))}" y="4" width="${X(hi(e)) - X(lo(e))}" height="${bar - 8}" rx="${bar / 2 - 4}" fill="var(--b)"/><rect x="${X(e.m) - 4}" y="0" width="8" height="${bar}" rx="4" fill="var(--c)"/></g>
    ${O.map(([ep, y, l]) => `<g class="${cls(y)}"><circle class="d" cx="${X(y)}" cy="${y0 + l * d}" r="${d * .38}" stroke="var(--c)"><title>${ym(ep[1])} ${pct(y)}, ${S[k].n} ${size(k, ep[2])}</title></circle></g>`).join('')}
    ${lab.map(c => `<g class="on"><text x="${X(c[1])}" y="${y0 - d * .38 - 7}" text-anchor="${X(c[1]) < 50 ? 'start' : X(c[1]) > W - 50 ? 'end' : 'middle'}">${ym(c[0][1])}</text></g>`).join('')}</svg>`;
};
const one = (P, i) => {
  const {k, v} = st, r = I.t[i], w = krw && r[2] === 'US', e = est(i, k, v, w); if (!e) { P.innerHTML = '<p class="lead">이 충격을 셈할 자료가 모자랍니다.</p>'; return }
  const C = near(k, v).map(([x, j]) => [x, past(i, k, v, j, w)]).filter(x => x[1] != null), dn = C.filter(x => x[1] < 0).length, z = C.map(x => x[1]).sort((a, b) => a - b), md_ = z.length ? (z[(z.length - 1) >> 1] + z[z.length >> 1]) / 2 : 0, g = I.test.shocks[k][side(v)];
  const odd = C.length >= 5 && Math.abs(md_) > .01 && Math.abs(e.m) > .01 && md_ * e.m < 0;
  P.innerHTML = `<div class="hero ${cls(e.m)}"><b class="big">${big(e.m)}</b><p>한 달 동안 <b>${rng(e)}</b> 사이로 셈합니다.<br><span class="sub">지난 시험에서 ${Math.round(g.cov * 100)}%만 들어와서 그만큼 넓힌 범위입니다. 열에 여덟을 담는 것이 목표입니다.${w ? ' 환율 변화까지 넣은 원화 값입니다.' : ''}</span></p></div>
    <div class="strip"></div>
    <p class="note">${C.length ? `막대는 셈한 범위, 동그라미는 비슷했던 때의 실제 값입니다. ${C.length}번 가운데 ${dn}번 빠졌고, 가운데 값은 ${pct(md_)}입니다.${C.length < 5 ? ' 사례가 적어 우연이 많이 섞여 있습니다.' : ''}${odd ? ' <b>지난 사례와 지금의 셈이 반대 방향입니다.</b> 최근 5년의 움직임이 예전과 달라졌을 수 있어, 방향을 믿기 어렵습니다.' : ''}` : `막대는 셈한 범위입니다. 이 종목은 ${r[6]}년부터 거래돼 이런 충격을 겪은 적이 없습니다. 최근 움직임만으로 셈했습니다.`}</p>`; strip($('.strip', P), e, C, k, v);
};
const five = (P, get) => {                                 // 다섯 충격을 정해 둔 크기로 나란히
  const Z = [['rate', .5], ['rate', -.5], ['oil', .3], ['oil', -.3], ['fx', .05], ['fx', -.05], ['spx', -.1], ['sox', -.2]];
  if (!Z.every(([k, v]) => has(k, v))) { P.innerHTML = '<p class="load">불러오는 중입니다.</p>'; ready(...Z).then(() => P.isConnected && $('.tabs [aria-selected=true]')?.click(), oops); return }
  if (P.done === view + krw) return; P.done = view + krw;
  const L = Z.map(([k, v]) => [k, v, get(k, v)]).filter(x => x[2]).sort((a, b) => a[2].m - b[2].m), R = span(L.map(x => x[2]));
  const box = stage(P, `<div class="filt"><p class="sub">흔히 있을 법한 크기로 맞춰 견줬습니다.</p></div>${axis(R)}`);
  pages(box, L.map(([k, v, e]) => line(e, R, {g: k + '|' + v, n: `${S[k].n} ${size(k, v)}`, s: `<span class="wd">믿을 만한 정도: </span>${GRADE[I.test.shocks[k][side(v)].grade][0]}`})), 64, P);
  box.onclick = x => { const b = x.target.closest('[data-g].row'); if (b) { const [k, v] = b.dataset.g.split('|'); st = {k, v: +v}; keep.set('k', k); keep.set('v.' + k, +v); board(); T.open(0); paint() } };
};
const stock = t => {
  const i = by.get(t), r = I.t[i]; document.title = i == null ? '만약에' : `만약에 · ${r[1]}`; const B = shell(); draw = () => {};
  if (i == null) { B.innerHTML = `<div class="hd2"><a class="back" href="#now" aria-label="목록으로">‹</a><h2>${esc(t)}</h2></div><p class="lead">이 화면에 없는 종목입니다. 상장한 지 열 달이 안 됐거나, 시세를 모으지 않는 종목입니다.</p>`; return }
  B.className = 'body st'; B.innerHTML = `<div class="hd2"><a class="back" href="#now" aria-label="목록으로">‹</a><h2>${esc(r[1])}</h2><span class="sub">${esc(r[0])} · ${esc(r[4])}</span><span class="filt">${r[2] === 'US' ? wonBtn() : ''}</span></div>`;
  T = tabs(B, 'stock', [['이 충격', P => has(st.k, st.v) ? one(P, i) : paint()], ['무엇에 약한가', P => five(P, (k, v) => est(i, k, v, krw))]]); draw = T.again; paint();
  const b = $('[data-c]', B); if (b) b.onclick = () => { krw = !krw; keep.set('krw', krw); b.setAttribute('aria-pressed', krw); T.again() };
};

/* ── 내 종목: 이 기기 안에서만 셈한다. 장부에서 부른 것은 저장하지도 않는다 ── */
let book = null, acct = 'all';
const code = t => { t = String(t).split(':').pop().trim().toUpperCase().replace(/\.K[SQ]$/, ''); return by.has(t) ? t : by.has(t.replace(/[./]/g, '-')) ? t.replace(/[./]/g, '-') : t };
const mine = () => {                                       // {L: [[번호, 비중]], cash, miss: [이름]}
  if (!book) { const L = keep.get('mine', []).map(([t, w]) => [by.get(t), +w]).filter(x => x[0] != null && x[1] > 0), q = L.reduce((a, x) => a + x[1], 0); return {L: L.map(([i, w]) => [i, w / q]), cash: 0, miss: [], lost: 0} }
  const m = new Map(), miss = new Map(); let cash = 0, all = 0;
  for (const a of book.acc) if (acct === 'all' || acct === a.id) {
    for (const h of a.h) { const p = book.px.get(h.t) ?? (by.has(h.t) ? I.t[by.get(h.t)][5] : h.avg), x = h.q * (p || 0) * (h.usd ? I.now.fx : 1); if (!(x > 0)) { if (h.q > 0) miss.set(h.n, 0); continue } all += x; by.has(h.t) ? m.set(by.get(h.t), (m.get(by.get(h.t)) || 0) + x) : miss.set(h.n, (miss.get(h.n) || 0) + x) }
    const c = (+a.cash.KRW || 0) + (+a.cash.USD || 0) * I.now.fx; if (c > 0) { cash += c; all += c }
  }
  const lost = [...miss.values()].reduce((a, x) => a + x, 0), q = all - lost || 1;
  return {L: [...m].map(([i, x]) => [i, x / q]), cash: cash / q, miss: [...miss.keys()], lost: all ? lost / all : 0};
};
const callBook = async () => {
  const r = await fetch('/api/wealth/book', {cache: 'no-store'}); if (r.status === 401) throw Error('lock'); if (!r.ok) throw Error('off');
  const b = (await r.json()).book, H = b?.holdings?.accounts || {}, px = new Map();
  try { (await (await fetch('/stock/data/universe.json', {cache: 'no-cache'})).json()).items.forEach(u => px.set(u.k, u.p)) } catch {}
  const acc = (b?.accounts?.accounts || []).map(a => ({id: String(a.id), n: a.name || a.id, cash: H[a.id]?.cash || {}, h: (H[a.id]?.holdings || []).map(x => ({t: code(x.ticker), n: x.name || x.ticker, q: +x.qty || 0, avg: +x.avg || 0, usd: x.cur === 'USD'}))})).filter(a => a.h.length);
  if (!acc.length) throw Error('none'); book = {acc, px}; acct = 'all';
};
const SOLO = '적은 종목과 비중은 이 기기에만 남습니다. 자산관리사 장부에서 불러오는 기능은 seoks.app 안에서만 되므로 이 화면에는 없습니다.';
const LOCK = '적은 종목과 비중은 이 기기에만 남고 서버로 보내지 않습니다. 장부에서 부른 내용은 이 기기에도 저장하지 않아, 화면을 닫으면 사라집니다.';
const total = P => {
  const {k, v} = st, M = mine(), e = basket(M.L, k, v, true); if (!e) { P.innerHTML = '<p class="lead">셈할 수 있는 종목이 없습니다.</p>'; return }
  const q = 1 - M.cash; e.m *= q; e.h *= q;
  const L = M.L.map(([i, w]) => [i, w, est(i, k, v, true)]).filter(x => x[2]).sort((a, b) => a[1] * a[2].m - b[1] * b[2].m), R = span(L.map(x => x[2])), g = I.test.shocks[k][side(v)];
  const box = stage(P, `${book && book.acc.length > 1 ? `<div class="filt">${[['all', '전체'], ...book.acc.map(a => [a.id, a.n])].map(([a, n]) => `<button type="button" data-a="${esc(a)}" aria-pressed="${a === acct}">${esc(n)}</button>`).join('')}</div>` : ''}<div class="hero ${cls(e.m)}"><b class="big">${big(e.m)}</b><p>내 종목을 모두 더하면 한 달 동안 <b>${rng(e)}</b> 사이로 셈합니다.<br><span class="sub">원화로 본 값입니다. 7종목 묶음으로 시험했을 때 ${Math.round(g.port * 100)}%가 범위에 들어왔습니다.${M.cash > .001 ? ` 현금 ${pct(M.cash, 0).slice(1)}는 움직이지 않는 것으로 봤습니다.` : ''}${M.miss.length ? ` 셈하지 못해 뺀 종목: ${esc(M.miss.join(', '))}${M.lost > .001 ? `(${pct(M.lost, 0).slice(1)})` : ''}.` : ''}</span></p></div>${axis(R)}`);
  pages(box, L.map(([i, w, x]) => line(x, R, {href: '#' + I.t[i][0], n: I.t[i][1], s: `비중 ${num(w * 100)}%<span class="wd"> · 몫 ${pct(w * x.m)}p</span>`})), 56, P);
  $$('[data-a]', P).forEach(b => b.onclick = () => { acct = b.dataset.a; P.page = 0; T.again(); $$('[data-a]', P).find(x => x.dataset.a === acct)?.focus() });
};
const edit = P => {
  if (P.done === 'edit') return; P.done = 'edit';
  if (book) { P.innerHTML = `<p class="lead">자산관리사 장부에서 불러온 종목으로 셈하고 있습니다. 종목을 고치려면 장부에서 고치세요.</p><p><a class="go" href="/wealth/">자산관리사 열기</a> <button type="button" class="go g" id="off">장부 내려놓기</button></p><p class="lead">${LOCK}</p>`; $('#off').onclick = () => { book = null; mineView() }; return }
  let L = keep.get('mine', []);
  P.innerHTML = `<form class="add"><input id="new" list="all" placeholder="종목 이름이나 코드" autocomplete="off" aria-label="더할 종목"><button class="go">더하기</button><p id="msg" role="status"></p></form><div class="fill"></div><p class="note sub">비중은 합이 100이 아니어도 됩니다. 서로의 비율로 셈합니다. ${solo ? SOLO : LOCK}</p>`;
  const box = $('.fill', P), save = () => { keep.set('mine', L.length ? L : null) };
  const show = () => { pages(box, L.map(([t, w]) => () => `<li><span class="nm"><b>${esc(I.t[by.get(t)]?.[1] || t)}</b><small>${esc(t)}</small></span><input inputmode="decimal" value="${esc(w)}" data-w="${esc(t)}" aria-label="${esc(t)} 비중"><span>%</span><button type="button" data-del="${esc(t)}" aria-label="${esc(t)} 빼기">✕</button></li>`), 60, P, wide.matches ? 2 : 1, 'edit') };
  box.onclick = e => { const b = e.target.closest('[data-del]'); if (b) { L = L.filter(x => x[0] !== b.dataset.del); save(); L.length ? show() : mineView() } };
  box.onchange = e => { const w = e.target.closest('[data-w]'); if (w) { const x = Math.max(0, parseFloat(w.value) || 0); L = L.map(y => y[0] === w.dataset.w ? [y[0], x] : y); w.value = x; save() } };
  $('.add').onsubmit = e => { e.preventDefault(); const s = $('#new').value, r = search(s)[0]; if (!r) { $('#msg').textContent = s.trim() ? '찾지 못했습니다.' : ''; return } if (L.some(x => x[0] === r[0])) { $('#msg').textContent = `이미 있는 종목입니다: ${r[1]}`; return } L = [...L, [r[0], 10]]; save(); $('#new').value = ''; $('#msg').textContent = `더했습니다: ${r[1]} 10%`; P.page = 1e3; show(); $('#new').focus() };
  show();
};
const mineView = () => {
  document.title = '만약에 · 내 종목'; const B = shell(); draw = () => {};
  if (!book && !keep.get('mine', []).length) {
    B.innerHTML = `<div class="tabs"><button type="button" aria-selected="true" tabindex="-1">내 종목</button></div><div class="panel"><div class="start">${solo ? '' : `<div><h2>장부에서 부르기</h2><p>자산관리사에 적어 둔 계좌를 그대로 불러 셈합니다. 자산관리사 잠금을 푼 기기에서만 됩니다.</p><button type="button" class="go" id="call">장부 부르기</button><p id="cm" role="status"></p></div>`}<div><h2>직접 적기</h2><p>종목과 비중을 손으로 적습니다. 궁금한 묶음을 만들어 볼 때도 씁니다.</p><button type="button" class="go g" id="hand">종목 적기</button></div><p class="lock">${solo ? SOLO : LOCK}</p></div></div>`;
    $('#hand').onclick = () => { B.innerHTML = ''; keep.set('tab.mine', 2); frame(B) };
    if (!solo) $('#call').onclick = async e => { const b = e.currentTarget; b.disabled = true; $('#cm').textContent = '부르는 중입니다.'; try { await callBook(); keep.set('tab.mine', 0); if (view === 'mine') mineView() } catch (x) { b.disabled = false; $('#cm').innerHTML = x.message === 'lock' ? '이 기기는 아직 잠겨 있습니다. <a href="/wealth/">자산관리사에서 잠금을 풀고</a> 다시 눌러 주세요.' : x.message === 'none' ? '장부에 종목이 없습니다.' : '장부에 닿지 못했습니다. 잠시 뒤 다시 눌러 주세요.' } };
    return;
  }
  frame(B);
};
const frame = B => { T = tabs(B, 'mine', [['이 충격', P => has(st.k, st.v) ? total(P) : paint()], ['무엇에 약한가', P => five(P, (k, v) => { const M = mine(), e = basket(M.L, k, v, true); return e && {m: e.m * (1 - M.cash), h: e.h * (1 - M.cash)} })], [book ? '장부' : '종목 고치기', edit]]); draw = T.again; paint() };

/* ── 성적 ── */
const HOW = `<li><h3>가운데 값</h3>지난 5년 동안 그 종목이 금리나 유가를 얼마나 따라 움직였는지 재고, 충격의 크기를 곱합니다. 우연히 튄 값을 누르려고 같은 업종의 평균 쪽으로 조금 당깁니다.</li><li><h3>범위</h3>충격과 상관없이 그 종목이 한 달에 흔들리는 폭입니다. 열 번에 여덟 번을 담으려 했는데 시험에서는 일곱 번쯤만 들어왔습니다. 그래서 1.26배로 넓혔습니다.</li><li><h3>지난 사례</h3>한 달 변화가 비슷했던 때의 실제 값을 함께 보여 줍니다. 가운데 값에 섞어 보기도 했지만 오차가 커져서, 견줘 보는 근거로만 둡니다.</li>`;
const LIMIT = `<li><h3>예보가 아닙니다</h3>충격이 온다면 얼마나 흔들릴지를 셈할 뿐, 충격이 올지는 말하지 않습니다. 앞날의 확률은 예보 앱이 맡습니다.</li><li><h3>까닭을 모릅니다</h3>경기가 좋아서 오르는 금리와 물가 때문에 오르는 금리를 가르지 못합니다. 금리·유가·환율의 성적이 약한 가장 큰 까닭으로 추정합니다.</li><li><h3>실제가 더 나쁠 수 있습니다</h3>지금까지 살아남은 종목만 담겨 있습니다. 사라진 회사가 빠져 있어 큰 충격의 피해는 여기 나온 것보다 클 수 있습니다.</li>`;
const test = () => {
  document.title = '만약에 · 성적'; draw = () => {}; main.innerHTML = '<section class="page"></section>';
  const X = K.flatMap(k => ['up', 'dn'].filter(s => I.test.shocks[k][s]).map(s => [k, s, I.test.shocks[k][s]])).sort((a, b) => b[2].rc - a[2].rc), nm = (k, s) => ({rate: '금리', oil: '유가', fx: '환율', spx: '미국 주가', sox: '반도체'}[k]) + (k === 'spx' || k === 'sox' ? ' 급락' : s === 'up' ? ' 오름' : ' 내림');
  tabs($('.page'), 'test', [['과거 성적', P => { P.innerHTML = `<h2>급락은 제법 맞히고 금리·유가·환율은 서툽니다</h2><p class="lead">2016년부터 2026년까지는 떼어 두고, 충격마다 그 전 자료만으로 셈한 뒤 실제와 견줬습니다. "약한 쪽"과 "강한 쪽"은 셈으로 가른 아래 5분의 1과 위 5분의 1입니다. ${I.live?.n ? `범위를 넓힌 뒤 새로 겪은 충격 ${I.live.n}번에서는 ${Math.round(I.live.cov * 100)}%가 들어왔습니다. 목표는 80%입니다.` : '넓힌 범위가 맞는지는 앞으로 올 충격으로 확인합니다. 아직 한 번도 없었습니다.'}</p><table class="cmp"><tr><th>충격</th><th class="g">믿을 만한 정도</th><th class="x">사례</th><th>약한 쪽의 <br>실제 평균</th><th>강한 쪽의 <br>실제 평균</th><th class="x">오르내림을 <br>맞힌 비율</th><th class="x">넓히기 전 <br>범위에 든 비율</th></tr>${X.map(([k, s, g]) => `<tr><td>${nm(k, s)}</td><td class="g">${dots(g.grade)}${GRADE[g.grade][0]}</td><td class="x">${g.cases}번</td><td>${pct(g.low)}</td><td>${pct(g.high)}</td><td class="x">${Math.round(g.sign * 100)}%</td><td class="x">${Math.round(g.cov * 100)}%</td></tr>`).join('')}</table>` }],
    ...(wide.matches ? [['셈하는 법과 한계', HOW + LIMIT]] : [['셈하는 법', HOW], ['한계', LIMIT]]).map(([n, h]) => [n, P => { P.innerHTML = `<ul class="cols">${h}</ul>` }])]);
};

/* ── 찾기 ── */
const q = $('#q'), hits = $('#hits'); let sel = 0, found = [];
const flat = s => String(s).toUpperCase().replace(/\s+/g, '');
const search = s => { s = flat(s); if (!s) return []; const rank = r => { const n = flat(r[1]); return r[0] === s ? 0 : n === s ? 1 : r[0].startsWith(s) ? 2 : n.startsWith(s) ? 3 : n.includes(s) ? 4 : 9 }; return I.t.map(r => [rank(r), r]).filter(x => x[0] < 9).sort((a, b) => a[0] - b[0] || (a[1][3] === 'etf') - (b[1][3] === 'etf') || a[1][1].length - b[1][1].length).slice(0, 7).map(x => x[1]) };
const list = () => { hits.hidden = !found.length; q.setAttribute('aria-expanded', !hits.hidden); hits.innerHTML = found.map((r, i) => `<li role="option" id="h${i}" data-t="${esc(r[0])}" aria-selected="${i === sel}"><b>${esc(r[0])}</b><span>${esc(r[1])}</span></li>`).join(''); found.length ? q.setAttribute('aria-activedescendant', 'h' + sel) : q.removeAttribute('aria-activedescendant') };
const close = () => { found = []; list() }, go = t => { close(); q.value = ''; q.blur(); location.hash = t };
q.addEventListener('input', () => { if (I) { found = search(q.value); sel = 0; list() } });
q.addEventListener('keydown', e => { if (/^Arrow(Up|Down)$/.test(e.key)) { e.preventDefault(); sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + found.length) % (found.length || 1); list() } if (e.key === 'Escape') close() });
q.addEventListener('blur', () => setTimeout(close, 150));
hits.addEventListener('pointerdown', e => { const li = e.target.closest('li'); if (li) { e.preventDefault(); go(li.dataset.t) } });
$('#find').addEventListener('submit', e => { e.preventDefault(); const s = q.value.trim(); if (!I || !s) return; const r = found[sel] || search(s)[0]; go(r ? r[0] : flat(s).replace(/[^A-Z0-9.\-]/g, '') || 'now') });

const route = () => {
  if (!I) return; let h = 'now'; try { h = decodeURIComponent(location.hash.slice(1)) || 'now' } catch {} view = h;
  $$('nav a').forEach(a => a.dataset.v === h ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  ({now, mine: mineView, test}[h] || (() => stock(h.toUpperCase())))(); sweep();
};
addEventListener('hashchange', route); wide.addEventListener('change', route);
W.open().then(() => {
  ({I, by} = W); const k = keep.get('k', 'spx'); st.k = S[k] ? k : 'spx'; st.v = snap(st.k, keep.get('v.' + st.k, S[st.k].first));
  $('#asof').textContent = `${md(I.asof)} 종가까지${(Date.now() - Date.parse(I.asof)) / 864e5 > 12 ? ' · 갱신이 늦었습니다' : ''}`; route();
}).catch(() => { main.innerHTML = '<p class="load">지난 기록을 불러오지 못했습니다. 잠시 뒤 다시 열어 주세요.</p>' });
}
