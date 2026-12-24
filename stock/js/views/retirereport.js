// 노후 설계 새 화면 — 리포트 탭(?only=retire#report): 적어 둔 돈이 계획보다 앞섰는지. 기록은 계획 안(actuals)에 그대로 저장한다.
import { $, $$, store, toast } from '../ui/dom.js';
import { esc, fmtPct, dirClass, arrow } from '../ui/format.js';
import { soft, verText, plot, svgIn, clearChart, tx, spread, drawer, C, wonF as won, keep, isNarrow } from '../ui/lab.js';
import { reportData, actualPoints, updateActivePlan } from './plan.js';
import { aiInto } from './report.js';
import { flowsOf, run, ageOf } from './retirecalc.js';

const Q = [['track', '계획대로 가고 있나'], ['year', '올해 얼마나 늘었나'], ['go', '이대로면 몇 살까지'], ['rec', '다음에 적을 날']];
let root, q = 'track', dRec, dAi, D = null;

export function initRetireReport(view) {
  root = view;
  view.innerHTML = `<div class="nx">
    <section class="cond"><p id="rrCond"></p><div class="bt"><button class="nxb" type="button" id="rrAi">Claude 요약</button><button class="nxb main" type="button" id="rrAdd">이번 달 적기</button></div></section>
    <section class="say" aria-live="polite"><h1 id="rrH" data-textfit="off"></h1><p id="rrP"></p></section>
    <nav class="qs" aria-label="물음">${Q.map(([k, t]) => `<button class="q" type="button" data-q="${k}" aria-pressed="${k === q}"><span>${t}</span><strong></strong><small></small></button>`).join('')}</nav>
    <section class="body"><div class="stage"><div class="sh" id="rrSh"></div><div class="chart" id="rrChart"></div><div class="under" id="rrUnder"${soft()}></div></div>
      <aside><h2>적어 둔 기록</h2><div class="rows" id="rrRows"></div><div class="act one"><button class="nxb" type="button" id="rrAll">기록 모두 보기</button></div></aside></section>
    <footer class="foot"${soft()}><span>기록은 로그인한 계정에 저장돼 다른 기기에서도 보여요.</span><span>계획을 돕는 계산이에요. 수익을 약속하지 않아요.${verText()}</span></footer>
  </div>`;
  dRec = drawer(view, { id: 'dwRec', title: '이번 달 모은 돈' });
  dAi = drawer(view, { id: 'dwAi', title: 'Claude 요약' });
  $('#rrAdd', view).onclick = () => rec(); $('#rrAll', view).onclick = () => rec();
  $('#rrAi', view).onclick = ai;
  $$('.q', view).forEach((b) => { b.onclick = () => { const k = b.dataset.q; if (k === 'go') { location.hash = '#plan'; return; } if (k === 'rec') { rec(); return; } q = k; paint(); if (isNarrow()) $('.body', view).scrollIntoView({ block: 'start', behavior: 'smooth' }); }; });
  load();
  window.addEventListener('tabshown', (e) => { if (e.detail === 'report' && root.isConnected) load(); });
}
const isoD = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
const mdKo = (s, y) => { const [a, b, c] = s.split('-').map(Number); return `${y ? `${a}년 ` : ''}${b}월 ${c}일`; };
const ageKo = (a) => { const m = Math.round(a * 12); return `${Math.floor(m / 12)}세${m % 12 ? ` ${m % 12}개월` : ''}`; };

function load() {
  let rd = null; try { rd = reportData(); } catch (e) { console.error(e); }
  D = rd && { rd, p: rd.plan, path: rd.res.lp.path, pts: actualPoints(rd.plan) };
  if (D) { const at = (m) => D.path[Math.max(0, Math.min(D.path.length - 1, Math.round(m)))]; D.at = at; D.last = D.pts[D.pts.length - 1]; D.y = yearOf(); }
  paint();
}
/** 올해 늘어난 돈: 지난해 마지막 기록(없으면 올해 첫 기록)부터 */
function yearOf() {
  const Y = String(new Date().getFullYear()), a = D.pts, i = a.findIndex((x) => x.date.slice(0, 4) === Y);
  if (i < 0) return null;
  const s = Math.max(0, i - 1), r = a.slice(s); if (r.length < 2) return null;
  const mons = Math.max(1, Math.round(r[r.length - 1].m - r[0].m)), put = mons * (+D.p.monthly || 0);
  return { rows: r, inc: r[r.length - 1].v - r[0].v, put, mons, steps: r.slice(1).map((x, k) => ({ date: x.date, d: x.v - r[k].v })) };
}
function nextDay() {
  const n = new Date(), ym = isoD(n).slice(0, 7), done = D?.pts.some((x) => x.date.slice(0, 7) === ym), t = new Date(n.getFullYear(), n.getMonth() + (done ? 2 : 1), 0);
  return [`${t.getMonth() + 1}월 ${t.getDate()}일`, done ? '이번 달은 적었어요' : '이번 달은 아직이에요'];
}
function paint() {
  const set = (k, v, t, s, c = '') => { const b = $(`.q[data-q="${k}"]`, root); $('strong', b).textContent = v; $('strong', b).className = c; const m = $('small', b); m.textContent = s; m.className = t; };
  $$('.q', root).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.q === q)));
  const box = $('#rrChart', root), sh = $('#rrSh', root), un = $('#rrUnder', root), H = $('#rrH', root), T = $('#rrP', root);
  $('#rrCond', root).innerHTML = '한 달에 한 번 <b>모은 돈</b>만 적으면, 계획보다 앞섰는지 바로 알려 드려요';
  const [nd, ns] = nextDay(); set('rec', nd, '', ns);
  if (!D) {
    H.textContent = '먼저 노후 계획을 세워 주세요'; T.textContent = '계획이 있어야 적어 둔 돈과 비교할 수 있어요.';
    ['track', 'year', 'go'].forEach((k) => set(k, '–', '', '계획이 필요해요')); sh.innerHTML = un.innerHTML = $('#rrRows', root).innerHTML = '';
    clearChart(box, '<a class="nxb main as" href="#plan">노후 계획 세우기</a>', 'none'); return;
  }
  const { p, pts, last, at, rd } = D, lp = rd.res.lp;
  if (last) {
    const pl = at(last.m), d = last.v - pl, near = Math.abs(d) < pl * 0.005;
    // 이대로면: 지금 모은 돈에서 다시 시작
    const F = flowsOf(p), go = ageOf(p, run(F, { from: Math.min(Math.round(last.m), F.Mr + F.net.length - 1), start: last.v }));
    set('track', near ? '계획과 같아요' : d > 0 ? '앞섰어요' : '뒤처졌어요', near ? 'mid' : d > 0 ? 'good' : 'bad', `${won(Math.abs(d))} 차이`);
    set('go', go == null ? `${p.endAge}세까지` : ageKo(go), go == null ? 'good' : 'bad', '노후 탭에서 자세히');
    if (q === 'track') { H.innerHTML = keep(near ? '계획과 거의 똑같이 가고 있어요' : `계획보다 <span class="${d > 0 ? 'good' : 'bad'}">${won(Math.abs(d))}</span> ${d > 0 ? '앞서 있어요' : '뒤처져 있어요'}`); T.textContent = `지금 모은 돈은 ${won(last.v)}이고, 계획한 ${won(pl)}의 ${((last.v / pl) * 100).toFixed(1)}%예요.${!near && d < 0 && /매달 .+씩/.test(rd.verdict.cap) ? ` ${rd.verdict.cap.split('. ').pop()}` : ''}`; }
  } else {
    set('track', '아직 기록이 없어요', '', '한 번만 적어도 보여요'); set('go', lp.depletionAge == null ? `${p.endAge}세까지` : ageKo(lp.depletionAge), lp.depletionAge == null ? 'good' : 'bad', '지금 계획으로 본 값');
    if (q === 'track') { H.textContent = '이번 달부터 적어 보세요'; T.textContent = `계획대로라면 지금 ${won(at(monthsNow()))}이 있어야 해요. 모은 돈을 적으면 앞섰는지 뒤처졌는지 알려 드려요.`; }
  }
  const y = D.y;
  if (y) set('year', `${arrow(y.inc)}${won(Math.abs(y.inc))}`, '', '달마다 늘고 준 돈 보기', dirClass(y.inc)); else set('year', '아직 몰라요', '', '올해 두 번 적으면 보여요');
  if (q === 'year') {
    H.innerHTML = y ? `올해 ${won(Math.abs(y.inc))} ${y.inc >= 0 ? '늘었어요' : '줄었어요'}` : '올해 얼마나 늘었는지는 아직 몰라요';
    T.textContent = y ? `계획대로 ${y.mons}달 동안 ${won(p.monthly)}씩 넣었다면 넣은 돈이 ${won(y.put)}, ${y.inc - y.put >= 0 ? '불어난' : '줄어든'} 돈이 ${won(Math.abs(y.inc - y.put))}이에요.` : '올해 기록이 두 번 쌓이면 늘어난 돈을 넣은 돈과 불어난 돈으로 나눠 보여 드려요.';
  }
  rows(); draw(box, sh, un);
}
const monthsNow = () => { const a = new Date(D.p.startedAt), n = new Date(); return Math.max(0, (n.getFullYear() - a.getFullYear()) * 12 + n.getMonth() - a.getMonth()); };
function rows() {
  const { pts, at } = D, l = pts.slice(-6).reverse();
  $('#rrRows', root).classList.toggle('few', l.length > 0 && l.length < 6);
  $('#rrRows', root).innerHTML = l.length ? l.map((x) => { const e = x.v - at(x.m); return `<div class="r st"><b>${esc(mdKo(x.date, x.date.slice(0, 4) !== String(new Date().getFullYear())))}</b><span class="v">${won(x.v)}</span><small>계획 ${won(at(x.m))}</small><span class="j ${e >= 0 ? 'good' : 'bad'}">${won(Math.abs(e))} ${e >= 0 ? '앞섬' : '뒤처짐'}</span></div>`; }).join('') : '';
  const h = $('aside h2', root); h.textContent = l.length ? '적어 둔 기록' : '계획대로라면 있어야 할 돈';
  if (!l.length) { const m0 = monthsNow(), a0 = new Date(D.p.startedAt); $('#rrRows', root).innerHTML = [0, 1, 2, 3, 6, 12].filter((k) => m0 + k < D.path.length).map((k) => { const d = new Date(a0.getFullYear(), a0.getMonth() + m0 + k, 1); return `<div class="r st"><b>${k ? `${d.getFullYear()}년 ${d.getMonth() + 1}월` : '지금'}</b><span class="v">${won(at(m0 + k))}</span></div>`; }).join(''); }
  $('#rrAll', root).textContent = pts.length ? '기록 모두 보기' : '이번 달 적기';
}
const mt = (v) => (v ? won(v).replace(/원$/, '') : '0');
function draw(box, sh, un) {
  const { p, pts, last, at, path } = D, head = (nm, t) => { sh.innerHTML = `<p class="lead"><span class="nm">${nm}</span>${t}</p>`; }, y = D.y;
  if (q === 'year') {
    head('적을 때마다 늘고 준 돈', y ? (() => { const dn = y.steps.filter((x) => x.d < 0).length; return `${y.steps.length}번 가운데 ${dn ? `${dn}번은 줄었어요. 넣은 돈보다 투자한 돈이 더 많이 줄어든 때예요.` : '줄어든 적이 없어요.'}`; })() : '기록이 두 번 쌓이면 그려요.');
    un.innerHTML = '<p class="note">넣은 돈과 주가가 오르내린 몫을 더한 값이에요.</p>';
    if (!y) { clearChart(box, '<button class="nxb main" type="button">이번 달 적기</button>', 'none'); $('button', box).onclick = () => rec(); return; }
    svgIn(box, (W, Hh) => {
      const a = y.steps.slice(-12), T = 28, Bm = 30, L = 84, R = 10, hi = Math.max(0, ...a.map((x) => x.d)) * 1.15 || 1, lo = Math.min(0, ...a.map((x) => x.d)) * 1.25, Yy = (v) => T + (Hh - T - Bm) * (1 - (v - lo) / (hi - lo)), w = (W - L - R) / a.length, st = [1e5, 5e5, 1e6, 2e6, 5e6, 1e7, 5e7, 1e8].find((x) => (hi - lo) / x <= 5) || 5e8; let s = '';
      for (let v = Math.ceil(lo / st) * st; v <= hi; v += st) s += `<path d="M${L} ${Yy(v)}H${W - R}" stroke="${v ? C.line : C.t3}"/>` + tx(L - 8, Yy(v) + 5, mt(v), { a: 'end' });
      a.forEach((x, i) => { const bw = Math.min(56, w * 0.6), cx = L + i * w + w / 2; s += `<rect x="${cx - bw / 2}" y="${Math.min(Yy(0), Yy(x.d))}" width="${bw}" height="${Math.max(2, Math.abs(Yy(0) - Yy(x.d)))}" fill="${x.d < 0 ? '#1b62d1' : '#d0021b'}"/>`; if (w > 62) s += tx(cx, x.d < 0 ? Yy(x.d) + 19 : Yy(x.d) - 8, `${x.d < 0 ? '▼' : '▲'}${mt(Math.abs(x.d))}`, { a: 'middle', c: C.t1 }); s += tx(cx, Hh - 6, `${+x.date.slice(5, 7)}월`, { a: 'middle', x: 1 }); });
      return s;
    }, '적을 때마다 늘고 준 돈');
    return;
  }
  const m1 = Math.max(12, Math.ceil((last?.m ?? monthsNow()) + 1)), m0 = last ? Math.max(0, Math.min(pts[0].m, m1 - 12)) : 0, k0 = Math.floor(m0), k1 = Math.min(path.length - 1, m1), pl = []; for (let m = k0; m <= k1; m++) pl.push([m, path[m]]);
  head('적어 둔 돈과 계획', last ? '점선이 계획, 보라 선이 적어 둔 돈이에요. 점선 위에 있으면 계획보다 앞선 거예요.' : '점선이 계획이에요. 모은 돈을 적으면 그 위에 보라 선이 그려져요.');
  un.innerHTML = `<p class="note">계획은 ${mdKo(p.startedAt, 1)}에 ${won(path[0])}으로 시작했어요. 계획을 바꾸면 점선도 함께 바뀌어요.</p>`;
  const a0 = new Date(p.startedAt), lab = (m) => { const d = new Date(a0.getFullYear(), a0.getMonth() + m, 1); return d.getMonth() === 0 || m === k0 ? `${d.getFullYear()}년 ${d.getMonth() + 1}월` : `${d.getMonth() + 1}월`; }, st = Math.max(1, Math.ceil((k1 - k0) / 6)), xt = []; for (let m = k0; m <= k1; m += st) xt.push([m, lab(m)]);
  const act = pts.map((x) => [x.m, x.v]), vals = [...pl.map((x) => x[1]), ...act.map((x) => x[1])], lo = Math.min(...vals), hi = Math.max(...vals), pad = (hi - lo || hi * 0.1 || 1) * 0.15;
  plot(box, { series: [{ d: pl, c: C.mkt, w: 2, dash: '6 5' }, ...(act.length > 1 ? [{ d: act, c: C.me, w: 3 }] : [])], x0: k0, x1: k1, y0: Math.max(0, lo - pad), y1: hi + pad, yf: mt, xt, right: isNarrow() ? 100 : 140, label: '적어 둔 돈과 계획',
    extra: (X, Y, g) => (act.length === 1 ? ((x, y) => { const lf = x > (g.W - g.R) * 0.62; return tx(x + (lf ? -12 : 12), y - 12, `모은 돈 ${won(act[0][1])}`, { a: lf ? 'end' : 'start', c: C.me, k: 'b halo' }); })(X(act[0][0]), Y(act[0][1])) : '') + act.map(([m, v]) => `<circle cx="${X(m)}" cy="${Y(v)}" r="5" fill="${C.me}"/>`).join('') + spread([{ y: Y(pl[pl.length - 1][1]), n: '계획', v: pl[pl.length - 1][1], c: C.mkt }, ...(last && act.length > 1 ? [{ y: Y(last.v), n: '모은 돈', v: last.v, c: C.me }] : [])], 44, g.T + 12, g.B - 22).map((a) => tx(g.W - g.R + 10, a.y + 2, a.n, { c: a.c, k: 'b' }) + tx(g.W - g.R + 10, a.y + 21, won(a.v), { c: C.t1 })).join(''),
    hx: act.length ? act.map((x) => x[0]) : pl.map((x) => x[0]), tip: (m, i) => (act.length ? `${mdKo(pts[i].date, 1)}<br>모은 돈 ${won(pts[i].v)}<br>계획 ${won(at(m))}` : `${lab(m)}<br>계획 ${won(at(m))}`) });
}

// ------------------------------------------------------------------ 서랍 둘
function rec() {
  if (!D) { location.hash = '#plan'; return; }
  const p = D.p, own = [...new Set((store('ss.holdings')?.accounts || []).map((a) => a.owner).filter(Boolean))], man = (p.actuals || []).map((a, i) => ({ ...a, i })).sort((a, b) => (a.date < b.date ? 1 : -1)), V = D.rd.verdict;
  dRec.body.innerHTML = `<p class="dn">예금과 투자 계좌를 더한 금액을 적어 주세요. 같은 날짜에 다시 적으면 고쳐져요.</p>
    <div class="fr"><label class="field">날짜<input class="input" type="date" id="rcD" value="${isoD(new Date())}"></label><label class="field">모은 돈<span class="input-unit"><input class="input num" id="rcV" inputmode="numeric" data-money="KRW" placeholder="0"><span>원</span></span></label></div>
    <button class="nxb main full" type="button" id="rcOk">적기</button>
    ${man.length ? `<h3>직접 적은 기록</h3>${man.map((a) => `<div class="hist"><div><b>${won(a.value)}</b><small>${mdKo(a.date, 1)}</small></div><div class="bb"><button class="nxb line" type="button" data-e="${a.i}">고치기</button><button class="nxb line" type="button" data-d="${a.i}">지우기</button></div></div>`).join('')}` : ''}
    <details class="nxd"${V.behind ? ' open' : ''}><summary>계획의 출발점 바꾸기</summary><label class="field">계획을 시작한 날<input class="input" type="date" id="rcS" value="${esc(p.startedAt)}"></label>
      ${own.length ? `<label class="field">누구 돈을 볼까요<select class="input" id="rcO"><option value="all">가족 전체</option>${own.map((o) => `<option ${p.track?.owner === o ? 'selected' : ''}>${esc(o)}</option>`).join('')}</select></label>` : ''}
      ${D.last ? `<p class="dn">지금 모은 돈에서 계획을 다시 시작하면, 점선이 오늘 금액부터 새로 그려져요.</p><button class="nxb full" type="button" id="rcR">지금 모은 ${won(D.last.v)}에서 다시 시작하기</button>` : ''}</details>`;
  const b = dRec.body, num = (v) => +String(v).replace(/[^\d]/g, ''), go = (fn, msg) => { const was = structuredClone(store('ss.plans')); updateActivePlan(fn); load(); toast(msg, { label: '되돌리기', fn: () => { store('ss.plans', was); updateActivePlan(() => {}); load(); } }); };
  $('#rcV', b).oninput = (e) => { const v = num(e.target.value); e.target.value = v ? v.toLocaleString('ko-KR') : ''; };
  $('#rcOk', b).onclick = () => {
    const v = num($('#rcV', b).value), d = $('#rcD', b).value;
    if (!v || !d) { toast('날짜와 금액을 모두 적어 주세요.'); return; }
    if (d < p.startedAt) { toast(`계획을 시작한 ${mdKo(p.startedAt, 1)}보다 앞선 날이에요. 아래에서 시작한 날을 먼저 바꿔 주세요.`); return; }
    go((x) => { x.actuals = [...(x.actuals || []).filter((a) => a.date !== d), { date: d, value: v }]; }, '적어 뒀어요.'); dRec.close();
  };
  $$('[data-e]', b).forEach((x) => { x.onclick = () => { const a = p.actuals[+x.dataset.e]; $('#rcD', b).value = a.date; $('#rcV', b).value = (+a.value).toLocaleString('ko-KR'); $('#rcV', b).focus(); }; });
  $$('[data-d]', b).forEach((x) => { x.onclick = () => { const i = +x.dataset.d; go((z) => { z.actuals.splice(i, 1); }, '기록을 지웠어요.'); rec(); }; });
  $('#rcS', b).onchange = (e) => { if (e.target.value) go((x) => { x.startedAt = e.target.value; }, '계획을 시작한 날을 바꿨어요.'); };
  if ($('#rcO', b)) $('#rcO', b).onchange = (e) => go((x) => { x.track = { owner: e.target.value }; }, '볼 사람을 바꿨어요.');
  if ($('#rcR', b)) $('#rcR', b).onclick = () => { const l = D.last; go((x) => { x.initial = Math.round(l.v); x.link = { ...x.link, initial: false }; x.startedAt = l.date; }, '지금 모은 돈에서 계획을 다시 시작했어요.'); dRec.close(); };
  if ($('#dwRec', root).hidden) dRec.open();
}
function ai() {
  const b = dAi.body; b.innerHTML = '<div id="rrAiBox"></div><div id="rrBt"></div>';
  if (!D) { b.innerHTML = '<p class="dn">노후 계획을 먼저 세우면 요약을 받을 수 있어요.</p>'; dAi.open(); return; }
  aiInto($('#rrAiBox', b), D.rd);
  const t = (store('ss.btHistory') || [])[0], need = D.rd.needRate;
  $('#rrBt', b).innerHTML = `<h3>시험해 본 투자 방법</h3>${t?.sum ? `<div class="hist"><div><b>${esc(t.short)}</b><small>과거 한 해 평균 ${fmtPct(t.sum.cagr)}, 월말 기준 가장 크게 빠진 폭 ${fmtPct(t.sum.mdd)}</small></div><b class="${t.sum.cagr >= need ? 'good' : 'mid'}">${t.sum.cagr >= need ? `필요한 ${fmtPct(need)}을 넘어요` : `필요한 ${fmtPct(need)}보다 낮아요`}</b></div>` : `<p class="dn">아직 없어요. 전략 실험실에서 시험하면 이 계획에 필요한 한 해 ${fmtPct(need)}와 비교해 드려요.</p>`}<a class="nxb line as" href="/stock/?only=lab#backtest">전략 실험실에서 시험하기</a>`;
  dAi.open();
}
