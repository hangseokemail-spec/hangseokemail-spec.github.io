// 탭1 백테스트
import { $, $$, el, store, toast, sheet, popover, settings, announce, debounce, moneyHints } from '../ui/dom.js';
import { fmtMoney, fmtMoneyShort, fmtPct, fmtPp, fmtNum, fmtYm, fmtYmKo, fmtSpan, esc, dirClass, arrow, krRead, krReadUSD } from '../ui/format.js';
import { lineChart, barChart, seriesColor, css, isMobile } from '../ui/charts.js';
import { searchAssets, assetInfo, getUniverse, CAT_LABEL } from '../core/data.js';
import { TIMING_PRESETS, ruleText, condText, DEF_LABEL, defaultBuy } from '../core/signals.js';
import { josa } from '../core/finder.js';
import { runBacktest } from '../core/engine.js';
import { computeMetrics, monthlyTable, rolling, drawdown, drawdownEpisodes, assetStats } from '../core/metrics.js';
import { monteCarlo } from '../core/montecarlo.js';
import { parseCommand, defaultBtState, newPortfolio } from '../core/nlp.js';
import { diagnose, evaluateAlt, altStrategy, story, findAlternatives, ALT_GOALS } from '../core/comment.js';
import { todayYm, ymAdd, parseYm, ymToIso, dayToYm } from '../core/dates.js';
import { aiParse, hasKey, aiExplainBacktest, modelFor } from '../core/ai.js';
import { STRESS } from '../core/holdings.js';
import { FUND_METRICS, isFundMetric } from '../core/fund.js';
import { FACTORS } from '../core/factors.js';
import { metricDoc, metricDocHtml, formulaHtml } from '../core/metricdoc.js';

const REPO = 'hangseokemail-spec/hangseokemail-spec.github.io';
const GROUPS = { US_STOCK: '미국 대형주', KR_STOCK: '국내 대형주', US_ETF: '미국 ETF', KR_ETF: '국내 ETF' };
const PRICE_METRICS = { mcap: '시가총액', mom: '모멘텀(수익률)', lowvol: '낮은 변동성' };
const METRICS = { ...PRICE_METRICS, ...Object.fromEntries(Object.entries(FUND_METRICS).map(([k, v]) => [`f:${k}`, v.short])), ...Object.fromEntries(Object.entries(FACTORS).map(([k, v]) => [k, v.short])) };
const ffText = (r) => (r.ff?.key && FUND_METRICS[r.ff.key] && r.ff.min != null && r.ff.min !== '' ? `(${FUND_METRICS[r.ff.key].short} ${r.ff.min}% 이상만)` : '');
const REB = { none: '안 함', M: '매월 말', Q: '분기 말', S: '반기 말', A: '매년 말', band: '밴드' };
const BENCH_PRESETS = [['SPY', 'S&P 500 (SPY)'], ['QQQ', '나스닥100 (QQQ)'], ['069500', '코스피200 (KODEX 200)'], ['IDX_KS11', '코스피 지수'], ['IDX_KQ11', '코스닥 지수'], ['VT', '전세계 (VT)'], ['', '비교 안 함']];
const COMPARE_PRESETS = [['SPY', 'S&P 500'], ['QQQ', '나스닥100'], ['069500', '코스피200'], ['229200', '코스닥150'], ['IDX_KS11', '코스피 지수'], ['IDX_KQ11', '코스닥 지수'], ['VT', '전세계 주식'], ['SCHD', '미국 배당'], ['AGG', '미국 종합채권'], ['GLD', '금'], ['360750', 'TIGER 미국S&P500'], ['133690', 'TIGER 미국나스닥100']];
const MAX_COMPARE = 6, MAX_HISTORY = 10;
const compareColor = (i) => css(`--compare-${(i % 6) + 1}`) || css('--series-bm');
/** 비교 대상 목록(예전 저장값 benchmark 하나도 받아 줌) */
function benchList(state = st) {
  if (Array.isArray(state.benchmarks)) return state.benchmarks.slice(0, MAX_COMPARE);
  return state.benchmark ? [state.benchmark] : [];
}
function setBenchList(list) { st.benchmarks = [...new Set(list)].slice(0, MAX_COMPARE); st.benchmark = st.benchmarks.find((x) => !String(x).startsWith('hist:')) || null; }
function histList() { return store('ss.btHistory') || []; }
function benchName(b) {
  if (String(b).startsWith('hist:')) { const h = histList().find((x) => x.id === b.slice(5)); return h ? `지난 실행: ${h.short}` : '지난 실행(삭제됨)'; }
  return COMPARE_PRESETS.find((x) => x[0] === b)?.[1] || assetInfo(b)?.n || b;
}
const EXAMPLES = [
  '최근 3년간 시총 1~3위 미국 주식을 매달 말일 리밸런싱하면?',
  'QQQ 60 SCHD 40이랑 SPY 비교, 최근 10년',
  'KODEX 미국반도체 25 KODEX 미국나스닥100 25 TIGER 미국배당다우존스 25 TIME 글로벌AI인공지능액티브 25, ±3% 벗어나면 리밸런싱',
  '매달 50만원씩 VOO 적립, 2012년부터 원화로',
  '미국 대형주 12개월 모멘텀 상위 5개 매달 교체, 2010년부터',
];
export const HELP = {
  cagr: ['연환산 수익률(CAGR)', '매년 같은 비율로 불어났다고 쳤을 때의 1년 수익률이에요. 10년에 2배가 됐다면 약 연 7.2%.', '(마지막 지수 ÷ 처음 지수)^(12 ÷ 개월 수) − 1. 적립·인출의 영향을 뺀 시간가중 기준이에요.'],
  mdd: ['최대 낙폭(MDD)', '고점에서 바닥까지 가장 크게 떨어졌던 비율이에요. −30%면 1,000만원이 한때 700만원이 됐다는 뜻.', '월말 기준(포트폴리오 비주얼라이저와 같음). 지표 표에는 일별 기준도 함께 보여줘요.'],
  vol: ['변동성(표준편차)', '수익률이 평균에서 얼마나 출렁였나예요. 20%면 한 해 ±20% 안팎의 흔들림이 흔하다는 뜻.', '월간 수익률의 표본표준편차 × √12.'],
  sharpe: ['샤프 지수', '흔들림 1만큼을 견딘 대가로 예금 금리보다 얼마나 더 벌었나예요. 1 이상이면 좋은 편.', '월 초과수익(수익률 − 무위험수익률)의 평균 ÷ 표준편차 × √12. 무위험수익률은 설정값(기본 0%).'],
  sortino: ['소르티노 지수', '샤프와 같지만 떨어질 때의 흔들림만 셉니다.', '월 초과수익 평균 ÷ 하방편차 × √12.'],
  beta: ['베타', '벤치마크가 1% 움직일 때 평균적으로 몇 % 움직였나예요.', '월 초과수익 회귀의 기울기.'],
  final: ['최종 금액', '시작 금액(과 적립·인출)을 반영한 마지막 평가액이에요.', ''],
  excess: ['벤치마크 대비', '연환산 수익률의 차이예요. 플러스면 벤치마크보다 더 벌었어요.', ''],
  rolling: ['롤링 수익률', '시작일을 한 달씩 옮겨 가며 "그때 샀다면 N년 뒤 몇 %였나"를 이은 선이에요. 운 좋은 시작일에 속지 않게 해 줘요.', ''],
  timing: ['매수·매도 타이밍', '정한 신호(이동평균선, 낙폭, RSI 등)가 나오면 팔고 단기채 같은 대피 자산으로 옮겼다가, 다시 사는 신호에 돌아오는 규칙이에요. 조건이 되는 순간 리밸런싱만 하게 할 수도 있어요.', '그날 종가로 판단하고 다음 거래일 종가에 거래해요(미래 정보 차단). 대피 자산 상장 전 기간은 수익 0%로 계산.'],
  band: ['밴드 리밸런싱', '날짜가 아니라 비중이 목표에서 정한 폭(예: ±3%p) 넘게 벗어났을 때만 되돌리는 방식이에요. 매일 종가로 점검해요.', ''],
};

let st = null;          // 백테스트 상태
let active = 0;         // 편집 중인 포트폴리오
let last = null;        // 마지막 결과
let stale = false;
let root = null;
let logScale = false;
let subtab = 'summary';

// 전략 실험실 새 화면(views/labbt.js)이 이 파일을 입력·계산 엔진으로 쓴다: 갈고리가 있으면 결과를 바로 그리지 않고 알려 주기만 한다
let lab = null;
export function useLab(hooks) { lab = hooks; }
/** 새 화면의 서랍에서는 같은 칸을 쉬운 말로 부른다(원래 화면의 말은 그대로) */
const LAB_WORDS = [[/\+ 매수·매도 타이밍 \/ 조건부 리밸런싱/g, '+ 사고파는 때 정하기'], [/매수·매도 타이밍 · 조건부 리밸런싱|매수·매도 타이밍/g, '사고파는 때'], [/매도·매수 타이밍/g, '신호에 팔고 사기'], [/타이밍 끄기/g, '쓰지 않기'], [/밴드 리밸런싱/g, '벗어나면 맞추기'], [/(>)밴드(<)/g, '$1벗어나면 맞추기$2'], [/리밸런싱을/g, '비중 맞추기를'], [/리밸런싱이/g, '비중 맞추기가'], [/리밸런싱하면/g, '비중을 맞추면'], [/리밸런싱/g, '비중 맞추기'], [/타이밍을/g, '사고파는 때를'], [/타이밍이/g, '사고파는 때가'], [/타이밍/g, '사고파는 때']];
const word = (h) => (lab ? LAB_WORDS.reduce((t, [a, b]) => t.replace(a, b), h) : h);
export const btState = () => ({ st, last, stale });
export const btSay = { pf: pfText, period: periodText, reb: rebText, flow: flowText, bench: benchName, short: (k) => short(k), num: (n) => trimNum(n) };
export const btHistory = histList;
export function btLoadHistory(id) { const h = histList().find((x) => x.id === id); if (!h) return; st = { ...defaultBtState(), ...structuredClone(h.st), meta: { said: ['assets', 'period', 'rebalance'], defaulted: [] } }; active = 0; save(); renderSentence(); renderInput(); return run(); }
export function btCompareHistory(id) { const l = benchList(), k = `hist:${id}`; if (l.includes(k)) return; if (l.length >= MAX_COMPARE) { toast('비교 대상은 6개까지예요.'); return; } l.push(k); setBenchList(l); renderSentence(); renderInput(); return run(); }
export const btRun = () => run();
/** 자세한 성적: 서랍을 열 때 한 번 그린다 */
export function btDetail() { if (last && !last._drawn) { last._drawn = true; renderResults(); } else if (last) window.dispatchEvent(new Event('resize')); }

window.addEventListener('bt:pending', () => { if (root) consumePending(); });
function consumePending() {
  const raw = sessionStorage.getItem('ss.pendingBt');
  if (!raw) return false;
  sessionStorage.removeItem('ss.pendingBt');
  try { loadStrategyAndRun(JSON.parse(raw)); return true; } catch { return false; }
}
function fromShareLink() {
  const m = location.hash.match(/[?&]s=([^&]+)/);
  if (!m) return null;
  try { return JSON.parse(decodeURIComponent(escape(atob(m[1].replace(/-/g, '+').replace(/_/g, '/'))))); } catch { return null; }
}
function shareLink() {
  const keep = { period: st.period, currency: st.currency, initial: st.initial, flow: st.flow, reinvest: st.reinvest, feeBp: st.feeBp, benchmark: st.benchmark, portfolios: st.portfolios };
  const b64 = btoa(unescape(encodeURIComponent(JSON.stringify(keep)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  return `${location.origin}${location.pathname}#backtest?s=${b64}`;
}

export function initBacktest(container) {
  root = container;
  st = store('ss.bt') || null;
  if (!st || !st.portfolios) st = exampleState();
  const shared = fromShareLink();
  if (shared) { st = { ...defaultBtState(), ...shared, meta: { said: ['assets', 'period', 'rebalance'], defaulted: [] } }; }
  root.innerHTML = `
    <div class="ask">
      <h1 class="ask-title">무엇을 시험해 볼까요?</h1>
      <div class="ask-box">
        <textarea id="askInput" class="input" rows="1" placeholder="${word('예: 최근 3년간 시총 1~3위 미국 주식을 매달 말일 리밸런싱하면?')}" aria-label="조건을 말로 쓰기"></textarea>
        <button class="btn primary" id="askBtn" type="button">해석하기</button>
      </div>
      <div class="chips scroll" id="askChips">${EXAMPLES.map((e) => `<button class="chip" type="button" data-ex="${esc(e)}">${esc(lab ? word(e) : e.length > 26 ? e.slice(0, 25) + '…' : e)}</button>`).join('')}</div>
      <div class="sentence" id="sentence"></div>
      <div id="sentenceNotes"></div>
    </div>
    <div class="bt-layout">
      <aside class="surface bt-input" id="btInput" aria-label="포트폴리오와 조건"></aside>
      <div class="surface result" id="btResult"></div>
    </div>`;
  if (lab?.root) root = lab.root; // 새 화면은 조건과 결과를 다른 서랍에 나눠 둔다
  const ta = $('#askInput', root);
  ta.addEventListener('input', () => { ta.style.height = 'auto'; ta.style.height = `${Math.min(120, ta.scrollHeight)}px`; });
  ta.addEventListener('keydown', (e) => { if (e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); interpret(ta.value); } });
  $('#askBtn', root).onclick = () => interpret(ta.value);
  $$('#askChips .chip', root).forEach((b) => { b.onclick = () => { ta.value = b.dataset.ex; interpret(b.dataset.ex); }; });
  renderSentence();
  renderInput();
  renderEmpty();
  if (!consumePending() && (shared || lab)) run();
}

/** 화면 기본값(엔진 기본값과 다름): 거래비용 0.1%, 밴드 월말 점검 — 설정에서 바꿀 수 있음 */
function applyUiDefaults(state, report = null) {
  const cfg = settings();
  const said = report?.said || state.meta?.said || [];
  if (!said.includes('fee') && !report?.patch) { state.feeBp = cfg.feeBp ?? 10; if (state.meta && !state.meta.defaulted.includes('fee')) state.meta.defaulted.push('fee'); }
  state.portfolios.forEach((p) => { p.band = { ...(p.band || {}), daily: p.band?.daily ?? cfg.bandDaily ?? false }; });
}

function exampleState() {
  const s = defaultBtState();
  s.portfolios[0] = { ...newPortfolio('나스닥100 60 + 배당 40'), assets: [{ key: 'QQQ', w: 60 }, { key: 'SCHD', w: 40 }] };
  s.currency = settings().currency; s.initial = s.currency === 'USD' ? 10000 : 10000000; s.benchmark = 'SPY'; s.benchmarks = ['SPY'];
  s.meta = { said: [], defaulted: ['fee'] };
  applyUiDefaults(s);
  return s;
}
function save() { store('ss.bt', st); }
function markStale() {
  save();
  if (last && !stale) { stale = true; const r = $('#btResult', root); r.classList.add('stale'); r.prepend(el(`<div class="stale-bar">조건이 바뀌었어요. 아래 결과는 이전 조건 기준이에요. <button class="btn small" type="button" id="rerun">다시 실행</button></div>`)); $('#rerun', root).onclick = run; }
  renderSentence();
}

// ------------------------------------------------------------------ 자연어
async function interpret(text, { useAI = false, local = null } = {}) {
  if (!text.trim()) return;
  let out;
  if (useAI) {
    const b = $('#askBtn', root); const t0 = b.textContent; b.disabled = true; b.textContent = 'Claude가 해석 중…';
    try { out = await aiParse(text, st); } catch (e) { toast(`Claude 해석 실패: ${e.message}${local ? ' · 기본 해석기로 계산할게요' : ''}`); if (!local) return; out = local; } finally { b.disabled = false; b.textContent = t0; }
  } else {
    out = parseCommand(text, last ? st : null);
    // 규칙 해석기가 놓친 말이 있고 키가 있으면 Claude에게 자동으로 맡김
    if (hasKey() && ((out.report.ignored || []).length || (out.report.empty && !out.report.patch))) return interpret(text, { useAI: true, local: out });
  }
  const { state, report } = out;
  if (report.empty && !report.patch) {
    showNotes(report, text);
    return;
  }
  if (state.source === 'assets') {
    window.dispatchEvent(new CustomEvent('assets:request-strategy', { detail: { cb: (assets) => { if (assets?.length) { state.portfolios[0].assets = assets; state.portfolios[0].name = '내 포트폴리오'; state.portfolios[0].rebalance = 'band'; state.portfolios[0].band = { abs: settings().bandAbs, rel: 0, cap: settings().capProduct }; } } } }));
  }
  const prev = structuredClone(st);
  const undo = { label: '되돌리기', fn: () => { st = prev; active = Math.min(active, st.portfolios.length - 1); save(); renderSentence(); renderInput(); if (last) run(); } };
  // 포트폴리오가 둘 이상이면: 문장은 지금 편집 중인 탭에만 넣고, 다른 포트폴리오와 조건은 그대로 둔다
  if (!report.patch && !state.source && prev.portfolios.length > 1) {
    const fresh = structuredClone(state);
    const m = mergeIntoActive(prev, state, report);
    st = m.next; active = m.slot;
    applyUiDefaults(st, { ...report, said: st.meta.said });
    save(); renderSentence(); renderInput();
    showNotes({ ...report, defaulted: [] }, text);
    const names = m.slots.map((i) => `P${i + 1}`).join('·');
    addNote(`${names}에만 넣었어요. 다른 포트폴리오와 기간·금액 같은 조건은 그대로예요(문장에서 말한 조건만 바꿔요).${m.dropped ? ` 포트폴리오는 3개까지라 ${m.dropped}개는 넣지 못했어요.` : ''}`, '이 문장으로 전부 새로 만들기', () => { st = fresh; if (!st.meta) st.meta = { said: report.said, defaulted: report.defaulted }; applyUiDefaults(st, report); active = 0; save(); renderSentence(); renderInput(); $('#sentenceNotes', root).innerHTML = ''; run(); });
    toast(`${names}에 넣었어요. 다른 포트폴리오는 그대로예요.`, undo);
    if (!report.empty) run();
    return;
  }
  st = state;
  if (!st.meta) st.meta = { said: report.said, defaulted: report.defaulted };
  applyUiDefaults(st, report);
  active = 0;
  save();
  renderSentence();
  renderInput();
  showNotes(report, text);
  if (report.patch) toast('말한 부분만 바꿨어요.', undo);
  // 포트폴리오가 하나였고 결과가 있었으면: 방금 것을 남겨 두고 나란히 비교할 수 있게
  const was = prev.portfolios[0];
  if (!report.patch && !state.source && last && prev.portfolios.length === 1 && st.portfolios.length < 3 && JSON.stringify(pfCore(was)) !== JSON.stringify(pfCore(st.portfolios[0]))) {
    addNote(`앞의 포트폴리오(${pfText(was).slice(0, 40)})를 이 문장으로 바꿨어요.`, '앞의 것도 남겨서 같이 비교', () => {
      const keep = { ...structuredClone(was), off: false };
      st.portfolios = [keep, ...st.portfolios].slice(0, 3);
      st.portfolios.forEach((p, i) => { if (/^포트폴리오 \d+$/.test(p.name)) p.name = `포트폴리오 ${i + 1}`; });
      active = 1; save(); renderSentence(); renderInput(); $('#sentenceNotes', root).innerHTML = ''; run();
    });
  }
  if (!report.empty) run();
}

const pfCore = (p) => ({ kind: p.kind, assets: p.kind === 'static' ? p.assets : null, rank: p.kind === 'rank' ? p.rank : null });
/** 해석 결과를 지금 편집 중인 포트폴리오 자리에 넣는다. 전역 조건은 문장에서 말한 것만 바꾼다. */
function mergeIntoActive(prev, parsed, report) {
  const said = report.said || [], defaulted = report.defaulted || [];
  const next = structuredClone(prev);
  const slot = Math.min(Math.max(0, active), next.portfolios.length - 1);
  const old = next.portfolios[slot];
  const incoming = parsed.portfolios.map((p, j) => {
    const q = { ...structuredClone(p), off: false };
    if (!said.includes('rebalance')) {
      q.rebalance = old.rebalance; q.band = structuredClone(old.band || q.band);
      if (old.rebMonth) q.rebMonth = old.rebMonth; else delete q.rebMonth;
      if (q.kind === 'rank' && ['band', 'none'].includes(q.rebalance)) q.rebalance = 'M';
      if (q.kind === 'static' && q.assets.length === 1) q.rebalance = 'none';
    }
    if (!said.includes('timing')) q.timing = old.timing ? structuredClone(old.timing) : null;
    if (/^포트폴리오 \d+$/.test(q.name)) q.name = `포트폴리오 ${slot + j + 1}`;
    return q;
  });
  next.portfolios.splice(slot, 1, incoming[0]);
  const slots = [slot];
  let dropped = 0;
  for (const q of incoming.slice(1)) { if (next.portfolios.length < 3) { next.portfolios.push(q); slots.push(next.portfolios.length - 1); } else dropped++; }
  next.portfolios.forEach((p, i) => { if (/^포트폴리오 \d+$/.test(p.name)) p.name = `포트폴리오 ${i + 1}`; });
  if (said.includes('period')) next.period = parsed.period;
  const curSaid = Array.isArray(report.defaulted) && !defaulted.includes('currency') && !report.ai;
  if (said.includes('initial')) { next.initial = parsed.initial; next.currency = parsed.currency; }
  else if (curSaid && parsed.currency !== next.currency) { next.currency = parsed.currency; next.initial = parsed.initial; }
  if (said.includes('flow')) next.flow = parsed.flow;
  if (said.includes('reinvest')) next.reinvest = parsed.reinvest;
  if (said.includes('fee')) next.feeBp = parsed.feeBp;
  if (said.includes('benchmark')) {
    const add = parsed.benchmarks?.length ? parsed.benchmarks : (parsed.benchmark ? [parsed.benchmark] : []);
    next.benchmarks = [...new Set([...benchList(prev), ...add])].slice(0, MAX_COMPARE);
    next.benchmark = next.benchmarks.find((x) => !String(x).startsWith('hist:')) || null;
  }
  const pm = prev.meta || { said: [], defaulted: [] };
  next.meta = { said: [...new Set([...(pm.said || []), ...said])], defaulted: (pm.defaulted || []).filter((x) => !said.includes(x)) };
  return { next, slot, slots, dropped };
}
function addNote(msg, btnLabel, fn) {
  const box = $('#sentenceNotes', root);
  if (!box) return;
  const n = el(`<div class="sentence-note info">${esc(msg)} ${btnLabel ? `<button class="btn small" type="button">${esc(btnLabel)}</button>` : ''}</div>`);
  if (btnLabel) $('button', n).onclick = fn;
  box.prepend(n);
}

function showNotes(report, text) {
  const box = $('#sentenceNotes', root);
  const items = [];
  (report.warnings || []).forEach((w) => items.push(`<div class="sentence-note">⚠ ${esc(w)}</div>`));
  const d = (report.defaulted || []).filter((x) => !x.startsWith('generic'));
  if (d.length && !report.patch) items.push(`<div class="sentence-note info">점선은 말하지 않아서 기본값으로 정한 부분이에요. 눌러서 바꿀 수 있어요.</div>`);
  if (st.period?.note) items.push(`<div class="sentence-note info">${esc(st.period.note)}</div>`);
  if (report.ai) items.push(`<div class="sentence-note info">Claude가 해석했어요. 입력한 문장만 보냈고 보유 자산은 보내지 않았어요.</div>`);
  if ((report.ignored || []).length && !report.ai) items.push(`<div class="sentence-note">‘${esc(report.ignored.slice(0, 5).join('’, ‘'))}’은 반영하지 못했어요. ${hasKey() ? '' : 'seoks.app에서 열면 이런 복잡한 문장은 Claude가 해석해요.'}</div>`);
  if (hasKey() && text && !report.ai && (report.empty || (report.warnings || []).length || (report.ignored || []).length)) items.push(`<div class="sentence-note info"><button class="btn small" type="button" id="aiRetry">Claude로 다시 해석</button> 입력한 문장만 Anthropic API로 보내요(보유 자산은 보내지 않아요).</div>`);
  box.innerHTML = items.join('');
  $('#aiRetry', box)?.addEventListener('click', () => interpret(text, { useAI: true }));
}

// ------------------------------------------------------------------ 조건 문장 바
function slot(name, text, cls = '') {
  const said = st.meta?.said || [], def = st.meta?.defaulted || [];
  const assumed = def.includes(name) || (!said.length && !def.length ? false : !said.includes(name) && ['period', 'rebalance', 'initial', 'currency', 'benchmark', 'market', 'weighting', 'topN'].includes(name) && def.includes(name));
  return `<button class="slot ${assumed ? 'assumed' : ''} ${cls}" type="button" data-slot="${name}">${esc(text)}</button>`;
}
function periodText(state = st) {
  const p = state.period || {};
  if (p.preset === 'max') return '데이터가 있는 전체 기간';
  if (p.preset) { const n = parseInt(p.preset, 10); return p.preset.endsWith('m') ? `최근 ${n}개월` : `최근 ${n}년`; }
  if (p.start && p.end) return `${p.start.replace('-', '.')} ~ ${p.end.replace('-', '.')}`;
  if (p.start) return `${p.start.replace('-', '.')}부터 지금까지`;
  return '최근 10년';
}
function pfText(pf) {
  if (pf.kind === 'rank') {
    const r = pf.rank;
    const range = r.from > 1 ? `${r.from}~${r.top}위` : r.top === 1 ? '1위' : `상위 ${r.top}개`;
    const ex = (r.excludeCats || []).map((c) => CAT_LABEL[c]).filter(Boolean);
    return `${GROUPS[r.group]}${ex.length ? `(${ex.join('·')} 제외)` : ''}${r.universe?.length ? `(${r.universe.length}개 후보)` : ''}${ffText(r)} ${METRICS[r.metric]} ${range}${r.metric === 'mom' ? `(${r.lookback}개월${r.skip ? `, 최근 ${r.skip}개월 제외` : ''})` : ''}`;
  }
  if (!pf.assets.length) return '종목을 골라 주세요';
  return pf.assets.map((a) => `${short(a.key)} ${trimNum(a.w)}`).join(' · ');
}
const trimNum = (w) => String(+(+w).toFixed(1));
const short = (k) => { const n = assetInfo(k)?.n || k; return /^[0-9A-Z]{6}$/.test(k) && /\d/.test(k) ? n : (assetInfo(k)?.m === 'US' ? k : n); };
function flowText() {
  const f = st.flow;
  if (!f || f.type === 'none') return '적립·인출 없음';
  const fq = { M: '매달', Q: '분기마다', A: '매년' }[f.freq];
  if (f.type === 'withdrawPct') return `${fq} 평가액의 ${f.pct}% 인출`;
  return `${fq} ${fmtMoney(f.amount, st.currency)} ${f.type === 'contribute' ? '적립' : '인출'}${f.growth ? `(매년 ${f.growth}% 증액)` : ''}`;
}
function renderSentence() {
  const box = $('#sentence', root);
  if (!box) return;
  const inc = st.portfolios.map((pf, i) => ({ pf, i })).filter((x) => !x.pf.off);
  const pfs = inc.length ? inc.map((x) => x.pf) : st.portfolios;
  const pfPart = (inc.length ? inc : st.portfolios.map((pf, i) => ({ pf, i }))).map(({ pf, i }) => `${st.portfolios.length > 1 ? `<span class="faint">P${i + 1}</span> ` : ''}${slot(pf.kind === 'rank' ? 'rank' : 'assets', pfText(pf), `pf-${i}`)}`).join(pfs.length > 1 ? ' 와 ' : '');
  const pf0 = pfs[0];
  const weighting = pf0.kind === 'rank' ? ` 종목을 ${slot('weighting', { equal: '같은 비중', mcap: '시총 비중', invvol: '변동성 반비례 비중', rev: '매출 비례 비중' }[pf0.rank.weighting])}으로 담고` : '을 담고';
  const reb = pfs.length > 1 && new Set(pfs.map((p) => p.rebalance)).size > 1 ? '포트폴리오별로' : rebText(pf0);
  const tmPf = pfs.find((p) => p.timing?.kind);
  const bl = benchList();
  box.innerHTML = `${slot('period', periodText())} 동안 ${pfPart}${weighting} ${reb === '안 함' ? `${slot('rebalance', word('리밸런싱 없이'))} 두기` : `${slot('rebalance', word(reb))} ${word('리밸런싱')}`}${tmPf ? ` · ${slot('timing', word(timingText(tmPf.timing)))}` : ''} · 시작 ${slot('initial', fmtMoney(st.initial, st.currency))}${st.currency === 'USD' ? ` <span class="kr-read">${esc(krRead(st.initial, 'USD'))}</span>` : ''} · ${slot('currency', st.currency === 'KRW' ? '원화 기준' : '달러 기준')} · ${slot('flow', flowText())} · 거래비용 ${slot('fee', st.feeBp ? `${(st.feeBp / 100).toFixed(2).replace(/0$/, '')}%` : '없음')} · 비교 ${slot('benchmark', bl.length ? bl.map(benchName).join(', ') : '없음')}${st.portfolios.some((p) => p.kind === 'rank') ? ' <span class="status-pill caution" title="과거 시가총액·후보 목록이 추정이에요">추정</span>' : ''}`;
  $$('.slot', box).forEach((b) => { b.onclick = () => editSlot(b.dataset.slot, b); });
}
export function timingText(tm) {
  if (!tm?.kind) return '타이밍 없음';
  const sig = tm.signal === 'self' ? '포트폴리오' : tm.signal === 'each' ? '종목마다' : (COMPARE_PRESETS.find((x) => x[0] === tm.signal)?.[1] || assetInfo(tm.signal)?.n || tm.signal);
  const to = DEF_LABEL[tm.to] || assetInfo(tm.to)?.n || tm.to;
  const when = tm.check === 'M' ? '월말 판단' : '매일 판단';
  const subj = tm.signal === 'each' ? '종목마다' : josa(sig, '이/가');
  if (tm.kind === 'trigger') return `${subj} ${condText(tm.rule)} 리밸런싱(${when})`;
  if (tm.kind === 'scale') return `변동성 연 ${tm.targetVol}%에 맞춰 비중 조절(나머지 ${to})`;
  const buy = tm.buy || defaultBuy(tm.sell);
  return `${subj} ${condText(tm.sell)} ${josa(to, '으로/로')} 대피${buy ? `, ${condText(buy)} 복귀` : ''}(${when})`;
}
function rebText(pf) { return pf.rebalance === 'band' ? `비중이 ±${pf.band.abs || pf.band.rel}${pf.band.abs ? '%p' : '%'} 벗어날 때` : REB[pf.rebalance] + (pf.rebMonth && pf.rebalance === 'A' ? `(${pf.rebMonth}월)` : ''); }
const benchLabel = (k) => (BENCH_PRESETS.find((b) => b[0] === k)?.[1] || `${assetInfo(k)?.n || k}`);

function editSlot(name, anchor) {
  const markSaid = () => { st.meta = st.meta || { said: [], defaulted: [] }; st.meta.defaulted = (st.meta.defaulted || []).filter((x) => x !== name); if (!st.meta.said.includes(name)) st.meta.said.push(name); };
  if (['assets', 'rank', 'weighting', 'market', 'topN'].includes(name)) {
    const idx = +([...anchor.classList].find((c) => c.startsWith('pf-'))?.slice(3) || 0);
    active = idx; renderInput();
    $('#btInput', root).scrollIntoView({ behavior: 'smooth', block: 'start' });
    markSaid();
    return;
  }
  if (name === 'benchmark') { openCompare(); markSaid(); return; }
  if (name === 'timing') { const idx = st.portfolios.findIndex((p) => p.timing?.kind); openTiming(Math.max(0, idx)); markSaid(); return; }
  const forms = {
    period: () => periodForm(),
    rebalance: () => `<label class="field">리밸런싱 (모든 포트폴리오)${rebControls(st.portfolios[0], 'all')}</label>`,
    initial: () => `<label class="field">시작 금액<div class="input-unit"><input class="input num" id="f_initial" inputmode="numeric" data-money="${st.currency}" value="${st.initial}"><span>${st.currency === 'KRW' ? '원' : '$'}</span></div></label>`,
    currency: () => `<div class="field">기준 통화<div class="seg" id="f_cur"><button type="button" data-v="KRW" aria-pressed="${st.currency === 'KRW'}">원화</button><button type="button" data-v="USD" aria-pressed="${st.currency === 'USD'}">달러</button></div><p class="cap">원화 기준이면 미국 자산은 그날 환율로 바꿔 계산해요(환율 변화가 수익에 들어가요).</p></div>`,
    flow: () => flowForm(),
    benchmark: () => benchForm(),
    fee: () => `<label class="field">거래비용(편도)<div class="input-unit"><input class="input num" id="f_fee" inputmode="decimal" value="${(st.feeBp || 0) / 100}"><span>%</span></div></label><div class="chips"><button class="chip" type="button" data-feev="0">비용 0 (포트폴리오 비주얼라이저와 맞추기)</button><button class="chip" type="button" data-feev="0.1">0.1%</button><button class="chip" type="button" data-feev="0.25">0.25%</button></div><p class="cap">사고팔 때마다 거래 금액의 이 비율만큼 빠져요. 자주 갈아타는 전략일수록 영향이 커요.</p>`,
  };
  const sh = sheet(`<h3>조건 바꾸기</h3><div class="stack" id="slotForm">${forms[name]()}</div><div class="actions"><button class="btn" type="button" data-close>취소</button><button class="btn primary" type="button" data-ok>적용</button></div>`);
  wireForms(sh.root); moneyHints(sh.root);
  $$('[data-feev]', sh.root).forEach((b) => { b.onclick = () => { $('#f_fee', sh.root).value = b.dataset.feev; }; });
  $('[data-close]', sh.root).onclick = sh.close;
  $('[data-ok]', sh.root).onclick = () => { readForms(sh.root); markSaid(); sh.close(); renderSentence(); renderInput(); markStale(); };
}

// 기간(12/8 석스님 "백테스트 기간 설정도 좀 이상하고"): 빠른 고르기와 달 입력이 한꺼번에 보여 헷갈렸음 → '직접 고르기'를 눌렀을 때만 달 입력, 고른 기간은 실제 달로 늘 보여 줌
const PERIOD_PRESETS = [['1y', '1년'], ['3y', '3년'], ['5y', '5년'], ['10y', '10년'], ['20y', '20년'], ['max', '최대'], ['custom', '직접 고르기']];
const ymDot = (iso) => String(iso).slice(0, 7).replace('-', '.');
function periodRangeText(p) { const { start, end } = periodRange(p); return p?.preset === 'max' ? `종목마다 시세가 있는 처음부터 ~ ${ymDot(end)} (가장 늦게 상장한 종목에 맞춰 시작)` : `${ymDot(start)} ~ ${ymDot(end)}`; }
function periodForm() {
  const p = st.period || {};
  const custom = !p.preset && !!p.start;
  const cur = custom ? 'custom' : (p.preset || '10y');
  return `<div class="field">기간<div class="chips" id="f_preset">${PERIOD_PRESETS.map(([v, l]) => `<button class="chip" type="button" data-v="${v}" aria-pressed="${cur === v}">${l}</button>`).join('')}</div></div>
    <p class="cap" id="f_range">${esc(periodRangeText(custom ? p : { preset: cur }))}</p>
    <div class="grid2 months" id="f_months" ${custom ? '' : 'hidden'}><label class="field">시작 달<input class="input" type="month" id="f_start" value="${p.start || ''}" min="1985-02" placeholder="2016-01"></label><label class="field">끝 달(비우면 최근)<input class="input" type="month" id="f_end" value="${p.end || ''}" placeholder="비우면 최근"></label></div>`;
}
function flowForm() {
  const f = st.flow || { type: 'none', amount: 0, freq: 'M', growth: 0, pct: 4 };
  return `<label class="field">적립·인출<select class="input" id="f_ftype">${[['none', '없음'], ['contribute', '정액 적립'], ['withdraw', '정액 인출'], ['withdrawPct', '정률 인출(평가액의 %)']].map(([v, l]) => `<option value="${v}" ${f.type === v ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
    <div class="flow-more stack" ${f.type === 'none' ? 'hidden' : ''}><div class="grid2"><label class="field">금액<div class="input-unit"><input class="input num" id="f_famt" inputmode="numeric" data-money="${st.currency}" value="${f.amount || 0}"><span>${st.currency === 'KRW' ? '원' : '$'}</span></div></label>
    <label class="field">주기<select class="input" id="f_ffreq">${[['M', '매달'], ['Q', '분기마다'], ['A', '매년']].map(([v, l]) => `<option value="${v}" ${f.freq === v ? 'selected' : ''}>${l}</option>`).join('')}</select></label></div>
    <div class="grid2"><label class="field">정률 인출 %(연)<div class="input-unit"><input class="input num" id="f_fpct" inputmode="decimal" value="${f.pct ?? 4}"><span>%</span></div></label>
    <label class="field">매년 증액<div class="input-unit"><input class="input num" id="f_fgrow" inputmode="decimal" value="${f.growth || 0}"><span>%</span></div></label></div></div>`;
}
function benchForm() {
  return `<div class="field">비교 대상(벤치마크)<div class="chips" id="f_bench">${BENCH_PRESETS.map(([k, l]) => `<button class="chip" type="button" data-v="${k}" aria-pressed="${(st.benchmark || '') === k}">${l}</button>`).join('')}</div></div>
    <label class="field">직접 고르기<div class="search"><input class="input" id="f_bsearch" placeholder="이름이나 티커" autocomplete="off"><ul class="search-list" hidden></ul></div></label>
    <p class="cap">배당을 포함한 ETF로 비교해요. 지수(S&P 500 지수 등)는 배당이 빠져 있어 불리하게 보여요.</p>`;
}
function rebControls(pf, scope) {
  const b = pf.band || { abs: 5, rel: 0 };
  return word(`<div class="seg" data-reb="${scope}">${Object.entries(REB).filter(([k]) => pf.kind !== 'rank' || (k !== 'band' && k !== 'none')).map(([k, l]) => `<button type="button" data-v="${k}" aria-pressed="${pf.rebalance === k}">${l.replace(' 말', '')}</button>`).join('')}</div>
    <div class="grid3 band-fields" ${pf.rebalance === 'band' ? '' : 'hidden'} style="margin-top:8px">
      <label class="field">절대 폭<div class="input-unit"><input class="input num" data-band="abs" inputmode="decimal" value="${b.abs || ''}"><span>%p</span></div></label>
      <label class="field">상대 폭<div class="input-unit"><input class="input num" data-band="rel" inputmode="decimal" value="${b.rel || ''}"><span>%</span></div></label>
      <label class="field">상한<div class="input-unit"><input class="input num" data-band="cap" inputmode="decimal" value="${b.cap || ''}"><span>%</span></div></label>
      <label class="toggle" style="grid-column:1/-1"><input type="checkbox" data-band-daily ${b.daily ? 'checked' : ''}> 매일 종가로 점검(끄면 월말에만 점검)</label>
    </div>`);
}
function wireForms(r) {
  const ft = $('#f_ftype', r); if (ft) ft.addEventListener('change', () => { const m = ft.closest('label').nextElementSibling; if (m?.classList.contains('flow-more')) m.hidden = ft.value === 'none'; });
  $$('.seg button, .chips button[data-v]', r).forEach((b) => b.addEventListener('click', () => {
    const grp = b.parentElement;
    $$('button', grp).forEach((x) => x.setAttribute('aria-pressed', String(x === b)));
    if (grp.dataset.reb) { const bf = grp.parentElement.querySelector('.band-fields'); if (bf) bf.hidden = b.dataset.v !== 'band'; }
    if (grp.id === 'f_preset') {
      const c = b.dataset.v === 'custom', m = $('#f_months', r), rg = $('#f_range', r);
      if (m) m.hidden = !c;
      if (!c) { $('#f_start', r).value = ''; $('#f_end', r).value = ''; if (rg) rg.textContent = periodRangeText({ preset: b.dataset.v }); }
      else { const { start, end } = periodRange(); if (!$('#f_start', r).value) $('#f_start', r).value = String(start).slice(0, 7); if (rg) rg.textContent = '시작 달·끝 달을 고르세요(끝 달을 비우면 최근까지).'; void end; }
    }
  }));
  const bs = $('#f_bsearch', r);
  if (bs) attachSearch(bs, (it) => { st.benchmark = it.k; $$('#f_bench button', r).forEach((x) => x.setAttribute('aria-pressed', 'false')); bs.value = it.n; bs.dataset.key = it.k; });
}
function readForms(r) {
  const pressed = (sel) => $(`${sel} button[aria-pressed="true"]`, r)?.dataset.v;
  if ($('#f_preset', r)) {
    const s = $('#f_start', r).value, e = $('#f_end', r).value, pv = pressed('#f_preset');
    st.period = pv === 'custom' && s ? { preset: null, start: s, end: e || null } : { preset: pv && pv !== 'custom' ? pv : '10y', start: null, end: null };
  }
  const reb = $('[data-reb="all"]', r);
  if (reb) {
    const v = pressed('[data-reb="all"]');
    const band = {}; $$('[data-band]', r).forEach((x) => { band[x.dataset.band] = +x.value || 0; }); band.daily = !!$('[data-band-daily]', r)?.checked;
    st.portfolios.forEach((p) => { if (p.kind === 'rank' && (v === 'band' || v === 'none')) return; p.rebalance = v; if (v === 'band') p.band = band; });
  }
  if ($('#f_initial', r)) st.initial = +$('#f_initial', r).value.replace(/[^\d.]/g, '') || st.initial;
  if ($('#f_cur', r)) { const c = pressed('#f_cur'); if (c && c !== st.currency) { st.currency = c; } }
  if ($('#f_ftype', r)) st.flow = { type: $('#f_ftype', r).value, amount: +$('#f_famt', r).value.replace(/[^\d.]/g, '') || 0, freq: $('#f_ffreq', r).value, pct: +$('#f_fpct', r).value || 4, growth: +$('#f_fgrow', r).value || 0 };
  if ($('#f_fee', r)) st.feeBp = Math.round((+$('#f_fee', r).value || 0) * 100);
  if ($('#f_bench', r)) { const v = pressed('#f_bench'); const bs = $('#f_bsearch', r); st.benchmark = bs?.dataset.key || (v ?? st.benchmark) || null; if (v === '') st.benchmark = null; }
}

// ------------------------------------------------------------------ 비교 대상(여러 개): 지수·종목·지난 백테스트
function openCompare() {
  let sel = benchList();
  const pfOn = st.portfolios.map((p) => !p.off);
  const hist = histList();
  const togglePf = (i) => { if (pfOn[i] && pfOn.filter(Boolean).length === 1) { toast('포트폴리오는 하나 이상 남겨야 해요.'); return; } pfOn[i] = !pfOn[i]; };
  const draw = (sh) => {
    const pfChips = st.portfolios.map((p, i) => (pfOn[i] ? `<span class="cmp-chip pf"><i style="background:${seriesColor(i)}"></i>P${i + 1} ${esc(pfLabel(p))}${st.portfolios.length > 1 ? `<button type="button" data-rmpf="${i}" aria-label="비교에서 빼기">×</button>` : ''}</span>` : '')).join('');
    $('#cmpSel', sh.root).innerHTML = pfChips + (sel.length ? sel.map((b, i) => `<span class="cmp-chip"><i style="background:${compareColor(i)}"></i>${esc(benchName(b))}<button type="button" data-rm="${i}" aria-label="빼기">×</button></span>`).join('') : '<span class="cap">아래에서 지수·종목·지난 실행을 더할 수 있어요(최대 6개).</span>');
    $$('#cmpSel [data-rm]', sh.root).forEach((b) => { b.onclick = () => { sel.splice(+b.dataset.rm, 1); draw(sh); }; });
    $$('#cmpSel [data-rmpf]', sh.root).forEach((b) => { b.onclick = () => { togglePf(+b.dataset.rmpf); draw(sh); }; });
    $$('[data-add]', sh.root).forEach((b) => b.setAttribute('aria-pressed', String(sel.includes(b.dataset.add))));
    $$('[data-pf]', sh.root).forEach((b) => b.setAttribute('aria-pressed', String(pfOn[+b.dataset.pf])));
  };
  const apply = () => { st.portfolios.forEach((p, i) => { p.off = !pfOn[i]; }); setBenchList(sel); };
  const sh = sheet(`<h3>무엇과 비교할까요?</h3>
    <div class="cmp-sel" id="cmpSel"></div>
    <div class="section-title" style="margin-top:14px">내 포트폴리오</div>
    <div class="chips" id="cmpPf">${st.portfolios.map((p, i) => `<button class="chip pf-chip" type="button" data-pf="${i}"><i style="background:${seriesColor(i)}"></i>P${i + 1} · ${esc(pfLabel(p))}</button>`).join('')}${st.portfolios.length < 3 ? '<button class="chip" type="button" id="cmpNewPf">+ 새 포트폴리오 만들어 비교</button>' : ''}</div>
    <p class="cap">켜 둔 포트폴리오끼리 같은 기간·금액으로 나란히 비교해요. 포트폴리오는 3개까지예요.</p>
    <div class="seg" id="cmpTabs" style="margin:12px 0"><button type="button" data-t="idx" aria-pressed="true">지수·대표 ETF</button><button type="button" data-t="asset" aria-pressed="false">종목 검색</button><button type="button" data-t="hist" aria-pressed="false">지난 백테스트 ${hist.length ? `(${hist.length})` : ''}</button></div>
    <div data-p="idx"><div class="chips">${COMPARE_PRESETS.filter(([k]) => assetInfo(k)).map(([k, l]) => `<button class="chip" type="button" data-add="${k}">${esc(l)}</button>`).join('')}</div><p class="cap">배당을 포함한 ETF로 비교해요(지수 자체는 배당이 빠져 불리하게 보여요).</p></div>
    <div data-p="asset" hidden><div class="search"><input class="input" id="cmpSearch" placeholder="이름·티커·종목코드 (예: 애플, NVDA, 삼성전자)" autocomplete="off"><ul class="search-list" hidden></ul></div><p class="cap">개별 종목을 100% 들고 있었을 때와 비교해요.</p></div>
    <div data-p="hist" hidden>${hist.length ? `<div class="hist-pick">${hist.map((h) => `<button class="hist-row" type="button" data-add="hist:${h.id}"><b>${esc(h.short)}</b><span>${fmtPct(h.sum.cagr)} · 최대 낙폭 ${fmtPct(h.sum.mdd)} · ${esc(new Date(h.at).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }))}</span></button>`).join('')}</div><p class="cap">지난 실행의 규칙을 지금 기간에 맞춰 다시 계산해 비교해요.</p>` : '<p class="cap">아직 지난 실행이 없어요. 백테스트를 실행하면 최근 10개가 남아요.</p>'}</div>
    <div class="actions"><button class="btn" type="button" data-close>취소</button><button class="btn primary" type="button" data-ok>적용</button></div>`, { wide: true });
  $$('#cmpTabs button', sh.root).forEach((b) => { b.onclick = () => { $$('#cmpTabs button', sh.root).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); $$('[data-p]', sh.root).forEach((p) => { p.hidden = p.dataset.p !== b.dataset.t; }); }; });
  $$('[data-pf]', sh.root).forEach((b) => { b.onclick = () => { togglePf(+b.dataset.pf); draw(sh); }; });
  $('#cmpNewPf', sh.root)?.addEventListener('click', () => { apply(); sh.close(); addPortfolio(); toast(`P${st.portfolios.length}를 만들었어요. 위 칸에 문장으로 쓰거나 왼쪽에서 종목을 고르세요. 다른 포트폴리오는 그대로 남아요.`); const ta = $('#askInput', root); ta?.scrollIntoView({ behavior: 'smooth', block: 'center' }); ta?.focus(); });
  $$('[data-add]', sh.root).forEach((b) => { b.onclick = () => { const k = b.dataset.add; const i = sel.indexOf(k); if (i >= 0) sel.splice(i, 1); else if (sel.length < MAX_COMPARE) { sel.push(k); if (sel.length === 5) toast('선이 많으면 구분이 어려워요. 그래프에서 선에 올리면 그 선만 진해져요.'); } else toast('비교 대상은 6개까지예요.'); draw(sh); }; });
  attachSearch($('#cmpSearch', sh.root), (it) => { if (!sel.includes(it.k) && sel.length < MAX_COMPARE) sel.push(it.k); draw(sh); });
  draw(sh);
  $('[data-close]', sh.root).onclick = sh.close;
  $('[data-ok]', sh.root).onclick = () => { apply(); sh.close(); renderSentence(); renderInput(); if (last) run(); else markStale(); };
}
const pfLabel = (p) => (/^포트폴리오 \d+$/.test(p.name) ? pfText(p).slice(0, 34) : p.name);
/** 새 포트폴리오 탭(지금 편집 중인 것을 복사) */
function addPortfolio() {
  const pf = st.portfolios[active] || st.portfolios[0];
  const p = newPortfolio(`포트폴리오 ${st.portfolios.length + 1}`);
  p.assets = structuredClone(pf.assets); p.kind = pf.kind; p.rank = structuredClone(pf.rank); p.rebalance = pf.rebalance; p.band = structuredClone(pf.band || p.band);
  st.portfolios.push(p); active = st.portfolios.length - 1;
  renderSentence(); renderInput(); markStale();
}

// ------------------------------------------------------------------ 매수·매도 타이밍 / 조건부 리밸런싱 편집
const RULE_TYPES = [['ma', '이동평균선'], ['cross', '골든·데드크로스'], ['ret', '기간 수익률(모멘텀)'], ['dd', '고점 대비 낙폭'], ['rsi', 'RSI'], ['vix', 'VIX(공포 지수)'], ['bb', '볼린저 밴드'], ['macd', 'MACD'], ['trail', '트레일링 스톱(매도만)']];
function ruleForm(id, r, allowNone = false) {
  r = r || {};
  const t = r.type || (allowNone ? '' : 'ma');
  const op = (opts) => `<select class="input" data-r="${id}" data-f="op">${opts.map(([v, l]) => `<option value="${v}" ${r.op === v ? 'selected' : ''}>${l}</option>`).join('')}</select>`;
  const num = (f, v, unit, w = 70) => `<div class="input-unit" style="width:${w + 40}px"><input class="input num" data-r="${id}" data-f="${f}" value="${v ?? ''}" inputmode="decimal"><span>${unit}</span></div>`;
  let body = '';
  if (t === 'ma') body = `${num('n', r.n ?? 10, '')}<select class="input" data-r="${id}" data-f="unit"><option value="m" ${r.unit !== 'd' ? 'selected' : ''}>개월선</option><option value="d" ${r.unit === 'd' ? 'selected' : ''}>일선</option></select>${op([['below', '아래로 내려가면'], ['above', '위로 올라가면']])}`;
  else if (t === 'cross') body = `${num('fast', r.fast ?? 50, '일')}·${num('slow', r.slow ?? 200, '일')}${op([['dead', '데드크로스(단기선이 아래)'], ['golden', '골든크로스(단기선이 위)']])}`;
  else if (t === 'ret') body = `${num('n', r.n ?? 12, '개월')} 수익률이 <select class="input" data-r="${id}" data-f="th"><option value="0" ${r.th !== 'cash' ? 'selected' : ''}>0%(마이너스)</option><option value="cash" ${r.th === 'cash' ? 'selected' : ''}>단기채 수익률</option></select>${op([['below', '보다 낮으면'], ['above', '보다 높으면']])}`;
  else if (t === 'dd') body = `고점 대비 ${num('th', r.th ?? -15, '%')}${op([['below', '이상 빠지면'], ['above', '위로 회복하면']])}`;
  else if (t === 'rsi') body = `RSI(14)가 ${num('th', r.th ?? 30, '')}${op([['below', '이하면'], ['above', '이상이면']])}`;
  else if (t === 'vix') body = `VIX가 ${num('th', r.th ?? 30, '')}${op([['above', '이상이면'], ['below', '이하면']])}`;
  else if (t === 'bb') body = `${op([['belowLower', '아래쪽 밴드를 뚫고 내려가면'], ['aboveUpper', '위쪽 밴드를 뚫고 올라가면']])}`;
  else if (t === 'macd') body = `${op([['bear', 'MACD가 시그널 아래로(하락 전환)'], ['bull', 'MACD가 시그널 위로(상승 전환)']])}`;
  else if (t === 'trail') body = `산 뒤 최고가 대비 ${num('th', r.th ?? -10, '%')} 빠지면`;
  return `<div class="rule-row" data-rule="${id}"><select class="input" data-r="${id}" data-f="type">${allowNone ? `<option value="" ${!t ? 'selected' : ''}>매도 조건의 반대(자동)</option>` : ''}${RULE_TYPES.filter(([k]) => !(id === 'buy' && k === 'trail')).map(([k, l]) => `<option value="${k}" ${t === k ? 'selected' : ''}>${l}</option>`).join('')}</select>${body}</div>`;
}
function readRule(root, id) {
  const g = (f) => $(`[data-r="${id}"][data-f="${f}"]`, root)?.value;
  const type = g('type');
  if (!type) return null;
  const n = (x) => (x === '' || x == null ? undefined : +x);
  const r = { type, op: g('op') };
  if (type === 'ma') Object.assign(r, { n: n(g('n')) || 10, unit: g('unit') || 'm' });
  if (type === 'cross') Object.assign(r, { fast: n(g('fast')) || 50, slow: n(g('slow')) || 200 });
  if (type === 'ret') Object.assign(r, { n: n(g('n')) || 12, unit: 'm', th: g('th') === 'cash' ? 'cash' : 0 });
  if (type === 'dd') Object.assign(r, { th: -Math.abs(n(g('th')) ?? 15) });
  if (type === 'rsi') Object.assign(r, { n: 14, th: n(g('th')) ?? 30 });
  if (type === 'vix') Object.assign(r, { th: n(g('th')) ?? 30 });
  if (type === 'bb') Object.assign(r, { n: 20, k: 2 });
  if (type === 'trail') Object.assign(r, { th: -Math.abs(n(g('th')) ?? 10) });
  if (!r.op) delete r.op;
  return r;
}
function openTiming(pi = active) {
  const pf = st.portfolios[pi] || st.portfolios[0];
  let tm = structuredClone(pf.timing || { kind: 'switch', signal: pf.kind === 'rank' && pf.rank.group.startsWith('KR') ? '069500' : 'SPY', sell: { type: 'ma', n: 10, unit: 'm', op: 'below' }, buy: null, to: 'BIL', check: 'M' });
  const isKR = pf.kind === 'rank' ? pf.rank.group.startsWith('KR') : pf.assets.length && pf.assets.every((a) => assetInfo(a.key)?.m === 'KR');
  const sigOpts = [['SPY', 'S&P 500(SPY)'], ['QQQ', '나스닥100(QQQ)'], ['069500', '코스피200'], ['self', '포트폴리오 자신'], ['each', '종목마다 따로'], ...pf.assets.filter((a) => !['SPY', 'QQQ', '069500'].includes(a.key)).map((a) => [a.key, assetInfo(a.key)?.n || a.key])];
  const toOpts = isKR ? [['153130', 'KODEX 단기채권'], ['148070', '국고채10년 ETF'], ['CASH', '현금(0%)']] : [['BIL', '미국 초단기채(BIL)'], ['SHY', '미국 단기채(SHY)'], ['IEF', '미국 7~10년 국채(IEF)'], ['TLT', '미국 장기채(TLT)'], ['CASH', '현금(0%)']];
  const sh = sheet(word(`<h3>매수·매도 타이밍 · 조건부 리밸런싱</h3>
    <p class="cap">${esc(pf.name)}에 적용해요. 신호는 그날 종가로 판단하고 <b>다음 거래일 종가</b>에 사고팔아요(미래 정보를 쓰지 않게).</p>
    <div class="section-title" style="margin-top:8px">많이 쓰는 규칙</div>
    <div class="preset-grid">${TIMING_PRESETS.map((p) => `<button class="preset-card" type="button" data-preset="${p.id}"><b>${esc(p.title)}</b><span>${esc(p.desc)}</span></button>`).join('')}</div>
    <div class="section-title" style="margin-top:16px">직접 정하기</div>
    <div class="seg" id="tmKind"><button type="button" data-v="switch">매도·매수 타이밍</button><button type="button" data-v="trigger">조건이면 리밸런싱</button><button type="button" data-v="scale">변동성 맞추기</button></div>
    <div id="tmBody" class="stack" style="margin-top:12px"></div>
    <div class="actions"><button class="btn ghost" type="button" id="tmOff">타이밍 끄기</button><span style="flex:1"></span><button class="btn" type="button" data-close>취소</button><button class="btn primary" type="button" data-ok>적용</button></div>`), { wide: true });
  const body = () => {
    $$('#tmKind button', sh.root).forEach((b) => b.setAttribute('aria-pressed', String(b.dataset.v === tm.kind)));
    const sel = (id, opts, v) => `<select class="input" id="${id}">${opts.map(([k, l]) => `<option value="${k}" ${v === k ? 'selected' : ''}>${esc(l)}</option>`).join('')}</select>`;
    const common = `<div class="grid2"><label class="field">신호를 볼 대상${sel('tmSig', sigOpts, tm.signal)}</label><label class="field">판단 시점${sel('tmCheck', [['M', '월말에만'], ['D', '매일 종가']], tm.check || 'M')}</label></div>`;
    let h = '';
    if (tm.kind === 'switch') h = `${common}<div class="field">이럴 때 팔고 대피${ruleForm('sell', tm.sell)}</div><div class="field">이럴 때 다시 사기${ruleForm('buy', tm.buy, true)}</div><div class="grid2"><label class="field">대피 자산${sel('tmTo', toOpts, tm.to)}</label><label class="field">처음 상태${sel('tmStart', [['in', '투자하고 시작'], ['out', '현금으로 기다리다 매수 신호에 사기']], tm.startIn === false ? 'out' : 'in')}</label></div>`;
    else if (tm.kind === 'trigger') h = `${common}<div class="field">이 조건이 되는 순간 목표 비중으로 리밸런싱${ruleForm('rule', tm.rule || { type: 'dd', th: -15, op: 'below' })}</div><label class="field">한 번 하고 나서 쉬는 기간<div class="input-unit" style="width:140px"><input class="input num" id="tmCool" value="${tm.cooldown ?? 20}"><span>거래일</span></div></label><p class="cap">정기 리밸런싱(매월·분기 등)과 함께 쓸 수 있어요. 조건이 풀렸다가 다시 참이 되면 또 리밸런싱해요.</p>`;
    else h = `<div class="grid2"><label class="field">목표 변동성(연)<div class="input-unit"><input class="input num" id="tmVol" value="${tm.targetVol ?? 15}"><span>%</span></div></label><label class="field">나머지 둘 곳${sel('tmTo', toOpts, tm.to)}</label></div><p class="cap">최근 3개월 변동성(일간 수익률의 표준편차 × √252)이 목표보다 크면 그 비율만큼만 담고 나머지는 대피 자산에 둬요. 월말마다 조정.</p>`;
    $('#tmBody', sh.root).innerHTML = word(h);
    $$('[data-f="type"]', sh.root).forEach((x) => { x.onchange = () => { read(); const id = x.dataset.r; tm[id] = x.value ? { type: x.value } : null; body(); }; });
  };
  const read = () => {
    tm.signal = $('#tmSig', sh.root)?.value || tm.signal; tm.check = $('#tmCheck', sh.root)?.value || tm.check;
    if (tm.kind === 'switch') { tm.sell = readRule(sh.root, 'sell'); tm.buy = readRule(sh.root, 'buy'); tm.to = $('#tmTo', sh.root).value; tm.startIn = $('#tmStart', sh.root).value !== 'out'; }
    if (tm.kind === 'trigger') { tm.rule = readRule(sh.root, 'rule'); tm.cooldown = +$('#tmCool', sh.root).value || 0; }
    if (tm.kind === 'scale') { tm.targetVol = +$('#tmVol', sh.root).value || 15; tm.to = $('#tmTo', sh.root).value; tm.signal = 'self'; tm.check = 'M'; }
  };
  $$('#tmKind button', sh.root).forEach((b) => { b.onclick = () => { read(); tm.kind = b.dataset.v; if (tm.kind === 'trigger' && !tm.rule) tm.rule = { type: 'dd', th: -15, op: 'below' }; if (tm.kind === 'switch' && !tm.sell) tm.sell = { type: 'ma', n: 10, unit: 'm', op: 'below' }; if (!tm.to) tm.to = isKR ? '153130' : 'BIL'; body(); }; });
  $$('[data-preset]', sh.root).forEach((b) => { b.onclick = () => { tm = structuredClone(TIMING_PRESETS.find((p) => p.id === b.dataset.preset).tm); if (isKR) { if (tm.signal === 'SPY') tm.signal = '069500'; if (['BIL', 'SHY'].includes(tm.to)) tm.to = '153130'; if (['IEF', 'TLT'].includes(tm.to)) tm.to = '148070'; } $$('[data-preset]', sh.root).forEach((x) => x.classList.toggle('on', x === b)); body(); }; });
  body();
  $('[data-close]', sh.root).onclick = sh.close;
  $('#tmOff', sh.root).onclick = () => { pf.timing = null; sh.close(); renderSentence(); renderInput(); markStale(); };
  $('[data-ok]', sh.root).onclick = () => {
    read();
    if (tm.kind === 'switch' && !tm.sell) { toast('팔 조건을 골라 주세요.'); return; }
    if ([tm.sell, tm.buy, tm.rule].some((r) => r?.type === 'vix') && !assetInfo('IDX_VIX')) toast('VIX 데이터는 다음 자동 갱신 때 들어와요. 그 전에는 VIX 조건이 동작하지 않아요.');
    pf.timing = tm; sh.close(); renderSentence(); renderInput(); markStale();
  };
}

// ------------------------------------------------------------------ 입력 패널
function renderInput() {
  const box = $('#btInput', root);
  const pf = st.portfolios[active] || st.portfolios[0];
  const wide = !lab && matchMedia('(min-width:1024px)').matches;
  const bl = benchList();
  const cond = `<div class="cond">
        ${periodForm()}
        <div class="row money-row"><label class="field" style="flex:1;min-width:150px">시작 금액<div class="input-unit"><input class="input num" id="c_initial" inputmode="numeric" data-money="${st.currency}" value="${st.initial}"><span>${st.currency === 'KRW' ? '원' : '$'}</span></div></label>
          <div class="field fx-field">기준 통화<div class="seg" id="c_cur"><button type="button" data-v="KRW" aria-pressed="${st.currency === 'KRW'}">원화</button><button type="button" data-v="USD" aria-pressed="${st.currency === 'USD'}">달러</button></div></div></div>
        ${flowForm()}
        <div class="cost-row"><label class="field">거래비용(편도)<div class="input-unit"><input class="input num" id="c_fee" inputmode="decimal" value="${(st.feeBp || 0) / 100}"><span>%</span></div></label>
          <button class="chip small" type="button" id="fee0" title="포트폴리오 비주얼라이저와 같은 조건(비용 없음)으로 맞춰요">비용 0</button>
          <label class="toggle"><input type="checkbox" id="c_reinvest" ${st.reinvest !== false ? 'checked' : ''}> 배당 재투자</label></div>
      </div>`;
  const cmp = `<div class="field"><span class="row" style="justify-content:space-between">비교 대상 <span class="cap">${bl.length}/${MAX_COMPARE}</span></span>
      <div class="cmp-sel">${st.portfolios.length > 1 ? st.portfolios.map((p, i) => (p.off ? '' : `<span class="cmp-chip pf"><i style="background:${seriesColor(i)}"></i>P${i + 1}</span>`)).join('') : ''}${bl.map((b, i) => `<span class="cmp-chip"><i style="background:${compareColor(i)}"></i>${esc(benchName(b))}<button type="button" data-rmb="${i}" aria-label="빼기">×</button></span>`).join('')}<button class="chip" type="button" id="addCmp">+ 포트폴리오·지수·종목·지난 실행</button></div></div>`;
  const rebSec = () => word(`<section class="${wide ? '' : 'bt-col '}col-reb">
        <div class="col-title">언제 사고팔까</div>
        <div class="field"><span class="row" style="justify-content:space-between">리밸런싱 <button class="help" type="button" data-help="band">?</button></span>${rebControls(pf, 'pf')}</div>
        <div class="field tm-field">타이밍 <button class="help" type="button" data-help="timing">?</button>${tmBox}</div>
      </section>`);
  const tmBox = pf.timing?.kind ?`<div class="tm-chip"><span class="tm-ic" aria-hidden="true">⏱</span><span>${esc(word(timingText(pf.timing)))}</span><button class="btn small ghost" type="button" id="editTm">바꾸기</button><button class="x-btn" type="button" id="rmTm" aria-label="타이밍 끄기">×</button></div>` : `<button class="btn small" type="button" id="editTm">+ 매수·매도 타이밍 / 조건부 리밸런싱</button>`;
  box.innerHTML = `
    <div class="bt-grid">
      <section class="bt-col col-pf">
        <div class="col-title">무엇을 담을까</div>
        <div class="pf-tabs" role="tablist">
          ${st.portfolios.map((p, i) => `<button class="pf-tab${p.off ? ' off' : ''}" role="tab" type="button" data-i="${i}" aria-selected="${i === active}"${p.off ? ' title="지금 비교에서 빠져 있어요"' : ''}><span class="dot" style="background:${seriesColor(i)}"></span>P${i + 1}</button>`).join('')}
          ${st.portfolios.length < 3 ? '<button class="pf-tab" type="button" id="addPf">+ 포트폴리오</button>' : ''}
        </div>
        ${pf.off ? '<div class="sentence-note info" style="margin:0 0 8px">이 포트폴리오는 지금 비교에서 빠져 있어요. <button class="btn small" type="button" id="pfBackIn">다시 넣기</button></div>' : ''}
        <input class="pf-name" id="pfName" value="${esc(pf.name)}" aria-label="포트폴리오 이름">
        <div class="seg" id="pfKind" style="margin-bottom:12px"><button type="button" data-v="static" aria-pressed="${pf.kind === 'static'}">직접 고르기</button><button type="button" data-v="rank" aria-pressed="${pf.kind === 'rank'}">규칙으로 고르기</button></div>
        <div id="pfEditor"></div>
        ${st.portfolios.length > 1 ? '<button class="btn ghost small" type="button" id="rmPf">이 포트폴리오 빼기</button>' : ''}
      </section>
      ${wide
        ? `<div class="bt-col col-side">${rebSec()}<section class="col-cmp"><div class="col-title">무엇과 비교할까</div>${cmp}</section></div>
           <section class="bt-col col-cond"><div class="col-title">기간과 돈</div>${cond}</section>`
        : `${rebSec()}${lab ? `<section class="bt-col"><div class="col-title">기간과 돈</div>${cond}</section>` : `<details class="more bt-col"><summary>기간·금액·적립·비용</summary>${cond}</details>`}
           <section class="bt-col col-cmp"><div class="col-title">무엇과 비교할까</div>${cmp}</section>`}
    </div>
    <div class="run-bar"><button class="btn primary big" type="button" id="runBtn">${lab ? '이 조건으로 계산하기' : '백테스트 실행'}</button><div class="progress" hidden><i></i></div></div>`;
  $('#addCmp', box).onclick = openCompare;
  $$('[data-rmb]', box).forEach((b) => { b.onclick = () => { const l = benchList(); l.splice(+b.dataset.rmb, 1); setBenchList(l); renderSentence(); renderInput(); markStale(); }; });
  $('#editTm', box).onclick = () => openTiming(active);
  $('#rmTm', box)?.addEventListener('click', () => { pf.timing = null; renderSentence(); renderInput(); markStale(); });
  moneyHints(box);
  $$('.pf-tab[data-i]', box).forEach((b) => { b.onclick = () => { active = +b.dataset.i; renderInput(); }; });
  $('#addPf', box)?.addEventListener('click', () => { addPortfolio(); toast(`P${st.portfolios.length}를 만들었어요. 위 칸에 문장으로 써도 다른 포트폴리오는 그대로 남아요.`); });
  $('#pfBackIn', box)?.addEventListener('click', () => { pf.off = false; renderSentence(); renderInput(); markStale(); });
  $('#rmPf', box)?.addEventListener('click', () => { st.portfolios.splice(active, 1); active = 0; renderInput(); markStale(); });
  $('#pfName', box).onchange = (e) => { pf.name = e.target.value || `포트폴리오 ${active + 1}`; markStale(); };
  $$('#pfKind button', box).forEach((b) => { b.onclick = () => { pf.kind = b.dataset.v; if (pf.kind === 'rank' && ['band', 'none'].includes(pf.rebalance)) pf.rebalance = 'M'; renderInput(); markStale(); }; });
  $$('[data-help]', box).forEach((b) => { b.onclick = () => helpPop(b, b.dataset.help); });
  wireForms(box);
  // 리밸런싱(이 포트폴리오)
  $$('[data-reb="pf"] button', box).forEach((b) => b.addEventListener('click', () => { pf.rebalance = b.dataset.v; markStale(); }));
  $$('[data-band]', box).forEach((x) => { x.onchange = () => { pf.band = { ...(pf.band || {}), [x.dataset.band]: +x.value || 0 }; markStale(); }; });
  $$('[data-band-daily]', box).forEach((x) => { x.onchange = () => { pf.band = { ...(pf.band || {}), daily: x.checked }; markStale(); }; });
  // 조건 세부 → 즉시 반영
  const sync = () => {
    readForms($('.cond', box));
    st.initial = +$('#c_initial', box).value.replace(/[^\d.]/g, '') || st.initial;
    const cur = $('#c_cur button[aria-pressed="true"]', box)?.dataset.v; if (cur) st.currency = cur;
    st.reinvest = $('#c_reinvest', box).checked;
    st.feeBp = Math.round((+$('#c_fee', box).value || 0) * 100);
    markStale();
  };
  $$('.cond input, .cond select', box).forEach((x) => x.addEventListener('change', sync));
  $('#fee0', box).onclick = () => { $('#c_fee', box).value = 0; st.meta = st.meta || { said: [], defaulted: [] }; st.meta.defaulted = (st.meta.defaulted || []).filter((x) => x !== 'fee'); sync(); };
  $$('.cond button', box).forEach((x) => x.addEventListener('click', () => setTimeout(sync, 0)));
  renderEditor(pf);
  $('#runBtn', box).onclick = run;
  if (isMobile() && !lab) mobileCards(box, pf, bl);
}
/** 휴대폰: 조건 네 묶음을 한 줄 요약 카드로 접고, 누른 카드만 펼침(Fable 보류 §4) */
let mOpen = null;
function mobileCards(box, pf, bl) {
  const strip = (h) => { const d = document.createElement('div'); d.innerHTML = h; return d.textContent.replace(/\s+/g, ' ').trim(); };
  const sums = {
    'col-pf': ['무엇을 담을까', `${st.portfolios.filter((p) => !p.off).length > 1 ? `P${active + 1} · ` : ''}${strip(pfText(pf))}`],
    'col-reb': ['언제 사고팔까', `${strip(rebText(pf))}${pf.timing?.kind ? ` · ${strip(timingText(pf.timing))}` : ''}`],
    'more': ['기간과 돈', `${strip(periodText())} · ${fmtMoney(st.initial, st.currency)} · ${flowText()}`],
    'col-cmp': ['무엇과 비교할까', bl.length ? bl.map(benchName).join(', ') : '없음'],
  };
  if (!mOpen) mOpen = new Set(last ? [] : ['col-pf']);
  const grid = $('.bt-grid', box);
  grid.classList.add('m-cards');
  [...grid.children].forEach((sec0) => {
    const k = Object.keys(sums).find((c) => sec0.classList.contains(c)); if (!k) return;
    const [t, sub] = sums[k];
    let sec = sec0;
    if (sec0.tagName === 'DETAILS') { // <details>는 요약 줄이 저절로 생기므로 <section>으로 바꿔 담음
      sec0.querySelector(':scope > summary')?.remove();
      sec = document.createElement('section'); sec.className = sec0.className;
      while (sec0.firstChild) sec.appendChild(sec0.firstChild);
      sec0.replaceWith(sec);
    }
    sec.querySelector(':scope > .col-title')?.remove();
    const head = document.createElement('button');
    head.type = 'button'; head.className = 'm-card-head'; head.setAttribute('aria-expanded', String(mOpen.has(k)));
    head.innerHTML = `<span class="m-card-t">${esc(t)}</span><span class="m-card-sum">${esc(sub)}</span><span class="m-card-ic" aria-hidden="true">${mOpen.has(k) ? '−' : '고치기'}</span>`;
    const body = document.createElement('div'); body.className = 'm-card-body'; body.hidden = !mOpen.has(k);
    while (sec.firstChild) body.appendChild(sec.firstChild);
    sec.append(head, body); sec.classList.add('m-card');
    head.onclick = () => { const on = !mOpen.has(k); on ? mOpen.add(k) : mOpen.delete(k); body.hidden = !on; head.setAttribute('aria-expanded', String(on)); head.querySelector('.m-card-ic').textContent = on ? '−' : '고치기'; };
  });
}

let exOpen = false; // '빼고 고르기' 펼침 상태
function renderEditor(pf) {
  const box = $('#pfEditor', root);
  if (pf.kind === 'rank') {
    const r = pf.rank;
    const fundOk = r.group === 'US_STOCK' || r.group === 'KR_STOCK';
    if (!fundOk && (isFundMetric(r.metric) || FACTORS[r.metric]?.fund)) r.metric = 'mcap';
    if (!fundOk && r.ff) delete r.ff;
    if (!fundOk && r.weighting === 'rev') r.weighting = 'equal';
    const fx = FACTORS[r.metric];
    const mdoc = metricDoc(r);
    const nEx = (r.excludeCats || []).length + (r.exclude || []).length;
    box.innerHTML = `<div class="stack">
      <div class="grid2"><label class="field">고를 곳<select class="input" id="r_group">${Object.entries(GROUPS).map(([k, l]) => `<option value="${k}" ${r.group === k ? 'selected' : ''}>${l}</option>`).join('')}</select></label>
      <label class="field">순위 기준<select class="input" id="r_metric"><optgroup label="가격으로">${Object.entries(PRICE_METRICS).map(([k, l]) => `<option value="${k}" ${r.metric === k ? 'selected' : ''}>${l}</option>`).join('')}</optgroup>
        <optgroup label="실적으로 · 높은 순(${fundOk ? (r.group === 'US_STOCK' ? '미국 공시, 2009년~' : '국내 공시, 2015년~') : 'ETF는 실적 없음'})">${Object.entries(FUND_METRICS).map(([k, v]) => `<option value="f:${k}" ${r.metric === `f:${k}` ? 'selected' : ''} ${fundOk ? '' : 'disabled'}>${v.label}</option>`).join('')}</optgroup>
        <optgroup label="팩터 · 논문에서 시장을 이긴 기준">${Object.entries(FACTORS).map(([k, v]) => `<option value="${k}" ${r.metric === k ? 'selected' : ''} ${v.fund && !fundOk ? 'disabled' : ''}>${v.label}</option>`).join('')}</optgroup></select></label></div>
      ${mdoc ? `<div class="fx-note"><b>${esc(mdoc.name)}</b>${formulaHtml(mdoc.formula, esc)}${fx?.warn ? `<span class="cap">주의: ${esc(fx.warn)}</span>` : ''}${metricDocHtml(mdoc, esc)}</div>` : ''}
      <div class="grid3"><label class="field">몇 위부터<input class="input num" id="r_from" type="number" min="1" value="${r.from || 1}"></label><label class="field">몇 위까지<input class="input num" id="r_top" type="number" min="1" max="30" value="${r.top}"></label>
      <label class="field">비중<select class="input" id="r_w"><option value="equal" ${r.weighting === 'equal' ? 'selected' : ''}>같게</option><option value="mcap" ${r.weighting === 'mcap' ? 'selected' : ''}>시총 비례</option><option value="invvol" ${r.weighting === 'invvol' ? 'selected' : ''}>변동성 반비례</option><option value="rev" ${r.weighting === 'rev' ? 'selected' : ''} ${fundOk ? '' : 'disabled'}>매출 비례</option></select></label></div>
      <div class="grid3"><label class="field" ${['mom', 'lowvol'].includes(r.metric) ? '' : 'hidden'}>살펴볼 기간<div class="input-unit"><input class="input num" id="r_lb" type="number" min="2" value="${r.lookback}"><span>개월</span></div></label>
        <label class="field" ${r.metric !== 'mom' ? 'hidden' : ''}>최근 제외<div class="input-unit"><input class="input num" id="r_skip" type="number" min="0" value="${r.skip || 0}"><span>개월</span></div></label>
        <label class="field">한 종목 최대<div class="input-unit"><input class="input num" id="r_max" value="${r.maxW || ''}"><span>%</span></div></label></div>
      <div class="field ff-row" ${fundOk ? '' : 'hidden'} title="이 조건을 넘는 종목 안에서만 골라요. 실적은 공시한 날 뒤부터만 써요.">실적 조건(선택)
        <div class="ff-inputs"><select class="input" id="r_ffk"><option value="">조건 없음</option>${Object.entries(FUND_METRICS).map(([k, v]) => `<option value="${k}" ${r.ff?.key === k ? 'selected' : ''}>${v.label}</option>`).join('')}</select>
        <div class="input-unit"><input class="input num" id="r_ffm" inputmode="decimal" value="${r.ff?.min ?? ''}" placeholder="예: 20" ${r.ff?.key ? '' : 'disabled'}><span>% 이상</span></div></div></div>
      <details class="ex-more" ${exOpen || nEx ? 'open' : ''}><summary>빼고 고르기${nEx ? ` <span class="cap">${nEx}개 빼는 중</span>` : ''}</summary>
        <div class="chips" id="r_cats">${Object.entries(CAT_LABEL).map(([k, l]) => `<button class="chip small" type="button" data-cat="${k}" aria-pressed="${(r.excludeCats || []).includes(k)}">${l} 빼기</button>`).join('')}</div>
        <input class="input" id="r_ex" value="${esc((r.exclude || []).join(', '))}" placeholder="뺄 종목(티커·코드, 쉼표로) 예: NVDA, TSLA" aria-label="빼고 고를 종목"></details></div>`;
    $('.ex-more', box).addEventListener('toggle', (e) => { exOpen = e.target.open; });
    const upd = () => {
      Object.assign(r, { group: $('#r_group', box).value, metric: $('#r_metric', box).value, from: +$('#r_from', box).value || 1, top: Math.max(+$('#r_top', box).value || 3, +$('#r_from', box).value || 1), weighting: $('#r_w', box).value, lookback: +$('#r_lb', box)?.value || 12, skip: +$('#r_skip', box)?.value || 0, maxW: +$('#r_max', box)?.value || null, exclude: $('#r_ex', box).value.split(/[,\s]+/).map((x) => x.trim().toUpperCase()).filter(Boolean) });
      const fk = $('#r_ffk', box)?.value, fm = $('#r_ffm', box)?.value.trim();
      if (fk && fm !== '' && isFinite(+fm)) r.ff = { key: fk, min: +fm }; else if (fk) r.ff = { key: fk, min: null }; else delete r.ff;
      renderSentence();
      markStale();
    };
    $$('input, select', box).forEach((x) => x.addEventListener('change', () => { upd(); if (['r_metric', 'r_group', 'r_ffk', 'r_lb', 'r_skip'].includes(x.id)) renderEditor(pf); }));
    $$('#r_cats [data-cat]', box).forEach((b) => { b.onclick = () => { const on = b.getAttribute('aria-pressed') !== 'true'; b.setAttribute('aria-pressed', String(on)); const set = new Set(r.excludeCats || []); on ? set.add(b.dataset.cat) : set.delete(b.dataset.cat); r.excludeCats = [...set]; renderSentence(); markStale(); }; });
    return;
  }
  const sum = pf.assets.reduce((t, a) => t + +a.w, 0);
  box.innerHTML = `
    <div class="search"><input class="input" id="addAsset" placeholder="종목 추가: 이름·티커·종목코드" autocomplete="off" role="combobox" aria-expanded="false" aria-autocomplete="list"><ul class="search-list" role="listbox" hidden></ul></div>
    <div class="asset-rows">${pf.assets.map((a, i) => {
      const it = assetInfo(a.key);
      return `<div class="asset-row"><div class="nm"><b>${esc(it?.n || a.key)}</b><span>${esc(a.key)} · ${it ? kindLabel(it) : '<span class="up">DB에 없음</span>'}</span></div>
        <div class="input-unit w-input"><input class="input num" data-wi="${i}" inputmode="decimal" value="${trimNum(a.w)}" aria-label="${esc(it?.n || a.key)} 비중"><span>%</span></div>
        <button class="x-btn" type="button" data-rm="${i}" aria-label="빼기">×</button>
        <div class="bar"><i style="width:${Math.min(100, a.w)}%;background:${seriesColor(active)}"></i></div></div>`;
    }).join('') || '<p class="cap">위 검색창에서 종목을 추가하세요. "애플", "QQQ", "삼성전자", "390390"처럼 써도 돼요.</p>'}</div>
    <div class="sum-line">${Math.abs(sum - 100) < 0.01 ? `<span class="ok">✓ 합계 100%</span>` : `<span class="bad">합계 ${trimNum(sum)}% · ${trimNum(Math.abs(100 - sum))}%p ${sum < 100 ? '남았어요' : '넘쳐요'}</span>`}
      <span style="flex:1"></span>${pf.assets.length > 1 ? '<button class="btn small" type="button" id="eqW">같은 비중으로</button>' : ''}${Math.abs(sum - 100) > 0.01 && sum > 0 ? '<button class="btn small" type="button" id="normW">100%로 맞추기</button>' : ''}</div>`;
  attachSearch($('#addAsset', box), (it) => { if (!pf.assets.some((a) => a.key === it.k)) { const left = Math.max(0, 100 - pf.assets.reduce((t, a) => t + +a.w, 0)); pf.assets.push({ key: it.k, w: left || 10 }); } renderEditor(pf); markStale(); $('#addAsset', root)?.focus(); }, true);
  $$('[data-wi]', box).forEach((x) => { x.onchange = () => { pf.assets[+x.dataset.wi].w = +x.value || 0; renderEditor(pf); markStale(); }; });
  $$('[data-rm]', box).forEach((x) => { x.onclick = () => { pf.assets.splice(+x.dataset.rm, 1); renderEditor(pf); markStale(); }; });
  $('#eqW', box)?.addEventListener('click', () => { pf.assets.forEach((a) => { a.w = +(100 / pf.assets.length).toFixed(2); }); renderEditor(pf); markStale(); });
  $('#normW', box)?.addEventListener('click', () => { pf.assets.forEach((a) => { a.w = +(a.w * 100 / sum).toFixed(2); }); renderEditor(pf); markStale(); });
}
export function kindLabel(it) { return it.m === 'US' ? (it.t === 'etf' ? '미국 ETF' : it.t === 'fund' ? '미국 펀드' : '미국 주식') : it.m === 'KR' ? (it.t === 'etf' ? `국내 ETF${listedNote(it)}` : `국내 주식${krStockNote(it)}`) : it.g; }
/** 국내 개별 종목: 시장(KOSPI·KOSDAQ)과 상태 — 키움 원천(it.kr)은 배당 미반영·준비 중·상장폐지 표시(O-stock-국내개별주 12/3) */
function krStockNote(it) {
  const mk = it.g === '코스닥' ? ' · KOSDAQ' : it.g === '코스피' ? ' · KOSPI' : '';
  if (!it.kr) return mk;
  const f = it.f || '';
  return mk + (/p/.test(f) ? ' · 우선주' : '') + (/s/.test(f) ? ' · 스팩' : '') + (/w/.test(f) ? ' · 관리종목' : '')
    + (it.del ? ` · ${String(it.del).replace(/(\d{4})(\d{2})(\d{2})/, '$1.$2.$3')} 상장폐지` : '') + (it.ready ? ' · 배당 미반영' : ' · 준비 중');
}
/** 국내 ETF 상장 3년 안이면 ' · 2026.10.20 상장'(시세 첫날 = 상장일, 백테스트 시작은 그 다음 달부터 자동) */
function listedNote(it) {
  const s = +it.s || 0; if (!s) return '';
  const now = new Date(); const cut = (now.getFullYear() - 3) * 10000 + (now.getMonth() + 1) * 100 + now.getDate();
  return s >= cut ? ` · ${String(s).replace(/(\d{4})(\d{2})(\d{2})/, '$1.$2.$3')} 상장` : '';
}

/** 검색 자동완성(ARIA combobox). allowRequest: DB에 없는 종목 추가 요청 링크 */
export function attachSearch(input, onPick, allowRequest = false) {
  const list = input.parentElement.querySelector('.search-list');
  let items = [], sel = -1;
  const close = () => { list.hidden = true; input.setAttribute('aria-expanded', 'false'); };
  const show = () => {
    const q = input.value.trim();
    items = q ? searchAssets(q, 10, (it) => it.m !== 'IDX' || /^IDX_/.test(it.k)) : [];
    if (!q) { close(); return; }
    const hl = (s) => { const i = s.toLowerCase().indexOf(q.toLowerCase()); return i < 0 ? esc(s) : `${esc(s.slice(0, i))}<b>${esc(s.slice(i, i + q.length))}</b>${esc(s.slice(i + q.length))}`; };
    list.innerHTML = items.map((it, i) => `<li role="option" data-i="${i}" aria-selected="${i === sel}">${hl(it.n)} <span class="faint">${esc(it.k)}</span><span class="t">${kindLabel(it)}</span></li>`).join('')
      + (allowRequest && /^[A-Za-z]{1,5}(-[AB])?$|^\d{6}$|^[0-9A-Z]{6}$/.test(q) && !items.some((x) => x.k.toUpperCase() === q.toUpperCase()) ? `<li data-req="${esc(q.toUpperCase())}">‘${esc(q.toUpperCase())}’은 아직 DB에 없어요 · <b>추가 요청</b></li>` : '')
      + (!items.length && !allowRequest ? '<li class="faint">찾는 종목이 없어요</li>' : '');
    list.hidden = false; input.setAttribute('aria-expanded', 'true');
    $$('li[data-i]', list).forEach((li) => { li.onmousedown = (e) => { e.preventDefault(); pick(+li.dataset.i); }; });
    $('li[data-req]', list)?.addEventListener('mousedown', (e) => { e.preventDefault(); requestTicker(e.currentTarget.dataset.req); close(); });
  };
  const pick = (i) => { const it = items[i]; if (!it) return; input.value = ''; close(); onPick(it); };
  input.addEventListener('input', () => { sel = -1; show(); });
  input.addEventListener('keydown', (e) => {
    if (list.hidden) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); sel = Math.min(items.length - 1, sel + 1); show(); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); sel = Math.max(0, sel - 1); show(); }
    else if (e.key === 'Enter' && !e.isComposing) { e.preventDefault(); pick(Math.max(0, sel)); }
    else if (e.key === 'Escape') close();
  });
  input.addEventListener('blur', () => setTimeout(close, 150));
}

export function requestTicker(t) {
  const url = `https://github.com/${REPO}/issues/new?title=${encodeURIComponent(`[종목 추가] ${t}`)}&body=${encodeURIComponent(`${t}\n\n(Seok's Stock 앱에서 보낸 요청이에요. 이슈를 만들면 1~3분 안에 DB에 추가되고 이 이슈에 결과가 달려요.)`)}`;
  const s = sheet(`<h3>‘${esc(t)}’ 추가 요청</h3><p>버튼을 누르면 GitHub에 요청서가 열려요. <b>[Submit new issue]</b>만 누르면 자동 수집이 이 종목을 처음부터 받아 DB에 넣고, 몇 분 뒤 앱을 새로 고치면 쓸 수 있어요.</p><p class="cap">저장소 주인 계정으로 로그인한 상태여야 처리돼요. 미국은 티커(예: PLTR), 국내는 6자리 코드(예: 005930)로 적어 주세요.</p><div class="actions"><button class="btn" type="button" data-close>닫기</button><a class="btn primary" href="${url}" target="_blank" rel="noopener">GitHub에서 요청하기</a></div>`);
  $('[data-close]', s.root).onclick = s.close;
}

export function helpPop(anchor, key) {
  const h = HELP[key]; if (!h) return;
  popover(anchor, word(`<b>${esc(h[0])}</b><p style="margin:6px 0">${esc(h[1])}</p>${h[2] ? `<p class="cap" style="margin:0">어떻게 계산했나: ${esc(h[2])}</p>` : ''}`));
}

// ------------------------------------------------------------------ 실행
function periodRange(pp) {
  const p = pp || st.period || { preset: '10y' };
  const endFromData = (() => { const u = getUniverse(); const e = u?.items.find((x) => x.k === 'SPY')?.e; const ym = e ? Math.floor(e / 100) : todayYm(); return ym >= todayYm() ? ymAdd(todayYm(), -1) : ym; })();
  let end = p.end ? parseYm(p.end) : endFromData;
  let start = null;
  if (p.preset === 'max') start = 198502;
  else if (p.preset) { const n = parseInt(p.preset, 10); start = ymAdd(end, -(p.preset.endsWith('m') ? n : n * 12) + 1); }
  else if (p.start) start = parseYm(p.start);
  else start = ymAdd(end, -119);
  return { start: ymToIso(start), end: ymToIso(end) };
}
function toEngine(pf) {
  const { start, end } = periodRange();
  const f = st.flow || { type: 'none' };
  const amount = f.type === 'contribute' ? +f.amount : f.type === 'withdraw' ? -f.amount : 0;
  return {
    name: pf.name, kind: pf.kind, assets: pf.assets.filter((a) => +a.w > 0), rank: pf.rank, start, end, rebalance: pf.rebalance, band: pf.band, rebMonth: pf.rebMonth, timing: pf.timing?.kind ? pf.timing : null,
    initial: +st.initial, flow: { type: f.type, amount, freq: f.freq || 'M', growth: +f.growth || 0, pct: +f.pct || 0 }, currency: st.currency, reinvest: st.reinvest !== false, feeBp: +st.feeBp || 0,
  };
}

async function run() {
  const btn = $('#runBtn', root), prog = $('.progress', root);
  if (!st.portfolios.some((p) => !p.off)) st.portfolios.forEach((p) => { p.off = false; });
  const inc = st.portfolios.map((p, i) => ({ p, i })).filter((x) => !x.p.off);
  for (const { p: pf } of inc) {
    if (pf.kind === 'static' && !pf.assets.some((a) => +a.w > 0)) { toast(`${pf.name}에 종목을 넣어 주세요.`); return; }
    const missing = pf.kind === 'static' ? pf.assets.filter((a) => !assetInfo(a.key)) : [];
    if (missing.length) { toast(`${missing.map((a) => a.key).join(', ')}은 아직 DB에 없어요. 검색창에서 추가 요청할 수 있어요.`); return; }
  }
  lab?.start();
  btn.disabled = true; prog.hidden = false;
  const setP = (d, t, label) => { btn.textContent = `시세 받는 중 ${d}/${t}${label ? ` · ${label}` : ''}`; prog.firstChild.style.width = `${(d / Math.max(1, t)) * 100}%`; };
  try {
    const runs = [];
    for (const { p, i } of inc) {
      const strat = toEngine(p);
      const res = await runBacktest(strat, { onProgress: (d, t) => setP(d, t, `P${i + 1}`) });
      runs.push({ i, strat, res });
    }
    btn.textContent = '계산 중…';
    // 모든 포트폴리오를 같은 기간으로 맞춤(가장 늦은 시작 ~ 가장 이른 끝)
    const s0 = Math.max(...runs.map((r) => r.res.startYm)), e0 = Math.min(...runs.map((r) => r.res.endYm));
    for (const r of runs) if (r.res.startYm !== s0 || r.res.endYm !== e0) { r.strat = { ...r.strat, start: ymToIso(s0), end: ymToIso(e0) }; r.res = await runBacktest(r.strat); }
    // 비교 대상(여러 개): 지수·종목은 100% 보유, 지난 실행은 그 규칙을 지금 기간·금액으로 다시 계산
    const benches = [];
    const bl = benchList();
    for (let bi = 0; bi < bl.length; bi++) {
      const b = bl[bi];
      let bs = null, label = benchName(b);
      if (String(b).startsWith('hist:')) {
        const h = histList().find((x) => x.id === b.slice(5));
        const hp = h?.st?.portfolios?.[0];
        if (!hp) continue;
        bs = { ...toEngine(hp), start: ymToIso(s0), end: ymToIso(e0) };
        label = `지난: ${h.short}`;
      } else if (assetInfo(b)) {
        bs = { ...toEngine({ ...newPortfolio(label), assets: [{ key: b, w: 100 }], rebalance: 'none' }), start: ymToIso(s0), end: ymToIso(e0) };
      }
      if (!bs) continue;
      btn.textContent = `비교 계산 중 ${bi + 1}/${bl.length}`;
      try { const bres = await runBacktest(bs); if (bres.startYm === s0) benches.push({ key: b, label, strat: bs, res: bres, m: computeMetrics(bres, null, 0), color: compareColor(bi) }); else benches.push({ key: b, label, skipped: `${label}은 ${fmtYm(bres.startYm)}부터라 기간이 맞지 않아 뺐어요.` }); } catch (e) { console.warn(e); }
    }
    const okB = benches.filter((x) => x.res);
    const bench = okB[0] || null;
    runs.forEach((r) => { r.m = computeMetrics(r.res, bench?.res || null, 0); });
    last = { runs, bench, benches: okB, skipped: benches.filter((x) => x.skipped).map((x) => x.skipped), st: structuredClone(st) };
    stale = false;
    pushHistory(runs[0]);
    if (lab) lab.done(); else renderResults();
    announce(`백테스트 완료. 연 ${fmtPct(runs[0].m.cagr)}, 최대 낙폭 ${fmtPct(runs[0].m.mdd)}`);
    if (isMobile() && !lab) { mOpen = new Set(); renderInput(); $('#btResult', root).scrollIntoView({ behavior: 'smooth' }); }
  } catch (e) {
    console.error(e);
    toast(e.message || '계산하지 못했어요.');
    lab?.fail(e.message || '계산하지 못했어요.');
  } finally {
    btn.disabled = false; btn.textContent = lab ? '이 조건으로 계산하기' : '다시 실행'; prog.hidden = true;
  }
}
function shortTitle(state = st) {
  const pfs = state.portfolios.filter((p) => !p.off).length ? state.portfolios.filter((p) => !p.off) : state.portfolios;
  const t = pfs.map((p) => (p.kind === 'rank' ? `${GROUPS[p.rank.group]} ${METRICS[p.rank.metric]} ${p.rank.from > 1 ? `${p.rank.from}~` : '상위 '}${p.rank.top}` : p.assets.slice(0, 3).map((a) => `${short(a.key)} ${trimNum(a.w)}`).join('·') + (p.assets.length > 3 ? '…' : ''))).join(' vs ');
  const tm = pfs.some((p) => p.timing?.kind) ? ' +타이밍' : '';
  return `${t}${tm} · ${periodText(state)}`.slice(0, 80);
}
function pushHistory(r0) {
  const keep = structuredClone({ period: st.period, currency: st.currency, initial: st.initial, flow: st.flow, reinvest: st.reinvest, feeBp: st.feeBp, benchmarks: benchList().filter((b) => !String(b).startsWith('hist:')), portfolios: st.portfolios });
  const sig = JSON.stringify({ ...keep, benchmarks: null });
  let list = histList().filter((h) => h.sig !== sig);
  list.unshift({ id: Date.now().toString(36), at: Date.now(), short: shortTitle(), sig, st: keep, sum: { cagr: r0.m.cagr, mdd: r0.m.mdd, final: r0.m.final, total: r0.m.totalReturn, cur: st.currency, start: r0.m.start, end: r0.m.end } });
  list = list.slice(0, MAX_HISTORY);
  store('ss.btHistory', list);
}
function historyStrip() {
  const list = histList();
  if (list.length < 2) return '';
  return `<div class="hist-strip" aria-label="최근 실행"><span class="hs-title">최근 실행</span>${list.map((h, i) => `<div class="hs-card${i === 0 ? ' cur' : ''}"><button type="button" class="hs-main" data-hload="${h.id}" title="이 조건으로 다시 열기"><b>${esc(h.short)}</b><span><em class="${dirClass(h.sum.cagr)}">${fmtPct(h.sum.cagr)}</em> · 낙폭 ${fmtPct(h.sum.mdd)}</span><small>${esc(new Date(h.at).toLocaleString('ko-KR', { month: 'numeric', day: 'numeric', hour: '2-digit', minute: '2-digit' }))}</small></button>${i === 0 ? '<span class="hs-now">지금</span>' : `<button type="button" class="hs-cmp" data-hcmp="${h.id}" title="지금 결과와 겹쳐 비교">+ 비교</button>`}</div>`).join('')}</div>`;
}
function wireHistory(R) {
  $$('[data-hload]', R).forEach((b) => { b.onclick = () => { const h = histList().find((x) => x.id === b.dataset.hload); if (!h) return; st = { ...defaultBtState(), ...structuredClone(h.st), meta: { said: ['assets', 'period', 'rebalance'], defaulted: [] } }; active = 0; save(); renderSentence(); renderInput(); run(); }; });
  $$('[data-hcmp]', R).forEach((b) => { b.onclick = () => { const l = benchList(); const k = `hist:${b.dataset.hcmp}`; if (!l.includes(k)) { if (l.length >= MAX_COMPARE) { toast('비교 대상은 6개까지예요.'); return; } l.push(k); setBenchList(l); renderSentence(); renderInput(); run(); } }; });
}

export function loadStrategyAndRun(state) { st = { ...defaultBtState(), ...state, meta: { said: ['assets', 'rebalance', 'period'].concat(state.portfolios?.some((p) => p.timing) ? ['timing'] : []), defaulted: [] } }; if (state.benchmarks) setBenchList(state.benchmarks); active = 0; save(); renderSentence(); renderInput(); run(); }

// ------------------------------------------------------------------ 결과
function renderEmpty() {
  $('#btResult', root).innerHTML = `<div class="empty"><p>위에 조건을 말로 쓰거나, 왼쪽에서 종목을 고른 뒤 실행하세요.</p>
    <button class="btn primary" type="button" id="exRun">예시로 바로 보기</button><p class="cap" style="margin-top:10px">나스닥100 60% + 미국 배당 40%, 최근 10년, S&P 500과 비교</p></div>`;
  $('#exRun', root).onclick = () => { st = exampleState(); st.meta = { said: [], defaulted: [] }; active = 0; renderSentence(); renderInput(); run(); };
}

const money = (v) => fmtMoney(v, last.st.currency);
/** 수익률에 ▲▼(색 없이도 방향이 보이게): ▲ 12.3% / ▼ 4.5% */
const pa = (v, d = 1) => (v == null || !isFinite(v) ? '–' : `<span class="${dirClass(v)} arw">${arrow(v)}${v ? ' ' : ''}${fmtPct(Math.abs(v), d)}</span>`);
const ppa = (v, d = 1) => (v == null || !isFinite(v) ? '–' : `<span class="${dirClass(v)} arw">${arrow(v)}${v ? ' ' : ''}${fmtPp(Math.abs(v), d).replace(/^\+/, '')}</span>`);
const label = (k) => (k === 'CASH' ? '현금' : assetInfo(k)?.n || k);

function renderResults() {
  const { runs, bench } = last;
  const R = $('#btResult', root);
  R.classList.remove('stale');
  const r0 = runs[0], m0 = r0.m;
  const kpi = (lb, help, val, cmp, others = '') => `<div class="kpi"><div class="lb">${lb}${help ? ` <button class="help" type="button" data-help="${help}">?</button>` : ''}</div><div class="v">${val}</div><div class="cmp">${cmp}</div>${others}</div>`;
  const more = (fn) => (runs.length > 1 ? `<div class="more">${runs.slice(1).map((r) => `<span><i style="background:${seriesColor(r.i)}"></i>${fn(r.m)}</span>`).join('')}</div>` : '');
  const notes = [...new Set([...runs.flatMap((r) => r.res.notes), ...(last.skipped || [])])];
  const finalRead = last.st.currency === 'USD' ? krReadUSD(m0.final, assetInfo('FX_USDKRW')?.p) : '';
  R.innerHTML = `
    ${historyStrip()}
    <div class="result-head"><p class="result-title">${esc($('#sentence', root)?.innerText || '')}</p>${notes.length ? `<ul class="notes">${notes.map((n) => `<li>${esc(n)}</li>`).join('')}</ul>` : ''}</div>
    ${altCmpHtml()}
    <div class="kpis">
      ${kpi('연환산 수익률(CAGR)', 'cagr', pa(m0.cagr), bench ? `${esc(shortBench(bench.key))} ${fmtPct(bench.m.cagr)}` : fmtSpan(m0.months), more((m) => fmtPct(m.cagr)))}
      ${kpi('최종 금액', 'final', money(m0.final), `${finalRead ? `<span class="kr-read">${esc(finalRead)}</span><br>` : ''}누적 ${pa(m0.totalReturn)}`, more((m) => fmtMoneyShort(m.final, last.st.currency)))}
      ${kpi('최대 낙폭', 'mdd', fmtPct(m0.mdd), bench ? `${esc(shortBench(bench.key))} ${fmtPct(bench.m.mdd)}` : fmtYm(m0.mddAt), more((m) => fmtPct(m.mdd)))}
      ${kpi('변동성', 'vol', fmtPct(m0.vol), bench ? `${esc(shortBench(bench.key))} ${fmtPct(bench.m.vol)}` : '연 기준', more((m) => fmtPct(m.vol)))}
      ${kpi('샤프 지수', 'sharpe', fmtNum(m0.sharpe), bench ? `${esc(shortBench(bench.key))} ${fmtNum(bench.m.sharpe)}` : '', more((m) => fmtNum(m.sharpe)))}
      ${kpi('벤치마크 대비', 'excess', bench ? ppa(m0.excessCagr) : '–', bench ? `베타 ${fmtNum(m0.beta)}` : '비교 대상 없음', bench ? more((m) => fmtPp(m.excessCagr)) : '')}
    </div>
    <div class="row" style="padding:8px 16px 0;justify-content:space-between">${runs.some((r) => r.strat.kind === 'rank') ? '<span class="cap"><span class="status-pill caution">추정</span> 지금 DB에 있는 종목 안에서만 순위를 매겨요. 과거에 컸다가 사라진 종목이 빠져 있어 실제보다 좋게 나올 수 있어요.</span>' : '<span></span>'}
      <div class="seg" id="resCur"><button type="button" data-v="KRW" aria-pressed="${last.st.currency === 'KRW'}">원화로 보기</button><button type="button" data-v="USD" aria-pressed="${last.st.currency === 'USD'}">달러로 보기</button></div></div>
    <div class="story">${story(r0, bench, money, label).map((s) => `<p style="margin:0 0 6px">${s}</p>`).join('')}</div>
    <div class="ai-box" id="aiExplain"></div>
    <div class="chart-tools"><div class="legend" id="growthLegend"></div><span style="flex:1"></span>
      <div class="seg"><button type="button" data-scale="lin" aria-pressed="${!logScale}">선형</button><button type="button" data-scale="log" aria-pressed="${logScale}">로그</button></div>
      <button class="btn small ghost" type="button" id="growthTbl">표로 보기</button></div>
    <div class="tm-legend" id="tmLegend"></div>
    <div class="readout" id="growthReadout"></div>
    <div class="chart-box"><div class="chart" id="growthChart" role="img" aria-label="성장 곡선"></div><div class="chart" id="ddBand" style="height:90px" role="img" aria-label="낙폭 띠"></div><div id="growthTable" hidden></div></div>
    <div class="section"><div class="section-title">진단과 대안 <span class="cap">문제를 짚고, 지금 전략을 조금씩 바꾼 후보를 같은 기간으로 다시 계산해 목표별로 가장 나은 것을 골라요</span></div><div class="cards" id="diagCards"><p class="cap">계산 중…</p></div><div id="alt4"></div>
      <div class="row" style="margin-top:16px"><button class="btn" type="button" id="toPlan">노후 계획에 수익률 보내기</button><button class="btn ghost" type="button" id="share">링크 복사</button><button class="btn ghost" type="button" id="csv">CSV 내보내기</button></div></div>
    <nav class="subtabs" role="tablist" id="subtabs"></nav>
    <div class="subpanel" id="subpanel"></div>`;
  $$('[data-help]', R).forEach((b) => { b.onclick = () => helpPop(b, b.dataset.help); });
  altPlot.clear();
  drawGrowth();
  $$('[data-scale]', R).forEach((b) => { b.onclick = () => { logScale = b.dataset.scale === 'log'; $$('[data-scale]', R).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); drawGrowth(); }; });
  $$('#resCur button', R).forEach((b) => { b.onclick = () => { if (b.dataset.v === st.currency) return; const k = st.currency === 'KRW' ? 1 : 1; void k; const fx = assetInfo('FX_USDKRW')?.p || 1400; st.initial = b.dataset.v === 'USD' ? Math.round(st.initial / fx) : Math.round(st.initial * fx / 10000) * 10000; if (st.flow?.amount) st.flow.amount = b.dataset.v === 'USD' ? Math.round(st.flow.amount / fx) : Math.round(st.flow.amount * fx / 10000) * 10000; st.currency = b.dataset.v; save(); renderSentence(); renderInput(); run(); }; });
  $('#toPlan', R).onclick = () => sendToPlan();
  $('#csv', R).onclick = () => exportCsv();
  $('#share', R).onclick = async () => { const url = shareLink(); try { await navigator.clipboard.writeText(url); toast('조건이 담긴 링크를 복사했어요(보유 자산은 담기지 않아요).'); } catch { prompt('이 링크를 복사하세요', url); } };
  wireHistory(R);
  wireAltCmp(R);
  renderDiagnosis();
  renderAiExplain();
  $('#growthTbl', R).onclick = (e) => { const t = $('#growthTable', R); t.hidden = !t.hidden; e.target.textContent = t.hidden ? '표로 보기' : '차트만 보기'; if (!t.hidden) t.innerHTML = growthTable(); };
  const hasRank = runs.some((r) => r.res.rankHistory || r.res.timing?.events?.length);
  const tabs = [...(hasRank ? [['holdings', '보유 변화']] : []), ['annual', '연도별'], ['monthly', '월별'], ['dd', '낙폭'], ['rolling', '롤링'], ['mc', '앞으로(몬테카를로)'], ['assets', '자산'], ['metrics', '지표'], ['data', '데이터와 가정']];
  // 대안 비교를 막 눌렀으면 보유 변화를 '나란히'로 열어 둠
  const pr = altPair();
  if (altCmp?.fresh) { altCmp.fresh = false; if (pr && pr.a.res.rankHistory?.length && pr.b.res.rankHistory?.length) { subtab = 'holdings'; holdSel = 'pair'; } else if (pr && hasRank) { subtab = 'holdings'; holdSel = pr.a.i; } }
  if (!tabs.some((t) => t[0] === subtab) || (hasRank && subtab === 'annual' && !last._visited)) subtab = tabs[0][0];
  last._visited = true;
  $('#subtabs', R).innerHTML = tabs.map(([k, l]) => `<button role="tab" type="button" data-k="${k}" aria-selected="${k === subtab}">${l}</button>`).join('');
  $$('#subtabs button', R).forEach((b) => { b.onclick = () => { subtab = b.dataset.k; $$('#subtabs button', R).forEach((x) => x.setAttribute('aria-selected', String(x === b))); b.scrollIntoView({ inline: 'center', block: 'nearest' }); renderSub(); }; });
  renderSub();
}
function shortBench(k) { return benchName(k).replace(/^지난 실행: /, '지난: '); }

function seriesList() {
  const { runs, benches = [] } = last;
  const list = runs.map((r) => ({ name: r.strat.name, res: r.res, m: r.m, color: seriesColor(r.i) }));
  benches.forEach((b) => list.push({ name: b.label, res: b.res, m: b.m, color: b.color, bm: true }));
  return list;
}
let hidden = new Set();
const altPlot = new Map(); // 그래프에 겹쳐 그린 대안: 목표 id → {name, color, data, m}
const dashSw = (c) => `background:repeating-linear-gradient(90deg, ${c} 0 6px, transparent 6px 9px)`;
function drawGrowth() {
  const list = seriesList();
  const leg = $('#growthLegend', root);
  leg.innerHTML = list.map((s, i) => `<button type="button" data-i="${i}" aria-pressed="${!hidden.has(i)}"><i style="background:${s.color}"></i><span class="ln">${esc(s.name)}</span><span class="lv"><b>${pa(s.m.totalReturn)}</b> · 연 ${fmtPct(s.m.cagr)}</span></button>`).join('')
    + [...altPlot].map(([g, a]) => `<button type="button" data-altleg="${g}" aria-pressed="true" title="누르면 그래프에서 빼요"><i style="${dashSw(a.color)}"></i><span class="ln">${esc(a.name)}</span><span class="lv"><b>${pa(a.m.totalReturn)}</b> · 연 ${fmtPct(a.m.cagr)}</span></button>`).join('');
  $$('button[data-i]', leg).forEach((b) => { b.onclick = () => { const i = +b.dataset.i; hidden.has(i) ? hidden.delete(i) : hidden.add(i); drawGrowth(); }; });
  $$('button[data-altleg]', leg).forEach((b) => { b.onclick = () => toggleAltPlot(b.dataset.altleg); });
  const cut = (n) => (n.length > 9 ? `${n.slice(0, 8)}…` : n);
  const series = list.map((s, i) => hidden.has(i) ? null : ({
    name: s.name, color: s.color, width: s.bm ? 1.5 : 2.2, z: s.bm ? 1 : 3,
    data: Array.from(s.res.days, (d, j) => [d * 864e5, s.res.value[j]]),
    focus: list.length > 1,
    endText: { name: cut(s.name), value: `${arrow(s.m.totalReturn)} ${fmtPct(Math.abs(s.m.totalReturn), 0)}`, sub: `CAGR ${fmtPct(s.m.cagr)}`, cls: dirClass(s.m.totalReturn) },
    markArea: !s.bm && s.res.timing?.expo ? timingAreas(s.res, s.color) : undefined,
  })).filter(Boolean);
  for (const [, a] of altPlot) series.push({ name: a.name, color: a.color, dashed: true, width: 1.8, z: 2, data: a.data, endText: { name: a.short, value: `${arrow(a.m.totalReturn)} ${fmtPct(Math.abs(a.m.totalReturn), 0)}`, sub: `CAGR ${fmtPct(a.m.cagr)}`, cls: dirClass(a.m.totalReturn) } });
  const r0 = list[0].res;
  if (r0.flows && r0.flows.some((f) => f)) series.push({ name: '넣은 돈', color: css('--text-3'), dashed: true, width: 1.5, step: 'end', data: Array.from(r0.days, (d, j) => [d * 864e5, r0.invested[j]]) });
  lineChart($('#growthChart', root), { series, log: logScale, yFmt: (v, axis) => (axis ? fmtMoneyShort(v, last.st.currency) : money(v)), readout: isMobile() ? $('#growthReadout', root) : null });
  // 같은 가로축의 얇은 낙폭 띠
  const ddSeries = list.map((s2, i) => (hidden.has(i) ? null : { name: `${s2.name} 낙폭`, color: s2.color, area: !s2.bm, areaOpacity: 0.12, width: s2.bm ? 1 : 1.5, data: (() => { const dd = drawdown(Array.from(s2.res.twr)).dd; return Array.from(s2.res.days, (d, j) => [d * 864e5, dd[j]]); })() })).filter(Boolean);
  lineChart($('#ddBand', root), { series: ddSeries, yFmt: (v, ax) => fmtPct(v, 0), yMax: 0, grid: { top: 4, bottom: 4, right: !isMobile() ? 132 : 16 } });
  const tmR = list.find((x) => !x.bm && x.res.timing);
  $('#tmLegend', root).innerHTML = tmR ? `<span class="tm-key"><i></i>쉬는 중(${esc(tmR.res.timing.defLabel || '대피 자산')}) · 매도 ${tmR.res.timing.nSell}번${tmR.res.timing.nReb ? ` · 조건 리밸런싱 ${tmR.res.timing.nReb}번` : ''} · 투자 비율 ${fmtPct(tmR.res.timing.inRatio, 0)}</span>` : '';
}
/** 타이밍으로 쉬는 구간 → markArea */
function timingAreas(res, color) {
  const e = res.timing.expo, d = res.days, out = [];
  let st0 = null;
  for (let i = 0; i < e.length; i++) {
    const off = e[i] < 0.5;
    if (off && st0 == null) st0 = i;
    if ((!off || i === e.length - 1) && st0 != null) { out.push([{ xAxis: d[st0] * 864e5 }, { xAxis: d[off ? i : i - 1] * 864e5 }]); st0 = null; }
  }
  if (!out.length) return undefined;
  return { silent: true, itemStyle: { color: css('--timing-off') || 'rgba(120,130,140,.14)' }, data: out };
}
function growthTable() {
  const list = seriesList();
  const years = list[0].m.years.map((y) => y.year);
  return `<div class="tbl-wrap"><table class="tbl"><thead><tr><th>연말</th>${list.map((s) => `<th class="num">${esc(s.name)}</th>`).join('')}</tr></thead><tbody>${years.map((y, i) => `<tr><td>${y}</td>${list.map((s) => `<td class="num">${money(s.m.years[i]?.endValue)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
}

function renderSub() {
  const P = $('#subpanel', root);
  const list = seriesList();
  const { runs, bench } = last;
  if (subtab === 'data') {
    P.innerHTML = dataPanel();
  } else if (subtab === 'annual') {
    const years = [...new Set(list.flatMap((s) => s.m.years.map((y) => y.year)))].sort();
    P.innerHTML = `<div class="readout" id="annReadout"></div><div class="chart" id="annChart"></div>
      <div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th>연도</th>${list.map((s) => `<th class="num">${esc(s.name)}</th>`).join('')}</tr></thead><tbody>${years.map((y) => `<tr><td>${y}${list[0].m.years.find((x) => x.year === y && !x.full) ? ' <span class="cap">(일부)</span>' : ''}</td>${list.map((s) => { const v = s.m.years.find((x) => x.year === y)?.r; return `<td class="num">${pa(v)}</td>`; }).join('')}</tr>`).join('')}</tbody></table></div>`;
    barChart($('#annChart', P), { cats: years.map(String), series: list.map((s) => ({ name: s.name, color: s.color, data: years.map((y) => s.m.years.find((x) => x.year === y)?.r ?? null) })), yFmt: (v, ax) => fmtPct(v, ax ? 0 : 1, !ax), horizontal: isMobile() && years.length > 6, readout: isMobile() ? $('#annReadout', P) : null });
    if (isMobile() && years.length > 6) $('#annChart', P).style.height = `${Math.max(300, years.length * 34 * Math.min(2, list.length))}px`;
  } else if (subtab === 'monthly') {
    let pick = 0;
    const draw = () => {
      const s = list[pick];
      const tbl = monthlyTable(s.res);
      const yrs = Object.keys(tbl).sort();
      const color = (v) => { if (v == null) return ''; const a = Math.abs(v); const st2 = a >= 0.06 ? 3 : a >= 0.03 ? 2 : a >= 0.01 ? 1 : 0; if (!st2) return `background:${css('--div-0')}`; return `background:${css(`--div-${v > 0 ? 'p' : 'n'}${st2}`)};color:${st2 === 3 ? '#fff' : css('--text-1')}`; };
      P.innerHTML = `<div class="chips" style="margin-bottom:12px">${list.map((x, i) => `<button class="chip" type="button" data-p="${i}" aria-pressed="${i === pick}"><span class="dot" style="background:${x.color}"></span>${esc(x.name)}</button>`).join('')}</div>
        <div class="tbl-wrap"><table class="tbl heat"><thead><tr><th>연도</th>${Array.from({ length: 12 }, (_, i) => `<th>${i + 1}월</th>`).join('')}<th>연간</th></tr></thead><tbody>
        ${yrs.map((y) => { const yr = s.m.years.find((x) => x.year === +y)?.r; return `<tr><th>${y}</th>${tbl[y].map((v) => `<td style="${color(v)}" title="${v == null ? '' : fmtPct(v, 2, true)}">${v == null ? '' : (v * 100).toFixed(1)}</td>`).join('')}<td class="yr" style="${color(yr / 3)}">${yr == null ? '' : (yr * 100).toFixed(1)}</td></tr>`; }).join('')}</tbody></table></div>
        <p class="cap">칸 숫자는 %예요. 빨강은 오른 달, 파랑은 내린 달(설정에서 바꿀 수 있어요).</p>`;
      $$('[data-p]', P).forEach((b) => { b.onclick = () => { pick = +b.dataset.p; draw(); }; });
    };
    draw();
  } else if (subtab === 'dd') {
    const eps = drawdownEpisodes(Array.from(runs[0].res.twr), Array.from(runs[0].res.days), 5);
    P.innerHTML = `<div class="readout" id="ddReadout"></div><div class="chart short" id="ddChart"></div>
      <div class="section-title" style="margin-top:16px">${esc(runs[0].strat.name)}의 큰 낙폭 5번</div>
      <div class="tbl-wrap"><table class="tbl"><thead><tr><th>순위</th><th>고점</th><th>바닥</th><th>회복</th><th class="num">깊이</th><th class="num">하락 기간</th><th class="num">회복 기간</th></tr></thead><tbody>
      ${eps.map((e, i) => `<tr><td>${i + 1}</td><td>${iso(e.startL)}</td><td>${iso(e.troughL)}</td><td>${e.endL == null ? '<span class="cap">아직 회복 전</span>' : iso(e.endL)}</td><td class="num">${fmtPct(e.depth)}</td><td class="num">${days(e.troughL - e.startL)}</td><td class="num">${e.endL == null ? '–' : days(e.endL - e.troughL)}</td></tr>`).join('')}</tbody></table></div>
      <p class="cap">일별 기준이에요(요약의 최대 낙폭은 월말 기준). 낙폭 = 그때까지의 최고점 대비 하락률.</p>`;
    lineChart($('#ddChart', P), { series: list.map((s) => { const dd = drawdown(Array.from(s.res.twr)).dd; return { name: s.name, color: s.color, area: !s.bm, areaOpacity: 0.1, width: s.bm ? 1.5 : 2, data: Array.from(s.res.days, (d, j) => [d * 864e5, dd[j]]) }; }), yFmt: (v, ax) => fmtPct(v, ax ? 0 : 1), yMax: 0, readout: isMobile() ? $('#ddReadout', P) : null });
  } else if (subtab === 'rolling') {
    // 기간에 맞는 창만 보여 줌(예전: 3년 백테스트에 3년 창 → 점이 거의 없어 빈 그래프)
    const months = runs[0].m.months;
    const wins = [[6, '6개월'], [12, '1년'], [36, '3년'], [60, '5년'], [120, '10년']].filter(([w]) => months >= w + 6);
    if (!wins.length) { P.innerHTML = `<p class="empty">기간이 ${fmtSpan(months)}이라 롤링 수익률을 그리기엔 짧아요. 1년 이상으로 늘려 보세요.</p>`; return; }
    let win = wins.some(([w]) => w === 36) && months >= 72 ? 36 : wins.some(([w]) => w === 12) ? 12 : wins[0][0];
    const draw = () => {
      const rows = list.map((s) => ({ s, r: rolling(s.res, win) }));
      const stat = (a) => { const v = a.map((x) => x.r).sort((x, y) => x - y); return v.length ? [v[0], v[Math.floor(v.length / 2)], v[v.length - 1], v.filter((x) => x < 0).length / v.length] : null; };
      P.innerHTML = `<div class="row" style="margin-bottom:8px"><div class="chips">${wins.map(([w, l]) => `<button class="chip" type="button" data-w="${w}" aria-pressed="${w === win}">${l}</button>`).join('')}</div><button class="help" type="button" data-help="rolling">?</button><span class="cap">${win}개월씩 들고 있었다면 · 시작 달 ${Math.max(0, months - win + 1)}개</span></div>
        <div class="readout" id="rollReadout"></div><div class="chart short" id="rollChart"></div>
        <div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th></th><th class="num">가장 나빴을 때</th><th class="num">중간</th><th class="num">가장 좋았을 때</th><th class="num">손실이었던 비율</th></tr></thead><tbody>
        ${rows.map(({ s, r }) => { const x = stat(r); return `<tr><td class="name">${esc(s.name)}</td>${x ? `<td class="num">${pa(x[0])}</td><td class="num">${pa(x[1])}</td><td class="num">${pa(x[2])}</td><td class="num">${fmtPct(x[3], 0)}</td>` : '<td colspan="4" class="cap">기간이 짧아요</td>'}</tr>`; }).join('')}</tbody></table></div>
        <p class="cap">${win >= 12 ? '연환산' : '기간'} 수익률. 어느 달에 시작했든 ${win >= 12 ? `${win / 12}년` : `${win}개월`} 들고 있었다면 얻었을 수익의 분포예요.</p>`;
      $$('[data-w]', P).forEach((b) => { b.onclick = () => { win = +b.dataset.w; draw(); }; });
      $$('[data-help]', P).forEach((b) => { b.onclick = () => helpPop(b, b.dataset.help); });
      const toMs = (ym) => Date.UTC(Math.floor(ym / 100), ym % 100 - 1, 28);
      lineChart($('#rollChart', P), { series: rows.map(({ s, r }) => ({ name: s.name, color: s.color, width: s.bm ? 1.5 : 2, data: r.map((x) => [toMs(x.ym), x.r]) })), yFmt: (v, ax) => fmtPct(v, ax ? 0 : 1), readout: isMobile() ? $('#rollReadout', P) : null });
    };
    draw();
  } else if (subtab === 'assets') {
    const r0 = runs[0];
    const as = assetStats(r0.res);
    P.innerHTML = `<div class="section-title">${esc(r0.strat.name)} 자산별 성과 <span class="cap">같은 기간·${last.st.currency === 'KRW' ? '원화' : '달러'} 기준</span></div>
      <div class="tbl-wrap"><table class="tbl"><thead><tr><th>종목</th><th class="num">목표 비중</th><th class="num">연환산</th><th class="num">변동성</th><th class="num">최대 낙폭</th><th class="num">수익 기여</th><th class="num">위험 기여</th></tr></thead><tbody>
      ${as.stats.map((x) => `<tr><td class="name">${esc(label(x.key))}<span class="sub">${esc(x.key)}</span></td><td class="num">${fmtPct(x.weightTarget)}</td><td class="num">${pa(x.cagr)}</td><td class="num">${fmtPct(x.vol)}</td><td class="num">${fmtPct(x.mdd)}</td><td class="num">${ppa(x.contrib)}</td><td class="num">${fmtPct(x.riskContrib)}</td></tr>`).join('')}</tbody></table></div>
      <p class="cap">수익 기여 = 매일의 (전날 비중 × 그날 수익률)을 더한 값(근사). 위험 기여 = 목표 비중으로 계산한 변동성 중 그 종목 몫.</p>
      <div class="section-title" style="margin-top:20px">끝날 때 비중</div>${weightsTable(r0)}
      ${as.stats.length > 1 && as.stats.length <= 15 ? `<div class="section-title" style="margin-top:20px">상관관계 <span class="cap">1에 가까울수록 같이 움직여요</span></div><div class="tbl-wrap"><table class="tbl heat"><thead><tr><th></th>${as.stats.map((x) => `<th>${esc(x.key)}</th>`).join('')}</tr></thead><tbody>${as.corr.map((row, i) => `<tr><th>${esc(as.stats[i].key)}</th>${row.map((c) => `<td style="background:color-mix(in srgb, var(--series-3) ${Math.round(Math.max(0, c) * 55)}%, var(--bg-surface))">${c.toFixed(2)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>` : ''}`;
  } else if (subtab === 'holdings') {
    renderHoldings(P);
  } else if (subtab === 'mc') {
    renderMonteCarlo(P);
  } else if (subtab === 'metrics') {
    const rows = [
      ['연환산 수익률(CAGR)', (m) => pa(m.cagr, 2), 'cagr'], ['누적 수익률', (m) => pa(m.totalReturn)], ['최종 금액', (m) => money(m.final)],
      ['변동성(연)', (m) => fmtPct(m.vol, 2), 'vol'], ['하방편차(연)', (m) => fmtPct(m.downside, 2)], ['최대 낙폭(월말)', (m) => fmtPct(m.mdd, 2), 'mdd'], ['최대 낙폭(일별)', (m) => fmtPct(m.mddDaily, 2)],
      ['샤프 지수', (m) => fmtNum(m.sharpe), 'sharpe'], ['소르티노 지수', (m) => fmtNum(m.sortino), 'sortino'], ['칼마 비율(최근 3년)', (m) => fmtNum(m.calmar)],
      ['가장 좋았던 해', (m) => (m.best ? `${m.best.year} ${pa(m.best.r)}` : '–')], ['가장 나빴던 해', (m) => (m.worst ? `${m.worst.year} ${pa(m.worst.r)}` : '–')],
      ['가장 좋았던 달', (m) => pa(m.bestMonth)], ['가장 나빴던 달', (m) => pa(m.worstMonth)], ['오른 달 비율', (m) => fmtPct(m.posRatio, 0)],
      ['베타', (m) => fmtNum(m.beta), 'beta'], ['알파(연)', (m) => fmtPct(m.alpha, 2)], ['상관계수', (m) => fmtNum(m.corr)], ['R²', (m) => fmtNum(m.r2)], ['추적오차', (m) => fmtPct(m.trackingError, 2)], ['정보비율', (m) => fmtNum(m.infoRatio)],
      ['상승장 포착률', (m) => fmtPct(m.upCapture, 0)], ['하락장 포착률', (m) => fmtPct(m.downCapture, 0)], ['금액가중수익률(IRR)', (m) => (m.irr == null ? '–' : fmtPct(m.irr, 2))],
    ];
    const m = runs[0].m;
    P.innerHTML = `<div class="facts">
        <div class="fact"><div class="lb">기간</div><div class="v">${fmtYm(m.start)} ~ ${fmtYm(m.end)}</div><div class="cap">${fmtSpan(m.months)}</div></div>
        <div class="fact"><div class="lb">리밸런싱</div><div class="v">${runs[0].res.trades}번</div><div class="cap">연평균 회전율 ${fmtPct(runs[0].res.turnover / Math.max(1, m.months / 12), 0)}</div></div>
        <div class="fact"><div class="lb">거래비용 합계</div><div class="v">${money(runs[0].res.feeTotal || 0)}</div><div class="cap">편도 ${((last.st.feeBp || 0) / 100).toFixed(2)}%</div></div>
        ${m.irr != null ? `<div class="fact"><div class="lb">금액가중수익률(IRR)</div><div class="v">${fmtPct(m.irr)}</div><div class="cap">적립·인출 시점 반영</div></div>` : ''}</div>
      <div class="tbl-wrap"><table class="tbl"><thead><tr><th>지표</th>${list.map((s) => `<th class="num"><span class="dot" style="display:inline-block;width:8px;height:8px;border-radius:50%;background:${s.color};margin-right:4px"></span>${esc(s.name)}</th>`).join('')}</tr></thead><tbody>
      ${rows.map(([n, f, h]) => `<tr><td>${n}${h ? ` <button class="help" type="button" data-help="${h}">?</button>` : ''}</td>${list.map((s) => `<td class="num">${s.bm && /베타|알파|상관|R²|추적|정보|포착/.test(n) ? '–' : f(s.m)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>
      <p class="cap">무위험수익률 0% 기준. 베타·알파·상관은 벤치마크(${bench ? esc(shortBench(bench.key)) : '없음'}) 대비 월간 수익률로 계산했어요.</p>`;
    $$('[data-help]', P).forEach((b) => { b.onclick = () => helpPop(b, b.dataset.help); });
  }
}
/** 보유 변화: 한눈 지도(종목 × 시점) / 카드 / 두 포트폴리오 나란히 */
let holdView = 'map';
let holdSel = null; // 보는 포트폴리오 번호(r.i) 또는 'pair'
function renderHoldings(P) {
  const hr = last.runs.filter((x) => x.res.rankHistory || x.res.timing?.events?.length);
  const rk = hr.filter((x) => x.res.rankHistory?.length);
  const pairOk = rk.length >= 2;
  if (holdSel === 'pair' && !pairOk) holdSel = null;
  if (holdSel !== 'pair' && !hr.some((x) => x.i === holdSel)) holdSel = hr[0].i;
  const r = holdSel === 'pair' ? null : hr.find((x) => x.i === holdSel);
  const map = r ? holdMap(r) : null;
  const nm = (x) => (x.strat.name.length > 16 ? `${x.strat.name.slice(0, 15)}…` : x.strat.name);
  const pick = hr.length > 1 ? `<div class="seg hold-pf" id="holdPf">${hr.map((x) => `<button type="button" data-p="${x.i}" aria-pressed="${holdSel === x.i}" title="${esc(x.strat.name)}"><i class="ac-dot" style="background:${seriesColor(x.i)}"></i>P${x.i + 1} ${esc(nm(x))}</button>`).join('')}${pairOk ? `<button type="button" data-p="pair" aria-pressed="${holdSel === 'pair'}">나란히 비교</button>` : ''}</div>` : '<span></span>';
  const viewSeg = r && map ? `<div class="seg" id="holdView"><button type="button" data-v="map" aria-pressed="${holdView === 'map'}">한눈 지도</button><button type="button" data-v="cards" aria-pressed="${holdView === 'cards'}">카드</button></div>` : '';
  P.innerHTML = `<div class="row" style="justify-content:space-between;margin-bottom:10px">${pick}${viewSeg}</div><div id="holdBody"></div>`;
  const body = $('#holdBody', P);
  const draw = () => {
    if (holdSel === 'pair') { const b = rk.find((x) => x === last.runs[0]) || rk[0]; const a = rk.find((x) => x !== b && x.i === altCmp?.idx) || rk.find((x) => x !== b); renderHoldPair(body, b, a); }
    else if (map && holdView === 'map') body.innerHTML = map;
    else renderHoldingsCards(body, r);
  };
  $$('#holdView button', P).forEach((b) => { b.onclick = () => { holdView = b.dataset.v; $$('#holdView button', P).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); draw(); }; });
  $$('#holdPf button', P).forEach((b) => { b.onclick = () => { holdSel = b.dataset.p === 'pair' ? 'pair' : +b.dataset.p; renderHoldings(P); }; });
  draw();
}
/** 두 순위 전략이 달마다 무엇을 골랐는지 나란히: 둘 다 고른 종목은 옅게, 한쪽만 고른 종목은 강조 */
function renderHoldPair(P, b, a) {
  const hb = new Map(b.res.rankHistory.map((x) => [x.ym, x.picks])), ha = new Map(a.res.rankHistory.map((x) => [x.ym, x.picks]));
  const yms = [...new Set([...hb.keys(), ...ha.keys()])].sort((x, y) => y - x);
  const keyset = (pk) => new Set((pk || []).map((x) => x.key));
  // 겹치는 정도: 같은 달 둘 다 고른 종목 수 ÷ 둘 중 하나라도 고른 종목 수
  let ov = 0, nOv = 0;
  for (const ym of yms) { const sb = keyset(hb.get(ym)), sa = keyset(ha.get(ym)); if (!sb.size || !sa.size) continue; const both = [...sb].filter((k) => sa.has(k)).length; ov += both / new Set([...sb, ...sa]).size; nOv++; }
  let showSame = false, limit = 24;
  const prevOf = (h, ym) => { const ks = [...h.keys()].filter((y) => y < ym); return ks.length ? h.get(Math.max(...ks)) : null; };
  const changed = (h, ym) => { const cur = keyset(h.get(ym)), prev = keyset(prevOf(h, ym)); if (!h.has(ym)) return false; if (!prev.size) return true; return cur.size !== prev.size || [...cur].some((k) => !prev.has(k)); };
  const draw = () => {
    const list = yms.filter((ym) => showSame || changed(hb, ym) || changed(ha, ym));
    const chips = (pk, other) => (pk ? pk.map((x) => `<span class="hc-chip${other.has(x.key) ? ' both' : ' only'}">${esc(label(x.key))}<small>${fmtPct(x.w, 0)}</small></span>`).join('') : '<span class="cap">이 달은 다시 고르지 않음</span>');
    P.innerHTML = `<div class="row" style="justify-content:space-between;margin-bottom:10px;align-items:flex-start"><div><div class="section-title" style="margin:0">같은 달에 무엇을 골랐나</div>
        <p class="cap" style="margin:4px 0 0">기간 전체로 보면 고른 종목의 평균 ${nOv ? fmtPct(ov / nOv, 0) : '–'}가 겹쳐요. 진한 칩은 한쪽만 고른 종목이에요.</p></div>
        <label class="toggle"><input type="checkbox" id="hpSame" ${showSame ? 'checked' : ''}> 둘 다 그대로인 달도</label></div>
      <div class="hp-head"><span></span><span><i class="ac-dot" style="background:${seriesColor(b.i)}"></i>P${b.i + 1} ${esc(b.strat.name)}</span><span><i class="ac-dot" style="background:${seriesColor(a.i)}"></i>P${a.i + 1} ${esc(a.strat.name)}</span></div>
      <div class="hp-list">${list.slice(0, limit).map((ym) => { const pb = hb.get(ym), pa2 = ha.get(ym); return `<div class="hp-row"><div class="hc-date">${fmtYm(ym)}</div><div class="hc-body" data-l="P${b.i + 1}">${chips(pb, keyset(pa2))}</div><div class="hc-body" data-l="P${a.i + 1}">${chips(pa2, keyset(pb))}</div></div>`; }).join('')}</div>
      ${list.length > limit ? `<button class="btn small" type="button" id="hpMore">이전 ${Math.min(24, list.length - limit)}개 더 보기</button>` : ''}`;
    $('#hpSame', P).onchange = (e) => { showSame = e.target.checked; draw(); };
    $('#hpMore', P)?.addEventListener('click', () => { limit += 24; draw(); });
  };
  draw();
}
/** 종목 × 시점 지도: 칸 진하기 = 비중, 테두리 = 새로 들어온 달, 맨 아래 줄 = 피신처 */
function holdMap(r) {
  const res = r.res, tm = res.timing, h = res.rankHistory || [];
  if (!h.length && (!tm || tm.tm?.kind === 'trigger')) return null;
  const ymIdx = new Map(res.monthly.map((m) => [m.ym, m.i]));
  const expoAt = (i, j = null) => (!tm || tm.tm?.kind === 'trigger' ? 1 : tm.expoEach && j != null ? tm.expoEach[j]?.[i] ?? 1 : tm.expo?.[i] ?? 1);
  let cols;
  if (h.length) cols = h.map((x) => ({ ym: x.ym, w: new Map(x.picks.map((p) => [p.key, p.w * expoAt(ymIdx.get(x.ym) ?? 0)])) }));
  else {
    const as = r.strat.assets, tot = as.reduce((t, a) => t + +a.w, 0) || 1;
    cols = res.monthly.slice(1).map((m) => ({ ym: m.ym, w: new Map(as.map((a, j) => [a.key, (+a.w / tot) * expoAt(m.i, j)])) }));
  }
  const DEF = tm?.defKey ? `대피 자산 · ${tm.defLabel || tm.defKey}` : null;
  cols.forEach((c) => { const used = [...c.w.values()].reduce((t, x) => t + x, 0); if (DEF && used < 0.999) c.w.set('__def', 1 - used); });
  const score = new Map(), first = new Map();
  cols.forEach((c, ci) => c.w.forEach((w, k) => { score.set(k, (score.get(k) || 0) + w); if (!first.has(k)) first.set(k, ci); }));
  let rows = [...score.keys()].filter((k) => k !== '__def').sort((a, b) => first.get(a) - first.get(b) || score.get(b) - score.get(a));
  const more = rows.length > 24 ? rows.length - 24 : 0;
  if (more) rows = [...rows].sort((a, b) => score.get(b) - score.get(a)).slice(0, 24).sort((a, b) => first.get(a) - first.get(b));
  if (score.has('__def')) rows.push('__def');
  const cw = cols.length > 160 ? 5 : cols.length > 90 ? 8 : cols.length > 40 ? 12 : cols.length > 20 ? 20 : 36;
  let lastX = -99; // 연도 글자가 겹치지 않게 36px 이상 떨어질 때만
  const years = cols.map((c, i) => { const y = Math.floor(c.ym / 100); if (i && y === Math.floor(cols[i - 1].ym / 100)) return null; if (i * cw - lastX < 36) return null; lastX = i * cw; return y; });
  const yrStep = 1;
  const cell = (c, ci, k) => {
    const w = c.w.get(k) || 0;
    if (w < 0.005) return '<i></i>';
    const isNew = k !== '__def' && ci > 0 && !(cols[ci - 1].w.get(k) > 0.005);
    return `<i class="on${k === '__def' ? ' def' : ''}${isNew ? ' new' : ''}" style="--w:${Math.round(25 + w * 75)}%" title="${fmtYm(c.ym)} · ${esc(k === '__def' ? DEF : label(k))} ${fmtPct(w, 0)}"></i>`;
  };
  return `<div class="section-title" style="margin:0 0 4px">${esc(r.strat.name)} — 무엇을 언제 들고 있었나</div>
    <p class="cap" style="margin:0 0 10px">칸 하나가 ${h.length ? '다시 고른 때' : '한 달'}예요. 진할수록 비중이 크고, <span class="hm-key new"></span> 테두리는 새로 들어온 때${DEF ? ', 맨 아래 회색 줄은 대피해 있던 때' : ''}예요. 칸에 손을 올리면 날짜와 비중이 보여요.</p>
    <div class="hm-wrap"><div class="hm" style="--cw:${cw}px;--n:${cols.length}">
      <div class="hm-lb hm-yr"></div><div class="hm-years">${years.map((y, i) => (y != null && (i === 0 || y % yrStep === 0) ? `<span style="left:${i * cw}px">${y}</span>` : '')).join('')}</div>
      ${rows.map((k) => `<div class="hm-lb${k === '__def' ? ' def' : ''}" title="${esc(k === '__def' ? DEF : `${label(k)} (${k})`)}">${esc(k === '__def' ? DEF : label(k))}</div><div class="hm-row">${cols.map((c, ci) => cell(c, ci, k)).join('')}</div>`).join('')}
    </div></div>${more ? `<p class="cap">비중이 작았던 ${more}개 종목은 빼고 보여요.</p>` : ''}`;
}

/** 앞으로(몬테카를로): 과거 월수익률을 12개월 묶음으로 섞어 다시 뽑아 미래 경로 2,000개를 만든다 */
let mcYears = null;
function renderMonteCarlo(P) {
  const r0 = last.runs[0], m = r0.res.monthly;
  const rets = []; for (let k = 1; k < m.length; k++) rets.push(m[k].t / m[k - 1].t - 1);
  if (rets.length < 36) { P.innerHTML = '<p class="empty">과거가 3년보다 짧아서 섞어 뽑기엔 재료가 모자라요. 기간을 3년 이상으로 늘려 보세요.</p>'; return; }
  const opts = [10, 20, 30];
  if (!mcYears) mcYears = 20;
  const f = last.st.flow || { type: 'none' };
  const flow = f.type === 'contribute' ? { amount: +f.amount, freq: f.freq, growth: +f.growth || 0 } : f.type === 'withdraw' ? { amount: -f.amount, freq: f.freq, growth: +f.growth || 0 } : null;
  const draw = () => {
    const R = monteCarlo(rets, { years: mcYears, initial: +last.st.initial, flow });
    const yrs = Math.round(rets.length / 12);
    const names = ['나쁜 쪽(하위 10%)', '조금 나쁜 쪽(25%)', '가운데(50%)', '조금 좋은 쪽(75%)', '좋은 쪽(상위 10%)'];
    P.innerHTML = `<div class="row" style="margin-bottom:8px;gap:8px"><span class="cap">앞으로</span><div class="chips">${opts.map((y) => `<button class="chip" type="button" data-y="${y}" aria-pressed="${y === mcYears}">${y}년</button>`).join('')}</div><span class="cap">· 시작 ${esc(money(+last.st.initial))}${flow ? ` · ${esc(flowText())}` : ''} · 경로 ${R.n.toLocaleString('ko-KR')}개</span></div>
      <div class="facts mc-facts">
        <div class="fact"><div class="lb">가운데 경우 ${mcYears}년 뒤</div><div class="v">${money(R.final[2])}</div><div class="cap">연 ${pa(R.cagr[2])}</div></div>
        <div class="fact"><div class="lb">나쁜 쪽(10%) · 좋은 쪽(10%)</div><div class="v">${fmtMoneyShort(R.final[0], last.st.currency)} ~ ${fmtMoneyShort(R.final[4], last.st.currency)}</div><div class="cap">10번 중 8번은 이 사이</div></div>
        <div class="fact"><div class="lb">넣은 돈보다 적을 확률</div><div class="v ${R.pLoss >= 0.2 ? 'down' : ''}">${fmtPct(R.pLoss, 0)}</div><div class="cap">넣은 돈 ${esc(fmtMoneyShort(R.paid, last.st.currency))}</div></div>
        <div class="fact"><div class="lb">중간에 −30%보다 깊게 빠질 확률</div><div class="v">${fmtPct(R.pDeep, 0)}</div><div class="cap">최대 낙폭 중간값 ${fmtPct(R.mdd[2])}</div></div>
      </div>
      <div class="chart-tools"><div class="legend" id="mcLegend"></div></div><div class="readout" id="mcReadout"></div><div class="chart short" id="mcChart" role="img" aria-label="미래 경로 분포"></div>
      <div class="tbl-wrap" style="margin-top:12px"><table class="tbl"><thead><tr><th></th><th class="num">${mcYears}년 뒤 금액</th><th class="num">연환산(시간가중)</th><th class="num">그동안 최대 낙폭</th></tr></thead><tbody>
      ${names.map((nm, i) => `<tr${i === 2 ? ' class="hl-row"' : ''}><td>${nm}</td><td class="num">${money(R.final[i])}</td><td class="num">${pa(R.cagr[i])}</td><td class="num">${fmtPct(R.mdd[i])}</td></tr>`).join('')}</tbody></table></div>
      <p class="cap">${esc(r0.strat.name)}의 지난 ${yrs}년(${fmtYm(m[1].ym)}~${fmtYm(m[m.length - 1].ym)}) 월수익률을 1년씩 묶어 무작위로 이어 붙였어요. 과거와 비슷한 일이 순서만 바뀌어 반복된다고 보는 계산이라, 과거에 없던 큰 사건이나 앞으로 달라질 수익률은 담지 못해요. 예측이 아니라 ‘이 정도 폭으로 흔들릴 수 있다’는 참고예요.</p>`;
    $$('[data-y]', P).forEach((b) => { b.onclick = () => { mcYears = +b.dataset.y; draw(); }; });
    const cur = new Date().getFullYear();
    const pts = (q) => R.band.map((b, y) => [String(y), b[q]]);
    const c1 = css('--series-1'), c3 = css('--series-3');
    const series = [
      { name: '_low', color: c1, width: 0, area: true, areaOpacity: 0, stack: 'b90', data: pts(0), tooltipHide: true },
      { name: '_b90', color: c1, width: 0, area: true, areaOpacity: 0.12, stack: 'b90', data: R.band.map((b, y) => [String(y), b[4] - b[0]]), tooltipHide: true },
      { name: '_low2', color: c1, width: 0, area: true, areaOpacity: 0, stack: 'b50', data: pts(1), tooltipHide: true },
      { name: '_b50', color: c1, width: 0, area: true, areaOpacity: 0.22, stack: 'b50', data: R.band.map((b, y) => [String(y), b[3] - b[1]]), tooltipHide: true },
      { name: '나쁜 쪽 10%', color: css('--down'), width: 1.2, dashed: true, data: pts(0) },
      { name: '가운데', color: c1, width: 2.5, data: pts(2) },
      { name: '좋은 쪽 10%', color: css('--up'), width: 1.2, dashed: true, data: pts(4) },
    ];
    if (flow) { let put = +last.st.initial; const fq = flow.freq === 'Q' ? 4 : flow.freq === 'A' ? 1 : 12; series.push({ name: '넣은 돈', color: css('--text-3'), width: 1.2, dashed: true, data: R.band.map((_, y) => { if (y) put += flow.amount * fq * Math.pow(1 + (flow.growth || 0) / 100, y - 1); return [String(y), Math.max(0, put)]; }) }); }
    void c3;
    $('#mcLegend', P).innerHTML = series.filter((x) => !x.name.startsWith('_')).map((x) => `<button type="button" aria-pressed="true"><i style="background:${x.dashed ? `repeating-linear-gradient(90deg, ${x.color} 0 4px, transparent 4px 7px)` : x.color}"></i>${esc(x.name)}</button>`).join('') + `<span class="cap" style="margin-left:6px">진한 띠: 가운데 절반 · 옅은 띠: 10번 중 8번</span>`;
    lineChart($('#mcChart', P), { series, xType: 'category', isTime: false, xFmt: (v) => (+v ? `${v}년 뒤(${cur + +v})` : '지금'), yFmt: (v, ax) => (ax ? fmtMoneyShort(v, last.st.currency) : money(v)), yMin: 0, readout: isMobile() ? $('#mcReadout', P) : null, grid: { left: 64, right: 20, containLabel: false, bottom: 28 } });
  };
  draw();
}

/** 보유 변화 카드: 다시 고른 시점마다 카드 한 장, 새로 들어온 종목은 강조, 빠진 종목은 줄 긋기, 타이밍 매매도 같은 줄에 */
function renderHoldingsCards(P, r = last.runs.find((x) => x.res.rankHistory || x.res.timing?.events?.length)) {
  const res = r.res;
  const cards = [];
  const h = res.rankHistory || [];
  h.forEach((x, i) => {
    const prev = new Set((h[i - 1]?.picks || []).map((p) => p.key));
    const cur = new Set(x.picks.map((p) => p.key));
    const inn = x.picks.filter((p) => !prev.has(p.key)).map((p) => p.key), out = [...prev].filter((k) => !cur.has(k));
    cards.push({ ym: x.ym, kind: i === 0 ? 'start' : inn.length || out.length ? 'change' : 'same', picks: x.picks, inn: new Set(inn), out });
  });
  const tmEv = res.timing?.events || [];
  // 팔기와 다시 사기를 한 카드로 묶음(Fable): 같은 종목(종목마다 신호면 종목별)끼리 짝
  const open = new Map();
  for (const e of tmEv) {
    const d = res.days[e.i];
    const asset = e.asset != null ? res.keys[e.asset] : null;
    if (e.kind === 'reb') { cards.push({ ym: dayToYm(d), day: d, kind: 'reb', asset }); continue; }
    if (e.kind === 'sell') { const c = { ym: dayToYm(d), day: d, kind: 'pair', from: d, to: null, asset }; open.set(asset || '_', c); cards.push(c); }
    if (e.kind === 'buy') { const c = open.get(asset || '_'); if (c) { c.to = d; open.delete(asset || '_'); } else cards.push({ ym: dayToYm(d), day: d, kind: 'pair', from: null, to: d, asset }); }
  }
  cards.sort((a, b) => (a.day ?? (a.ym * 100 + 99) * 0) - (b.day ?? 0) || a.ym - b.ym);
  cards.sort((a, b) => a.ym - b.ym || (a.day ? 1 : 0) - (b.day ? 1 : 0));
  let showSame = false, limit = 24;
  const draw = () => {
    const list = cards.filter((c) => showSame || c.kind !== 'same').reverse();
    const nChange = cards.filter((c) => c.kind === 'change').length, nSame = cards.filter((c) => c.kind === 'same').length;
    const chip = (p, c) => `<span class="hc-chip${c.inn?.has(p.key) ? ' new' : ''}">${c.inn?.has(p.key) ? '<em>새로</em>' : ''}${esc(label(p.key))}<small>${fmtPct(p.w, 0)}</small></span>`;
    const def = res.timing?.defLabel || '대피 자산';
    P.innerHTML = `<div class="row" style="justify-content:space-between;margin-bottom:12px"><div><div class="section-title" style="margin:0">${esc(r.strat.name)} — 언제 무엇이 바뀌었나</div><p class="cap" style="margin:4px 0 0">${h.length ? `종목 교체 ${nChange}번 · 그대로 ${nSame}번` : ''}${tmEv.length ? `${h.length ? ' · ' : ''}쉬었다 돌아온 구간 ${cards.filter((c) => c.kind === 'pair').length}번${cards.some((c) => c.kind === 'reb') ? ` · 조건 리밸런싱 ${cards.filter((c) => c.kind === 'reb').length}번` : ''}` : ''}</p></div>
      <div class="hc-legend"><span class="hc-chip new"><em>새로</em>들어온 종목</span><span class="hc-chip out">빠짐</span>${nSame ? `<label class="toggle"><input type="checkbox" id="hcSame" ${showSame ? 'checked' : ''}> 그대로인 달도</label>` : ''}</div></div>
      <div class="hc-list">${list.slice(0, limit).map((c) => {
        const dstr = (d) => new Date(d * 864e5).toISOString().slice(0, 10).replace(/-/g, '.');
        if (c.kind === 'reb') return `<div class="hc-card tm reb"><div class="hc-date">${dstr(c.day)}</div><div class="hc-body"><b>↺ 조건이 맞아 목표 비중으로 리밸런싱</b></div></div>`;
        if (c.kind === 'pair') {
          const span = c.from && c.to ? Math.round((c.to - c.from) / 30.4) : null;
          const head = c.from && c.to ? `${dstr(c.from)} ~ ${dstr(c.to).slice(5)}` : c.from ? `${dstr(c.from)}부터` : `~ ${dstr(c.to)}`;
          const body = c.from && c.to ? `${span >= 1 ? `${span}개월` : `${c.to - c.from}일`} 쉼 · <span class="sell">팔고</span> ${esc(def)}로 옮겼다가 <span class="buy">재매수</span>` : c.from ? `<span class="sell">팔고</span> ${esc(def)}에서 쉬는 중` : '<span class="buy">재매수</span>';
          return `<div class="hc-card tm pair${c.to ? '' : ' open'}"><div class="hc-date">${head}</div><div class="hc-body"><b>${body}</b>${c.asset ? `<span class="cap"> · ${esc(label(c.asset))}</span>` : ''}</div></div>`;
        }
        return `<div class="hc-card ${c.kind}"><div class="hc-date">${fmtYm(c.ym)}${c.kind === 'start' ? ' <span class="status-pill">시작</span>' : c.kind === 'change' ? ` <span class="hc-delta">+${c.inn.size} −${c.out.length}</span>` : ''}</div><div class="hc-body">${c.picks.map((p) => chip(p, c)).join('')}${c.out.map((k) => `<span class="hc-chip out">${esc(label(k))}</span>`).join('')}</div></div>`;
      }).join('')}</div>
      ${list.length > limit ? `<button class="btn small" type="button" id="hcMore">이전 ${Math.min(24, list.length - limit)}개 더 보기</button>` : ''}`;
    $('#hcSame', P)?.addEventListener('change', (e) => { showSame = e.target.checked; draw(); });
    $('#hcMore', P)?.addEventListener('click', () => { limit += 24; draw(); });
  };
  draw();
}

function dataPanel() {
  const { runs } = last;
  const keys = [...new Set(runs.flatMap((r) => r.res.keys))];
  const rows = keys.map((k) => assetInfo(k)).filter(Boolean);
  const rank = runs.some((r) => r.strat.kind === 'rank');
  return `<div class="section-title">사용한 데이터</div><div class="tbl-wrap"><table class="tbl"><thead><tr><th>종목</th><th>시세 시작</th><th>마지막</th><th>출처</th></tr></thead><tbody>${rows.slice(0, 40).map((it) => `<tr><td class="name">${esc(it.n)}<span class="sub">${esc(it.k)}</span></td><td>${String(it.s).replace(/(\d{4})(\d{2})(\d{2})/, '$1.$2.$3')}</td><td>${String(it.e).replace(/(\d{4})(\d{2})(\d{2})/, '$1.$2.$3')}</td><td>${it.nodiv ? '네이버(배당 미반영)' : '야후(배당 재투자)'}</td></tr>`).join('')}</tbody></table></div>${rows.length > 40 ? `<p class="cap">외 ${rows.length - 40}종목</p>` : ''}
    <div class="section-title" style="margin-top:20px">계산 가정</div>
    <ul class="notes" style="font-size:14px">
      <li>총수익(배당 재투자): 배당락일 수익 = 종가 ÷ (전일 종가 − 분배금). 야후 수정주가와 같은 방식이에요.</li>
      <li>지표는 월말 값 기준(포트폴리오 비주얼라이저와 같음). 진행 중인 이번 달은 빼요.</li>
      <li>첫 매수에는 비용을 물리지 않고, 리밸런싱 때마다 거래 금액 × 비용률을 빼요.</li>
      <li>적립은 월말에 목표 비중대로 사고, 인출은 그때 비중대로 팔아요.</li>
      <li>원화 기준이면 미국 자산은 같은 날짜의 원/달러 환율(야후 KRW=X)을 곱해요. 국내·미국 휴장일은 직전 값을 써요.</li>
      <li>여러 자산의 시작일이 다르면 가장 늦게 시작한 자산의 다음 달부터 계산해요.</li>
      ${rank ? '<li><b>순위 전략</b>: 리밸런싱 달의 월말 값으로 순위를 매기고 그 날 종가에 사요. 시가총액 = 분할만 반영한 종가 × 그 시점 상장주식수(미국은 최근 몇 년 분기·연 기록, 그 전은 가장 이른 기록으로 고정, 국내는 현재 주식수). 후보는 지금 DB 목록이라 과거에 사라진 종목이 빠져 있어요(생존 편향).</li>' : ''}
    </ul>`;
}
const iso = (d) => new Date(d * 864e5).toISOString().slice(0, 10).replace(/-/g, '.');
const days = (n) => (n >= 60 ? `${Math.round(n / 30.4)}개월` : `${n}일`);

function weightsTable(r) {
  const w = r.res.finalWeights.map((x, j) => ({ key: r.res.keys[j], w: x })).filter((x) => x.w > 0.0005).sort((a, b) => b.w - a.w);
  return `<div class="tbl-wrap"><table class="tbl"><tbody>${w.map((x) => `<tr><td class="name">${esc(label(x.key))}<span class="sub">${esc(x.key)}</span></td><td style="width:45%"><div style="height:6px;background:var(--bg-sunken);border-radius:3px"><div style="height:6px;width:${Math.min(100, x.w * 100)}%;background:${seriesColor(r.i)};border-radius:3px"></div></div></td><td class="num">${fmtPct(x.w)}</td></tr>`).join('')}</tbody></table></div>`;
}

// ------------------------------------------------------------------ Claude 결과 해석(2026-11-27)
// 규칙(진단 카드)으로는 못 하는 설명: 왜 이 기간에 뒤졌나, 포트폴리오마다 어떤 상황에 강한가. 결과 숫자만 보낸다.
const P1 = (v, d = 1) => (v == null || !isFinite(v) ? null : +(v * 100).toFixed(d));
function aiPayload() {
  const { runs, benches } = last;
  const lvOf = (res) => res.monthly.map((m) => m.t), ymOf = (res) => res.monthly.map((m) => m.ym);
  const yearly = (m) => Object.fromEntries(m.years.map((y) => [y.full ? String(y.year) : `${y.year}(${y.months}개월)`, P1(y.r)]));
  const eps = (res) => drawdownEpisodes(lvOf(res), ymOf(res), 3).map((e) => ({ 고점: fmtYm(e.startL), 바닥: fmtYm(e.troughL), 회복: e.endL ? fmtYm(e.endL) : '아직 회복 전', 깊이: P1(e.depth) }));
  // 위기 구간 수익률(월말 기준 근사)
  const crisis = (res) => {
    const out = {}, M = res.monthly;
    for (const c of STRESS) {
      const a = +c.from.slice(0, 7).replace('-', ''), b = +c.to.slice(0, 7).replace('-', '');
      const i0 = M.findIndex((m) => m.ym >= ymAdd(a, -1)), i1 = M.findIndex((m) => m.ym >= b);
      if (i0 < 0 || i1 < 0 || M[i0].ym !== ymAdd(a, -1)) continue;
      out[c.name] = P1(M[i1].t / M[i0].t - 1);
    }
    return out;
  };
  const one = (name, desc, res, m) => ({
    이름: name, 구성: desc, 연환산수익률: P1(m.cagr), 최대낙폭: P1(m.mdd), 최대낙폭시점: fmtYm(m.mddAt), 변동성: P1(m.vol), 샤프: m.sharpe != null ? +m.sharpe.toFixed(2) : null,
    ...(m.beta != null ? { 첫비교대상대비_베타: +m.beta.toFixed(2), 첫비교대상대비_초과연수익: P1(m.excessCagr), 상승장_따라간정도: P1(m.upCapture, 0), 하락장_따라간정도: P1(m.downCapture, 0) } : {}),
    연도별수익률: yearly(m), 큰낙폭: eps(res), 위기구간: crisis(res),
  });
  const ps = runs.map((r) => { const p = last.st.portfolios[r.i]; return one(`P${r.i + 1} ${pfLabel(p)}`, `${pfText(p)} · 리밸런싱 ${rebText(p)}${p.timing?.kind ? ' · 매수·매도 타이밍 규칙 있음' : ''}${r.res.timing?.events?.length ? `(${r.res.timing.events.length}번 갈아탐)` : ''}`, r.res, r.m); });
  const bs = benches.map((b) => one(b.label, '그대로 보유', b.res, b.m));
  // 포트폴리오·비교 대상 사이 월수익률 상관
  const all = [...runs.map((r) => [`P${r.i + 1}`, r.m.monthlyR]), ...benches.map((b) => [b.label, b.m.monthlyR])];
  const corr = {};
  for (let a = 0; a < all.length; a++) for (let b = a + 1; b < all.length; b++) {
    const x = all[a][1], y = all[b][1], n = Math.min(x.length, y.length);
    const mx = x.slice(0, n).reduce((t, v) => t + v, 0) / n, my = y.slice(0, n).reduce((t, v) => t + v, 0) / n;
    let sxy = 0, sxx = 0, syy = 0; for (let i = 0; i < n; i++) { sxy += (x[i] - mx) * (y[i] - my); sxx += (x[i] - mx) ** 2; syy += (y[i] - my) ** 2; }
    corr[`${all[a][0]}~${all[b][0]}`] = +(sxy / Math.sqrt(sxx * syy)).toFixed(2);
  }
  return { 조건: $('#sentence', root)?.innerText || '', 기간: `${fmtYm(runs[0].m.start)}~${fmtYm(runs[0].m.end)}`, 통화: last.st.currency === 'USD' ? '달러' : '원화(환율 반영)', 단위: '수익률·낙폭·변동성은 %', 포트폴리오: ps, 비교대상: bs, 월수익률상관: corr };
}
function renderAiExplain() {
  const box = $('#aiExplain', root);
  if (!box || !last) return;
  if (!hasKey()) { box.innerHTML = '<p class="cap ai-hint">seoks.app에서 열면 “왜 이 기간에 뒤졌는지”, “무엇이 어떤 상황에 강한지”를 Claude가 풀어 줘요.</p>'; return; }
  const a = last.ai;
  const head = `<div class="ai-head"><span class="ai-badge">Claude 해석</span>${a?.at ? `<span class="cap">${esc(a.at)} · ${esc(a.model)}</span>` : '<span class="cap">진단 카드는 정해진 규칙으로, 이건 Claude가 결과 숫자를 읽고 풀어 줘요</span>'}<span class="spacer"></span>
    <button class="btn small${a?.out ? ' ghost' : ' primary'}" type="button" id="aiGo">${a?.out ? '다시 해석' : '결과 해석 받기'}</button></div>`;
  let body = '';
  if (a?.loading) body = '<p class="cap">Claude가 결과를 읽는 중이에요… (10~30초)</p>';
  else if (a?.err) body = `<p class="cap t-bad">${esc(a.err)}</p>`;
  else if (a?.out) {
    const o = a.out;
    body = `${o.summary ? `<p class="ai-sum">${esc(o.summary)}</p>` : ''}
      ${o.gaps?.length ? `<h4>앞서고 뒤진 구간과 이유</h4><ul class="ai-list">${o.gaps.map((g) => `<li><b>${esc(g.when)}</b> · ${esc(g.who)} vs ${esc(g.vs)} <span class="${/^[−-]/.test(g.diff || '') ? 'down' : 'up'}">${esc(g.diff || '')}</span><br>${esc(g.why)}</li>`).join('')}</ul>` : ''}
      ${o.regimes?.length ? `<h4>무엇이 어떤 상황에 강한가</h4><div class="ai-regimes">${o.regimes.map((g) => `<div class="ai-reg"><b>${esc(g.who)}</b><span><i class="t-good">강함</i> ${esc(g.strong)}</span><span><i class="t-bad">약함</i> ${esc(g.weak)}</span></div>`).join('')}</div>` : ''}
      ${o.watch?.length ? `<h4>확인해 볼 것</h4><ul class="ai-list">${o.watch.map((w) => `<li>${esc(w)}</li>`).join('')}</ul>` : ''}`;
  }
  box.innerHTML = `${head}${body}<details class="ai-sent"><summary>보내는 내용 보기</summary><p class="cap">아래 결과 숫자만 Anthropic으로 보내요. 내 자산·계좌는 보내지 않아요.</p><pre>${esc(JSON.stringify(aiPayload(), null, 1))}</pre></details>`;
  $('#aiGo', box).onclick = async () => {
    const mine = last;
    mine.ai = { loading: true };
    renderAiExplain();
    try {
      const out = await aiExplainBacktest(aiPayload());
      const d = new Date();
      mine.ai = { out, at: `${d.getMonth() + 1}월 ${d.getDate()}일 ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`, model: modelFor('explain') };
    } catch (e) { mine.ai = { err: `해석하지 못했어요: ${e.message}` }; }
    if (last === mine) renderAiExplain();
  };
}

async function renderDiagnosis() {
  const box = $('#diagCards', root);
  const { runs, bench } = last;
  const r0 = runs[0];
  const gen = last;
  // 1) 진단: 문제만 짧게(고갈이면 끝까지 버티는 인출액을 계산해 붙임)
  const cards = diagnose(r0, bench, { altStyle: settings().altStyle, fmtMoney: money });
  box.innerHTML = cards.length
    ? cards.map((c, ci) => `<div class="rcard" data-ci="${ci}"><span class="st ${c.level}">${{ warning: '⚠ 경고', caution: '! 주의', info: 'ⓘ 참고' }[c.level]}</span><h4>${esc(c.title)}</h4><p class="why">${esc(c.why)}</p>${c.id === 'B10' ? '<div class="alts"><p class="cap">버틸 수 있는 인출액 계산 중…</p></div>' : ''}</div>`).join('')
    : `<div class="rcard"><span class="st good">양호</span><h4>큰 경고는 없어요</h4><p class="why">최대 낙폭 ${fmtPct(r0.m.mdd)}, 변동성 ${fmtPct(r0.m.vol)}${bench ? `, ${esc(shortBench(bench.key))} 대비 ${fmtPp(r0.m.excessCagr)}` : ''}.</p></div>`;
  const b10 = cards.findIndex((c) => c.id === 'B10');
  if (b10 >= 0) {
    try {
      const out = await evaluateAlt(r0, { kind: 'solveWithdraw' }, bench);
      if (gen !== last) return;
      const el = $(`.rcard[data-ci="${b10}"] .alts`, root);
      if (el) { el.innerHTML = `<p class="why">인출을 <b>${money(out.withdraw)}</b>로 줄이면 끝까지 버텨요(연 ${fmtPct(out.m.cagr)}).</p><div class="row"><button class="btn small" type="button" data-wd>이 인출액으로 비교</button></div>`; $('[data-wd]', el).onclick = () => addAltPortfolio(out.strat, `인출 ${money(out.withdraw)}`); }
    } catch (e) { console.warn(e); }
  }
  // 2) 목표별 대안 4가지
  const A = $('#alt4', root);
  if (!A) return;
  A.innerHTML = '<div class="alt4-head"><b>이렇게 바꿔 보면</b><span class="cap" id="alt4Prog">후보를 계산하는 중…</span></div>';
  let out;
  try {
    out = await findAlternatives(r0, bench, { onProgress: (i, n) => { const el = $('#alt4Prog', root); if (el && gen === last) el.textContent = `후보 ${i}/${n}개 계산 중…`; } });
  } catch (e) { console.warn(e); A.innerHTML = ''; return; }
  if (gen !== last) return;
  const base = out.base;
  const G_COLOR = { sharpe: '--compare-3', vol: '--compare-4', mdd: '--compare-5', cagr: '--compare-6' };
  const pp = (d) => `${d >= 0 ? '+' : '−'}${(Math.abs(d) * 100).toFixed(1)}%p`;
  const cell = (lb, v, d, good, on) => {
    const tone = Math.abs(d) < 1e-9 ? '' : good ? 't-good' : 't-bad';
    return `<div class="${on ? 'on' : ''}"><dt>${lb}</dt><dd><b>${v}</b><small class="${tone}">${d === null ? '' : lb === '샤프 지수' ? `${d >= 0 ? '+' : '−'}${Math.abs(d).toFixed(2)}` : pp(d)}</small></dd></div>`;
  };
  A.innerHTML = `<div class="alt4-head"><b>이렇게 바꿔 보면</b><span class="cap">지금 전략: 연 ${fmtPct(base.cagr)} · 최대 낙폭 ${fmtPct(base.mdd)} · 변동성 ${fmtPct(base.vol)} · 샤프 ${base.sharpe.toFixed(2)} — 비중·리밸런싱·ETF 섞기·하락장 쉬기(6·10·12개월선) 후보 ${out.tried}개를 같은 기간으로 계산했어요</span></div>
    <div class="alt4">${ALT_GOALS.map((g) => {
      const p = out.picks[g.id];
      const color = css(G_COLOR[g.id]) || seriesColor(3);
      if (!p) return `<article class="alt4-card none" style="--c:${color}"><header><span class="alt4-goal">${g.label}</span></header><h4>지금 전략이 후보 중 가장 나아요</h4><p class="cap">${out.tried}개 후보 중 ${g.short}을(를) 더 좋게 만든 것이 없었어요.</p></article>`;
      const m = p.m;
      return `<article class="alt4-card" data-g="${g.id}" style="--c:${color}">
        <header><span class="alt4-goal">${g.label}</span><button class="btn small alt4-plot" type="button" data-plot="${g.id}" aria-pressed="${altPlot.has(g.id)}"><i style="${dashSw(color)}"></i><span>${altPlot.has(g.id) ? '그래프에서 빼기' : '그래프에 표시'}</span></button></header>
        <h4>${esc(p.label)}</h4>
        <p class="cap alt4-detail">${esc(altDetail(p))}</p>
        <dl class="alt4-m">${cell('연환산 수익률', fmtPct(m.cagr), m.cagr - base.cagr, m.cagr >= base.cagr, g.id === 'cagr')}${cell('최대 낙폭', fmtPct(m.mdd), m.mdd - base.mdd, m.mdd >= base.mdd, g.id === 'mdd')}${cell('변동성', fmtPct(m.vol), m.vol - base.vol, m.vol <= base.vol, g.id === 'vol')}${cell('샤프 지수', m.sharpe.toFixed(2), m.sharpe - base.sharpe, m.sharpe >= base.sharpe, g.id === 'sharpe')}</dl>
        <footer>${p.strat ? `<button class="btn small ghost" type="button" data-cmp="${g.id}">이 대안으로 비교</button>` : ''}${p.approx ? '<span class="cap">월간 혼합 근사</span>' : ''}${p.relaxed ? '<span class="cap">다른 지표를 조금 양보한 안</span>' : ''}${p.id.startsWith('tm-') ? '<span class="cap">6·10·12개월선 중 이 기간에 가장 잘 맞은 길이라, 다른 시기엔 달라질 수 있어요</span>' : ''}</footer>
      </article>`;
    }).join('')}</div>
    <p class="cap">같은 과거 기간에 맞춰 고른 대안이라 미래에도 같은 효과를 보장하지는 않아요. 낮추기 대안은 수익률이 지금의 75% 아래로 떨어지지 않는 것, 수익률 대안은 낙폭이 5%p 넘게 깊어지지 않는 것 중에서 골랐어요.</p>`;
  $$('[data-plot]', A).forEach((b) => { b.onclick = () => toggleAltPlot(b.dataset.plot, out.picks[b.dataset.plot], css(G_COLOR[b.dataset.plot])); });
  $$('[data-cmp]', A).forEach((b) => { b.onclick = () => { const p = out.picks[b.dataset.cmp]; addAltPortfolio(p.strat, p.label, { goal: b.dataset.cmp, detail: altDetail(p), btn: b }); }; });
  // 지금 비교 중인 대안 카드 표시
  const pr = altPair();
  if (pr && altCmp.goal) { const b = $(`[data-cmp="${altCmp.goal}"]`, A); if (b) { b.textContent = `P${pr.a.i + 1}로 비교 중 · 위에서 보기 ↑`; b.classList.add('on'); b.onclick = () => $('#altCmp', root)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); } }
  altPicks = out.picks; altColors = G_COLOR;
}
let altPicks = {}, altColors = {};
function altDetail(p) {
  if (p.approx) return `지금 전략 ${100 - p.pct}% + ${label(p.key)} ${p.pct}%를 매달 맞춰 섞은 결과`;
  const s = p.strat;
  const tail = s.timing?.kind ? ` · ${s.timing.sell?.n || 10}${s.timing.sell?.unit === 'd' ? '일' : '개월'}선 아래면 쉬기` : '';
  if (s.kind === 'rank') return `${pfText({ kind: 'rank', rank: s.rank })} · ${REB[s.rebalance] || s.rebalance} 바꾸기${tail}`;
  const tot = s.assets.reduce((t, a) => t + +a.w, 0) || 1;
  return `${s.assets.map((a) => `${short(a.key)} ${Math.round(+a.w / tot * 100)}`).join(' · ')} · 리밸런싱 ${s.rebalance === 'band' ? `밴드 ${s.band?.abs ?? 5}%p` : REB[s.rebalance] || s.rebalance}${tail}`;
}
/** 대안을 위 성장 그래프에 겹쳐 그리거나 뺌 */
function toggleAltPlot(g, p = altPicks[g], color = css(altColors[g] || '--compare-3')) {
  if (altPlot.has(g)) altPlot.delete(g);
  else if (p) {
    const goal = ALT_GOALS.find((x) => x.id === g);
    const data = p.res.days ? Array.from(p.res.days, (d, j) => [d * 864e5, p.res.value[j]]) : p.res.monthly.map((x) => [Date.UTC(Math.floor(x.ym / 100), x.ym % 100, 0), x.v]);
    altPlot.set(g, { name: `대안·${goal.short}: ${p.label}`.slice(0, 34), short: `대안·${goal.short}`, color, data, m: p.m });
  }
  drawGrowth();
  $$('[data-plot]', root).forEach((b) => { const on = altPlot.has(b.dataset.plot); b.setAttribute('aria-pressed', String(on)); const t = b.querySelector('span'); if (t) t.textContent = on ? '그래프에서 빼기' : '그래프에 표시'; });
}
function dumbbell(rows) {
  return `<div class="dumb">${rows.map(([n, a, b]) => {
    const lo = Math.min(a, b, 0), hi = Math.max(a, b, 0.0001); const pos = (v) => ((v - lo) / (hi - lo || 1)) * 100;
    return `<span class="lb">${n}</span><span class="vals"><span>${fmtPct(a)}</span><span class="track"><i class="ln" style="left:${Math.min(pos(a), pos(b))}%;width:${Math.abs(pos(a) - pos(b))}%"></i><i class="a" style="left:${pos(a)}%"></i><i class="b" style="left:${pos(b)}%"></i></span><b>${fmtPct(b)}</b></span>`;
  }).join('')}</div>`;
}
/**
 * 대안을 새 포트폴리오로 넣고 지금 전략과 같은 기간으로 다시 계산한 뒤, 결과 맨 위 '지금 vs 대안' 칸으로 이동.
 * 타이밍(하락장 쉬기)·밴드·리밸런싱 달까지 그대로 옮긴다(예전에는 타이밍이 빠져 지금 전략과 같게 나왔음).
 */
let altCmp = null; // {idx, name, goal, label, detail, fresh}
async function addAltPortfolio(strat, label, meta = {}) {
  const goal = ALT_GOALS.find((x) => x.id === meta.goal);
  const name = `대안${goal ? `·${goal.short}` : ''}: ${label}`.slice(0, 26);
  const p = newPortfolio(name);
  Object.assign(p, {
    kind: strat.kind, assets: structuredClone(strat.assets || []), rank: structuredClone(strat.rank || p.rank), rebalance: strat.rebalance,
    band: structuredClone(strat.band || p.band), rebMonth: strat.rebMonth, timing: strat.timing?.kind ? structuredClone(strat.timing) : null,
  });
  const baseI = last?.runs?.[0]?.i ?? 0;
  let idx = st.portfolios.findIndex((x, i) => i !== baseI && x.name === name);
  if (idx < 0 && st.portfolios.length < 3) { st.portfolios.push(p); idx = st.portfolios.length - 1; }
  else { if (idx < 0) idx = [2, 1, 0].find((i) => i !== baseI); st.portfolios[idx] = p; }
  active = idx;
  if (strat.feeBp != null) st.feeBp = strat.feeBp;
  altCmp = { idx, name, goal: meta.goal || null, label, detail: meta.detail || '', fresh: true };
  if (meta.btn) { meta.btn.disabled = true; meta.btn.textContent = '비교 계산 중…'; }
  toast(`대안을 P${idx + 1}로 넣어 지금 전략과 같은 기간으로 계산해요`);
  save(); renderSentence(); renderInput();
  await run();
  $('#altCmp', root)?.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
const W_LABEL = { equal: '같은 비중', mcap: '시총 비례', invvol: '변동성 반비례', rev: '매출 비례' };
const rebWord = (s) => (s.rebalance === 'band' ? `밴드 ${s.band?.abs ?? 5}%p` : (REB[s.rebalance] || s.rebalance));
/** 두 전략에서 바뀐 점을 한 줄씩: '종목 수 5개 → 3개' */
function stratDiff(a, b) {
  const out = [];
  if (a.kind !== b.kind) out.push(`${a.kind === 'rank' ? '규칙으로 고르기' : '직접 고르기'} → ${b.kind === 'rank' ? '규칙으로 고르기' : '직접 고르기'}`);
  if (a.kind === 'rank' && b.kind === 'rank') {
    const ra = a.rank, rb = b.rank, n = (r) => r.top - (r.from || 1) + 1;
    if (n(ra) !== n(rb)) out.push(`종목 수 ${n(ra)}개 → ${n(rb)}개`);
    else if ((ra.from || 1) !== (rb.from || 1)) out.push(`순위 ${ra.from || 1}~${ra.top}위 → ${rb.from || 1}~${rb.top}위`);
    if (ra.metric !== rb.metric || (ra.metric === 'mom' && (ra.lookback !== rb.lookback || (ra.skip || 0) !== (rb.skip || 0)))) out.push(`순위 기준 ${METRICS[ra.metric] || ra.metric} → ${METRICS[rb.metric] || rb.metric}`);
    if (ra.weighting !== rb.weighting) out.push(`비중 ${W_LABEL[ra.weighting] || ra.weighting} → ${W_LABEL[rb.weighting] || rb.weighting}`);
    if ((ra.maxW || null) !== (rb.maxW || null)) out.push(`한 종목 최대 ${ra.maxW ? `${ra.maxW}%` : '없음'} → ${rb.maxW ? `${rb.maxW}%` : '없음'}`);
    if (ra.group !== rb.group) out.push(`고를 곳 ${GROUPS[ra.group]} → ${GROUPS[rb.group]}`);
  }
  if (a.kind === 'static' && b.kind === 'static') {
    const tot = (s) => s.assets.reduce((t, x) => t + +x.w, 0) || 1;
    const wa = new Map(a.assets.map((x) => [x.key, (+x.w / tot(a)) * 100])), wb = new Map(b.assets.map((x) => [x.key, (+x.w / tot(b)) * 100]));
    for (const k of new Set([...wa.keys(), ...wb.keys()])) { const x = wa.get(k) || 0, y = wb.get(k) || 0; if (Math.abs(x - y) >= 0.5) out.push(`${short(k)} ${Math.round(x)}% → ${Math.round(y)}%`); }
  }
  if (rebWord(a) !== rebWord(b)) out.push(`리밸런싱 ${rebWord(a)} → ${rebWord(b)}`);
  const ta = a.timing?.kind ? timingText(a.timing) : '없음', tb = b.timing?.kind ? timingText(b.timing) : '없음';
  if (ta !== tb) out.push(`타이밍 ${ta} → ${tb}`);
  return out;
}
/** 대안 비교 중인지(대안 포트폴리오가 아직 그대로 있고 이번 결과에 들어 있을 때만) */
function altPair() {
  if (!altCmp || !last) return null;
  const p = last.st.portfolios[altCmp.idx];
  const b = last.runs[0], a = last.runs.find((x) => x.i === altCmp.idx);
  if (!p || p.name !== altCmp.name || !a || a === b) return null;
  return { b, a };
}
/** 결과 맨 위 '지금 전략 vs 대안' 칸 */
function altCmpHtml() {
  const pr = altPair();
  if (!pr) return '';
  const { b, a } = pr;
  const goal = ALT_GOALS.find((x) => x.id === altCmp.goal);
  const pp = (d) => `${d >= 0 ? '+' : '−'}${(Math.abs(d) * 100).toFixed(1)}%p`;
  const rows = [
    ['연환산 수익률', (m) => fmtPct(m.cagr), (x, y) => y.cagr - x.cagr, (d) => d > 0, pp],
    ['최종 금액', (m) => money(m.final), (x, y) => y.final / x.final - 1, (d) => d > 0, (d) => `${d >= 0 ? '+' : '−'}${fmtPct(Math.abs(d))}`],
    ['최대 낙폭', (m) => fmtPct(m.mdd), (x, y) => y.mdd - x.mdd, (d) => d > 0, pp],
    ['변동성', (m) => fmtPct(m.vol), (x, y) => y.vol - x.vol, (d) => d < 0, pp],
    ['샤프 지수', (m) => fmtNum(m.sharpe), (x, y) => y.sharpe - x.sharpe, (d) => d > 0, (d) => `${d >= 0 ? '+' : '−'}${Math.abs(d).toFixed(2)}`],
  ];
  const diff = stratDiff(b.strat, a.strat);
  let picks = '';
  const hb = b.res.rankHistory, ha = a.res.rankHistory;
  if (hb?.length && ha?.length) {
    const ymA = new Set(ha.map((x) => x.ym));
    const lastB = [...hb].reverse().find((x) => ymA.has(x.ym)) || hb.at(-1);
    const lastA = ha.find((x) => x.ym === lastB.ym) || ha.at(-1);
    const sb = new Set(lastB.picks.map((x) => x.key)), sa = new Set(lastA.picks.map((x) => x.key));
    const both = [...sb].filter((k) => sa.has(k)), onlyB = [...sb].filter((k) => !sa.has(k)), onlyA = [...sa].filter((k) => !sb.has(k));
    const list = (ks, cls) => (ks.length ? ks.map((k) => `<span class="hc-chip ${cls}">${esc(label(k))}</span>`).join('') : '<span class="cap">없음</span>');
    picks = `<div class="ac-picks"><div class="ac-picks-h"><b>${fmtYm(lastB.ym)} 말에 고른 종목</b><button class="btn small" type="button" id="acHold">달마다 나란히 보기 ↓</button></div>
      <div class="ac-pick-row"><span>둘 다</span><div>${list(both, '')}</div></div>
      <div class="ac-pick-row"><span><i style="background:${seriesColor(b.i)}"></i>지금만</span><div>${list(onlyB, 'only')}</div></div>
      <div class="ac-pick-row"><span><i style="background:${seriesColor(a.i)}"></i>대안만</span><div>${list(onlyA, 'only')}</div></div></div>`;
  } else if (b.res.timing || a.res.timing) {
    const n = (r) => (r.res.timing ? `${r.res.timing.nSell}번 쉬었다 돌아옴 · 투자 비율 ${fmtPct(r.res.timing.inRatio, 0)}` : '쉬지 않고 계속 투자');
    picks = `<div class="ac-picks"><div class="ac-pick-row"><span><i style="background:${seriesColor(b.i)}"></i>지금</span><div class="cap">${n(b)}</div></div><div class="ac-pick-row"><span><i style="background:${seriesColor(a.i)}"></i>대안</span><div class="cap">${n(a)}</div></div></div>`;
  }
  return `<section class="alt-cmp" id="altCmp" style="--ca:${seriesColor(a.i)}">
    <header><div><b>지금 전략과 대안 비교</b><span class="cap">${goal ? `‘${goal.label}’ 대안을 ` : '대안을 '}P${a.i + 1}로 넣어 같은 기간(${fmtYm(a.m.start)}~${fmtYm(a.m.end)})으로 계산했어요</span></div>
      <button class="btn small ghost" type="button" id="acEnd">비교 끝내기</button></header>
    ${diff.length ? `<div class="ac-diff"><span class="cap">바뀐 점</span>${diff.map((d) => `<span class="ac-chg">${esc(d)}</span>`).join('')}</div>` : ''}
    <div class="ac-body"><div class="tbl-wrap"><table class="tbl ac-tbl"><thead><tr><th></th><th class="num"><i class="ac-dot" style="background:${seriesColor(b.i)}"></i>지금 · P${b.i + 1}</th><th class="num"><i class="ac-dot" style="background:${seriesColor(a.i)}"></i>대안 · P${a.i + 1}</th><th class="num">차이</th></tr></thead><tbody>
      ${rows.map(([n, f, d, good, fmt]) => { const v = d(b.m, a.m); const tone = Math.abs(v) < 1e-9 ? '' : good(v) ? 't-good' : 't-bad'; return `<tr><td>${n}</td><td class="num">${f(b.m)}</td><td class="num"><b>${f(a.m)}</b></td><td class="num ${tone}">${fmt(v)}</td></tr>`; }).join('')}</tbody></table></div>
    ${picks}</div></section>`;
}
function wireAltCmp(R) {
  $('#acEnd', R)?.addEventListener('click', () => { const i = altCmp?.idx; altCmp = null; if (i != null && st.portfolios[i] && st.portfolios.length > 1) st.portfolios.splice(i, 1); active = 0; save(); renderSentence(); renderInput(); run(); });
  $('#acHold', R)?.addEventListener('click', () => { holdSel = 'pair'; subtab = 'holdings'; $$('#subtabs button', R).forEach((x) => x.setAttribute('aria-selected', String(x.dataset.k === 'holdings'))); renderSub(); $('#subtabs', R)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
}

function sendToPlan() {
  const r0 = last.runs[0];
  const roll = rolling(r0.res, 60).map((x) => x.r).sort((a, b) => a - b);
  const p25 = roll.length ? roll[Math.floor(roll.length * 0.25)] : null;
  const s = sheet(`<h3>노후 계획 ‘은퇴 전 수익률’로 쓸 값</h3><p class="cap">${esc(r0.strat.name)} · ${fmtYm(r0.m.start)}~${fmtYm(r0.m.end)}</p>
    <div class="stack">
      <button class="alt-chip" type="button" data-r="${r0.m.cagr}"><b>연 ${fmtPct(r0.m.cagr)}</b>이 기간 연환산 수익률 그대로</button>
      ${p25 != null ? `<button class="alt-chip" type="button" data-r="${p25}"><b>연 ${fmtPct(p25)}</b>보수적: 5년 롤링 수익률 하위 25%</button>` : ''}
      <button class="alt-chip" type="button" data-r="${r0.m.cagr * 0.7}"><b>연 ${fmtPct(r0.m.cagr * 0.7)}</b>연환산 수익률의 70%</button>
    </div>
    ${r0.m.months < 60 || r0.m.cagr > 0.15 ? `<p class="sentence-note">⚠ ${r0.m.months < 60 ? '5년이 안 되는 기간의 수익률이에요.' : `연 ${fmtPct(r0.m.cagr)}은 장기 가정으로 쓰기엔 높아요.`} 보수적인 값을 권해요.</p>` : ''}
    <div class="actions"><button class="btn" type="button" data-close>닫기</button></div>`);
  $('[data-close]', s.root).onclick = s.close;
  $$('[data-r]', s.root).forEach((b) => { b.onclick = () => { window.dispatchEvent(new CustomEvent('plan:set-rate', { detail: { rate: +b.dataset.r * 100, source: r0.strat.name } })); s.close(); location.hash = '#plan'; }; });
}

function exportCsv() {
  const list = seriesList();
  const r0 = list[0].res;
  const lines = [['날짜', ...list.map((s) => s.name)].join(',')];
  const maps = list.map((s) => new Map(Array.from(s.res.days, (d, j) => [d, s.res.value[j]])));
  for (const d of r0.days) lines.push([new Date(d * 864e5).toISOString().slice(0, 10), ...maps.map((m) => (m.get(d) ?? '').toString())].join(','));
  const blob = new Blob(['﻿' + lines.join('\n')], { type: 'text/csv' });
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = 'seoks-stock-backtest.csv'; a.click();
}

export function currentState() { return st; }
void debounce; void dayToYm; void altStrategy; void arrow; void fmtYmKo;
