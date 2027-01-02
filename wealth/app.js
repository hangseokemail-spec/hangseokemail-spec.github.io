// 석스 자산관리사 (seoks.app/wealth/) — 2026-12-10 03:33 석스님 "단순하게 … 캡처 올리면 거기에 대해서만 분석"
// 화면 넷(12/10 2판): 계좌(모아보기 세 줄 + 계좌마다 판단 카드·표·도넛·바뀐 기록) · 올리기(캡처·거래 내역·메시지 → 장부) · 기록 · 백테스트(앱 안)
// - 2판: 정본은 서버 장부(GET·POST /api/wealth/book — 비공개 seoks-ledger wealth/db). 금고 v2는 이 기기 사본과 못 보낸 것(outbox). 판단 기본은 장부 판단(구독 Claude), 앱 API 판단은 '지금 바로(API)' 단추만.
// - 자료: Seok's Stock 계정 금고의 'ss.wealth' 안 v2 칸만 읽고 쓴다({accounts, judgments}). Stock '내 자산'(ss.holdings)과 옛 ss.wealth 칸(tx·family 등)은 건드리지 않고 그대로 둔다.
// - 가격·수익률·합계는 늘 코드(Stock 시세 DB + 장중 값). Claude는 캡처 읽기와 판단에만 — 판단은 보유(종목·수량)가 바뀔 때만, 금액·계좌 이름은 보내지 않고 비중만.
// - Claude 키: Stock 설정의 키(금고 안 ss.priv)로 브라우저에서 직접.
// Stock 모듈의 export 이름에 기대므로 stock/CLAUDE.md에 '자산관리사가 씀'을 적어 둠.
// ★ 고친 뒤 꼭: node --input-type=module --check < wealth/app.js (12/9 한 줄 주석이 코드를 삼켜 로그인이 안 되던 일 — 그냥 node --check는 못 잡음). 줄 중간 // 주석 금지, /* */ 쓰기.
import { restoreSession, login, logout, currentUser, PERSONAL, wasMoved } from '../stock/js/core/auth.js';
import { settings, saveSettings, store } from '../stock/js/ui/dom.js';
import { loadUniverse, assetInfo, loadPx, searchAssets } from '../stock/js/core/data.js';
import { valuate, mergeByKey, riskCheck, toBacktestAssets, ensureKrAll, matchName, infoOf, fxNow, uid, priceDates, periodPerf, benchPerf } from '../stock/js/core/holdings.js';
import { dayToYmd } from '../stock/js/core/dates.js';
import { fmtMoney, fmtPrice, fmtPct, esc } from '../stock/js/ui/format.js';
import { roles, callClaude, escalate, tech, fundamentals, sentiment, twins } from './brain.js?v=20261230m';
import { BOOK, getBook, warmBook, postBook, flushOutbox, accountsFromBook, topLines, judgeCard, bindJudgeCard, historyHtml, renderBacktestIn, enablePush, pushState, alertsHtml, fmtWhen, markSeenJ, askHtml, sendAsk, getAsk } from './book.js?v=20261231f';
import { dividendForecast } from '../stock/js/core/holdings.js';
import { judgmentFor, judgeTab, bindJudgeTab, pickTab, bindBt, actTab, bindActTab, mixHtml, overlapLine, weeklyCheck, divBars, donutHtml, divPanel, refreshAct, refreshPick, stanceBand } from './panels.js?v=20261231f';
import { duelScreen, VIEWS } from './duel.js?v=20261224f';
import { askMode, askScreen, bindAsk, showAsk } from './today.js?v=20261231f';
import { renderPb, gateOf, pbState } from './pb.js?v=20261231f';
import { renderLook, openEdit, editing } from './look.js?v=20270102a';
import { pull as pullLive, live, ysym } from './live.js?v=20261225b';
import { mkOf, isOpen, every, goodFx, prevDay, closeOn, assetOf, stampOf } from './total.js?v=20261225b';
import { watchCos } from './colink.js?v=20261211b';
import { perfStrip, bindPerf, calStrip, bindCal, bindCheck, bindCrisis } from './extra.js?v=20261231f';

const WKEY = 'ss.wealth';
PERSONAL.add(WKEY);
const AX_PROXY = { ai: 'QQQ', semi: 'SOXX', cyber: 'CIBR' };
/* 12/11 22:13 물어보기 탭 뺌 → 22:18 석스님 "질문하기에 클로드 api 붙여서 바로 답하게 … 오퍼스 2명 협의체로" — 서버 API 협의체로 되살림 */
const TABS = ['today', 'acc', 'why', 'goal', 'perf', 'order', 'reason', 'port', 'account', 'judge', 'pick', 'act', 'ask', 'upload', 'history', 'backtest', 'report'];
const SCOPED = ['account', 'judge', 'pick', 'act'];
const LOOK = ['today', 'acc', 'why', 'goal', 'perf']; /* 첫 화면 다섯(12/25 석스님 시안) — 그리기는 look.js와 look/ */
const DEEP = { order: 'acc', reason: 'why' }; /* 주문 순서·종목별 이유는 12/24 화면(pb.js)을 그대로 쓴다. 추천 화면의 단추로만 들어간다 */
const PB = [...LOOK, ...Object.keys(DEEP)]; /* 이때는 옛 모양(data-old) 셋을 끈다 */
const FRONT = [...LOOK, 'port', 'ask']; /* 범위 막대 하나를 네 탭이 같이 씀(12/11 화면 개편) */
const KEEP = 20; /* 계좌마다 남기는 판단 수 */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const main = $('#main');
/* 휴대폰에서 표를 카드처럼 쌓을 때 칸 이름 붙이기 */
new MutationObserver(() => { for (const c of document.querySelectorAll('.stack td:not([data-l])')) { let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan; c.dataset.l = c.closest('table').rows[0].cells[i]?.textContent || ''; } }).observe(main, { childList: true, subtree: true });

let D = { accounts: [], judgments: {}, outbox: [] }, AXES = null, draft = null, tab = 'account', btFill = null, btAlt = null, pricedAt = null;
/* 기업 이름 → TOP100 분석 새 탭(12/11 석스님 — 판단·추천·행동 요령·물어보기 탭, 공개 /top100/data만 읽음) */
watchCos(main, () => ['judge', 'pick', 'act', 'ask'].includes(tab));
const pct = (x, d = 1) => fmtPct(x, d);
const chg = (x, d = 1) => fmtPct(x, d, true); /* 오르내림은 부호까지(색만으로 구분하지 않게) */
const dcls = (x) => (x > 0 ? 'up' : x < 0 ? 'down' : '');
const fmtAt = (iso, from = 0) => { const d = new Date(iso); if (isNaN(d)) return String(iso || ''); const p = (x) => String(x).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`.slice(from); };
const today = () => fmtAt(new Date()).slice(0, 10);
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('on'), 3200); }

// ------------------------------------------------------------------ 저장(금고 ss.wealth.v2)
function loadD() { const v = (store(WKEY) || {}).v2 || {}; return { accounts: v.accounts || [], judgments: v.judgments || {}, outbox: v.outbox || [], localOld: v.localOld || null, migratedAt: v.migratedAt || null }; }
function saveD() { const w = store(WKEY) || {}; w.v2 = { ...D, at: new Date().toISOString() }; store(WKEY, w); }
let scope = (() => { try { return localStorage.getItem('wealth.scope2') || 'all'; } catch { return 'all'; } })();
const setScope = (id) => { scope = id; try { localStorage.setItem('wealth.scope2', id); } catch { /* 없음 */ } };
const accOf = (id) => D.accounts.find((a) => a.id === id) || null;
const fixScope = () => { if (scope !== 'all' && !accOf(scope)) setScope('all'); if (scope === 'all' && D.accounts.length === 1) scope = D.accounts[0].id; };
const hasAny = (a) => (a.holdings || []).length > 0 || !!(a.cash?.KRW || a.cash?.USD);
/** Stock 평가 함수가 받는 모양으로(읽기 전용 — 저장은 하지 않음) */
const asH = () => ({ accounts: D.accounts.map((a) => ({ id: a.id, name: a.name, type: 'other', owner: '나', cash: a.cash || {} })), holdings: D.accounts.flatMap((a) => (a.holdings || []).map((h, i) => ({ ...h, ...(!h.manualPrice && !infoOf(h.key) && live(h.key) ? { manualPrice: live(h.key).p } : {}), id: `${a.id}-${i}`, account: a.id }))) });
const hash = (s) => { let x = 5381; for (let i = 0; i < s.length; i++) x = ((x * 33) ^ s.charCodeAt(i)) >>> 0; return `${s.length}-${x.toString(36)}`; };
/** 보유 지문 — 종목·수량만(가격·평균단가·현금은 빼서, 시세가 움직여도 판단을 다시 부르지 않게) */
function fpOf(sc) {
  const m = {};
  for (const a of D.accounts) if (sc === 'all' || a.id === sc) for (const h of a.holdings || []) m[h.key] = +((m[h.key] || 0) + (+h.qty || 0)).toFixed(6);
  const s = Object.entries(m).map(([k, q]) => `${k}:${q}`).sort().join('|');
  return s ? hash(s) : '';
}
function axisOf(key, name = '') {
  if (String(key).startsWith('CASH_')) return 'cash';
  for (const ax of ['semi', 'cyber', 'ai']) if (AXES?.[ax]?.watch?.includes(key)) return ax;
  const it = infoOf(key) || {}, g = it.g || '', n = `${it.n || ''} ${name}`;
  if (g === '반도체' || /반도체|semiconductor/i.test(n)) return 'semi';
  if (g === '사이버보안' || /보안|사이버|cyber|security/i.test(n)) return 'cyber';
  if (g === '빅테크' || /인공지능|빅테크|나스닥100|테크TOP|\bAI\b/i.test(n)) return 'ai';
  return 'other';
}

// ------------------------------------------------------------------ 시장 쪽 자료(공개 파일)
const subN = (s, nums) => String(s || '').replace(/\{\{(n\d+)\}\}/g, (_, k) => nums?.[k]?.d ?? '');
async function loadBrief() {
  const idx = await getJson('/core/brief/editions/index.json');
  const ed = idx.editions?.[0]?.edition;
  if (!ed) throw new Error('발행된 브리프 없음');
  return getJson(`/core/brief/editions/${ed}.json`);
}
async function loadThesis() { try { return await getJson('/core/thesis/status.json'); } catch { return { axes: {} }; } }
async function axisTrend(ax) {
  const key = AX_PROXY[ax];
  try {
    const p = await loadPx(key), c = p.close, n = c.length;
    if (n < 160) return null;
    const ma = (i) => { let s = 0; for (let j = i - 149; j <= i; j++) s += c[j]; return s / 150; };
    let below = 0; for (let i = n - 1; i >= 150 && c[i] < ma(i); i--) below++;
    const back = (d) => c[Math.max(0, n - 1 - d)];
    return { key, name: assetInfo(key)?.n || key, last: c[n - 1], m1: c[n - 1] / back(21) - 1, m3: c[n - 1] / back(63) - 1, vsMa: c[n - 1] / ma(n - 1) - 1, weeksBelow: Math.floor(below / 5) };
  } catch { return null; }
}
async function marketCtx() {
  let B = null; try { B = await loadBrief(); } catch { /* 없음 */ }
  const T = await loadThesis();
  const tr = Object.fromEntries(await Promise.all(['ai', 'semi', 'cyber'].map(async (a) => [a, await axisTrend(a)])));
  const nums = B?.nums || {};
  const S = (await sentiment(B).catch(() => null)) || {}; const { _short, ...sent } = S;
  return { B, nums, _short,
    sentiment: sent,
    thesis: Object.fromEntries(Object.entries(T.axes || {}).map(([a, t]) => [a, { thesis: t.thesis, made: t.made, indicators: (t.indicators || []).map((i) => `${i.name}: ${i.status}`) }])),
    axis_price: Object.fromEntries(Object.entries(tr).map(([a, x]) => [a, x && { etf: x.key, m1_pct: +(x.m1 * 100).toFixed(1), m3_pct: +(x.m3 * 100).toFixed(1), vs_ma150_pct: +(x.vsMa * 100).toFixed(1), weeks_below_ma150: x.weeksBelow }])),
    brief: B && { edition: B.edition, asof: B.asof, regime: B.brief?.regime && { name: B.brief.regime.name, why: subN(B.brief.regime.why, nums) }, seats: (B.brief?.seats || []).map((s) => ({ seat: s.seat, line: subN(s.line, nums), conf: s.conf })),
      signals: (B.brief?.signals || []).map((s) => subN(`${s.what} — ${s.why}`, nums)), noise: (B.brief?.noise || []).map((s) => subN(s.what, nums)),
      ifthen: (B.brief?.ifthen || []).map((c) => `${c.if} → ${c.then} (~${c.by})`), hot: (B.front?.hot || []).map((h) => ({ title: h.title, axis: h.axis, meaning: subN(h.meaning, nums).slice(0, 500), wrong_if: subN(h.wrong_if || '', nums).slice(0, 300) })),
      calendar: B.front?.cal_look, contra: subN(B.front?.contra?.text || '', nums).slice(0, 900), debate: B.front?.debate?.q },
  };
}

// ------------------------------------------------------------------ 시세 최신화(코드 — API 안 씀)
const ymdIn = (ts, tz) => { const o = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(ts * 1000)).map((x) => [x.type, x.value])); return +`${o.year}${o.month}${o.day}`; };
/* 12/25 석스님 "시세 갱신은 빠르게 … 환율 잘 반영하고": 지금 값과 환율을 한 번에 먼저 받고, 하루 몇 번 바뀌는 시세 목록은 뒤에서 따로 받는다(전에는 목록과 환율을 차례로 다 받은 뒤에야 지금 값을 물었음).
   환율도 시세와 같은 길(1분 안의 값)로 받는다. 전에 쓰던 공개 환율은 하루 한 번짜리라 뺐다. 가격 규칙은 total.js 머리말 */
const FXK = 'FX_USDKRW';
let pricing = null, slowAt = 0, restAt = 0, fxBase = null, fxMark = null;
const heldKeys = () => [...new Set(D.accounts.flatMap((a) => (a.holdings || []).map((h) => h.key)))];
const infoAny = (k) => assetInfo(k) || infoOf(k);
/** 받아 둔 지금 값을 시세 목록에 얹음 — 저장된 날보다 새 날이거나 같은 날일 때만. 환율은 말이 되는 값일 때만 */
function applyLive() {
  for (const k of heldKeys()) {
    const it = infoAny(k), q = live(k);
    if (!it || !q) continue;
    const d = +q.d.replace(/-/g, '');
    if (d >= (it.e || 0)) Object.assign(it, { p: q.p, pp: q.pc > 0 ? q.pc : it.pp, e: d });
  }
  const f = assetInfo(FXK), q = live(FXK);
  if (!f) return;
  fxBase ??= f.p;
  if (goodFx(q, fxBase, Date.now())) { Object.assign(f, { p: q.p, pp: q.pc > 0 && Math.abs(q.pc / q.p - 1) <= 0.06 ? q.pc : f.pp, e: +ymdIn(q.at, 'Asia/Seoul') }); fxMark = q.at; }
  if (fxPrev?.v > 0 && fxPrev.day === usDay()) f.pp = fxPrev.v;
}
/* 미국 주가의 직전 종가와 같은 날의 환율 — 둘의 날이 어긋나면 '지난 종가보다'의 원화 금액이 틀린다 */
let fxPrev = null;
const usDay = () => heldKeys().reduce((m, k) => { const it = infoAny(k); return it && mkOf(ysym(k, it)) === 'us' ? Math.max(m, it.e || 0) : m; }, 0);
async function pullFxPrev() {
  const day = usDay(); if (!day || fxPrev?.day === day) return;
  const L = (p) => [...p.day].map((d, i) => [dayToYmd(d), p.close[i]]), [spy, fx] = await Promise.all([loadPx('SPY'), loadPx(FXK)]);
  const was = prevDay(L(spy).map((x) => x[0]), day), v = was && closeOn(L(fx), was);
  if (v > 0) { fxPrev = { day, v }; applyLive(); }
}
/** 하루 몇 번 바뀌는 것 — 시세 목록 새 판(바뀌지 않았으면 304)과 국내 전 종목 값 */
async function pullSlow() {
  const keys = heldKeys();
  let ok = false;
  await Promise.all([
    (async () => {
      const j = await (await fetch('/stock/data/universe.json', { cache: 'no-cache', signal: AbortSignal.timeout(2e4) })).json();
      const m = new Map(j.items.map((x) => [x.k, x]));
      for (const k of keys) { const it = assetInfo(k), n = m.get(k); if (it && n?.p && ((n.e || 0) > (it.e || 0) || !it.p)) Object.assign(it, { p: n.p, pp: n.pp, e: n.e }); }
      const f = assetInfo(FXK), n = m.get(FXK); if (n?.p) { fxBase = n.p; if (f && (!fxMark || Date.now() / 1000 - fxMark > 4 * 86400)) { Object.assign(f, { p: n.p, pp: n.pp, e: n.e }); fxMark = null; } }
      ok = true;
    })().catch(() => {}),
    /* 국내 개별주는 시세 목록 값이 비어 있을 수 있어 전 종목 목록 값으로 채움 */
    ensureKrAll().then((kr) => { for (const k of keys) { const it = assetInfo(k), v = kr.get(k); if (it && !it.p && v?.price) it.p = v.price; } }).catch(() => {}),
  ]);
  applyLive();
  if (ok) pricedAt = new Date();
  return ok;
}
function refreshPrices() {
  if (pricing) return pricing;
  pricing = (async () => {
    const keys = heldKeys(), now = Date.now();
    if (!keys.length && !BOOK.data) return;
    const slow = now - slowAt > 29e4 ? (slowAt = now, pullSlow()) : null;
    /* 보유 종목과 환율 먼저. 걸어 둔 조건과 추천 비교에 드는 종목은 15초마다 뒤에서 */
    if (now - restAt > 14e3) {
      restAt = now;
      const cmp = BOOK.data?.perf?.model?.compare, had = new Set(keys);
      const rest = [...(BOOK.data?.triggers || []).filter((t) => !t.state || /대기|발동|확인/.test(t.state)).map((t) => t.target), ...(cmp?.items || []).flatMap((it) => Object.keys(it.lw || {}))].filter((k) => !had.has(k));
      if (rest.length) pullLive(rest, infoAny).then((n) => { if (n && tab === 'act') refreshAct(main); if (n && tab === 'pick') refreshPick(main); }).catch(() => {});
    }
    if (await pullLive([...keys, FXK], infoAny)) { applyLive(); pricedAt = new Date(); } else await slow; /* 지금 값을 못 받으면 저장된 시세로 */
    pullFxPrev().catch(() => {});
  })().finally(() => { pricing = null; });
  return pricing;
}
/** 가진 시장마다 지금 열려 있는지와 값의 때. 휴장일과 반일장은 새 체결이 없는 것으로 안다 */
function marks() {
  const M = {};
  for (const k of heldKeys()) { const it = infoAny(k); if (!it) continue; const mk = mkOf(ysym(k, it)), q = live(k), m = (M[mk] ||= { mk, at: null, day: 0 }); if (q) m.at = Math.max(m.at || 0, q.at); m.day = Math.max(m.day, it.e || 0); }
  return ['us', 'kr'].filter((k) => M[k]).map((k) => ({ ...M[k], open: isOpen(k, Date.now(), M[k].at) }));
}
const marketOpen = () => { const L = marks(); return L.length ? L.some((x) => x.open) : isOpen('us', Date.now()) || isOpen('kr', Date.now()); };
/** 총자산 한 묶음 — 화면(pb.js)은 이것만 읽어 그린다. id는 'all' 또는 계좌. 계산은 total.js */
function asset(id) {
  const v = view(id).v, M = marks(), f = fxNow();
  return { ...assetOf(v), fx: { now: f.now, at: fxMark, date: f.date }, stamp: stampOf(M, { now: f.now, at: fxMark, date: f.date }, Date.now()), closed: !M.some((x) => x.open) };
}
/* 화면을 누르고 있는 동안에는 다시 그리지 않는다(5초마다 그리므로 누르던 단추가 바뀌어 눌림이 사라지지 않게) */
let pressAt = 0, pressing = false, drawnPx = '';
addEventListener('pointerdown', () => { pressing = true; pressAt = Date.now(); }, true);
for (const e of ['pointerup', 'pointercancel']) addEventListener(e, () => { pressing = false; pressAt = Date.now(); }, true);
const pxSig = () => { const r = (x) => (x == null ? '' : +(+x).toPrecision(6)); return [r(fxNow().now), r(fxNow().prev), marketOpen(), ...heldKeys().map((k) => { const it = infoAny(k); return `${r(it?.p)}/${r(it?.pp)}`; })].join(); };
async function tickPrices() {
  if (document.hidden || !currentUser()) return;
  await refreshPrices();
  if (Date.now() - pressAt < (pressing ? 8e3 : 500)) return;
  if (tab === 'account' && $('#live') && !$('#renF') && drawnPx !== pxSig()) { drawLive(); drawnPx = pxSig(); } /* 이름 고치는 중엔 다시 그리지 않음 */
  if (PB.includes(tab) && drawnPx !== pxSig()) renderFour(); /* 비중·수익률·금액만 지금 값으로. 판단과 조건은 확정 종가로 낸 것 그대로 */
  if (tab === 'act') refreshAct(main);   /* 12/15 행동 요령 거리·단계·말을 지금 값으로 */
  if (tab === 'pick') refreshPick(main); /* 12/15 추천 수익률 비교·추천 뒤 숫자를 지금 값으로 */
}

// ------------------------------------------------------------------ 계산
function view(sc) {
  const v = valuate(asH(), sc && sc !== 'all' ? { account: sc } : {});
  const rows = mergeByKey(v.rows).filter((r) => r.value > 0 || r.qty > 0).map((r) => {
    const srcs = v.rows.filter((x) => x.key === r.key), known = srcs.filter((x) => !x.isCash && x.cost > 0);
    const kc = known.reduce((t, x) => t + x.cost, 0), kv = known.reduce((t, x) => t + x.value, 0), kq = known.reduce((t, x) => t + x.qty, 0);
    return { ...r, axis: axisOf(r.key, r.name), plPct: kc ? kv / kc - 1 : null, plWon: kc ? kv - kc : null, avg: kq && known[0].avg ? known.reduce((t, x) => t + x.avg * x.qty, 0) / kq : null };
  });
  return { v, rows };
}
/** 화면 통화 — 달러 계좌는 달러로(환율 움직임을 뺀 손익·등락), 나머지와 모아보기는 원화로 */
function totals(sc) {
  const { v, rows } = view(sc), a = accOf(sc), cur = a?.cur === 'USD' ? 'USD' : 'KRW', fx = v.fx.now;
  let day = v.day, prev = v.total - v.day;
  if (cur === 'USD') { day = v.rows.reduce((t, r) => t + (r.isCash || r.price == null || r.prev == null ? 0 : r.qty * (r.price - r.prev) * (r.cur === 'USD' ? fx : 1)), 0); prev = v.total - day; }
  return { v, rows, cur, fx, total: v.total, day, dayPct: prev > 0 ? day / prev : null, pl: v.pl, plPct: v.plPct };
}
const money = (krw, cur, fx, sign = false) => `<span class="money num">${esc(cur === 'USD' ? fmtMoney(krw / fx, 'USD', { plus: sign }) : fmtMoney(krw, 'KRW', { plus: sign }))}</span>`;
const px = (x, cur) => (x == null ? '–' : `<span class="num">${esc(fmtPrice(x, cur))}</span>`);
const qtyTxt = (q) => (+q).toLocaleString('ko-KR', { maximumFractionDigits: 4 });
const PAL = ['var(--c1)', 'var(--c2)', 'var(--c3)', 'var(--c4)', 'var(--c5)', 'var(--c6)', 'var(--c7)'];
function donut(rows) {
  const top = rows.slice(0, 7).map((r, i) => ({ n: r.name, w: r.weight, c: r.isCash ? 'var(--cash)' : PAL[i] }));
  const rest = rows.slice(7).reduce((t, r) => t + r.weight, 0);
  if (rest > 0.0005) top.push({ n: `그 밖 ${rows.length - 7}개`, w: rest, c: 'var(--other)' });
  const R = 70, C = 2 * Math.PI * R; let off = 0;
  const segs = top.map((s) => { const len = s.w * C, g = `<circle r="${R}" cx="90" cy="90" fill="none" stroke="${s.c}" stroke-width="26" stroke-dasharray="${Math.max(0, len - 1.5).toFixed(2)} ${(C - Math.max(0, len - 1.5)).toFixed(2)}" stroke-dashoffset="${(-off).toFixed(2)}" transform="rotate(-90 90 90)"/>`; off += len; return g; }).join('');
  return `<div class="donut-wrap"><svg viewBox="0 0 180 180" width="180" height="180" role="img" aria-label="종목별 비중"><circle r="${R}" cx="90" cy="90" fill="none" stroke="var(--line)" stroke-width="26"/>${segs}</svg>
    <ul class="legend">${top.map((s) => `<li><span class="dot" style="background:${s.c}"></span><span class="nm">${esc(s.n)}</span><b class="num">${pct(s.w)}</b></li>`).join('')}</ul></div>`;
}

// ------------------------------------------------------------------ 계좌 화면
/* 범위 막대: 모아보기 | 개별 계좌 ▾ | ＋ 계좌 추가(계좌 탭에서만) — 개별 계좌는 아래에서 올라오는 목록(계좌 종류로 묶음) */
const accGroup = (a) => (/연금|IRP|ISA|퇴직/i.test(`${a.name} ${a.kind || ''}`) ? '연금·IRP·ISA' : '일반·해외');
function scopeBar() {
  const accs = D.accounts, cur = accOf(scope), plus = tab === 'account';
  const groups = {}; for (const a of accs) (groups[accGroup(a)] = groups[accGroup(a)] || []).push(a);
  return `<nav class="scopebar" id="scopebar" aria-label="범위">${accs.length > 1 ? `<button type="button" class="chip" data-scope="all" aria-pressed="${scope === 'all'}">모아보기</button>` : ''}${accs.length ? `<button type="button" class="chip pick" id="accPick" aria-expanded="false" aria-pressed="${!!cur}">${esc(cur ? cur.name : '개별 계좌')} ▾</button>` : ''}${plus ? '<button type="button" class="chip add" id="addAcc" aria-expanded="false">＋ 계좌 추가</button>' : ''}</nav>
    <div class="sheet" id="accSheet" hidden><div class="sheet-in" role="dialog" aria-label="계좌 고르기"><div class="spread"><b>계좌 고르기</b><button type="button" class="btn small" data-close>닫기</button></div>${Object.entries(groups).sort((a, b) => a[0].localeCompare(b[0])).map(([g, l]) => `<h3>${esc(g)}</h3><div class="sheet-list">${l.map((a) => `<button type="button" class="chip" data-scope="${esc(a.id)}" aria-pressed="${scope === a.id}">${esc(a.name)}</button>`).join('')}</div>`).join('')}</div></div><div id="addBox"></div>`;
}
const ADD_FORM = (id) => `<form class="card addform" id="${id}"><label class="f">계좌 이름<input name="n" maxlength="24" placeholder="예: 해외주식 1" autocomplete="off" required></label><fieldset class="f"><legend>통화</legend><label><input type="radio" name="c" value="KRW" checked> 원</label><label><input type="radio" name="c" value="USD"> 달러</label></fieldset><div class="row"><button class="btn gold" type="submit">만들기</button><button class="btn" type="button" data-x>그만두기</button></div></form>`;
function bindAdd(box, done) {
  box.innerHTML = ADD_FORM('addF'); const f = $('#addF', box); f.n.focus();
  $('[data-x]', f).onclick = () => { box.innerHTML = ''; $('#addAcc')?.setAttribute('aria-expanded', 'false'); };
  f.onsubmit = async (e) => { e.preventDefault(); const n = f.n.value.trim(); if (!n) return; if (D.accounts.some((a) => a.name === n)) { toast('같은 이름 계좌가 있어요'); return; } done(await addAccount(n, f.c.value)); };
}
function newAccount(name, cur) { const a = { id: uid(), name, cur: cur === 'USD' ? 'USD' : 'KRW', cash: {}, holdings: [], shotAt: null, at: new Date().toISOString() }; D.accounts.push(a); saveD(); return a; }
/* 2판 — 장부가 닿으면 계좌도 장부에(id a1~), 안 닿으면 이 기기에만 */
async function addAccount(name, cur) {
  if (BOOK.on) { try { const r = await postBook({ op: 'account', name, cur }); await syncBook(); return accOf(r.account.id) || newAccount(name, cur); } catch (e) { toast(`장부에 계좌를 만들지 못했어요 — 이 기기에만 저장해요(${e.message})`); } }
  return newAccount(name, cur);
}
function bindScopeBar() {
  const sh = $('#accSheet');
  const close = () => { if (sh) sh.hidden = true; $('#accPick')?.setAttribute('aria-expanded', 'false'); };
  $$('[data-scope]').forEach((b) => b.onclick = () => { setScope(b.dataset.scope); close(); show(tab); });
  if ($('#accPick')) $('#accPick').onclick = () => { const o = sh.hidden; sh.hidden = !o; $('#accPick').setAttribute('aria-expanded', String(o)); };
  if (sh) { sh.onclick = (e) => { if (e.target === sh) close(); }; $('[data-close]', sh).onclick = close; }
  if ($('#addAcc')) $('#addAcc').onclick = (e) => { const b = e.currentTarget; if (b.getAttribute('aria-expanded') === 'true') { $('#addBox').innerHTML = ''; b.setAttribute('aria-expanded', 'false'); return; } b.setAttribute('aria-expanded', 'true'); bindAdd($('#addBox'), (a) => { setScope(a.id); renderAccount(); toast('계좌를 만들었어요 — 캡처를 올려 주세요'); }); };
}
function renderAccount() {
  fixScope();
  if (!D.accounts.length) {
    main.innerHTML = `<section class="hero one"><div><div class="sub">아직 계좌가 없어요</div><div class="big">계좌를 만들고 캡처 한 장이면 끝나요</div><p class="sub">증권사 앱의 잔고 화면을 캡처해 올리면 종목·수량·평균단가를 읽고, 그 계좌만 보고 판단해 드려요. 그 뒤로 가격과 수익률은 자동으로 업데이트돼요.</p></div></section>${scopeBar()}`;
    bindScopeBar(); $('#addAcc').click(); return;
  }
  main.innerHTML = `${bellBar()}${pendingNote()}${scopeBar()}<div id="live"></div><div id="acHist"></div>`;
  bindScopeBar(); bindBell(); bindPending();
  drawLive();
  drawAccHist();
}
/* 계좌(또는 모아보기)의 바뀐 기록 최근 5개 — 전부는 '기록' 탭 */
function drawAccHist() {
  const box = $('#acHist'); if (!box || !BOOK.data) return;
  const c = (BOOK.data.changes || []).filter((x) => scope === 'all' || x.account === scope).slice(0, 5);
  if (!c.length) { box.innerHTML = ''; return; }
  box.innerHTML = `<div class="spread" style="margin-top:18px"><h2>바뀐 기록</h2><button type="button" class="btn small" id="toHist">전부 보기 ›</button></div>${historyHtml(c, accName)}`;
  $('#toHist').onclick = () => go('history');
}
const accName = (id) => accOf(id)?.name || id;
/* 알림 단추(🔔) — 홈 화면 앱이면 켜기, 아니면 안내 한 줄 · 받은 알림 */
function bellBar() { return `<div class="bellrow"><button type="button" class="btn small" id="repBtn">리포트·PDF</button><details class="bell" id="bell"><summary aria-label="알림">🔔${(BOOK.data?.alerts || []).length ? `<span class="dotn">${Math.min(99, BOOK.data.alerts.length)}</span>` : ''}</summary><div class="bellbox"><div class="row"><button type="button" class="btn small gold" id="pushBtn">알림 켜기</button><span class="cap" id="pushMsg"></span></div><h3 style="margin-top:10px">받은 알림</h3>${alertsHtml(BOOK.data?.alerts)}</div></details></div>`; }
function bindBell() {
  if ($('#repBtn')) $('#repBtn').onclick = () => { repScope = scope; go('report'); };
  const b = $('#pushBtn'); if (!b) return;
  pushState().then((st) => { if (st === 'on' && b.isConnected) { b.textContent = '알림 켜짐'; b.disabled = true; } });
  b.onclick = async () => { b.disabled = true; try { const r = await enablePush(); $('#pushMsg').textContent = r.msg; if (r.ok) b.textContent = '알림 켜짐'; else b.disabled = false; } catch (e) { $('#pushMsg').textContent = `켜지 못했어요 — ${e.message}`; b.disabled = false; } };
}
/* 배당 — Stock 시세 DB의 분배금 기록(최근 1년)으로 어림. 보유가 같으면 다시 계산하지 않음 */
const DIV = {};
function divOf(sc) {
  const fp = fpOf(sc); if (!fp) return Promise.resolve(null);
  const k = `${sc}|${fp}`; if (DIV[k]) return DIV[k];
  DIV[k] = (async () => { const f = await divFc(sc); if (!f) return null; const by = {}; for (const e of f.events) by[e.key] = (by[e.key] || 0) + e.amt; return { annual: f.annual, by, next: f.events.find((e) => e.date > new Date()) || null }; })().catch(() => null);
  return DIV[k];
}
const fxTxt = (d) => { const t = String(d || ''); return /^\d{8}$/.test(t) ? `${+t.slice(4, 6)}/${+t.slice(6)}` : /^\d{4}-\d{2}-\d{2}/.test(t) ? `${+t.slice(5, 7)}/${+t.slice(8, 10)}` : ''; };
let mixBy = (() => { try { return localStorage.getItem('wealth.mix') || 'area'; } catch { return 'area'; } })(), divAfter = true, donutMode = 'asset', calM = 0;   /* 12/12 세후 기본 */
const AXN = { semi: '반도체 축', cyber: '보안 축', ai: 'AI 축', other: '', cash: '' };
const DIVF = {};
function divFc(sc) {
  const fp = fpOf(sc); if (!fp) return Promise.resolve(null);
  const k = `${sc}|${fp}`; if (DIVF[k]) return DIVF[k];
  DIVF[k] = (async () => { const { v } = view(sc); return dividendForecast(v.rows); })().catch(() => null);
  return DIVF[k];
}
/* 12/12 석스님 "mdd, 수익보기는 종목 아래쪽에 그냥 보여줘 … 새로운 종목이 나오면 즉시 계산" — 비중이 바뀌면(fp) 다시 계산, 같은 비중은 기억 */
const QBT = {};
function quickBt(sc, rows) {
  const k = `${sc}|${fpOf(sc)}`, el = () => $('#btQuick');
  const show = (r) => { const e = el(); if (!e) return; if (!r) { e.innerHTML = '<p class="cap">과거 시세가 부족해 계산하지 못했어요.</p>'; return; }
    /* 12/12 07:57 석스님 "이게 말이 되는 숫자야?" — periodPerf는 0.25 같은 분수를 돌려줌(×100 빠뜨렸음) */
    const { me, q } = r, P3 = [1, 3, 5];
    const cell = (x) => (x && Number.isFinite(x.cagr) ? `<b class="num ${x.cagr >= 0 ? 'up' : 'down'}">${x.cagr >= 0 ? '+' : ''}${(x.cagr * 100).toFixed(1)}%</b><br><span class="num sub">MDD ${(x.mdd * 100).toFixed(1)}%</span>` : '–');
    const cov = Math.min(...P3.map((P) => me[P]?.coverage ?? 1)), sk = [...new Set(P3.flatMap((P) => me[P]?.skipped || []))], px = [...new Set(P3.flatMap((P) => me[P]?.proxies || []))];
    e.innerHTML = `<div class="scroll"><table class="stack bq"><thead><tr><th></th>${P3.map((P) => `<th class="r">${P}년</th>`).join('')}</tr></thead><tbody>
      <tr><td data-l=""><b>지금 비중</b></td>${P3.map((P) => `<td data-l="${P}년" class="r">${cell(me[P])}</td>`).join('')}</tr>
      <tr><td data-l=""><span class="sub">나스닥100(QQQ)</span></td>${P3.map((P) => `<td data-l="${P}년" class="r">${cell(q[P])}</td>`).join('')}</tr></tbody></table></div>
      <p class="cap">연 수익률(위)·최대 낙폭(아래) · 원화 기준 · 매년 비중 재조정${cov < 0.999 ? ` · <b>계산에 들어간 비중 ${(cov * 100).toFixed(0)}%</b>(시세가 없는 ${sk.length}개를 뺀 나머지 비중으로)` : ''}</p>
      ${sk.length || px.length ? `<details class="cap"><summary>빼거나 대신 쓴 것 보기</summary>${sk.length ? `<p>뺀 것(상장 전·비상장): ${esc(sk.join(' · '))}</p>` : ''}${px.length ? `<p>시세 기록이 짧아 같은 지수 ETF로 대신: ${esc(px.join(' · '))}</p>` : ''}</details>` : ''}`; };
  if (QBT[k] && QBT[k] !== 'run') { show(QBT[k]); return; }
  if (QBT[k] === 'run') return;
  QBT[k] = 'run';
  Promise.all([periodPerf(rows.filter((r) => !r.isCash || r.weight > 0), [1, 3, 5]), benchPerf('QQQ', [1, 3, 5])]).then(([me, q]) => { QBT[k] = { me, q }; show(QBT[k]); }).catch(() => { QBT[k] = null; show(null); });
}
function drawLive() {
  const box = $('#live'); if (!box) return;
  const a = accOf(scope), isAll = scope === 'all', T = totals(scope), { v, rows, cur, fx } = T;
  const opened = $('#accMenu')?.open;
  const menu = a ? `<details class="menu" id="accMenu" ${opened ? 'open' : ''}><summary aria-label="계좌 메뉴">⋯</summary><div>${a.server ? '' : '<button type="button" class="btn small" id="renAcc">이름 바꾸기</button>'}<button type="button" class="btn small" id="curAcc">${a.cur === 'USD' ? '원화로 보기' : '달러로 보기'}</button>${a.server ? '<span class="cap">이름 변경·삭제는 장부(전략실 채팅)에서</span>' : '<button type="button" class="btn small" id="delAcc">계좌 지우기</button>'}</div></details>` : '';
  if (a && !hasAny(a)) { box.innerHTML = `<section class="hero one"><div><div class="spread"><div class="sub">${esc(a.name)}</div>${menu}</div><div class="big">잔고 화면 캡처를 올려 주세요</div><p class="sub">여러 장이어도 괜찮아요. 올리면 이 계좌가 캡처대로 채워지고 판단이 바로 시작돼요.</p></div><div class="row"><button class="btn gold" type="button" id="toUp">이 계좌 캡처 올리기</button></div></section>`; bindAccTools(a); return; }
  const pd = priceDates(v.rows), md = (s) => (s ? s.slice(5).replace(/^0/, '').replace('.0', '.').replace('.', '/') : null);
  const asof = [pd.us && `미국 ${md(pd.us)}`, pd.kr && `국내 ${md(pd.kr)}`].filter(Boolean).join(' · ');
  const noPx = v.rows.filter((r) => !r.isCash && !r.price).length;
  const fxd = fxNow().date;
  box.innerHTML = `<section class="sumline">
    <div class="spread"><div class="sub">${isAll ? `모든 계좌 합계(${D.accounts.length}개)` : esc(a.name)}</div><div class="row">${(a || D.accounts[0])?.server ? '<button type="button" class="btn small" style="border-color:#15171a;font-weight:700" id="toEdit">계좌 고치기</button>' : ''}${menu}</div></div>
    <div class="row sumrow"><b class="big">${money(T.total, cur, fx)}</b><span class="num ${dcls(T.day)}">오늘 ${T.dayPct == null ? '–' : chg(T.dayPct, 2)} ${money(T.day, cur, fx, true)}</span><span class="cap">환율 ${fx.toFixed(1)}원${fxTxt(fxd) ? `(${esc(fxTxt(fxd))} 기준)` : ''} · 시세 ${asof || '–'}${pricedAt ? ` · ${esc(fmtAt(pricedAt, 11))} 확인` : ''}</span></div></section>
  ${noPx ? `<p class="note">시세를 못 찾은 종목 ${noPx}개는 캡처에 있던 평가액 그대로예요.</p>` : ''}
  <section class="card"><div class="spread"><h2>자산 구성</h2><div class="row" role="tablist"><button type="button" class="chip" data-donut="asset" aria-pressed="${donutMode === 'asset'}">자산</button><button type="button" class="chip" data-donut="div" aria-pressed="${donutMode === 'div'}">배당</button></div></div><div id="donutBox">${donutMode === 'asset' ? donutHtml(rows, { mode: 'asset', center: money(T.total, cur, fx) }) : '<p class="cap">배당 기록을 모으는 중…</p>'}</div>
    <h3 class="h3" style="margin-top:14px">영역·업종·나라로 묶어 보기</h3><div id="mixBox">${mixHtml(rows, mixBy)}</div>${overlapLine(rows)}${weeklyCheck(rows, judgmentFor(scope).j)}</section>
  <details class="card poscard"><summary class="spread"><h2>종목 ${rows.filter((r) => !r.isCash).length}개 <span class="cap">눌러서 펼치기</span></h2>${a ? '<button class="btn small" type="button" id="toUp">새 캡처 올리기</button>' : ''}</summary><div class="scroll"><table class="stack pos five"><thead><tr><th>종목</th><th class="r">비중</th><th class="r">평가액</th><th class="r">수익률</th><th class="r">오늘</th></tr></thead><tbody>
      ${rows.map((r) => (r.isCash ? `<tr><td data-l="종목">${esc(r.name)}</td><td data-l="비중" class="r num">${pct(r.weight)}</td><td data-l="평가액" class="r">${money(r.value, cur, fx)}</td><td></td><td></td></tr>`
    : `<tr class="prow" data-k="${esc(r.key)}" tabindex="0"><td data-l="종목">${esc(r.name)}${String(r.key).startsWith('X_') ? ' <span class="pill warn">시세 없음</span>' : ''}</td><td data-l="비중" class="r num">${pct(r.weight)}</td><td data-l="평가액" class="r">${money(r.value, cur, fx)}</td><td data-l="수익률" class="r num ${dcls(r.plPct)}">${r.plPct == null ? '' : chg(r.plPct)}</td><td data-l="오늘" class="r num ${dcls(r.dayPct)}">${r.dayPct == null ? '' : chg(r.dayPct, 2)}</td></tr>
      <tr class="pmore" data-for="${esc(r.key)}" hidden><td colspan="5"><span class="cap">${esc(r.key)}</span>${chartA(r.key)} · 수량 <span class="num money">${r.qty ? esc(qtyTxt(r.qty)) : '–'}</span> · 평균단가 <span class="money">${px(r.avg, r.cur)}</span> · 현재가 ${px(r.price, r.cur)} · 손익 ${r.plWon == null ? '–' : money(r.plWon, cur, fx, true)} · 배당률 <span class="num" data-dv="${esc(r.key)}">…</span> · ${esc(AXN[r.axis] || '')}</td></tr>`)).join('')}
    </tbody></table></div><p class="cap">줄을 누르면 수량·평균단가·현재가·배당률이 나와요.</p></details>
  <section class="card"><div class="spread"><h2>이 비중을 과거 시세에 대입해 보면</h2><button class="link" type="button" id="toBt">자세히 ›</button></div><div id="btQuick"><p class="cap">계산 중… (종목이 바뀌면 바로 다시 계산해요)</p></div></section>
  <section class="card"><div class="spread"><h2>배당 <span class="cap" id="divStat"></span></h2><div class="row" role="tablist"><button type="button" class="chip" data-tax="0" aria-pressed="${!divAfter}">세전</button><button type="button" class="chip" data-tax="1" aria-pressed="${divAfter}">세후</button></div></div><div id="divBox"><p class="cap">배당 기록을 모으는 중…</p></div></section>
  ${isAll ? `<section class="card" style="margin-top:16px"><h2>계좌별</h2><div class="scroll"><table class="stack"><thead><tr><th>계좌</th><th class="r">평가액</th><th class="r">전체 중</th><th class="r">오늘</th><th class="r">손익</th></tr></thead><tbody>${D.accounts.filter(hasAny).map((x) => { const t = totals(x.id); return `<tr class="go" data-acc="${esc(x.id)}"><td data-l="계좌"><button type="button" class="link">${esc(x.name)} ›</button></td><td data-l="평가액" class="r">${money(t.total, 'KRW', fx)}</td><td data-l="전체 중" class="r num">${pct(t.total / (T.total || 1))}</td><td data-l="오늘" class="r num ${dcls(t.day)}">${t.dayPct == null ? '' : chg(t.dayPct, 2)}</td><td data-l="손익" class="r num ${dcls(t.pl)}">${t.plPct == null ? '' : chg(t.plPct)}</td></tr>`; }).join('')}</tbody></table></div></section>` : ''}`;
  $$('[data-mix]', box).forEach((b) => b.onclick = () => { mixBy = b.dataset.mix; try { localStorage.setItem('wealth.mix', mixBy); } catch { /* 없음 */ } $('#mixBox').innerHTML = mixHtml(rows, mixBy); bindMix(); });
  const bindMix = () => $$('#mixBox [data-mix]').forEach((b) => b.onclick = () => { mixBy = b.dataset.mix; try { localStorage.setItem('wealth.mix', mixBy); } catch { /* 없음 */ } $('#mixBox').innerHTML = mixHtml(rows, mixBy); bindMix(); });
  bindMix();
  $$('tr.prow', box).forEach((tr) => { const t = () => { const m = $(`tr.pmore[data-for="${CSS.escape(tr.dataset.k)}"]`, box); if (m) m.hidden = !m.hidden; }; tr.onclick = t; tr.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); t(); } }; });
  $$('[data-tax]', box).forEach((b) => b.onclick = () => { divAfter = b.dataset.tax === '1'; $$('[data-tax]', box).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); drawDiv(); });
  const costTot = rows.reduce((s, r) => s + (r.isCash ? 0 : (r.plWon != null ? (r.value || 0) - r.plWon : (r.value || 0))), 0);
  const drawDonut = () => { const el = $('#donutBox'); if (!el) return; if (donutMode === 'asset') { el.innerHTML = donutHtml(rows, { mode: 'asset', center: money(T.total, cur, fx) }); return; } divFc(scope).then((fc) => { const e2 = $('#donutBox'); if (!e2 || donutMode !== 'div') return; const yr = (fc?.events || []).reduce((s, e) => s + e.amt * (divAfter ? (e.cur === 'USD' ? 0.85 : 0.846) : 1), 0); e2.innerHTML = donutHtml(rows, { mode: 'div', fc, after: divAfter, center: money(yr, cur, fx) }); }); };
  $$('[data-donut]', box).forEach((b) => b.onclick = () => { donutMode = b.dataset.donut; $$('[data-donut]', box).forEach((x) => x.setAttribute('aria-pressed', String(x === b))); drawDonut(); });
  const drawDiv = () => divFc(scope).then((fc) => { const el = $('#divBox'); if (!el) return; el.innerHTML = divPanel(fc, { after: divAfter, money: (k) => money(k, cur, fx), rows, cal: calM, total: T.total, cost: costTot });
    $$('[data-calm]', el).forEach((b) => b.onclick = () => { calM = Math.max(0, Math.min(11, calM + +b.dataset.calm)); drawDiv(); });
    $$('rect[data-cal]', el).forEach((r) => r.onclick = () => { calM = +r.dataset.cal; drawDiv(); }); if (donutMode === 'div') drawDonut(); });
  drawDiv();
  quickBt(scope, rows);
  $$('tr.go', box).forEach((tr) => tr.onclick = () => { setScope(tr.dataset.acc); renderAccount(); window.scrollTo({ top: 0 }); });
  $('#toBt').onclick = () => { btFill = scope; go('backtest'); };
  bindAccTools(a);
  divOf(scope).then((d) => {
    const st = $('#divStat'); if (!st) return;
    if (!d) { st.textContent = ''; return; }
    st.innerHTML = d.next ? `다음 지급 ${d.next.date.getMonth() + 1}/${d.next.date.getDate()}경` : '';   /* 연 합계는 아래 세후/세전 칸 하나로(12/12 — 머리글 세전 숫자와 어긋나 보임) */
    $$('[data-dv]').forEach((c) => { const r = rows.find((x) => x.key === c.dataset.dv), a2 = d.by[c.dataset.dv]; c.textContent = a2 && r?.value ? `${(a2 / r.value * 100).toFixed(1)}%` : '–'; });
  });
}
function bindAccTools(a) {
  if ($('#toEdit')) $('#toEdit').onclick = () => editAcc(a?.id);
  if (!a) return;
  $$('#toUp').forEach((b) => b.onclick = () => { upTo = a.id; go('upload'); });
  if ($('#curAcc')) $('#curAcc').onclick = () => { D = loadD(); const x = accOf(a.id); if (!x) return; x.cur = x.cur === 'USD' ? 'KRW' : 'USD'; saveD(); renderAccount(); };
  if (!$('#renAcc')) return;
  $('#renAcc').onclick = () => { const d = $('#accMenu > div'); d.innerHTML = `<form id="renF" class="row"><input name="n" value="${esc(a.name)}" maxlength="24" aria-label="새 이름"><button class="btn small gold" type="submit">저장</button></form>`; const f = $('#renF'); f.n.focus(); f.onsubmit = (e) => { e.preventDefault(); const n = f.n.value.trim(); if (!n) return; D = loadD(); const x = accOf(a.id); if (!x) return; if (D.accounts.some((y) => y.id !== x.id && y.name === n)) { toast('같은 이름 계좌가 있어요'); return; } x.name = n; saveD(); renderAccount(); }; };
  $('#delAcc').onclick = (e) => { const b = e.currentTarget; if (!b.dataset.sure) { b.dataset.sure = '1'; b.textContent = '한 번 더 누르면 지워요(판단 기록까지)'; return; } D = loadD(); D.accounts = D.accounts.filter((x) => x.id !== a.id); delete D.judgments[a.id]; saveD(); setScope('all'); renderAccount(); toast('계좌를 지웠어요'); };
}

// ------------------------------------------------------------------ 올리기
const READ_SYS = `너는 한국 증권사 앱의 잔고 화면 캡처, 거래 내역 화면, 체결 알림 문자·카톡 글을 읽어 JSON으로 바꾼다. 먼저 무슨 자료인지 가른다:
- "holdings": 지금 들고 있는 종목 전체가 보이는 잔고·보유 화면 → 그 계좌를 통째로 바꿀 자료
- "trades": 거래 내역·체결 문자처럼 사고판 기록 → 지금 보유에 더하고 뺄 자료
- "none": 둘 다 아님
스키마: {"kind":"holdings"|"trades"|"none","currency":"KRW"|"USD"|null,"asof":"YYYY-MM-DD"|null,"total":총자산 숫자|null,
"holdings":[{"name":"종목명","ticker":"미국은 티커, 국내는 6자리 코드, 모르면 null","quantity":숫자|null,"avgPrice":숫자|null,"price":숫자|null,"value":평가금액|null,"weightPct":비중%|null,"currency":"KRW"|"USD"|null}],
"trades":[{"side":"buy"|"sell","name":"종목명","ticker":"티커·코드|null","qty":체결 수량,"price":체결 단가|null,"currency":"KRW"|"USD"|null,"date":"YYYY-MM-DD"|null}],
"cash":[{"currency":"KRW"|"USD","amount":숫자|null,"weightPct":숫자|null}],
"notes":"확실하지 않았던 것 한 줄"|null,"confidence":0~1}
규칙: 숫자는 쉼표·통화 기호 없이. 종목명이 '...'으로 잘려 있으면 보이는 대로 name에 적고, 이름 아래나 옆의 종목 코드(예: '현금 | SPY'의 SPY)를 ticker에 꼭 적는다. 코드는 짐작하지 않고 화면에 보이는 것만. holdings에는 지금 들고 있는 종목만(주문 대기·관심 종목·합계 줄은 뺀다), trades에는 체결된 것만(미체결·취소·정정 주문은 뺀다, 같은 종목 여러 번 체결은 줄마다). currency는 그 줄 숫자가 적힌 통화(미국 주식이라도 원화로 보여 주면 KRW). 비중만 보이면 weightPct만. 예수금·현금 줄은 cash(거래 글에 예수금 잔액이 있으면 그것도). 계좌번호·주민번호·이름·전화번호 같은 개인정보는 절대 출력하지 않는다. 확실하지 않은 값은 null로 두고 confidence를 낮춘다. 결과는 answer 도구로 낸다.`;
const num = (s) => { if (s == null) return null; if (typeof s === 'number') return s; let t = String(s).trim(); const neg = /^\(.*\)$/.test(t) || /^[-−]/.test(t); t = t.replace(/[^\d.]/g, ''); if (!t) return null; const v = parseFloat(t); return isFinite(v) ? (neg ? -v : v) : null; };
function imgB64(f) {
  return new Promise((res, rej) => {
    const img = new Image();
    img.onload = () => { try { const k = Math.min(1, 1800 / Math.max(img.width, img.height)); const c = document.createElement('canvas'); c.width = img.width * k; c.height = img.height * k; c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); res({ type: 'image/jpeg', data: c.toDataURL('image/jpeg', 0.9).split(',')[1] }); } catch { rej(new Error(`${f.name}: 그림을 줄이지 못했어요`)); } finally { URL.revokeObjectURL(img.src); } };
    img.onerror = () => { URL.revokeObjectURL(img.src); rej(new Error(`${f.name}: 그림을 열지 못했어요`)); }; img.src = URL.createObjectURL(f);
  });
}
let upTo = null, files = [], readNo = 0, msgText = '';
async function readShots(fs, onStep, text = '') {
  const R = await roles(), imgs = [];
  for (const f of fs) imgs.push(await imgB64(f)); /* 한 장씩 — 휴대폰 메모리 */
  onStep(`${R.judge}가 ${imgs.length ? `캡처 ${imgs.length}장` : ''}${imgs.length && text ? '과 ' : ''}${text ? '붙여 넣은 글' : ''}을 읽는 중…`);
  const content = [...imgs.map((im) => ({ type: 'image', source: { type: 'base64', media_type: im.type, data: im.data } })), { type: 'text', text: `오늘은 ${today()}. 아래는 한 계좌의 자료다(캡처 ${imgs.length}장${text ? ' + 붙여 넣은 글' : ''}). 잔고 화면이면 holdings, 거래 내역·체결 메시지면 trades로 읽어 줘.${text ? `\n--- 붙여 넣은 글 ---\n${text.slice(0, 12000)}` : ''}` }];
  const { out, model } = await callClaude({ model: R.judge, system: READ_SYS, content, maxTokens: 8000 });
  return { ...out, model };
}
/* 12/11 20:13 석스님 "내가 가진 종목이나 너가 추천한 애들은 차트 만들어줘" — 미국 상장 티커면 Picker 종목 화면 바로 가기(비공개 화면 안) */
const chartA = (k) => { const t = String(k || '').trim().toUpperCase().replace('.', '-'); return /^[A-Z][A-Z-]{0,5}$/.test(t) ? ` <a class="link" href="/chart/view.html#${encodeURIComponent(t)}" target="_blank" rel="noopener">차트 ›</a>` : ''; };
/* 12/31 석스님 말씀(목록에 없는 ETF를 못 알아봄): 종목 목록에 없는 것도 화면의 종목 코드로 받는다. 이름은 증권사 앱이 줄여 보여 주므로 코드를 먼저 믿는다 */
const outside = new Map(), seenOf = (k) => infoOf(k) || outside.get(k) || null;
const NOT_CODE = /^(USD|KRW|CASH|ETF|ETN|ADR|NULL|NONE)$/;
function outKey(ticker, name) {
  const t = String(ticker || '').trim().toUpperCase().replace(/\.(KS|KQ)$/, ''), kr = /^[0-9][0-9A-Z]{5}$/.test(t);
  if (!kr && (!/^[A-Z]{1,5}([.-][A-Z])?$/.test(t) || NOT_CODE.test(t))) return null;
  const mine = D.accounts.flatMap((x) => x.holdings || []).find((h) => h.key === t)?.name, s = String(name || '').trim();
  const old = outside.get(t)?.n, n = mine || (s && !/(\.{2,}|…)$/.test(s) ? s : old || t);
  outside.set(t, { k: t, n, cur: kr ? 'KRW' : 'USD', out: true });
  return t;
}
const resolveKey = (name, ticker) => { const m = matchName(name, ticker); return m && m.score >= 0.95 ? m.k : outKey(ticker, name) || (m && m.score >= 0.7 ? m.k : null); };
/** 화면에 적힌 통화의 숫자 → 그 종목 통화로(오늘 환율 어림) */
function inCur(raw, cur) { const fx = fxNow().now, f = (x) => (x == null ? null : raw.cur === cur ? x : +(cur === 'USD' ? x / fx : x * fx).toFixed(4)); return { avg: f(raw.avg), price: f(raw.price), value: f(raw.value) }; }
function buildDraft(p, a) {
  const fx = fxNow().now, d = { notes: p.notes || null, conf: p.confidence ?? 1, model: p.model, rows: [], cash: { KRW: null, USD: null } };
  const n = (x) => (typeof x === 'number' ? x : num(x));
  const total = n(p.total), totCur = p.currency || a?.cur || 'KRW';
  for (const h of p.holdings || []) {
    const key = resolveKey(h.name, h.ticker), it = key ? seenOf(key) : null, shown = h.currency || p.currency || it?.cur || a?.cur || 'KRW', cur = it?.cur || shown;
    /* 미국 종목을 원화로 보여 주는 화면이면 달러로 바꿔 적는다(오늘 환율 어림) */
    const raw = { avg: n(h.avgPrice), price: n(h.price), value: n(h.value), cur: shown }, { avg, price, value } = inCur(raw, cur);
    let qty = n(h.quantity), est = false; const now = price || it?.p || null;
    if (!qty && value && now) { qty = +(value / now).toFixed(4); est = true; }
    if (!qty && n(h.weightPct) && total && now) { const t = totCur === cur ? total : cur === 'USD' ? total / fx : total * fx; qty = +(t * n(h.weightPct) / 100 / now).toFixed(4); est = true; }
    d.rows.push({ name: h.name || h.ticker || '', key, qty: qty || 0, avg, price, value, cur, est, raw });
  }
  for (const c of p.cash || []) { const cc = c.currency === 'USD' ? 'USD' : 'KRW'; let x = n(c.amount); if (x == null && n(c.weightPct) && total) x = total * n(c.weightPct) / 100 * (totCur === cc ? 1 : cc === 'USD' ? 1 / fx : fx); if (x == null) continue; d.cash[cc] = +((d.cash[cc] || 0) + x).toFixed(cc === 'USD' ? 2 : 0); }
  return d;
}
function renderUpload() {
  if (upTo == null && scope !== 'all') upTo = scope;
  if (upTo && upTo !== '__new' && !accOf(upTo)) upTo = null;
  if (!upTo) upTo = D.accounts[0]?.id || '__new';
  main.innerHTML = `<h1>올리기</h1><p class="sub">세 가지 다 돼요 — <b>잔고 캡처</b>는 그 계좌를 캡처대로 통째로 바꾸고, <b>거래 내역·체결 문자</b>는 지금 보유에 더하고 빼요. 읽은 내용을 먼저 보여 드리니 고친 뒤 ‘반영’을 누르면 장부에 들어가요.</p>
  <section class="card" style="margin-top:14px">
    <div class="row" id="accPick" role="group" aria-label="어느 계좌">${D.accounts.map((a) => `<button type="button" class="chip" data-up="${esc(a.id)}" aria-pressed="${upTo === a.id}">${esc(a.name)}</button>`).join('')}<button type="button" class="chip add" data-up="__new" aria-pressed="${upTo === '__new'}">＋ 새 계좌</button></div>
    <div id="newBox"></div>
    <label class="drop" id="drop" tabindex="0" style="margin-top:12px"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V4m0 0l-4 4m4-4l4 4"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg><b>눌러서 고르기 · 끌어다 놓기 · 붙여 넣기</b><span class="sub">같은 계좌 화면이면 여러 장 한 번에</span><input type="file" id="file" multiple accept="image/*" hidden></label>
    <div id="picked" class="row" style="margin-top:10px"></div>
    <label class="f" style="margin-top:10px">또는 글 붙여넣기 — 체결 문자·카톡·거래 내역<textarea id="msg" rows="4" placeholder="[체결] 매수 AAA 10주 @123.45 …">${esc(msgText)}</textarea></label>
    <div class="row" style="margin-top:12px"><button class="btn gold" id="readBtn" type="button">읽기</button><span class="cap" id="step" role="status"></span></div>
    <p class="cap">캡처 원본은 저장하지 않아요. 읽은 종목·수량만 계정 금고(암호화)에 남고, 계좌번호·이름은 읽지 않아요.</p></section><div id="preview"></div>`;
  /* 계좌·그림을 바꾸면 읽던 것과 앞 초안은 버린다 */
  const reset = () => { readNo += 1; draft = null; if ($('#preview')) $('#preview').innerHTML = ''; };
  const drawNew = () => { const b = $('#newBox'); if (upTo !== '__new') { b.innerHTML = ''; return; } bindAdd(b, (a) => { upTo = a.id; renderUpload(); toast('계좌를 만들었어요 — 캡처를 골라 주세요'); }); };
  $$('[data-up]').forEach((b) => b.onclick = () => { upTo = b.dataset.up; $$('[data-up]').forEach((x) => x.setAttribute('aria-pressed', x === b)); drawNew(); reset(); });
  drawNew();
  const drawPicked = () => { $('#picked').innerHTML = files.map((f, i) => `<span class="chip">${esc(f.name)} <button class="x" data-x="${i}" type="button" aria-label="${esc(f.name)} 빼기">×</button></span>`).join(''); $$('#picked [data-x]').forEach((b) => b.onclick = () => { files.splice(+b.dataset.x, 1); reset(); drawPicked(); }); };
  const pick = (fs) => { const im = [...fs].filter((f) => /^image\//.test(f.type) || /\.(png|jpe?g|webp|heic)$/i.test(f.name)); if (im.length < [...fs].length) toast('그림 파일만 읽어요'); if (files.length + im.length > 10) toast('한 번에 10장까지 읽어요'); files = files.concat(im).slice(0, 10); reset(); drawPicked(); };
  drawPicked();
  const drop = $('#drop');
  $('#file').onchange = (e) => { pick(e.target.files); e.target.value = ''; };
  drop.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); $('#file').click(); } };
  ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('on'); }));
  ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('on'); }));
  drop.addEventListener('drop', (e) => pick(e.dataTransfer.files));
  document.onpaste = (e) => { if (tab !== 'upload' || e.target?.id === 'msg') return; const im = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith('image/')); if (im.length) { pick(im.map((f, i) => new File([f], `붙여 넣은 그림 ${files.length + i + 1}.png`, { type: f.type }))); toast('붙여 넣은 그림을 담았어요'); } };
  bindKeyBox();
  $('#readBtn').onclick = async () => {
    if (upTo === '__new') { toast('계좌를 먼저 만들어 주세요'); return; }
    msgText = $('#msg').value.trim();
    if (!files.length && !msgText) { toast('캡처를 고르거나 글을 붙여 넣어 주세요'); return; }
    const btn = $('#readBtn'), step = $('#step'), t0 = Date.now(), target = upTo, shots = files.slice(), said = msgText; reset(); const no = readNo, live = () => no === readNo && step.isConnected; btn.disabled = true; let base = '그림을 준비하는 중…';
    const tick = setInterval(() => { step.textContent = `${base} ${Math.round((Date.now() - t0) / 1000)}초`; }, 500);
    try {
      await ensureKrAll();
      const p = await readShots(shots, (s) => { base = s; }, said);
      if (!live()) { toast('읽는 동안 계좌나 그림이 바뀌어 읽은 내용을 버렸어요 — 다시 읽기를 눌러 주세요'); return; }
      if (p.kind === 'none') { $('#preview').innerHTML = `<p class="note warn" style="margin-top:12px">잔고도 거래 기록도 아닌 것 같아요${p.notes ? ` — ${esc(p.notes)}` : ''}. 다른 화면이나 글로 다시 해 주세요.</p>`; return; }
      if (p.kind === 'trades' || (!(p.holdings || []).length && (p.trades || []).length)) { draft = { ...buildTrades(p, accOf(target)), acc: target, src: shots.length ? 'trades' : 'message', said }; renderTrades(); return; }
      draft = { ...buildDraft(p, accOf(target)), acc: target, said };
      if (!draft.rows.length && draft.cash.KRW == null && draft.cash.USD == null) { draft = null; $('#preview').innerHTML = '<div class="note warn" style="margin-top:12px">보유 종목을 찾지 못했어요. 종목과 수량이 보이는 잔고 화면으로 다시 해 주세요.<br><button class="btn small" type="button" id="emptyBtn" style="margin-top:8px">다 팔아서 정말 빈 계좌예요 — 비우기</button></div>'; $('#emptyBtn').onclick = () => { D = loadD(); const a = accOf(target); if (!a) return; a.holdings = []; a.cash = {}; a.shotAt = new Date().toISOString(); saveD(); files = []; upTo = null; setScope(a.id); go('account'); toast('계좌를 비웠어요'); }; return; }
      renderPreview();
    } catch (e) { if (live() && $('#preview')) { $('#preview').innerHTML = `<p class="note warn" style="margin-top:12px">${esc(e.message)}</p>${e.needKey && !$('#keyBox') ? keyBox() : ''}`; bindKeyBox(); } }
    finally { clearInterval(tick); step.textContent = ''; btn.disabled = false; }
  };
}
function keyBox() { return `<div class="note" style="margin-top:12px" id="keyBox"><b>Claude API 키</b><p class="cap" style="margin:4px 0 8px">Seok's Stock 설정의 키와 같은 곳(계정 금고, 암호화)에 저장돼요. 한 번만 넣으면 두 앱이 같이 써요.</p><div class="row"><input type="password" id="apiKey" autocomplete="off" aria-label="Claude API 키" placeholder="sk-ant-…" style="flex:1"><button class="btn primary" id="saveKey" type="button">넣기</button></div></div>`; }
function bindKeyBox() { const b = $('#saveKey'); if (!b) return; b.onclick = () => { const k = $('#apiKey').value.trim(); if (!/^sk-ant-/.test(k)) { toast('sk-ant- 로 시작하는 키를 넣어 주세요'); return; } if (!currentUser()) { toast('키는 로그인한 뒤에만 저장돼요'); return; } saveSettings({ apiKey: k }); $('#keyBox').remove(); toast('키를 금고에 넣었어요'); }; }
/** 저장할 수 없는 줄의 까닭(없으면 null) — 미리보기와 반영이 같은 잣대를 쓴다 */
const rowBad = (h) => (h.qty > 0 ? null : !h.key && h.value > 0 ? null : '수량을 넣거나 빼 주세요');
function renderPreview() {
  const d = draft, a = accOf(d.acc), bad = d.rows.filter((h) => !h.key).length;
  $('#preview').innerHTML = `<section class="card" style="margin-top:16px"><div class="spread"><h2>읽은 내용 — ${esc(a?.name || '')}</h2><span class="cap">${esc(d.model || '')}${d.conf < 0.8 ? ` · 확신 ${(d.conf * 100).toFixed(0)}%` : ''}</span></div>
    ${d.notes ? `<p class="note">${esc(d.notes)}</p>` : ''}
    <p class="note warn" id="badNote" ${bad ? '' : 'hidden'}></p>
    <div class="scroll"><table class="stack edit"><thead><tr><th>캡처에 적힌 이름</th><th>종목</th><th class="r">수량</th><th class="r">평균단가</th><th></th></tr></thead><tbody>
    ${d.rows.map((h, i) => `<tr data-row="${i}" class="${h.key ? '' : 'bad'}"><td>${esc(h.name)}${h.est ? ' <span class="pill">수량은 추정</span>' : ''}<span class="pill" data-hv="${i}" hidden>환율로 환산함</span></td><td><input data-hk="${i}" value="${esc(h.key || '')}" placeholder="이름·티커로 찾기" aria-label="${esc(h.name)} 종목 연결" size="12" list="keyList"><br><span class="cap" data-hn="${i}"></span></td><td class="r"><input data-hq="${i}" value="${h.qty || ''}" inputmode="decimal" size="8" aria-label="${esc(h.name)} 수량"></td><td class="r"><input data-ha="${i}" value="${h.avg ?? ''}" inputmode="decimal" size="9" aria-label="${esc(h.name)} 평균단가"> <span class="cap" data-hc="${i}">${h.cur === 'USD' ? '$' : '원'}</span></td><td class="r"><button class="btn small" type="button" data-hx="${i}">빼기</button></td></tr>`).join('')}
    </tbody></table></div><datalist id="keyList"></datalist>
    <div class="row" style="margin-top:12px"><button class="btn small" id="addRow" type="button">+ 종목 추가</button><label class="cap row">원화 현금 <input id="cK" value="${d.cash.KRW ?? ''}" inputmode="decimal" size="10"></label><label class="cap row">달러 현금 <input id="cU" value="${d.cash.USD ?? ''}" inputmode="decimal" size="8"></label></div>
    <p class="cap">반영하면 이 계좌의 지금 보유를 이 표대로 통째로 바꿔요(표에 없는 종목은 지워져요).</p>
    <div class="row" style="margin-top:10px"><button class="btn gold" id="applyBtn" type="button">반영</button><button class="btn" id="cancelBtn" type="button">버리기</button></div></section>`;
  const mark = (i) => { const h = d.rows[i], why = rowBad(h), tr = $(`[data-row="${i}"]`), it = h.key && seenOf(h.key); tr.classList.toggle('bad', !h.key || !!why); $(`[data-hn="${i}"]`).textContent = why || (it ? it.n + (it.out ? ' (목록에 없어 코드로 넣음)' : '') : '못 찾음 — 골라 주세요'); $(`[data-hv="${i}"]`).hidden = !(h.raw && h.raw.cur !== h.cur && h.avg != null); $(`[data-hc="${i}"]`).textContent = h.cur === 'USD' ? '$' : '원'; const n = d.rows.filter((x) => !x.key).length, b = $('#badNote'); b.hidden = !n; b.textContent = `종목 ${n}개를 못 찾았어요. 빨간 줄에서 골라 주세요 — 그대로 반영하면 캡처의 평가액으로만 들어가고 가격이 업데이트되지 않아요.`; };
  d.rows.forEach((_, i) => mark(i));
  $$('[data-hk]').forEach((inp) => {
    const find = (q) => { const u = q.toUpperCase(); return seenOf(u) ? u : seenOf(q) ? q : null; };
    const set = (k) => { const i = +inp.dataset.hk, h = d.rows[i]; h.key = k; const c = (k && seenOf(k)?.cur) || h.raw?.cur || h.cur; if (c !== h.cur) { h.cur = c; if (h.raw) { Object.assign(h, inCur(h.raw, c)); $(`[data-ha="${i}"]`).value = h.avg ?? ''; } } const now = h.price || (k && seenOf(k)?.p); if (k && !(h.qty > 0) && h.value > 0 && now) { h.qty = +(h.value / now).toFixed(4); $(`[data-hq="${i}"]`).value = h.qty; } mark(i); };
    inp.oninput = () => { const q = inp.value.trim(); $('#keyList').innerHTML = (q ? searchAssets(q, 8) : []).map((x) => `<option value="${esc(x.k)}">${esc(x.n)}</option>`).join(''); set(q ? find(q) : null); };
    inp.onchange = () => { const q = inp.value.trim(); if (!q) return; const k = find(q) || resolveKey(q, q); if (k) { inp.value = k; set(k); } };
  });
  $$('[data-hq]').forEach((x) => x.oninput = () => { const h = d.rows[+x.dataset.hq]; h.qty = num(x.value) || 0; h.est = false; mark(+x.dataset.hq); });
  $$('[data-ha]').forEach((x) => x.oninput = () => { d.rows[+x.dataset.ha].avg = num(x.value); });
  $('#cK').oninput = (e) => { d.cash.KRW = num(e.target.value); }; $('#cU').oninput = (e) => { d.cash.USD = num(e.target.value); };
  $$('[data-hx]').forEach((b) => b.onclick = () => { d.rows.splice(+b.dataset.hx, 1); renderPreview(); });
  $('#addRow').onclick = () => { d.rows.push({ name: '직접 입력', key: null, qty: 0, avg: null, price: null, value: null, cur: a?.cur || 'KRW' }); renderPreview(); $$('[data-hk]').pop()?.focus(); };
  $('#cancelBtn').onclick = () => { draft = null; $('#preview').innerHTML = ''; };
  $('#applyBtn').onclick = applyDraft;
}
function applyDraft() {
  const d = draft; if (!d) return;
  const stuck = d.rows.filter(rowBad).length; if (stuck) { toast(`수량이 없는 줄 ${stuck}개가 있어요 — 넣거나 빼 주세요`); $('tr.bad')?.scrollIntoView({ block: 'center' }); return; }
  D = loadD(); /* 다른 일(판단 저장)이 그사이 쓴 것을 지우지 않게 */
  const a = accOf(d.acc); if (!a) { toast('계좌를 찾지 못했어요'); return; }
  const fx = fxNow().now, m = new Map();
  for (const h of d.rows) {
    const key = h.key || `X_${h.name}`, row = { key, name: h.key ? seenOf(h.key)?.n || h.name : h.name, qty: h.qty || 0, avg: h.avg || null, cur: h.cur };
    if (!h.key) { const p = h.price || (h.qty && h.value ? h.value / h.qty : null); if (p && h.qty) row.manualPrice = p; else row.value = (h.value || 0) * (h.cur === 'USD' ? fx : 1); }
    const ex = m.get(key);
    if (ex) { const q = ex.qty + row.qty; ex.avg = ex.avg && row.avg && q ? (ex.avg * ex.qty + row.avg * row.qty) / q : null; ex.qty = q; if (ex.value != null || row.value != null) ex.value = (ex.value || 0) + (row.value || 0); } else m.set(key, row);
  }
  const cash = {}; if (d.cash.KRW) cash.KRW = Math.round(d.cash.KRW); if (d.cash.USD) cash.USD = +d.cash.USD.toFixed(2);
  if (!m.size && !cash.KRW && !cash.USD) { toast('수량이 들어간 종목이 없어요'); return; }
  if (a.server && [...m.keys()].some((k) => k.startsWith('X_'))) { toast('장부에는 종목을 찾은 줄만 들어가요 — 빨간 줄에서 종목을 골라 주세요'); $('tr.bad')?.scrollIntoView({ block: 'center' }); return; }
  a.holdings = [...m.values()]; a.cash = cash; a.shotAt = new Date().toISOString();
  saveD(); const said = d.said || ''; draft = null; files = []; upTo = null; msgText = ''; setScope(a.id);
  const j = D.judgments[a.id]?.[0], same = j && j.fp === fpOf(a.id);
  go('account');
  if (a.server) { sendBook({ account: a.id, kind: 'replace', source: 'capture', note: said.slice(0, 200), rows: a.holdings.map((h) => ({ ticker: h.key, name: h.name, qty: h.qty, avg: h.avg, cur: h.cur })), cash }); toast('반영했어요 — 장부에 보내는 중'); return; }
  (async () => { if (pricing) await pricing; await refreshPrices(); })().catch(() => {}).then(() => { if (tab === 'account' && scope === a.id) drawLive(); return Promise.race([serverLink().catch(() => {}), new Promise((ok) => setTimeout(ok, 4000))]); }).then(() => { if (!same && settings().apiKey && a.holdings.length) startJudge(a.id); });
  toast(!a.holdings.length || !settings().apiKey ? '반영했어요' : same ? '반영했어요 — 보유가 그대로라 지난 판단을 그대로 보여 드려요' : '반영했어요 — 판단을 시작해요');
}

// ------------------------------------------------------------------ 거래 내역·체결 메시지(더하고 빼기) — 2판
function buildTrades(p, a) {
  const n = (x) => (typeof x === 'number' ? x : num(x));
  const rows = (p.trades || []).map((t) => { const key = resolveKey(t.name, t.ticker), it = key ? seenOf(key) : null; return { side: /sell|매도/i.test(t.side) ? 'sell' : 'buy', name: t.name || t.ticker || '', key, qty: n(t.qty) || 0, price: n(t.price), cur: it?.cur || t.currency || p.currency || a?.cur || 'KRW', date: t.date || null }; });
  const cash = {}; for (const c of p.cash || []) { const x = n(c.amount); if (x != null) cash[c.currency === 'USD' ? 'USD' : 'KRW'] = x; }
  return { kind: 'delta', trades: rows, cash, notes: p.notes || null, conf: p.confidence ?? 1, model: p.model };
}
function renderTrades() {
  const d = draft, a = accOf(d.acc);
  $('#preview').innerHTML = `<section class="card" style="margin-top:16px"><div class="spread"><h2>읽은 거래 — ${esc(a?.name || '')}</h2><span class="cap">${esc(d.model || '')}${d.conf < 0.8 ? ` · 확신 ${(d.conf * 100).toFixed(0)}%` : ''}</span></div>
    ${d.notes ? `<p class="note">${esc(d.notes)}</p>` : ''}
    <div class="scroll"><table class="stack edit"><thead><tr><th>구분</th><th>종목</th><th class="r">수량</th><th class="r">단가</th><th>날짜</th><th></th></tr></thead><tbody>
    ${d.trades.map((t, i) => `<tr data-row="${i}" class="${t.key ? '' : 'bad'}"><td><select data-ts="${i}" aria-label="사기·팔기"><option value="buy" ${t.side === 'buy' ? 'selected' : ''}>매수</option><option value="sell" ${t.side === 'sell' ? 'selected' : ''}>매도</option></select></td><td><input data-tk="${i}" value="${esc(t.key || '')}" placeholder="${esc(t.name)}" size="10" aria-label="${esc(t.name)} 종목"><br><span class="cap">${esc(t.key ? seenOf(t.key)?.n || t.name : `${t.name} — 못 찾음`)}</span></td><td class="r"><input data-tq="${i}" value="${t.qty || ''}" inputmode="decimal" size="7" aria-label="수량"></td><td class="r"><input data-tp="${i}" value="${t.price ?? ''}" inputmode="decimal" size="8" aria-label="단가"> <span class="cap">${t.cur === 'USD' ? '$' : '원'}</span></td><td class="num cap">${esc(t.date || '')}</td><td><button class="btn small" type="button" data-tx="${i}">빼기</button></td></tr>`).join('')}
    </tbody></table></div>
    <p class="cap">반영하면 지금 보유에 더하고 빼요 — 산 것은 평균단가를 이동평균으로 다시 계산하고, 다 판 종목은 지워요.</p>
    <div class="row" style="margin-top:10px"><button class="btn gold" id="applyBtn" type="button">반영</button><button class="btn" id="cancelBtn" type="button">버리기</button></div></section>`;
  const T = d.trades;
  $$('[data-ts]').forEach((x) => x.onchange = () => { T[+x.dataset.ts].side = x.value; });
  $$('[data-tk]').forEach((x) => x.onchange = () => { const q = x.value.trim(), u = q.toUpperCase(), k = seenOf(u) ? u : seenOf(q) ? q : resolveKey(q, q); const t = T[+x.dataset.tk]; t.key = k; if (k) { t.cur = seenOf(k)?.cur || t.cur; x.value = k; } renderTrades(); });
  $$('[data-tq]').forEach((x) => x.oninput = () => { T[+x.dataset.tq].qty = num(x.value) || 0; });
  $$('[data-tp]').forEach((x) => x.oninput = () => { T[+x.dataset.tp].price = num(x.value); });
  $$('[data-tx]').forEach((b) => b.onclick = () => { T.splice(+b.dataset.tx, 1); renderTrades(); });
  $('#cancelBtn').onclick = () => { draft = null; $('#preview').innerHTML = ''; };
  $('#applyBtn').onclick = applyTrades;
}
/* 서버 book.py apply_op(delta)와 같은 규칙 — 화면이 곧바로 새 보유를 보게 */
function tradesLocal(a, trades) {
  const rows = (a.holdings || []).map((h) => ({ ...h })), idx = new Map(rows.map((h) => [h.key, h]));
  for (const t of trades) {
    let r = idx.get(t.key);
    if (t.side === 'buy') {
      if (!r) { r = { key: t.key, name: seenOf(t.key)?.n || t.name, qty: 0, avg: null, cur: t.cur }; rows.push(r); idx.set(t.key, r); }
      const q0 = +r.qty || 0; if (t.price != null) r.avg = r.avg != null && q0 > 0 ? (r.avg * q0 + t.price * t.qty) / (q0 + t.qty) : t.price; r.qty = q0 + t.qty;
    } else if (r) r.qty = Math.max(0, (+r.qty || 0) - t.qty);
  }
  return rows.filter((h) => h.qty > 1e-9);
}
function applyTrades() {
  const d = draft; if (!d) return;
  const T = d.trades.filter((t) => t.qty > 0);
  if (!T.length) { toast('수량이 들어간 거래가 없어요'); return; }
  if (T.some((t) => !t.key)) { toast('종목을 못 찾은 줄이 있어요 — 종목을 넣거나 빼 주세요'); return; }
  D = loadD(); const a = accOf(d.acc); if (!a) { toast('계좌를 찾지 못했어요'); return; }
  a.holdings = tradesLocal(a, T); if (Object.keys(d.cash || {}).length) a.cash = { ...(a.cash || {}), ...d.cash }; a.shotAt = new Date().toISOString();
  if (a.holdings.length > 8) toast(`${a.holdings.length}종목 — 계좌당 8종목을 넘었어요(판단에서 뺄 종목을 제안해요)`);
  saveD(); const said = d.said || ''; draft = null; files = []; upTo = null; msgText = ''; setScope(a.id); go('account');
  if (a.server) { sendBook({ account: a.id, kind: 'delta', source: d.src || 'trades', note: said.slice(0, 200), trades: T.map((t) => ({ side: t.side, ticker: t.key, name: t.name, qty: t.qty, price: t.price, cur: t.cur, date: t.date })), ...(Object.keys(d.cash || {}).length ? { cash: d.cash } : {}) }); toast('반영했어요 — 장부에 보내는 중'); }
  else toast('반영했어요(이 기기만 — 장부 계좌가 아니에요)');
}

// ------------------------------------------------------------------ 장부와 맞추기 — 2판
async function syncBook() {
  const b = await getBook(); markBook(); if (!b) return false;
  D = loadD();
  /* 12/10 13:48 석스님 "내가 계좌 정보 이미 넣었는데 … 다시 올리지 않게" — 1판 금고 계좌를 장부로 한 번(장부 거울이 선 뒤에만) */
  if (!D.migratedAt && b.synced_at && !migrating) {
    const old = [...D.accounts.filter((x) => !x.server && hasAny(x)), ...(D.localOld || []).filter((x) => hasAny(x) && !D.accounts.some((y) => y.id === x.id))];
    if (old.length) { migrating = true; try { const r = await migrateVault(old); D = loadD(); D.migratedAt = new Date().toISOString(); D.migrated = r; saveD(); toast(`이 기기 계좌 ${old.length}개를 장부로 옮겼어요(교체 ${r.replace} · 새로 ${r.new} · 검토 ${r.review})`); return syncBook(); } catch (e) { toast(`계좌를 장부로 옮기지 못했어요 — 다음에 다시 시도해요(${e.message})`); } finally { migrating = false; } }
    else { D.migratedAt = new Date().toISOString(); saveD(); }
  }
  const accs = accountsFromBook(b) || [];
  const local = D.accounts.filter((x) => !x.server && hasAny(x));
  if (local.length && !D.localOld) D.localOld = local;
  const curOf = Object.fromEntries(D.accounts.filter((x) => x.server).map((x) => [x.id, x.cur]));
  for (const x of accs) if (curOf[x.id]) x.cur = curOf[x.id]; /* 원화·달러 보기는 이 기기 선택 */
  D.accounts = D.migratedAt ? accs : [...accs, ...local]; /* 옮기기 전(실패 포함)에는 이 기기 계좌도 그대로 보임 */
  saveD(); fixScope();
  return true;
}
let migrating = false;
async function migrateVault(old) {
  const r = { replace: 0, new: 0, review: 0 };
  for (const x of old) {
    const rows = (x.holdings || []).filter((h) => !String(h.key).startsWith('X_')).map((h) => ({ ticker: h.key, name: h.name, qty: h.qty, avg: h.avg, cur: h.cur }));
    const j = await postBook({ op: 'import', name: x.name, cur: x.cur, rows, cash: x.cash || {}, note: '12/10 단순화판에서 넣은 계좌' });
    r[j.how] = (r[j.how] || 0) + 1;
  }
  return r;
}
/* 상단 '장부 연결됨/안 됨' + 잠금이면 비밀번호 한 번(레이더와 같은 길·기기 기억 1년) */
function markBook() {
  let el = $('#bookDot'); if (!el) { el = document.createElement('button'); el.id = 'bookDot'; el.type = 'button'; el.className = 'ghost'; $('.tools')?.prepend(el); el.onclick = () => { if (!BOOK.on) unlockBox(); }; }
  el.textContent = BOOK.on ? '● 장부 연결됨' : '○ 장부 연결 안 됨'; el.dataset.on = BOOK.on ? '1' : '0';
  el.title = BOOK.on ? '서버 장부와 맞춰져 있어요' : `서버 장부에 연결하지 못했어요(${BOOK.err || ''}) — 눌러서 연결`;
  if (!BOOK.on && BOOK.err === '잠금' && (tab === 'account' || FRONT.includes(tab)) && !$('#unlockF')) unlockBox();
}
const DOOR_CSS = '<style>.door.door{box-sizing:border-box;width:100%;max-width:400px;margin:clamp(24px,12vh,120px) auto 24px;padding:20px;border:1px solid #17181c;border-radius:10px;background:#fff;box-shadow:none;display:grid;gap:16px;word-break:keep-all}.door h2{margin:0;font-size:22px;line-height:1.3}.door p{white-space:pre-line;text-align:left;margin:0;font-size:16px;line-height:1.6;color:#52626c}.door input,.door button{box-sizing:border-box;width:100%;height:48px;margin:0;border-radius:8px;font-size:16px}.door button{border:0;background:#17181c;color:#fff;font-weight:700}.door button:disabled{opacity:.6}.door #unErr{color:#b3261e}.door #unErr.dim{color:#52626c}.door #unErr:empty{display:none}</style>';
const UNLOCK_HTML = `${DOOR_CSS}<h2>비밀번호를 넣어 주세요</h2><p>실적 레이더, 상황실과 같은 비밀번호입니다.<br>한 번 열면 이 기기는 1년 동안 묻지 않습니다.</p><input type="password" name="pw" autocomplete="current-password" aria-label="비밀번호" placeholder="비밀번호" required><button class="btn gold" type="submit">열기</button><p id="unErr" role="alert"></p>`;
function unlockBox() {
  if ($('#unlockF')) return;
  const f = document.createElement('form'); f.id = 'unlockF'; f.className = 'card note door'; f.innerHTML = UNLOCK_HTML;
  main.prepend(f); bindUnlock(f);
}
function bindUnlock(f) {
  f.onsubmit = async (e) => { e.preventDefault(); const b = f.querySelector('button'); b.disabled = true;
    const r = await window.SeoksDoor.enter(f.pw.value);
    if (r.s !== 'open') { $('#unErr').textContent = r.s === 'busy' || r.s === 'net' ? '서버가 잠깐 바쁩니다.\n풀리면 넣으신 비밀번호로 저절로 열립니다.' : r.t; b.disabled = false; $('#unErr').classList.toggle('dim', r.s === 'busy' || r.s === 'net');
      if (r.s === 'busy' || r.s === 'net') window.SeoksDoor.again((x) => { if (x !== 'busy' && x !== 'net' && f.isConnected) f.requestSubmit(); }); return; }
    f.remove(); await flushOutbox(D, saveD).catch(() => 0); await syncBook(); show(tab); toast('장부에 연결했어요'); };
}
async function sendBook(body) {
  try {
    const r = await postBook(body);
    if ((r.warnings || []).length) toast(r.warnings.join(' · '));
    else toast(r.changed ? '장부에 넣었어요 — 보유가 바뀌어 판단을 요청해요(10분 뒤)' : '장부에 넣었어요 — 보유(종목·수량)는 그대로예요');
  } catch (e) {
    if (e.status === 400) { toast(`장부가 받지 않았어요 — ${e.message}`); return; }
    D = loadD(); D.outbox = [...(D.outbox || []), { at: new Date().toISOString(), body }]; saveD();
    toast('장부에 못 보냄 — 이 기기에 두고 다음에 다시 보내요');
  }
  await syncBook().catch(() => {});
  if (tab === 'account') renderAccount();
}
/* 장부에 못 보낸 것·이 기기에만 있던 계좌 — 계좌 탭 맨 위 한 줄 */
function pendingNote() {
  const n = (D.outbox || []).length, old = D.accounts.filter((x) => !x.server && hasAny(x));
  return `${!BOOK.on && BOOK.err === '잠금' ? `<form id="unlockF" class="card note door">${UNLOCK_HTML}</form>` : ''}${n ? `<p class="note warn">장부에 못 보낸 것 ${n}건 <button type="button" class="btn small" id="resend">다시 보내기</button></p>` : ''}${!D.migratedAt && old.length && !BOOK.on ? `<p class="note">이 기기 계좌 ${old.length}개는 장부에 연결되면 저절로 옮겨요(한 번만).</p>` : ''}`;
}
function bindPending() {
  if ($('#unlockF')) bindUnlock($('#unlockF'));
  if ($('#resend')) $('#resend').onclick = async () => { const k = await flushOutbox(D, saveD); toast(k ? `${k}건 보냈어요` : '아직 장부에 연결되지 않아요'); await syncBook(); renderAccount(); };
}

// ------------------------------------------------------------------ 백테스트(2판 — 앱 안에서 Stock 엔진을 직접, iframe 없음)
function btMine(sc) {
  const { v } = view(sc), cur = toBacktestAssets(mergeByKey(v.rows));
  if (!cur.assets.length) return { err: '시세가 있는 보유 종목이 없어요' };
  return { assets: cur.assets.slice(0, 20), skipped: cur.skipped };
}
function renderBacktest() {
  fixScope();
  const some = D.accounts.filter(hasAny);
  if (!some.length) { main.innerHTML = '<h1>백테스트</h1><p class="sub">계좌에 보유 종목이 들어오면 그 비중으로 백테스트를 할 수 있어요.</p>'; return; }
  let cur = btFill || scope; btFill = null;
  if (cur !== 'all' && !hasAny(accOf(cur) || {})) cur = some.length === 1 ? some[0].id : 'all';
  const scopes = [...(some.length > 1 ? [{ id: 'all', name: '모아보기' }] : []), ...some.map((a) => ({ id: a.id, name: a.name }))];
  if (cur === 'all' && some.length === 1) cur = some[0].id;
  const extra = btAlt; btAlt = null;
  renderBacktestIn(main, { scopes, current: cur, mineOf: btMine, extra, toast });
}

// ------------------------------------------------------------------ 판단(보유가 바뀔 때만 API)
const PRINCIPLES = `석스님의 투자 생각(이 틀 안에서 판단한다):
- 자산을 AI·빅테크 / 반도체 / 사이버보안 세 축에 집중한다. 병목 투자 — AI 인프라에서 AI 활용으로, 오래 일관되게.
- 기계적 손절보다 '처음 산 논리가 깨졌나'를 본다(가격은 깨짐 조건이 아니다). 실적 뒤 약세에 종목을 바꾸는 뇌동매매를 경계하고 비중 조정으로 대응한다.
- 넓은 분산이나 작은 비중 바벨은 권하지 않는다. 새 섹터는 세 축 중 하나를 물갈이할 확신이 설 때만 "무엇을 빼고 무엇을 넣자" + 그 안의 대장주로.
- 모두가 환희일 때는 비중을 조금 줄이고, 공포일 때 팔지 않는다.`;
const JUDGE_SYS = `너는 석스님 한 사람의 개인 자산 담당자다. 받은 계좌(비중·손익)만 놓고 지금 괜찮은지 솔직하게 말한다. 정해진 비율에 맞추는 점검이 아니라, 쏠림과 낙폭이 감당할 만한지, 지금 시기(오늘 석스 브리프 국면·심리·논리 카드)와 맞는지, 종목마다 처음 논리가 살아 있는지를 본다.
${PRINCIPLES}
자료 읽는 법: holdings는 비중이 큰 순서다(group은 세 축 어디인지). risk.stress는 지금 비중을 과거 위기 구간에 넣은 원화 손익 %, risk.twins는 1년 동안 거의 같이 움직인 짝이다. stocks에는 종목별 차트 숫자·분기 실적·실적 레이더 카드(어닝콜 요지)·다음 실적일·공매도 비중·오늘 브리프에 나온 글이 있다. 어떤 종목에 자료가 없으면 없다고 하고 짐작하지 않는다.
규칙: 숫자는 받은 자료에 있는 것만 쓴다(새 숫자·목표가·미래 가격을 지어내지 않는다). 확신(confidence)은 근거들이 같은 쪽을 가리키고 자료가 충분할 때만 높인다. 정말 모르겠으면 verdict를 '보류'로 둔다. 종목 줄은 비중 1% 넘는 것은 빠짐없이, 한 줄씩. 일정 날짜는 자료에 있는 것만. 한국어 한다체, 짧고 구체적으로. 현금과 원화·달러 구성도 본다.
스키마: {"verdict":"괜찮음|조심|손볼 것|보류","confidence":0~100,"headline":"이 계좌에 대한 지금 판단 한 문장","risk":{"level":"낮음|보통|높음|매우 높음","why":"쏠림과 과거 위기 낙폭 근거 1~2문장"},"timing":{"fit":"맞음|일부 안 맞음|안 맞음","why":"지금 국면과 이 비중 1~2문장"},"stocks":[{"key":"받은 key 그대로","call":"유지|지켜볼 것|줄일 후보","why":"이유 한 줄"}],"next":[{"date":"MM/DD","what":"볼 일정(실적·지표)"}],"dont":["지금 하지 말 것"],"split":null}`;
function pathHtml(path) {
  if (!path?.length) return '';
  return `<details style="margin-top:10px"><summary>판단 단계 ${path.length} — ${path.map((p) => esc(p.stage)).join(' → ')}</summary><ul class="list">${path.map((p) => p.votes ? `<li><b>협의체</b> ${p.votes.map((v) => `<br><span class="cap">${esc(v.lens)}</span> ${esc(v.out.verdict || '')} · 확신 ${esc(v.out.confidence ?? '')} — <span class="sub">${esc(v.out.headline || '')}</span>`).join('')}</li>` : `<li><b>${esc(p.stage)}</b> <span class="cap">${esc(p.model)}</span> ${esc(p.out?.verdict || '')} · 확신 ${esc(p.out?.confidence ?? '')}<br><span class="sub">${esc(p.out?.headline || '')}</span>${p.out?.split ? `<br><span class="cap">갈린 곳: ${esc(p.out.split)}</span>` : ''}</li>`).join('')}</ul></details>`;
}
const JOBS = {}; /* 계좌 id → {t0, base} 진행 중 판단(탭을 옮겨도 이어짐) */
const r1 = (x) => (x == null || !isFinite(x) ? null : +x.toFixed(1));
/* 공개 자료는 한 번 받아 30분 쓴다 — 여러 종목이 한꺼번에 물어도 요청은 하나, 실패는 기억하지 않는다 */
const CACHE = {};
function getJson(url) {
  const c = CACHE[url]; if (c && Date.now() - c.at < 18e5) return c.p;
  const p = fetch(url, { cache: 'no-cache' }).then((x) => { if (!x.ok) throw new Error(`${url} ${x.status}`); return x.json(); });
  CACHE[url] = { at: Date.now(), p }; p.catch(() => { delete CACHE[url]; }); return p;
}
async function radarOf(k) {
  const newest = (l, f) => (l || []).filter((i) => i[f] === k).sort((a, b) => String(b.call_date).localeCompare(String(a.call_date)))[0];
  const [brief, full] = await Promise.all(['/radar/briefs.json', '/radar/latest.json'].map((u) => getJson(u).catch(() => ({}))));
  const x = newest(brief.items, 'ticker'), y = newest(full.items, 't'); /* 요지는 최근 12곳뿐이라, 나머지는 회사마다 최신 콜 묶음에서 */
  if (!x && !y) return null;
  const links = (y?.links || []).slice(0, 5).map((l) => l.line);
  if (x && !(y && String(y.call_date) > String(x.call_date))) return { period: x.period, call_date: x.call_date, tag: x.tag, lines: (x.lines || []).slice(0, 3), links };
  return { period: y.period, call_date: y.call_date, tag: null, lines: [y.verdict?.line, ...(y.changed || []).map((c) => c.text), ...(y.left || [])].filter(Boolean).slice(0, 3), links };
}
async function earnDate(k) { const rows = (await getJson('/core/data/earnings_cal.json')).rows || [], us = String(ymdIn(Date.now() / 1000, 'America/New_York')), t = `${us.slice(0, 4)}-${us.slice(4, 6)}-${us.slice(6)}`; const x = rows.filter((r) => r[1] === k && r[0] >= t).sort((a, b) => a[0].localeCompare(b[0]))[0]; return x ? `${x[0]}${x[2] === 'bmo' ? ' 장 전' : x[2] === 'amc' ? ' 장 뒤' : ''}(미국 날짜)` : null; }
async function payloadOf(sc) {
  const { v, rows } = view(sc), M = await marketCtx(), { B, nums, _short, ...m } = M;
  const held = rows.filter((r) => !r.isCash && r.weight >= 0.005).slice(0, 15);
  let risk = null; try { const rc = await riskCheck(v, { ...settings(), capSingle: 100, capProduct: 100 }); risk = { like_n_stocks: r1(rc.effN), top3_pct: r1(rc.top3 * 100), usd_pct: r1(rc.usd * 100), avg_corr_3y: rc.avgCorr == null ? null : +rc.avgCorr.toFixed(2), stress: rc.stress.map((x) => [x.name, r1(x.ret == null ? null : x.ret * 100), `비중 ${Math.round(x.covered * 100)}%만 계산`]) }; } catch { /* 없음 */ }
  if (risk) risk.twins = await twins(held.map((r) => r.key)).catch(() => []);
  const stocks = await Promise.all(held.map(async (r) => {
    const k = r.key, nm = String(r.name || '').replace(/\s*\(.*$/, '');
    const said = (B?.front?.hot || []).filter((h) => { const t = subN([h.title, ...(h.fact || []), h.meaning].join(' '), nums); return (/^[A-Z.]{2,}$/.test(k) && new RegExp(`\\b${k.replace('.', '\\.')}\\b`).test(t)) || (nm.length >= 2 && t.includes(nm)); }).map((h) => ({ title: h.title, meaning: subN(h.meaning, nums).slice(0, 350) }));
    const [chart, earnings, radar, ed] = await Promise.all([tech(k), fundamentals(k), radarOf(k), earnDate(k)].map((x) => x.catch(() => null))); /* 한 종목 자료가 비어도 판단은 이어진다 */
    return { key: k, chart, earnings, radar, next_earnings: ed || B?.front?.cal_look?.[k] || null, short_volume_pct: _short?.[k] ?? null, in_todays_brief: said };
  }));
  const group = {}; for (const r of rows) group[r.axis] = r1((group[r.axis] || 0) + r.weight * 100);
  return { today: today(), scope: sc === 'all' ? `모든 계좌 합(계좌 ${D.accounts.filter(hasAny).length}개)` : '계좌 하나',
    holdings: rows.map((r) => ({ key: r.key, name: r.name, group: r.axis, kind: r.exp?.cls || null, weight_pct: r1(r.weight * 100), pl_pct: r.isCash ? null : r1(r.plPct == null ? null : r.plPct * 100), today_pct: r.isCash ? null : r1(r.dayPct == null ? null : r.dayPct * 100) })),
    group_pct: group, risk, stocks, server_check: feedBrief(), ...m };
}
const slim = (p) => (p.votes ? { stage: p.stage, model: p.model, votes: p.votes.map((x) => ({ lens: x.lens, out: { verdict: x.out?.verdict, confidence: x.out?.confidence, headline: x.out?.headline } })) } : { stage: p.stage, model: p.model, out: { verdict: p.out?.verdict, confidence: p.out?.confidence, headline: p.out?.headline, split: p.out?.split || null } });
async function startJudge(sc) {
  if (JOBS[sc]) { if (JOBS[sc].fp !== fpOf(sc)) JOBS[sc].again = true; return; } /* 판단 중에 보유가 바뀌면 끝난 뒤 한 번 더 */
  const fp = fpOf(sc); if (!fp) { toast('판단할 종목이 없어요'); return; }
  const J = JOBS[sc] = { t0: Date.now(), base: '자료 모으는 중…', fp };
  const tick = setInterval(() => { const s = $('#jStep'); if (s && s.dataset.sc === sc) s.textContent = `${J.base} ${Math.round((Date.now() - J.t0) / 1000)}초`; }, 500);
  redrawJudge(sc);
  let err = null;
  try {
    const payload = await payloadOf(sc);
    const r = await escalate({ system: JUDGE_SYS, payload, minConf: 60, onStep: (s) => { J.base = s; } });
    const names = Object.fromEntries(payload.holdings.map((h) => [h.key, h.name]));
    const rec = { at: new Date().toISOString(), fp, by: r.by, model: r.path[r.path.length - 1].model, brief: payload.brief?.edition || null, sec: Math.round((Date.now() - J.t0) / 1000), names, out: r.final, path: r.path.map(slim) };
    D = loadD();
    if (sc === 'all' || accOf(sc)) { D.judgments[sc] = [rec, ...(D.judgments[sc] || [])].slice(0, KEEP); saveD(); }
  } catch (e) { err = e.message; }
  finally { clearInterval(tick); delete JOBS[sc]; }
  if (J.again && fpOf(sc) && fpOf(sc) !== J.fp) { startJudge(sc); return; }
  redrawJudge(sc, err);
  if (err) toast(`판단을 받지 못했어요 — ${err}`); else if (!(tab === 'judge' && scope === sc)) toast('판단이 나왔어요 — 판단 탭에서 보세요');
}
function redrawJudge(sc, err = null) { if (tab === 'judge' && scope === sc && $('#judge')) drawJudge(sc, err); }
function drawJudge(sc, err = null) {
  const box = $('#judge'); if (!box) return;
  const list = D.judgments[sc] || [], j = list[0], fp = fpOf(sc), changed = j && j.fp !== fp, J = JOBS[sc];
  /* 2판: 기본은 장부 판단(전략실·B 구독 Claude — 보유가 바뀌면 서버가 판단 요청을 올림). 앱 API 판단은 '지금 바로(API)' 하나만 */
  const a = accOf(sc), entry = BOOK.data?.judgments?.[sc === 'all' ? 'all' : sc] || null;
  const nameOf = (k) => D.accounts.flatMap((x) => x.holdings || []).find((h) => h.key === k)?.name || infoOf(k)?.n || k;
  const trig = (BOOK.data?.triggers || []).filter((t) => sc === 'all' || !t.account || t.account === sc);
  const server = ''; /* 장부 판단은 판단 탭 위쪽(panels.js)이 그림 — 여기는 '지금 바로(API)'만 */
  const api = `<section class="card judge" style="margin-top:12px"><div class="spread"><h2 style="font-size:17px">${BOOK.data ? '지금 바로(API) 판단' : sc === 'all' ? '모든 계좌를 합친 판단' : '이 계좌 판단'}</h2><div class="row">${J ? '' : `<button class="btn ${BOOK.data ? 'small' : !j || changed ? 'gold' : 'small'}" type="button" id="jBtn">${BOOK.data ? '지금 바로(API)' : j ? '다시 판단 받기' : '판단 받기'}</button>`}</div></div>
    ${BOOK.data ? '<p class="cap" style="margin:0">급할 때만 — 서버 공용 키로 바로 판단해요. 기본 판단은 위 장부 판단이에요.</p>' : ''}
    ${J ? `<p class="note" role="status"><span id="jStep" data-sc="${esc(sc)}">${esc(J.base)}</span><br><span class="cap">보통 1~4분 걸려요. 이 화면을 켜 둔 채로 기다려 주세요(다른 탭은 봐도 돼요).</span></p>` : ''}
    ${err ? `<p class="note warn">${esc(err)}</p>` : ''}
    ${changed && !J ? '<p class="note warn">보유가 바뀌었어요 — 아래는 바뀌기 전 판단이에요.</p>' : ''}
    ${j ? (BOOK.data ? `<details><summary>마지막 API 판단 ${esc(fmtAt(j.at, 5))}</summary>${judgeHtml(j)}</details>` : judgeHtml(j)) : J ? '' : `<p class="sub">아직 API 판단이 없어요. 비중만 보내고 금액은 보내지 않아요.</p>`}
    ${list.length > 1 ? `<details style="margin-top:12px"><summary>지난 API 판단 ${list.length - 1}개</summary>${list.slice(1).map((x) => `<details class="old"><summary><b class="num">${esc(fmtAt(x.at, 2).slice(0, 14))}</b> <span class="pill ${vCls(x.out?.verdict)}">${esc(x.out?.verdict || '')}</span> ${esc(x.out?.headline || '')}</summary>${judgeHtml(x)}</details>`).join('')}</details>` : ''}</section>`;
  box.innerHTML = `${server}<details class="card more"><summary>급할 때 — 지금 바로(API) 판단</summary>${api}</details>`;
  if (J || err) $('details', box).open = true;
  if (BOOK.data) bindJudgeCard(box, entry, (weights, name) => { btAlt = { name, weights }; btFill = sc; go('backtest'); }, () => { BOOK.data.acks = { ...(BOOK.data.acks || {}) }; toast('확인 — 다시 알리지 않아요'); });
  if ($('#jBtn')) $('#jBtn').onclick = () => startJudge(sc);
  bindKeyBox();
}
const vCls = (v) => (/손볼|매우 높음|^안 맞음|줄일/.test(v || '') ? 'warn' : /괜찮음|낮음|^맞음|유지/.test(v || '') ? 'ok' : '');
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
function judgeHtml(j) {
  const o = j.out || {}, nm = (k) => j.names?.[k] || infoOf(k)?.n || k;
  return `<p class="cap" style="margin:0">${esc(fmtAt(j.at))} · ${esc(j.by || '')} · ${esc(j.model || '')}${j.brief ? ` · 브리프 ${esc(j.brief)}` : ''}</p>
    <div class="row" style="margin-top:8px"><span class="pill big ${vCls(o.verdict)}">${esc(o.verdict || '–')}</span><b style="font-size:18px">확신 ${esc(o.confidence ?? '–')}</b></div>
    <p class="head">${esc(o.headline || '')}</p>
    <div class="grid half">${[['위험', o.risk?.level, o.risk?.why], ['지금 시기와', o.timing?.fit, o.timing?.why]].map(([t, v, w]) => `<div><h3>${t} <span class="pill ${vCls(v)}">${esc(v || '–')}</span></h3><p class="sub" style="margin:0">${esc(w || '')}</p></div>`).join('')}</div>
    ${arr(o.stocks).length ? `<h3>종목마다</h3><ul class="calls">${arr(o.stocks).map((s) => `<li><b>${esc(nm(s.key))}</b><span class="pill ${vCls(s.call)}">${esc(s.call || '–')}</span><span class="sub">${esc(s.why || '')}</span></li>`).join('')}</ul>` : ''}
    <div class="grid half">${arr(o.next).length ? `<div><h3>볼 일정</h3><ul class="list">${arr(o.next).map((n) => `<li><b class="num">${esc(n?.date || '')}</b> ${esc(typeof n === 'string' ? n : n?.what || '')}</li>`).join('')}</ul></div>` : ''}${arr(o.dont).length ? `<div><h3>하지 말 것</h3><ul class="list">${arr(o.dont).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div>` : ''}</div>
    ${pathHtml(j.path)}<p class="cap">투자 권유가 아니라 받은 자료로 낸 점검이에요. 결정은 석스님이 하시면 돼요.</p>`;
}

// ------------------------------------------------------------------ 로그인·탭
const LOGIN_HTML = `<section class="card login"><h1>석스 자산관리사</h1><p class="sub">Seok's Stock과 같은 계정으로 로그인해요. 개인 자료는 이 계정 비밀번호로 암호화돼 있어요.</p>
    <form id="lf"><label class="f">아이디<input id="lid" autocomplete="username" autocapitalize="none" autocorrect="off" spellcheck="false"></label><label class="f" style="margin-top:8px">비밀번호<input id="lpw" type="password" autocomplete="current-password"></label>
    <p class="note warn" id="lerr" hidden></p><div class="row" style="margin-top:12px"><button class="btn gold" type="submit">들어가기</button></div><p class="cap">이 기기에서 한 번 로그인하면 로그아웃하기 전까지 기억해요.</p></form></section>`;
function renderLogin() {
  document.body.classList.add('locked');
  if (!$('#lf')) main.innerHTML = LOGIN_HTML; /* index.html이 먼저 그려 둔 칸이면 친 글자를 지우지 않는다 */
  const f = $('#lf');
  if (wasMoved()) { $('#lerr').hidden = false; $('#lerr').textContent = '비밀번호가 바뀌었어요. 새 비밀번호로 다시 로그인해 주세요.'; }
  const submit = async () => {
    const b = f.querySelector('button'); b.disabled = true; b.textContent = '여는 중…';
    const r = await login($('#lid').value, $('#lpw').value, true).catch((e) => ({ ok: false, error: `로그인하지 못했어요 — 다시 눌러 주세요(${e.message})` }));
    if (!r.ok) { b.disabled = false; b.textContent = '들어가기'; $('#lerr').hidden = false; $('#lerr').textContent = r.error; return; }
    start();
  };
  f.onsubmit = (e) => { e.preventDefault(); submit(); };
  if (window.__wealthPending) { window.__wealthPending = false; submit(); } /* 모듈이 오기 전에 누른 '들어가기' */
}
function go(t) { if (location.hash === `#${t}`) show(t); else location.hash = `#${t}`; }
async function show(t) {
  if (String(t).startsWith('imp=')) history.replaceState(null, '', `${location.pathname}#account`); /* 없앤 옛 '바로 반영' 링크 — 주소에 남지 않게 지움 */
  t = String(t || '').split('=')[0] || 'today';
  if (t === 'mine') t = 'acc'; /* 옛 '내 계좌' 주소 */
  tab = TABS.includes(t) ? t : 'today';
  if (tab !== 'report') document.title = '석스 자산관리사';
  $$('.tabs button').forEach((b) => b.setAttribute('aria-selected', b.dataset.tab === (tab === 'port' ? 'perf' : DEEP[tab] ? 'why' : tab)));
  $('.askb')?.setAttribute('aria-current', tab === 'ask' ? 'page' : 'false');
  const four = PB.includes(tab); document.body.classList.toggle('pbm', four); $$('link[data-old]').forEach((l) => { l.disabled = four; });
  $$('#moreMenu [data-tab]').forEach((b) => b.setAttribute('aria-current', b.dataset.tab === tab ? 'page' : 'false'));
  if ($('#moreMenu')) $('#moreMenu').open = false;
  D = loadD();
  document.body.classList.toggle('rep', tab === 'report');
  try { ({ today: renderFour, acc: renderFour, why: renderFour, perf: renderFour, goal: renderFour, order: renderFour, reason: renderFour, port: renderPort, report: renderReport, account: renderAccount, judge: renderJudge, pick: renderPick, act: renderAct, ask: renderAsk, upload: renderUpload, history: renderHistory, backtest: renderBacktest })[tab](); }
  catch (e) { console.error(e); main.innerHTML = `<p class="note warn">화면을 표시하다가 멈췄어요: ${esc(e.message)}</p>`; }
  if (tab === 'account') tickPrices().catch(() => {});
}
// ------------------------------------------------------------------ 리포트 보기 + PDF(12/10 13:43 석스님 "자산운용사의 리포트처럼 … pdf로 저장하면 그럴싸하게")
let repScope = null;
const REPK = 'wealth.repOpt';
const repOpt = () => { try { return { hide: false, council: true, ...JSON.parse(localStorage.getItem(REPK) || '{}') }; } catch { return { hide: false, council: true }; } };
function renderReport() {
  fixScope();
  const o = repOpt(), sc = repScope && (repScope === 'all' || accOf(repScope)) ? repScope : scope;
  const a = accOf(sc), T = totals(sc), { rows, cur, fx } = T, isAll = sc === 'all';
  const M = (krw, sign = false) => (o.hide ? '<span class="cap">—</span>' : money(krw, cur, fx, sign));
  const entry = BOOK.data?.judgments?.[isAll ? 'all' : sc] || null, j = entry?.latest || null;
  const arr2 = (x) => (Array.isArray(x) ? x : x ? [x] : []), t2 = (x) => (x == null ? '' : typeof x === 'object' ? x.text || x.what || x.why || JSON.stringify(x) : String(x));
  const asof = today(), who = isAll ? `모아보기 — 계좌 ${D.accounts.filter(hasAny).length}개` : a?.name || '';
  const axisSum = {}; for (const r of rows) axisSum[r.axis] = (axisSum[r.axis] || 0) + r.weight;
  const AXK = { ai: 'AI·빅테크', semi: '반도체', cyber: '사이버보안', other: '세 축 밖', cash: '현금' };
  const sb = BOOK.data?.scoreboard, trig = (BOOK.data?.triggers || []).filter((t) => isAll || !t.account || t.account === sc);
  const ch = (BOOK.data?.changes || []).filter((x) => isAll || x.account === sc).slice(0, 12);
  const doNow = arr2(j?.do_now).map(t2), beta = j?.beta?.port ?? j?.port_beta ?? null;
  document.title = `석스 자산관리사 리포트 ${asof}`;
  main.innerHTML = `<div class="repbar noprint"><div class="row"><button type="button" class="btn" id="repBack">‹ 돌아가기</button>
      <label class="cap">대상 <select id="repSc">${[...(D.accounts.filter(hasAny).length > 1 ? [['all', '모아보기']] : []), ...D.accounts.filter(hasAny).map((x) => [x.id, x.name])].map(([id, n]) => `<option value="${esc(id)}" ${id === sc ? 'selected' : ''}>${esc(n)}</option>`).join('')}</select></label>
      <label class="cap"><input type="checkbox" id="repHide" ${o.hide ? 'checked' : ''}> 금액 숨기기(비중·%만)</label>
      <label class="cap"><input type="checkbox" id="repCouncil" ${o.council ? 'checked' : ''}> 위원 의견 넣기</label>
      <button type="button" class="btn gold" id="repPdf">PDF 저장</button></div><p class="cap">아이패드: PDF 저장 → 공유 버튼 → ‘PDF로 저장’ · PC: 프린터를 ‘PDF로 저장’으로.</p></div>
  <article class="report" id="report" data-textfit="off">
    <header class="rcover"><div><div class="kicker">SEOK'S WEALTH REPORT</div><h1>석스 자산관리사 리포트</h1><p class="sub">${esc(who)} · 기준일 ${esc(asof)} · 시세 ${esc(pricedAt ? fmtAt(pricedAt) : '마지막 저장')} · 환율 ${fx.toFixed(1)}원</p></div></header>
    <section class="rsec"><h2>요약</h2>
      ${j ? `<p class="rlead"><span class="pill big">${esc(j.verdict || '')}</span> ${esc(j.headline || '')}</p>` : '<p class="sub">장부 판단이 아직 없어요.</p>'}
      <div class="rkpi">
        <div><span>총평가액</span><b>${M(T.total)}</b></div>
        <div><span>오늘</span><b class="${dcls(T.day)}">${T.dayPct == null ? '–' : chg(T.dayPct, 2)}</b></div>
        <div><span>평가 손익</span><b class="${dcls(T.pl)}">${T.plPct == null ? '–' : chg(T.plPct)}</b>${o.hide ? '' : `<small>${M(T.pl, true)}</small>`}</div>
        <div><span>배당(연, 추정)</span><b id="repDiv">…</b></div>
        <div><span>포트 베타</span><b>${beta == null ? '–' : esc(beta)}</b></div>
      </div>
      <table class="rt"><tbody><tr><th>지금 할 일</th><td>${esc(doNow[0] || (j ? '할 일 없음' : '판단 대기'))}</td></tr><tr><th>다음 결정일</th><td>${esc(t2(sb?.next_decision) || arr2(j?.watch).map((w) => (typeof w === 'object' ? `${w.date || ''} ${w.what || ''}` : w))[0] || '–')}</td></tr><tr><th>성적표</th><td>${esc(sb?.line || '채점 전')}</td></tr></tbody></table>
    </section>
    <section class="rsec two"><div><h2>자산 배분</h2>${donut(rows)}</div><div><h3>축별</h3><table class="rt">${Object.entries(axisSum).sort((x, y) => y[1] - x[1]).map(([k, w]) => `<tr><td>${esc(AXK[k] || k)}</td><td class="r num">${pct(w)}</td></tr>`).join('')}</table>
      ${isAll ? `<h3>계좌별</h3><table class="rt">${D.accounts.filter(hasAny).map((x) => { const t = totals(x.id); return `<tr><td>${esc(x.name)}</td><td class="r num">${pct(t.total / (T.total || 1))}</td><td class="r num ${dcls(t.plPct)}">${t.plPct == null ? '–' : chg(t.plPct)}</td></tr>`; }).join('')}</table>` : ''}</div></section>
    <section class="rsec"><h2>보유 종목</h2><table class="rt zebra"><thead><tr><th>종목</th><th class="r">현재가</th><th class="r">오늘</th>${o.hide ? '' : '<th class="r">평가액</th>'}<th class="r">손익</th><th class="r">비중</th><th class="r">배당</th></tr></thead><tbody>
      ${rows.map((r) => `<tr><td>${esc(r.name)}${r.isCash ? '' : ` <span class="cap">${esc(r.key)}</span>`}</td><td class="r">${r.isCash ? '' : px(r.price, r.cur)}</td><td class="r num ${dcls(r.dayPct)}">${r.dayPct == null || r.isCash ? '' : chg(r.dayPct, 2)}</td>${o.hide ? '' : `<td class="r">${M(r.value)}</td>`}<td class="r num ${dcls(r.plPct)}">${r.plPct == null ? '' : chg(r.plPct)}</td><td class="r num">${pct(r.weight)}</td><td class="r num" data-rdv="${esc(r.key)}"></td></tr>`).join('')}</tbody></table></section>
    ${j && arr2(j.stocks).length ? `<section class="rsec"><h2>종목 판단</h2>${arr2(j.stocks).map((x) => { const m = x.mine || {}; return `<div class="rstk"><h3>${esc(x.name || x.key || x.ticker)} <span class="pill">${esc(typeof m === 'string' ? m : m.call || '')}</span></h3><p class="sub">${esc(typeof m === 'string' ? '' : m.why || '')}</p><dl class="kv">${[['펀더멘털', x.fundamental], ['센티멘털', x.sentiment], ['매크로', x.macro], ['강점', x.strength], ['약점', x.weakness]].filter(([, v]) => v).map(([k, v]) => `<dt>${k}</dt><dd>${esc(t2(v))}</dd>`).join('')}</dl></div>`; }).join('')}</section>` : ''}
    ${o.council && j && arr2(j.council).length ? `<section class="rsec"><h2>위원별 의견</h2>${arr2(j.council).map((m) => `<div class="member"><b>${esc(m.lens || m.member || '위원')}</b> — ${esc(m.conclusion || m.verdict || '')}${m.prob != null ? ` · ${esc(m.prob)}%` : ''}${m.evidence || m.why ? `<p><span class="k">근거</span> ${esc(t2(m.evidence || m.why))}</p>` : ''}${m.worry ? `<p><span class="k">걱정</span> ${esc(t2(m.worry))}</p>` : ''}${m.alt ? `<p><span class="k">대안</span> ${esc(t2(m.alt))}</p>` : ''}</div>`).join('')}</section>` : ''}
    ${j && arr2(j.alternatives).length ? `<section class="rsec"><h2>대안 방향</h2><table class="rt zebra"><thead><tr><th>방향</th><th>뺀다</th><th>넣는다</th><th class="r">MDD 지금→대안</th><th class="r">CAGR 지금→대안</th></tr></thead><tbody>${arr2(j.alternatives).map((x) => { const b = x.backtest || {}; return `<tr><td><b>${esc(x.direction || x.name || '')}</b>${x.why ? `<br><span class="cap">${esc(x.why)}</span>` : ''}</td><td>${esc(arr2(x.out).map(t2).join(', '))}</td><td>${esc(arr2(x.in).map(t2).join(', '))}</td><td class="r num">${esc(b.mdd ?? '–')} → ${esc(b.alt_mdd ?? '–')}</td><td class="r num">${esc(b.cagr ?? '–')} → ${esc(b.alt_cagr ?? '–')}</td></tr>`; }).join('')}</tbody></table></section>` : ''}
    ${trig.length ? `<section class="rsec"><h2>걸어 둔 트리거</h2><table class="rt zebra"><thead><tr><th>대상</th><th>조건</th><th>행동</th><th>상태</th><th>기한</th></tr></thead><tbody>${trig.map((t) => `<tr><td>${esc(t2(t.target))}</td><td>${esc(typeof t.cond === 'object' ? `${t.cond.type || ''} ${t.cond.value ?? ''}` : t2(t.cond))}</td><td>${esc(t2(t.action))}</td><td>${esc(t.state || '')}</td><td class="num">${esc(t.until || '')}</td></tr>`).join('')}</tbody></table></section>` : ''}
    ${ch.length ? `<section class="rsec"><h2>바뀐 기록</h2><table class="rt zebra"><tbody>${ch.map((x) => `<tr><td class="num">${esc(fmtAt(x.ts).slice(0, 16))}</td><td>${esc(accName(x.account))}</td><td>${esc((x.diff || []).map((d) => `${d.ticker} ${o.hide ? (d.after > d.before ? '늘림' : d.after ? '줄임' : '뺌') : `${d.before}→${d.after}주`}`).join(' · '))}</td></tr>`).join('')}</tbody></table></section>` : ''}
    <footer class="rfoot">판단 출처: ${esc(j ? `${j.by || '전략실'} · ${j.model || ''} · ${fmtAt(j.at || j.made || '')}${j.criteria_v ? ` · 기준 v${j.criteria_v}` : ''}` : '–')} · 가격·수익률·배당은 코드 계산(Stock 시세 DB) · 투자 권유가 아니며 결정은 석스님이 하시면 됩니다.</footer>
  </article>`;
  /* 쪽마다 머리(제목·기준일) — @page 여백 칸(크롬·엣지), 꼬리는 app.css의 쪽 번호 */
  let ph = $('#repPage'); if (!ph) { ph = document.createElement('style'); ph.id = 'repPage'; document.head.append(ph); }
  ph.textContent = `@page{@top-left{content:${JSON.stringify(`석스 자산관리사 · ${who}`)};font-size:8.5pt;color:#777}@top-right{content:${JSON.stringify(`기준일 ${asof}`)};font-size:8.5pt;color:#777}}`;
  const save = (k, v) => { const x = repOpt(); x[k] = v; try { localStorage.setItem(REPK, JSON.stringify(x)); } catch { /* 없음 */ } renderReport(); };
  $('#repBack').onclick = () => { history.back(); };
  $('#repSc').onchange = (e) => { repScope = e.target.value; renderReport(); };
  $('#repHide').onchange = (e) => save('hide', e.target.checked);
  $('#repCouncil').onchange = (e) => save('council', e.target.checked);
  $('#repPdf').onclick = () => { document.title = `석스 자산관리사 리포트 ${asof}`; window.print(); };
  divOf(sc).then((d) => { const el = $('#repDiv'); if (!el) return; el.innerHTML = d ? (o.hide && T.total ? `${(d.annual / T.total * 100).toFixed(2)}%` : M(d.annual)) : '자료 없음'; if (d) $$('[data-rdv]').forEach((c) => { const r = rows.find((x) => x.key === c.dataset.rdv), v = d.by[c.dataset.rdv]; c.textContent = v && r?.value ? `${(v / r.value * 100).toFixed(1)}%` : ''; }); });
}
let askTimer = null, askClock = null;
const ASKING = new Set(); /* 지금 따라가는 질문 id */
/* 12/11 물어보기 API 협의체(서버 core/wealth/ask_api.py): POST /api/wealth/ask → {id, status:'생각 중'} → 2초마다 GET /api/wealth/ask/<id>.
   서버가 아직 옛 코드면(404·503) 예전 길(/api/wealth/qa → 전략실)로 */
async function askApi(text, sc, mode) {
  const r = await fetch('/api/wealth/ask', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ q: text, scope: sc, mode }) });
  if (r.status === 404 || r.status === 503) return null;
  const j = await r.json().catch(() => ({}));
  if (!r.ok || !j.ok) throw new Error(j.error || `서버 ${r.status}`);
  return j;
}
async function askStatus(id) { const r = await fetch(`/api/wealth/ask/${encodeURIComponent(id)}`, { cache: 'no-store' }); return r.ok ? r.json() : null; }
function renderAsk() {
  const draw = (list) => {
    const keep = $('#askF')?.t.value || '';
    main.innerHTML = BOOK.on || BOOK.data ? askScreen(list) : noBook();
    const f = $('#askF'); if (!f) return; f.t.value = keep; bindAsk(main, list);
    f.onsubmit = async (e) => { e.preventDefault(); const t = f.t.value.trim(); if (!t) return; const b = f.querySelector('button'); b.disabled = true;
      try {
        const a = await askApi(t, scope || 'all', askMode());
        const q = a ? { id: a.id, q: t, at: new Date().toISOString(), status: a.status, kind: a.kind, mode: a.mode, note: a.note, engine: 'api-2' } : await sendAsk(t);
        f.t.value = ''; if (BOOK.data) BOOK.data.qa = [q, ...(BOOK.data.qa || []).filter((x) => x.id !== q.id)]; showAsk(q.id); draw(BOOK.data?.qa || [q]); if (innerWidth <= 640) $('#tdA')?.scrollIntoView({ behavior: 'smooth' }); else scrollTo(0, 0);
        if (innerWidth > 640 || a?.status !== '생각 중') toast(a ? (a.status === '생각 중' ? (a.mode === 'one' ? '바로 답을 쓰고 있어요' : '의논을 시작했어요') : a.note || '질문을 받았어요') : '질문을 보냈어요 — 답이 오면 알려 드려요');
        if (a && a.status === '생각 중') follow(a.id);
      } catch (err) { toast(`보내지 못했어요 — ${err.message}`); b.disabled = false; } };
  };
  const follow = (id) => { /* 답이 올 때까지 2초마다(최대 11분) — 질문마다 루프 하나, 탭을 벗어나면 멈춤(다시 오면 이어서) */
    if (ASKING.has(id)) return;
    ASKING.add(id);
    let n = 0;
    const stop = () => { ASKING.delete(id); };
    const tick = async () => {
      if (tab !== 'ask' || ++n > 330) return stop();
      const s = await askStatus(id).catch(() => null);
      if (tab !== 'ask') return stop();
      if (s && BOOK.data) {
        const q = (BOOK.data.qa || []).find((x) => x.id === id);
        if (q) Object.assign(q, { status: s.status, seats: s.seats, via: s.via, mode: s.mode, sec: s.status === '답함' ? s.sec : null, answer: s.answer || q.answer, answered_at: s.answered_at || q.answered_at, note: s.note, kind: s.kind || q.kind });
        if (!$('#askF')?.t.value) draw(BOOK.data.qa);
        if (s.status !== '생각 중') { toast(s.answer ? '답이 왔어요' : s.note || '조금 뒤 다시 해 볼게요'); return stop(); }
      }
      setTimeout(tick, 2000);
    };
    setTimeout(tick, 2000);
  };
  draw(BOOK.data?.qa || []);
  for (const q of BOOK.data?.qa || []) if (q.status === '생각 중' && q.engine === 'api-2') follow(q.id);
  clearInterval(askClock);
  askClock = setInterval(() => { if (tab !== 'ask') { clearInterval(askClock); return; } for (const el of $$('[data-askclock]')) { const s = Math.max(0, Math.round((Date.now() - new Date(el.dataset.askclock)) / 1e3)); el.textContent = `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`; } }, 1000);
  clearInterval(askTimer);
  askTimer = setInterval(async () => { if (tab !== 'ask') { clearInterval(askTimer); return; } if (document.hidden || !(BOOK.data?.qa || []).some((q) => !q.answer && !ASKING.has(q.id))) return; /* 전략실로 넘어간 답·5분 넘긴 질문도 계속 봄 */ const l = await getAsk().catch(() => null); if (l && BOOK.data) { const had = BOOK.data.qa.filter((q) => q.answer).length; BOOK.data.qa = l; if (l.filter((q) => q.answer).length > had) toast('답이 왔어요'); if ($('#askF') && !$('#askF').t.value) draw(l); } }, 3e4);
}
/* ------------------------------------------------------------------ 판단 · 추천 · 행동 요령(12/11 화면 개편 — 그리기는 panels.js) */
const nameOfK = (k) => D.accounts.flatMap((x) => x.holdings || []).find((h) => h.key === k)?.name || infoOf(k)?.n || k;
const noBook = () => `<p class="note warn">장부에 연결하지 못했어요${BOOK.err ? `(${esc(BOOK.err)})` : ''} — 계좌 탭에서 장부를 먼저 연결해 주세요.</p>`;
const EARN = {};
function earnOfSync(k) { if (!(k in EARN)) { EARN[k] = ''; earnDate(k).then((d) => { EARN[k] = d ? d.replace('(미국 날짜)', '').trim() : ''; const el = $(`tr.jrow[data-k="${CSS.escape(k)}"] td[data-l="다음 확인"]`); if (el && el.textContent === '–' && EARN[k]) el.textContent = `실적 ${EARN[k]}`; }).catch(() => {}); } return EARN[k] ? `실적 ${EARN[k]}` : ''; }
/* 마지막 종목을 뺀 계좌에서도 되돌리기와 더하기를 쓸 수 있다. */
const frontAccs = () => D.accounts.filter((a) => a.server || hasAny(a) || !!BOOK.data?.screen?.accounts?.[a.id]?.plan || arr(BOOK.data?.perf?.acct?.accounts?.[a.id]?.rec?.rows).length > 0);
let editingBook = false;
async function editBook(body) {
  if (editingBook) throw new Error('저장 중입니다. 잠시만 기다려 주세요.');
  editingBook = true;
  try {
    const result = await postBook(body);
    if (!await syncBook()) {
      /* 저장은 끝났으므로 다시 보내지 않는다. 방금 받은 계좌만 갱신한다. */
      const b = BOOK.data;
      if (!b || !result.holdings || !result.change) throw new Error('저장했습니다. 장부를 다시 열어 확인해 주세요.');
      b.holdings.accounts[body.account] = result.holdings;
      b.changes = [result.change, ...(b.changes || []).filter(c => c.eid !== result.change.eid)];
      const a = accOf(body.account), saved = accountsFromBook(b).find(x => x.id === body.account);
      if (a && saved) { Object.assign(a, saved, { cur: a.cur }); saveD(); }
    }
    return result;
  } catch (e) {
    if (e.status) await syncBook().catch(() => {});
    throw e;
  } finally {
    editingBook = false;
    if (LOOK.includes(tab)) renderFour();
  }
}
/* 금액은 만 원까지. 만 원 아래는 원 단위로 */
const wonTxt = (v) => { const m = Math.round(Math.abs(v) / 1e4), s = v < 0 ? '−' : '', n = (x) => x.toLocaleString('ko-KR'); return Math.abs(v) < 1e4 ? `${s}${n(Math.round(Math.abs(v)))}원` : m >= 1e4 ? `${s}${n(Math.floor(m / 1e4))}억${m % 1e4 ? ` ${n(m % 1e4)}만` : ''} 원` : `${s}${n(m)}만 원`; };
const fourCtx = () => ({
  edit: editBook, search: q => searchAssets(q, 5),
  accounts: frontAccs(), rowsOf: (id) => view(id).rows, totals, won: wonTxt, nameK: duelName, stance: STANCE, toast, fp: fpOf,
  asset, divs: divFc, perfs: async (id) => ({ me: await periodPerf(view(id).rows, [1, 3, 5]), spy: await benchPerf('SPY', [1, 3, 5]) }),
  post: async (body) => { const r = await postBook(body), B = BOOK.data; if (B && r.answers) B.answers = r.answers; if (B && r.fills) B.fills = r.fills; if (body.kind) { await syncBook().catch(() => {}); D = loadD(); } },
  go, full: (id) => { setScope(id); go('judge'); },
  old: (t, id) => { if (id) pbState.acc = pbState.ra = id; pbState.part = 'do'; pbState.rs = null; go(t); },
  hidden: () => !!settings().hideAmounts, hide: (v) => { saveSettings({ hideAmounts: v }); applyMask(); },
});
/* 12/24 화면 안에서 누른 이동: 주문·이유 사이는 그 안에서, 나머지는 새 화면으로 */
const oldCtx = () => ({ ...fourCtx(), go: (t) => go({ acc: 'order', why: 'reason' }[t] || t) });
let fourTab = null;
let wantEdit = null; /* 계좌 고치기로 바로 들어갈 계좌(true면 보던 계좌) */
const editAcc = (id) => { wantEdit = id || true; go('acc'); };
function renderFour() {
  const f = $('#fresh'), P = BOOK.data?.perf?.acct, g = BOOK.data ? gateOf(P) : null, off = g?.k === 'stale' && Date.now() - Date.parse(P?.made || '') > 12 * 36e5, /* 추천 엔진이 쉬는 동안은 장부가 옮겨지는지를 본다 */ bad = off ? !(Date.now() - Date.parse(BOOK.data.synced_at || '') < 36e5) : g?.k === 'stale' || g?.k === 'broken';
  const d = Object.values(P?.accounts || {}).map((x) => String(x?.gap?.asof || '')).filter((x) => /^\d{4}-\d{2}-\d{2}$/.test(x)).sort().pop();
  if (f) { f.className = `fresh${bad ? ' bad' : ''}`; f.innerHTML = bad ? (off ? '장부 멈춤' : '확인 중') : off ? '' : d ? `${+d.slice(8)}일 종가<i>까지 반영</i>` : ''; }
  if (!BOOK.data) {
    fourTab = null;
    const shut = BOOK.err === '잠금';
    main.innerHTML = shut ? `<div>${pendingNote()}</div>` : BOOK.err ? `<div><div class="door">${DOOR_CSS}<p>${window.SeoksDoor.html('busy')}</p><button type="button" class="btn gold" id="doorGo">지금 다시 열기</button></div></div>` : '<p class="loading">장부를 여는 중입니다.</p>';
    bindPending(); if (BOOK.err === '잠금') unlockBox(); else if (BOOK.err) {
      const go1 = window.SeoksDoor.again((x) => { if (BOOK.data) return; if (x === 'busy' || x === 'net') { const t = $('.door p'); if (t && $('#doorGo')) t.innerHTML = window.SeoksDoor.html(x); return; } syncBook().catch(() => 0).then(() => { if (BOOK.data) show(tab); else if (PB.includes(tab)) renderFour(); }); });
      $('#doorGo').onclick = async (e) => { e.target.disabled = true; await go1(); e.target.disabled = false; };
    } return;
  }
  const fresh = fourTab !== tab; fourTab = tab;
  if (DEEP[tab]) {
    if (fresh) main.innerHTML = '<div class="pbk"><button type="button">‹ 추천으로</button></div><div id="pbHost"></div>';
    $('.pbk button', main).onclick = () => go('why'); renderPb($('#pbHost'), DEEP[tab], oldCtx(), fresh);
  } else { renderLook(main, tab, fourCtx(), fresh); if (wantEdit && tab === 'acc') { const id = wantEdit; wantEdit = null; openEdit(id === true ? null : id); } }
  drawnPx = pxSig();
}
/* 성적 › 모델 포트 넷 — 추천과 비교 · 차이 난 이유 · 바뀐 추천(12/23 석스님, 그리기는 duel.js) */
let portView = 'duel';
const duelName = (k) => { const s = BOOK.data?.screen?.names?.[k]; if (s) return s; const n = nameOfK(k); return n === k || /^\d/.test(k) ? n : `${n} (${k})`; };
function duelCtx() {
  const A = D.accounts.filter(hasAny).map((a) => ({ id: a.id, owner: a.owner || '나', name: BOOK.data?.screen?.accounts?.[a.id]?.name || a.name })), own = [...new Set(A.map((a) => a.owner))];
  const VW = Object.fromEntries(A.map((a) => [a.id, view(a.id)]));
  const weightOf = (t, ids) => { const L = ids.map((i) => VW[i]).filter(Boolean), all = L.reduce((s, x) => s + x.v.total, 0); return all > 0 ? (L.reduce((s, x) => s + x.rows.filter((r) => r.key === t).reduce((q, r) => q + r.value, 0), 0) / all) * 100 : 0; };
  return { accounts: A, weightOf, groups: [['전체', A.map((a) => a.id)], ...(own.length > 1 ? own.map((o) => [o, A.filter((a) => a.owner === o).map((a) => a.id)]) : [])], nameOf: (id) => A.find((a) => a.id === id)?.name || id, nameK: duelName };
}
function renderPort() {
  const nav = `<div class="du-nav du-seg" role="group" aria-label="모델 포트 넷 보기" data-textfit="off"><button type="button" data-back="1">‹ 성적</button>${VIEWS.map(([k, n]) => `<button type="button" data-mv="${k}" aria-pressed="${portView === k}">${n}</button>`).join('')}</div>`;
  main.innerHTML = BOOK.data ? `${nav}<div id="duelBox"></div>` : BOOK.err ? `${pendingNote()}${noBook()}` : '<p class="loading">장부를 여는 중…</p>';
  bindPending();
  if ($('[data-back]', main)) $('[data-back]', main).onclick = () => go('perf');
  $$('[data-mv]', main).forEach((b) => { b.onclick = () => { portView = b.dataset.mv; renderPort(); }; });
  if ($('#duelBox')) duelScreen($('#duelBox'), BOOK.data?.perf?.duel, { ...duelCtx(), judge: () => '', judges: () => [], go: (k) => { portView = k === 'judge' ? 'duel' : k; renderPort(); scrollTo(0, 0); } }, portView);
}
function renderJudge() {
  fixScope();
  const { rows } = view(scope);
  main.innerHTML = `${scopeBar()}${BOOK.data ? perfStrip(scope) + judgeTab(scope, { rows, nameOf: nameOfK, earnOf: earnOfSync }) : noBook()}`;
  bindScopeBar(); bindJudgeTab(main, scope); bindPerf(main, scope); bindCrisis(main, chkCtx()); bindCheck(main, chkCtx());
  const a = accOf(scope); if ($('#judge') && (a ? hasAny(a) : D.accounts.some(hasAny))) drawJudge(scope);
}
/* 사기 전 점검·위기 재현이 쓰는 이 범위 자료(화면 안에서만) */
function chkCtx() { const t = totals(scope); return { scope, rows: t.rows, fx: t.fx, total: t.total, nameOf: nameOfK, judgment: judgmentFor(scope).j }; }
const toBacktest = (weights, name) => { btAlt = { name, weights }; btFill = scope; go('backtest'); };
function renderPick() {
  fixScope();
  main.innerHTML = `${BOOK.data ? pickTab() : noBook()}`;   /* 범위 버튼 없음(12/12) */
  bindBt(main, toBacktest); bindCheck(main, chkCtx());
}
function renderAct() {
  fixScope();
  main.innerHTML = `${scopeBar()}${stanceBand(STANCE)}${BOOK.data ? calStrip(scope, { nameOf: nameOfK }) + actTab(scope, { nameOf: nameOfK }) : noBook()}`;
  bindScopeBar(); bindCal(main); bindCheck(main, chkCtx()); bindActTab(main);
}
function renderHistory() {
  main.innerHTML = `<h1>바뀐 기록</h1><p class="sub">언제·어느 계좌에서·무엇이 몇 주에서 몇 주로·어디서(캡처·거래 내역·메시지·채팅) 바뀌었는지 — 장부에 기록된 그대로예요.</p>${BOOK.data ? historyHtml(BOOK.data.changes, accName) : `<p class="note warn">장부에 연결하지 못했어요(${esc(BOOK.err || '')}) — 실적 레이더에서 비밀번호로 이 기기 잠금을 한 번 풀면 보여요.</p>`}`;
}
function applyMask() { const on = !!settings().hideAmounts; document.body.classList.toggle('mask', on); $('#hideBtn').setAttribute('aria-pressed', on); }
// --- 서버와 주고받기(12/9 — 석스님 12/8 20:06 "비중은 그냥 서버로 넘겨도 되"): 모아보기 한 묶음의 비중(종목→%)만. 금액·수량·계좌 이름은 보내지 않고 서버도 거절한다.
// 잠금은 실적 레이더와 같은 기기 기억 쿠키. 돌아오는 판단 재료(FEED)는 판단 요청에 덧붙임. 실패하면 조용히 지나감.
let FEED = null;
const CLS_EN = { 개별주: 'stock', ETF: 'etf', 현금: 'cash', '채권·현금성': 'bond', 혼합: 'mixed' };
function weightsOfAll() {
  const weights = {}, meta = {};
  for (const r of view('all').rows) { const p = +(r.weight * 100).toFixed(2); if (!(p > 0) || !/^[A-Za-z0-9가-힣][A-Za-z0-9가-힣._:-]{0,23}$/.test(r.key)) continue; /* 서버가 받는 키 모양만 */ weights[r.key] = p; meta[r.key] = { axis: r.axis, ...(CLS_EN[r.exp?.cls] ? { cls: CLS_EN[r.exp.cls] } : {}) }; }
  return Object.keys(weights).length ? { weights, meta, asof: today() } : null;
}
async function serverLink() {
  if (!currentUser()) return;
  try { if (!(await fetch('/api/radar/me', { cache: 'no-store' })).ok) return; } catch { return; }
  try {
    const fam = weightsOfAll();
    /* 주 1회(석스님 결정) — 같은 주에 종목이 바뀌거나 비중이 1%p 단위로 달라졌을 때만 다시 */
    const d = new Date(), y0 = new Date(d.getFullYear(), 0, 1), wk = `${d.getFullYear()}-${Math.ceil(((d - y0) / 864e5 + y0.getDay() + 1) / 7)}`;
    const sig = fam && hash(`${wk}|v2|${Object.entries(fam.weights).map(([k, v]) => `${k}=${Math.round(v)}`).sort().join(',')}`); /* 종목 이름이 금고 밖에 남지 않게 지문만 */
    let last = null; try { last = localStorage.getItem('wealth.sent'); } catch { /* 없음 */ }
    if (fam && last !== sig) {
      const r = await fetch('/api/wealth/weights', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ v: 1, scopes: { family: fam } }) });
      if (r.ok) { try { localStorage.setItem('wealth.sent', sig); } catch { /* 없음 */ } }
    }
  } catch { /* 서버가 없어도 화면은 그대로 */ }
  try { const r = await fetch('/api/wealth/feed', { cache: 'no-store' }); if (r.ok) FEED = (await r.json()).feed || null; } catch { /* 없음 */ }
}
/* 원칙 점검 줄(kind rule)은 옛 원칙·옛 묶음 기준이라 빼고, 종목 경고·축 흐름·일정만 */
const feedBrief = () => FEED && { asof: FEED.asof, lines: (FEED.lines || []).filter((x) => x.kind === 'alert' || x.kind === 'market' || x.kind === 'insider').map((x) => x.text), defense: FEED.defense, schedule: FEED.schedule, cards: FEED.cards };
async function boot() {
  D = loadD(); applyMask();
  const u = currentUser();
  $('#userBtn').textContent = u ? u.name : '로그인';
  $('#userBtn').onclick = () => { if (!u) { location.reload(); return; } if ($('#userBtn').dataset.sure) logout(true); else { $('#userBtn').dataset.sure = '1'; $('#userBtn').textContent = '한 번 더 누르면 로그아웃'; setTimeout(() => { delete $('#userBtn').dataset.sure; $('#userBtn').textContent = u.name; }, 3000); } };
  $('#editMenu').onclick = () => editAcc();
  $('#hideBtn').onclick = () => { saveSettings({ hideAmounts: !settings().hideAmounts }); applyMask(); if (LOOK.includes(tab)) renderFour(); };
  $$('.tabs button, .askb, #moreMenu [data-tab]').forEach((b) => b.onclick = () => go(b.dataset.tab));
  if ($('#upBtn')) $('#upBtn').onclick = () => { upTo = accOf(scope)?.id || null; go('upload'); };
  if ($('#repMenu')) $('#repMenu').onclick = () => { repScope = scope; go('report'); };
  document.addEventListener('click', (e) => { const m = $('#moreMenu'); if (m?.open && !m.contains(e.target)) m.open = false; });
  window.onhashchange = () => show(location.hash.slice(1));
  await show(location.hash.slice(1) || 'today');
  /* 2판: 장부 먼저(못 보낸 것 보내고 → 받아서 다시 그림), 그다음 시세 */
  (async () => { await flushOutbox(D, saveD).catch(() => 0); if (await syncBook().catch(() => false)) { applyLive(); await show(tab); tickPrices().catch(() => {}); } else if (!BOOK.data && PB.includes(tab)) renderFour(); /* 못 받은 까닭(잠금, 서버 바쁨)을 바로 */ })();   /* 12/15 장부가 오면 트리거·추천 종목 지금 값도 바로 */
  refreshPrices().catch(() => {}).then(() => serverLink()).catch(() => {});
  /* 시세: 장중이면 5초, 환율만 움직이면 1분, 모두 쉬는 주말이면 5분마다(total.js every). 화면 표시용이고 매수·매도 판단은 서버가 확정 종가로 한다 */
  let lastTick = Date.now();
  setInterval(() => { if (Date.now() - lastTick >= every(Date.now(), marketOpen()) - 50) { lastTick = Date.now(); tickPrices().catch(() => {}); } }, 5e3);
  setInterval(() => { if (!document.hidden && currentUser()) syncBook().then((ok) => { if (ok && (SCOPED.includes(tab) || PB.includes(tab) || tab === 'port') && !$('#renF') && !$('#addF') && !$('#accSheet:not([hidden])')) { const y = scrollY; show(tab); scrollTo(0, y); } }).catch(() => {}); }, 6e5);
  /* 추천이 바뀌면 열어 둔 화면에도 바로(12/23 석스님 "언제나 즉시성이 중요") — 추천·내 계좌를 보는 동안 1분마다, 돌아왔을 때 곧바로. 달라진 것이 있을 때만 다시 그림 */
  const recSig = () => { const d = BOOK.data?.perf?.duel; return JSON.stringify([d, BOOK.data?.perf?.acct?.made, BOOK.data?.screen?.at, BOOK.data?.synced_at, BOOK.data?.judgments?.all?.latest?.id, (d?.next || []).map((c) => Date.parse(c.close) <= Date.now())]); };
  let looking = false, drawn = null;
  const lookRec = async () => {
    if (looking || document.hidden || !currentUser() || !(PB.includes(tab) || tab === 'port')) return;
    looking = true;
    try {
      drawn ??= recSig(); if (!(await syncBook()) || drawn === recSig()) return;
      if (!(PB.includes(tab) || tab === 'port') || $('#renF') || $('#addF') || $('#accSheet:not([hidden])') || /INPUT|TEXTAREA|SELECT/.test(document.activeElement?.tagName)) return;
      const y = scrollY; await show(tab); scrollTo(0, y); drawn = recSig();   /* 글을 쓰는 중이라 못 그렸으면 다음 차례에 다시 봄 */
    } catch { /* 다음 차례에 */ } finally { looking = false; }
  };
  /* 켜 둔 앱은 새 판이 나와도 옛 화면으로 남는다(12/31 석스님이 새 단추를 못 보심). 돌아올 때 새 판이면 한 번 새로 연다. 쓰는 중이면 다음에 */
  const MINE = new URL(import.meta.url).searchParams.get('v'); let freshAt = 0, seen = ['', 0];
  const renew = async () => {
    if (!MINE || Date.now() - freshAt < 6e4) return; freshAt = Date.now();
    try {
      const v = (await (await fetch('/wealth/', { cache: 'no-store', signal: AbortSignal.timeout(8000) })).text()).match(/<script[^>]*src="app\.js\?v=([\w.-]+)"/)?.[1];
      if (!v || v === MINE) return;
      if (seen[0] !== v) seen = [v, Date.now()]; /* 배포가 번지는 동안에는 옛 파일이 섞인다. 새 판을 처음 본 지 3분이 지나야 연다 */
      if (Date.now() - seen[1] < 18e4 || sessionStorage.getItem('wealth.renew') === v || document.hidden) return;
      const at = document.activeElement?.shadowRoot?.activeElement || document.activeElement;
      if (editing() || draft || !PB.includes(tab) || document.querySelector('dialog[open]') || /INPUT|TEXTAREA|SELECT/.test(at?.tagName)) return;
      sessionStorage.setItem('wealth.renew', v); location.reload();
    } catch { /* 다음에 돌아올 때 */ }
  };
  setInterval(() => { if (!document.hidden && !seen[0]) renew(); lookRec(); }, 6e4);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) { renew(); lookRec(); tickPrices().catch(() => {}); flushOutbox(D, saveD).catch(() => {}); } });
}
// 시세 목록·축 파일은 첫 줄에서 바로 받기 시작(세션 복구·로그인과 나란히) — 12/8 16:31 석스님 "처음 로그인 화면 뜨기까지 왜 이리 시간이"
const PRE = {
  uni: loadUniverse(),
  axes: fetch('/core/thesis/axes.json', { cache: 'no-cache' }).then((r) => r.json()).catch(() => ({})),
  stance: fetch('/core/stance/current.json', { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null),   /* 12/18 대세 띠 */
};
let STANCE = null;
PRE.stance.then((c) => { STANCE = c; });
PRE.uni.catch(() => {});
/* 이 기기에 로그인이 남아 있으면 금고를 여는 동안 장부와 보유 종목의 지금 값, 환율을 미리 받아 둔다. 화면에는 로그인이 끝난 뒤에만 나온다 */
if ((() => { try { return !!(sessionStorage.getItem('ss.sess') || localStorage.getItem('ss.sess')); } catch { return false; } })()) Promise.all([warmBook(), PRE.uni]).then(([b]) => { const k = (accountsFromBook(b) || []).flatMap((a) => a.holdings.map((h) => h.key)); return k.length ? pullLive([...k, FXK], infoAny) : 0; }).catch(() => {});
async function start() {
  document.body.classList.remove('locked');
  main.innerHTML = '<p class="loading">시세와 금고를 여는 중…</p>';
  try { await PRE.uni; } catch (e) { try { await loadUniverse(); } catch (e2) { main.innerHTML = `<p class="note warn">시세 목록을 불러오지 못했어요. 새로 고침해 주세요. (${esc(e2.message)})</p>`; return; } }
  AXES = await PRE.axes;
  ensureKrAll().catch(() => {});
  await boot();
}
(async () => {
  const hasSess = (() => { try { return !!(sessionStorage.getItem('ss.sess') || localStorage.getItem('ss.sess')); } catch { return false; } })();
  if (!hasSess) { renderLogin(); return; } /* 저장된 로그인이 없으면 바로 로그인 칸 */
  main.innerHTML = '<p class="loading">금고를 여는 중… (계정 저장소와 동기화하는 데 몇 초 걸릴 수 있어요)</p>';
  const u = await restoreSession().catch(() => null);
  if (!u) { renderLogin(); return; }
  start();
})();
