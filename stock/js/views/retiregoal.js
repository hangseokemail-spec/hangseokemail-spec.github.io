// 노후 설계 새 화면 — 목표 탭(?only=retire#goal): 얼마를 언제까지, 매달 얼마씩. 저장 모양(ss.goal)과 계산은 goalcalc.js 그대로.
import { $, $$, el, store, toast } from '../ui/dom.js';
import { esc } from '../ui/format.js';
import { soft, verText, plot, svgIn, tx, drawer, sliders, C, wonF as won, keep, isNarrow } from '../ui/lab.js';
import { fv as fvOf, goalInputs, goalSummary, solve, toToday } from '../core/goalcalc.js';
import { loadGoal, renderGoalCards } from './goalcards.js';

const Q = [['monthly', '매달 얼마씩 모아야 하나'], ['years', '이대로면 언제 되나'], ['initial', '지금 얼마가 있으면 되나'], ['rate', '한 해 몇 %로 불려야 하나']];
const LV = [
  { k: 't', name: '모으고 싶은 돈', lo: 5e7, hi: 1.5e9, step: 1e7, fmt: (v) => won(v) },
  { k: 'y', name: '모으는 기간', lo: 1, hi: 30, step: 1, fmt: (v) => dur(v * 12) },
  { k: 'm', name: '매달 모으기', lo: 0, hi: 5e6, step: 1e4, fmt: (v) => won(v) },
  { k: 'r', name: '한 해 수익률', lo: 0, hi: 15, step: 0.1, fmt: (v) => `${(+v).toFixed(1)}%` },
];
function dur(m) { m = Math.round(m); return [m >= 12 ? `${Math.floor(m / 12)}년` : '', m % 12 ? `${m % 12}개월` : ''].filter(Boolean).join(' ') || '0개월'; }
let root, q = 'monthly', mode = 'line', G = null, B = null, N = null, ui, dGoal, host, cmps = [], shownAt = 0;

export function initRetireGoal(view) {
  root = view;
  view.innerHTML = `<div class="nx">
    <section class="cond"><p id="rgCond"></p><div class="bt"><button class="nxb" type="button" id="rgNext">노후 탭에서 이어 가기</button><button class="nxb main" type="button" id="rgEdit">목표 고치기</button></div></section>
    <section class="say" aria-live="polite"><h1 id="rgH" data-textfit="off"></h1><p id="rgP"></p></section>
    <nav class="qs" aria-label="물음">${Q.map(([k, t]) => `<button class="q" type="button" data-q="${k}" aria-pressed="${k === q}"><span>${t}</span><strong></strong><small></small></button>`).join('')}</nav>
    <section class="body"><div class="stage"><div class="sh" id="rgSh"></div><div class="chart" id="rgChart"></div><div class="under" id="rgUnder"${soft()}></div></div>
      <aside class="slide"><h2>눈금을 움직여 보세요</h2><div class="sl" id="rgSl"></div><div class="act"><button class="nxb" type="button" id="rgUndo">원래대로</button><button class="nxb main" type="button" id="rgSave">이 목표 저장하기</button></div></aside></section>
    <footer class="foot"${soft()}><span>세금은 빠져 있어요. 매달 넣는 돈은 그달 끝에 넣는다고 봤어요.</span><span>계획을 돕는 계산이에요. 수익을 약속하지 않아요.${verText()}</span></footer>
  </div>`;
  host = el('<div class="rgin"></div>');
  dGoal = drawer(view, { id: 'dwGoal', title: '목표 고치기', body: host, onOpen: cards });
  host.before(el('<p class="dn">고치면 바로 목표가 바뀌고, 로그인한 계정에 저장돼요.</p>'));
  host.after(el('<div class="dwf"><button class="nxb main" type="button" id="rgView">이 목표로 보기</button></div>'));
  $('#rgView', view).onclick = () => dGoal.close();
  $('#rgEdit', view).onclick = () => dGoal.open();
  $('#rgNext', view).onclick = () => { if (changed() && !save(true)) return; sessionStorage.setItem('ss.useGoal', '1'); location.hash = '#plan'; };
  ui = sliders($('#rgSl', view), LV, { input: (k, v) => { N = { ...N, [k]: v }; paint(); } });
  $('#rgUndo', view).onclick = () => { N = { ...B }; paint(); };
  $('#rgSave', view).onclick = () => save();
  $$('.q', view).forEach((b) => { b.onclick = () => { q = b.dataset.q; mode = 'line'; $$('.q', view).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); paint(); if (isNarrow()) $('.body', view).scrollIntoView({ block: 'start', behavior: 'smooth' }); }; });
  load();
  window.addEventListener('tabshown', (e) => { if (e.detail === 'goal' && root.isConnected) { if ((store('ss.goal')?.at || 0) > shownAt) load(); else paint(); } });
  window.addEventListener('goal:reload', () => { if (root.isConnected) load(); });
}
/** 저장된 목표 → 눈금 값. 저장된 답이 있으면 답까지 채운 값으로 */
function load() {
  G = loadGoal(); shownAt = Date.now();
  const s = goalSummary(G), g = goalInputs(G).inp;
  B = { t: Math.round(s?.target ?? g.target), y: (s?.months ?? g.months) / 12 || 20, m: s?.monthly ?? g.monthlyAmt, r: s?.ratePct ?? g.rate * 100, i: s?.initial ?? g.initial, inf: +G.inflation || 0 };
  N = { ...B }; paint();
}
function cards() {
  G = loadGoal();
  renderGoalCards(host, G, { toast, save: () => { G.at = Date.now(); store('ss.goal', G); load(); }, toFinder() {}, fromAssets() {}, onSolved: (info) => { cmps = info.compares || []; paint(); } });
  $('#gcAssets', host)?.remove();
}
const changed = () => LV.some((d) => Math.abs(N[d.k] - B[d.k]) > 1e-6);
function save(quiet) {
  const months = Math.round(N.y * 12), s = solve(q, { target: N.t, initial: N.i, monthlyAmt: N.m, rate: N.r / 100, months, refMonths: months });
  if (s.end == null) { toast('이 조건으로는 목표에 닿지 않아서 저장하지 않았어요. 눈금을 바꾸거나 다른 물음을 골라 주세요.'); return false; }
  const before = structuredClone(G), g = structuredClone(G), infl = N.inf / 100;
  if (Math.abs(N.t - B.t) > 0.5 || Math.abs(N.y - B.y) > 1e-6 || g.calc.link !== 'scale') g.scale = { ...g.scale, then: N.t, years: N.y, last: 'then', today: Math.round(toToday(N.t, N.y, infl)) };
  g.calc = { ...g.calc, ask: q, link: 'scale', initial: Math.round(N.i), monthly: Math.round(N.m), rate: +(+N.r).toFixed(1), years: N.y };
  g.at = Date.now(); store('ss.goal', g); load();
  if (!quiet) toast({ monthly: `목표를 저장했어요. 매달 ${won(B.m)}씩 모으는 목표예요.`, years: `목표를 저장했어요. ${dur(B.y * 12)} 뒤에 닿는 목표예요.`, initial: `목표를 저장했어요. 지금 ${won(B.i)}으로 시작하는 목표예요.`, rate: `목표를 저장했어요. 한 해 ${(+B.r).toFixed(1)}%로 불리는 목표예요.` }[q], { label: '되돌리기', fn: () => { store('ss.goal', { ...before, at: Date.now() }); load(); } });
  return true;
}

// ------------------------------------------------------------------ 답
const fut = (g, n = Math.round(g.y * 12)) => fvOf(g.i, g.m, g.r / 100, n);
function paint() {
  if (!root || !N || !root.offsetParent) return;
  const n = Math.round(N.y * 12), inp = { target: N.t, initial: N.i, monthlyAmt: N.m, rate: N.r / 100, months: n }, S = Object.fromEntries(Q.map(([k]) => [k, solve(k, inp)]));
  const end = fut(N), d = end - N.t, near = Math.abs(d) < Math.max(1e4, N.t * 0.01), ok = d >= 0 || near, Y = dur(n), T = won(N.t);
  const mo = S.years.ans.months, m = S.monthly.shown, i0 = S.initial.shown, r = S.rate.ans.status === 'zero' ? 0 : S.rate.shown;
  const lk = (t) => `<button class="lk" type="button" data-go>${esc(t)}</button>`;
  $('#rgCond', root).innerHTML = `지금 ${lk(won(N.i))}으로 시작해 매달 ${lk(won(N.m))}씩, 한 해 ${lk(`${(+N.r).toFixed(1)}%`)}로 불려 ${lk(Y)} 뒤 ${lk(T)}을 만들려고 해요`;
  $$('[data-go]', root).forEach((b) => { b.onclick = () => dGoal.open(); });
  const vs = (a, b, u) => (Math.abs(a - b) < 1e4 ? ['mid', '지금과 같아요'] : a > b ? ['bad', `지금보다 ${won(a - b)} ${u}`] : ['good', `지금보다 ${won(b - a)} 적어도 돼요`]);
  const A = {
    monthly: m == null ? ['어려워요', ['bad', '매달 넣는 돈만으로는']] : [m ? won(m) : '안 넣어도 돼요', vs(m, N.m, '더')],
    years: mo == null ? ['100년 넘게', ['bad', '이대로는 어려워요']] : [mo ? `${dur(mo)} 뒤` : '지금 바로', mo > n ? ['bad', `정한 때보다 ${dur(mo - n)} 늦어요`] : mo < n ? ['good', `정한 때보다 ${dur(n - mo)} 빨라요`] : ['mid', '정한 때와 같아요']],
    initial: i0 == null ? ['어려워요', ['bad', '시작하는 돈만으로는']] : [i0 ? won(i0) : '없어도 돼요', vs(i0, N.i, '더')],
    rate: r == null ? ['어려워요', ['bad', '수익률만으로는']] : [`${(r * 100).toFixed(1)}%`, Math.abs(r * 100 - N.r) < 0.05 ? ['mid', '지금과 같아요'] : r * 100 > N.r ? ['bad', `지금보다 ${(r * 100 - N.r).toFixed(1)}%p 높아요`] : ['good', `지금보다 ${(N.r - r * 100).toFixed(1)}%p 낮아도 돼요`]],
  };
  $$('.q', root).forEach((x) => { const [v, [t, s]] = A[x.dataset.q]; $('strong', x).textContent = v; const z = $('small', x); z.textContent = s; z.className = t; });
  $('#rgH', root).textContent = keep(mode === 'bal' ? (ok ? `${Y} 뒤 ${T}을 모을 수 있어요` : `${Y} 뒤 ${T}에는 ${won(-d)} 모자라요`) : {
    monthly: m == null ? '매달 넣는 돈만으로는 어려운 목표예요' : m ? `매달 ${won(m)}이면 목표를 채워요` : '더 넣지 않아도 목표를 채워요',
    years: mo == null ? '이대로는 100년 안에 닿지 않아요' : mo ? `이대로면 ${dur(mo)} 뒤에 목표를 채워요` : '이미 목표만큼 모았어요',
    initial: i0 == null ? '시작하는 돈만으로는 어려운 목표예요' : i0 ? `지금 ${won(i0)}이 있으면 목표를 채워요` : '지금 가진 돈이 없어도 목표를 채워요',
    rate: r == null ? '수익률만으로는 어려운 목표예요' : r > 0 ? `한 해 ${(r * 100).toFixed(1)}%로 불리면 목표를 채워요` : '불리지 않아도 목표를 채워요',
  }[q]);
  $('#rgP', root).innerHTML = `지금대로면 ${Y} 뒤 ${won(end)}이 모여 ${near ? '목표와 거의 같아요' : ok ? `<span class="good">${won(d)} 남아요</span>` : `<span class="bad">${won(-d)} 모자라요</span>`}. 물가가 한 해 ${N.inf}%씩 오르면 그때 ${T}은 지금 돈 ${won(toToday(N.t, N.y, N.inf / 100))}어치예요.`;
  ui.set(N, B); const c = changed(); $('#rgUndo', root).disabled = $('#rgSave', root).disabled = !c;
  // 그림
  const cs = cmps.slice(0, 3), alt = { monthly: { ...N, m: m ?? N.m }, years: { ...N, y: mo == null ? N.y : Math.max(1, mo) / 12 }, initial: { ...N, i: i0 ?? N.i }, rate: { ...N, r: (r ?? N.r / 100) * 100 } }[q];
  const t1 = { monthly: '매달 모으는 돈만 바꿔 목표에 닿게 하면 주황 선이에요.', years: '지금 속도 그대로 목표에 닿는 때까지 이어 그렸어요.', initial: '시작하는 돈만 바꿔 목표에 닿게 하면 주황 선이에요.', rate: '수익률만 바꿔 목표에 닿게 하면 주황 선이에요. 수익률은 마음대로 정할 수 없다는 점을 잊지 마세요.' }[q];
  $('#rgSh', root).innerHTML = `<p class="lead"><span class="nm">${mode === 'bal' ? '목표와 모이는 돈의 무게' : '돈이 모이는 모습'}</span>${mode === 'bal' ? (ok ? '모이는 돈이 목표만큼 무거워요. 이대로면 닿아요.' : '목표가 더 무거워요. 눈금을 움직여 저울을 맞춰 보세요.') : near && q !== 'years' ? '지금 조건이 목표에 딱 맞아요. 눈금을 움직이면 얼마나 달라지는지 보여요.' : t1}</p><div class="seg" role="group" aria-label="그림 고르기">${[['line', '그래프'], ['bal', '저울']].map(([k, x]) => `<button type="button" data-v="${k}" aria-pressed="${k === mode}">${x}</button>`).join('')}</div>`;
  $$('[data-v]', $('#rgSh', root)).forEach((b) => { b.onclick = () => { mode = b.dataset.v; paint(); }; });
  const put = N.i + N.m * n;
  $('#rgUnder', root).innerHTML = `<p class="note">모이는 돈 가운데 직접 넣은 돈은 ${won(put)}, ${end >= put ? '불어난' : '줄어든'} 돈은 ${won(Math.abs(end - put))}이에요. 저장하면 노후 탭에서 목표 값을 따라가는 칸도 함께 바뀌어요.</p>`;
  const box = $('#rgChart', root);
  if (mode === 'bal') { svgIn(box, (W, H) => balance(W, H, end, ok), '목표와 모이는 돈의 저울'); return; }
  const yr = Math.min(40, Math.max(N.y, q === 'years' ? alt.y : 0, ...cs.map((x) => x.full.months / 12))), seq = (g, e = g.y) => Array.from({ length: 61 }, (_, k) => [(e * k) / 60, fvOf(g.i, g.m, g.r / 100, (e * 12 * k) / 60)]);
  const step = yr > 20 ? 10 : yr > 8 ? 5 : yr > 4 ? 2 : 1, xt = []; for (let y = 0; y <= yr; y += step) xt.push([y, y ? `${y}년 뒤` : '지금']);
  const ser = [];
  if (!near || q === 'years') ser.push({ d: seq(alt, Math.min(40, alt.y)), c: C.alt, w: 3, name: q === 'years' ? '목표에 닿는 때' : '바꾸면', val: q === 'years' ? (mo == null || mo > 480 ? '40년 넘게' : `${dur(mo)} 뒤`) : T });
  ser.push({ d: seq(N), c: C.me, w: 3, name: '지금대로', val: won(end), area: 0.1 });
  cs.forEach((x, k) => ser.push({ d: seq({ i: x.full.initial, m: x.full.monthlyAmt, r: x.full.rate * 100, y: x.full.months / 12 }), c: ['#1b7a8c', '#8a5800', '#960e59'][k], w: 2, dash: '7 5', name: x.label, val: `${dur(x.full.months)} 뒤` }));
  plot(box, { series: ser, x0: 0, x1: yr, y0: 0, y1: Math.max(N.t, end, ...ser.map((s) => s.d[60][1])) * 1.1, yf: (v) => (v ? won(v).replace(/원$/, '') : '0'), xt, right: isNarrow() ? 100 : 146, label: '돈이 모이는 모습', hx: Array.from({ length: Math.floor(yr) + 1 }, (_, i) => i),
    extra: (X, Yy, g) => `<path d="M${g.L} ${Yy(N.t)}H${g.W - g.R}" stroke="${C.t1}" stroke-dasharray="5 5"/>${tx(g.L + 8, Yy(N.t) - 9, `목표 ${T}`, { c: C.t1, k: 'b halo' })}`,
    tip: (x) => `${x ? `${x}년 뒤` : '지금'}<br>지금대로 ${won(fut(N, x * 12))}${q !== 'years' && !near ? `<br>바꾸면 ${won(fut(alt, x * 12))}` : ''}<br>넣은 돈 ${won(N.i + N.m * x * 12)}` });
}
function balance(W, H, end, ok) {
  const cx = W / 2, cy = H * 0.2, ar = Math.min(250, W * 0.29), a = (Math.max(-14, Math.min(14, ((end - N.t) / (N.t || 1)) * 40)) * Math.PI) / 180, lx = cx - ar * Math.cos(a), ly = cy - ar * Math.sin(a), rx = cx + ar * Math.cos(a), ry = cy + ar * Math.sin(a), mx = Math.max(end, N.t, 1), pw = Math.min(100, W * 0.2);
  const pan = (x, y, v, c, t) => { const s = Math.sqrt(Math.max(0, v) / mx) * Math.min(150, H * 0.34, W * 0.3), b = y + H * 0.42; return `<path d="M${x} ${y}L${x - pw * 0.86} ${b}M${x} ${y}L${x + pw * 0.86} ${b}" stroke="${C.t3}" stroke-width="1.5"/><rect x="${x - s / 2}" y="${b - s * 0.8}" width="${s}" height="${s * 0.8}" fill="${c}"/><path d="M${x - pw} ${b}H${x + pw}" stroke="${C.t1}" stroke-width="5"/>${tx(x, b + 26, t, { a: 'middle', c: C.t1, k: 'b' })}${tx(x, b + 47, won(v), { a: 'middle', c: C.t2 })}`; };
  return `<path d="M${cx} ${cy}V${H - 8}M${cx - 70} ${H - 8}H${cx + 70}" stroke="${C.t2}" stroke-width="6"/><path d="M${lx} ${ly}L${rx} ${ry}" stroke="${C.t1}" stroke-width="7"/><circle cx="${cx}" cy="${cy}" r="9" fill="${C.t1}"/>${pan(lx, ly, N.t, C.mkt, '목표')}${pan(rx, ry, end, ok ? C.good : C.altf, '모이는 돈')}`;
}
