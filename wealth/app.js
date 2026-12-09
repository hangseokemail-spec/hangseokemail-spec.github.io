// 석스 자산관리사 (seoks.app/wealth/) — 2026-12-10 03:33 석스님 "단순하게 … 캡처 올리면 거기에 대해서만 분석"
// 화면 셋: 계좌(모아보기 + 계좌마다 표·도넛·판단) · 올리기(캡처 → Claude가 읽음 → 그 계좌를 캡처대로) · 백테스트
// - 자료: Seok's Stock 계정 금고의 'ss.wealth' 안 v2 칸만 읽고 쓴다({accounts, judgments}). Stock '내 자산'(ss.holdings)과 옛 ss.wealth 칸(tx·family 등)은 건드리지 않고 그대로 둔다.
// - 가격·수익률·합계는 늘 코드(Stock 시세 DB + 장중 값). Claude는 캡처 읽기와 판단에만 — 판단은 보유(종목·수량)가 바뀔 때만, 금액·계좌 이름은 보내지 않고 비중만.
// - Claude 키: Stock 설정의 키(금고 안 ss.priv)로 브라우저에서 직접.
// Stock 모듈의 export 이름에 기대므로 stock/CLAUDE.md에 '자산관리사가 씀'을 적어 둠.
// ★ 고친 뒤 꼭: node --input-type=module --check < wealth/app.js (12/9 한 줄 주석이 코드를 삼켜 로그인이 안 되던 일 — 그냥 node --check는 못 잡음). 줄 중간 // 주석 금지, /* */ 쓰기.
import { restoreSession, login, logout, currentUser, PERSONAL } from '../stock/js/core/auth.js';
import { settings, saveSettings, store } from '../stock/js/ui/dom.js';
import { loadUniverse, assetInfo, loadPx, searchAssets } from '../stock/js/core/data.js';
import { valuate, mergeByKey, riskCheck, toBacktestAssets, ensureKrAll, matchName, infoOf, refreshFx, fxNow, uid, priceDates } from '../stock/js/core/holdings.js';
import { fmtMoney, fmtPrice, fmtPct, esc } from '../stock/js/ui/format.js';
import { roles, callClaude, escalate, tech, fundamentals, sentiment, twins } from './brain.js?v=20261210d';

const WKEY = 'ss.wealth';
PERSONAL.add(WKEY);
const AX_PROXY = { ai: 'QQQ', semi: 'SOXX', cyber: 'CIBR' };
const TABS = ['account', 'upload', 'backtest'];
const KEEP = 20; /* 계좌마다 남기는 판단 수 */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const main = $('#main');
/* 휴대폰에서 표를 카드처럼 쌓을 때 칸 이름 붙이기 */
new MutationObserver(() => { for (const c of document.querySelectorAll('.stack td:not([data-l])')) { let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan; c.dataset.l = c.closest('table').rows[0].cells[i]?.textContent || ''; } }).observe(main, { childList: true, subtree: true });

let D = { accounts: [], judgments: {} }, AXES = null, draft = null, tab = 'account', btFill = null, pricedAt = null;
const pct = (x, d = 1) => fmtPct(x, d);
const chg = (x, d = 1) => fmtPct(x, d, true); /* 오르내림은 부호까지(색만으로 구분하지 않게) */
const dcls = (x) => (x > 0 ? 'up' : x < 0 ? 'down' : '');
const fmtAt = (iso, from = 0) => { const d = new Date(iso); if (isNaN(d)) return String(iso || ''); const p = (x) => String(x).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`.slice(from); };
const today = () => fmtAt(new Date()).slice(0, 10);
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('on'), 3200); }

// ------------------------------------------------------------------ 저장(금고 ss.wealth.v2)
function loadD() { const v = (store(WKEY) || {}).v2 || {}; return { accounts: v.accounts || [], judgments: v.judgments || {} }; }
function saveD() { const w = store(WKEY) || {}; w.v2 = { ...D, at: new Date().toISOString() }; store(WKEY, w); }
let scope = (() => { try { return localStorage.getItem('wealth.scope2') || 'all'; } catch { return 'all'; } })();
const setScope = (id) => { scope = id; try { localStorage.setItem('wealth.scope2', id); } catch { /* 없음 */ } };
const accOf = (id) => D.accounts.find((a) => a.id === id) || null;
const fixScope = () => { if (scope !== 'all' && !accOf(scope)) setScope('all'); if (scope === 'all' && D.accounts.length === 1) scope = D.accounts[0].id; };
const hasAny = (a) => (a.holdings || []).length > 0 || !!(a.cash?.KRW || a.cash?.USD);
/** Stock 평가 함수가 받는 모양으로(읽기 전용 — 저장은 하지 않음) */
const asH = () => ({ accounts: D.accounts.map((a) => ({ id: a.id, name: a.name, type: 'other', owner: '나', cash: a.cash || {} })), holdings: D.accounts.flatMap((a) => (a.holdings || []).map((h, i) => ({ ...h, id: `${a.id}-${i}`, account: a.id }))) });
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
  if (!ed) throw new Error('브리프 호가 없음');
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
const QSRV = 'https://picker-api.3-34-169-45.sslip.io'; /* Stock data.js와 같은 우리 서버 시세(1분 묶음) */
const ymdIn = (ts, tz) => { const o = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(ts * 1000)).map((x) => [x.type, x.value])); return +`${o.year}${o.month}${o.day}`; };
let pricing = null, fxAt = 0;
function refreshPrices() {
  if (pricing) return pricing;
  pricing = (async () => {
    const keys = [...new Set(D.accounts.flatMap((a) => (a.holdings || []).map((h) => h.key)))];
    if (!keys.length) return;
    let fresh = false;
    if (Date.now() - fxAt > 18e5) { try { await refreshFx(); fxAt = Date.now(); } catch { /* 다음에 다시 */ } }
    /* 1) 시세 DB 새 판(바뀌지 않았으면 304) */
    try {
      const j = await (await fetch('/stock/data/universe.json', { cache: 'no-cache' })).json();
      const m = new Map(j.items.map((x) => [x.k, x]));
      for (const k of keys) { const it = assetInfo(k), n = m.get(k); if (it && n?.p && ((n.e || 0) > (it.e || 0) || !it.p)) Object.assign(it, { p: n.p, pp: n.pp, e: n.e }); }
      fresh = true;
    } catch { /* 지금 값 그대로 */ }
    /* 2) 국내 개별주는 시세 목록 값이 비어 있을 수 있어 전 종목 목록 값으로 채움 */
    try { const kr = await ensureKrAll(); for (const k of keys) { const it = assetInfo(k), v = kr.get(k); if (it && !it.p && v?.price) it.p = v.price; } } catch { /* 없음 */ }
    /* 3) 장중 값 */
    if (location.origin === 'https://seoks.app') {
      const items = keys.map((k) => assetInfo(k)).filter((x) => x?.y);
      for (let i = 0; i < items.length; i += 100) {
        try {
          const part = items.slice(i, i + 100);
          const q = (await (await fetch(`${QSRV}/quote?t=${encodeURIComponent(part.map((x) => x.y).join(','))}`, { cache: 'no-store' })).json()).q || {};
          for (const it of part) {
            const v = q[it.y.toUpperCase()]; if (!v || !(v[0] > 0)) continue;
            const d = ymdIn(v[2], it.m === 'KR' ? 'Asia/Seoul' : 'America/New_York');
            if (d >= (it.e || 0)) Object.assign(it, { p: v[0], pp: v[3] > 0 ? v[3] : it.pp, e: d });
          }
        } catch { /* 서버가 안 되면 저장된 시세 */ }
      }
    }
    if (fresh) pricedAt = new Date(); /* 시세를 실제로 받아 본 때만 */
  })().finally(() => { pricing = null; });
  return pricing;
}
async function tickPrices() {
  if (document.hidden || !currentUser()) return;
  await refreshPrices();
  if (tab === 'account' && $('#live') && !$('#renF')) drawLive(); /* 이름 고치는 중엔 다시 그리지 않음 */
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
function scopeBar() {
  const accs = D.accounts;
  return `<nav class="scopebar" id="scopebar" aria-label="계좌">${accs.length > 1 ? `<button type="button" class="chip" data-scope="all" aria-pressed="${scope === 'all'}">모아보기</button>` : ''}${accs.map((a) => `<button type="button" class="chip" data-scope="${esc(a.id)}" aria-pressed="${scope === a.id}">${esc(a.name)}</button>`).join('')}<button type="button" class="chip add" id="addAcc" aria-expanded="false">＋ 계좌 추가</button></nav><div id="addBox"></div>`;
}
const ADD_FORM = (id) => `<form class="card addform" id="${id}"><label class="f">계좌 이름<input name="n" maxlength="24" placeholder="예: 해외주식 1" autocomplete="off" required></label><fieldset class="f"><legend>통화</legend><label><input type="radio" name="c" value="KRW" checked> 원</label><label><input type="radio" name="c" value="USD"> 달러</label></fieldset><div class="row"><button class="btn gold" type="submit">만들기</button><button class="btn" type="button" data-x>그만두기</button></div></form>`;
function bindAdd(box, done) {
  box.innerHTML = ADD_FORM('addF'); const f = $('#addF', box); f.n.focus();
  $('[data-x]', f).onclick = () => { box.innerHTML = ''; $('#addAcc')?.setAttribute('aria-expanded', 'false'); };
  f.onsubmit = (e) => { e.preventDefault(); const n = f.n.value.trim(); if (!n) return; if (D.accounts.some((a) => a.name === n)) { toast('같은 이름 계좌가 있어요'); return; } done(newAccount(n, f.c.value)); };
}
function newAccount(name, cur) { const a = { id: uid(), name, cur: cur === 'USD' ? 'USD' : 'KRW', cash: {}, holdings: [], shotAt: null, at: new Date().toISOString() }; D.accounts.push(a); saveD(); return a; }
function bindScopeBar() {
  $$('[data-scope]').forEach((b) => b.onclick = () => { setScope(b.dataset.scope); renderAccount(); });
  $('#addAcc').onclick = (e) => { const b = e.currentTarget; if (b.getAttribute('aria-expanded') === 'true') { $('#addBox').innerHTML = ''; b.setAttribute('aria-expanded', 'false'); return; } b.setAttribute('aria-expanded', 'true'); bindAdd($('#addBox'), (a) => { setScope(a.id); renderAccount(); toast('계좌를 만들었어요 — 캡처를 올려 주세요'); }); };
}
function renderAccount() {
  fixScope();
  if (!D.accounts.length) {
    main.innerHTML = `<section class="hero one"><div><div class="sub">아직 계좌가 없어요</div><div class="big">계좌를 만들고 캡처 한 장이면 끝나요</div><p class="sub">증권사 앱의 잔고 화면을 캡처해 올리면 종목·수량·평균단가를 읽고, 그 계좌만 놓고 판단해 드려요. 가격과 수익률은 그 뒤로 저절로 최신이 돼요.</p></div></section>${scopeBar()}`;
    bindScopeBar(); $('#addAcc').click(); return;
  }
  const a = accOf(scope);
  main.innerHTML = `${scopeBar()}<div id="live"></div><div id="judge"></div>`;
  bindScopeBar();
  drawLive(); if (a ? hasAny(a) : D.accounts.some(hasAny)) drawJudge(scope);
}
function drawLive() {
  const box = $('#live'); if (!box) return;
  const a = accOf(scope), isAll = scope === 'all', T = totals(scope), { v, rows, cur, fx } = T;
  const opened = $('#accMenu')?.open;
  const menu = a ? `<details class="menu" id="accMenu" ${opened ? 'open' : ''}><summary aria-label="계좌 메뉴">⋯</summary><div><button type="button" class="btn small" id="renAcc">이름 바꾸기</button><button type="button" class="btn small" id="curAcc">${a.cur === 'USD' ? '원화로 보기' : '달러로 보기'}</button><button type="button" class="btn small" id="delAcc">계좌 지우기</button></div></details>` : '';
  if (a && !hasAny(a)) { box.innerHTML = `<section class="hero one"><div><div class="spread"><div class="sub">${esc(a.name)}</div>${menu}</div><div class="big">잔고 화면 캡처를 올려 주세요</div><p class="sub">여러 장이어도 괜찮아요. 올리면 이 계좌가 캡처대로 채워지고 판단이 바로 시작돼요.</p></div><div class="row"><button class="btn gold" type="button" id="toUp">이 계좌 캡처 올리기</button></div></section>`; bindAccTools(a); return; }
  const pd = priceDates(v.rows), md = (s) => (s ? s.slice(5).replace(/^0/, '').replace('.0', '.').replace('.', '/') : null);
  const asof = [pd.us && `미국 ${md(pd.us)}`, pd.kr && `국내 ${md(pd.kr)}`].filter(Boolean).join(' · ');
  const noPx = v.rows.filter((r) => !r.isCash && !r.price).length;
  box.innerHTML = `<section class="hero">
    <div><div class="spread"><div class="sub">${isAll ? `모든 계좌 합(${D.accounts.length}개)` : esc(a.name)}</div>${menu}</div>
      <div class="big">${money(T.total, cur, fx)}</div>
      <div class="sub">${cur === 'USD' ? `${money(T.total, 'KRW', fx)} · ` : ''}시세 ${asof || '–'} · 환율 ${fx.toFixed(1)}원${pricedAt ? ` · ${esc(fmtAt(pricedAt, 11))} 확인` : ''}</div></div>
    <div class="stats">
      <div><span class="sub">오늘</span><b class="num ${dcls(T.day)}">${T.dayPct == null ? '–' : chg(T.dayPct, 2)}</b><span class="sub">${money(T.day, cur, fx, true)}</span></div>
      <div><span class="sub">평가 손익</span><b class="num ${dcls(T.pl)}">${T.plPct == null ? '–' : chg(T.plPct)}</b><span class="sub">${T.plPct == null ? '평균단가 없음' : money(T.pl, cur, fx, true)}</span></div>
      <div><span class="sub">${isAll ? '종목' : '캡처'}</span><b class="num">${isAll ? `${rows.filter((r) => !r.isCash).length}개` : esc(a.shotAt ? fmtAt(a.shotAt, 5).slice(0, 5).replace('-', '/') : '–')}</b><span class="sub">${isAll ? '겹친 것 합침' : esc(a.shotAt ? fmtAt(a.shotAt, 11) : '')}</span></div>
    </div></section>
  ${noPx ? `<p class="note">시세를 못 찾은 종목 ${noPx}개는 캡처에 있던 평가액 그대로예요.</p>` : ''}
  <div class="grid two">
    <section class="card"><div class="spread"><h2>종목</h2>${a ? '<button class="btn small" type="button" id="toUp">이 계좌 새 캡처 올리기</button>' : ''}</div><div class="scroll"><table class="stack pos"><thead><tr><th>종목</th><th class="r">수량</th><th class="r">평균단가</th><th class="r">현재가</th><th class="r">오늘</th><th class="r">평가액</th><th class="r">손익</th><th class="r">비중</th></tr></thead><tbody>
      ${rows.map((r) => (r.isCash ? `<tr><td>${esc(r.name)}</td><td></td><td></td><td></td><td></td><td class="r">${money(r.value, cur, fx)}</td><td></td><td class="r num">${pct(r.weight)}</td></tr>`
    : `<tr><td>${esc(r.name)}${String(r.key).startsWith('X_') ? ' <span class="pill warn">시세 없음</span>' : ` <span class="cap">${esc(r.key)}</span>`}</td><td class="r num money">${r.qty ? esc(qtyTxt(r.qty)) : ''}</td><td class="r">${px(r.avg, r.cur)}</td><td class="r">${px(r.price, r.cur)}</td><td class="r num ${dcls(r.dayPct)}">${r.dayPct == null ? '' : chg(r.dayPct, 2)}</td><td class="r">${money(r.value, cur, fx)}</td><td class="r num ${dcls(r.plPct)}">${r.plPct == null ? '' : chg(r.plPct)}</td><td class="r num">${pct(r.weight)}</td></tr>`)).join('')}
    </tbody></table></div></section>
    <section class="card"><h2>비중</h2>${donut(rows)}<button class="btn small" type="button" id="toBt" style="margin-top:14px">이 비중으로 과거 MDD·수익 보기 ›</button></section>
  </div>
  ${isAll ? `<section class="card" style="margin-top:16px"><h2>계좌별</h2><div class="scroll"><table class="stack"><thead><tr><th>계좌</th><th class="r">평가액</th><th class="r">전체 중</th><th class="r">오늘</th><th class="r">손익</th><th class="r">캡처</th></tr></thead><tbody>${D.accounts.filter(hasAny).map((x) => { const t = totals(x.id); return `<tr class="go" data-acc="${esc(x.id)}"><td><button type="button" class="link">${esc(x.name)} ›</button></td><td class="r">${money(t.total, 'KRW', fx)}</td><td class="r num">${pct(t.total / (T.total || 1))}</td><td class="r num ${dcls(t.dayPct)}">${t.dayPct == null ? '–' : chg(t.dayPct, 2)}</td><td class="r num ${dcls(t.plPct)}">${t.plPct == null ? '–' : chg(t.plPct)}</td><td class="r num">${x.shotAt ? esc(fmtAt(x.shotAt, 5).slice(0, 5).replace('-', '/')) : '–'}</td></tr>`; }).join('')}</tbody></table></div></section>` : ''}`;
  $$('tr.go', box).forEach((tr) => tr.onclick = () => { setScope(tr.dataset.acc); renderAccount(); window.scrollTo({ top: 0 }); });
  $('#toBt').onclick = () => { btFill = scope; go('backtest'); };
  bindAccTools(a);
}
function bindAccTools(a) {
  if (!a) return;
  $$('#toUp').forEach((b) => b.onclick = () => { upTo = a.id; go('upload'); });
  if (!$('#renAcc')) return;
  $('#renAcc').onclick = () => { const d = $('#accMenu > div'); d.innerHTML = `<form id="renF" class="row"><input name="n" value="${esc(a.name)}" maxlength="24" aria-label="새 이름"><button class="btn small gold" type="submit">저장</button></form>`; const f = $('#renF'); f.n.focus(); f.onsubmit = (e) => { e.preventDefault(); const n = f.n.value.trim(); if (!n) return; D = loadD(); const x = accOf(a.id); if (!x) return; if (D.accounts.some((y) => y.id !== x.id && y.name === n)) { toast('같은 이름 계좌가 있어요'); return; } x.name = n; saveD(); renderAccount(); }; };
  $('#curAcc').onclick = () => { D = loadD(); const x = accOf(a.id); if (!x) return; x.cur = x.cur === 'USD' ? 'KRW' : 'USD'; saveD(); renderAccount(); };
  $('#delAcc').onclick = (e) => { const b = e.currentTarget; if (!b.dataset.sure) { b.dataset.sure = '1'; b.textContent = '한 번 더 누르면 지워요(판단 기록까지)'; return; } D = loadD(); D.accounts = D.accounts.filter((x) => x.id !== a.id); delete D.judgments[a.id]; saveD(); setScope('all'); renderAccount(); toast('계좌를 지웠어요'); };
}

// ------------------------------------------------------------------ 올리기
const READ_SYS = `너는 한국 증권사 앱의 잔고·보유 화면 캡처를 읽어 계좌 보유를 JSON으로 바꾼다.
스키마: {"kind":"holdings"|"none","currency":"KRW"|"USD"|null,"asof":"YYYY-MM-DD"|null,"total":총자산 숫자|null,
"holdings":[{"name":"종목명","ticker":"미국은 티커, 국내는 6자리 코드, 모르면 null","quantity":숫자|null,"avgPrice":숫자|null,"price":숫자|null,"value":평가금액|null,"weightPct":비중%|null,"currency":"KRW"|"USD"|null}],
"cash":[{"currency":"KRW"|"USD","amount":숫자|null,"weightPct":숫자|null}],
"notes":"확실하지 않았던 것 한 줄"|null,"confidence":0~1}
규칙: 숫자는 쉼표·통화 기호 없이. 지금 들고 있는 종목만 holdings에(주문·체결 내역, 관심 종목, 합계 줄은 뺀다). currency는 그 줄의 평균단가·현재가·평가금액이 화면에 적힌 통화다(미국 주식이라도 화면이 원화로 보여 주면 KRW). 비중만 보이면 weightPct만. 예수금·현금·KRW·USD 줄은 cash. 계좌번호·주민번호·이름 같은 개인정보는 절대 출력하지 않는다. 여러 장에 같은 종목이 겹치면 한 번만. 확실하지 않은 값은 null로 두고 confidence를 낮춘다.`;
const num = (s) => { if (s == null) return null; if (typeof s === 'number') return s; let t = String(s).trim(); const neg = /^\(.*\)$/.test(t) || /^[-−]/.test(t); t = t.replace(/[^\d.]/g, ''); if (!t) return null; const v = parseFloat(t); return isFinite(v) ? (neg ? -v : v) : null; };
function imgB64(f) {
  return new Promise((res, rej) => {
    const img = new Image();
    img.onload = () => { try { const k = Math.min(1, 1800 / Math.max(img.width, img.height)); const c = document.createElement('canvas'); c.width = img.width * k; c.height = img.height * k; c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); res({ type: 'image/jpeg', data: c.toDataURL('image/jpeg', 0.9).split(',')[1] }); } catch { rej(new Error(`${f.name}: 그림을 줄이지 못했어요`)); } finally { URL.revokeObjectURL(img.src); } };
    img.onerror = () => { URL.revokeObjectURL(img.src); rej(new Error(`${f.name}: 그림을 열지 못했어요`)); }; img.src = URL.createObjectURL(f);
  });
}
let upTo = null, files = [], readNo = 0;
async function readShots(fs, onStep) {
  if (!settings().apiKey) throw Object.assign(new Error('캡처는 Claude가 읽어요. API 키를 먼저 넣어 주세요(Seok\'s Stock 설정과 같은 키).'), { needKey: true });
  const R = await roles(), imgs = [];
  for (const f of fs) imgs.push(await imgB64(f)); /* 한 장씩 — 휴대폰 메모리 */
  onStep(`${R.judge}가 캡처 ${imgs.length}장을 읽는 중…`);
  const content = [...imgs.map((im) => ({ type: 'image', source: { type: 'base64', media_type: im.type, data: im.data } })), { type: 'text', text: `오늘은 ${today()}. 이 캡처 ${imgs.length}장은 한 계좌의 잔고다. 보유를 읽어 줘.` }];
  const { out, model } = await callClaude({ model: R.judge, system: READ_SYS, content, maxTokens: 8000 });
  return { ...out, model };
}
const resolveKey = (name, ticker) => { const m = matchName(name, ticker); return m && m.score >= 0.7 ? m.k : null; };
/** 화면에 적힌 통화의 숫자 → 그 종목 통화로(오늘 환율 어림) */
function inCur(raw, cur) { const fx = fxNow().now, f = (x) => (x == null ? null : raw.cur === cur ? x : +(cur === 'USD' ? x / fx : x * fx).toFixed(4)); return { avg: f(raw.avg), price: f(raw.price), value: f(raw.value) }; }
function buildDraft(p, a) {
  const fx = fxNow().now, d = { notes: p.notes || null, conf: p.confidence ?? 1, model: p.model, rows: [], cash: { KRW: null, USD: null } };
  const n = (x) => (typeof x === 'number' ? x : num(x));
  const total = n(p.total), totCur = p.currency || a?.cur || 'KRW';
  for (const h of p.holdings || []) {
    const key = resolveKey(h.name, h.ticker), it = key ? infoOf(key) : null, shown = h.currency || p.currency || it?.cur || a?.cur || 'KRW', cur = it?.cur || shown;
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
  main.innerHTML = `<h1>캡처 올리기</h1><p class="sub">잔고 화면을 올리면 그 계좌 보유를 캡처대로 통째로 바꿔요. 읽은 것을 먼저 보여 주니 고친 뒤 ‘반영’을 누르면 돼요.</p>
  <section class="card" style="margin-top:14px">
    <div class="row" id="accPick" role="group" aria-label="어느 계좌">${D.accounts.map((a) => `<button type="button" class="chip" data-up="${esc(a.id)}" aria-pressed="${upTo === a.id}">${esc(a.name)}</button>`).join('')}<button type="button" class="chip add" data-up="__new" aria-pressed="${upTo === '__new'}">＋ 새 계좌</button></div>
    <div id="newBox"></div>
    <label class="drop" id="drop" tabindex="0" style="margin-top:12px"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 15V4m0 0l-4 4m4-4l4 4"/><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3"/></svg><b>눌러서 고르기 · 끌어다 놓기 · 붙여 넣기</b><span class="sub">같은 계좌 화면이면 여러 장 한 번에</span><input type="file" id="file" multiple accept="image/*" hidden></label>
    <div id="picked" class="row" style="margin-top:10px"></div>
    <div class="row" style="margin-top:12px"><button class="btn gold" id="readBtn" type="button">읽기</button><span class="cap" id="step" role="status"></span></div>
    ${settings().apiKey ? '' : keyBox()}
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
  document.onpaste = (e) => { if (tab !== 'upload') return; const im = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith('image/')); if (im.length) { pick(im.map((f, i) => new File([f], `붙여 넣은 그림 ${files.length + i + 1}.png`, { type: f.type }))); toast('붙여 넣은 그림을 담았어요'); } };
  bindKeyBox();
  $('#readBtn').onclick = async () => {
    if (upTo === '__new') { toast('계좌를 먼저 만들어 주세요'); return; }
    if (!files.length) { toast('캡처를 먼저 골라 주세요'); return; }
    const btn = $('#readBtn'), step = $('#step'), t0 = Date.now(), target = upTo, shots = files.slice(); reset(); const no = readNo, live = () => no === readNo && step.isConnected; btn.disabled = true; let base = '그림을 준비하는 중…';
    const tick = setInterval(() => { step.textContent = `${base} ${Math.round((Date.now() - t0) / 1000)}초`; }, 500);
    try {
      await ensureKrAll();
      const p = await readShots(shots, (s) => { base = s; });
      if (!live()) { toast('읽는 사이 계좌나 그림이 바뀌어 읽은 것을 버렸어요 — 다시 읽기를 눌러 주세요'); return; }
      draft = { ...buildDraft(p, accOf(target)), acc: target };
      if (!draft.rows.length && draft.cash.KRW == null && draft.cash.USD == null) { draft = null; $('#preview').innerHTML = '<div class="note warn" style="margin-top:12px">보유 종목을 찾지 못했어요. 종목과 수량이 보이는 잔고 화면으로 다시 해 주세요.<br><button class="btn small" type="button" id="emptyBtn" style="margin-top:8px">다 팔아서 정말 빈 계좌예요 — 비우기</button></div>'; $('#emptyBtn').onclick = () => { D = loadD(); const a = accOf(target); if (!a) return; a.holdings = []; a.cash = {}; a.shotAt = new Date().toISOString(); saveD(); files = []; upTo = null; setScope(a.id); go('account'); toast('계좌를 비웠어요'); }; return; }
      renderPreview();
    } catch (e) { if (live() && $('#preview')) { $('#preview').innerHTML = `<p class="note warn" style="margin-top:12px">${esc(e.message)}</p>${e.needKey && !$('#keyBox') ? keyBox() : ''}`; bindKeyBox(); } }
    finally { clearInterval(tick); step.textContent = ''; btn.disabled = false; }
  };
}
function keyBox() { return `<div class="note" style="margin-top:12px" id="keyBox"><b>Claude API 키</b><p class="cap" style="margin:4px 0 8px">Seok's Stock 설정의 키와 같은 자리(계정 금고, 암호화)에 들어가요. 한 번만 넣으면 두 앱이 같이 써요.</p><div class="row"><input type="password" id="apiKey" autocomplete="off" aria-label="Claude API 키" placeholder="sk-ant-…" style="flex:1"><button class="btn primary" id="saveKey" type="button">넣기</button></div></div>`; }
function bindKeyBox() { const b = $('#saveKey'); if (!b) return; b.onclick = () => { const k = $('#apiKey').value.trim(); if (!/^sk-ant-/.test(k)) { toast('sk-ant- 로 시작하는 키를 넣어 주세요'); return; } if (!currentUser()) { toast('키는 로그인한 뒤에만 저장돼요'); return; } saveSettings({ apiKey: k }); $('#keyBox').remove(); toast('키를 금고에 넣었어요'); }; }
/** 저장할 수 없는 줄의 까닭(없으면 null) — 미리보기와 반영이 같은 잣대를 쓴다 */
const rowBad = (h) => (h.qty > 0 ? null : !h.key && h.value > 0 ? null : '수량을 넣거나 빼 주세요');
function renderPreview() {
  const d = draft, a = accOf(d.acc), bad = d.rows.filter((h) => !h.key).length;
  $('#preview').innerHTML = `<section class="card" style="margin-top:16px"><div class="spread"><h2>읽은 내용 — ${esc(a?.name || '')}</h2><span class="cap">${esc(d.model || '')}${d.conf < 0.8 ? ` · 확신 ${(d.conf * 100).toFixed(0)}%` : ''}</span></div>
    ${d.notes ? `<p class="note">${esc(d.notes)}</p>` : ''}
    <p class="note warn" id="badNote" ${bad ? '' : 'hidden'}></p>
    <div class="scroll"><table class="stack edit"><thead><tr><th>캡처에 적힌 이름</th><th>종목</th><th class="r">수량</th><th class="r">평균단가</th><th></th></tr></thead><tbody>
    ${d.rows.map((h, i) => `<tr data-row="${i}" class="${h.key ? '' : 'bad'}"><td>${esc(h.name)}${h.est ? ' <span class="pill">수량은 어림</span>' : ''}<span class="pill" data-hv="${i}" hidden>환율로 바꿔 적음</span></td><td><input data-hk="${i}" value="${esc(h.key || '')}" placeholder="이름·티커로 찾기" aria-label="${esc(h.name)} 종목 연결" size="12" list="keyList"><br><span class="cap" data-hn="${i}"></span></td><td class="r"><input data-hq="${i}" value="${h.qty || ''}" inputmode="decimal" size="8" aria-label="${esc(h.name)} 수량"></td><td class="r"><input data-ha="${i}" value="${h.avg ?? ''}" inputmode="decimal" size="9" aria-label="${esc(h.name)} 평균단가"> <span class="cap" data-hc="${i}">${h.cur === 'USD' ? '$' : '원'}</span></td><td class="r"><button class="btn small" type="button" data-hx="${i}">빼기</button></td></tr>`).join('')}
    </tbody></table></div><datalist id="keyList"></datalist>
    <div class="row" style="margin-top:12px"><button class="btn small" id="addRow" type="button">+ 종목 더하기</button><label class="cap row">원화 현금 <input id="cK" value="${d.cash.KRW ?? ''}" inputmode="decimal" size="10"></label><label class="cap row">달러 현금 <input id="cU" value="${d.cash.USD ?? ''}" inputmode="decimal" size="8"></label></div>
    <p class="cap">반영하면 이 계좌의 지금 보유를 이 표대로 통째로 바꿔요(표에 없는 종목은 지워져요).</p>
    <div class="row" style="margin-top:10px"><button class="btn gold" id="applyBtn" type="button">반영</button><button class="btn" id="cancelBtn" type="button">버리기</button></div></section>`;
  const mark = (i) => { const h = d.rows[i], why = rowBad(h), tr = $(`[data-row="${i}"]`), it = h.key && infoOf(h.key); tr.classList.toggle('bad', !h.key || !!why); $(`[data-hn="${i}"]`).textContent = why || (it ? it.n : '못 찾음 — 골라 주세요'); $(`[data-hv="${i}"]`).hidden = !(h.raw && h.raw.cur !== h.cur && h.avg != null); $(`[data-hc="${i}"]`).textContent = h.cur === 'USD' ? '$' : '원'; const n = d.rows.filter((x) => !x.key).length, b = $('#badNote'); b.hidden = !n; b.textContent = `종목 ${n}개를 못 찾았어요. 빨간 줄에서 골라 주세요 — 그대로 반영하면 캡처의 평가액으로만 들어가고 가격이 최신이 되지 않아요.`; };
  d.rows.forEach((_, i) => mark(i));
  $$('[data-hk]').forEach((inp) => {
    const find = (q) => { const u = q.toUpperCase(); return infoOf(u) ? u : infoOf(q) ? q : null; };
    const set = (k) => { const i = +inp.dataset.hk, h = d.rows[i]; h.key = k; const c = (k && infoOf(k)?.cur) || h.raw?.cur || h.cur; if (c !== h.cur) { h.cur = c; if (h.raw) { Object.assign(h, inCur(h.raw, c)); $(`[data-ha="${i}"]`).value = h.avg ?? ''; } } const now = h.price || (k && infoOf(k)?.p); if (k && !(h.qty > 0) && h.value > 0 && now) { h.qty = +(h.value / now).toFixed(4); $(`[data-hq="${i}"]`).value = h.qty; } mark(i); };
    inp.oninput = () => { const q = inp.value.trim(); $('#keyList').innerHTML = (q ? searchAssets(q, 8) : []).map((x) => `<option value="${esc(x.k)}">${esc(x.n)}</option>`).join(''); set(q ? find(q) : null); };
    inp.onchange = () => { const q = inp.value.trim(); if (!q) return; const k = find(q) || resolveKey(q, null); if (k) { inp.value = k; set(k); } };
  });
  $$('[data-hq]').forEach((x) => x.oninput = () => { const h = d.rows[+x.dataset.hq]; h.qty = num(x.value) || 0; h.est = false; mark(+x.dataset.hq); });
  $$('[data-ha]').forEach((x) => x.oninput = () => { d.rows[+x.dataset.ha].avg = num(x.value); });
  $('#cK').oninput = (e) => { d.cash.KRW = num(e.target.value); }; $('#cU').oninput = (e) => { d.cash.USD = num(e.target.value); };
  $$('[data-hx]').forEach((b) => b.onclick = () => { d.rows.splice(+b.dataset.hx, 1); renderPreview(); });
  $('#addRow').onclick = () => { d.rows.push({ name: '직접 넣음', key: null, qty: 0, avg: null, price: null, value: null, cur: a?.cur || 'KRW' }); renderPreview(); $$('[data-hk]').pop()?.focus(); };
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
    const key = h.key || `X_${h.name}`, row = { key, name: h.key ? infoOf(h.key)?.n || h.name : h.name, qty: h.qty || 0, avg: h.avg || null, cur: h.cur };
    if (!h.key) { const p = h.price || (h.qty && h.value ? h.value / h.qty : null); if (p && h.qty) row.manualPrice = p; else row.value = (h.value || 0) * (h.cur === 'USD' ? fx : 1); }
    const ex = m.get(key);
    if (ex) { const q = ex.qty + row.qty; ex.avg = ex.avg && row.avg && q ? (ex.avg * ex.qty + row.avg * row.qty) / q : null; ex.qty = q; if (ex.value != null || row.value != null) ex.value = (ex.value || 0) + (row.value || 0); } else m.set(key, row);
  }
  const cash = {}; if (d.cash.KRW) cash.KRW = Math.round(d.cash.KRW); if (d.cash.USD) cash.USD = +d.cash.USD.toFixed(2);
  if (!m.size && !cash.KRW && !cash.USD) { toast('수량이 들어간 종목이 없어요'); return; }
  a.holdings = [...m.values()]; a.cash = cash; a.shotAt = new Date().toISOString();
  saveD(); draft = null; files = []; upTo = null; setScope(a.id);
  const j = D.judgments[a.id]?.[0], same = j && j.fp === fpOf(a.id);
  go('account');
  (async () => { if (pricing) await pricing; await refreshPrices(); })().catch(() => {}).then(() => { if (tab === 'account' && scope === a.id) drawLive(); return Promise.race([serverLink().catch(() => {}), new Promise((ok) => setTimeout(ok, 4000))]); }).then(() => { if (!same && settings().apiKey && a.holdings.length) startJudge(a.id); });
  toast(!a.holdings.length || !settings().apiKey ? '반영했어요' : same ? '반영했어요 — 보유가 그대로라 지난 판단을 그대로 보여 드려요' : '반영했어요 — 판단을 시작해요');
}

// ------------------------------------------------------------------ 백테스트(Stock 전략 실험실 그대로)
function btState(sc) {
  const { v } = view(sc), cur = toBacktestAssets(mergeByKey(v.rows));
  if (!cur.assets.length) return { err: '시세가 있는 보유가 없어요' };
  return { skipped: cur.skipped, state: { period: { preset: 'max', start: null, end: null }, currency: 'KRW', initial: 10000000, flow: { type: 'none', amount: 0, freq: 'M', pct: 4, growth: 0 }, reinvest: true, feeBp: settings().feeBp ?? 10, benchmark: 'QQQ',
    portfolios: [{ name: '지금 포트', kind: 'static', assets: cur.assets.slice(0, 20), rank: null, rebalance: 'band', band: { abs: 3, rel: 0, cap: 0 } }] } };
}
function renderBacktest() {
  fixScope();
  if (scope !== 'all' && !hasAny(accOf(scope) || {})) scope = D.accounts.filter(hasAny).length === 1 ? D.accounts.find(hasAny).id : 'all';
  const some = D.accounts.some(hasAny), fill = btFill; btFill = null;
  const label = () => (scope === 'all' ? '모아보기' : accOf(scope)?.name || '');
  const put = (sc) => { const b = btState(sc); if (b.err) { toast(b.err); return false; } if (b.skipped.length) toast(`시세가 없어 뺀 종목 ${b.skipped.length}개`); sessionStorage.setItem('ss.pendingBt', JSON.stringify(b.state)); return true; };
  if (fill && some) put(fill);
  main.innerHTML = `<div class="spread"><div><h1>백테스트</h1><p class="sub">지금 비중을 과거 시세로 돌려 수익과 가장 깊은 낙폭(MDD)을 봐요.</p></div></div>
    ${some ? `<div class="row" style="margin:8px 0 12px">${D.accounts.length > 1 ? `<button type="button" class="chip" data-bs="all" aria-pressed="${scope === 'all'}">모아보기</button>` : ''}${D.accounts.filter(hasAny).map((a) => `<button type="button" class="chip" data-bs="${esc(a.id)}" aria-pressed="${scope === a.id}">${esc(a.name)}</button>`).join('')}<button class="btn gold" id="btMine" type="button">내 포트로 시험(${esc(label())})</button></div>` : ''}
    <iframe class="lab" id="lab" src="/stock/?only=bt#backtest" title="백테스트"></iframe>`;
  $$('[data-bs]').forEach((b) => b.onclick = () => { setScope(b.dataset.bs); $$('[data-bs]').forEach((x) => x.setAttribute('aria-pressed', x === b)); $('#btMine').textContent = `내 포트로 시험(${label()})`; });
  if ($('#btMine')) $('#btMine').onclick = () => { if (!put(scope)) return; const f = $('#lab'); try { f.contentWindow.location.hash = '#backtest'; f.contentWindow.dispatchEvent(new Event('bt:pending')); } catch { f.src = '/stock/?only=bt#backtest'; } toast('실험실에 넣었어요 — 결과가 아래에 나와요'); };
}

// ------------------------------------------------------------------ 판단(보유가 바뀔 때만 API)
const PRINCIPLES = `석스님의 투자 생각(이 틀 안에서 판단한다):
- 자산을 AI·빅테크 / 반도체 / 사이버보안 세 축에 집중한다. 병목 투자 — AI 인프라에서 AI 활용으로, 오래 일관되게.
- 기계적 손절보다 '처음 산 논리가 깨졌나'를 본다(가격은 깨짐 조건이 아니다). 실적 뒤 약세에 종목을 바꾸는 뇌동매매를 경계하고 비중 조정으로 대응한다.
- 넓은 분산이나 작은 비중 바벨은 권하지 않는다. 새 섹터는 세 축 중 하나를 물갈이할 확신이 설 때만 "무엇을 빼고 무엇을 넣자" + 그 안의 대장주로.
- 모두가 환희일 때는 비중을 조금 줄이고, 공포일 때 팔지 않는다.`;
const JUDGE_SYS = `너는 석스님 한 사람의 개인 자산 담당자다. 받은 계좌(비중·손익)만 놓고 지금 괜찮은지 솔직하게 말한다. 정해진 비율에 맞추는 점검이 아니라, 쏠림과 낙폭이 감당할 만한지, 지금 시기(오늘 석스 브리프 국면·심리·논리 카드)와 맞는지, 종목마다 처음 논리가 살아 있는지를 본다.
${PRINCIPLES}
자료 읽는 법: holdings는 비중 큰 차례다(group은 세 축 어디인지). risk.stress는 지금 비중을 과거 위기 구간에 넣은 원화 손익 %, risk.twins는 1년 동안 거의 같이 움직인 짝이다. stocks에는 종목별 차트 숫자·분기 실적·실적 레이더 카드(어닝콜 요지)·다음 실적일·공매도 비중·오늘 브리프에 나온 글이 있다. 어떤 종목에 자료가 없으면 없다고 하고 짐작하지 않는다.
규칙: 숫자는 받은 자료에 있는 것만 쓴다(새 숫자·목표가·미래 가격을 지어내지 않는다). 확신(confidence)은 근거들이 같은 쪽을 가리키고 자료가 충분할 때만 높인다. 정말 모르겠으면 verdict를 '보류'로 둔다. 종목 줄은 비중 1% 넘는 것은 빠짐없이, 한 줄씩. 일정 날짜는 자료에 있는 것만. 한국어 한다체, 짧고 구체적으로. 현금과 원화·달러 구성도 본다.
스키마: {"verdict":"괜찮음|조심|손볼 것|보류","confidence":0~100,"headline":"이 계좌에 대한 지금 판단 한 문장","risk":{"level":"낮음|보통|높음|매우 높음","why":"쏠림과 과거 위기 낙폭 근거 1~2문장"},"timing":{"fit":"맞음|일부 안 맞음|안 맞음","why":"지금 국면과 이 비중 1~2문장"},"stocks":[{"key":"받은 key 그대로","call":"유지|지켜볼 것|줄일 후보","why":"까닭 한 줄"}],"next":[{"date":"MM/DD","what":"볼 일정(실적·지표)"}],"dont":["지금 하지 말 것"],"split":null}`;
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
async function radarOf(k) { const all = (await getJson('/radar/briefs.json')).items || []; const x = all.filter((i) => i.ticker === k).sort((a, b) => String(b.call_date).localeCompare(String(a.call_date)))[0]; return x ? { period: x.period, call_date: x.call_date, tag: x.tag, lines: (x.lines || []).slice(0, 3) } : null; }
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
  if (!settings().apiKey) { toast('API 키를 먼저 넣어 주세요'); return; }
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
  if (err) toast(`판단을 못 받았어요 — ${err}`); else if (!(tab === 'account' && scope === sc)) toast('판단이 나왔어요 — 계좌 탭에서 보세요');
}
function redrawJudge(sc, err = null) { if (tab === 'account' && scope === sc && $('#judge')) drawJudge(sc, err); }
function drawJudge(sc, err = null) {
  const box = $('#judge'); if (!box) return;
  const list = D.judgments[sc] || [], j = list[0], fp = fpOf(sc), changed = j && j.fp !== fp, J = JOBS[sc];
  box.innerHTML = `<section class="card judge" style="margin-top:16px"><div class="spread"><h2>${sc === 'all' ? '모든 계좌를 합친 판단' : '이 계좌 판단'}</h2><div class="row">${J ? '' : `<button class="btn ${!j || changed ? 'gold' : 'small'}" type="button" id="jBtn">${j ? '다시 판단 받기' : '판단 받기'}</button>`}</div></div>
    ${J ? `<p class="note" role="status"><span id="jStep" data-sc="${esc(sc)}">${esc(J.base)}</span><br><span class="cap">보통 1~4분 걸려요. 이 화면을 켜 둔 채로 기다려 주세요(다른 탭은 봐도 돼요).</span></p>` : ''}
    ${err ? `<p class="note warn">${esc(err)}</p>` : ''}
    ${changed && !J ? '<p class="note warn">보유가 바뀌었어요 — 아래는 바뀌기 전 판단이에요. 다시 판단 받기를 눌러 주세요.</p>' : ''}
    ${settings().apiKey ? '' : keyBox()}
    ${j ? judgeHtml(j) : J ? '' : `<p class="sub">아직 판단이 없어요. 비중만 보내고 금액은 보내지 않아요.</p>`}
    ${list.length > 1 ? `<details style="margin-top:12px"><summary>지난 판단 ${list.length - 1}개</summary>${list.slice(1).map((x) => `<details class="old"><summary><b class="num">${esc(fmtAt(x.at, 2).slice(0, 14))}</b> <span class="pill ${vCls(x.out?.verdict)}">${esc(x.out?.verdict || '')}</span> ${esc(x.out?.headline || '')}</summary>${judgeHtml(x)}</details>`).join('')}</details>` : ''}</section>`;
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
    ${pathHtml(j.path)}<p class="cap">투자 권유가 아니라 받은 자료로 낸 점검이에요. 결정은 석스님 몫.</p>`;
}

// ------------------------------------------------------------------ 로그인·탭
const LOGIN_HTML = `<section class="card login"><h1>석스 자산관리사</h1><p class="sub">Seok's Stock과 같은 계정으로 들어가요. 개인 자료는 이 계정 비밀번호로 암호화돼 있어요.</p>
    <form id="lf"><label class="f">아이디<input id="lid" autocomplete="username"></label><label class="f" style="margin-top:8px">비밀번호<input id="lpw" type="password" autocomplete="current-password"></label>
    <p class="note warn" id="lerr" hidden></p><div class="row" style="margin-top:12px"><button class="btn gold" type="submit">들어가기</button></div><p class="cap">이 기기에서 한 번 들어가면 로그아웃하기 전까지 기억해요.</p></form></section>`;
function renderLogin() {
  document.body.classList.add('locked');
  if (!$('#lf')) main.innerHTML = LOGIN_HTML; // index.html이 먼저 그려 둔 칸이면 친 글자를 지우지 않는다
  const f = $('#lf');
  const submit = async () => {
    const b = f.querySelector('button'); b.disabled = true; b.textContent = '여는 중…';
    const r = await login($('#lid').value, $('#lpw').value, true).catch((e) => ({ ok: false, error: `들어가지 못했어요 — 다시 눌러 주세요(${e.message})` }));
    if (!r.ok) { b.disabled = false; b.textContent = '들어가기'; $('#lerr').hidden = false; $('#lerr').textContent = r.error; return; }
    start();
  };
  f.onsubmit = (e) => { e.preventDefault(); submit(); };
  if (window.__wealthPending) { window.__wealthPending = false; submit(); } // 모듈이 오기 전에 누른 '들어가기'
}
function go(t) { if (location.hash === `#${t}`) show(t); else location.hash = `#${t}`; }
async function show(t) {
  if (String(t).startsWith('imp=')) history.replaceState(null, '', `${location.pathname}#account`); /* 없앤 옛 '바로 반영' 링크 — 주소에 남지 않게 지움 */
  tab = TABS.includes(t) ? t : 'account';
  $$('.tabs button').forEach((b) => b.setAttribute('aria-selected', b.dataset.tab === tab));
  D = loadD();
  try { ({ account: renderAccount, upload: renderUpload, backtest: renderBacktest })[tab](); }
  catch (e) { console.error(e); main.innerHTML = `<p class="note warn">화면을 그리다 멈췄어요: ${esc(e.message)}</p>`; }
  if (tab === 'account') tickPrices().catch(() => {});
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
const feedBrief = () => FEED && { asof: FEED.asof, lines: (FEED.lines || []).filter((x) => x.kind === 'alert' || x.kind === 'market').map((x) => x.text), defense: FEED.defense, schedule: FEED.schedule, cards: FEED.cards };
async function boot() {
  D = loadD(); applyMask();
  const u = currentUser();
  $('#userBtn').textContent = u ? u.name : '로그인';
  $('#userBtn').onclick = () => { if (!u) { location.reload(); return; } if ($('#userBtn').dataset.sure) logout(true); else { $('#userBtn').dataset.sure = '1'; $('#userBtn').textContent = '한 번 더 누르면 로그아웃'; setTimeout(() => { delete $('#userBtn').dataset.sure; $('#userBtn').textContent = u.name; }, 3000); } };
  $('#hideBtn').onclick = () => { saveSettings({ hideAmounts: !settings().hideAmounts }); applyMask(); };
  $$('.tabs button').forEach((b) => b.onclick = () => go(b.dataset.tab));
  window.onhashchange = () => show(location.hash.slice(1));
  await show(location.hash.slice(1) || 'account');
  refreshPrices().catch(() => {}).then(() => serverLink()).catch(() => {});
  setInterval(() => tickPrices().catch(() => {}), 3e5);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) tickPrices().catch(() => {}); });
}
// 시세 목록·축 파일은 첫 줄에서 바로 받기 시작(세션 복구·로그인과 나란히) — 12/8 16:31 석스님 "처음 로그인 화면 뜨기까지 왜 이리 시간이"
const PRE = {
  uni: loadUniverse(),
  axes: fetch('/core/thesis/axes.json', { cache: 'no-cache' }).then((r) => r.json()).catch(() => ({})),
};
PRE.uni.catch(() => {});
async function start() {
  document.body.classList.remove('locked');
  main.innerHTML = '<p class="loading">시세와 금고를 여는 중…</p>';
  try { await PRE.uni; } catch (e) { try { await loadUniverse(); } catch (e2) { main.innerHTML = `<p class="note warn">시세 목록을 못 불러왔어요. 새로 고침해 주세요. (${esc(e2.message)})</p>`; return; } }
  AXES = await PRE.axes;
  ensureKrAll().catch(() => {});
  refreshFx().catch(() => {});
  await boot();
}
(async () => {
  const hasSess = (() => { try { return !!(sessionStorage.getItem('ss.sess') || localStorage.getItem('ss.sess')); } catch { return false; } })();
  if (!hasSess) { renderLogin(); return; } // 저장된 로그인이 없으면 바로 로그인 칸
  main.innerHTML = '<p class="loading">금고를 여는 중… (계정 저장소와 맞추는 데 몇 초 걸릴 수 있어요)</p>';
  const u = await restoreSession().catch(() => null);
  if (!u) { renderLogin(); return; }
  start();
})();
