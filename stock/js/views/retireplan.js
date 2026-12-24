// 노후 설계 새 화면 — 노후 탭(?only=retire#plan): 계획 한 문장 → 답 → 물음 넷 → 그림과 눈금 넷
// 입력·저장은 plan.js를 그대로 쓰고(내 숫자 고치기 서랍 안), 여기서는 답과 그림, 눈금으로 바꿔 보기만 맡는다.
import { $, $$, el, store } from '../ui/dom.js';
import { esc } from '../ui/format.js';
import { soft, verText, plot, svgIn, clearChart, tx, drawer, sliders, C, wonF as won, keep, isNarrow } from '../ui/lab.js';
import { thisYear } from '../core/plan.js';
import { loadPx, monthEndSeries } from '../core/data.js';
import { initPlan, useRetire, planApply, planRefresh } from './plan.js';
import { quick, withSliders, avgRate, badDays, lastProb, safeSpend, fit } from './retirecalc.js';

const Q = [['age', '몇 살까지 가나'], ['spend', '매달 얼마까지 써도 되나'], ['gap', '연금 받기 전까지 버티나'], ['bad', '나쁜 일이 겹치면']];
const LV = [
  { k: 'monthly', name: '매달 모으기', lo: 0, hi: 5e6, step: 1e4, fmt: (v) => won(v) },
  { k: 'retireAge', name: '은퇴하는 나이', lo: 55, hi: 70, step: 1, fmt: (v) => `${v}세` },
  { k: 'expenseToday', name: '은퇴 뒤 매달 쓰기', lo: 5e5, hi: 7e6, step: 1e4, fmt: (v) => won(v) },
  { k: 'rate', name: '모으는 동안 한 해 수익률', lo: 2, hi: 12, step: 0.1, fmt: (v) => `${(+v).toFixed(1)}%` },
];
let root, q = 'age', P = null, B = null, N = null, S = null, ui, dMine, rets = null, err = '', seq = 0, tm = 0;
const cache = new Map();

export function initRetirePlan(view) {
  root = view;
  view.innerHTML = `<div class="nx">
    <section class="cond"><p id="rtCond"></p><div class="bt"><button class="nxb main" type="button" id="rtEdit">내 숫자 고치기</button></div></section>
    <section class="say" aria-live="polite"><h1 id="rtH" data-textfit="off"></h1><p id="rtP"></p></section>
    <nav class="qs" aria-label="물음">${Q.map(([k, t]) => `<button class="q" type="button" data-q="${k}" aria-pressed="${k === q}"><span>${t}</span><strong>…</strong><small>계산하는 중</small></button>`).join('')}</nav>
    <section class="body"><div class="stage"><div class="sh" id="rtSh"></div><div class="chart" id="rtChart"></div><div class="under" id="rtUnder"${soft()}></div></div>
      <aside class="slide"><h2>하나만 바꾼다면</h2><div class="sl" id="rtSl"></div><div class="act"><button class="nxb" type="button" id="rtUndo">원래대로</button><button class="nxb main" type="button" id="rtSave">이대로 계획 바꾸기</button></div></aside></section>
    <footer class="foot"${soft()}><span>금액은 모두 지금 돈이고, 세금과 건강보험료는 빠져 있어요.</span><span>계획을 돕는 계산이에요. 수익을 약속하지 않아요.${verText()}</span></footer>
  </div>`;
  const host = el('<div class="rtin"></div>');
  dMine = drawer(view, { id: 'dwMine', title: '내 숫자 고치기', body: host, onOpen: planRefresh });
  host.before(el('<p class="dn">고치면 바로 계획이 바뀌고, 로그인한 계정에 저장돼요.</p>'));
  host.after(el('<div class="dwf"><button class="nxb main" type="button" id="rtView">이 숫자로 보기</button></div>'));
  $('#rtView', view).onclick = () => dMine.close();
  $('#rtEdit', view).onclick = () => dMine.open();
  ui = sliders($('#rtSl', view), LV, { input: (k, v) => { N = { ...N, [k]: v }; paint(); }, fit: (k, v) => { N = { ...N, [k]: v }; paint(); } });
  $('#rtUndo', view).onclick = () => { N = { ...B }; paint(); };
  $('#rtSave', view).onclick = save;
  $$('.q', view).forEach((b) => { b.onclick = () => { q = b.dataset.q; $$('.q', view).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); paint(); if (isNarrow()) $('.body', view).scrollIntoView({ block: 'start', behavior: 'smooth' }); }; });
  useRetire({ done: onPlan, fail: (m) => { err = m; onFail(); } });
  loadPx('SPY').then((px) => { const v = monthEndSeries(px).v.slice(0, -1); rets = v.slice(1).map((x, i) => x / v[i] - 1); later(); }).catch(() => { rets = false; if (P) paint(); });
  initPlan(host);
}

function onPlan(plan) {
  err = plan.endAge <= plan.retireAge ? '기대 수명은 은퇴 나이보다 많아야 해요.' : '';
  if (err) { onFail(); return; }
  P = structuredClone(plan);
  B = { monthly: +P.monthly || 0, retireAge: +P.retireAge, expenseToday: +P.expenseToday || 0, rate: +avgRate(P).toFixed(2) };
  N = { ...B }; S = null; cache.clear();
  paint();
}
function onFail() {
  P = null; $('#rtCond', root).textContent = '숫자를 고치면 다시 계산해요.';
  $('#rtH', root).textContent = '이 숫자로는 계산할 수 없어요'; $('#rtP', root).textContent = err;
  $$('.q', root).forEach((b) => { $('strong', b).textContent = '–'; $('small', b).textContent = '숫자를 고쳐 주세요'; });
  $('#rtSh', root).innerHTML = $('#rtUnder', root).innerHTML = '';
  clearChart($('#rtChart', root), '<button class="nxb main" type="button">내 숫자 고치기</button>', 'none'); $('#rtChart button', root).onclick = () => dMine.open();
}
function save() {
  const x = withSliders(P, N), patch = {};
  if (N.monthly !== B.monthly) patch.monthly = N.monthly;
  if (N.expenseToday !== B.expenseToday) patch.expenseToday = N.expenseToday;
  if (N.rate !== B.rate) patch.accSegs = x.accSegs;
  if (N.retireAge !== B.retireAge) { patch.retireAge = N.retireAge; patch.pensions = x.pensions; if (x.endAge !== P.endAge) patch.endAge = x.endAge; }
  planApply(patch);
}

// ------------------------------------------------------------------ 계산
const memo = (name, f) => { const k = name + JSON.stringify(N); if (!cache.has(k)) cache.set(k, f()); return cache.get(k); };
const peek = (name) => cache.get(name + JSON.stringify(N));
const changed = () => LV.some((d) => Math.abs(N[d.k] - B[d.k]) > 1e-9);
const ageKo = (a) => { const m = Math.round(a * 12); return `${Math.floor(m / 12)}세${m % 12 ? ` ${m % 12}개월` : ''}`; };
const durKo = (y) => { const m = Math.max(1, Math.round(y * 12)); return [m >= 12 ? `${Math.floor(m / 12)}년` : '', m % 12 ? `${m % 12}개월` : ''].filter(Boolean).join(' '); };
/** 계획 하나를 그림에 쓸 모양으로(모든 금액 지금 돈) */
function view(p) {
  const r = quick(p), lp = r.lp, infl = (+p.inflation || 0) / 100, real = (v, m) => v / Math.pow(1 + infl, m / 12), Mr = Math.round((p.retireAge - p.age) * 12);
  const path = lp.path.map((v, m) => real(v, m)), dep = lp.depletionAge == null ? null : lp.depletionAge;
  const k0 = lp.rows.findIndex((x) => x.pension > 0), yrs = [];
  lp.rows.forEach((x) => {
    if (x.k % 12 === 0) yrs.push({ age: p.retireAge + x.k / 12, exp: 0, pen: 0, own: 0, gap: 0 });
    const y = yrs[yrs.length - 1], e = real(x.expense, Mr + x.k), pn = real(x.pension, Mr + x.k), need = Math.max(0, e - pn), out = dep != null && x.k >= Math.round((dep - p.retireAge) * 12);
    y.exp += e / 12; y.pen += Math.min(pn, e) / 12; y[out ? 'gap' : 'own'] += need / 12;
  });
  return { p, r, path, Mr, dep, ok: dep == null, full: r.gap >= -1, left: path[path.length - 1], fv: path[Mr], yrs, k0, penAge: k0 < 0 ? null : p.retireAge + k0 / 12, pen: k0 < 0 ? 0 : Math.max(...lp.rows.map((x) => real(x.pension, Mr + x.k))), noPen: k0 < 0 };
}
/** 무거운 계산(확률, 넉넉한 생활비)은 눈금을 멈춘 뒤에 */
function later() {
  clearTimeout(tm); const id = ++seq;
  tm = setTimeout(() => {
    if (id !== seq || !P || !rets) return;
    const p = withSliders(P, N), had = cache.size;
    if (q === 'age') memo('pb', () => lastProb(p, rets));
    if (q === 'spend') memo('sf', () => safeSpend(p, rets, memo('fx', () => fit(P, N, 'expenseToday')) || 0));
    if (cache.size !== had) paint(true);
  }, 260);
}

// ------------------------------------------------------------------ 글
const lk = (t, sel) => `<button class="lk" type="button" data-go="${esc(sel)}">${esc(t)}</button>`;
function cond() {
  const n = (store('ss.plans')?.list || []).length;
  $('#rtCond', root).innerHTML = `${P.example ? '<span class="ex">예시 숫자</span> ' : ''}${n > 1 ? `${lk(P.name, '#planTabs')}: ` : ''}${lk(`${P.age}세`, '#rp_birthYear')}에 ${lk(won(P.initial), '#rp_initial')}을 모았고, 매달 ${lk(won(P.monthly), '#rp_monthly')}씩 더해 ${lk(`${P.retireAge}세`, '#rp_retireAge')}에 은퇴한 뒤 매달 ${lk(won(P.expenseToday), '#rp_expenseToday')}을 써요`;
  $$('[data-go]', root).forEach((b) => { b.onclick = () => dMine.open(b.dataset.go); });
}
function paint(keepLate) {
  if (!P) return;
  cond();
  const c = changed(), b = S?.b || view(P), n = c ? memo('v', () => view(withSliders(P, N))) : b; S = { b };
  const need = memo('nd', () => Object.fromEntries(LV.map((d) => [d.k, fit(P, N, d.k)])));
  const lim = Math.max(need.expenseToday || 0, n.full ? N.expenseToday : 0), end = n.p.endAge, bad = memo('bd', () => badDays(n.p)), all = bad[4];
  const pb = peek('pb'), sf = peek('sf');
  // 물음 넷
  const gapY = n.noPen ? null : n.k0 / 12, holds = n.ok || (!n.noPen && n.dep >= n.penAge), gapSum = n.yrs.reduce((t, y) => t + (n.noPen || y.age < n.penAge - 1e-9 ? (y.exp - y.pen) * 12 : 0), 0), over = N.expenseToday - lim;
  const A = {
    age: [n.ok ? `${end}세까지` : ageKo(n.dep), n.full ? ['good', '끝까지 가요'] : n.ok ? ['mid', '남겨 줄 돈은 모자라요'] : ['bad', `${durKo(end - n.dep)} 모자라요`]],
    spend: [lim ? won(lim) : '어려워요', !lim ? ['bad', '한 푼도 쓰기 어려워요'] : over > 0 ? ['bad', `계획보다 ${won(over)} 적어요`] : over > -1e4 ? ['mid', '계획과 딱 맞아요'] : ['good', `${won(-over)} 여유 있어요`]],
    gap: n.noPen ? ['연금이 없어요', ['mid', '모은 돈으로만 살아요']] : n.k0 === 0 ? ['바로 받아요', ['good', '은퇴하면 연금이 나와요']] : [holds ? '버텨요' : '못 버텨요', holds ? (n.ok ? ['good', `${durKo(gapY)} 동안 ${won(gapSum)}`] : ['mid', `그 뒤 ${ageKo(n.dep)}에 바닥`]) : ['bad', `${ageKo(n.dep)}에 바닥나요`]],
    bad: [all.age == null ? `${end}세까지` : ageKo(all.age), all.age == null ? ['good', '그래도 끝까지 가요'] : ['bad', `${durKo(end - all.age)} 모자라요`]],
  };
  $$('.q', root).forEach((x) => { const [v, [t, s]] = A[x.dataset.q]; $('strong', x).textContent = v; const m = $('small', x); m.textContent = s; m.className = t; });
  // 큰 답
  const W = [need.monthly != null && need.monthly > N.monthly && `매달 ${won(need.monthly - N.monthly)} 더 모으`, need.retireAge != null && need.retireAge > N.retireAge && `${need.retireAge - N.retireAge}년 더 일하`, need.expenseToday && over > 0 && `은퇴 뒤 매달 ${won(over)} 덜 쓰`].filter(Boolean);
  const way = W.length ? `${W.join('거나, ')}면 돼요.` : '눈금 하나만 바꿔서는 어려워요. 둘 이상을 함께 움직여 보세요.';
  const diff = c ? `${LV.filter((d) => Math.abs(N[d.k] - B[d.k]) > 1e-9).map((d) => `${d.name} ${d.fmt(B[d.k])}→${d.fmt(N[d.k])}`).join(', ')}. ` : '';
  const G = (t, s) => `<span class="${t}">${esc(s)}</span>`;
  const H = {
    age: () => [`${c ? '이렇게 바꾸면' : '지금 계획이면'} ${n.ok ? `${G('good', `${end}세까지`)} 쓰고도 남아요` : `${G('bad', ageKo(n.dep))}까지 쓸 수 있어요`}`,
      diff + (n.full ? `${end}세에 ${won(n.left)}이 남아요.${n.left < N.expenseToday * 12 ? ' 한 해 생활비보다 적어서 여유는 크지 않아요.' : ''}` : n.ok ? `${end}세에 ${won(n.left)}이 남는데, 남겨 주려는 돈에는 모자라요. ${way}` : `${end}세까지 가려면 ${way}`)],
    spend: () => [lim ? `${end}세까지 쓰려면 매달 ${won(lim)}이 한도예요` : `이 계획으로는 ${end}세까지 쓸 돈이 모자라요`, over > 0 ? `계획한 ${won(N.expenseToday)}은 ${won(over)} 많아요.` : over > -1e4 ? `계획한 ${won(N.expenseToday)}이 한도에 딱 맞아요.` : `계획한 ${won(N.expenseToday)}은 이보다 ${won(-over)} 적어 여유 있어요.`],
    gap: () => (n.noPen ? ['받을 연금이 없는 계획이에요', '생활비를 모두 모은 돈에서 꺼내요. 연금이 있으면 내 숫자 고치기에서 넣어 주세요.'] : n.k0 === 0 ? ['은퇴하면 바로 연금이 나와요', '모은 돈만으로 지내는 기간이 없어요.'] : [`연금 받기 전 ${durKo(gapY)}은 모은 돈으로 ${holds ? '버텨요' : G('bad', '버티지 못해요')}`, `${n.p.retireAge}세부터 ${ageKo(n.penAge)}까지 생활비로 모두 ${won(gapSum)}을 꺼내 써요.`]),
    bad: () => [all.age == null ? `나쁜 일 셋이 겹쳐도 ${G('good', `${end}세까지`)} 가요` : `나쁜 일 셋이 겹치면 ${G('bad', ageKo(all.age))}에 바닥나요`, all.age != null && all.age <= 75 ? '병원비가 더 들기 시작하는 75세가 되기 전에 돈이 먼저 바닥나서, 병원비는 이 결과에 영향이 없어요.' : '은퇴 첫해 폭락, 한 해 쉬기, 75세부터 드는 병원비를 모두 넣은 값이에요.'],
  }[q]();
  $('#rtH', root).innerHTML = keep(H[0]); $('#rtP', root).innerHTML = H[1];
  // 눈금
  const pp = (d, v) => (d.k === 'rate' ? `${Math.abs(v).toFixed(1)}%p` : d.k === 'retireAge' ? `${Math.abs(v)}년` : won(Math.abs(v)));
  ui.set(N, B, Object.fromEntries(LV.map((d) => { const v = need[d.k]; return [d.k, n.full ? { t: d.k === 'expenseToday' ? `한도는 <b>${won(lim)}</b>` : '지금 눈금으로 끝까지 가요' } : v == null || (d.k === 'expenseToday' ? v >= N[d.k] : v <= N[d.k]) ? { t: '이것만으로는 어려워요' } : { t: `<b>${d.fmt(v)}</b>${d.k === 'retireAge' ? '면' : d.k === 'rate' ? '면' : '이면'} 돼요 (${v > N[d.k] ? '+' : '−'}${pp(d, v - N[d.k])})`, fit: v }]; })));
  $('#rtUndo', root).disabled = $('#rtSave', root).disabled = !c;
  draw({ c, b, n, lim, sf, pb, bad, holds, gapY });
  if (!keepLate) later();
}

// ------------------------------------------------------------------ 그림
const mt = (v) => (v ? won(v).replace(/원$/, '') : '0');
function draw({ c, b, n, lim, sf, pb, bad, holds, gapY }) {
  const box = $('#rtChart', root), un = $('#rtUnder', root), p = n.p, end = p.endAge, nr = isNarrow();
  const head = (nm, t) => { $('#rtSh', root).innerHTML = `<p class="lead"><span class="nm">${nm}</span>${t}</p>`; };
  if (q === 'age') {
    const top = Math.max(...n.path) > n.fv * 1.01;
    const PB = rets === false ? '' : ` 주가가 S&P 500처럼 오르내린다고 보면 ${end}세까지 남을 확률은 <b>${pb == null ? '계산하는 중이에요' : keep(`${Math.round(pb * 100)}%예요`)}</b>.`;
    head('나이마다 남은 돈', `${c ? '주황 선이 바꾼 계획, 점선이 원래 계획이에요.' : n.Mr > 0 ? `${p.retireAge}세에 ${won(n.fv)}${top ? '이 되고, 꺼내 쓰는 동안에도 더 불어나요.' : '으로 가장 많고, 그 뒤로는 꺼내 쓰면서 줄어요.'}` : '은퇴한 뒤 꺼내 쓰는 돈이에요.'}${PB}`);
    un.innerHTML = `<p class="note">모으는 동안 한 해 ${N.rate.toFixed(1)}%${p.accSegs.length > 1 ? '(구간 평균)' : ''}, 은퇴 뒤 ${p.decSegs.map((s) => s.rate).join('→')}%로 불어나고 물가는 ${p.inflation}%씩 오른다고 봤어요. 확률은 S&P 500의 1993년부터 월별 등락을 열두 달씩 이어 뽑고, 평균은 넣은 수익률에 맞춰 600번 돌린 값이에요.</p>`;
    const pts = (v) => v.path.map((y, m) => [p.age + m / 12, y]).filter((_, m) => m % 3 === 0 || m === v.path.length - 1), col = c ? C.alt : C.me, xt = [[p.age, '지금']];
    for (let a = Math.ceil((p.age + 3) / 10) * 10; a <= end; a += 10) xt.push([a, `${a}세`]);
    const ser = [{ d: pts(n), c: col, w: 3, area: 0.12 }]; if (c) ser.push({ d: pts(b), c: C.mkt, w: 2, dash: '6 5' });
    plot(box, { series: ser, x0: p.age, x1: end, y0: 0, y1: Math.max(...n.path, ...b.path) * 1.12, yf: mt, xt, top: 36, right: 22, label: '나이마다 남은 돈', hx: Array.from({ length: end - p.age + 1 }, (_, i) => p.age + i),
      extra: (X, Y, g) => {
        let s = ''; const T = g.T, y0 = Y(0), pen = n.noPen ? null : Math.max(p.retireAge, n.penAge), big = (t, x0, x1, k) => { if (x1 - x0 > t.length * 13) s += tx((x0 + x1) / 2, T - 12, t, { a: 'middle', c: C.t2, k }); };
        if (pen > p.retireAge) s += `<rect x="${X(p.retireAge)}" y="${T - 30}" width="${X(pen) - X(p.retireAge)}" height="${y0 - T + 30}" fill="${C.t1}" opacity=".07"/>`;
        big('모으는 때', X(p.age), X(p.retireAge)); if (pen) { big('연금 전', X(p.retireAge), X(pen), 'b'); big(`연금 매달 ${won(n.pen)}`, X(pen), g.W - g.R); } else big('쓰는 때', X(p.retireAge), g.W - g.R);
        if (n.Mr > 0) { const x = X(p.retireAge); s += `<circle cx="${x}" cy="${Y(n.fv)}" r="6" fill="${col}"/>` + tx(x - 12, Y(n.fv) - 9, won(n.fv), { a: 'end', c: C.t1, k: 'b halo' }); }
        if (!n.ok) { const x = X(n.dep), t = `${ageKo(n.dep)}에 바닥나요`, rt = x + t.length * 12 > g.W - g.R; s += `<rect x="${x}" y="${y0 - 7}" width="${g.W - g.R - x}" height="7" fill="${C.bad}"/><circle cx="${x}" cy="${y0}" r="6" fill="${C.bad}"/><path d="M${x} ${y0 - 8}V${y0 - 62}" stroke="${C.bad}"/>` + tx(rt ? g.W - g.R : x, y0 - 70, t, { a: rt ? 'end' : 'start', c: C.bad, k: 'b halo' }); }
        else s += tx(g.W - g.R, Math.max(T + 18, Math.min(Y(n.left) - 14, y0 - 40)), `${won(n.left)} 남음`, { a: 'end', c: n.full ? C.good : C.mid, k: 'b halo' });
        return s;
      },
      tip: (x) => `${x}세 (${thisYear() + x - p.age}년)<br>${c ? '바꾸면' : '남은 돈'} ${won(n.path[Math.round((x - p.age) * 12)] ?? 0)}${c ? `<br>원래 ${won(b.path[Math.round((x - p.age) * 12)] ?? 0)}` : ''}` });
    return;
  }
  if (q === 'spend') {
    head('한 달 생활비와 바닥나는 나이', `한도는 수익률이 해마다 똑같을 때의 계산이에요. ${rets === false ? '' : sf === undefined ? '주가가 오르내려도 넉넉한 금액을 계산하는 중이에요.' : sf ? `주가가 오르내려도 열에 여덟은 끝까지 남으려면 <b class="mid">매달 ${won(sf)}</b>이에요.` : '주가가 오르내리면 열에 여덟이 끝까지 남는 금액이 없어요.'}`);
    un.innerHTML = `<p class="note">은퇴한 뒤의 한 달 생활비예요. ${n.noPen ? '연금 없이 모은 돈에서만 꺼내 쓰는 금액이에요.' : `연금 ${won(n.pen)}까지 더해서 쓰는 금액이에요.`} 넉넉한 금액은 S&P 500의 월별 등락을 섞어 200번씩 돌려 찾아요.</p>`;
    const E = N.expenseToday, x0 = Math.max(0, Math.floor((Math.min(lim || E, E, sf ?? 1e12) * 0.75) / 5e5) * 5e5), x1 = Math.ceil((Math.max(lim, E) * 1.45) / 1e6) * 1e6 || 1e6, a0 = Math.floor(p.retireAge / 5) * 5;
    const pts = memo(`cv${x0}-${x1}`, () => Array.from({ length: 49 }, (_, i) => { const v = x0 + ((x1 - x0) * i) / 48, r = quick({ ...p, expenseToday: v }).lp; return [v, r.depletionAge ?? end]; }));
    const st = [1e5, 2e5, 5e5, 1e6, 2e6, 5e6].find((x) => (x1 - x0) / x <= (nr ? 3.5 : 6)) || 1e7, xt = []; for (let v = Math.ceil(x0 / st) * st; v <= x1; v += st) xt.push([v, v ? won(v) : '0']);
    plot(box, { series: [{ d: pts, c: C.me, w: 3 }], x0, x1, y0: a0, y1: end + 2, yf: (v) => `${v}세`, xt, top: 40, right: 26, label: '한 달 생활비와 바닥나는 나이',
      extra: (X, Y, g) => {
        let s = lim > x0 ? `<rect x="${g.L}" y="${g.T}" width="${X(Math.min(lim, x1)) - g.L}" height="${g.B - g.T}" fill="${C.good}" opacity=".09"/>` : '';
        const dot = (v, a, t, col, dy) => { const lf = X(v) + 14 + t.length * 12 > g.W - g.R; s += `<circle cx="${X(v)}" cy="${Y(a)}" r="7" fill="${col}"/>` + tx(X(v) + (dy < 0 ? 0 : lf ? -14 : 14), Y(a) + dy, t, { a: dy < 0 ? (lf ? 'end' : 'start') : lf ? 'end' : 'start', c: col, k: 'b halo' }); };
        if (lim) dot(lim, end, `한도 ${won(lim)}`, C.t1, -16);
        if (sf) dot(sf, end, `넉넉하게 ${won(sf)}`, C.mid, 28);
        if (Math.abs(E - lim) >= 1e4) dot(E, n.dep ?? end, `계획 ${won(E)}`, E > lim ? C.bad : C.good, E > lim ? 5 : 54);
        return s;
      },
      tip: (x, i) => `매달 ${won(Math.round(x / 1e4) * 1e4)}<br>${pts[i][1] >= end ? `${end}세까지 가요` : `${ageKo(pts[i][1])}에 바닥`}` });
    return;
  }
  if (q === 'gap') {
    const E = N.expenseToday, after = Math.max(0, E - n.pen);
    head('한 달 생활비를 어디서 쓰나', n.noPen ? '연금이 없어 생활비를 끝까지 모은 돈에서 꺼내요.' : n.k0 ? `${ageKo(n.penAge)} 전에는 연금이 없어 생활비를 모두 모은 돈에서 꺼내요. 연금이 다 나오면 ${after > 5e3 ? `매달 ${won(after)}만 꺼내면 돼요.` : '연금만으로 생활비가 돼요.'}` : '은퇴하자마자 연금이 나와서 빈 기간이 없어요.');
    const at = n.noPen ? 0 : n.path[Math.min(n.path.length - 1, n.Mr + n.k0)] ?? 0;
    un.innerHTML = `<p class="note">${n.noPen || !n.k0 ? '' : `이 ${durKo(gapY)}이 지나면 모은 돈은 ${won(n.fv)}에서 ${won(holds ? at : 0)}으로 바뀌어요. `}막대 하나가 한 해예요.${n.noPen ? '' : ' 물가만큼 오르는 연금은 지금 돈으로 늘 같은 높이예요.'}</p>`;
    svgIn(box, (W, H) => {
      const L = nr ? 66 : 78, R = nr ? 74 : 104, T = 26, Bm = 30, mx = Math.max(...n.yrs.map((y) => y.exp)) * 1.12 || 1, k = n.yrs.length, w = (W - L - R) / k, Y = (v) => T + (H - T - Bm) * (1 - v / mx), step = [1e5, 2e5, 5e5, 1e6, 2e6, 5e6].find((x) => mx / x <= 5) || 1e7; let s = '';
      for (let v = 0; v <= mx; v += step) s += `<path d="M${L} ${Y(v)}H${W - R}" stroke="${C.line}"/>` + tx(L - 8, Y(v) + 5, mt(v), { a: 'end' });
      n.yrs.forEach((y, i) => { const x = L + i * w + 1.5, bw = Math.max(1, w - 3); let a = 0; const bar = (v, col, op = 1) => { if (v > 1) s += `<rect x="${x.toFixed(1)}" y="${Y(a + v).toFixed(1)}" width="${bw.toFixed(1)}" height="${(Y(a) - Y(a + v)).toFixed(1)}" fill="${col}" opacity="${op}"/>`; a += v; }; bar(y.pen, C.pen); bar(y.own, y.pen < 1 ? C.altf : C.me); bar(y.gap, C.bad, 0.55); if (Math.round(y.age) % 5 === 0) s += tx(x + bw / 2, H - 6, `${Math.round(y.age)}세`, { a: 'middle', x: 1 }); });
      const l = n.yrs[k - 1], lx = W - R + 10;
      if (l.pen > mx * 0.05) s += tx(lx, Y(l.pen / 2) + 5, '연금', { c: C.t2, k: 'b' });
      if (l.gap > mx * 0.05) s += tx(lx, Y(l.pen + l.own + l.gap / 2) + 5, '모자란 돈', { c: C.bad, k: 'b' }); else if (l.own > mx * 0.05) s += tx(lx, Y(l.pen + l.own / 2) + 5, '모은 돈', { c: C.me, k: 'b' });
      const f = n.yrs.findIndex((y) => y.own > 1 && y.pen > 1); if (f >= 0 && l.gap > mx * 0.05 && L + f * w + 60 < W - R) s += tx(Math.max(L + f * w + 2, n.k0 && !n.noPen ? L + 168 : 0), Y(n.yrs[f].pen + n.yrs[f].own) - 10, '모은 돈', { c: C.me, k: 'b' });
      if (n.k0 && !n.noPen) s += tx(L + 2, Y(E) - 10, '모은 돈으로만 사는 때', { c: C.alt, k: 'b' });
      return s;
    }, '한 달 생활비를 어디서 쓰나');
    return;
  }
  const one = bad.slice(1, 4), w = one.reduce((a, x) => ((x.age ?? 999) < (a.age ?? 999) ? x : a)), eq = one.filter((x) => (x.age ?? 999) === (w.age ?? 999)).length > 1;
  head('나쁜 일이 오면 몇 살까지 가나', w.age == null ? '어느 하나만 와서는 바닥나지 않아요.' : eq ? '셋 가운데 유난히 큰 것은 없어요.' : `셋 가운데 ‘${esc(w.name)}’${/(%|기)$/.test(w.name) ? '가' : '이'} 돈을 가장 빨리 줄여요.`);
  un.innerHTML = '<p class="note">37%는 2008년 한 해에 S&P 500이 빠진 폭이고, 폭락은 모은 돈 전부에 넣어 계산했어요. 쉬는 해에는 모으지 못하고 생활비를 꺼내 써요. 여기 결과는 앞의 확률과 다른 계산이에요.</p>';
  svgIn(box, (W, H) => {
    const L = nr ? 0 : 236, R = nr ? 84 : 112, T = 34, a0 = p.retireAge, lo = Math.min(a0, ...bad.map((x) => x.age ?? a0)), X = (a) => L + ((W - L - R) * (a - lo)) / (end - lo || 1), h = (H - T - 4) / bad.length; let s = '';
    for (let a = Math.ceil(lo); a <= end; a++) if (a === Math.ceil(lo) || a === end || a % 10 === 0) s += `<path d="M${X(a)} ${T - 8}V${H}" stroke="${C.line}"/>` + tx(X(a), T - 16, `${a}세`, { a: nr && a === Math.ceil(lo) ? 'start' : 'middle', x: 1 });
    bad.forEach((x, i) => { const y = T + i * h, bh = nr ? h * 0.36 : h * 0.46, by = nr ? y + h * 0.48 : y + h * 0.27, X1 = Math.max(X(lo) + 3, X(x.age ?? end)); s += tx(0, nr ? y + h * 0.34 : by + bh / 2 + 5, x.name, { c: C.t1, k: i % 4 ? 'halo' : 'b halo' }) + `<rect x="${L}" y="${by}" width="${X(end) - L}" height="${bh}" fill="${C.s2}"/><rect x="${L}" y="${by}" width="${X1 - L}" height="${bh}" fill="${i ? C.altf : C.me}"/>` + tx(W - R + 10, by + bh / 2 + 5, x.age == null ? '끝까지' : ageKo(x.age), { c: x.age == null ? C.good : C.t1, k: 'b' }); });
    return s;
  }, '나쁜 일이 오면 몇 살까지 가나');
}
