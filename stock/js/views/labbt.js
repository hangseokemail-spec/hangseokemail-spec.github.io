// 전략 실험실 백테스트 새 화면(?only=lab): 조건 한 문장 → 답 → 물음 넷 → 그림과 '이렇게 바꿨다면'
// 입력·상태·저장은 backtest.js를 그대로 쓰고(조건 서랍 안), 여기서는 답과 그림만 맡는다.
import { $, $$, el, toast } from '../ui/dom.js';
import { fmtNum, fmtYmKo, esc, dirClass, arrow } from '../ui/format.js';
import { soft, verText, plot, clearChart, svgIn, tx, nice, drawer, closeDrawer, C, P, won, keep, isNarrow } from '../ui/lab.js';
import { initBacktest, useLab, btState, btSay, btHistory, btLoadHistory, btCompareHistory, btRun, btDetail } from './backtest.js';
import { annualReturns } from '../core/metrics.js';
import { josa } from '../core/finder.js';
import { assetInfo } from '../core/data.js';
import { dayToYm, dayToYmd, ymToIso } from '../core/dates.js';
import { CRISES, dailyDD, crisisDepths, rollingWins, forecast, mcFlow, whatIfList, runWhatIf, longRun, lateBy, halfFirst, blend, applyFlows } from './labcalc.js';

const Q = [['won', '얼마나 벌었나'], ['fall', '위기 때는 얼마나 빠졌나'], ['roll', '언제 시작해도 이겼나'], ['next', '앞으로 10년은']];
let root, q = 'won', rollY = 3, sellTh = -15, pick = null, seq = 0, busy = true;
let D = null; // 지금 결과에서 뽑은 것
let dCond, dHist, dYear;

export function initLabBacktest(view) {
  root = view;
  const host = el('<div></div>');
  useLab({ root: view, start: onStart, done: onDone, fail: onFail });
  view.innerHTML = `<div class="nx">
    <section class="cond"><p id="lbCond"></p><div class="bt"><button class="nxb" type="button" id="lbHist">지난 시험</button><button class="nxb" type="button" id="lbYear">해마다 성적</button><button class="nxb main" type="button" id="lbEdit">조건 바꾸기</button></div></section>
    <section class="say" aria-live="polite"><h1 id="lbH" data-textfit="off"></h1><p id="lbP"></p></section>
    <nav class="qs" aria-label="물음">${Q.map(([k, t]) => `<button class="q" type="button" data-q="${k}" aria-pressed="${k === q}"><span>${t}</span><strong>…</strong><small>계산하는 중</small></button>`).join('')}</nav>
    <section class="body"><div class="stage"><div class="sh" id="lbSh" data-textfit="off"></div><div class="chart" id="lbChart"></div><div class="under" id="lbUnder"${soft()}></div></div>
      <aside><h2 id="lbAh">이렇게 바꿨다면</h2><div class="rows" id="lbRows"></div></aside></section>
    <footer class="foot"${soft()}><span>과거 성적이 앞으로의 수익을 보장하지 않아요. 투자 권유가 아니에요.</span><span>시세 야후 파이낸스 · 네이버 증권${verText()}</span></footer>
  </div>`;
  dCond = drawer(view, { id: 'dwCond', title: '조건 바꾸기', body: host, onClose: () => { if (btState().stale) btRun(); } });
  dHist = drawer(view, { id: 'dwHist', title: '지난 시험' });
  dYear = drawer(view, { id: 'dwYear', title: '해마다 성적', wide: true, body: '<div id="yrTop"></div><details class="nxd" id="yrMore"><summary>자세한 성적과 진단</summary><p class="dn">달마다 성적, 종목 바뀐 기록, 진단과 대안, AI 해석, 표 내려받기가 있어요.</p><div id="yrRes"></div></details>' });
  $('#lbEdit', view).onclick = () => dCond.open();
  $('#lbHist', view).onclick = () => { drawHist(); dHist.open(); };
  $('#lbYear', view).onclick = () => { dYear.open(); drawYear(); };
  $$('.q', view).forEach((b) => { b.onclick = () => { q = b.dataset.q; $$('.q', view).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); render(); if (isNarrow()) $('.body', view).scrollIntoView({ block: 'start', behavior: 'smooth' }); }; });
  // 옛 화면을 서랍 안에 그린다: 물음 칸과 조건은 조건 서랍, 결과는 해마다 성적 서랍
  initBacktest(host);
  const res = $('#btResult', host); $('#yrRes', view).append(res);
  $('.bt-layout', host).after(el('<p class="dn">닫으면 바꾼 조건으로 다시 계산해요.</p>'));
  const ask = $('.ask', host), box = el('<details class="nxd"><summary>말로 쓰기</summary></details>');
  ask.before(box); box.append(ask); $('.bt-layout', host).after(box); $('.ask-title', ask).remove();
  $('#yrMore', view).ontoggle = (e) => { if (e.target.open) btDetail(); };
  if (!btState().last) say();
}

const cur = () => btState().last?.st.currency || btState().st.currency;
const M = (v) => won(v, cur());
/** 금액 뒤 조사: 원은 받침이 있고 달러는 없다 */
const MJ = (v, pair) => M(v) + pair.split('/')[cur() === 'USD' ? 1 : 0];
const tone = (v, t) => `<span class="${v}">${esc(t)}</span>`;
const link = (t, k) => `<button class="lk" type="button" data-go="${k}">${esc(t)}</button>`;

// ------------------------------------------------------------------ 조건 한 문장
const EASY = { SPY: 'S&P 500', VOO: 'S&P 500', IVV: 'S&P 500', QQQ: '나스닥100', QQQM: '나스닥100', SCHD: '배당주', VTI: '미국 전체', DIA: '다우존스', IWM: '미국 소형주', TLT: '미국 장기채', IEF: '미국 국채', SHY: '미국 단기채', BIL: '단기채', GLD: '금', SLV: '은', TQQQ: '나스닥100 3배', UPRO: 'S&P 500 3배', USMV: '저변동성 주식', SMH: '반도체', SOXX: '반도체' };
/** 조건 문장에는 기호 대신 이름(기호는 서랍에) */
const easy = (k) => { const n = assetInfo(k)?.n; return EASY[k] || (n && n.length <= 10 ? n : btSay.short(k)); };
function pfShort(pf) {
  if (pf.kind === 'rank') return btSay.pf(pf).replace(/\((?:수익률|\d+개월[^)]*)\)/g, '');
  const a = pf.assets.filter((x) => +x.w > 0);
  if (!a.length) return '종목을 골라 주세요';
  const nm = a.map((x) => easy(x.key)), dup = new Set(nm).size < nm.length, say = (k) => (dup ? btSay.short(k) : easy(k));
  if (a.length === 1) return say(a[0].key);
  return a.slice(0, 4).map((x) => `${say(x.key)} ${btSay.num(x.w)}%`).join(' · ') + (a.length > 4 ? ` 등 ${a.length}종목` : '');
}
const tmSay = (tm) => (tm.kind === 'trigger' ? '정한 신호에만 비중을 맞추고' : tm.kind === 'scale' ? '변동성이 커지면 주식을 줄이고' : tm.sell?.type === 'dd' ? `${Math.abs(tm.sell.th)}% 빠지면 팔고` : '약해지면 팔았다가 다시 사고');
function rebSay(pf) {
  if (pf.kind !== 'rank' && pf.assets.filter((x) => +x.w > 0).length < 2) return '사고팔지 않고';
  const by = { none: '비중을 그대로 두고', M: '비중을 매달 맞추고', Q: '비중을 석 달마다 맞추고', S: '비중을 반년마다 맞추고', A: '비중을 해마다 맞추고', band: `비중이 ±${pf.band?.abs || pf.band?.rel}% 벗어날 때마다 맞추고` };
  return pf.kind === 'rank' ? ({ Q: '석 달마다', S: '반년마다', A: '해마다' }[pf.rebalance] || '매달') + ' 새로 골라 담고' : by[pf.rebalance] || by.A;
}
// 국내 종목 코드는 여섯 자리(숫자로 시작)
const hasUS = () => [...D.last.st.portfolios.filter((p) => !p.off).flatMap((p) => (p.kind === 'rank' ? [String(p.rank.group).startsWith('KR') ? '000000' : 'US'] : p.assets.map((a) => a.key))), ...(D.last.st.benchmarks || [])].some((k) => !/^\d[0-9A-Z]{5}$/.test(k));
function sayCond(st) {
  const inc = st.portfolios.filter((p) => !p.off), pf = inc[0] || st.portfolios[0], f = st.flow;
  const per = btSay.period(st), fl = f && f.type !== 'none' ? { M: '매달', Q: '석 달마다', A: '해마다' }[f.freq] + (f.type === 'withdrawPct' ? ` ${f.pct}%씩 꺼내 쓰며` : ` ${M(f.amount)}씩 ${f.type === 'contribute' ? '더 넣으며' : '꺼내 쓰며'}`) : '';
  const bl = (st.benchmarks || (st.benchmark ? [st.benchmark] : [])).map(btSay.bench);
  $('#lbCond', root).innerHTML = `${link(pfShort(pf), 'col-pf')}에 ${link(M(st.initial), 'cond')}${st.currency === 'USD' ? '를' : '을'} 넣고 ${pf.timing?.kind ? `${link(tmSay(pf.timing), 'col-reb')} ` : ''}${link(rebSay(pf), 'col-reb')} ${fl ? link(fl, 'cond') : ''} ${link(per, 'cond')} 들고 갔다면. ${bl.length ? `비교는 ${link(bl.length > 2 ? `${bl[0]} 등 ${bl.length}개` : bl.join(', '), 'col-cmp')}` : link('비교 대상 고르기', 'col-cmp')}${inc.length > 1 ? `와 ${link(`내가 만든 다른 전략 ${inc.length - 1}개`, 'col-pf')}` : ''}`;
  $$('[data-go]', root).forEach((b) => { b.onclick = () => dCond.open(`.${b.dataset.go}`); });
}

// ------------------------------------------------------------------ 계산 흐름
function onStart() { busy = true; closeDrawer(); say(); }
function onFail(msg) { busy = false; D = null; sayCond(btState().st); $('#lbH', root).textContent = '이 조건으로는 계산하지 못했어요'; $('#lbP', root).textContent = `${msg} 조건을 바꿔 다시 시험해 보세요.`; $$('.q', root).forEach((b) => { $('strong', b).textContent = '–'; $('small', b).textContent = '조건을 바꿔 주세요'; }); clearChart($('#lbChart', root), '<button class="nxb main" type="button" id="lbRe">조건 바꾸기</button>'); $('#lbRe', root).onclick = () => dCond.open(); $('#lbRows', root).innerHTML = ''; $('#lbUnder', root).innerHTML = ''; $('#lbSh', root).innerHTML = ''; }
function say() {
  if (!root || !$('#lbCond', root)) return;
  sayCond(btState().st);
  $('#lbH', root).textContent = '계산하는 중이에요'; $('#lbP', root).textContent = '시세를 받아 날마다 얼마가 됐는지 계산해요.';
  clearChart($('#lbChart', root), '계산하는 중');
  $('#lbSh', root).innerHTML = $('#lbUnder', root).innerHTML = $('#lbRows', root).innerHTML = '';
  $$('.q', root).forEach((b) => { $('strong', b).textContent = '…'; $('strong', b).className = ''; $('small', b).textContent = '계산하는 중'; });
}
const tick = () => new Promise((r) => { setTimeout(r, 0); });
async function onDone() {
  const id = ++seq, { last } = btState();
  const r0 = last.runs[0], b0 = last.bench;
  D = { id, last, r: r0.res, m: r0.m, strat: r0.strat, b: b0?.res || null, bm: b0?.m || null, bn: b0 ? b0.label.replace(/^지난: /, '지난 시험 ') : '', alt: {}, long: null, longB: null };
  D.dd = dailyDD(D.r.twr); D.bdd = D.b ? dailyDD(D.b.twr) : null;
  busy = false; pick = null;
  sayCond(last.st);
  render();
  await tick();
  // 나머지 물음은 차례로
  try { D.long = await longRun(r0.strat); if (id !== seq) return; if (b0) D.longB = await longRun(b0.strat); } catch (e) { D.longWhy = e.message; }
  if (id !== seq) return;
  D.cr = D.long ? crisisDepths(D.long) : null; D.crB = D.longB ? crisisDepths(D.longB) : null;
  if (D.long) { D.f = forecast(D.long.monthly, { initial: r0.strat.initial, flow: mcFlow(r0.strat.flow) }); }
  render();
  await loadAlts(id);
}
async function loadAlts(id) {
  for (const w of whatIfList(D.strat, sellTh)) {
    const key = w.id === 'sell' ? `sell${sellTh}` : w.id;
    if (D.alt[key]) continue;
    await tick();
    let o; try { o = await runWhatIf(w, D.strat, D.r); } catch (e) { o = { why: '이 방법은 계산하지 못했어요' }; }
    if (id !== seq) return;
    if (o.run) o.mdd = dailyDD(o.run.twr);
    D.alt[key] = o; renderRows(); if (pick === w.id) draw();
  }
}
/** 시작 달·앞날 물음에서 쓸 '바꿨다면'의 긴 기록 */
async function altLong(w) {
  const o = D.alt[w.id === 'sell' ? `sell${sellTh}` : w.id];
  if (!o || o.why || o.long) return o?.long;
  if (w.half) return (o.long = halfFirst(D.long, D.strat.initial));
  if (w.low) {
    const B = await longRun({ ...D.strat, kind: 'static', rank: null, timing: null, assets: [{ key: w.low, w: 100 }], rebalance: 'none' });
    const A = B.startYm > D.long.startYm ? await (async () => { const { runBacktest } = await import('../core/engine.js'); return runBacktest({ ...D.strat, start: ymToIso(B.startYm), flow: { amount: 0, freq: 'M', growth: 0 } }); })() : D.long;
    const twr = blend(A, B, 0.2), { toMonthly } = await import('./labcalc.js');
    return (o.long = { days: A.days, twr, startYm: A.startYm, monthly: toMonthly(A.days, twr, twr) });
  }
  return (o.long = await longRun(w.strat));
}

// ------------------------------------------------------------------ 물음 넷의 답
const final = (r) => r.value[r.value.length - 1];
const per = () => { const n = Math.round(D.m.months / 12); return D.m.months < 18 ? `${D.m.months}개월` : `${n}년`; };
const paid = () => D.r.invested?.[D.r.invested.length - 1] ?? D.strat.initial;
const flows = () => !!D.strat.flow?.amount || D.strat.flow?.type === 'withdrawPct';
const depleted = () => final(D.r) <= 0;
const dryYm = (r) => { const i = r.value.findIndex((v) => v <= 0); return i < 0 ? null : dayToYm(r.days[i]); };
const dryKo = (r) => fmtYmKo(dryYm(r));
// 둘 다 바닥나면 남은 돈이 모두 0원이라, 바닥난 때로 비교한다
function dryVs() {
  if (!D.b || !dryYm(D.r)) return '';
  if (!dryYm(D.b)) return tone('bad', `${D.bn}만 담았다면 ${M(final(D.b))} 남았어요`);
  const a = dryYm(D.r), b = dryYm(D.b), n = (Math.floor(a / 100) - Math.floor(b / 100)) * 12 + (a % 100) - (b % 100);
  return n ? tone(n > 0 ? 'good' : 'bad', `${D.bn}보다 ${Math.abs(n)}개월 ${n > 0 ? '늦게' : '빨리'} 바닥나요`) : tone('mid', `${D.bn}과 같은 달에 바닥나요`);
}
function rolls(y = rollY) { return D.long && D.longB ? rollingWins(D.long.monthly, D.longB.monthly, y) : null; }
const of10 = (w, n) => { const k = Math.round((w / n) * 100); return `100번 중 ${k}번`; };

function answers() {
  const A = {};
  const f = final(D.r), bf = D.b ? final(D.b) : null, d = bf != null ? f - bf : null;
  A.won = { v: depleted() ? '돈이 바닥났어요' : flows() ? M(f) : `${arrow(D.m.totalReturn)}${P(Math.abs(D.m.totalReturn), 0)}`, c: flows() ? '' : dirClass(D.m.totalReturn), s: depleted() ? dryVs() || '꺼내 쓰는 돈이 더 많았어요' : d == null ? `${MJ(D.strat.initial, '이/가')} ${MJ(f, '으로/로')}` : Math.abs(d) < bf * 0.01 ? tone('mid', `${D.bn}과 비슷해요`) : d > 0 ? tone('good', `${D.bn}보다 ${M(d)} 더 벌었어요`) : tone('bad', `${D.bn}보다 ${M(-d)} 덜 벌었어요`) };
  const g = D.bdd ? D.dd.mdd - D.bdd.mdd : null;
  A.fall = { v: P(D.dd.mdd), s: g == null ? '가장 깊었던 때' : Math.abs(g) < 0.01 ? tone('mid', `${D.bn}과 비슷해요`) : g > 0 ? tone('good', `${D.bn} ${P(D.bdd.mdd)}보다 덜 빠졌어요`) : tone('bad', `${D.bn} ${P(D.bdd.mdd)}보다 더 빠졌어요`) };
  const R = rolls(3);
  if (!D.b) A.roll = { v: '비교 대상이 없어요', s: '조건에서 비교할 것을 골라 주세요' };
  else if (!R) A.roll = D.longWhy ? { v: '계산하지 못했어요', s: '조건을 바꿔 주세요' } : { v: '…', s: '계산하는 중' };
  else if (R.n < 12) A.roll = { v: '자료가 짧아요', s: '3년씩 비교하려면 4년 넘게 필요해요' };
  else { const w = R.win / R.n; A.roll = { v: of10(R.win, R.n), s: tone(w >= 0.7 ? 'good' : w >= 0.45 ? 'mid' : 'bad', w >= 0.7 ? '3년 뒤 대체로 이겼어요' : w >= 0.45 ? '3년 뒤 반반이에요' : '3년 뒤 대체로 졌어요') }; }
  if (!D.f) A.next = D.longWhy ? { v: '계산하지 못했어요', s: '조건을 바꿔 주세요' } : { v: '…', s: '계산하는 중' };
  else if (D.f.why) A.next = { v: '자료가 짧아요', s: '지난 3년 자료가 필요해요' };
  else if (D.f.final[2] <= 0) A.next = { v: '돈이 바닥나요', s: '절반 넘게 10년을 못 버텨요', c: 'bad' };
  else A.next = { v: `중간 ${M(D.f.final[2])}`, s: D.f.final[0] <= 0 ? '열에 하나는 바닥나요' : `열에 하나는 ${M(D.f.final[0])} 아래` };
  return A;
}
function heads() {
  const f = final(D.r), bf = D.b ? final(D.b) : null, n = per(), st = D.strat;
  if (q === 'won') {
    if (depleted()) return [`${dryKo(D.r)}에 돈이 바닥났어요`, `꺼내 쓰는 돈이 불어나는 돈보다 많았어요. ${dryVs() ? `${dryVs()}. ` : ''}꺼내는 돈을 줄이거나 기간을 바꿔 보세요.`];
    const h = flows() ? `${n} 동안 ${st.flow.type === 'contribute' ? `넣은 ${MJ(paid(), '이/가')} ${MJ(f, '이/가')} 됐어요` : `꺼내 쓰고도 ${MJ(f, '이/가')} 남았어요`}` : `${n} 전 ${MJ(st.initial, '이/가')} ${MJ(f, '이/가')} 됐어요`;
    const d = bf != null ? f - bf : 0;
    return [h, bf == null ? `한 해 평균 ${P(D.m.cagr)}씩 ${D.m.cagr >= 0 ? '늘었어요' : '줄었어요'}.` : `${josa(D.bn, '이/가')} ${MJ(bf, '이/가')} 되는 동안이에요. ${Math.abs(d) < bf * 0.01 ? '둘이 거의 같아요.' : `${d > 0 ? tone('good', `${M(d)} 더`) : tone('bad', `${M(-d)} 덜`)} 벌었어요.`} 한 해 평균으로는 ${P(D.m.cagr)}, ${josa(D.bn, '은/는')} ${P(D.bm.cagr)}예요.`];
  }
  if (q === 'fall') {
    const at = D.r.days[D.dd.at], ym = dayToYm(at), low = st.initial * (1 + D.dd.mdd), nowDd = D.dd.dd[D.dd.dd.length - 1];
    return [`가장 크게 빠졌을 때 ${P(D.dd.mdd)}였어요`, `${fmtYmKo(ym)}이에요. 고점에서 ${M(st.initial)}이던 돈이 ${M(low)}까지 줄었어요. ${nowDd < -0.001 ? `지금은 고점보다 ${P(-nowDd)} 낮아요.` : '지금은 고점이에요.'}${D.bdd ? ` ${josa(D.bn, '은/는')} 가장 크게 ${P(D.bdd.mdd)}까지 빠졌어요.` : ''}`];
  }
  if (q === 'roll') {
    if (!D.b) return ['비교할 상대가 없어요', '조건에서 S&P 500 같은 비교 대상을 고르면 이 물음에 답할 수 있어요.'];
    const R = rolls(); if (!R) return ['계산하는 중이에요', '시세가 있는 처음부터 시작 달을 옮겨 가며 비교해요.'];
    if (R.n < 12) return [`${rollY}년씩 비교하기에는 자료가 짧아요`, `${shortWhy()} 시작 달을 ${rollY}년 넘게 옮겨 볼 수 없어요. 더 짧은 기간을 골라 보세요.`];
    const w = R.win / R.n;
    return [w >= 0.95 ? `언제 시작했어도 거의 ${josa(D.bn, '을/를')} 이겼어요` : `${of10(R.win, R.n)}꼴로 ${josa(D.bn, '을/를')} 이겼어요`, `${Math.floor(R.rows[0].ym / 100)}년부터 시작하는 달을 하나씩 옮겨, ${rollY}년 뒤 수익을 ${R.n}번 비교한 결과예요. ${w >= 0.7 ? '시작한 때의 운을 덜 탔어요.' : w >= 0.45 ? '시작한 때에 따라 결과가 갈렸어요.' : '좋아 보여도 시작한 때의 운이 컸어요.'}`];
  }
  if (!D.f) return ['계산하는 중이에요', '지난 흐름을 섞어 앞으로 10년을 2,000번 돌려요.'];
  if (D.f.why) return ['앞날을 가늠하기엔 자료가 짧아요', D.f.why];
  const mix = '지난 흐름을 한 해씩 섞어 2,000번 돌린 값이에요.', wide = '예측이 아니라 흔들릴 수 있는 폭이에요.';
  if (D.f.final[2] <= 0) return ['이대로 꺼내 쓰면 10년을 버티기 어려워요', `${mix} 절반 넘게 10년 안에 돈이 ${tone('bad', '바닥났어요')}. ${wide}`];
  return [`10년 뒤 중간값은 ${MJ(D.f.final[2], '이에요/예요')}`, `${mix} 열에 하나는 ${D.f.final[0] <= 0 ? `돈이 ${tone('bad', '바닥났어요')}` : `${tone('bad', M(D.f.final[0]))}에도 못 미쳤어요`}. ${wide}`];
}
const shortWhy = () => { const l = lateBy(D.strat); return l && l.y > 1995 ? `${josa(l.n, '이/가')} ${l.y}년에 나와` : '자료가 짧아'; };

// ------------------------------------------------------------------ 그리기
function render() {
  if (!D || busy) return;
  const A = answers();
  $$('.q', root).forEach((b) => { const a = A[b.dataset.q]; const s = $('strong', b); s.textContent = a.v; s.className = a.c || ''; $('small', b).innerHTML = a.s; });
  renderRows(); draw();
}
function wList() { return whatIfList(D.strat, sellTh); }
const altOf = (id) => D.alt[id === 'sell' ? `sell${sellTh}` : id];
function verdict(w, o) {
  if (!o) return ['', '계산하는 중', ''];
  if (o.why) return ['', '', o.why];
  if (q === 'won') {
    const v = final(o.run), k = v / final(D.r) - 1;
    if (v <= 0) return ['바닥나요', dryKo(o.run), w.desc];
    if (depleted()) return [M(v), tone('good', '돈이 남아요'), w.desc];
    return [M(v), Math.abs(k) <= 0.05 ? tone('mid', '비슷해요') : k < -0.3 ? tone('bad', '훨씬 덜 벌어요') : k < 0 ? tone('bad', '덜 벌어요') : tone('good', '더 벌어요'), w.desc];
  }
  if (q === 'fall') { const d = o.mdd.mdd - D.dd.mdd; return [P(o.mdd.mdd), Math.abs(d) <= 0.01 ? tone('mid', '비슷해요') : d > 0 ? tone('good', '덜 빠져요') : tone('bad', '더 빠져요'), w.desc]; }
  if (!o.long) { if (D.long) altLong(w).then(() => { renderRows(); if (pick === w.id) draw(); }).catch(() => { o.longWhy = '긴 기록이 없어요'; renderRows(); }); return ['', o.longWhy || '계산하는 중', w.desc]; }
  if (q === 'roll') { const R0 = rolls(), R = D.longB && R0 ? rollingWins(o.long.monthly, D.longB.monthly, rollY) : null; if (!R || R.n < 12 || R0.n < 12) return ['', '자료가 짧아요', w.desc]; const a = R.win / R.n, d = a - R0.win / R0.n; return [`${Math.round(a * 100)}번`, Math.abs(d) <= 0.03 ? tone('mid', '비슷해요') : d > 0 ? tone('good', '더 자주 이겨요') : tone('bad', '덜 이겨요'), w.desc]; }
  if (!D.f || D.f.why) return ['', '', w.desc];
  o.f = o.f || forecast(o.long.monthly, { initial: D.strat.initial, flow: mcFlow(D.strat.flow) });
  if (o.f.why) return ['', '자료가 짧아요', w.desc];
  if (o.f.final[2] <= 0) return ['바닥나요', '', w.desc];
  const k = o.f.final[2] / D.f.final[2] - 1; return [M(o.f.final[2]), Math.abs(k) <= 0.05 ? tone('mid', '비슷해요') : k > 0 ? tone('good', D.f.final[2] <= 0 ? '돈이 남아요' : '더 불어나요') : tone('bad', '덜 불어나요'), w.desc];
}
function renderRows() {
  $('#lbAh', root).innerHTML = `이렇게 바꿨다면<small>${{ won: '지금 남은 돈', fall: '가장 크게 빠진 폭', roll: `100번 중 이긴 횟수`, next: '10년 뒤 중간값' }[q]}</small>`;
  $('#lbRows', root).innerHTML = wList().map((w) => {
    const o = altOf(w.id), [v, j, d] = verdict(w, o), off = o?.why;
    let desc = d;
    if (w.half && o?.extra?.n && q === 'won') desc = `1년 뒤에는 한 번에 산 쪽이 ${o.extra.n}번 중 ${o.extra.win}번 나았어요`;
    const row = `<button class="r" type="button" data-w="${w.id}" aria-pressed="${pick === w.id}"${off ? ' aria-disabled="true"' : ''}><b>${esc(w.name)}</b><span class="v">${v}</span><small>${esc(desc)}</small><span class="j">${j}</span></button>`;
    return `<div class="r-wrap${pick === w.id ? ' on' : ''}">${row}${w.id === 'sell' ? `<div class="chips">${[-10, -15, -20].map((t) => `<button class="nxc" type="button" data-th="${t}" aria-pressed="${t === sellTh}">−${-t}%</button>`).join('')}</div>` : ''}</div>`;
  }).join('');
  $$('[data-w]', root).forEach((b) => { b.onclick = () => { if (b.getAttribute('aria-disabled')) return; pick = pick === b.dataset.w ? null : b.dataset.w; renderRows(); draw(); }; });
  $$('[data-th]', root).forEach((b) => { b.onclick = () => { sellTh = +b.dataset.th; pick = 'sell'; renderRows(); draw(); loadAlts(seq); }; });
}
/** 날짜 배열을 최대 n점으로 줄이되 골은 남긴다 */
function thin(days, arr, n = 420, low = false) {
  const k = Math.max(1, Math.floor(days.length / n)), out = [];
  for (let i = 0; i < days.length; i += k) { let j = i; if (low) for (let t = i; t < Math.min(days.length, i + k); t++) if (arr[t] < arr[j]) j = t; out.push([days[j], arr[j]]); }
  const L = days.length - 1; if (out[out.length - 1][0] !== days[L]) out.push([days[L], arr[L]]);
  return out;
}
const yearTicks = (d0, d1) => { const y0 = Math.floor(dayToYmd(d0) / 10000) + 1, y1 = Math.floor(dayToYmd(d1) / 10000), out = []; const step = Math.max(1, Math.ceil((y1 - y0 + 1) / 10)); for (let y = y0; y <= y1; y += step) out.push([Math.round(Date.UTC(y, 0, 1) / 86400000), `${y}`]); return out; };
const at = (days, arr, d) => { let lo = 0, hi = days.length - 1; while (lo < hi) { const m = (lo + hi + 1) >> 1; if (days[m] <= d) lo = m; else hi = m - 1; } return arr[lo]; };
const dayKo = (d) => { const n = dayToYmd(d); return `${Math.floor(n / 10000)}년 ${Math.floor(n / 100) % 100}월 ${n % 100}일`; };
const moneyTick = (v) => (v === 0 ? '0' : M(v).replace(/원$/, ''));

/** 「이렇게 바꿨다면」을 고른 동안의 큰 제목과 설명. 아직 답이 없으면 null */
function altHeads() {
  const w = pick && wList().find((x) => x.id === pick), o = w && altOf(pick); if (!w || !o || o.why) return null;
  const y = { reb: `${w.name.replace(/맞추기$/, '맞췄').replace(/바꾸기$/, '바꿨').replace(/고르기$/, '골랐')}다면`, sell: `${-sellTh}% 빠질 때 팔았다면`, half: '절반만 먼저 샀다면', low: '변동성이 작은 주식을 섞었다면' }[w.id];
  if (q === 'won') {
    const a = final(o.run), f = final(D.r), man = (v) => (cur() === 'USD' ? Math.round(v) : Math.round(v / 1e4) * 1e4), d = man(a) - man(f), bs = D.b ? ` ${josa(D.bn, '은/는')} ${MJ(final(D.b), '이에요/예요')}.` : '';
    if (a <= 0) return [`${y} ${dryKo(o.run)}에 바닥났어요`, depleted() ? `그대로 뒀다면 ${dryKo(D.r)}에 바닥났어요.` : `그대로 뒀다면 ${MJ(f, '이/가')} 남았어요.`];
    if (depleted()) return [`${y} ${MJ(a, '이/가')} 남았어요`, `그대로 뒀다면 ${dryKo(D.r)}에 바닥났어요.`];
    return [`${y} ${Math.abs(d) < 0.5 ? '똑같이 벌었어요' : `${M(Math.abs(d))} ${d < 0 ? '덜' : '더'} 벌었어요`}`, `결과는 ${MJ(a, '이에요/예요')}. 그대로 뒀다면 ${MJ(f, '이에요/예요')}.${bs}`];
  }
  if (q === 'fall') { const r3 = (v) => Math.round(v * 1000) / 1000, d = r3(o.mdd.mdd) - r3(D.dd.mdd); return [`${y} ${P(o.mdd.mdd)}까지 빠졌어요`, `그대로 뒀다면 ${P(D.dd.mdd)}였어요. ${Math.abs(d) < 0.0005 ? '빠진 폭이 똑같아요.' : `${(Math.abs(d) * 100).toFixed(1)}%포인트 ${d > 0 ? tone('good', '덜') : tone('bad', '더')} 빠졌어요.`}`]; }
  if (!o.long) return null;
  if (q === 'roll') { const R0 = rolls(), R = D.longB && R0 ? rollingWins(o.long.monthly, D.longB.monthly, rollY) : null; if (!R || R.n < 12 || R0.n < 12) return null; return [`${y} ${of10(R.win, R.n)}꼴로 ${josa(D.bn, '을/를')} 이겼어요`, `그대로 뒀다면 ${of10(R0.win, R0.n)}이에요. 시작하는 달을 하나씩 옮겨 ${rollY}년 뒤 수익을 비교했어요.`]; }
  if (!D.f || D.f.why || !o.f || o.f.why) return null;
  if (o.f.final[2] <= 0) return [`${y} 10년을 버티기 어려워요`, '지난 흐름을 한 해씩 섞어 2,000번 돌렸더니 절반 넘게 돈이 바닥났어요.'];
  return [`${y} 10년 뒤 중간값은 ${MJ(o.f.final[2], '이에요/예요')}`, `그대로 두면 ${D.f.final[2] <= 0 ? '돈이 바닥나요' : MJ(D.f.final[2], '이에요/예요')}. 지난 흐름을 한 해씩 섞어 2,000번 돌린 값이고, 예측이 아니라 흔들릴 수 있는 폭이에요.`];
}
function draw() {
  const [h, p] = altHeads() || heads(); $('#lbH', root).textContent = keep(h); $('#lbP', root).innerHTML = p;
  const box = $('#lbChart', root), sh = $('#lbSh', root), un = $('#lbUnder', root);
  const w = pick && wList().find((x) => x.id === pick), o = w && altOf(pick);
  const others = [...D.last.runs.slice(1).map((r) => ({ n: r.strat.name, r: r.res })), ...D.last.benches.slice(1).map((b) => ({ n: b.label, r: b.res }))];
  const head = (t, right = '') => { sh.innerHTML = `<h2>${t}</h2>${right}`; };
  const nmAlt = w ? w.name.replace('빠질 때 팔기', `${sellTh}%에 팔기`.replace('-', '−')) : '';
  const R = isNarrow() ? 100 : 156;
  if (q === 'won') {
    head(`<span class="nm">${flows() ? '넣고 꺼낸 돈까지 더한 금액' : `${MJ(D.strat.initial, '이/가')} 불어난 모습`}</span>날마다 얼마였나`);
    const s = [];
    if (D.b) s.push({ d: thin(D.b.days, D.b.value), c: C.mkt, w: 2, name: D.bn, val: M(final(D.b)) });
    s.push({ d: thin(D.r.days, D.r.value), c: C.me, w: 3, name: '내 전략', val: M(final(D.r)) });
    others.forEach((x, i) => s.push({ d: thin(x.r.days, x.r.value), c: ['#1b7a8c', '#8a5800', '#7f4201', '#0c6b36', '#960e59'][i % 5], w: 1.5, name: x.n.slice(0, 11), val: M(final(x.r)) }));
    if (o?.run) s.push({ d: thin(o.run.days, o.run.value), c: C.alt, w: 2.5, dash: '7 5', name: nmAlt, val: M(final(o.run)) });
    plot(box, { series: s, y0: 0, yf: moneyTick, xt: yearTicks(D.r.days[0], D.r.days[D.r.days.length - 1]), right: R, fill: D.b && !o?.run ? [0, 1] : null, label: '금액의 흐름',
      tip: (x) => `${dayKo(x)}<br>내 전략 ${M(at(D.r.days, D.r.value, x))}${D.b ? `<br>${esc(D.bn)} ${M(at(D.b.days, D.b.value, x))}` : ''}${o?.run ? `<br>${esc(nmAlt)} ${M(at(o.run.days, o.run.value, x))}` : ''}` });
    const notes = [...new Set([...D.last.runs.flatMap((r) => r.res.notes || []), ...(D.last.skipped || [])])].filter((t) => !/생존 편향/.test(t));
    un.innerHTML = pick === 'sell' && o?.run ? `<p class="note">날마다 종가가 고점보다 ${-sellTh}% 넘게 빠지면 다음 날 단기채로 옮기고, 10개월 평균을 다시 넘으면 되사요. ${o.run.timing?.nSell != null ? `이 기간에 ${o.run.timing.nSell}번 팔았어요.` : ''}</p>` : pick === 'half' && o?.run ? '<p class="note">나머지 절반은 석 달 동안 이자 없는 현금으로 두었다가 한꺼번에 샀어요.</p>' : `<p class="note">${D.strat.kind === 'rank' ? '지금 남아 있는 회사로만 시험했어요. 사라진 회사가 빠져 있어 실제보다 좋게 나올 수 있어요. ' : ''}배당은 ${D.last.st.reinvest !== false ? '다시 사는 데 썼고' : '따로 뺐고'}, 사고팔 때 ${btSay.num((D.last.st.feeBp || 0) / 100)}%를 비용으로 뺐어요. ${D.last.st.currency === 'KRW' && !hasUS() ? '' : D.last.st.currency === 'KRW' ? '미국 종목은 그날 환율로 바꾼 원화 기준이에요.' : '달러 기준이에요.'}${notes.length ? ` ${esc(notes[0])}` : ''}</p>`;
    return;
  }
  if (q === 'fall') {
    head('<span class="nm">날마다 잰 값</span>고점에서 얼마나 내려와 있었나');
    const s = [], end = (a) => a[a.length - 1], k = (r, dd) => thin(r.days, dd, 420, true);
    if (D.b) s.push({ d: k(D.b, D.bdd.dd), c: C.mkt, w: 2, name: D.bn, val: `지금 ${P(end(D.bdd.dd))}` });
    s.push({ d: k(D.r, D.dd.dd), c: C.me, w: 2.5, name: '내 전략', val: `지금 ${P(end(D.dd.dd))}`, area: o?.run ? 0 : 0.12 });
    if (o?.run) s.push({ d: k(o.run, o.mdd.dd), c: C.alt, w: 2.5, dash: '7 5', name: nmAlt, val: `지금 ${P(end(o.mdd.dd))}` });
    const lo = Math.min(D.dd.mdd, D.bdd?.mdd ?? 0, o?.mdd?.mdd ?? 0);
    // 이름표는 선 끝이 아니라 오른쪽에 차례로
    plot(box, { series: s, y0: lo * 1.12, y1: 0, yf: (v) => P(v, 0), xt: yearTicks(D.r.days[0], D.r.days[D.r.days.length - 1]), right: R, label: '고점에서 내려온 폭',
      marks: [{ x: D.r.days[D.dd.at], y: D.dd.mdd, t: isNarrow() ? P(D.dd.mdd) : `가장 깊었던 때 ${P(D.dd.mdd)}`, side: 1 }],
      tip: (x) => `${dayKo(x)}<br>내 전략 ${P(at(D.r.days, D.dd.dd, x))}${D.b ? `<br>${esc(D.bn)} ${P(at(D.b.days, D.bdd.dd, x))}` : ''}${o?.run ? `<br>${esc(nmAlt)} ${P(at(o.run.days, o.mdd.dd, x))}` : ''}` });
    const l = lateBy(D.strat);
    un.innerHTML = D.cr ? `<div class="cr" data-textfit="off">${CRISES.map((c, i) => `<div>${c.t}<b>${D.cr[i] == null ? '시험할 수 없어요' : P(D.cr[i])}</b><span>${D.cr[i] == null ? (l && l.y >= Math.floor(c.a / 100) ? `${esc(l.n)}, ${l.y}년에 나옴` : '그때 자료가 없어요') : D.crB?.[i] != null ? `${esc(D.bn)} ${P(D.crB[i])}` : ''}</span></div>`).join('')}</div>` : '<p class="note">위기마다 얼마나 빠졌는지 계산하는 중이에요.</p>';
    return;
  }
  if (q === 'roll') {
    head(`<span class="nm">시작한 달마다 한 점</span>${rollY}년 동안 한 해 평균 얼마씩 벌었나`, `<div class="seg" role="group" aria-label="보유 기간">${[1, 3, 5].map((y) => `<button type="button" data-y="${y}" aria-pressed="${y === rollY}">${y}년</button>`).join('')}</div>`);
    $$('[data-y]', sh).forEach((b) => { b.onclick = () => { rollY = +b.dataset.y; render(); }; });
    const X = rolls();
    if (!D.b) { clearChart(box, '비교 대상을 고르면 그려요. <button class="nxb main" type="button" id="lbCmp">비교 대상 고르기</button>', 'none'); $('#lbCmp', box).onclick = () => dCond.open('.col-cmp'); un.innerHTML = ''; return; }
    if (!X) { clearChart(box, D.longWhy ? esc(D.longWhy) : '계산하는 중'); un.innerHTML = ''; return; }
    if (X.n < 12) { clearChart(box, `${shortWhy()} ${rollY}년씩 비교할 자료가 부족해요.`, 'none'); un.innerHTML = ''; return; }
    const A = o?.long ? rollingWins(o.long.monthly, D.longB.monthly, rollY) : null;
    const xs = (rows, k) => rows.map((r) => [Math.floor(r.ym / 100) + (r.ym % 100 - 1) / 12, r[k]]);
    const a = xs(X.rows, 'v'), b = xs(X.rows, 'b'), y0 = Math.ceil(a[0][0]), y1 = Math.floor(a[a.length - 1][0]), step = Math.max(1, Math.ceil((y1 - y0 + 1) / 10)), xt = [];
    for (let y = y0; y <= y1; y += step) xt.push([y, `${y}`]);
    const s = [{ d: b, c: C.mkt, w: 2, name: D.bn, val: `평균 ${P(b.reduce((t, p) => t + p[1], 0) / b.length)}` }, { d: a, c: C.me, w: 3, name: '내 전략', val: `평균 ${P(a.reduce((t, p) => t + p[1], 0) / a.length)}` }];
    if (A?.n) { const z = xs(A.rows, 'v'); s.push({ d: z, c: C.alt, w: 2.5, dash: '7 5', name: nmAlt, val: `평균 ${P(z.reduce((t, p) => t + p[1], 0) / z.length)}` }); }
    plot(box, { series: s, yf: (v) => P(v, 0), y0: Math.min(0, ...s.flatMap((q2) => q2.d.map((p) => p[1]))), xt, right: R, fill: A?.n ? null : [0, 1], label: '시작 달마다 수익', x0: a[0][0], x1: a[a.length - 1][0],
      tip: (x, i) => { const r = X.rows[i]; return r ? `${fmtYmKo(r.ym)}에 시작<br>내 전략 한 해 ${P(r.v)}<br>${esc(D.bn)} 한 해 ${P(r.b)}` : ''; }, hx: a.map((p) => p[0]) });
    const lose = X.rows.filter((r) => r.v < 0).length, worst = X.rows.reduce((p, r) => (r.v < p.v ? r : p));
    un.innerHTML = `<p class="note">가장 나빴던 시작은 ${fmtYmKo(worst.ym)}이고 ${rollY}년 동안 한 해 ${P(worst.v)}였어요. ${X.n}번 가운데 ${lose ? `${lose}번은 ${rollY}년 뒤에도 원금보다 적었어요.` : `${rollY}년 뒤 원금보다 적었던 적은 없어요.`} 조건의 기간과 상관없이 시세가 있는 처음부터 비교했어요.</p>`;
    return;
  }
  head('<span class="nm">지난 흐름을 섞어 2,000번</span>앞으로 10년, 어디까지 갈 수 있나');
  if (!D.f || D.f.why) { clearChart(box, D.f?.why ? esc(D.f.why) : D.longWhy ? esc(D.longWhy) : '계산하는 중', D.f?.why ? 'none' : 'wait'); un.innerHTML = ''; return; }
  const B = D.f.band, now = Math.floor(D.r.endYm / 100), col = (k) => B.map((v, i) => [i, v[k]]);
  const s = [{ d: col(0), c: C.bad, w: 2, name: '열에 하나는', val: D.f.final[0] <= 0 ? '바닥나요' : `${M(D.f.final[0])} 아래` }, { d: col(4), c: C.me, w: 0 }, { d: col(1), c: C.me, w: 0 }, { d: col(3), c: C.me, w: 0 }, { d: col(2), c: C.me, w: 3, name: '중간', val: D.f.final[2] <= 0 ? '바닥나요' : M(D.f.final[2]) }, { d: col(4), c: C.mkt, w: 1.5, name: '열에 하나는', val: D.f.final[4] <= 0 ? '바닥나요' : `${M(D.f.final[4])} 위` }];
  if (o?.f && !o.f.why) s.push({ d: o.f.band.map((v, i) => [i, v[2]]), c: C.alt, w: 2.5, dash: '7 5', name: nmAlt, val: o.f.final[2] <= 0 ? '바닥나요' : M(o.f.final[2]) });
  plot(box, { series: s, y0: 0, yf: moneyTick, xt: B.map((_, i) => [i, i ? `${now + i}년` : '지금']).filter((_, i) => i % 2 === 0), right: R, fill: [0, 1], label: '앞으로 10년의 폭',
    tip: (x) => `${x ? `${x}년 뒤` : '지금'}<br>중간 ${M(B[x][2])}<br>열에 여덟은 ${M(B[x][0])}~${M(B[x][4])}` });
  un.innerHTML = `<p class="note">${D.f.months >= 24 ? `지난 ${Math.round(D.f.months / 12)}년의 달마다 수익을 열두 달씩 이어 뽑았어요.` : ''} 넣은 돈보다 적게 끝난 경우는 100번 중 ${Math.round(D.f.pLoss * 100)}번, 도중에 30% 넘게 빠진 경우는 ${Math.round(D.f.pDeep * 100)}번이에요. ${D.f.months < 120 ? '자료가 10년이 안 돼 좋았던 때만 담겼을 수 있어요.' : '지난 자료에 없던 큰 사건은 담지 못해요.'}</p>`;
}

// ------------------------------------------------------------------ 서랍 둘
function drawHist() {
  const l = btHistory(), c = cur();
  dHist.body.innerHTML = `<p class="dn">최근 시험 10개까지 남아요. 다시 열거나, 지금 그래프에 겹쳐 볼 수 있어요.</p>${l.length ? l.map((h, i) => `<div class="hist"><div><b>${esc(h.short)}</b><small>한 해 평균 ${P(h.sum.cagr)} · 월말 기준 가장 크게 빠진 폭 ${P(h.sum.mdd)}</small></div><div class="bb">${i ? `<button class="nxb line" type="button" data-cmp="${esc(h.id)}">겹쳐 보기</button><button class="nxb" type="button" data-load="${esc(h.id)}">다시 열기</button>` : '<small>지금 보는 시험</small>'}</div></div>`).join('') : '<p>아직 시험한 기록이 없어요.</p>'}`;
  void c;
  $$('[data-load]', dHist.body).forEach((b) => { b.onclick = () => { dHist.close(); btLoadHistory(b.dataset.load); }; });
  $$('[data-cmp]', dHist.body).forEach((b) => { b.onclick = () => { dHist.close(); btCompareHistory(b.dataset.cmp); }; });
}
function drawYear() {
  const top = $('#yrTop', root);
  if (!D) { top.innerHTML = '<p>먼저 시험을 끝내야 볼 수 있어요.</p>'; return; }
  const A = annualReturns(D.r), B = D.b ? annualReturns(D.b) : [], bm = new Map(B.map((x) => [x.year, x.r]));
  const rows = A.map((x) => ({ y: x.year, v: x.r, b: bm.get(x.year), n: x.months })).filter((x, i, a) => a.length < 3 || i || x.n > 2);
  const lastPart = rows.length && rows[rows.length - 1].n < 12 ? rows[rows.length - 1] : null;
  const win = rows.filter((r) => r.b != null && r.v > r.b).length, m = D.m, b = D.bm;
  const cell = (t, v, w) => `<div>${t}<b>${v}</b>${w != null ? `${esc(D.bn)} ${w}` : ''}</div>`;
  top.innerHTML = `<p style="font-size:18px;margin:0 0 12px">${rows.length}해 가운데 ${rows.filter((r) => r.v > 0).length}해는 벌었${D.b ? `고, ${win}해는 ${esc(josa(D.bn, '을/를'))} 이겼어요` : '어요'}.${lastPart ? ` ${lastPart.y}년은 ${D.r.endYm % 100}월까지예요.` : ''}</p>
    <div class="chart" id="yrChart"></div><h3>숫자로 보기</h3>
    <div class="nxm" data-textfit="off">${cell('한 해 평균', P(m.cagr), b && P(b.cagr))}${cell('가장 크게 빠진 폭(월말 기준)', P(m.mdd), b && P(b.mdd))}${cell('변동성(한 해 흔들린 폭)', P(m.vol), b && P(b.vol))}${cell('샤프(변동성 대비 수익)', fmtNum(m.sharpe), b && fmtNum(b.sharpe))}</div>`;
  svgIn($('#yrChart', top), (W, H) => {
    const all = rows.flatMap((r) => [r.v, r.b ?? 0]), y1 = Math.max(0.05, ...all), lo = Math.min(0, ...all), y0 = lo < 0 ? lo - (y1 - lo) * 0.1 : 0, T = 40, Bt = H - 34, L = 52, Y = (v) => Bt - ((v - y0) / (y1 - y0)) * (Bt - T);
    let s = ''; for (const t of nice(y0, y1, 4)) s += `<line x1="${L}" x2="${W}" y1="${Y(t)}" y2="${Y(t)}" stroke="${t === 0 ? C.t3 : C.line}"/>${tx(L - 8, Y(t) + 5, P(t, 0), { a: 'end' })}`;
    const g = (W - L) / rows.length, bw = Math.min(26, g * 0.36);
    rows.forEach((r, i) => { const x = L + g * (i + 0.5); const bar = (v, dx, c) => `<rect x="${x + dx}" y="${Math.min(Y(0), Y(v))}" width="${bw}" height="${Math.max(1, Math.abs(Y(v) - Y(0)))}" fill="${c}"/>`; s += bar(r.v, D.b ? -bw - 1 : -bw / 2, C.me) + (r.b != null ? bar(r.b, 1, '#c3bdd3') : '') + tx(x, H - 8, String(r.y), { a: 'middle', x: 1 }); if (g > 62) s += tx(x, r.v >= 0 ? Y(Math.max(r.v, r.b ?? 0)) - 6 : Y(Math.min(r.v, r.b ?? 0)) + 17, P(r.v, 0), { a: 'middle', c: C.me, k: 'b' }); });
    return `${tx(L, 14, '내 전략', { c: C.me, k: 'b' })}${D.b ? tx(L + 66, 14, `옅은 막대는 ${D.bn}`) : ''}${s}`;
  }, '해마다 수익률');
  if ($('#yrMore', root).open) btDetail();
}
