// 전략 실험실 전략 찾기 새 화면(?only=lab): S&P 500과 견준 물음 넷 → 점 지도·흐름 → 방식마다 하나씩
// 규칙을 만들고 시험하는 계산은 core/finder.js를 그대로 쓴다.
import { $, $$, el, store, toast } from '../ui/dom.js';
import { esc, fmtYmKo } from '../ui/format.js';
import { soft, verText, plot, svgIn, clearChart, tx, nice, drawer, C, P, isNarrow } from '../ui/lab.js';
import { findStrategies, candSentence, candToBacktest, josa } from '../core/finder.js';
import { loadUniverse, assetInfo } from '../core/data.js';
import { ruleBlock, turnHint } from './finder.js';

const DEF = { targetCagr: 10, maxMdd: 50, years: 15, market: 'US', allowLev: false, maxTurnover: 0, beat: true, mix: false };
const Q = ['beat', 'both', 'half', 'mix'];
/** 방식 이름을 처음 보는 사람도 알게 */
const WAY = { '팩터·복합': '여러 잣대를 섞기', '팩터·회계': '이익이 현금으로 들어온 회사', '팩터·투자': '몸집을 천천히 키운 회사', '팩터·수익성': '돈을 잘 버는 회사', '팩터·매출 가중': '매출만큼 담기', '팩터·가치': '저평가된 회사', '팩터·저베타': '시장보다 변동성이 작은 회사', '팩터·주주환원': '주주에게 많이 돌려준 회사', '대형주': '덩치가 큰 회사', '지수': '지수 하나만', '모멘텀': '많이 오른 회사', '저변동': '변동성이 작은 회사', '섹터 순환': '강한 업종 따라가기', '팩터·모멘텀': '오름세가 고른 회사', '자산배분': '나눠 담기', 'ETF 모멘텀': '많이 오른 ETF', '듀얼 모멘텀': '더 센 시장 따라가기' };
const REB = { M: '매달', Q: '석 달마다', S: '반년마다', A: '해마다' };
let root, opt, R = null, q = 'beat', view = 'map', pick = null, busy = false, S = null, dCond, dAll, dRule;

export function initLabFinder(v) {
  root = v;
  const saved = store('ss.finder') || {};
  opt = { ...DEF, ...saved };
  if (saved.beat == null) Object.assign(opt, { targetCagr: DEF.targetCagr, maxMdd: DEF.maxMdd, beat: true, mix: false }); // 옛 화면이 저장한 첫 값(연 10%, 낙폭 20%)은 잇지 않음
  const pre = sessionStorage.getItem('ss.finderPrefill');
  if (pre) { try { Object.assign(opt, JSON.parse(pre), { beat: false }); } catch { /* 무시 */ } sessionStorage.removeItem('ss.finderPrefill'); }
  v.innerHTML = `<div class="nx">
    <section class="cond"><p id="lfCond"></p><div class="bt"><button class="nxb" type="button" id="lfAll">모든 규칙 보기</button><button class="nxb main" type="button" id="lfEdit">조건 바꾸기</button></div></section>
    <section class="say" aria-live="polite"><h1 id="lfH" data-textfit="off"></h1><p id="lfP"></p></section>
    <nav class="qs" aria-label="물음">${Q.map((k) => `<button class="q" type="button" data-q="${k}" aria-pressed="${k === q}"><span></span><strong>…</strong><small>계산하는 중</small></button>`).join('')}</nav>
    <section class="body"><div class="stage"><div class="sh" id="lfSh" data-textfit="off"></div><div class="chart" id="lfChart"></div><div class="under" id="lfUnder"${soft()}></div></div>
      <aside><h2 id="lfAh"></h2><div class="rows" id="lfRows"></div></aside></section>
    <footer class="foot"${soft()}><span>지금 남아 있는 회사로만 시험해 실제보다 좋게 나올 수 있어요. 과거 성적이 앞으로의 수익을 보장하지 않아요.</span><span id="lfSpan"></span></footer></div>`;
  dCond = drawer(v, { id: 'dwFind', title: '찾는 조건 바꾸기', body: '<div id="lfForm"></div>' });
  dAll = drawer(v, { id: 'dwAll', title: '시험한 규칙 모두', wide: true });
  dRule = drawer(v, { id: 'dwRule', title: '규칙 자세히' });
  $('#lfEdit', v).onclick = () => { form(); dCond.open(); };
  $('#lfAll', v).onclick = () => { drawAll(); dAll.open(); };
  $$('.q', v).forEach((b) => { b.onclick = () => { q = b.dataset.q; pick = null; $$('.q', v).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); render(); if (isNarrow()) $('.body', v).scrollIntoView({ block: 'start', behavior: 'smooth' }); }; });
  window.addEventListener('finder:prefill', (e) => { sessionStorage.removeItem('ss.finderPrefill'); Object.assign(opt, e.detail, { beat: false }); go(); });
  go();
}
const bench = () => (opt.market === 'KR' ? '코스피200' : 'S&P 500');
const link = (t) => `<button class="lk" type="button" data-go>${esc(t)}</button>`;
const tone = (v, t) => `<span class="${v}">${esc(t)}</span>`;
const goal = () => (opt.beat ? `${bench()}보다 많이` : `한 해 ${opt.targetCagr}% 이상`);
function sayCond() {
  $('#lfCond', root).innerHTML = `${link({ US: '미국', KR: '국내', ALL: '미국과 국내' }[opt.market])} ${link(opt.mix ? '주식에 채권·금까지' : '주식만')} 담아 ${link(`최근 ${opt.years}년`)} 동안 ${link(goal())} 벌면서 ${link(`${opt.maxMdd}%까지만`)} 빠진 규칙${+opt.maxTurnover ? `. 사고판 돈은 ${link(`한 해 ${opt.maxTurnover}%까지`)}` : ''}${opt.allowLev ? `. ${link('레버리지 ETF도 포함')}` : ''}`;
  $$('[data-go]', root).forEach((b) => { b.onclick = () => { form(); dCond.open(); }; });
}

async function go() {
  if (busy) return;
  busy = true; pick = null; S = null; store('ss.finder', opt); sayCond();
  $('#lfH', root).textContent = '규칙을 하나씩 시험하고 있어요'; $('#lfP', root).textContent = '무엇을 고르고, 언제 바꾸고, 언제 피할지를 달마다 계산해요.';
  $$('.q', root).forEach((b, i) => { $('span', b).textContent = qName(Q[i]); $('strong', b).textContent = '…'; $('small', b).textContent = '계산하는 중'; });
  clearChart($('#lfChart', root), '<span id="lfProg">자료를 받는 중</span>'); $('#lfSh', root).innerHTML = $('#lfUnder', root).innerHTML = $('#lfRows', root).innerHTML = $('#lfAh', root).innerHTML = '';
  try {
    await loadUniverse();
    R = await findStrategies({ ...opt, onProgress: (d, t) => { const x = $('#lfProg', root); if (x) x.textContent = d ? `규칙 ${d}개 시험함` : '자료를 받는 중'; } });
    sort(); render();
  } catch (e) { console.error(e); $('#lfH', root).textContent = '계산하지 못했어요'; $('#lfP', root).textContent = `${e.message || ''} 조건을 바꾸거나 잠시 뒤 다시 열어 주세요.`; clearChart($('#lfChart', root), ''); toast('계산하지 못했어요.'); }
  finally { busy = false; }
}
/** 규칙 가르기 — mix: 채권·금을 실제로 나눠 담음, etf: 많이 오른 ETF로 갈아탐(채권·금 ETF가 뽑힐 수 있음), dodge: 주식이지만 떨어지면 국채로 옮김, stock: 주식만 */
function kindOf(c) {
  const safe = (k) => /채권|금|원자재|현금|단기/.test(assetInfo(k)?.g || '') || /채|금현물|골드/.test(assetInfo(k)?.n || '');
  if (c.assets?.some(([k]) => safe(k))) return 'mix';
  if (c.rank && /ETF$/.test(c.rank.group) && !c.rank.universe?.length) return 'etf';
  return c.timing?.to && !['BIL', '153130', 'CASH'].includes(c.timing.to) ? 'dodge' : 'stock';
}
const isMix = (c) => kindOf(c) === 'mix', only = (c) => kindOf(c) === 'stock';
const KIND = { stock: '주식만 담기', dodge: '떨어지면 국채로 옮기기', etf: '많이 오른 ETF로 갈아타기', mix: '채권·금을 나눠 담기' };
function sort() {
  const id = opt.market === 'KR' ? 'KR-k200-Q-t0' : 'US-spy-Q-t0', b = R.all.find((x) => x.id === id) || R.all.find((x) => x.assets?.length === 1 && x.assets[0][0] === (opt.market === 'KR' ? '069500' : 'SPY') && !x.timing);
  const need = opt.beat ? b?.m.cagr ?? opt.targetCagr / 100 : opt.targetCagr / 100, lim = -opt.maxMdd / 100, mt = +opt.maxTurnover ? opt.maxTurnover / 100 : Infinity;
  const by = (l) => [...l].sort((x, y) => y.m.cagr - x.m.cagr);
  const pool = R.all.filter((x) => x !== b && x.m.mdd >= lim && x.turnover <= mt), stock = pool.filter((x) => opt.mix || only(x)), mix = pool.filter(isMix);
  const beat = by(stock.filter((x) => x.m.cagr > need + 1e-9)), both = beat.filter((x) => !b || x.m.mdd > b.m.mdd), half = both.filter((x) => !b || (x.h1?.cagr > b.h1.cagr && x.h2?.cagr > b.h2.cagr));
  const tested = R.all.filter((x) => x !== b && (opt.mix || only(x))), kinds = Object.fromEntries(Object.keys(KIND).map((k) => [k, by(R.all.filter((x) => x !== b && kindOf(x) === k))]));
  S = { b, need, tested, kinds, out: R.all.length - (b ? 1 : 0) - tested.length, mixAll: R.all.filter(isMix), lists: { beat, both, half, mix: by(mix) }, yrs: Math.round((R.yms.length - 1) / 12) };
}
/** 방식마다 가장 많이 번 하나씩 */
function oneEach(list, n = 6) { const seen = new Set(), out = []; for (const x of list) { const k = x.fam === '자산배분' ? x.name : `${x.fam}-${x.mk}`; if (seen.has(k)) continue; seen.add(k); out.push(x); if (out.length >= n) break; } return out; }
const nm = (c) => c.name.replace(/^(미국|국내) 대형주 (중 )?/, '').replace(/\((최근 1개월 제외|레버리지·인버스 제외|B\/M·GP\/A|한 종목 최대 5%)\)/g, '').replace(/\((GP\/A|S\/P)\)/, '').replace(/^(미국|국내) ETF 중 /, '').replace('발생액 낮은 순', '이익과 현금 차이가 작은');
const when = (c) => (c.kind === 'rank' ? `${REB[c.rebalance] || '매달'} 바꾸기` : c.assets?.length > 1 ? `${REB[c.rebalance] || '해마다'} 비중 맞추기` : '계속 들고 가기') + (c.timing ? ', 떨어지면 피하기' : '');
const qName = (k) => ({ beat: opt.beat ? `${bench()}보다 더 번 규칙` : `한 해 ${opt.targetCagr}% 넘게 번 규칙`, both: '더 벌고 덜 빠진 규칙', half: '앞뒤 기간 모두 앞선 규칙', mix: '채권·금을 섞으면' }[k]);

function render() {
  if (!S) return;
  const { b, lists: L, tested, yrs } = S, bn = bench();
  const best = (l) => l[0];
  const bm = b ? `${bn} 한 해 ${P(b.m.cagr)}` : '';
  const cell = {
    beat: [`${L.beat.length}개`, `시험한 ${tested.length}개 가운데`], both: [`${L.both.length}개`, b ? `${bn} 낙폭 ${P(b.m.mdd)}보다 얕게` : ''],
    half: [`${L.half.length}개`, `앞 ${Math.round(yrs / 2)}년과 뒤 ${yrs - Math.round(yrs / 2)}년 모두`],
    mix: L.mix.length ? [`가장 높아도 ${P(best(L.mix).m.cagr)}`, b ? (best(L.mix).m.cagr < b.m.cagr ? tone('bad', `${bn} ${P(b.m.cagr)}보다 덜`) : tone('good', `${bn} ${P(b.m.cagr)}보다 더`)) : ''] : ['없어요', '조건을 넓혀 보세요'],
  };
  if (L.mix.length && b && best(L.mix).m.cagr >= b.m.cagr) cell.mix[0] = `가장 높으면 ${P(best(L.mix).m.cagr)}`;
  $$('.q', root).forEach((x) => { const k = x.dataset.q; $('span', x).textContent = qName(k); $('strong', x).textContent = cell[k][0]; $('small', x).innerHTML = cell[k][1]; });
  const list = L[q], top = oneEach(list), t = best(list);
  if (!pick || !list.some((x) => x.id === pick)) pick = top[0]?.id || null;
  const H = {
    beat: () => [`${josa(opt.beat ? bn : `한 해 ${opt.targetCagr}%`, opt.beat ? '을/를' : '을/를')} 넘은 규칙은 ${list.length}개예요`, `${yrs}년 동안 ${tested.length}개를 시험했어요. ${bm ? `${bm}, ` : ''}가장 많이 번 규칙은 한 해 ${P(t.m.cagr)}였고 대신 ${P(t.m.mdd)}까지 빠졌어요.`],
    both: () => [`${list.length}개는 더 벌면서 덜 빠졌어요`, `${bn}은 월말 기준으로 ${P(b?.m.mdd)}까지 빠졌어요. 그보다 얕게 빠지고도 더 번 규칙 가운데 첫째는 한 해 ${P(t.m.cagr)}, ${P(t.m.mdd)}예요.`],
    half: () => [`${list.length}개는 앞뒤 기간 모두 앞섰어요`, `${yrs}년을 반으로 나눠도 두 번 다 ${josa(bn, '을/를')} 이겼어요. 한때의 운으로 1등을 한 규칙이 걸러져요.`],
    mix: () => [(() => { const n = b ? list.filter((x) => x.m.cagr > b.m.cagr).length : 0; return n ? `채권·금을 섞은 ${list.length}개 가운데 ${n}개가 ${josa(bn, '을/를')} 넘었어요` : `채권·금을 섞은 ${list.length}개 가운데 ${josa(bn, '을/를')} 넘은 것은 없어요`; })(), `가장 많이 번 것이 한 해 ${P(t.m.cagr)}, ${P(t.m.mdd)}예요. ${bm ? `${bm}, ${P(b.m.mdd)}와 비교해 보세요.` : ''}`],
  };
  const [h, p] = t ? H[q]() : ['이 조건에 맞는 규칙은 없었어요', '얼마나 빠져도 되는지, 얼마나 벌고 싶은지를 조금 넓혀 보세요.'];
  $('#lfH', root).textContent = h; $('#lfP', root).textContent = p;
  $('#lfSpan', root).textContent = `${fmtYmKo(R.yms[1])}~${fmtYmKo(R.yms[R.yms.length - 1])} · ${R.base === 'USD' ? '달러' : '원화'} 기준${verText()}`;
  $('#lfAh', root).innerHTML = top.length ? '방식마다 하나씩<small>많이 번 순서</small>' : '이렇게 넓혀 보세요';
  $('#lfRows', root).innerHTML = top.length ? top.map((c) => `<button class="r" type="button" data-p="${esc(c.id)}" aria-pressed="${c.id === pick}"><b>${esc(way(c))}</b><span class="v">${P(c.m.cagr)}</span><small>${esc(nm(c))}, ${when(c)}</small><span class="j ${b ? (c.m.mdd >= b.m.mdd ? 'good' : 'bad') : ''}">${P(c.m.mdd, 0)} 빠짐</span></button>`).join('') : relax();
  $$('[data-p]', root).forEach((x) => { x.onclick = () => { pick = x.dataset.p; $$('[data-p]', root).forEach((y) => y.setAttribute('aria-pressed', String(y === x))); draw(); }; });
  $$('[data-relax]', root).forEach((x) => { x.onclick = () => { const [k, v] = x.dataset.relax.split(':'); opt = { ...opt, [k]: +v }; go(); }; });
  draw();
}
const way = (c) => (c.fam === '자산배분' ? nm(c).replace(/\(.*\)/, '') : WAY[c.fam] || c.fam) + (opt.market === 'ALL' ? (c.mk === 'KR' ? '(국내)' : '(미국)') : '');
/** 맞는 규칙이 없을 때: 조건을 풀면 몇 개가 되는지 */
function relax() {
  const base = S.tested, mt = +opt.maxTurnover ? opt.maxTurnover / 100 : Infinity, need = S.need;
  const cnt = (n, m, t) => base.filter((x) => x.m.cagr > n && x.m.mdd >= -m / 100 && x.turnover <= t).length;
  const m2 = Math.min(60, Math.round(opt.maxMdd * 1.5)), out = [];
  const a = cnt(need, m2, mt); if (m2 > opt.maxMdd && a) out.push(['maxMdd', m2, `${m2}%까지 빠져도 된다면`, a]);
  if (!opt.beat) { const t2 = Math.max(3, Math.round(opt.targetCagr * 0.7)); const c = cnt(t2 / 100, opt.maxMdd, mt); if (c) out.push(['targetCagr', t2, `한 해 ${t2}%로 낮추면`, c]); }
  if (+opt.maxTurnover) { const c = cnt(need, opt.maxMdd, Infinity); if (c) out.push(['maxTurnover', 0, '사고파는 양을 제한하지 않으면', c]); }
  return out.length ? out.map(([k, v, t, n]) => `<button class="r" type="button" data-relax="${k}:${v}"><b>${t}</b><span class="v">${n}개</span><small>누르면 바로 다시 찾아요</small></button>`).join('') : '<p class="note" style="padding-top:12px">기간이나 시장을 바꿔 다시 찾아 보세요.</p>';
}

function draw() {
  const sh = $('#lfSh', root), box = $('#lfChart', root), un = $('#lfUnder', root), { b, yrs } = S, list = S.lists[q], c = list.find((x) => x.id === pick), bn = bench();
  sh.innerHTML = `<h2><span class="nm">낙폭은 월말 기준${q !== 'mix' && S.out ? `. 채권·금 ETF가 들어갈 수 있는 ${S.out}개는 뺐어요` : ''}</span>${view === 'map' ? '점 하나가 규칙 하나' : '처음 돈의 몇 배가 됐나'}</h2><div class="seg" role="group" aria-label="그림 바꾸기"><button type="button" data-v="map" aria-pressed="${view === 'map'}">점 지도</button><button type="button" data-v="flow" aria-pressed="${view === 'flow'}">${yrs}년 흐름</button></div>`;
  $$('[data-v]', sh).forEach((x) => { x.onclick = () => { view = x.dataset.v; draw(); }; });
  if (view === 'map') map(box, list, c);
  else if (!c && !b) clearChart(box, '보여 줄 규칙이 없어요.', 'none');
  else {
    const xs = R.yms.map((ym) => Math.floor(ym / 100) + ((ym % 100) - 1) / 12), L = (v) => v.map((x, i) => [xs[i], x / v[0]]), X = (v) => `${v[v.length - 1] / v[0] >= 10 ? (v[v.length - 1] / v[0]).toFixed(0) : (v[v.length - 1] / v[0]).toFixed(1)}배`;
    const y0 = Math.ceil(xs[0]), step = Math.max(1, Math.ceil(yrs / 9)), xt = []; for (let y = y0; y <= xs[xs.length - 1]; y += step) xt.push([y, `${y}`]);
    const s = []; if (b) s.push({ d: L(b.values), c: C.mkt, w: 2, name: bn, val: X(b.values) }); if (c) s.push({ d: L(c.values), c: C.me, w: 3, name: '고른 규칙', val: X(c.values) });
    plot(box, { series: s, y0: 0, yf: (v) => `${+v.toFixed(1)}배`, xt, right: isNarrow() ? 90 : 130, fill: b && c ? [0, 1] : null, label: '처음 돈의 몇 배', tip: (x, i) => `${fmtYmKo(R.yms[i])}${c ? `<br>고른 규칙 ${(c.values[i] / c.values[0]).toFixed(1)}배` : ''}${b ? `<br>${esc(bn)} ${(b.values[i] / b.values[0]).toFixed(1)}배` : ''}` });
  }
  if (!c) { un.innerHTML = '<p class="note">조건에 맞는 규칙이 나오면 여기에서 앞뒤 기간 성적을 볼 수 있어요.</p>'; return; }
  const hy = Math.round(yrs / 2), cmp = (h, bh) => (bh ? (h.cagr > bh.cagr ? tone('good', `${bn} ${P(bh.cagr)}보다 더`) : tone('bad', `${bn} ${P(bh.cagr)}보다 덜`)) : `낙폭 ${P(h.mdd)}`);
  un.innerHTML = `<div class="pick" data-textfit="off"><div><b>${esc(nm(c))}</b><small>${when(c)}</small></div><div><b>앞 ${hy}년 ${P(c.h1?.cagr)}</b><small>${cmp(c.h1, b?.h1)}</small></div><div><b>뒤 ${yrs - hy}년 ${P(c.h2?.cagr)}</b><small>${cmp(c.h2, b?.h2)}</small></div><div style="display:flex;gap:8px"><button class="nxb" type="button" id="lfRule">자세히</button><button class="nxb main" type="button" id="lfBt">백테스트</button></div></div>`;
  $('#lfBt', un).onclick = () => toBt(c); $('#lfRule', un).onclick = () => rule(c);
}
function map(box, list, c) {
  const { b, tested } = S, inn = new Set(list.map((x) => x.id)), base = q === 'mix' ? S.mixAll : tested;
  const all = [...base, ...(b ? [b] : [])], x0 = Math.max(-0.6, Math.floor((Math.min(...all.map((x) => x.m.mdd)) - 0.01) * 20) / 20), x1 = Math.min(-0.03, Math.max(...all.map((x) => x.m.mdd)) + 0.02), ys = all.map((x) => x.m.cagr), y0 = Math.max(-0.05, Math.floor((Math.min(...ys) - 0.01) * 20) / 20), y1 = Math.max(...ys, S.need) * 1.08;
  let pts = [];
  svgIn(box, (W, H) => {
    const L = 50, T = 14, Bt = H - 46, X = (v) => L + ((Math.max(x0, v) - x0) / (x1 - x0)) * (W - L - 14), Y = (v) => Bt - ((Math.max(y0, v) - y0) / (y1 - y0)) * (Bt - T);
    let s = '';
    if (b) { s += `<rect x="${X(b.m.mdd)}" y="${T}" width="${W - 14 - X(b.m.mdd)}" height="${Y(b.m.cagr) - T}" fill="${C.s2}"/>${tx(W - 24, T + 22, '더 벌고 덜 빠진 자리', { a: 'end', c: C.me, k: 'b' })}`; }
    for (const t of nice(y0, y1, 5)) s += `<line x1="${L}" x2="${W - 14}" y1="${Y(t)}" y2="${Y(t)}" stroke="${C.line}"/>${tx(L - 8, Y(t) + 5, P(t, 0), { a: 'end' })}`;
    for (const t of nice(x0, x1, 6)) s += tx(X(t), H - 26, P(t, 0), { a: 'middle', x: 1 });
    s += (base.some((x) => x.m.mdd < x0) ? '' : tx(L, H - 6, '많이 빠짐')) + tx(W - 14, H - 6, '적게 빠짐', { a: 'end' }) + tx(L + 6, T + 8, '한 해 수익', { k: 'halo' });
    const cut = base.some((x) => x.m.mdd < x0); if (cut) s += tx(L, H - 6, `많이 빠짐${W < 480 ? '' : `(${P(x0, 0)}보다 더 빠진 것은 왼쪽 끝)`}`);
    pts = base.map((x) => ({ x, px: X(x.m.mdd), py: Y(x.m.cagr) }));
    for (const o of pts) if (!inn.has(o.x.id)) s += `<circle cx="${o.px.toFixed(1)}" cy="${o.py.toFixed(1)}" r="3.5" fill="#b9b3cb" opacity=".6"/>`;
    for (const o of pts) if (inn.has(o.x.id)) s += `<circle cx="${o.px.toFixed(1)}" cy="${o.py.toFixed(1)}" r="5" fill="${C.me}" opacity=".75"/>`;
    if (b) { const bx = X(b.m.mdd), by = Y(b.m.cagr); s += `<rect x="${bx - 7}" y="${by - 7}" width="14" height="14" fill="${C.mkt}" stroke="#fff" stroke-width="2"/>${tx(bx - 14, by + 22, `${bench()} ${P(b.m.cagr)}`, { a: 'end', c: C.mkt, k: 'b bk' })}`; }
    if (c) { const cx = X(c.m.mdd), cy = Y(c.m.cagr), lf = cx > W * 0.6, dn = b && Math.abs(cy - T - 17) < 24 && cx + (lf ? 0 : 130) > W - 165; s += `<circle cx="${cx}" cy="${cy}" r="10" fill="#fff" stroke="${C.alt}" stroke-width="4"/>${tx(cx + (dn ? 0 : lf ? -18 : 18), cy + (dn ? 30 : 5), `고른 규칙 ${P(c.m.cagr)}`, { a: dn ? 'middle' : lf ? 'end' : 'start', c: C.alt, k: 'b bk' })}`; }
    return s;
  }, '규칙마다 한 해 수익과 가장 크게 빠진 폭');
  const near = (e) => { const r = box.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let m = null, d = 900; for (const o of pts) { const k = (o.px - x) ** 2 + (o.py - y) ** 2 - (inn.has(o.x.id) ? 60 : 0); if (k < d) { d = k; m = o; } } return m; };
  const off = () => $$('.tip', box).forEach((x) => x.remove());
  box.onpointermove = (e) => { off(); const m = near(e); box.style.cursor = m && inn.has(m.x.id) ? 'pointer' : ''; if (!m) return; const t = el(`<div class="tip">${esc(way(m.x))}<br>한 해 ${P(m.x.m.cagr)}, ${P(m.x.m.mdd)}까지 빠짐</div>`); box.append(t); t.style.top = `${Math.max(0, m.py - 70)}px`; t.style.left = `${Math.max(0, Math.min(box.clientWidth - t.offsetWidth, m.px - t.offsetWidth / 2))}px`; };
  box.onpointerleave = off;
  box.onpointerdown = (e) => { const m = near(e); if (m && inn.has(m.x.id)) { pick = m.x.id; $$('[data-p]', root).forEach((y) => y.setAttribute('aria-pressed', String(y.dataset.p === pick))); draw(); } };
}
function toBt(c) {
  const st = candToBacktest(c, S.yrs);
  sessionStorage.setItem('ss.pendingBt', JSON.stringify(st));
  dAll.close(); dRule.close();
  location.hash = '#backtest'; window.dispatchEvent(new Event('bt:pending'));
}
function rule(c) {
  dRule.body.innerHTML = `<p style="font-size:18px;margin:0 0 12px"><b>${esc(way(c))}</b></p><div class="rec-card">${ruleBlock(c, Math.round(S.yrs / 2)).replace(/리밸런싱/g, '비중 맞추기')}</div>
    <div class="nxm" style="margin-top:20px;grid-template-columns:1fr 1fr" data-textfit="off">${[['한 해 평균', P(c.m.cagr)], ['가장 크게 빠진 폭(월말 기준)', P(c.m.mdd)], ['변동성(한 해 흔들린 폭)', P(c.m.vol)], ['한 해 사고판 비율', P(c.turnover, 0)]].map(([k, v]) => `<div>${k}<b>${v}</b></div>`).join('')}</div>
    <div class="dwf"><button class="nxb main" type="button" id="ruleBt">이 규칙으로 백테스트</button></div>`;
  $('#ruleBt', dRule.body).onclick = () => toBt(c); dRule.open();
}
function drawAll(kind = '') {
  if (!S) { dAll.body.innerHTML = '<p>아직 시험하는 중이에요.</p>'; return; }
  const l = kind ? S.kinds[kind].slice(0, 60) : S.lists[q].length ? S.lists[q] : [...S.tested].sort((x, y) => y.m.cagr - x.m.cagr).slice(0, 40), hy = Math.round(S.yrs / 2);
  dAll.body.innerHTML = `<div class="chips" id="allK" style="margin-bottom:14px">${[['', '지금 물음'], ...Object.entries(KIND).filter(([k]) => S.kinds[k].length).map(([k, t]) => [k, `${t} ${S.kinds[k].length}`])].map(([k, t]) => `<button class="nxc" type="button" data-k="${k}" aria-pressed="${k === kind}">${t}</button>`).join('')}</div><p style="font-size:18px;margin:0 0 8px">${kind ? `${KIND[kind]} 규칙 ${S.kinds[kind].length}개${S.kinds[kind].length > l.length ? ` 가운데 ${l.length}개` : ''}를 많이 번 순서로 보여 줘요. ${S.b ? `${esc(bench())}보다 더 번 것은 ${S.kinds[kind].filter((x) => x.m.cagr > S.b.m.cagr).length}개예요.` : ''}` : S.lists[q].length ? `${esc(qName(q))} ${l.length}개를 많이 번 순서로 보여 줘요.` : '맞는 규칙이 없어 많이 번 40개를 보여 줘요.'}</p>
    <ul class="dn" style="padding-left:18px"><li>수백 개 가운데 잘 맞은 것을 골라 운이 섞여 있어요. 앞뒤 기간이 모두 좋은 규칙일수록 우연일 가능성이 낮아요.</li><li>과거에 사라진 회사가 빠져 있어 실제보다 좋게 나올 수 있어요.</li><li>실적을 보는 규칙은 미국 2010년, 국내 2016년 무렵부터만 시험할 수 있어 기간이 길면 빠져요.${R.fundMissing?.length ? ' 이번에는 국내 실적 자료가 없어 국내 실적 규칙을 시험하지 못했어요.' : ''}</li><li>달마다 한 번 계산한 값이라, 백테스트에서 날마다 계산하면 조금 달라요. 사고팔 때 0.1%를 비용으로 뺐어요.</li></ul>
    <div style="overflow-x:auto"><table class="nxt" style="min-width:760px"><thead><tr><th>규칙</th><th>한 해</th><th>빠진 폭</th><th>앞 ${hy}년</th><th>뒤 ${S.yrs - hy}년</th><th>한 해 사고판 비율</th><th></th></tr></thead><tbody>${l.map((c) => `<tr><td style="min-width:260px;word-break:keep-all">${esc(candSentence(c).replace(/리밸런싱/g, '비중 맞추기'))}</td><td>${P(c.m.cagr)}</td><td>${P(c.m.mdd)}</td><td>${P(c.h1?.cagr)}</td><td>${P(c.h2?.cagr)}</td><td>${P(c.turnover, 0)}</td><td><button class="nxb line" type="button" data-bt="${esc(c.id)}">백테스트</button></td></tr>`).join('')}</tbody></table></div>`;
  $$('#allK button', dAll.body).forEach((x) => { x.onclick = () => drawAll(x.dataset.k); });
  $$('[data-bt]', dAll.body).forEach((b) => { b.onclick = () => toBt(R.all.find((x) => x.id === b.dataset.bt)); });
}
function form() {
  const seg = (id, list, cur) => `<div class="chips" id="${id}">${list.map(([v, l]) => `<button class="nxc" type="button" data-v="${v}" aria-pressed="${String(v) === String(cur)}">${l}</button>`).join('')}</div>`;
  const f = $('#lfForm', root);
  f.innerHTML = `<h3 style="margin-top:4px">얼마나 벌어야 하나요</h3>${seg('fBeat', [['1', `${bench()}보다 많이`], ['0', '목표를 직접 정하기']], opt.beat ? '1' : '0')}
    <label class="field" id="fTw" style="margin-top:12px"${opt.beat ? ' hidden' : ''}>한 해 평균<div class="input-unit"><input class="input num" id="fT" inputmode="decimal" value="${opt.targetCagr}"><span>%</span></div></label>
    <h3>얼마나 빠져도 견딜 수 있나요</h3><label class="field">고점에서 빠진 폭<div class="input-unit"><input class="input num" id="fM" inputmode="decimal" value="${opt.maxMdd}"><span>%</span></div></label>
    <h3>무엇을 담나요</h3>${seg('fMix', [['0', '주식만'], ['1', '채권·금도']], opt.mix ? '1' : '0')}<p class="dn">주식만 골라도 채권·금을 섞은 규칙은 넷째 물음에서, 떨어지면 국채로 옮기거나 ETF를 갈아타는 규칙은 「모든 규칙 보기」에서 볼 수 있어요.</p>
    <h3>어느 시장인가요</h3>${seg('fK', [['US', '미국'], ['KR', '국내'], ['ALL', '둘 다(원화)']], opt.market)}
    <h3>몇 년을 시험할까요</h3>${seg('fY', [5, 10, 15, 20, 30].map((y) => [y, `${y}년`]), opt.years)}
    <h3>얼마나 자주 사고팔까요</h3><label class="field">한 해에 사고파는 비율<div class="input-unit"><input class="input num" id="fR" inputmode="decimal" placeholder="제한 없음" value="${+opt.maxTurnover || ''}"><span>%</span></div></label><p class="dn" id="fRh">${turnHint(+opt.maxTurnover || 0)}</p>
    <label class="toggle" style="min-height:44px;margin-top:12px"><input type="checkbox" id="fL" ${opt.allowLev ? 'checked' : ''}> 레버리지 ETF도 후보에 넣기</label>
    <div class="dwf"><button class="nxb main" type="button" id="fGo">이 조건으로 찾기</button></div>`;
  $$('.chips button', f).forEach((b) => { b.onclick = () => { $$('button', b.parentElement).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); $('#fTw', f).hidden = $('#fBeat [aria-pressed="true"]', f).dataset.v === '1'; }; });
  $('#fR', f).oninput = (e) => { $('#fRh', f).textContent = turnHint(+e.target.value || 0); };
  const v = (id) => $(`#${id} [aria-pressed="true"]`, f).dataset.v;
  $('#fGo', f).onclick = () => {
    opt = { targetCagr: +$('#fT', f).value || 10, maxMdd: Math.min(100, Math.abs(+$('#fM', f).value) || 50), years: +v('fY'), market: v('fK'), allowLev: $('#fL', f).checked, maxTurnover: Math.max(0, +$('#fR', f).value || 0), beat: v('fBeat') === '1', mix: v('fMix') === '1' };
    dCond.close(); go();
  };
}
