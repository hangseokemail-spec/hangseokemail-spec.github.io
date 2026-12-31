/* 석스 자산관리사 — 화면 개편(2026-12-11 석스님 10:40 "보기 편해야 하고 … 나를 움직일 수 있어야 함")
   탭 다섯: 계좌(구성) · 판단 · 추천 · 행동 요령 · 물어보기. 이 파일은 판단·추천·행동 요령·물어보기와 계좌 탭의 구성 막대·배당 막대.
   보유·비중·금액은 장부 API(/api/wealth/book)와 이 기기 금고에서만 읽는다 — 이 파일에 종목·숫자를 적지 않는다.
   줄 중간 주석은 쓰지 않는다(블록 주석만). */
import { fmtMoney, fmtPrice, fmtPct, esc } from '../stock/js/ui/format.js';
import { loadPx, assetInfo } from '../stock/js/core/data.js';
import { infoOf } from '../stock/js/core/holdings.js';
import { BOOK, postBook, fmtFull, isNewJ, markSeenJ, maNote, splitHtml } from './book.js?v=20261231f';
import { pickPerf, portPerf, chkBtn, lookThrough, tickOf as tickK } from './extra.js?v=20261231f';
import { compareHtml, compareState, bindCompare, itemRet, table as cmpTable } from './compare.js?v=20261223q';
import { live, liveMeasure, stageOf, sayOf, STAGE_KO, liveDoc, hm } from './live.js?v=20261225b';

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const arr = (x) => (Array.isArray(x) ? x : x ? [x] : []);
const txt = (x) => (x == null ? '' : typeof x === 'string' || typeof x === 'number' ? String(x) : x.text || x.what || x.why || x.line || '');
const pct = (x, d = 1) => fmtPct(x, d);
const chg = (x, d = 1) => fmtPct(x, d, true);
const dcls = (x) => (x > 0 ? 'up' : x < 0 ? 'down' : '');
const sgn = (x, d = 1) => (x == null || !isFinite(x) ? '–' : `${x > 0 ? '+' : x < 0 ? '−' : ''}${Math.abs(x).toFixed(d)}%`);
const PAL = ['var(--c1)', 'var(--c2)', 'var(--c3)', 'var(--c4)', 'var(--c5)', 'var(--c6)', 'var(--c7)'];
const hasT = (k) => !!(assetInfo(k) || infoOf(k));
const curK = (k) => (/^\d{6}$/.test(String(k)) || (infoOf(k) || {}).m === 'KR' ? 'KRW' : 'USD');

/* ------------------------------------------------------------------ 판단 고르기 — 계좌 판단이 없으면 모아보기 판단의 그 계좌 줄 */
export function judgmentFor(sc) {
  const J = BOOK.data?.judgments || {};
  const own = J[sc === 'all' ? 'all' : sc];
  if (own?.latest) return { entry: own, j: own.latest, own: true };
  const all = J.all?.latest;
  if (!all) return { entry: null, j: null, own: false };
  return { entry: J.all, j: all, own: false, line: all.accounts_line?.[sc] || '' };
}
const VERD = (v) => (/손볼|뺀다|줄|수비|조심|위험/.test(v || '') ? 'warn' : /괜찮|유지|공격|늘/.test(v || '') ? 'ok' : '');
function callOf(s) {
  if (s.call) return s.call;
  const me = txt(s.me || s.mine), head = me.split(/[—:]/)[0];
  for (const t of [head, me]) {
    if (/^\s*유지/.test(t)) return '유지';
    if (/뺀|전부|정리|팔/.test(t)) return '뺌';
    if (/줄|절반|덜/.test(t)) return '줄임';
    if (/더 산|늘|담/.test(t)) return '늘림';
    if (/유지/.test(t)) return '유지';
  }
  return '';
}
const CALLC = { 늘림: 'ok', 유지: '', 줄임: 'warn', 뺌: 'warn' };
const firstLine = (s) => { const t = txt(s).split(/[—]/).slice(1).join('—').trim() || txt(s); const m = t.match(/^(.+?[.다요])(\s|$)/); return (m ? m[1] : t).trim(); };

/* ------------------------------------------------------------------ 트리거 공통 */
export const trigAcc = (t) => t.account || (String(t.action || '').match(/\ba(\d{1,2})\b/) || [])[0] || null;
/* 12/18 묶음 트리거(accounts·children)는 그 계좌들 모두에서 보임 */
const accsOf = (t) => (Array.isArray(t.accounts) && t.accounts.length ? t.accounts.map(String) : trigAcc(t) ? [trigAcc(t)] : []);
export const trigsFor = (sc) => arr(BOOK.data?.triggers).filter((t) => sc === 'all' || !accsOf(t).length || accsOf(t).includes(sc));
function sideOf(t) {
  if (t.side === 'buy' || t.side === 'sell' || t.side === 'switch') return t.side;
  const a = String(t.action || '');
  if (/→|줄|팔|뺀|정리|절반/.test(a) && !/담|산다|사기|더 사/.test(a)) return 'sell';
  return a ? 'buy' : null;
}
/* 12/15 석스님 "시세 빠르게" — 서버가 잰 문턱(measure.level·lo·hi)에 지금 값(live.js, 1분마다)을 얹어 거리·단계·말을 다시 잼 */
export const mOf = (t) => liveMeasure(t, live(t.target));
const distOf = (t) => (mOf(t).dist_pct ?? t.distance ?? null);
const stg = (t) => { const m = mOf(t); const [st, d] = /발동/.test(t.state || '') && stageOf(t, m)[0] === 'watch' ? ['hit', 0] : stageOf(t, m); return { st, d, m }; };
const stagePill = (t) => { const { st } = stg(t); return `<span class="pill stg ${st}" data-lp="${esc(t.id)}">${STAGE_KO[st] || ''}</span>`; };
const sayLine = (t) => { const { st, d, m } = stg(t); return `<span class="sayline ${st}" data-ls="${esc(t.id)}">${esc(sayOf(t, m, st, d))}</span>`; };
const isFired = (t) => /발동/.test(t.state || '');
const isOpen = (t) => !t.state || t.state === '대기';
function condTxt(c) {
  if (!c || typeof c !== 'object') return txt(c);
  const v = c.value;
  return ({ price_above: `${v} 위`, price_below: `${v} 아래`, price_range: `${c.lo}~${c.hi}`, ma_gap: `${+v === 0 ? `${c.ma}일선` : `${c.ma}일선보다 ${Math.abs(v)}% ${+v < 0 ? '낮은' : '높은'} 선`} ${/^(<=|<|le|이하)$/.test(c.op || '') ? '아래로 내려오면' : '위로 올라오면'}`,   /* 12/18 쉬운 말 — '아래 15% 위로' 대신 */ from_high: `52주 고점 −${v}% 이상`, indicator: c.what || `${c.op || ''} ${v}`, eps_cut: `EPS 추정 30일 −${v}% 이상`, manual: c.text })[c.type] || txt(c);
}
/* 트리거 글 한 줄 — 이름표(없으면 조건)에 'N일선'이 있으면 선 가격·현재가와의 차이를 끼움(12/14) */
const labOf = (t) => maNote(t.label || condTxt(t.cond), t.target);
const lastAction = (tid) => arr(BOOK.data?.actions).find((a) => a.trigger === tid) || null;

/* ------------------------------------------------------------------ 계좌 탭: 구성 막대(영역·업종·나라) + 겹침 경고 */
/* 12/11 21:49 석스님 "영역, 업종은 좀 더 세부적으로" — 업종은 종목·ETF 이름으로 잘게, 영역은 그 업종을 투자 논리로 묶음 */
const SEC_T = {
  NVDA: 'GPU·AI 가속기', AMD: 'GPU·AI 가속기', AVGO: '맞춤칩(ASIC)·통신칩', MRVL: '맞춤칩(ASIC)·통신칩', MU: '메모리', SNDK: '메모리', WDC: '메모리', STX: '메모리',
  TSM: '파운드리', INTC: '파운드리', GFS: '파운드리', ASML: '반도체 장비', AMAT: '반도체 장비', LRCX: '반도체 장비', KLAC: '반도체 장비', ARM: '반도체 설계', QCOM: '반도체 설계', CDNS: '반도체 설계', SNPS: '반도체 설계',
  ANET: '네트워크 장비', CSCO: '네트워크 장비', CIEN: '광통신', LITE: '광통신', COHR: '광통신', CRDO: '광통신', ALAB: '광통신',
  VRT: '전력 장비', ETN: '전력 장비', GEV: '전력 장비', PWR: '전력 장비', HUBB: '전력 장비', CEG: '전력·원전', VST: '전력·원전', NEE: '전력·원전', OKLO: '전력·원전', SMR: '전력·원전',
  MSFT: '소프트웨어·클라우드', ORCL: '소프트웨어·클라우드', NOW: '소프트웨어·클라우드', CRM: '소프트웨어·클라우드', PLTR: '소프트웨어·클라우드', SNOW: '소프트웨어·클라우드', ADBE: '소프트웨어·클라우드', APP: '소프트웨어·클라우드', DDOG: '소프트웨어·클라우드', MDB: '소프트웨어·클라우드', CRWV: 'AI 클라우드', NBIS: 'AI 클라우드',
  CRWD: '사이버보안', PANW: '사이버보안', ZS: '사이버보안', FTNT: '사이버보안', NET: '사이버보안', OKTA: '사이버보안', S: '사이버보안',
  GOOGL: '인터넷 플랫폼', GOOG: '인터넷 플랫폼', META: '인터넷 플랫폼', NFLX: '인터넷 플랫폼', AMZN: '클라우드·커머스', SHOP: '클라우드·커머스', AAPL: '하드웨어', DELL: '하드웨어', SMCI: '하드웨어', TSLA: '전기차·로봇',
  ANT: 'AI 모델(비상장)', SPCX: '우주(비상장)', RKLB: '우주', ASTS: '우주',
  LLY: '제약', NVO: '제약', JNJ: '제약', ABBV: '제약', MRK: '제약', PFE: '제약', UNH: '헬스케어 서비스', ISRG: '의료기기', BSX: '의료기기', ABT: '의료기기',
  V: '결제', MA: '결제', AXP: '결제', PYPL: '결제', JPM: '은행·증권', BAC: '은행·증권', GS: '은행·증권', MS: '은행·증권', 'BRK-B': '보험·지주', 'BRK.B': '보험·지주', CME: '거래소', ICE: '거래소',
  WMT: '유통', COST: '유통', TJX: '유통', KO: '필수소비', PEP: '필수소비', PG: '필수소비', XOM: '에너지', CVX: '에너지',
  QQQ: '나스닥100 지수', QQQM: '나스닥100 지수', SPY: 'S&P500 지수', VOO: 'S&P500 지수', IVV: 'S&P500 지수', SPLG: 'S&P500 지수', RSP: 'S&P500 동일가중', VTI: '미국 전체 지수',
  SMH: '반도체 종합 ETF', SOXX: '반도체 종합 ETF', SOXQ: '반도체 종합 ETF', IGV: '소프트웨어 ETF', CIBR: '사이버보안 ETF', BUG: '사이버보안 ETF', HACK: '사이버보안 ETF', XLV: '헬스케어 ETF',
  GLD: '금', IAU: '금', DBMF: '추세 추종(헤지)', KMLM: '추세 추종(헤지)', BTAL: '안티베타(헤지)', USMV: '저변동 ETF', SCHD: '배당 ETF', TLT: '미국 장기채', IEF: '미국 중기채', BIL: '단기채·현금성', SGOV: '단기채·현금성',
};
const SEC_NAME = [
  [/채권혼합|혼합/, '채권혼합(주식+채권)'], [/채권|국채|회사채|단기채|머니마켓|MMF|CD금리|KOFR/, '채권·현금성'], [/사이버보안/, '사이버보안 ETF'], [/반도체/, '반도체 종합 ETF'],
  [/LLM|인공지능|AI|생성형/, 'AI 테마 ETF'], [/소프트웨어|클라우드/, '소프트웨어 ETF'], [/나스닥100|나스닥 ?100/, '나스닥100 지수'], [/S&P ?500/, 'S&P500 지수'], [/커버드콜|배당|고배당/, '배당·커버드콜'],
  [/2차전지|배터리/, '2차전지'], [/골드|금현물|금선물|\b금\b/, '금'], [/헬스|바이오|제약/, '헬스케어 ETF'], [/조선|방산|우주|항공/, '방산·조선·우주'], [/원전|전력|에너지/, '전력·에너지'], [/코스피|코스닥|KRX|200/, '한국 지수'], [/로봇/, '로봇'],
];
const SECTOR = (r) => {
  if (r.isCash) return '현금';
  if (SEC_T[r.key]) return SEC_T[r.key];
  const it = infoOf(r.key) || {}, n = `${it.n || ''} ${r.name || ''}`;
  for (const [re, nm] of SEC_NAME) if (re.test(n)) return nm;
  if (it.g === '코스피' || it.g === '코스닥') return '한국 개별 기업';
  return it.g && it.g !== '국내 ETF' ? it.g : (r.axis === 'semi' ? '반도체 종합 ETF' : r.axis === 'cyber' ? '사이버보안 ETF' : '그 밖');
};
const AREA_OF = {
  'AI 반도체': ['GPU·AI 가속기', '맞춤칩(ASIC)·통신칩', '메모리', '파운드리', '반도체 장비', '반도체 설계', '반도체 종합 ETF', '반도체', '반도체장비', '반도체설계'],
  'AI 네트워킹·광': ['네트워크 장비', '광통신', '네트워킹'],
  'AI 전력·인프라': ['전력 장비', '전력·원전', '전력·에너지', '전력', 'AI 인프라', 'AI 클라우드'],
  'AI 소프트웨어·모델': ['소프트웨어·클라우드', '소프트웨어 ETF', 'AI 모델(비상장)', 'AI 테마 ETF', '소프트웨어'],
  '사이버보안': ['사이버보안', '사이버보안 ETF'],
  '빅테크 플랫폼': ['인터넷 플랫폼', '클라우드·커머스', '하드웨어', '빅테크', '플랫폼'],
  '미국 지수': ['나스닥100 지수', 'S&P500 지수', 'S&P500 동일가중', '미국 전체 지수', '미국 기술', '미국 대형주', '지수'],
  '우주·신산업': ['우주(비상장)', '우주', '전기차·로봇', '로봇', '2차전지', '방산·조선·우주', '방산·항공'],
  '헬스케어': ['제약', '헬스케어 서비스', '의료기기', '헬스케어 ETF', '헬스케어'],
  '금융': ['결제', '은행·증권', '보험·지주', '거래소', '금융'],
  '소비': ['유통', '필수소비', '소비재'],
  '배당': ['배당·커버드콜', '배당 ETF', '배당', '커버드콜'],
  '방패(채권·금·헤지)': ['채권혼합(주식+채권)', '채권·현금성', '미국 장기채', '미국 중기채', '단기채·현금성', '채권', '금', '추세 추종(헤지)', '안티베타(헤지)', '저변동 ETF', '현금성'],
  '한국 주식': ['한국 지수', '한국 개별 기업'],
};
const AREA_IDX = Object.fromEntries(Object.entries(AREA_OF).flatMap(([a, xs]) => xs.map((x) => [x, a])));
const AREA = (r) => (r.isCash ? '현금' : AREA_IDX[SECTOR(r)] || '그 밖');
const NATION = (r) => {
  if (r.isCash) return '현금';
  const it = infoOf(r.key) || {}, n = it.n || r.name || '';
  if (it.m === 'KR' || /^[0-9A-Z]{6}$/.test(r.key) && /\d/.test(r.key)) return /미국|S&P|나스닥|필라델피아|글로벌|테크TOP|빅테크/.test(n) ? '미국(국내 상장)' : '한국';
  if (/^(ANT|SPCX)$/.test(r.key)) return '미국 비상장';
  return /대만|TSM|ASML|네덜란드|NVO/.test(`${n} ${r.key}`) ? '미국 상장 외국' : '미국';
};
const GROUPERS = { area: ['영역', AREA], sector: ['업종', SECTOR], nation: ['나라', NATION] };
/* '속까지': 계좌 막대를 ETF 안 구성 종목까지 풀어 기업별로(상위 8 + 속 나머지 + 현금). 자료는 etf_look(주 1회 수집) */
function deepGroups(rows) {
  const L = lookThrough(rows);
  if (!L) return null;
  const top = Object.values(L.m).sort((a, b) => b.w - a.w), g = {};
  top.slice(0, 8).forEach((x) => { g[x.n || '이름 없음'] = x.w; });
  const other = top.slice(8).reduce((a, x) => a + x.w, 0) + L.rest;
  if (other > 0) g['그 밖 종목'] = other;
  const cash = rows.filter((r) => r.isCash).reduce((a, r) => a + (r.weight || 0), 0);
  if (cash > 0) g['현금'] = cash;
  return { g, approx: L.approx };
}
export function mixHtml(rows, by = 'area') {
  const f = GROUPERS[by]?.[1] || GROUPERS.area[1];
  let g = {}, deepNote = '';
  const D = by === 'deep' ? deepGroups(rows) : null;
  if (D) { g = D.g; deepNote = `<p class="cap">ETF에 담긴 종목까지 풀어 기업별로 본 비중이에요(상위 8곳)${D.approx ? ' — 일부 ETF는 운용사 구성을 못 받아 같은 지수를 따르는 ETF로 추정' : ''}.</p>`; }
  else for (const r of rows) { const k = f(r); g[k] = (g[k] || 0) + (r.weight || 0); }
  const segs = Object.entries(g).filter(([, w]) => w > 0.0005).sort((a, b) => (a[0] === '현금') - (b[0] === '현금') || b[1] - a[1]);
  const col = (k, i) => (k === '현금' ? 'var(--cash)' : PAL[i % PAL.length]);
  return `<div class="mixchips" role="tablist" aria-label="나눠 보기">${Object.entries(GROUPERS).concat(lookThrough(rows) ? [['deep', ['속까지']]] : []).map(([k, [nm]]) => `<button type="button" class="chip" role="tab" data-mix="${k}" aria-pressed="${k === by}">${nm}</button>`).join('')}</div>
    <div class="mixbar" role="img" aria-label="${esc(GROUPERS[by]?.[0] || '영역')}별 비중">${segs.map(([k, w], i) => `<span style="width:${(w * 100).toFixed(2)}%;background:${col(k, i)}" title="${esc(k)} ${pct(w)}"></span>`).join('')}</div>
    <ul class="legend inline">${segs.map(([k, w], i) => `<li><span class="dot" style="background:${col(k, i)}"></span><span class="nm">${esc(k)}</span> <b class="num">${pct(w)}</b></li>`).join('')}</ul>${deepNote}`;
}
/* 주간 점검 한 줄(12/14 평소 매매 기준 합의 — core/council/2026-12-14-practice/final.md): 주식 비중이 계획('당신 길' 첫 길 weights_after)보다
   +5%p 넘으면 초과분 절반은 이번 주, 남은 초과분은 다음 주. 숫자는 화면에서 장부로 계산만 하고 코드·저장소에 쓰지 않는다. 계획이 없으면 안 그림. */
const SHIELD = /^(DBMF|BTAL|GLD|IAU|TLT|IEF|SHY|BIL|SGOV|BND|AGG|CASH.*)$/i;
const eqOf = (cls, key, name) => (SHIELD.test(String(key || '')) || /채권|국채|머니마켓|MMF|KOFR|CD금리|금현물|골드/.test(String(name || '')) || cls === '현금' || cls === '채권·현금성' ? 0 : cls === '혼합' || /혼합/.test(String(name || '')) ? 0.5 : 1);
export function weeklyCheck(rows, j) {
  const W = arr(j?.paths)[0]?.weights_after; if (!W || typeof W !== 'object') return '';
  const byKey = Object.fromEntries(rows.map((r) => [r.key, r]));
  let tot = 0, eq = 0;
  for (const [k, v] of Object.entries(W)) { const w = +v; if (!(w > 0)) continue; const r = byKey[k]; tot += w; eq += w * eqOf(r?.exp?.cls || (/^CASH|현금/i.test(k) ? '현금' : ''), k, r?.name || k); }
  if (!(tot > 0)) return '';
  const plan = (eq / tot) * 100, now = rows.reduce((t, r) => t + (r.isCash ? 0 : (r.weight || 0) * eqOf(r.exp?.cls, r.key, r.name)), 0) * 100, gap = now - plan;
  const p1 = (x) => `${x.toFixed(1)}%`;
  if (gap > 5) return `<p class="note warn weekly">주간 점검: 주식 비중 <b class="num">${p1(now)}</b> — 계획 <span class="num">${p1(plan)}</span>보다 <b class="num">+${gap.toFixed(1)}%p</b>. 초과분 절반(<span class="num">${(gap / 2).toFixed(1)}%p</span>)은 이번 주에 줄이고, 남은 초과분은 다음 주에 다시 봐요.</p>`;
  return `<p class="cap weekly">주간 점검: 주식 비중 <span class="num">${p1(now)}</span> · 계획 <span class="num">${p1(plan)}</span> — +5%p 안이라 정해 둔 날 계획대로.</p>`;
}
export function overlapLine(rows) {
  const name = (r) => r.name || r.key;
  const etf = rows.filter((r) => !r.isCash && ((infoOf(r.key) || {}).t === 'etf' || /ETF|TIGER|KODEX|ACE|SOL|RISE|PLUS|HANARO|KIWOOM/i.test(r.name || '')));
  const stk = rows.filter((r) => !r.isCash && !etf.includes(r));
  const out = [];
  const semiE = etf.filter((r) => r.axis === 'semi' || /반도체|SOX|SMH/i.test(`${r.name} ${r.key}`));
  if (semiE.length > 1) out.push(`반도체 ETF ${semiE.length}개(${semiE.map(name).join('·')})가 거의 같은 지수`);
  const semiS = stk.filter((r) => r.axis === 'semi');
  if (semiE.length && semiS.length) out.push(`${semiS.map(name).join('·')}는 반도체 ETF 안에도 들어 있어요`);
  const idxE = etf.filter((r) => /나스닥100|NASDAQ|QQQ|S&P|SPY|VOO|IVV|SPLG|빅테크|테크TOP/i.test(`${r.name} ${r.key}`));
  const big = stk.filter((r) => (r.axis === 'ai' || r.axis === 'semi') && /^[A-Z]{2,5}$/.test(r.key));
  if (idxE.length && big.length) out.push(`${big.slice(0, 4).map(name).join('·')}${big.length > 4 ? ' 등' : ''}은 지수 ETF(${idxE.map(name).slice(0, 2).join('·')}) 안에도 겹쳐요`);
  return out.length ? `<p class="note warn overlap">겹침: ${esc(out.join(' · '))}</p>` : '';
}

/* ------------------------------------------------------------------ 계좌 탭: 월별 배당 막대(다음 12달, 종목별로 쌓음, 세전/세후) */
const TAX = (cur) => (cur === 'USD' ? 0.85 : 1 - 0.154);
export function divBars(fc, { after = false, money }) {
  if (!fc || !fc.events?.length) return '<p class="sub">배당 기록이 있는 종목이 없어요.</p>';
  const now = new Date(), m0 = now.getFullYear() * 12 + now.getMonth();
  const months = Array.from({ length: 12 }, (_, i) => ({ k: m0 + i, by: {}, sum: 0 }));
  const keys = [];
  for (const e of fc.events) {
    const k = e.date.getFullYear() * 12 + e.date.getMonth(), b = months.find((x) => x.k === k); if (!b) continue;
    const v = e.amt * (after ? TAX(e.cur) : 1);
    b.by[e.key] = (b.by[e.key] || 0) + v; b.sum += v;
    if (!keys.includes(e.key)) keys.push(e.key);
  }
  const tot = {}; for (const e of fc.events) tot[e.key] = (tot[e.key] || 0) + e.amt;
  keys.sort((a, b) => tot[b] - tot[a]);
  const top = keys.slice(0, 6), color = (k) => (top.includes(k) ? PAL[top.indexOf(k)] : 'var(--other)');
  const mx = Math.max(...months.map((m) => m.sum)) || 1, W = 600, H = 190, bw = W / 12;
  const bars = months.map((m, i) => {
    let y = H - 18; const parts = [];
    for (const k of [...top, ...keys.filter((x) => !top.includes(x))]) { const v = m.by[k]; if (!v) continue; const h = (v / mx) * (H - 34); y -= h; parts.push(`<rect x="${(i * bw + 6).toFixed(1)}" y="${y.toFixed(1)}" width="${(bw - 12).toFixed(1)}" height="${Math.max(0.5, h).toFixed(1)}" fill="${color(k)}"><title>${esc(nameOfK(k, fc))}</title></rect>`); }
    return `${parts.join('')}${m.sum ? `<text x="${(i * bw + bw / 2).toFixed(1)}" y="${(y - 4).toFixed(1)}" text-anchor="middle" class="amt">${short(m.sum)}</text>` : ''}<text x="${(i * bw + bw / 2).toFixed(1)}" y="${H - 4}" text-anchor="middle" class="ax">${(m.k % 12) + 1}월</text>`;
  }).join('');
  const sum = months.reduce((t, m) => t + m.sum, 0);
  return `<svg viewBox="0 0 ${W} ${H}" class="divsvg" role="img" aria-label="다음 12달 월별 배당">${bars}</svg>
    <ol class="divmon">${months.map((m) => `<li${m.sum ? '' : ' class="zero"'}><span class="mo">${(m.k % 12) + 1}월</span><b class="num">${m.sum ? money(m.sum) : '–'}</b>${m.sum ? `<span class="who">${esc(Object.entries(m.by).sort((a, b) => b[1] - a[1]).slice(0, 2).map(([k]) => nameOfK(k, fc)).join('·'))}</span>` : ''}</li>`).join('')}</ol>
    <ul class="legend inline">${top.map((k) => `<li><span class="dot" style="background:${color(k)}"></span><span class="nm">${esc(nameOfK(k, fc))}</span></li>`).join('')}${keys.length > top.length ? '<li><span class="dot" style="background:var(--other)"></span><span class="nm">그 밖</span></li>' : ''}</ul>
    <p class="cap">12달 합 ${money(sum)} ${after ? '(세후 추정 — 미국 15%·국내 15.4% 원천징수, 연금 계좌는 과세 이연이라 실제와 다를 수 있음)' : '(세전)'} · 지난 1년 실제 분배금을 같은 달로 옮긴 추정치</p>`;
}
/* 막대 위 짧은 금액(원): 1.2만·3천 */
const short = (v) => (v >= 1e8 ? `${(v / 1e8).toFixed(1)}억` : v >= 1e4 ? `${(v / 1e4).toFixed(v >= 1e5 ? 0 : 1)}만` : `${Math.round(v / 1e3)}천`);
const nameOfK = (k, fc) => fc.events.find((e) => e.key === k)?.name || k;

/* ------------------------------------------------------------------ 12/12 05:29 석스님 "종목 구성을 이런식으로.. 배당쪽도.. 배당계산은 세후로"
   메리츠 앱처럼: 종목 도넛(자산/배당) + 두 줄 범례 · 월별 배당 막대(값 표시, 이번 달 강조) + 배당 달력(지급일에 종목 칩) — 세후 기본 */
const PAL12 = ['#0f9b8e', '#123c69', '#e8932c', '#3d5a80', '#1f7dc4', '#c8102e', '#3fb5ad', '#1b2a6b', '#8a5aa8', '#6b8f71', '#d4a017', '#9aa3a0'];
export const tickOf = (r) => (/^[A-Z][A-Z.\-]{0,6}$/.test(r.key) ? r.key : String(r.name || r.key).replace(/^(TIGER|KODEX|ACE|SOL|RISE|PLUS|HANARO|KIWOOM|KoAct|TIME|1Q)\s*/i, '').slice(0, 10));
export function colorMap(rows) {
  const m = {}; rows.filter((r) => !r.isCash).sort((a, b) => (b.weight || 0) - (a.weight || 0)).forEach((r, i) => { m[r.key] = PAL12[i % PAL12.length]; });
  return m;
}
const divAnnual = (fc, after) => { const t = {}; for (const e of fc?.events || []) { const v = e.amt * (after ? TAX(e.cur) : 1); t[e.key] = (t[e.key] || 0) + v; } return t; };
export function donutHtml(rows, { mode = 'asset', fc = null, after = true, center = '', money }) {
  const C = colorMap(rows);
  let segs;
  if (mode === 'div') {
    const t = divAnnual(fc, after), s = Object.values(t).reduce((a, b) => a + b, 0) || 1;
    segs = Object.entries(t).map(([k, v]) => ({ k, nm: tickOf(rows.find((r) => r.key === k) || { key: k, name: (fc.events.find((e) => e.key === k) || {}).name }), w: v / s, c: C[k] || '#9aa3a0' }));
  } else {
    segs = rows.filter((r) => (r.weight || 0) > 0.0005).map((r) => ({ k: r.key, nm: r.isCash ? '현금' : tickOf(r), w: r.weight, c: r.isCash ? 'var(--cash)' : C[r.key] }));
  }
  segs.sort((a, b) => (a.nm === '현금') - (b.nm === '현금') || b.w - a.w);
  if (!segs.length) return `<p class="sub">${mode === 'div' ? '배당 기록이 있는 종목이 없어요.' : '보유가 없어요.'}</p>`;
  const R = 70, r0 = 46, cx = 80, cy = 80; let a0 = -Math.PI / 2;
  const arc = (w) => {
    const a1 = a0 + w * Math.PI * 2 - (segs.length > 1 ? 0.012 : 0), big = a1 - a0 > Math.PI ? 1 : 0;
    const P = (rad, a) => `${(cx + rad * Math.cos(a)).toFixed(2)} ${(cy + rad * Math.sin(a)).toFixed(2)}`;
    const d = w >= 0.9999 ? `M ${P(R, -Math.PI / 2)} A ${R} ${R} 0 1 1 ${P(R, Math.PI * 1.5 - 0.001)} L ${P(r0, Math.PI * 1.5 - 0.001)} A ${r0} ${r0} 0 1 0 ${P(r0, -Math.PI / 2)} Z`
      : `M ${P(R, a0)} A ${R} ${R} 0 ${big} 1 ${P(R, a1)} L ${P(r0, a1)} A ${r0} ${r0} 0 ${big} 0 ${P(r0, a0)} Z`;
    a0 += w * Math.PI * 2; return d;
  };
  const paths = segs.map((x) => `<path d="${arc(x.w)}" fill="${x.c}"><title>${esc(x.nm)} ${pct(x.w)}</title></path>`).join('');
  return `<div class="donutwrap"><svg viewBox="0 0 160 160" class="donut" role="img" aria-label="${mode === 'div' ? '배당' : '자산'} 구성">${paths}
      <text x="80" y="74" text-anchor="middle" class="dc1">${mode === 'div' ? `연 배당${after ? '(세후)' : ''}` : '총 자산'}</text><text x="80" y="94" text-anchor="middle" class="dc2">${esc(String(center).replace(/<[^>]*>/g, ''))}</text></svg>
    <ul class="dlegend">${segs.map((x) => `<li><span class="bar" style="background:${x.c}"></span><span class="nm">${esc(x.nm)}</span><b class="num">${(x.w * 100).toFixed(1)}%</b></li>`).join('')}</ul></div>`;
}
export function divPanel(fc, { after = true, money, rows = [], cal = 0, total = 0, cost = 0 }) {
  if (!fc || !fc.events?.length) return '<p class="sub">배당 기록이 있는 종목이 없어요.</p>';
  const C = colorMap(rows), now = new Date(), m0 = now.getFullYear() * 12 + now.getMonth();
  const months = Array.from({ length: 12 }, (_, i) => ({ k: m0 + i, sum: 0, ev: [] }));
  for (const e of fc.events) { const b = months.find((x) => x.k === e.date.getFullYear() * 12 + e.date.getMonth()); if (!b) continue; const v = e.amt * (after ? TAX(e.cur) : 1); b.sum += v; b.ev.push({ ...e, v }); }
  const year = months.reduce((t, m) => t + m.sum, 0), mx = Math.max(...months.map((m) => m.sum)) || 1;
  const W = (typeof innerWidth !== 'undefined' && innerWidth < 700) ? 420 : 900, H = 190, bw = W / 12;   /* 휴대폰은 좁은 판으로 그려 막대가 납작해지지 않게 */
  const bars = months.map((m, i) => { const h = (m.sum / mx) * (H - 48), y = H - 22 - h, x = i * bw + 8;
    return `<rect x="${x.toFixed(1)}" y="${y.toFixed(1)}" width="${(bw - 16).toFixed(1)}" height="${Math.max(m.sum ? 2 : 0.8, h).toFixed(1)}" rx="5" class="${i === cal ? 'b on' : 'b'}" data-cal="${i}"><title>${(m.k % 12) + 1}월 ${m.sum ? short(m.sum) : '0'}</title></rect>${m.sum ? `<text x="${(i * bw + bw / 2).toFixed(1)}" y="${(y - 6).toFixed(1)}" text-anchor="middle" class="amt">${short(m.sum)}</text>` : ''}<text x="${(i * bw + bw / 2).toFixed(1)}" y="${H - 5}" text-anchor="middle" class="ax${i === cal ? ' on' : ''}">${(m.k % 12) + 1}월</text>`; }).join('');
  const M = months[cal], y0 = Math.floor(M.k / 12), mo = M.k % 12, first = new Date(y0, mo, 1).getDay(), days = new Date(y0, mo + 1, 0).getDate();
  /* 12/12 07:58 석스님 "너무 보기 싫은데" — 그래프 아래 가로 꽉, 같은 날 같은 종목(여러 계좌)은 하나로 합침, 칩 = 짧은 이름 + 금액(글자만, HTML 안 섞음) */
  const won = (v) => `${Math.round(v).toLocaleString('ko-KR')}원`;
  const ALIAS = [[/사이버보안/, '사이버'], [/필라델피아반도체/, '필반'], [/나스닥채권혼합/, '나스닥채권'], [/나스닥100/, '나스닥100'], [/S&P ?500/, 'S&P500'], [/LLM/, 'LLM'], [/반도체/, '반도체'], [/배당|커버드콜/, '배당']];
  const shortNm = (r) => { const n = tickOf(r); if (/^[A-Z.\-]+$/.test(n)) return n; for (const [re, a] of ALIAS) if (re.test(n)) return a; return n.replace(/^(미국|글로벌|국내)/, '').slice(0, 5); };
  const byDay = {};
  for (const e of M.ev) { const d = e.date.getDate(), L = (byDay[d] ||= {}); const r = rows.find((x) => x.key === e.key) || { key: e.key, name: e.name }; (L[e.key] ||= { r, v: 0, nm: e.name || e.key }).v += e.v; }
  const cells = [...Array(first).fill('<div class="cd empty"></div>'), ...Array.from({ length: days }, (_, i) => { const d = i + 1, L = Object.entries(byDay[d] || {}).sort((a, b) => b[1].v - a[1].v);
    return `<div class="cd${L.length ? ' has' : ''}"><span class="dn">${d}</span>${L.map(([k, x]) => `<span class="tk" style="--c:${C[k] || '#9aa3a0'}" title="${esc(x.nm)} ${won(x.v)}"><i>${esc(shortNm(x.r))}</i><b>${short(x.v)}</b></span>`).join('')}</div>`; })].join('');
  return `<div class="divsum"><div><span class="cap">연간 배당금${after ? '(세후)' : '(세전)'}</span><b class="num">${money(year)}</b></div><div><span class="cap">투자 배당률</span><b class="num">${cost > 0 ? ((year / cost) * 100).toFixed(2) + '%' : '–'}</b></div><div><span class="cap">시가 배당률</span><b class="num">${total > 0 ? ((year / total) * 100).toFixed(2) + '%' : '–'}</b></div></div>
    <h3 class="h3">월별 예상 배당 <span class="cap">막대를 누르면 아래 달력이 그 달로</span></h3><svg viewBox="0 0 ${W} ${H}" class="divsvg2" role="img" aria-label="다음 12달 월별 배당">${bars}</svg>
    <div class="spread calhead"><h3 class="h3">배당 캘린더 · ${y0}년 ${mo + 1}월 <span class="cap">합 ${M.sum ? money(M.sum) : '0원'}</span></h3><div class="row"><button type="button" class="chip" data-calm="-1" ${cal <= 0 ? 'disabled' : ''} aria-label="이전 달">이전 달</button><button type="button" class="chip" data-calm="1" ${cal >= 11 ? 'disabled' : ''} aria-label="다음 달">다음 달</button></div></div>
    <div class="calw">${['일', '월', '화', '수', '목', '금', '토'].map((d) => `<span>${d}</span>`).join('')}</div><div class="calg">${cells}</div>
    <p class="cap">${after ? '세후 — 미국 15%·국내 15.4% 원천징수로 추정(연금·ISA 계좌는 과세 이연이라 실제와 다를 수 있음)' : '세전'} · 지난 1년 실제 분배금을 같은 달로 옮긴 추정치 · 지급일은 지난해 날짜 기준이라 며칠 다를 수 있음</p>`;
}

/* ------------------------------------------------------------------ 판단 탭 */
const LIGHT = { g: ['ok', '초록'], y: ['mid', '노랑'], r: ['warn', '빨강'] };
function lights(j) {
  const S = j.signals || {};
  const risk = S.risk || (() => { const b = +j.risk?.beta_now; if (!isFinite(b)) return null; return { level: b > 1.25 ? 'r' : b > 1.05 ? 'y' : 'g', text: `포트 베타 ${b}${j.risk?.crisis ? ` · ${j.risk.crisis}` : ''}` }; })();
  const L = [['earn', '실적', S.earn], ['flow', '흐름', S.flow], ['heat', '과열(심리)', S.heat], ['risk', '위험(베타·MDD)', risk]];
  return `<div class="lights">${L.map(([k, nm, v]) => `<div class="light ${v ? LIGHT[v.level]?.[0] || '' : 'none'}"><span class="lamp" aria-hidden="true"></span><b>${nm}</b><span class="sub">${v ? esc(txt(v.text || v)) : '다음 판단부터'}</span></div>`).join('')}</div>`;
}
export function judgeTab(sc, { rows, nameOf, earnOf }) {
  const { entry, j, own, line } = judgmentFor(sc);
  if (!j) return '<section class="card"><h2>판단</h2><p class="sub">아직 판단이 없어요. 보유가 바뀌면 새 판단이 여기에 떠요.</p></section>';
  const verdict = own ? j.verdict : (line.split(/\s*—\s*/)[0] || j.verdict);
  const head = own ? j.headline : (line.split(/\s*—\s*/).slice(1).join(' — ') || j.headline);
  const basis = j.basis_scope || j.account || 'all';
  const dn0 = typeof j.do_now === 'string' ? [j.do_now] : arr(j.do_now);
  const doNow = (dn0.length > 3 && dn0.every((x) => typeof x === 'string' && x.length <= 2) ? [dn0.join('')] : dn0).slice(0, 3);   /* 글자로 쪼개진 판(12/12 a1) 막기 */
  const S = new Map(arr(j.stocks).map((s) => [s.ticker, s]));
  const held = rows.filter((r) => !r.isCash);
  const keys = [...held.map((r) => r.key), ...[...S.keys()].filter((k) => sc === 'all' && !held.some((r) => r.key === k))];
  keys.sort((x, y) => (S.has(y) ? 1 : 0) - (S.has(x) ? 1 : 0)); /* 판단 칸이 있는 종목 먼저 */
  const trig = trigsFor(sc);
  const brkT = (k) => trig.filter((t) => t.target === k && isOpen(t) && sideOf(t) === 'sell' && distOf(t) != null).sort((a, b) => Math.abs(distOf(a)) - Math.abs(distOf(b)))[0] || null;
  const rowsH = keys.map((k) => {
    const s = S.get(k) || {}, r = held.find((x) => x.key === k), c = callOf(s), hv = s.hold_vote || {};
    const nNot = hv.n_not_hold ?? (Array.isArray(hv.probs) ? hv.probs.filter((p) => p >= 50).length : null), nAll = arr(hv.council).length || arr(hv.probs).length || 3;
    const bT = brkT(k), bd = bT ? null : s.break_distance;
    const tk = trig.filter((t) => t.target === k && isOpen(t));
    const tNear = tk.filter((t) => distOf(t) != null).sort((a, b) => Math.abs(distOf(a)) - Math.abs(distOf(b)))[0];
    const nc = s.next_check || earnOf(k) || (tNear ? `${sideOf(tNear) === 'sell' ? '줄이자' : '사자'} ${labOf(tNear)}` : tk[0] ? labOf(tk[0]) : '');
    return `<tr class="jrow" data-k="${esc(k)}" tabindex="0"><td data-l="종목"><b>${esc(nameOf(k))}</b>${r ? ` <span class="cap">${pct(r.weight)}</span>` : ' <span class="cap">판단만</span>'}</td>
      <td data-l="판단">${c ? `<span class="pill ${CALLC[c] || ''}">${esc(c)}</span>` : '<span class="cap">–</span>'}</td>
      <td data-l="이유">${esc(s.line || (s.me ? firstLine(s.me) : '다음 판단에서 봐요'))}</td>
      <td data-l="안 갖는다" class="r num">${nNot == null ? '–' : `안 갖는다 ${nNot}/${nAll}`}</td>
      <td data-l="다음 확인" class="num">${esc(nc || '–')}</td>
      <td data-l="판단 바뀌는 선" class="r num">${bT ? howTxt(bT) : bd == null ? '–' : typeof bd === 'number' ? (bd < 0 ? `${Math.abs(bd).toFixed(1)}% 더 내리면` : bd > 0 ? `${bd.toFixed(1)}% 더 오르면` : '지금 선 위') : esc(bd)}</td></tr>
      <tr class="jmore" data-for="${esc(k)}" hidden><td colspan="6">${stockDetail(s)}</td></tr>`;
  }).join('');
  return `<section class="card verdict">
    <div class="spread"><div class="row"><span class="pill big ${VERD(verdict)}">${esc(verdict || '–')}</span><b class="num">${esc(fmtFull(j.at || j.made).slice(0, 16))}</b>${isNewJ(j) ? '<span class="pill new">새 판단</span>' : ''}</div>${j.confidence != null ? `<span class="cap">확신 ${esc(j.confidence)}</span>` : ''}</div>
    ${head ? `<p class="head">${esc(head)}</p>` : ''}
    <h3>지금 할 일</h3>${doNow.length ? `<ol class="todo">${doNow.map((d) => `<li>${esc(txt(d))}</li>`).join('')}</ol>` : '<p class="sub">오늘 할 일 없음</p>'}
    <p class="cap">판단 글의 %는 <b>${esc(basis === 'all' ? '모든 계좌 합' : basis)}</b> 기준${!own && sc !== 'all' ? ' — 이 계좌 판단이 따로 없어 모아보기 판단의 이 계좌 줄을 보여 줘요' : ''}${j.by ? ` · ${esc(j.by)}` : ''}</p>
  </section>
  ${lights(j)}
  <section class="card"><h2>보유 종목 판단</h2><p class="cap">줄을 누르면 위원별 의견이 모두 나와요. '안 갖는다 1/3' = 위원 3명 중 '나라면 지금 안 갖는다' 표 수(2/3 넘으면 알림). '판단 바뀌는 선' = 줄이자 선까지 남은 거리.</p>
    <div class="scroll"><table class="stack jt"><thead><tr><th>종목</th><th>판단</th><th>한 줄 이유</th><th class="r">안 갖는다</th><th>다음 확인</th><th class="r">판단 바뀌는 선</th></tr></thead><tbody>${rowsH}</tbody></table></div></section>
  <details class="card more"><summary>볼 일정 · 하지 말 것 · 위험 · 매크로</summary>
    <div class="grid half"><div><h3>볼 일정</h3>${ul(j.watch)}</div><div><h3>하지 말 것</h3>${ul(j.dont)}</div></div>
    ${j.risk ? `<h3>위험</h3><p class="sub">${esc(riskTxt(j.risk))}</p>` : ''}${j.macro ? `<h3>매크로</h3><p class="sub">${esc(txt(j.macro))}</p>` : ''}${j.phase ? `<p class="sub">국면: ${esc(j.phase)}</p>` : ''}
    ${arr(entry?.history).length ? `<h3>이전 판단</h3><ul class="list">${entry.history.map((h) => `<li><b class="num">${esc(fmtFull(h.at).slice(0, 16))}</b> <span class="pill ${VERD(h.verdict)}">${esc(h.verdict || '')}</span> ${esc(h.headline || '')}</li>`).join('')}</ul>` : ''}
  </details>
  <div id="judge"></div>`;
}
const ul = (x) => (arr(x).length ? `<ul class="list">${arr(x).map((w) => `<li>${esc(txt(w))}</li>`).join('')}</ul>` : '<p class="sub">–</p>');
const RISKK = { beta_now: '포트 베타', mix: '구성', overlap: '겹침', fx: '환율', crisis: '위기 낙폭', roles: '계좌 역할' };
const riskTxt = (r) => (r && typeof r === 'object' ? Object.entries(r).map(([k, v]) => `${RISKK[k] || k}: ${v && typeof v === 'object' ? Object.entries(v).map(([a, b]) => `${a} ${b}`).join(', ') : v}`).join(' / ') : txt(r));
function stockDetail(s) {
  if (!s || !Object.keys(s).length) return '<p class="sub">이 종목은 아직 판단 칸이 없어요 — 다음 판단부터.</p>';
  const F = [['me', '자산관리사 의견'], ['fundamental', '실적·밸류'], ['fund', '실적·밸류'], ['sentiment', '흐름·심리'], ['senti', '흐름·심리'], ['macro', '매크로'], ['strength', '강점'], ['weakness', '약점']];
  const seen = new Set(), items = [];
  for (const [k, nm] of F) { const v = txt(s[k]); if (v && !seen.has(nm)) { seen.add(nm); items.push(`<li><b>${nm}</b> ${esc(v)}</li>`); } }
  const facts = s.facts && typeof s.facts === 'object' ? Object.entries(s.facts).map(([k, v]) => `<li><b>${esc(k)}</b> ${esc(txt(v))}</li>`).join('') : '';
  const council = arr(s.hold_vote?.council).map((c) => `<li><b>${esc(c.lens || `위원 ${c.seat}`)}</b> ${c.p_not_hold != null ? (c.p_not_hold >= 50 ? '안 갖는다' : '갖는다') : esc(c.vote || '')}${c.p_not_hold != null ? ` <span class="cap">(안 가질 확률 ${esc(c.p_not_hold)}%)</span>` : ''}<br><span class="sub">${esc(txt(c.why_score || c.why || ''))}</span></li>`).join('');
  return `<ul class="list">${items.join('')}${facts}</ul>${council ? `<h3>위원별</h3><ul class="list">${council}</ul>` : ''}`;
}
export function bindJudgeTab(box, sc) {
  $$('tr.jrow', box).forEach((tr) => { const t = () => { const m = $(`tr.jmore[data-for="${CSS.escape(tr.dataset.k)}"]`, box); if (m) m.hidden = !m.hidden; }; tr.onclick = t; tr.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); t(); } }; });
  const { j } = judgmentFor(sc);
  if (j) setTimeout(() => markSeenJ(j), 1500);
}

/* ------------------------------------------------------------------ 추천 탭 — 근거 순서 고정 */
/* 12/15 '추천 뒤' 수익률도 지금 값으로 — 서버 비교(compare)에 live.js liveDoc이 오늘 점을 얹은 문서에서 읽음. 없으면 예전 성적표 값 */
const CMP = () => liveDoc(BOOK.data?.perf?.model?.compare);
const DIRK2 = { '공격 강화': 'atk', '방어 보강': 'def', 'MDD 낮추기': 'mdd', '편집장 포트': 'editor', 바벨: 'barbell', 공격: 'atk2', 방어: 'def2', 노후: 'ret', 올라운드: 'allround' };   /* perf.py DIR_KEY와 같게 */
function livePortPerf(direction, sc, L = CMP()) {
  const it = L && arr(L.items).find((x) => x.kind === 'port' && (x.id === `blank-all-${DIRK2[direction]}`));
  if (!it) return portPerf(direction, sc);
  const r = itemRet(L, it, 'since');
  return `<span data-pp="${esc(it.id)}">${sgn(r.pct)}</span><span class="cap"> ${esc(it.start)}~${it.live ? ' · 지금 값' : ''}</span>`;
}
function liveStockPerf(tk, L = CMP()) {
  const it = L && arr(L.items).find((x) => x.kind === 'stock' && x.id === tk);
  if (!it) return pickPerf(tk);
  const r = cmpTable(L, [tk], 'since')[0];
  return r && r.pct != null ? `<p class="cap perfpick">이 추천 뒤 <b data-pp="${esc(tk)}">${sgn(r.pct)}</b> (S&P ${sgn(r.spy)}) · ${esc(it.start)} 종가부터${it.live ? ' · 지금 값' : ''}</p>` : pickPerf(tk);
}
const NINE = [['flow', '시대 흐름'], ['growth', '성장(실적)'], ['est', '추정치 변화'], ['val', '밸류(선행 PER·PEG)'], ['trend', '추세'], ['money', '자금흐름'], ['fit', '목적 달성'], ['counter', '반론'], ['break', '깨지는 조건']];
const ORDER = ['flow', 'growth', 'est', 'val', 'trend', 'money', 'fit', 'counter', 'break'];
const LV = (v) => (v?.level === 'g' || v?.level === 'ok' ? 'ok' : v?.level === 'r' || v?.level === 'warn' ? 'warn' : v?.level === 'y' || v?.level === 'mid' ? 'mid' : 'none');
function picksOf(j) {
  if (arr(j.picks).length) return arr(j.picks).map((p) => ({ ...p, title: p.title || p.ticker || p.direction, ev: p.evidence || p.cells || {} }));
  return arr(j.alternatives).map((a, i) => {
    const pth = arr(j.paths)[i] || {};
    return { title: a.direction || a.dir || `대안 ${i + 1}`, thesis: a.thesis || '', why: a.why, in: a.in, out: a.out, weights: a.weights || pth.weights_after, backtest: a.backtest || pth.backtest_after, now: pth.backtest_now, ev: {} };
  });
}
/* 포트 원그래프 — weights{티커:%} 조각, 기업은 진한 색·ETF는 옅은 색+빗금(방패 DBMF·BTAL·GLD·USMV도 ETF). 라이브러리 없이 SVG */
const KINDOF = (p, k) => (arr(p.holdings).find((h) => h.ticker === k)?.kind) || (/^(DBMF|BTAL|GLD|USMV|QQQ|SPY|RSP|TLT|IEF|SHY|BIL|SGOV|SCHD|VIG|XL.)$/.test(k) ? 'ETF' : '기업');
function donut(p, i) {
  const W = Object.entries(p.weights || {}).map(([k, v]) => [k, +v]).filter(([, v]) => v > 0);
  if (!W.length) return '';
  const sum = W.reduce((a, [, v]) => a + v, 0) || 100;
  const rows = W.map(([k, v]) => ({ k, v, etf: KINDOF(p, k) === 'ETF' })).sort((x, y) => (x.etf - y.etf) || (y.v - x.v));
  let ci = 0, ei = 0;
  rows.forEach((r) => { r.col = r.etf ? PAL[(ei++ + 3) % PAL.length] : PAL[ci++ % PAL.length]; });
  const R = 74, r0 = 46, C = 90, id = `hz${i}`;
  let t0 = -Math.PI / 2;
  const pt = (rad, a) => `${(C + rad * Math.cos(a)).toFixed(2)},${(C + rad * Math.sin(a)).toFixed(2)}`;
  const seg = rows.map((r) => {
    const da = (r.v / sum) * Math.PI * 2, t1 = t0 + da, big = da > Math.PI ? 1 : 0, mid = t0 + da / 2;
    const d = rows.length === 1 ? `M${pt(R, 0)}A${R},${R} 0 1 1 ${pt(R, Math.PI)}A${R},${R} 0 1 1 ${pt(R, 0)}M${pt(r0, 0)}A${r0},${r0} 0 1 0 ${pt(r0, Math.PI)}A${r0},${r0} 0 1 0 ${pt(r0, 0)}Z`
      : `M${pt(R, t0)}A${R},${R} 0 ${big} 1 ${pt(R, t1)}L${pt(r0, t1)}A${r0},${r0} 0 ${big} 0 ${pt(r0, t0)}Z`;
    t0 = t1;
    const lab = r.v / sum >= 0.07 ? `<text x="${pt((R + r0) / 2, mid).split(',')[0]}" y="${pt((R + r0) / 2, mid).split(',')[1]}" class="dl${r.etf ? ' e' : ''}">${esc(r.k)}</text>` : '';
    return `<path d="${d}" fill="${r.col}" fill-opacity="${r.etf ? 0.45 : 1}" fill-rule="evenodd"><title>${esc(r.k)} ${r.v}% · ${r.etf ? 'ETF' : '기업'}</title></path>${r.etf ? `<path d="${d}" fill="url(#${id})" fill-rule="evenodd" pointer-events="none"/>` : ''}${lab}`;
  }).join('');
  const nm = String(p.title || '').split(' ');
  return `<div class="dn"><svg viewBox="0 0 180 180" class="dnsvg" role="img" aria-label="${esc(p.title || '')} 비중 원그래프"><defs><pattern id="${id}" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="var(--card)" stroke-width="2" opacity=".8"/></pattern></defs>${seg}<text x="${C}" y="${C - (nm.length > 1 ? 4 : -5)}" class="dc">${esc(nm[0] || '')}</text>${nm.length > 1 ? `<text x="${C}" y="${C + 14}" class="dc">${esc(nm.slice(1).join(' '))}</text>` : ''}</svg>
    <ul class="dleg">${rows.map((r) => `<li><i style="background:${r.col};opacity:${r.etf ? 0.5 : 1}" class="${r.etf ? 'e' : ''}"></i><b>${esc(r.k)}</b> <span class="num">${r.v}%</span>${r.etf ? ' <span class="cap">ETF</span>' : ''}</li>`).join('')}</ul></div>`;
}
/* 백테스트 줄 — 이 포트 vs QQQ, 3년·5년·2022·1년·베타 */
function btTable(bt, bm) {
  if (!bt || !Object.keys(bt).length) return '<p class="cap">백테스트 없음</p>';
  const q = bm?.QQQ || {};
  const c = (x) => (x?.cagr == null ? '–' : `${x.cagr}%`), m = (x) => (x?.mdd == null ? '–' : `${x.mdd}%`);
  const row = (n, b) => `<tr><th>${n}</th><td class="num">${c(b['3y'])}<br><span class="cap">${m(b['3y'])}</span></td><td class="num">${c(b['5y'])}<br><span class="cap">${m(b['5y'])}</span></td><td class="num">${b['2022_mdd'] == null ? '–' : `${b['2022_mdd']}%`}</td><td class="num">${c(b['1y'])}<br><span class="cap">${m(b['1y'])}</span></td><td class="num">${b.beta ?? '–'}</td></tr>`;
  return `<table class="btt"><thead><tr><th></th><th>3년</th><th>5년</th><th>2022 낙폭</th><th>1년</th><th>베타</th></tr></thead><tbody>${row('이 포트', bt)}${Object.keys(q).length ? row('QQQ', q) : ''}</tbody></table><p class="cap">위 CAGR · 아래 MDD</p>`;
}
function evList(ev) {
  return `<ol class="evid">${ORDER.map((k) => { const v = ev?.[k], nm = NINE.find((x) => x[0] === k)[1]; return `<li class="${LV(v)}"><b>${nm}</b> ${v && txt(v) ? esc(txt(v)) : '<span class="cap">자료 없음</span>'}${v?.asof ? ` <span class="cap">(${esc(v.asof)})</span>` : ''}${v?.why ? `<br><span class="sub">${esc(v.why)}</span>` : ''}</li>`; }).join('')}</ol>`;
}
function holdTable(p, i) {
  const H = arr(p.holdings);
  if (!H.length) return '';
  return `<details class="hold"><summary>담은 것 ${H.length}개 — 고른 이유</summary><table class="ht"><thead><tr><th>종목</th><th class="r">비중</th><th>고른 이유</th></tr></thead><tbody>${H.map((h, k) => `<tr class="hrow" tabindex="0" data-h="${i}-${k}" aria-expanded="false"><td><b>${esc(h.ticker)}</b><br><span class="cap">${esc(h.kind || KINDOF(p, h.ticker))}</span></td><td class="r num">${esc(h.weight)}%</td><td>${esc(txt(h.why) || '')}${h.break_rule?.line ? `<br><span class="cap">빼는 조건: ${esc(h.break_rule.line)}</span>` : ''} <span class="cap">›</span></td></tr><tr class="hmore" data-for="${i}-${k}" hidden><td colspan="3">${/^[A-Z][A-Z.-]{0,5}$/.test(String(h.ticker || '')) ? `<p class="cap"><a class="link" href="/chart/view.html#${encodeURIComponent(String(h.ticker).replace('.', '-'))}" target="_blank" rel="noopener">${esc(h.ticker)} 차트 ›</a></p>` : ''}<div class="nine sm">${NINE.map(([q, nm]) => `<span class="cell ${LV(h.evidence?.[q])}">${nm}</span>`).join('')}</div>${evList(h.evidence)}</td></tr>`).join('')}</tbody></table><p class="cap">줄을 누르면 그 종목 근거 9칸(색 = 초록 좋음·노랑 보통·빨강 조심)</p><details class="more"><summary>교체 규칙</summary><p class="sub">종목마다 숫자로 된 '빼는 조건'(내년 이익 추정 60일 −5% · 실적 뒤 내년 매출 추정 −3% · 200일선 밑 20거래일에 S&P500보다 63일 15%p 넘게 뒤처짐, 현금·국채 ETF는 금리·낙폭)을 서버가 매일 확인한다. 하나라도 해당하면 점검, 둘 이상이면 교체를 먼저 검토한다. 바꿀 때는 같은 목적의 흑자 기업·ETF를 추정치 변화·PEG·추세·매출 성장·베타로 점수를 매겨 상위 셋을 백테스트하고, 그 포트 기준을 지키는 1위를 넣는다. 분기 첫 거래일에 목표 비중에서 5%p 넘게 벗어난 종목은 목표 비중으로 되돌린다.</p></details></details>`;
}
function pickCard(p, i, j, sc) {
  const filled = NINE.filter(([k]) => p.ev[k] && txt(p.ev[k])).length;
  const watchOnly = filled > 0 && filled < 6;   /* 12/11: 새 판처럼 근거가 아직 하나도 없으면 '관찰'로 내리지 않음(채우는 중) */
  const bt = p.backtest || {};
  const w = p.weights && typeof p.weights === 'object' ? Object.entries(p.weights).map(([k, v]) => `${k}:${v}`).join(',') : '';
  const isEd = /편집장/.test(p.title || p.direction || '');
  const thesis = p.thesis || firstLine(p.why) || '';
  const perf = livePortPerf(p.direction || p.title, sc);
  return `<section class="card pick">
    <div class="spread pr1"><h2>${esc(p.title || '')}</h2><span class="pill ${watchOnly ? '' : 'ok'}">${watchOnly ? '관찰' : '추천'}</span></div>
    <div class="pr2"><p class="head clamp">${esc(thesis)}</p>${thesis.length > 70 || p.note ? `<details class="more"><summary>전체 글</summary><p class="sub">${esc(thesis)}</p>${p.note ? `<p class="sub">${esc(txt(p.note))}</p>` : ''}${p.by ? `<p class="cap">만든 곳: ${esc(p.by)}</p>` : ''}</details>` : ''}</div>
    <div class="pr3">${donut(p, i)}</div>
    <div class="pr4"><div class="nine" aria-label="근거 9칸">${NINE.map(([k, nm]) => `<span class="cell ${LV(p.ev[k])}" title="${esc(txt(p.ev[k]) || '자료 없음')}">${nm}</span>`).join('')}</div>
      ${watchOnly ? `<p class="cap">근거 숫자 ${filled}/9칸 — 3칸 넘게 비어 '추천' 대신 '관찰'이에요.</p>` : ''}</div>
    <div class="pr5">${btTable(bt, j.benchmarks)}${perf !== '–' ? `<p class="cap">추천 뒤 실제(모델 포트) ${perf}</p>` : ''}${isEd && j.editor?.honest ? `<p class="cap honest">${esc(j.editor.honest)}</p>` : ''}</div>
    <div class="pr6"><details><summary>포트 근거 순서대로 보기</summary>${evList(p.ev)}${p.when || arr(p.out).length || arr(p.in).length ? `<p class="sub">${esc(p.when || '')}${arr(p.out).length ? ` · 뺀다 ${esc(arr(p.out).map(txt).join(', '))}` : ''}${arr(p.in).length ? ` · 넣는다 ${esc(arr(p.in).map(txt).join(', '))}` : ''}</p>` : ''}${isEd && j.editor?.method ? `<p class="cap">고른 방법: ${esc(j.editor.method)}</p>` : ''}</details>
      ${holdTable(p, i)}
      ${[p.ticker, ...arr(p.in)].filter(Boolean).map((k) => liveStockPerf(txt(k))).join('')}
      <div class="row">${w ? `<button type="button" class="btn small" data-btw="${esc(w)}" data-btn="${esc(p.title || `추천 ${i + 1}`)}">백테스트로 보기 ›</button>` : ''}${[p.ticker, ...arr(p.in)].filter(Boolean).slice(0, 2).map((k) => chkBtn(txt(k))).join('')}</div></div>
  </section>`;
}
function btLine(b) {
  const x = b?.['3y'] || b || {};
  return [x.cagr != null ? `3년 CAGR ${x.cagr}%` : '', x.mdd != null ? `MDD ${x.mdd}%` : '', b?.beta != null ? `베타 ${b.beta}` : ''].filter(Boolean).join(' · ');
}
export function pickTab() {
  const sc = 'all';   /* 12/12 석스님 "추천에서는 모아보기, 계좌별 버튼 없애줘" — 추천 넷은 계좌와 상관없음 */
  const { j } = judgmentFor(sc);
  if (!j) return '<section class="card"><h2>추천</h2><p class="sub">판단이 나오면 추천이 여기에 떠요.</p></section>';
  const P = picksOf(j), M = arr(j.model_ports);
  const hasPicks = arr(j.picks).length > 0;
  const cmp = CMP();
  return `${j.thesis ? `<section class="card"><p class="head">${esc(j.thesis)}</p></section>` : ''}
    ${compareHtml(cmp, compareState(cmp))}
    ${P.length ? `<div class="picks">${P.map((p, i) => pickCard(p, i, j, sc)).join('')}</div>` : '<p class="sub">이번 판단엔 추천이 없어요.</p>'}
    ${arr(BOOK.data?.port_split).length ? `<section class="card"><h2>의견이 갈린 곳</h2><ul class="sps">${splitHtml(BOOK.data.port_split.map((x) => ({ ...x, on: `${x.port} 포트 · ${x.on}` })))}</ul></section>` : ''}
    ${j.benchmarks ? `<p class="cap">비교 3년 CAGR·MDD — ${Object.entries(j.benchmarks).map(([k, v]) => `${esc(k)} ${esc(v['3y']?.cagr ?? '–')}%·${esc(v['3y']?.mdd ?? '–')}%`).join(' · ')} · 오늘 고른 종목으로 과거를 계산한 값이라 수익은 실제보다 크게 나와요(낙폭 비교용)${j.at ? ` · 판단 ${esc(fmtFull(j.at).slice(0, 10))}` : ''}</p>` : ''}
    ${M.length && !hasPicks ? `<details class="card"><summary><b>백지 협의체 포트(예전 표)</b></summary>
      <div class="scroll"><table class="stack"><thead><tr><th>방향</th><th>담는 것</th><th class="r">3년 CAGR</th><th class="r">3년 MDD</th><th class="r">2022 MDD</th><th class="r">베타</th><th class="r">추천 뒤</th><th></th></tr></thead><tbody>
      ${M.map((m) => { const b = m.backtest || {}, w = arr(m.holdings).map((h) => `${h.ticker}:${h.weight}`).join(','); return `<tr><td data-l="방향"><b>${esc(m.direction || '')}</b></td><td data-l="담는 것">${esc(arr(m.holdings).map((h) => `${h.ticker} ${h.weight}`).join(' · '))}</td><td data-l="3년 CAGR" class="r num">${esc(b['3y']?.cagr ?? '–')}%</td><td data-l="3년 MDD" class="r num">${esc(b['3y']?.mdd ?? '–')}%</td><td data-l="2022 MDD" class="r num">${esc(b['2022_mdd'] ?? '–')}%</td><td data-l="베타" class="r num">${esc(b.beta ?? '–')}</td><td data-l="추천 뒤" class="r num">${livePortPerf(m.direction, sc)}</td><td>${w ? `<button type="button" class="btn small" data-btw="${esc(w)}" data-btn="${esc(m.direction || '')}">백테스트로 보기 ›</button>` : ''}</td></tr>`; }).join('')}
      </tbody></table></div></details>` : ''}
    ${chgList(j)}
    <p class="cap">투자 권유가 아니라 장부 자료로 낸 점검이에요. 결정은 석스님이 하시면 돼요.</p>`;
}
/* 바뀐 기록(12/11 20:29 석스님 — 빼고 넣은 까닭을 자세히, JUDGE 13절 '포트 운용') */
/* 12/16 석스님 01:53 — 주마다 '협의체 결정' 줄(유지여도), 자리별 한 줄 요지는 접기(JUDGE 14절 port_councils[]) */
const SEAT_NAME = { fable: '페이블 · 처음 의견', gpt: '아스트라 · 반론', gemini: '네온 · 매크로', muse: '뮤즈 · 심리', grok: '그록 · X 반응', pickle: '피클 · 해외 리포트' };
function councilRow(c) {
  const L = arr(c.lines);
  const head = L.map((x) => `${x.port} ${x.stance}`).join(' · ');
  const seats = L.filter((x) => x.seats && Object.keys(x.seats).length).map((x) => `<li><b>${esc(x.port)}</b> — ${Object.entries(x.seats).map(([k, v]) => `${esc(SEAT_NAME[k] || k)}: ${esc(txt(v))}`).join(' / ')}</li>`).join('');
  return `<details class="more"><summary><b>협의체 결정</b> <span class="cap">${esc(c.week || '')} · ${esc(fmtFull(c.at).slice(0, 16))}${c.by ? ` · ${esc(c.by)}` : ''}</span><br><span class="sub">${esc(head)}</span></summary>${L.map((x) => `<p class="sub"><b>${esc(x.port)} ${esc(x.stance)}</b> — ${esc(txt(x.why))}</p>`).join('')}${seats ? `<details class="more"><summary class="cap">위원별 한 줄 요약</summary><ul>${seats}</ul></details>` : ''}</details>`;
}
function chgList(j) {
  const PC = arr(j.port_changes).slice().reverse();
  const CC = arr(j.port_councils).slice().reverse();
  if (!PC.length && !CC.length) return '';
  const li = (x, s) => `<li><b>${s} ${esc(x.ticker)}</b>${x.weight != null ? ` ${esc(x.weight)}%` : ''} — ${esc(txt(x.why))}</li>`;
  return `<section class="card"><h2>바뀐 기록</h2>${CC.map(councilRow).join('')}${PC.map((c) => `<details class="more"${c === PC[0] ? ' open' : ''}><summary><b>${esc(c.port || '')}</b> <span class="cap">${esc(fmtFull(c.at).slice(0, 16))}</span></summary>${c.summary ? `<p class="sub">${esc(txt(c.summary))}</p>` : ''}${arr(c.out).length ? `<h3>뺀 것 — 왜</h3><ul>${arr(c.out).map((x) => li(x, '−')).join('')}</ul>` : ''}${arr(c.in).length ? `<h3>넣은 것 — 왜</h3><ul>${arr(c.in).map((x) => li(x, '+')).join('')}</ul>` : ''}${arr(c.considered).length ? `<p class="cap">고려했지만 안 넣음: ${arr(c.considered).map((x) => `${esc(x.ticker)}(${esc(txt(x.why_not || x.why))})`).join(' · ')}</p>` : ''}</details>`).join('')}</section>`;
}
export function bindBt(box, onBacktest) {
  bindCompare(box, CMP());   /* 추천 수익률 비교 칩(12/14) — 12/15 지금 값 얹음 */
  $$('[data-btw]', box).forEach((b) => b.onclick = () => onBacktest(Object.fromEntries(b.dataset.btw.split(',').map((x) => x.split(':')).map(([k, v]) => [k, +v])), b.dataset.btn));
  $$('tr.hrow', box).forEach((tr) => { const t = () => { const m = $(`tr.hmore[data-for="${tr.dataset.h}"]`, box); if (m) { m.hidden = !m.hidden; tr.setAttribute('aria-expanded', !m.hidden); } }; tr.onclick = t; tr.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); t(); } }; });
}

/* ------------------------------------------------------------------ 행동 요령 탭 */
/* 12/18 석스님 05:03 JUDGE 17절 — '지금 대세' 띠(공개 core/stance/current.json: 국면·방향·확신·근거 세 줄·무효 조건·다음 협의체). 행동 요령은 이 대세에서 나온 것만 */
const GATED = '대세 대기';
export function stanceBand(c) {
  if (!c || !c.direction) return '<section class="stanceband"><h2>지금 대세</h2><p class="sub">아직 대세 협의체 결정이 없어요 — 지수가 하루 ±2.5% 움직이거나 토요일 정기 협의체가 열리면 여기에 떠요.</p></section>';
  const w = c.why || {}, inv = (c.invalid_if || []).map((x) => x.text || `${x.what} ${x.op} ${x.value}`);
  const dcls = c.direction === '공격' ? 'buy' : c.direction === '수비' ? 'sell' : '';
  return `<section class="stanceband" id="stance"><h2>지금 대세 <b class="say ${dcls}">${esc(c.direction)}</b> <span class="pill">${esc(c.phase || '')}</span> <span class="cap">확신 ${esc(String(c.conf ?? '–'))}% · ${esc(c.day || '')}${c.by && c.by !== 'fable' ? ` · ${esc(c.by)}` : ''}</span></h2>
    ${c.alarm ? `<p class="alarm"><b>${esc(c.alarm)}</b></p>` : ''}${c.changed ? `<p class="sub">${esc(c.changed)}</p>` : ''}
    <ul class="list why"><li><b>펀더멘털</b> ${esc(w.fund || '–')}</li><li><b>심리</b> ${esc(w.senti || '–')}</li><li><b>매크로</b> ${esc(w.macro || '–')}</li></ul>
    <p class="cap">무효 조건: ${esc(inv.join(' / ') || '–')} · 다음 협의체: ${esc(c.next || '토 07:00 정기')}</p></section>`;
}
/* 12/12 05:51 석스님: [했음/안 함] 묻지 않음 — "계좌를 바꾸면 너가 알아서 확인" · 선 위에 '사자/줄이자'를 직접 · 종목별 차트 하나에 선과 수치 */
const CH = { done: '했음', skip: '안 함', later: '나중에', auto_done: '계좌에서 확인 — 했음', auto_other: '계좌에서 확인 — 다른 것을 함', auto_none: '계좌에서 확인 — 그대로' };
/* 12/12 06:07 석스님 "몇%오르면 옆에 구체적 수치 … 얼마가 되면" — 거리와 그 가격(이동평균 선은 오늘 값, 서버가 15분마다 새로 잼) */
const lvlOf = (t) => (t.measure || {}).level;
export function howTxt(t) {
  const m = mOf(t), d = distOf(t), lv = m.level, cur = curK(t.target);
  if (d == null) return '';
  const at = t.cond?.type === 'price_range' && m.lo != null && m.hi != null ? ` <b class="at">${esc(fmtPrice(m.lo, cur))}~${esc(fmtPrice(m.hi, cur))}</b>` : lv != null ? ` <b class="at">${esc(fmtPrice(lv, cur))}</b>` : '';
  const st = stg(t);
  if (st.st === 'hit' || st.st === 'past') return `선 닿음${st.d ? ` · ${st.d.toFixed(1)}% 넘음` : ''}${at}`;
  return d < 0 ? `${Math.abs(d).toFixed(1)}% 더 내리면${at}` : d > 0 ? `${d.toFixed(1)}% 더 오르면${at}` : `지금 선 위${at}`;
}
const SAY = (t) => (t.state === CLASH ? '충돌' : sideOf(t) === 'switch' ? '옮기자' : sideOf(t) === 'sell' ? '줄이자' : sideOf(t) === 'buy' ? (t.level === 'low' ? '납입 안내' : '사자') : '확인');
/* 12/18 석스님 "사자, 팔자가 한꺼번에 오면 이상한거 아냐??" — 협의체 결정(JUDGE.md 9절 '한 축 한 방향'): 같은 원인은 카드 한 장(원인 한 줄 + 계좌별 할 일 표 + 방향 하나) */
const CLASH = '충돌 — 협의체 중';
const AXNAME = { SOXX: '반도체 지수(SOXX)', SMH: '반도체 ETF(SMH)', QQQ: '나스닥100(QQQ)', CIBR: '사이버보안 ETF(CIBR)', SPY: 'S&P500(SPY)' };
export function plainCause(t, nm, ahead = false) {
  const c = t.cond || {}, m = mOf(t), cur = curK(t.target), v = +c.value, who = AXNAME[tickK(t.target)] || nm || t.target || '';
  const lv = m.level != null ? `(${fmtPrice(m.level, cur)})` : '', now = m.now != null ? ` — 지금 ${fmtPrice(m.now, cur)}` : '';
  if (c.type === 'ma_gap') return `${who}: ${v === 0 ? `${c.ma}일선${lv}` : `${c.ma}일선보다 ${Math.abs(v)}% ${v < 0 ? '낮은' : '높은'} 선${lv}`} ${zoneUp(c) ? (ahead ? '위로 올라오면' : '위로 올라옴') : (ahead ? '아래로 내려가면' : '아래로 내려감')}${now}`;
  if (c.type === 'price_above') return `${who}: ${fmtPrice(v, cur)} 위로 올라옴${now}`;
  if (c.type === 'price_below') return `${who}: ${fmtPrice(v, cur)} 아래로 내려감${now}`;
  if (c.type === 'from_high') return `${who}: 1년 고점보다 ${v}% 넘게 내려감${now}`;
  return `${who}: ${maNote(condTxt(c), t.target)}`;
}
const causeKey = (t) => (t.state === CLASH ? `clash|${t.axis || ''}` : `${t.axis || tickK(t.target)}|${JSON.stringify(t.cond || {})}|${sideOf(t)}`);
const accRows = (L) => L.flatMap((t) => (Array.isArray(t.children) && t.children.length ? t.children.map((r) => ({ t, a: r.account, what: `${r.target || t.target} ${r.from_pct ?? ''}%→${r.to_pct ?? ''}%` })) : [{ t, a: accsOf(t).join('·') || '–', what: txt(t.action) }]));
function causeCard(L, nm, hold) {
  const t0 = L[0], clash = t0.state === CLASH, dirs = new Set(L.map(sideOf)), dir = clash ? '충돌' : dirs.size > 1 ? '옮기자' : SAY(t0);
  const rows = accRows(L);
  return `<div class="fire${clash ? ' clash' : ''}"><b class="say ${clash ? 'warn' : sideOf(t0)}">${esc(dir)}</b> ${esc(plainCause(t0, nm(t0), hold && !isFired(t0)))}${t0.fired_value && !hold ? ` <span class="cap">(발동 때 ${esc(t0.fired_value)})</span>` : ''}
    ${clash ? '<p class="sub">같은 원인으로 \'사자\'와 \'줄이자\'가 함께 떠서 <b>둘 다 멈췄어요</b> — 협의체가 한 방향으로 정할 때까지 아무것도 하지 않아요.</p>' : ''}${t0.level === 'low' ? '<p class="cap">중간 구간 — 새로 넣는 돈만, 가진 것은 팔지 않음(알림 없이 여기에만 표시)</p>' : ''}
    <table class="ht"><thead><tr><th>계좌</th><th>할 일</th></tr></thead><tbody>${rows.map((r) => `<tr><td><b>${esc(r.a)}</b>${clash ? ` <span class="cap">${esc(SAY({ ...r.t, state: '' }))}</span>` : ''}</td><td>${esc(r.what)}</td></tr>`).join('')}</tbody></table>
    ${hold ? `<p class="sub">다시 볼 때: ${esc(txt(t0.release_note) || t0.council_1218?.재검토 || txt(t0.rearm) || '새 판단에서')}${t0.hold_why ? ` <span class="cap">${esc(t0.hold_why)}</span>` : ''}</p>` : L.length === 1 && !clash ? sayLine(t0) : ''}</div>`;
}
const priceOf = (t) => { const m = mOf(t); return t.cond?.type === 'price_range' ? [m.lo, m.hi] : m.level != null ? [m.level] : []; };
export function actTab(sc, { nameOf }) {
  const T = trigsFor(sc);
  if (!T.length) return '<section class="card"><h2>행동 요령</h2><p class="sub">걸어 둔 트리거가 없어요. 판단에서 "이 구간이면 이렇게"가 나오면 여기에 모여요.</p></section>';
  const nm = (t) => (hasT(t.target) ? nameOf(t.target) : t.target || '');
  const hot = T.filter((t) => (isFired(t) || t.state === CLASH) && !/^auto_done|^done|^skip/.test(lastAction(t.id)?.choice || ''));
  const held = T.filter((t) => t.state === '보류');
  const need = T.filter((t) => t.state === '확인 필요');   /* 12/22 석스님 — 조건을 다 확인하지 못한 것은 할 일로 말하지 않음 */
  const open = T.filter(isOpen);
  const gated = T.filter((t) => t.state === GATED);   /* 12/18 JUDGE 17절 — 대세와 어긋나 쉬는 트리거는 아래 접힌 한 줄로만 */
  const past = T.filter((t) => !isOpen(t) && !hot.includes(t) && !held.includes(t) && !need.includes(t) && t.state !== '대체됨' && t.state !== GATED);
  const groups = (L) => { const g = new Map(); for (const t of L) { const k = causeKey(t); if (!g.has(k)) g.set(k, []); g.get(k).push(t); } return [...g.values()]; };
  const hotG = groups(hot);
  const withD = open.filter((t) => distOf(t) != null);
  const sells = withD.filter((t) => sideOf(t) === 'sell').sort((a, b) => distOf(b) - distOf(a));
  const buys = withD.filter((t) => sideOf(t) !== 'sell').sort((a, b) => distOf(b) - distOf(a));
  const rung = (t, cls) => `<li class="${cls}"><a href="#act=${esc(t.target)}" data-go="${esc(t.target)}"><b class="say">${SAY(t)}</b> <b>${esc(nm(t))}</b> <span class="num" data-lh="${esc(t.id)}">${howTxt(t)}</span> ${stagePill(t)} <span class="cap">${esc(labOf(t))}</span>${flagTag(t)}</a></li>`;
  const byT = {}; for (const t of open) (byT[t.target] ||= []).push(t);
  const tks = Object.keys(byT).sort((a, b) => Math.min(...byT[a].map((t) => Math.abs(distOf(t) ?? 99))) - Math.min(...byT[b].map((t) => Math.abs(distOf(t) ?? 99))));
  return `${hot.length ? `<section class="fireband" role="alert" id="t-clash"><h2>지금 발동한 트리거 ${hotG.length}${hotG.length !== hot.length ? ` <span class="cap">(${hot.length}건을 원인별로 묶음)</span>` : ''}</h2>${hotG.map((L) => { const t = L[0], la = lastAction(t.id); return `${causeCard(L, nm, false)}${t.if_not ? `<p class="sub">안 하면: ${esc(t.if_not)}</p>` : ''}
      <p class="cap">${la ? esc(CH[la.choice] || la.choice) : '계좌가 바뀌면 자동으로 기록돼요'}</p>${sideOf(t) === 'buy' && t.state !== CLASH ? `<div class="row">${chkBtn(String(t.target || '').split(':').pop())}</div>` : ''}`; }).join('')}</section>` : ''}
    ${need.length ? `<section class="card"><h2>조건 확인 필요 — 아직 사고팔지 마세요 <span class="cap">${need.length}</span></h2><p class="sub">걸어 둔 선에는 닿았지만 함께 약속한 조건(종가·이틀 연속·이익 추정·발표 뒤)을 아직 모두 확인하지 못했어요. 확인이 끝나기 전에는 할 일이 아니에요.</p><ul class="list">${need.map((t) => `<li><b>${esc(nm(t))}</b> ${esc(maNote(condTxt(t.cond), t.target))}${t.fired_value ? ` <span class="cap">(닿을 때 ${esc(t.fired_value)})</span>` : ''}</li>`).join('')}</ul></section>` : ''}
    ${held.length ? `<section class="card"><h2>보류 — 지금은 하지 않음 <span class="cap">${held.length}</span></h2>${groups(held).map((L) => causeCard(L, nm, true)).join('')}</section>` : ''}
    <section class="card ladder"><h2>사다리 — 현재가에서 각 선까지</h2>
      <ul class="rungs">${sells.map((t) => rung(t, 'sell')).join('')}<li class="nowline"><span>지금</span></li>${buys.map((t) => rung(t, 'buy')).join('')}</ul>
      <p class="cap">위 빨강 = 줄이자, 아래 초록 = 사자. 거리·단계·문구는 장중 1분마다 현재가로 다시 계산해요(기다림 → 준비(3% 안) → 지금(선 닿음) → 지나침). 알림은 미리 보내지 않고, 선에 닿는 순간 앱·텔레그램으로 할 일까지 보내요.</p></section>
    <div class="tcards">${tks.map((k) => tickCard(k, byT[k], nm(byT[k][0]))).join('')}</div>
    ${gated.length ? `<details class="card more"><summary>대세 대기 ${gated.length}개 — 지금 대세와 맞지 않아 쉬는 중이에요(알림 없음)</summary><ul class="list">${gated.map((t) => `<li><b>${SAY(t)}</b> <b>${esc(nm(t))}</b> ${esc(maNote(condTxt(t.cond), t.target))} <span class="cap">${esc(t.gate_why || '')}</span></li>`).join('')}</ul></details>` : ''}
    ${past.length ? `<details class="card more"><summary>지난 트리거 ${past.length}개(발동 처리·해제·만료)</summary><ul class="list">${past.map((t) => `<li><b>${SAY(t)}</b> <b>${esc(nm(t))}</b> ${esc(maNote(condTxt(t.cond), t.target))} → ${esc(txt(t.action))} <span class="pill">${esc(t.state || '')}</span>${t.close_why ? ` <span class="cap">${esc(t.close_why)}</span>` : ''}${lastAction(t.id) ? ` <span class="cap">${esc(CH[lastAction(t.id).choice] || '')}</span>` : ''}</li>`).join('')}</ul></details>` : ''}`;
}
// 12/14 A인계 ④-5 — 감시가 단 깃발(포트 바뀜·시세 묵음·잴 수 없음)을 화면에. 숫자·종목 없이 짧은 말만
const flagTag = (t) => (t.port_stale ? ' <span class="pill warn" title="' + esc(String(t.port_stale)) + '">포트 바뀜 — 먼저 확인</span>' : '')
  + (t.stale_px ? ' <span class="pill warn" title="시세가 며칠 묵어 발동·가까워짐 판정을 멈춤">시세 오래됨</span>' : '')
  + (t.unmeasurable ? ' <span class="pill" title="' + esc(String(t.unmeasurable)) + '">직접 확인</span>' : '');
const nearTag = (t) => { const m = mOf(t); const d = distOf(t); return d != null && (Math.abs(d) <= 3 || (m.vol_x != null && m.vol_x <= 1)) ? ' <span class="pill warn">가까워짐</span>' : ''; };
/* 종목 하나 = 카드 하나: 1년 가격선 위에 모든 선(사자 초록·줄이자 빨강)과 값, 그 아래 선마다 할 일 */
function tickCard(k, L, nm) {
  const t0 = L.find((t) => t.measure?.kind === 'price' && (live(t.target) || t.measure?.now)), m0 = t0 ? mOf(t0) : {};
  const priced = L.filter((t) => priceOf(t).length && hasT(k));
  return `<section class="card tcard" id="t-${esc(k)}">
    <div class="spread"><h3>${esc(nm)}</h3>${m0.now ? `<span class="cap" data-lnow="${esc(k)}">지금 ${esc(fmtPrice(m0.now, curK(k)))}${m0.live ? ` · ${esc(hm(m0.at))}` : ''}</span>` : ''}</div>
    ${priced.length ? `<div class="tchart" data-tk="${esc(k)}"><p class="cap">1년 가격 불러오는 중…</p></div>` : ''}
    <ul class="tlist">${L.map((t) => { const how = howTxt(t);
      return `<li class="${sideOf(t) || ''}" id="t-${esc(t.id)}"><b class="say ${sideOf(t) || ''}">${SAY(t)}</b> <b>${esc(labOf(t))}</b>${how ? ` <span class="num" data-lh="${esc(t.id)}">${how}</span>` : ' <span class="cap">(실적·지표 — 나오면 판단 담당이 적음)</span>'} ${stagePill(t)}${flagTag(t)}<br>${sayLine(t)}${t.from_pct != null && t.to_pct != null ? ` <span class="cap">(${esc(t.from_pct)}% → ${esc(t.to_pct)}%)</span>` : ''}${t.basis ? `<br><span class="sub">근거 ${esc(txt(t.basis))}</span>` : ''}${t.release_note ? `<br><span class="sub">해제 조건 ${esc(txt(t.release_note))}</span>` : ''}${t.after_note ? `<br><span class="sub">그 뒤 ${esc(txt(t.after_note))}</span>` : ''}${t.until ? ` <span class="cap">· ~${esc(t.until)}</span>` : ''}</li>`; }).join('')}</ul>
  </section>`;
}
async function drawTickChart(el, k, L) {
  let px; try { px = await loadPx(k); } catch { el.innerHTML = '<p class="cap">가격 자료 없음</p>'; return; }
  const n = px.close.length, from = Math.max(0, n - 252), c = Array.from(px.close.slice(from)), now = (live(k) || {}).p || (L.find((t) => t.measure?.kind === 'price' && t.measure?.now) || {}).measure?.now;
  if (now) c[c.length - 1] = now;
  const lines = []; for (const t of L) { const ps = priceOf(t); ps.forEach((v) => v != null && lines.push({ v: +v, t })); }
  const all = [...c, ...lines.map((x) => x.v)], lo = Math.min(...all), hi = Math.max(...all), pad = (hi - lo) * 0.08 || 1;
  const W = 680, H = 230, R = 190, y = (v) => H - 10 - ((v - (lo - pad)) / (hi - lo + 2 * pad)) * (H - 20), x = (i) => (i / (c.length - 1)) * (W - R);
  let bands = '';
  for (const t of L) { const m = mOf(t), col = sideOf(t) === 'sell' ? 'var(--down-bg)' : 'var(--up-bg)';
    if (t.cond?.type === 'price_range' && m.lo != null && m.hi != null) bands += `<rect x="0" y="${y(m.hi).toFixed(1)}" width="${W - R}" height="${(y(m.lo) - y(m.hi)).toFixed(1)}" fill="${col}"/>`; }
  const used = [];
  const lab = lines.sort((a, b) => b.v - a.v).map(({ v, t }) => { let yy = y(v); while (used.some((u) => Math.abs(u - yy) < 16)) yy += 16; used.push(yy);
    const sell = sideOf(t) === 'sell';
    return `<line x1="0" x2="${W - R + 4}" y1="${y(v).toFixed(1)}" y2="${y(v).toFixed(1)}" class="lvl ${sell ? 'sell' : 'buy'}"/><text x="${W - R + 8}" y="${(yy + 5).toFixed(1)}" class="lt ${sell ? 'sell' : 'buy'}">${SAY(t)} ${esc(fmtPrice(v, curK(k)))}</text>`; }).join('');
  const path = c.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="tsvg" role="img" aria-label="${esc(k)} 1년 가격과 사자·줄이자 선">${bands}<path d="${path}" class="pxl"/>${lab}<circle cx="${(W - R).toFixed(1)}" cy="${y(c[c.length - 1]).toFixed(1)}" r="4" class="nowdot"/><text x="${(W - R - 6).toFixed(1)}" y="${(y(c[c.length - 1]) - 8).toFixed(1)}" text-anchor="end" class="lt now">지금 ${esc(fmtPrice(c[c.length - 1], curK(k)))}</text></svg>`;
}
/* 1년 가격선 + 트리거 띠(사는 구간 초록·줄이는 구간 빨강) — 자체 SVG, 큰 차트는 누를 때만 lightweight-charts */
async function drawTChart(el, t) {
  let px; try { px = await loadPx(t.target); } catch { el.innerHTML = '<p class="cap">가격 자료 없음</p>'; return; }
  const n = px.close.length, from = Math.max(0, n - 252), c = Array.from(px.close.slice(from)), m = t.measure || {};
  if (m.now) c[c.length - 1] = m.now;
  const lv = m.level, lo = Math.min(...c, lv ?? Infinity, m.lo ?? Infinity), hi = Math.max(...c, lv ?? -Infinity, m.hi ?? -Infinity), pad = (hi - lo) * 0.06 || 1;
  const W = 600, H = 150, y = (v) => H - 8 - ((v - (lo - pad)) / (hi - lo + 2 * pad)) * (H - 16), x = (i) => (i / (c.length - 1)) * W;
  const sd = sideOf(t), col = sd === 'sell' ? 'var(--down-bg)' : 'var(--up-bg)';
  let band = '';
  if (t.cond?.type === 'price_range') band = `<rect x="0" y="${y(m.hi).toFixed(1)}" width="${W}" height="${(y(m.lo) - y(m.hi)).toFixed(1)}" fill="${col}"/>`;
  else if (lv != null) band = zoneUp(t.cond) ? `<rect x="0" y="0" width="${W}" height="${y(lv).toFixed(1)}" fill="${col}"/>` : `<rect x="0" y="${y(lv).toFixed(1)}" width="${W}" height="${(H - y(lv)).toFixed(1)}" fill="${col}"/>`;
  const path = c.map((v, i) => `${i ? 'L' : 'M'}${x(i).toFixed(1)},${y(v).toFixed(1)}`).join('');
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" class="tsvg" role="img" aria-label="1년 가격과 트리거 구간">${band}${lv != null ? `<line x1="0" x2="${W}" y1="${y(lv).toFixed(1)}" y2="${y(lv).toFixed(1)}" class="lvl"/>` : ''}<path d="${path}" class="pxl"/><circle cx="${W}" cy="${y(c[c.length - 1]).toFixed(1)}" r="4" class="nowdot"/></svg><button type="button" class="btn small" data-big="${esc(t.id)}">큰 차트</button>`;
  $('[data-big]', el).onclick = () => bigChart(el, t, px);
}
/* 조건이 닿는 쪽 — 문턱 위(가격 위·이격 이상)인지 아래인지 */
const zoneUp = (c) => c?.type === 'price_above' || (c?.type === 'ma_gap' && /^(>=|>|ge|이상)$/.test(c.op || '>='));
let LWC = null;
function loadLWC() { return LWC || (LWC = new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'https://unpkg.com/lightweight-charts@4.2.0/dist/lightweight-charts.standalone.production.js'; s.onload = () => ok(window.LightweightCharts); s.onerror = () => { LWC = null; no(new Error('차트 못 불러옴')); }; document.head.appendChild(s); })); }
async function bigChart(el, t, px) {
  const box = document.createElement('div'); box.className = 'bigc'; el.appendChild(box);
  $('[data-big]', el).remove();
  try {
    const L = await loadLWC(), m = t.measure || {};
    const ch = L.createChart(box, { height: 300, layout: { background: { color: '#ffffff' }, textColor: '#16201b' }, grid: { vertLines: { visible: false } }, rightPriceScale: { borderVisible: false }, timeScale: { borderVisible: false } });
    const s = ch.addLineSeries({ color: '#1f7a5c', lineWidth: 2 });
    const n = px.close.length, from = Math.max(0, n - 504), data = [];
    for (let i = from; i < n; i++) { const d = new Date(px.day[i] * 864e5); data.push({ time: d.toISOString().slice(0, 10), value: px.close[i] }); }
    s.setData(data);
    const sd = sideOf(t);
    if (m.level != null) s.createPriceLine({ price: m.level, color: sd === 'sell' ? '#b4432f' : '#1f7a5c', lineStyle: 2, title: sd === 'sell' ? '줄이는 구간' : '사는 구간' });
    if (m.lo != null) s.createPriceLine({ price: m.lo, color: '#1f7a5c', lineStyle: 2, title: '구간 아래' });
    if (m.hi != null) s.createPriceLine({ price: m.hi, color: '#1f7a5c', lineStyle: 2, title: '구간 위' });
    ch.timeScale().fitContent();
  } catch (e) { box.innerHTML = `<p class="cap">${esc(e.message)}</p>`; }
}
export function bindActTab(box) {
  $$('[data-go]', box).forEach((a) => a.onclick = (e) => { e.preventDefault(); document.getElementById(`t-${a.dataset.go}`)?.scrollIntoView({ behavior: 'smooth', block: 'start' }); });
  const T = arr(BOOK.data?.triggers).filter(isOpen);
  const draw = (el) => drawTickChart(el, el.dataset.tk, T.filter((t) => t.target === el.dataset.tk));
  const io = 'IntersectionObserver' in window ? new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { io.unobserve(e.target); draw(e.target); } }), { rootMargin: '200px' }) : null;
  $$('[data-tk]', box).forEach((el) => { if (io) io.observe(el); else draw(el); });
  const want = (location.hash.match(/act=([^&]+)/) || [])[1];
  if (want) setTimeout(() => document.getElementById(`t-${decodeURIComponent(want)}`)?.scrollIntoView({ block: 'start' }), 300);
}

/* 지금 값이 새로 오면 추천 탭의 비교(고른 칩·기간 그대로)와 '추천 뒤' 숫자만 고침 */
export function refreshPick(box) {
  const L = CMP();
  const el = $('#cmpBox', box);
  if (el?._redraw && L) el._redraw(L);
  $$('[data-pp]', box).forEach((x) => {
    const it = L && arr(L.items).find((i) => i.id === x.dataset.pp);
    if (it) x.textContent = sgn(itemRet(L, it, 'since').pct);
  });
}
/* 지금 값이 새로 오면(app.js 1분 시계) 행동 요령 탭의 거리·단계·말만 그 자리에서 고침 — 펼친 칸·스크롤 그대로 */
export function refreshAct(box) {
  const T = new Map(arr(BOOK.data?.triggers).map((t) => [String(t.id), t]));
  $$('[data-lh]', box).forEach((el) => { const t = T.get(el.dataset.lh); if (t) el.innerHTML = howTxt(t); });
  $$('[data-lp]', box).forEach((el) => { const t = T.get(el.dataset.lp); if (!t) return; const { st } = stg(t); el.className = `pill stg ${st}`; el.textContent = STAGE_KO[st] || ''; });
  $$('[data-ls]', box).forEach((el) => { const t = T.get(el.dataset.ls); if (!t) return; const { st, d, m } = stg(t); el.className = `sayline ${st}`; el.textContent = sayOf(t, m, st, d); });
  $$('[data-lnow]', box).forEach((el) => { const k = el.dataset.lnow, q = live(k); if (q) el.textContent = `지금 ${fmtPrice(q.p, curK(k))} · ${hm(q.at)}`; });
}

/* ------------------------------------------------------------------ 물어보기 탭 */
const mins = (a, b = Date.now()) => Math.max(0, Math.round((b - new Date(a)) / 6e4));
const tickersIn = (q) => [...new Set((String(q || '').match(/\b[A-Za-z]{2,5}\b/g) || []).map((x) => x.toUpperCase()).filter(hasT))];
export function answerCard(q) {
  const a = q.answer;
  if (!a && q.status === '생각 중' && (q.engine === 'api-2' || mins(q.at) < 10)) { /* 초 단위 시계와 AI마다 진행(app.js가 1초마다 시계만 고침) */
    const SAY = { wait: '보는 중', swap: '보는 중', done: '끝', fail: '답하지 못함' };
    return `<p class="status"><b>${q.mode === 'one' ? '답을 쓰고 있어요' : '의논하고 있어요'}</b> <span class="num" data-askclock="${esc(q.at)}">0:00</span></p><ul class="td-seat">${arr(q.seats).map((x) => `<li><span class="td-tagc">${esc(x.ai || '')}</span><span>${esc(x.lens || '')}</span><span class="td-s${x.s === 'done' ? ' td-ok' : ''}">${x.s === 'swap' && x.own ? `${esc(x.own)} 대신 ` : ''}${SAY[x.s] || ''}</span></li>`).join('')}</ul>${q.via === 'api' && arr(q.seats).length ? `<p class="cap">서버의 ${esc([...new Set(arr(q.seats).map((x) => x.ai))].join(', '))}가 답하고 있어요.</p>` : ''}`;
  }
  if (!a) {
    const n = mins(q.at);
    if (q.note) return `<p class="status"><b>${/한 번 더 물어봐/.test(q.note) ? '답을 만들지 못했어요' : '기다리는 중'}</b></p><p class="td-nt">${esc(q.note)}.</p><p class="cap">물어보신 지 ${n < 60 ? `${n}분` : n < 1440 ? `${Math.floor(n / 60)}시간` : `${Math.floor(n / 1440)}일`} 지났어요. 화면을 닫아도 질문은 그대로 있어요.</p>`;
    return `<p class="status">${n < 20 ? `보낸 지 ${n}분 — 보통 20분 안에 와요` : n < 25 ? `보낸 지 ${n}분 — 조금 늦어지고 있어요` : `보낸 지 ${n}분 — 늦어지고 있어요. 곧 와요`}</p>${q.partial ? `<p class="cap">중간 답</p>${answerBody(q.partial)}` : ''}`;
  }
  return `${answerBody(a)}<p class="cap">${esc(fmtFull(q.answered_at || '').slice(0, 16))}${q.sec ? ` · ${q.sec < 60 ? `${Math.round(q.sec)}초` : `${Math.floor(q.sec / 60)}분 ${Math.round(q.sec % 60)}초`} 걸림` : q.answered_at ? ` · ${mins(q.at, new Date(q.answered_at))}분 걸림` : ''}${a.by ? ` · ${esc(a.by)}` : ''}</p>`;
}
function answerBody(a) {
  const R = arr(a.reasons), T = arr(a.triggers), C = arr(a.council);
  return `<div class="row"><span class="pill big ${VERD(a.conclusion)}">${esc(a.conclusion || '–')}</span>${a.confidence != null ? `<b>확신 ${esc(a.confidence)}</b>` : ''}</div>
    ${a.line ? `<p class="head">${esc(a.line)}</p>` : ''}
    ${R.length ? `<h3>근거</h3><ul class="list">${R.map((r) => `<li>${r.axis ? `<b>${esc(r.axis)}</b> ` : ''}${esc(txt(r.text || r))}</li>`).join('')}</ul>` : ''}
    ${T.length ? `<h3>이 구간이면 이렇게</h3><ul class="list">${T.map((t) => `<li>${esc(txt(t.target || ''))}${t.cond ? ` — ${esc(maNote(condTxt(t.cond), t.target))}` : ''}${t.action ? ` → <b>${esc(txt(t.action))}</b>` : ''}${typeof t === 'string' ? esc(t) : ''}</li>`).join('')}</ul>` : ''}
    ${a.remove ? `<p class="sub"><b>뺄 것</b> ${esc(txt(a.remove))}</p>` : ''}
    ${C.length ? `<details><summary>위원별 의견 ${C.length}</summary><ul class="list">${C.map((c) => `<li><b>${esc([c.model, c.lens].filter(Boolean).join(' — ') || c.seat || '')}</b> ${esc(c.conclusion || c.verdict || '')}${c.confidence != null ? ` · 확신 ${esc(c.confidence)}` : ''}<br><span class="sub">${esc(txt(c.line || c.headline || c.why || ''))}</span></li>`).join('')}</ul></details>` : ''}`;
}
export function askTab(list) {
  const tm = (x) => { const v = new Date(x.at).getTime(); return isNaN(v) ? 0 : v; };
  const L = arr(list).slice().sort((a, b) => tm(b) - tm(a));
  const last = L[0];
  const groups = {};
  for (const q of L.slice(1)) { const ks = tickersIn(q.q); const k = ks[0] || '그 밖'; (groups[k] = groups[k] || []).push(q); }
  return `${last ? `<section class="card pinned"><div class="spread"><h2>가장 최근 질문</h2><span class="cap num">${esc(fmtFull(last.at).slice(0, 16))}</span></div><p class="q">${esc(last.q)}</p>${answerCard(last)}</section>` : '<p class="sub">살까 말까 고민될 때 여기 적어 주세요. 사실 질문은 한 명이, 살까·팔까는 협의체 둘(실적·밸류 / 추세·위험·반론)이 — 보통 2분 안에 답해요.</p>'}
    <form class="askf" id="askF"><textarea name="t" rows="3" maxlength="2000" placeholder="예: 지금 이 종목 더 사도 될까?" aria-label="질문"></textarea><button class="btn gold" type="submit">묻기</button></form>
    ${Object.keys(groups).length ? `<section class="card"><h2>지난 질문</h2>${Object.entries(groups).map(([k, qs]) => `<details class="qgrp"><summary><b>${esc(k === '그 밖' ? k : (assetInfo(k)?.n || k))}</b> <span class="cap">${qs.length}개</span>${k !== '그 밖' ? ` <span class="num" data-pxchg="${esc(k)}" data-at="${esc(qs[qs.length - 1].at)}"></span>` : ''}</summary>${qs.map((q) => `<div class="old"><p class="q">${esc(q.q)} <span class="cap">${esc(fmtFull(q.at).slice(0, 16))}</span></p>${q.answer ? `<p><span class="pill ${VERD(q.answer.conclusion)}">${esc(q.answer.conclusion || '')}</span> ${esc(q.answer.line || '')}</p>${k !== '그 밖' ? `${pickPerf(k)}<div class="row">${chkBtn(k)}</div>` : ''}<details><summary>답 전부</summary>${answerBody(q.answer)}</details>` : '<p class="cap">답 대기</p>'}</div>`).join('')}</details>`).join('')}</section>` : ''}`;
}
export async function fillAskPrices(box) {
  for (const el of $$('[data-pxchg]', box)) {
    try {
      const px = await loadPx(el.dataset.pxchg), d = Math.floor(new Date(el.dataset.at).getTime() / 864e5);
      let i = px.day.length - 1; while (i > 0 && px.day[i] > d) i--;
      const then = px.close[i], now = px.live?.[0] || px.close[px.close.length - 1];
      if (then && now) { const r = now / then - 1; el.className = `num ${dcls(r)}`; el.textContent = `그때 ${fmtPrice(then, curK(el.dataset.pxchg))} → 지금 ${chg(r)}`; }
    } catch { /* 가격 없음 */ }
  }
}
export { fmtMoney };
