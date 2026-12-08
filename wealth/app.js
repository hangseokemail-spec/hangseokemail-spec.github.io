// 석스 자산관리사 (seoks.app/wealth/) — 2026-12-08 석스님 "개인 자산 관리사 앱이 필요해"
// 새 저장소·새 서버 없이 Seok's Stock의 계정 금고(암호화·기기 간 동기화)와 내 자산 엔진을 그대로 쓴다.
// - 보유·계좌: Stock과 같은 'ss.holdings'(Stock 내 자산 탭과 같은 자료) · 날마다 수량 기록 'ss.qtyLog' · 'ss.snapshots'
// - 이 앱 몫: 'ss.wealth'(거래 기록·올린 기록·원칙·축 지정·기준 비중·판단 기록) — 같은 금고에 암호화
// - 시장 쪽: 같은 주소의 공개 자료만 읽음(/core/brief/editions/*, /core/thesis/axes.json·status.json, Stock 시세 DB)
// - Claude: Stock 설정의 API 키(금고 안 ss.priv)로 브라우저에서 직접. 금액은 보내지 않고 비중·수량만.
// Stock 모듈의 export 이름에 기대므로 stock/CLAUDE.md에 '자산관리사가 씀'을 적어 둠.
import { restoreSession, login, logout, currentUser, PERSONAL } from '../stock/js/core/auth.js';
import { settings, saveSettings, store } from '../stock/js/ui/dom.js';
import { loadUniverse, assetInfo, loadPx, searchAssets } from '../stock/js/core/data.js';
import { loadHoldings, saveHoldings, valuate, mergeByKey, dailyBalance, riskCheck, toBacktestAssets, ensureKrAll, matchName, infoOf, refreshFx, fxNow, ACCOUNT_TYPES, typeLabel, uid, priceDates } from '../stock/js/core/holdings.js';
import { fmtMoney, fmtMoneyShort, fmtPct, fmtPp, esc } from '../stock/js/ui/format.js';

const WKEY = 'ss.wealth';
PERSONAL.add(WKEY);
const AXN = { ai: 'AI·빅테크', semi: '반도체', cyber: '사이버보안', other: '그 밖', cash: '현금' };
const AXC = { ai: 'var(--ai)', semi: 'var(--semi)', cyber: 'var(--cyber)', other: 'var(--other)', cash: 'var(--cash)' };
const AX_PROXY = { ai: 'QQQ', semi: 'SOXX', cyber: 'CIBR' };
const DEF_RULES = { single: 20, product: 25, band: 3, axisMin: { semi: 33.3 }, axisMax: {} };
const TABS = ['overview', 'risk', 'direction', 'upload', 'ledger', 'backtest', 'judge'];
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const main = $('#main');
// 휴대폰에서 표를 카드처럼 쌓을 때 칸 이름 붙이기
new MutationObserver(() => { for (const c of document.querySelectorAll('.stack td:not([data-l])')) { let i = 0, p = c; while ((p = p.previousElementSibling)) i += p.colSpan; c.dataset.l = c.closest('table').rows[0].cells[i]?.textContent || ''; } }).observe(main, { childList: true, subtree: true });
const CAL_KO = { fomc_next: 'FOMC', cpi_mom_next: 'CPI', ppi_next: 'PPI', nfp_next: '고용', pce_next: 'PCE' };

let H = null, W = null, AXES = null, BRIEF = null, THESIS = null, draft = null, tab = 'overview';
const pct = (x, d = 1) => fmtPct(x, d);
const won = (x) => `<span class="money num">${esc(fmtMoneyShort(x, 'KRW'))}</span>`;
const wonExact = (x) => `<span class="money num">${esc(fmtMoney(x, 'KRW'))}</span>`;
const dcls = (x) => (x > 0 ? 'up' : x < 0 ? 'down' : '');
const today = () => { const d = new Date(); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
function toast(msg) { const t = $('#toast'); t.textContent = msg; t.classList.add('on'); clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove('on'), 2600); }

// ------------------------------------------------------------------ 이 앱 몫 저장
function loadW() {
  const w = store(WKEY) || {};
  return { v: 1, tx: [], uploads: [], judgments: [], axisMap: {}, base: null, ...w, rules: { ...DEF_RULES, ...(w.rules || {}), axisMin: { ...DEF_RULES.axisMin, ...(w.rules?.axisMin || {}) }, axisMax: { ...(w.rules?.axisMax || {}) } } };
}
const saveW = () => store(WKEY, W);
function snapshot() {
  const all = valuate(H, {});
  if (!all.rows.length) return;
  const snaps = store('ss.snapshots') || [];
  const byOwner = {}, byAccount = {};
  for (const r of all.rows) { const a = H.accounts.find((x) => x.id === r.account); byOwner[a?.owner || '나'] = (byOwner[a?.owner || '나'] || 0) + r.value; byAccount[r.account] = (byAccount[r.account] || 0) + r.value; }
  const snap = { date: today(), total: Math.round(all.total), byOwner, byAccount, weights: mergeByKey(all.rows).slice(0, 30).map((r) => [r.key, +r.weight.toFixed(4)]) };
  const i = snaps.findIndex((s) => s.date === snap.date);
  if (i >= 0) snaps[i] = snap; else snaps.push(snap);
  store('ss.snapshots', snaps.slice(-1500));
}
function commit(msg) { saveHoldings(H); snapshot(); saveW(); if (msg) toast(msg); }

// ------------------------------------------------------------------ 축
function axisOf(key, name = '') {
  if (W.axisMap[key]) return W.axisMap[key];
  if (String(key).startsWith('CASH_')) return 'cash';
  for (const ax of ['semi', 'cyber', 'ai']) if (AXES?.[ax]?.watch?.includes(key)) return ax;
  const it = infoOf(key) || {}, g = it.g || '', n = `${it.n || ''} ${name}`;
  if (g === '반도체' || /반도체|semiconductor/i.test(n)) return 'semi';
  if (g === '사이버보안' || /보안|사이버|cyber|security/i.test(n)) return 'cyber';
  if (g === '빅테크' || /인공지능|빅테크|나스닥100|테크TOP|\bAI\b/i.test(n)) return 'ai';
  return 'other';
}
function view() {
  const v = valuate(H, {});
  const rows = mergeByKey(v.rows).filter((r) => r.value > 0).map((r) => ({ ...r, axis: axisOf(r.key, r.name) }));
  const ax = {};
  for (const r of rows) ax[r.axis] = (ax[r.axis] || 0) + r.weight;
  return { v, rows, ax };
}
function ruleChecks({ rows, ax }) {
  const R = W.rules, out = [];
  for (const r of rows) {
    if (r.isCash) continue;
    const cap = (r.exp?.cls === '개별주' ? R.single : R.product) / 100;
    if (r.weight > cap + 1e-9) out.push({ level: 'warn', text: `${r.name} ${pct(r.weight)} — ${r.exp?.cls === '개별주' ? '개별주' : '상품'} 상한 ${cap * 100}%를 넘음` });
  }
  for (const [a, m] of Object.entries(R.axisMin || {})) {
    const w = ax[a] || 0;
    if (m && w * 100 < m - 0.05) out.push({ level: 'warn', text: `${AXN[a]} ${pct(w)} — 원칙 ${m}% 이상보다 ${(m - w * 100).toFixed(1)}%p 낮음` });
  }
  for (const [a, m] of Object.entries(R.axisMax || {})) {
    const w = ax[a] || 0;
    if (m && w * 100 > m + 0.05) out.push({ level: 'warn', text: `${AXN[a]} ${pct(w)} — 원칙 ${m}% 이하보다 ${(w * 100 - m).toFixed(1)}%p 높음` });
  }
  if (W.base?.weights) {
    const base = new Map(W.base.weights);
    for (const r of rows) {
      if (r.isCash) continue;
      const b = base.get(r.key);
      if (b == null) continue;
      const d = (r.weight - b) * 100;
      if (Math.abs(d) > R.band) out.push({ level: 'info', text: `${r.name} 기준 비중 ${(b * 100).toFixed(1)}% → 지금 ${pct(r.weight)} (${d > 0 ? '+' : '−'}${Math.abs(d).toFixed(1)}%p, 허용 ±${R.band}%p 밖)` });
    }
  }
  const cash = ax.cash || 0;
  if (cash > 0.03) out.push({ level: 'info', text: `현금 ${pct(cash)} — 늘 주식 100% 원칙이면 넣을 자리 확인` });
  return out;
}

// ------------------------------------------------------------------ 그림
function donut(ax, size = 180) {
  const keys = ['ai', 'semi', 'cyber', 'other', 'cash'].filter((k) => ax[k] > 0.0005);
  const R = 70, C = 2 * Math.PI * R;
  let off = 0;
  const segs = keys.map((k) => { const len = ax[k] * C; const s = `<circle r="${R}" cx="90" cy="90" fill="none" stroke="${AXC[k]}" stroke-width="26" stroke-dasharray="${len.toFixed(2)} ${(C - len).toFixed(2)}" stroke-dashoffset="${(-off).toFixed(2)}" transform="rotate(-90 90 90)"/>`; off += len; return s; }).join('');
  return `<svg viewBox="0 0 180 180" width="${size}" height="${size}" role="img" aria-label="축별 비중"><circle r="${R}" cx="90" cy="90" fill="none" stroke="var(--line)" stroke-width="26"/>${segs}</svg>`;
}
function axisLegend(ax) {
  return `<div class="bars">${['ai', 'semi', 'cyber', 'other', 'cash'].filter((k) => ax[k] > 0.0005).map((k) => `<div class="bar"><span class="name"><span class="dot" style="background:${AXC[k]}"></span> ${AXN[k]}</span><span class="track"><i style="width:${(ax[k] * 100).toFixed(1)}%;background:${AXC[k]}"></i></span><b class="num">${pct(ax[k])}</b></div>`).join('')}</div>`;
}
function lineChart(box, pts, { fmt = (v) => v, compare = null } = {}) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  box.innerHTML = ''; box.appendChild(svg);
  const draw = () => {
    const Wd = box.clientWidth, Ht = box.clientHeight, pad = { l: 8, r: 64, t: 12, b: 26 };
    if (!pts.length || Wd < 50) { svg.innerHTML = ''; return; }
    const t0 = pts[0].t, t1 = pts[pts.length - 1].t || t0 + 1;
    const vs = pts.map((p) => p.v).concat(compare ? compare.map((p) => p.v) : []);
    let lo = Math.min(...vs), hi = Math.max(...vs); if (hi === lo) { hi += 1; lo -= 1; }
    const m = (hi - lo) * 0.08; lo -= m; hi += m;
    const X = (t) => pad.l + (t - t0) / (t1 - t0 || 1) * (Wd - pad.l - pad.r), Y = (v) => pad.t + (hi - v) / (hi - lo) * (Ht - pad.t - pad.b);
    const path = (arr) => arr.map((p, i) => `${i ? 'L' : 'M'}${X(p.t).toFixed(1)},${Y(p.v).toFixed(1)}`).join('');
    const est = pts.filter((p) => p.est), real = pts.filter((p) => !p.est);
    const grid = [0, 0.5, 1].map((f) => { const v = lo + (hi - lo) * (1 - f) ; const y = Y(v); return `<line x1="${pad.l}" x2="${Wd - pad.r}" y1="${y}" y2="${y}" stroke="var(--line)"/><text x="${Wd - pad.r + 6}" y="${y + 4}" font-size="11" fill="var(--sub)" class="money">${esc(fmt(v))}</text>`; }).join('');
    const d = (t) => { const x = new Date(t); return `${x.getMonth() + 1}/${x.getDate()}`; };
    const ticks = Wd < 520 ? [t0, t1] : [t0, t0 + (t1 - t0) / 2, t1];
    const tx = ticks.map((t) => `<text x="${X(t)}" y="${Ht - 6}" font-size="11" fill="var(--sub)" text-anchor="${t === t0 ? 'start' : t === t1 ? 'end' : 'middle'}">${d(t)}</text>`).join('');
    const last = pts[pts.length - 1];
    svg.setAttribute('viewBox', `0 0 ${Wd} ${Ht}`);
    svg.innerHTML = `${grid}${tx}${compare ? `<path d="${path(compare)}" fill="none" stroke="var(--sub)" stroke-width="1.2" stroke-dasharray="3 3"/>` : ''}${est.length > 1 ? `<path d="${path(est)}" fill="none" stroke="var(--gold)" stroke-width="2" stroke-dasharray="5 4" opacity=".7"/>` : ''}${real.length > 1 ? `<path d="${path(real)}" fill="none" stroke="var(--gold)" stroke-width="2.4"/>` : ''}<circle cx="${X(last.t)}" cy="${Y(last.v)}" r="4" fill="var(--gold)"/>`;
  };
  draw();
  const ro = new ResizeObserver(draw); ro.observe(box);
}

// ------------------------------------------------------------------ 한눈에
async function renderOverview() {
  const V = view(), { v, rows, ax } = V;
  if (!rows.length) { main.innerHTML = emptyState(); bindEmpty(); return; }
  const pd = priceDates(v.rows), checks = ruleChecks(V), fx = v.fx;
  const accs = H.accounts.map((a) => ({ a, val: v.rows.filter((r) => r.account === a.id).reduce((t, r) => t + r.value, 0) })).filter((x) => x.val > 0);
  main.innerHTML = `
  <section class="hero">
    <div><div class="sub">전체 자산 · 시세 미국 ${esc(pd.us || '–')} · 국내 ${esc(pd.kr || '–')} · 환율 ${fx.now.toFixed(1)}원</div>
      <div class="big">${won(v.total)}</div>
      <div class="sub num"><span class="money">${esc(fmtMoney(v.total / fx.now, 'USD'))}</span> · 원화 자산 ${pct(v.byCur.KRW / v.total)} · 달러 자산 ${pct(v.byCur.USDinKRW / v.total)}</div></div>
    <div class="stats">
      <div><span class="sub">오늘</span><b class="num ${dcls(v.day)}">${pct(v.dayPct, 2)}</b><span class="sub money">${esc(fmtMoneyShort(v.day, 'KRW', true))}</span></div>
      <div><span class="sub">평가 손익</span><b class="num ${dcls(v.pl)}">${v.plPct == null ? '–' : pct(v.plPct)}</b><span class="sub">${v.plCoverage.noAvg ? `평균단가 모름 ${v.plCoverage.noAvg}종목 뺌` : '전 종목'}</span></div>
      <div><span class="sub">종목</span><b class="num">${rows.filter((r) => !r.isCash).length}</b><span class="sub">계좌 ${accs.length}</span></div>
    </div>
  </section>
  <div class="grid two">
    <section class="card"><div class="spread"><h2>축별로 보면</h2><span class="cap">축 지정은 ‘기록’ 탭에서 바꿈</span></div>
      <div class="donut-wrap">${donut(ax)}${axisLegend(ax)}</div></section>
    <section class="card"><h2>원칙 점검</h2>${checks.length ? `<ul class="list">${checks.map((c) => `<li class="${c.level === 'warn' ? 'hit' : ''}">${c.level === 'warn' ? '<span class="pill warn">어긋남</span> ' : '<span class="pill">살펴볼 것</span> '}${esc(c.text)}</li>`).join('')}</ul>` : '<p><span class="pill ok">지킴</span> 상한·축 비율·기준 비중 모두 원칙 안에 있어요.</p>'}
      <p class="cap">원칙: 개별주 ${W.rules.single}% · 상품 ${W.rules.product}% 상한 · 기준 비중 ±${W.rules.band}%p${Object.entries(W.rules.axisMin).filter(([, m]) => m).map(([a, m]) => ` · ${AXN[a]} ${m}% 이상`).join('')}${W.base ? ` · 기준 비중 ${esc(W.base.date)}` : ' · 기준 비중 없음(기록 탭에서 저장)'}</p></section>
  </div>
  <section class="card" style="margin-top:16px"><div class="spread"><h2>자산 추이</h2><div class="row" id="rangeBtns">${[['1m', '1개월'], ['3m', '3개월'], ['1y', '1년'], ['all', '전체']].map(([k, l]) => `<button class="btn small" data-r="${k}" aria-pressed="${k === '3m'}">${l}</button>`).join('')}</div></div>
    <div class="fig" id="trend"></div><p class="cap" id="trendCap">불러오는 중…</p></section>
  <section class="card" style="margin-top:16px"><h2>종목별</h2><div class="scroll"><table class="stack"><thead><tr><th>종목</th><th>축</th><th class="r">비중</th><th class="r">평가액</th><th class="r">오늘</th><th class="r">손익</th></tr></thead><tbody>
    ${rows.map((r) => `<tr><td>${esc(r.name)} <span class="cap">${esc(r.isCash ? '' : r.key)}</span></td><td><span class="dot" style="background:${AXC[r.axis]}"></span> ${AXN[r.axis]}</td><td class="r num">${pct(r.weight)}</td><td class="r">${won(r.value)}</td><td class="r num ${dcls(r.dayPct)}">${r.isCash ? '' : pct(r.dayPct, 2)}</td><td class="r num ${dcls(r.pl)}">${r.cost != null && !r.isCash && r.cost ? pct(r.value / r.cost - 1) : ''}</td></tr>`).join('')}
  </tbody></table></div></section>
  <section class="card" style="margin-top:16px"><h2>계좌별</h2><div class="bars">${accs.map(({ a, val }) => `<div class="bar"><span class="name">${esc(a.name || typeLabel(a.type))}</span><span class="track"><i style="width:${(val / v.total * 100).toFixed(1)}%;background:var(--band)"></i></span><b>${won(val)}</b></div>`).join('')}</div></section>`;
  let range = '3m', bal = null;
  const drawTrend = () => {
    if (!bal) return;
    const days = { '1m': 31, '3m': 92, '1y': 366, all: 1e6 }[range];
    const from = Date.now() - days * 864e5;
    const pts = bal.rows.filter((r) => Date.parse(r.date) >= from).map((r) => ({ t: Date.parse(r.date), v: r.total, est: r.est }));
    lineChart($('#trend'), pts, { fmt: (x) => fmtMoneyShort(x, 'KRW') });
    const first = pts[0], last = pts[pts.length - 1];
    $('#trendCap').innerHTML = pts.length > 1 ? `기간 변화 <b class="num ${dcls(last.v - first.v)}">${pct(last.v / first.v - 1)}</b> · 점선은 첫 수량 기록(${esc(bal.firstLog || '')}) 전이라 지금 수량을 거꾸로 적용한 어림이에요. 입출금도 섞여 있어요.` : '기록이 쌓이면 선이 그려져요.';
  };
  $$('#rangeBtns button').forEach((b) => b.onclick = () => { range = b.dataset.r; $$('#rangeBtns button').forEach((x) => x.setAttribute('aria-pressed', x === b)); drawTrend(); });
  try { bal = await dailyBalance(H, { back: 365 }); drawTrend(); } catch (e) { $('#trendCap').textContent = `추이를 못 그렸어요: ${e.message}`; }
}
function emptyState() {
  return `<section class="hero"><div><div class="sub">아직 보유가 없어요</div><div class="big">첫 자료를 올려 주세요</div><p class="sub">계좌 화면 캡처, 거래내역 엑셀·CSV, 체결 문자 아무거나 괜찮아요. Seok's Stock ‘내 자산’에 넣어 둔 것이 있으면 여기에도 그대로 보여요.</p></div><div class="row"><button class="btn gold" data-go="upload">올리기로</button><button class="btn" data-go="ledger" style="background:transparent;color:inherit">직접 입력</button></div></section>`;
}
function bindEmpty() { $$('[data-go]').forEach((b) => b.onclick = () => go(b.dataset.go)); }

// ------------------------------------------------------------------ 위험
async function renderRisk() {
  const V = view(), { v, rows, ax } = V;
  if (!rows.length) { main.innerHTML = emptyState(); bindEmpty(); return; }
  const top = rows.filter((r) => !r.isCash).slice(0, 3);
  main.innerHTML = `<h1>위험 — 떨어질 때 어디가 같이 빠지나</h1><p class="sub">지금 비중 그대로 계산해요. 기계적 손절 신호가 아니라, 움직이기 전에 같이 보는 숫자예요.</p>
  <div class="grid half" style="margin-top:14px">
    <section class="card"><h2>한 축이 흔들리면</h2><table><thead><tr><th>가정</th><th class="r">내 포트</th><th class="r">금액</th></tr></thead><tbody>
      ${['ai', 'semi', 'cyber'].filter((a) => ax[a]).map((a) => `<tr><td>${AXN[a]} −20%</td><td class="r num down">${pct(-0.2 * ax[a])}</td><td class="r">${won(-0.2 * ax[a] * v.total)}</td></tr>`).join('')}
      ${top.map((r) => `<tr><td>${esc(r.name)} −30%</td><td class="r num down">${pct(-0.3 * r.weight)}</td><td class="r">${won(-0.3 * r.weight * v.total)}</td></tr>`).join('')}
      <tr><td>원/달러 −10%</td><td class="r num down">${pct(-0.1 * v.byCur.USDinKRW / v.total)}</td><td class="r">${won(-0.1 * v.byCur.USDinKRW)}</td></tr>
    </tbody></table><p class="cap">축 안 종목이 함께 움직인다고 본 단순 계산이에요.</p></section>
    <section class="card" id="riskNums"><h2>집중도와 과거 위기</h2><p class="cap">계산 중… (시세를 받아 3년 상관·위기 구간을 다시 계산해요)</p></section>
  </div>
  <section class="card" style="margin-top:16px" id="riskCards"><h2>짚어 볼 것</h2><p class="cap">계산 중…</p></section>`;
  try {
    const cfg = { ...settings(), capSingle: W.rules.single, capProduct: W.rules.product };
    const rc = await riskCheck(v, cfg);
    $('#riskNums').innerHTML = `<h2>집중도와 과거 위기</h2>
      <div class="row" style="gap:14px;margin-bottom:10px"><div><span class="cap">실제로는</span><br><b class="num">${rc.effN.toFixed(1)}종목</b>처럼 움직임</div><div><span class="cap">상위 3개</span><br><b class="num">${pct(rc.top3)}</b></div><div><span class="cap">평균 상관(3년)</span><br><b class="num">${rc.avgCorr == null ? '–' : rc.avgCorr.toFixed(2)}</b></div><div><span class="cap">달러 노출</span><br><b class="num">${pct(rc.usd)}</b></div></div>
      <table><thead><tr><th>과거 위기 구간</th><th class="r">지금 비중이면</th></tr></thead><tbody>${rc.stress.map((s) => `<tr><td>${esc(s.name)} <span class="cap">${esc(s.from)}~${esc(s.to)}</span>${s.proxies?.length ? `<br><span class="cap">대용: ${esc(s.proxies.join(', '))}</span>` : ''}</td><td class="r num ${dcls(s.ret)}">${s.ret == null ? '–' : pct(s.ret)}${s.covered < 0.999 && s.ret != null ? `<br><span class="cap">비중 ${pct(s.covered, 0)}만 계산</span>` : ''}</td></tr>`).join('')}</tbody></table>
      <p class="cap">상장 전 종목은 계산에서 빠지거나 대용 지수로 바꿔요. 원화 기준(환율 변화 포함).</p>`;
    // Stock 점검 카드 중 '작은 비중 분산 편입' 대안(R8)·'상위 3개 줄이기' 대안은 석스님 원칙(세 축 집중, 작은 분산 거절 12/2)과 달라 사실만 보여 줌
    const cards = rc.cards.map((c) => `<li class="${c.level === 'warning' ? 'hit' : ''}"><b>${esc(c.title)}</b><br><span class="sub">${esc(c.why || '')}</span>${c.altLabel && !['R2', 'R8'].includes(c.id) ? `<br><span class="cap">대안: ${esc(c.altLabel)}</span>` : ''}</li>`);
    $('#riskCards').innerHTML = `<h2>짚어 볼 것</h2>${cards.length ? `<ul class="list">${cards.join('')}</ul>` : '<p class="sub">크게 짚을 것이 없어요.</p>'}<p class="cap">분산 편입 같은 일반 대안은 세 축 집중 원칙과 맞지 않아 숫자만 보여 줘요.</p>`;
  } catch (e) { $('#riskNums').innerHTML = `<h2>집중도와 과거 위기</h2><p class="note warn">계산하지 못했어요: ${esc(e.message)}</p>`; $('#riskCards').remove(); }
}

// ------------------------------------------------------------------ 방향(브리프·논리 카드·축 가격)
const subN = (s, nums) => String(s || '').replace(/\{\{(n\d+)\}\}/g, (_, k) => nums?.[k]?.d ?? '');
async function loadBrief() {
  if (BRIEF) return BRIEF;
  const idx = await (await fetch('/core/brief/editions/index.json', { cache: 'no-cache' })).json();
  const ed = idx.editions?.[0]?.edition;
  if (!ed) throw new Error('브리프 호가 없음');
  BRIEF = await (await fetch(`/core/brief/editions/${ed}.json`, { cache: 'no-cache' })).json();
  return BRIEF;
}
async function loadThesis() { if (THESIS) return THESIS; try { THESIS = await (await fetch('/core/thesis/status.json', { cache: 'no-cache' })).json(); } catch { THESIS = { axes: {} }; } return THESIS; }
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
async function renderDirection() {
  main.innerHTML = '<p class="loading">오늘 브리프와 논리 카드를 읽는 중…</p>';
  const V = view(), { rows, ax } = V;
  let B = null; try { B = await loadBrief(); } catch (e) { /* 아래에서 알림 */ }
  const T = await loadThesis();
  const trends = Object.fromEntries(await Promise.all(['ai', 'semi', 'cyber'].map(async (a) => [a, await axisTrend(a)])));
  const mine = new Set(rows.map((r) => r.key)), names = rows.filter((r) => !r.isCash).map((r) => ({ key: r.key, n: (infoOf(r.key)?.n || r.name || '').replace(/\s*\(.*$/, '') }));
  const nums = B?.nums || {};
  const hitsOf = (txt) => names.filter((x) => (x.key.length > 1 && new RegExp(`\\b${x.key}\\b`).test(txt)) || (x.n.length >= 2 && txt.includes(x.n))).map((x) => x.key);
  const hot = (B?.front?.hot || []).map((h) => { const txt = subN([h.title, ...(h.fact || []), h.meaning].join(' '), nums); return { ...h, hits: hitsOf(txt), mineAx: (h.axis || []).filter((a) => ax[a]) }; })
    .sort((a, b) => (b.hits.length * 2 + b.mineAx.length) - (a.hits.length * 2 + a.mineAx.length) || a.rank - b.rank);
  const cal = Object.entries(B?.front?.cal_look || {});
  const axWord = (a) => `<span class="ax-${a}">${AXN[a]}</span>`;
  const stat = (s) => (s === '닿음' ? '<span class="pill warn">닿음</span>' : s === '근처' ? '<span class="pill warn" style="opacity:.8">근처</span>' : s === '멀음' ? '<span class="pill ok">멀음</span>' : `<span class="pill">${esc(s || '–')}</span>`);
  main.innerHTML = `
  ${B ? `<section class="card"><div class="spread"><span class="cap">석스 브리프 ${esc(B.edition)} · ${esc(B.asof)} 장 기준${B.state === 'revised' ? ' · 수정판' : ''}</span><a class="cap" href="/brief/">브리프 원문</a></div>
    <h1 style="margin-top:6px">${esc(B.brief?.regime?.name || '')}</h1><p class="regime">${esc(subN(B.brief?.regime?.why, nums))}</p>
    <div class="grid half" style="margin-top:12px">${(B.brief?.seats || []).map((s) => `<div><span class="cap">${s.seat === 'A' ? '거시·돈' : s.seat === 'B' ? '세 축' : '1면 밖 변방'} · 확신 ${s.conf}</span><p style="margin:4px 0 0">${esc(subN(s.line, nums))}</p></div>`).join('')}</div></section>` : '<p class="note warn">오늘 브리프를 읽지 못했어요. 브리프 발행(화~토 08:30) 뒤 다시 열어 보세요.</p>'}
  <section class="card" style="margin-top:16px"><h2>내 축과 시장 축을 겹쳐 보면</h2><div class="scroll"><table class="stack"><thead><tr><th>축</th><th class="r">내 비중</th><th>논리 카드(깨짐 조건)</th><th>축 가격(대표 ETF)</th></tr></thead><tbody>
    ${['ai', 'semi', 'cyber'].map((a) => { const t = T.axes?.[a], tr = trends[a]; return `<tr><td>${axWord(a)}<br><span class="cap">${esc(t?.thesis || AXES?.[a]?.thesis || '')}</span></td><td class="r num"><b>${pct(ax[a] || 0)}</b>${W.rules.axisMin?.[a] ? `<br><span class="cap">원칙 ${W.rules.axisMin[a]}% 이상</span>` : ''}</td>
      <td>${t ? t.indicators.map((i) => `<div>${stat(i.status)} <span class="sub">${esc(i.name)}</span></div>`).join('') + `<span class="cap">카드 기준 ${esc((t.made || '').slice(5, 10).replace('-', '/'))}</span>` : '<span class="cap">카드 없음</span>'}</td>
      <td>${tr ? `<span class="num">${esc(tr.key)} 1개월 <b class="${dcls(tr.m1)}">${pct(tr.m1)}</b> · 3개월 <b class="${dcls(tr.m3)}">${pct(tr.m3)}</b></span><br><span class="cap">150일선 ${tr.vsMa >= 0 ? '위' : '아래'} ${pct(Math.abs(tr.vsMa))}${tr.weeksBelow ? ` · ${tr.weeksBelow}주째 아래` : ''}</span>${tr.weeksBelow >= 10 ? '<br><span class="pill warn">논리 점검 요청 — 10주 넘게 150일선 아래</span>' : ''}` : '<span class="cap">시세 없음</span>'}</td></tr>`; }).join('')}
  </tbody></table></div><p class="cap">가격은 깨짐 조건이 아니에요. 대표 ETF가 150일선 아래로 10주 넘게 머물면 ‘논리 점검 요청’만 띄워요(논리 카드 규칙).</p></section>
  ${B ? `<section class="card" style="margin-top:16px"><h2>오늘 내 포트에 닿는 기사</h2><ul class="list">${hot.slice(0, 6).map((h) => `<li class="${h.hits.length ? 'hit' : h.mineAx[0] || ''}"><b>${esc(h.title)}</b> ${h.hits.map((k) => `<span class="pill warn">${esc(k)}</span>`).join(' ')} ${(h.axis || []).map((a) => `<span class="cap">${AXN[a] || a}</span>`).join(' · ')}${h.off_axis ? '<span class="cap">축 밖</span>' : ''}<br><span class="sub">${esc(subN(h.meaning, nums)).slice(0, 260)}${String(h.meaning || '').length > 260 ? '…' : ''}</span>${h.wrong_if ? `<details><summary>이 해석이 틀리는 조건</summary><p class="sub">${esc(subN(h.wrong_if, nums))}</p></details>` : ''}</li>`).join('')}</ul></section>
  <div class="grid half" style="margin-top:16px">
    <section class="card"><h2>신호와 소음</h2><h3>신호</h3><ul class="list">${(B.brief?.signals || []).map((s) => `<li><b>${esc(subN(s.what, nums))}</b><br><span class="sub">${esc(subN(s.why, nums))}</span></li>`).join('')}</ul><h3 style="margin-top:12px">소음</h3><ul class="list">${(B.brief?.noise || []).map((s) => `<li><b>${esc(subN(s.what, nums))}</b><br><span class="sub">${esc(subN(s.why, nums))}</span></li>`).join('')}</ul></section>
    <section class="card"><h2>조건판 — 이렇게 되면</h2><ul class="list">${(B.brief?.ifthen || []).map((c) => `<li><span class="pill">${c.kind === 'falsify' ? '해석이 틀림' : '지켜볼 것'}</span> <b>${esc(c.if)}</b> <span class="cap">~${esc((c.by || '').slice(5).replace('-', '/'))}</span><br><span class="sub">${esc(c.then)}</span></li>`).join('')}</ul>
      <h3 style="margin-top:14px">7일 일정</h3><ul class="list">${cal.map(([k, t]) => `<li class="${mine.has(k) ? 'hit' : ''}"><b>${esc(CAL_KO[k] || k.replace(/_next$/, '').toUpperCase())}</b>${mine.has(k) ? ' <span class="pill warn">보유</span>' : ''} <span class="sub">${esc(t)}</span></li>`).join('')}</ul></section>
  </div>
  <section class="card" style="margin-top:16px"><h2>가장 센 반론</h2><p>${esc(subN(B.front?.contra?.text || '', nums))}</p>${B.front?.debate ? `<details><summary>오늘의 논쟁 — ${esc(B.front.debate.q)}</summary><ul class="list">${B.front.debate.sides.map((s) => `<li><b>${esc(s.who)}</b><br><span class="sub">${esc(s.claim)}</span></li>`).join('')}</ul></details>` : ''}</section>` : ''}`;
}

// ------------------------------------------------------------------ Claude(Stock 설정의 키)
async function claude({ system, content, maxTokens = 3000, use = 'parse' }) {
  const s = settings();
  if (!s.apiKey) throw new Error('Claude API 키가 없어요');
  const model = s.models?.[use] || s.model || 'claude-sonnet-5-5';
  const r = await fetch('https://api.anthropic.com/v1/messages', {
    method: 'POST',
    headers: { 'x-api-key': s.apiKey, 'anthropic-version': '2023-06-01', 'content-type': 'application/json', 'anthropic-dangerous-direct-browser-access': 'true' },
    body: JSON.stringify({ model, max_tokens: maxTokens, system: [{ type: 'text', text: system, cache_control: { type: 'ephemeral' } }], messages: [{ role: 'user', content }] }),
  });
  if (!r.ok) { const t = await r.text().catch(() => ''); throw new Error(r.status === 401 ? 'API 키가 맞지 않아요' : `API 오류 ${r.status} ${t.slice(0, 120)}`); }
  const j = await r.json();
  const txt = (j.content || []).map((c) => c.text || '').join('');
  const m = txt.match(/```(?:json)?\s*([\s\S]*?)```/) || [null, txt];
  const i = m[1].indexOf('{'), k = m[1].lastIndexOf('}');
  return { out: JSON.parse(m[1].slice(i, k + 1)), model };
}
const READ_SYS = `너는 한국 증권사 앱 화면·체결 문자·카카오톡 알림·거래내역 표를 읽어 계좌 보유와 거래를 JSON으로 바꾼다. JSON 하나만 출력한다.
스키마: {"kind":"holdings"|"trades"|"both"|"none","account":{"broker":문자열|null,"name":"계좌 별칭(화면에 보이면)"|null,"currency":"KRW"|"USD"|null},"asof":"YYYY-MM-DD"|null,"total":총자산 숫자|null,
"holdings":[{"name":"종목명","ticker":"미국은 티커, 국내는 6자리 코드, 모르면 null","quantity":숫자|null,"avgPrice":숫자|null,"price":숫자|null,"value":평가금액|null,"weightPct":비중%|null,"currency":"KRW"|"USD"|null}],
"cash":[{"currency":"KRW"|"USD","amount":숫자|null,"weightPct":숫자|null}],
"trades":[{"date":"YYYY-MM-DD","side":"buy"|"sell"|"dividend"|"deposit"|"withdraw"|"fx"|"fee","name":"종목명"|null,"ticker":문자열|null,"quantity":숫자|null,"price":숫자|null,"amount":숫자|null,"fee":숫자|null,"currency":"KRW"|"USD"|null}],
"notes":"확실하지 않았던 것 한 줄"|null,"confidence":0~1}
규칙: 숫자는 쉼표·통화 기호 없이. 보유 표(지금 들고 있는 것)는 holdings, 체결·입출금·배당 기록은 trades. 비중만 보이면 weightPct만. 예수금·현금·KRW·USD 줄은 cash. 연도가 안 보이면 오늘 날짜의 연도(미래가 되면 한 해 전). 계좌번호·주민번호·이름 같은 개인정보는 절대 출력하지 않는다. 같은 내용이 여러 장에 겹치면 한 번만. 확실하지 않은 값은 null로 두고 confidence를 낮춘다.`;

// ------------------------------------------------------------------ 올리기
const num = (s) => { if (s == null) return null; if (typeof s === 'number') return s; let t = String(s).trim(); const neg = /^\(.*\)$/.test(t) || /^[-−]/.test(t); t = t.replace(/[^\d.]/g, ''); if (!t) return null; const v = parseFloat(t); return isFinite(v) ? (neg ? -v : v) : null; };
function normDate(s) {
  if (!s) return null; if (typeof s === 'number' && s > 30000 && s < 80000) { const d = new Date(Math.round((s - 25569) * 864e5)); return d.toISOString().slice(0, 10); }
  const t = String(s).trim(); let m;
  if ((m = t.match(/(20\d\d)[.\-/년\s]*(\d{1,2})[.\-/월\s]*(\d{1,2})/))) return `${m[1]}-${m[2].padStart(2, '0')}-${m[3].padStart(2, '0')}`;
  if ((m = t.match(/^(20\d\d)(\d\d)(\d\d)/))) return `${m[1]}-${m[2]}-${m[3]}`;
  if ((m = t.match(/(\d{1,2})\/(\d{1,2})\/(20\d\d)/))) return `${m[3]}-${m[1].padStart(2, '0')}-${m[2].padStart(2, '0')}`;
  return null;
}
const SIDE = [[/매수|buy|입고|bought/i, 'buy'], [/매도|sell|출고|sold/i, 'sell'], [/배당|분배|dividend/i, 'dividend'], [/입금|deposit|이체입금/i, 'deposit'], [/출금|withdraw|이체출금/i, 'withdraw'], [/환전|fx/i, 'fx'], [/수수료|fee/i, 'fee']];
const sideOf = (s) => (SIDE.find(([re]) => re.test(String(s || ''))) || [])[1] || null;
const HEAD = { date: /일자|날짜|거래일|체결일|결제일|date/i, side: /구분|매매|거래종류|거래유형|적요|종류|type|side|action/i, name: /종목명|상품명|종목|name|description/i, code: /종목코드|코드|티커|symbol|ticker/i, qty: /수량|주수|quantity|qty|shares/i, price: /단가|체결가|가격|price/i, amount: /거래금액|정산금액|체결금액|금액|amount/i, fee: /수수료|fee|commission/i, cur: /통화|currency/i, avg: /평균|매입가|avg/i, value: /평가금액|평가액|market value/i };
function mapTable(rows) {
  for (let h = 0; h < Math.min(rows.length, 15); h++) {
    const hdr = rows[h].map((c) => String(c ?? '').trim());
    const col = {};
    for (const [k, re] of Object.entries(HEAD)) { const i = hdr.findIndex((c, j) => re.test(c) && !Object.values(col).includes(j)); if (i >= 0) col[k] = i; }
    if (col.code != null && col.name == null) col.name = col.code;
    const body = rows.slice(h + 1).filter((r) => r.some((c) => String(c ?? '').trim()));
    const g = (r, k) => (col[k] == null ? null : r[col[k]]);
    if (col.date != null && col.side != null && (col.name != null) && (col.qty != null || col.amount != null)) {
      const trades = body.map((r) => ({ date: normDate(g(r, 'date')), side: sideOf(g(r, 'side')), name: String(g(r, 'name') ?? '').trim() || null, ticker: col.code != null ? String(g(r, 'code') ?? '').trim() || null : null, quantity: Math.abs(num(g(r, 'qty')) || 0) || null, price: num(g(r, 'price')), amount: num(g(r, 'amount')) == null ? null : Math.abs(num(g(r, 'amount'))), fee: num(g(r, 'fee')), currency: /USD|\$|달러/i.test(String(g(r, 'cur') ?? '')) ? 'USD' : col.cur != null ? 'KRW' : null })).filter((t) => t.date && t.side);
      if (trades.length) return { kind: 'trades', trades, holdings: [], cash: [] };
    }
    if (col.name != null && col.qty != null && col.date == null) {
      const holdings = body.map((r) => ({ name: String(g(r, 'name') ?? '').trim(), ticker: col.code != null ? String(g(r, 'code') ?? '').trim() || null : null, quantity: num(g(r, 'qty')), avgPrice: num(g(r, 'avg')), price: num(g(r, 'price')), value: num(g(r, 'value')), currency: null })).filter((x) => x.name && x.quantity);
      if (holdings.length) return { kind: 'holdings', holdings, trades: [], cash: [] };
    }
  }
  return null;
}
async function decodeText(buf) {
  const u = new TextDecoder('utf-8').decode(buf);
  if ((u.match(/�/g) || []).length < 3) return u;
  try { return new TextDecoder('euc-kr').decode(buf); } catch { return u; }
}
function csvRows(text) {
  const out = []; let row = [], cur = '', q = false;
  const sep = (text.split('\n')[0].match(/\t/g) || []).length > (text.split('\n')[0].match(/,/g) || []).length ? '\t' : ',';
  for (let i = 0; i < text.length; i++) {
    const ch = text[i];
    if (q) { if (ch === '"' && text[i + 1] === '"') { cur += '"'; i++; } else if (ch === '"') q = false; else cur += ch; continue; }
    if (ch === '"') q = true; else if (ch === sep) { row.push(cur); cur = ''; } else if (ch === '\n') { row.push(cur.replace(/\r$/, '')); out.push(row); row = []; cur = ''; } else cur += ch;
  }
  if (cur || row.length) { row.push(cur); out.push(row); }
  return out;
}
async function loadXLSX() {
  if (window.XLSX) return window.XLSX;
  await new Promise((res, rej) => { const s = document.createElement('script'); s.src = 'https://cdnjs.cloudflare.com/ajax/libs/xlsx/0.18.5/xlsx.full.min.js'; s.onload = res; s.onerror = () => rej(new Error('엑셀 읽기 도구를 불러오지 못했어요')); document.head.appendChild(s); });
  return window.XLSX;
}
function imgB64(f) {
  return new Promise((res, rej) => {
    const img = new Image();
    img.onload = () => { const k = Math.min(1, 1800 / Math.max(img.width, img.height)); const c = document.createElement('canvas'); c.width = img.width * k; c.height = img.height * k; c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); res({ type: 'image/jpeg', data: c.toDataURL('image/jpeg', 0.9).split(',')[1] }); URL.revokeObjectURL(img.src); };
    img.onerror = () => rej(new Error(`${f.name}: 그림을 열지 못했어요`)); img.src = URL.createObjectURL(f);
  });
}
async function readInputs(files, text, onStep) {
  const images = files.filter((f) => /^image\//.test(f.type) || /\.(png|jpe?g|webp|heic)$/i.test(f.name));
  const tables = files.filter((f) => !images.includes(f));
  const parts = [], srcNames = files.map((f) => f.name);
  const toClaude = [];
  for (const f of tables) {
    onStep(`${f.name} 읽는 중…`);
    let rows;
    if (/\.(xlsx|xls)$/i.test(f.name)) { const X = await loadXLSX(); const wb = X.read(await f.arrayBuffer(), { type: 'array' }); rows = X.utils.sheet_to_json(wb.Sheets[wb.SheetNames[0]], { header: 1, raw: true, defval: '' }); }
    else rows = csvRows(await decodeText(await f.arrayBuffer()));
    const got = mapTable(rows);
    if (got) parts.push({ ...got, via: `${f.name} — 표 머리글로 바로 읽음` });
    else toClaude.push(`[${f.name}]\n${rows.slice(0, 260).map((r) => r.join('\t')).join('\n')}`);
  }
  if (text.trim()) toClaude.push(`[붙여 넣은 글]\n${text.trim().slice(0, 12000)}`);
  if (images.length || toClaude.length) {
    if (!settings().apiKey) throw Object.assign(new Error('캡처·문자는 Claude가 읽어요. 아래 칸에 API 키를 넣어 주세요(Seok\'s Stock 설정과 같은 키).'), { needKey: true });
    onStep(`Claude가 ${images.length ? `그림 ${images.length}장` : ''}${images.length && toClaude.length ? ' · ' : ''}${toClaude.length ? `글 ${toClaude.length}개` : ''} 읽는 중…`);
    const imgs = await Promise.all(images.map(imgB64));
    const content = [...imgs.map((im) => ({ type: 'image', source: { type: 'base64', media_type: im.type, data: im.data } })), { type: 'text', text: `오늘은 ${today()}.\n${toClaude.join('\n\n')}\n보유와 거래를 읽어 줘.` }];
    const { out, model } = await claude({ system: READ_SYS, content, maxTokens: 6000 });
    parts.push({ ...out, via: `Claude(${model})가 읽음` });
  }
  return { parts, srcNames };
}
function resolveKey(name, ticker) { const m = matchName(name, ticker); return m && m.score >= 0.6 ? m.k : null; }
function buildDraft(parts, srcNames) {
  const d = { src: srcNames, via: parts.map((p) => p.via), notes: parts.map((p) => p.notes).filter(Boolean), confidence: Math.min(...parts.map((p) => p.confidence ?? 1)), holdings: [], cash: { KRW: null, USD: null }, trades: [], account: parts.find((p) => p.account)?.account || null, asof: parts.find((p) => p.asof)?.asof || null, total: parts.find((p) => p.total)?.total || null };
  const fx = fxNow().now;
  for (const p of parts) {
    for (const h of p.holdings || []) {
      const key = resolveKey(h.name, h.ticker), it = key ? infoOf(key) : null, cur = h.currency || it?.cur || (d.account?.currency) || 'KRW';
      let qty = h.quantity, est = false;
      if (!qty && h.weightPct && d.total) {
        const px = h.price || it?.p; const totCur = d.account?.currency || 'KRW';
        if (px) { const pxIn = cur === totCur ? px : cur === 'USD' ? px * fx : px / fx; qty = +(d.total * h.weightPct / 100 / pxIn).toFixed(4); est = true; }
      }
      d.holdings.push({ name: h.name || h.ticker || '', key, qty: qty || 0, avg: h.avgPrice || null, price: h.price || null, value: h.value || null, cur, est, weightPct: h.weightPct ?? null });
    }
    for (const c of p.cash || []) {
      let amt = c.amount; if (amt == null && c.weightPct && d.total) amt = d.total * c.weightPct / 100;
      if (amt != null) d.cash[c.currency === 'USD' ? 'USD' : 'KRW'] = (d.cash[c.currency === 'USD' ? 'USD' : 'KRW'] || 0) + amt;
    }
    for (const t of p.trades || []) {
      const key = ['buy', 'sell', 'dividend'].includes(t.side) ? resolveKey(t.name, t.ticker) : null, it = key ? infoOf(key) : null;
      const cur = t.currency || it?.cur || 'KRW';
      d.trades.push({ date: t.date || today(), side: t.side, name: t.name || t.ticker || '', key, qty: t.quantity || null, price: t.price || null, amount: t.amount ?? (t.quantity && t.price ? +(t.quantity * t.price).toFixed(2) : null), fee: t.fee || null, cur, apply: true });
    }
  }
  const sig = (t) => [t.date, t.side, t.key || t.name, t.qty, t.price].join('|');
  const have = new Set(W.tx.map(sig));
  d.trades.forEach((t) => { if (have.has(sig(t))) { t.dup = true; t.apply = false; } });
  return d;
}
function renderUpload() {
  const hasKey = !!settings().apiKey;
  main.innerHTML = `<h1>올리기 — 넣으면 바로 반영</h1><p class="sub">계좌 화면 캡처, 체결 문자·카톡 캡처, 증권사 거래내역(엑셀·CSV)을 한꺼번에 넣어도 돼요. 읽은 내용을 먼저 보여 주고, ‘반영’을 눌러야 바뀝니다.</p>
  <div class="grid two" style="margin-top:14px">
    <section class="card"><label class="drop" id="drop" tabindex="0"><b>여기에 끌어다 놓기 · 눌러서 고르기</b><span class="sub">그림(png·jpg) · 엑셀(xlsx·xls) · CSV · 여러 개 한 번에</span><input type="file" id="file" multiple accept="image/*,.csv,.tsv,.txt,.xlsx,.xls" hidden></label>
      <div id="picked" class="row" style="margin-top:10px"></div>
      <label class="f" style="margin-top:12px">문자·카톡 내용 붙여 넣기(선택)<textarea id="paste" placeholder="[메리츠] 해외주식 매수체결 MU 5주 @678.12 ..."></textarea></label>
      <div class="row" style="margin-top:12px"><button class="btn gold" id="readBtn" type="button">읽기</button><span class="cap" id="step"></span></div>
      ${hasKey ? '' : keyBox()}</section>
    <section class="card"><h2>최근에 올린 것</h2>${W.uploads.length ? `<ul class="list">${W.uploads.slice(0, 12).map((u) => `<li><b class="num">${esc(u.at.slice(5, 16).replace('T', ' '))}</b> ${esc(u.what)}<br><span class="cap">${esc((u.src || []).join(', '))}</span></li>`).join('')}</ul>` : '<p class="sub">아직 없어요.</p>'}
      <p class="cap">원본 그림·파일은 어디에도 저장하지 않아요. 읽은 숫자만 계정 금고(암호화)에 남아요. 계좌번호·이름은 읽지 않게 했어요.</p></section>
  </div><div id="preview"></div>`;
  let files = [];
  const pick = (fs) => { files = files.concat([...fs]); $('#picked').innerHTML = files.map((f, i) => `<span class="chip">${esc(f.name)} <button class="btn small" data-x="${i}" type="button" aria-label="빼기">×</button></span>`).join(''); $$('[data-x]').forEach((b) => b.onclick = () => { files.splice(+b.dataset.x, 1); pick([]); }); };
  const drop = $('#drop');
  $('#file').onchange = (e) => { pick(e.target.files); e.target.value = ''; };
  drop.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); $('#file').click(); } };
  ['dragenter', 'dragover'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.add('on'); }));
  ['dragleave', 'drop'].forEach((ev) => drop.addEventListener(ev, (e) => { e.preventDefault(); drop.classList.remove('on'); }));
  drop.addEventListener('drop', (e) => pick(e.dataTransfer.files));
  document.onpaste = (e) => { if (tab !== 'upload') return; const imgs = [...(e.clipboardData?.files || [])].filter((f) => f.type.startsWith('image/')); if (imgs.length) { pick(imgs.map((f, i) => new File([f], `붙여넣은 그림 ${i + 1}.png`, { type: f.type }))); toast('붙여 넣은 그림을 담았어요'); } };
  bindKeyBox();
  $('#readBtn').onclick = async () => {
    const text = $('#paste').value;
    if (!files.length && !text.trim()) { toast('파일이나 글을 먼저 넣어 주세요'); return; }
    const btn = $('#readBtn'); btn.disabled = true;
    try {
      await ensureKrAll();
      const { parts, srcNames } = await readInputs(files, text, (s) => { $('#step').textContent = s; });
      draft = buildDraft(parts, srcNames.concat(text.trim() ? ['붙여 넣은 글'] : []));
      $('#step').textContent = '';
      if (!draft.holdings.length && !draft.trades.length && draft.cash.KRW == null && draft.cash.USD == null) { $('#preview').innerHTML = '<p class="note warn">읽을 만한 보유·거래를 찾지 못했어요. 다른 화면이나 표로 다시 해 주세요.</p>'; return; }
      renderPreview();
    } catch (e) { $('#step').textContent = ''; $('#preview').innerHTML = `<p class="note warn">${esc(e.message)}</p>${e.needKey ? keyBox() : ''}`; bindKeyBox(); }
    finally { btn.disabled = false; }
  };
}
function keyBox() { return `<div class="note" style="margin-top:12px" id="keyBox"><b>Claude API 키</b><p class="cap" style="margin:4px 0 8px">Seok's Stock 설정의 키와 같은 자리(계정 금고, 암호화)에 들어가요. 한 번만 넣으면 두 앱 모두 써요. 엑셀·CSV는 키 없이도 읽어요.</p><div class="row"><input type="password" id="apiKey" autocomplete="off" placeholder="sk-ant-…" style="flex:1"><button class="btn primary" id="saveKey" type="button">넣기</button></div></div>`; }
function bindKeyBox() { const b = $('#saveKey'); if (!b) return; b.onclick = () => { const k = $('#apiKey').value.trim(); if (!/^sk-ant-/.test(k)) { toast('sk-ant- 로 시작하는 키를 넣어 주세요'); return; } if (!currentUser()) { toast('키는 로그인한 뒤에만 저장돼요'); return; } saveSettings({ apiKey: k }); $('#apiKey').value = ''; $('#keyBox').remove(); toast('키를 금고에 넣었어요'); }; }
const SIDE_KO = { buy: '매수', sell: '매도', dividend: '배당', deposit: '입금', withdraw: '출금', fx: '환전', fee: '수수료' };
function renderPreview() {
  const d = draft;
  const accOpts = H.accounts.map((a) => `<option value="${esc(a.id)}">${esc(a.name || typeLabel(a.type))}</option>`).join('');
  const guessName = [d.account?.broker, d.account?.name].filter(Boolean).join(' ');
  const guess = H.accounts.find((a) => guessName && (a.name || '').includes(d.account?.broker || '@@'))?.id || '';
  $('#preview').innerHTML = `<section class="card" style="margin-top:16px"><div class="spread"><h2>읽은 내용 — 맞는지 보고 반영</h2><span class="cap">${esc(d.via.join(' · '))}${d.confidence < 0.8 ? ` · 확신 ${(d.confidence * 100).toFixed(0)}%` : ''}</span></div>
    ${d.notes.length ? `<p class="note">${esc(d.notes.join(' / '))}</p>` : ''}
    <div class="row" style="margin:10px 0"><label class="f">어느 계좌에<select id="accSel">${accOpts}<option value="__new">+ 새 계좌</option></select></label>
      <label class="f" id="newAccF" hidden>새 계좌 이름<input id="newAccName" value="${esc(guessName || '새 계좌')}"></label>
      <label class="f" id="newAccT" hidden>종류<select id="newAccType">${ACCOUNT_TYPES.map(([k, l]) => `<option value="${k}" ${k === (d.account?.currency === 'USD' ? 'overseas' : 'general') ? 'selected' : ''}>${l}</option>`).join('')}</select></label></div>
    ${d.holdings.length ? `<h3>보유 ${d.holdings.length}개 ${d.asof ? `<span class="cap">${esc(d.asof)} 기준</span>` : ''}</h3>
      <label class="row cap"><input type="checkbox" id="replaceH" checked style="min-height:auto"> 이 계좌 보유를 이 화면대로 바꾸기(빠진 종목은 지움)</label>
      <div class="scroll"><table class="stack"><thead><tr><th>읽은 이름</th><th>종목 연결</th><th class="r">수량</th><th class="r">평균단가</th><th class="r">통화</th></tr></thead><tbody>
      ${d.holdings.map((h, i) => `<tr><td>${esc(h.name)}${h.est ? ' <span class="pill">비중으로 어림</span>' : ''}</td><td><input data-hk="${i}" value="${esc(h.key || '')}" placeholder="티커·코드" size="8" list="keyList"> <span class="cap" data-hn="${i}">${esc(h.key ? infoOf(h.key)?.n || '' : '연결 안 됨 — 평가액으로만')}</span></td><td class="r"><input data-hq="${i}" value="${h.qty || ''}" inputmode="decimal" size="7"></td><td class="r"><input data-ha="${i}" value="${h.avg || ''}" inputmode="decimal" size="7"></td><td class="r">${esc(h.cur)}</td></tr>`).join('')}
      </tbody></table></div>` : ''}
    ${d.cash.KRW != null || d.cash.USD != null ? `<p>현금 ${d.cash.KRW != null ? `원화 <span class="money num">${esc(fmtMoney(d.cash.KRW, 'KRW'))}</span>` : ''} ${d.cash.USD != null ? `달러 <span class="money num">${esc(fmtMoney(d.cash.USD, 'USD'))}</span>` : ''}</p>` : ''}
    ${d.trades.length ? `<h3 style="margin-top:12px">거래 ${d.trades.length}건</h3><label class="row cap"><input type="checkbox" id="cashToo" style="min-height:auto"> 거래만큼 계좌 현금도 맞추기</label>
      <div class="scroll"><table class="stack"><thead><tr><th>보유에 반영</th><th>날짜</th><th>구분</th><th>종목</th><th class="r">수량</th><th class="r">단가</th><th class="r">금액</th></tr></thead><tbody>
      ${d.trades.map((t, i) => `<tr><td><input type="checkbox" data-ta="${i}" ${t.apply ? 'checked' : ''} style="min-height:auto">${t.dup ? ' <span class="pill">이미 있음</span>' : ''}</td><td class="num">${esc(t.date)}</td><td>${SIDE_KO[t.side] || esc(t.side)}</td><td>${esc(t.name)} <span class="cap">${esc(t.key || '')}</span></td><td class="r num">${t.qty ?? ''}</td><td class="r num">${t.price ?? ''}</td><td class="r money num">${t.amount == null ? '' : esc(fmtMoney(t.amount, t.cur))}</td></tr>`).join('')}
      </tbody></table></div><p class="cap">보유 화면과 거래를 같이 올렸다면, 화면이 더 최근이면 거래의 ‘보유에 반영’을 끄세요(두 번 더해지지 않게).</p>` : ''}
    <datalist id="keyList"></datalist>
    <div class="row" style="margin-top:14px"><button class="btn gold" id="applyBtn" type="button">반영</button><button class="btn" id="cancelBtn" type="button">버리기</button></div></section>`;
  const sel = $('#accSel'); if (guess) sel.value = guess; else if (!H.accounts.length) sel.value = '__new';
  const syncNew = () => { const n = sel.value === '__new'; $('#newAccF').hidden = !n; $('#newAccT').hidden = !n; }; sel.onchange = syncNew; syncNew();
  $$('[data-hk]').forEach((inp) => inp.oninput = () => { const q = inp.value.trim(); const hits = q ? searchAssets(q, 8) : []; $('#keyList').innerHTML = hits.map((h) => `<option value="${esc(h.k)}">${esc(h.n)}</option>`).join(''); const i = +inp.dataset.hk, k = q.toUpperCase(); const it = infoOf(k) || infoOf(q); d.holdings[i].key = it ? (infoOf(k) ? k : q) : null; $(`[data-hn="${i}"]`).textContent = it ? it.n : '연결 안 됨 — 평가액으로만'; });
  $$('[data-hq]').forEach((inp) => inp.oninput = () => { d.holdings[+inp.dataset.hq].qty = num(inp.value) || 0; });
  $$('[data-ha]').forEach((inp) => inp.oninput = () => { d.holdings[+inp.dataset.ha].avg = num(inp.value); });
  $$('[data-ta]').forEach((c) => c.onchange = () => { d.trades[+c.dataset.ta].apply = c.checked; });
  $('#cancelBtn').onclick = () => { draft = null; $('#preview').innerHTML = ''; };
  $('#applyBtn').onclick = applyDraft;
}
function applyDraft() {
  const d = draft; if (!d) return;
  let accId = $('#accSel').value;
  if (accId === '__new') { const a = { id: uid(), name: $('#newAccName').value.trim() || '새 계좌', type: $('#newAccType').value, owner: '나', cash: {} }; H.accounts.push(a); accId = a.id; }
  const acc = H.accounts.find((a) => a.id === accId); acc.cash ||= {};
  let nH = 0, nT = 0;
  if (d.holdings.length) {
    const replace = $('#replaceH')?.checked;
    if (replace) H.holdings = H.holdings.filter((x) => x.account !== accId);
    for (const h of d.holdings) {
      if (!h.qty && !h.value) continue;
      const key = h.key || `X_${h.name}`;
      const ex = !replace && H.holdings.find((x) => x.account === accId && x.key === key);
      const row = { id: ex?.id || uid(), account: accId, key, name: h.name, qty: h.qty || 0, avg: h.avg || ex?.avg || null, cur: h.cur, ...(h.key ? {} : { value: h.value || 0, manualPrice: h.price || null }) };
      if (ex) Object.assign(ex, row); else H.holdings.push(row);
      nH++;
    }
  }
  if (d.cash.KRW != null) acc.cash.KRW = Math.round(d.cash.KRW);
  if (d.cash.USD != null) acc.cash.USD = +d.cash.USD.toFixed(2);
  const cashToo = $('#cashToo')?.checked;
  for (const t of d.trades) {
    W.tx.push({ id: uid(), account: accId, date: t.date, side: t.side, key: t.key, name: t.name, qty: t.qty, price: t.price, amount: t.amount, fee: t.fee, cur: t.cur, applied: !!t.apply, at: new Date().toISOString() });
    nT++;
    if (!t.apply) continue;
    if ((t.side === 'buy' || t.side === 'sell') && t.key && t.qty) {
      let h = H.holdings.find((x) => x.account === accId && x.key === t.key);
      if (!h && t.side === 'buy') { h = { id: uid(), account: accId, key: t.key, name: t.name, qty: 0, avg: null, cur: t.cur }; H.holdings.push(h); }
      if (h) {
        if (t.side === 'buy') { const q0 = +h.qty || 0, q1 = q0 + t.qty; if (t.price) h.avg = q0 && h.avg ? (q0 * h.avg + t.qty * t.price) / q1 : (q0 ? h.avg : t.price); h.qty = +q1.toFixed(6); }
        else { h.qty = +((+h.qty || 0) - t.qty).toFixed(6); if (h.qty <= 1e-6) H.holdings = H.holdings.filter((x) => x !== h); }
      }
      if (cashToo && t.amount) acc.cash[t.cur] = +((acc.cash[t.cur] || 0) + (t.side === 'buy' ? -1 : 1) * (t.amount + (t.fee || 0) * (t.side === 'buy' ? 1 : -1))).toFixed(2);
    } else if (cashToo && t.amount && ['dividend', 'deposit', 'withdraw', 'fee'].includes(t.side)) {
      acc.cash[t.cur] = +((acc.cash[t.cur] || 0) + (t.side === 'withdraw' || t.side === 'fee' ? -1 : 1) * t.amount).toFixed(2);
    }
  }
  W.tx.sort((a, b) => b.date.localeCompare(a.date));
  W.tx = W.tx.slice(0, 5000);
  W.uploads.unshift({ at: new Date().toISOString(), what: `${acc.name || typeLabel(acc.type)} — 보유 ${nH} · 거래 ${nT}`, src: d.src });
  W.uploads = W.uploads.slice(0, 100);
  draft = null;
  commit(`반영했어요 — 보유 ${nH} · 거래 ${nT}`);
  go('overview');
}

// ------------------------------------------------------------------ 기록(계좌·보유·거래·축·원칙)
function renderLedger() {
  const V = view();
  const accOpts = (sel) => H.accounts.map((a) => `<option value="${esc(a.id)}" ${a.id === sel ? 'selected' : ''}>${esc(a.name || typeLabel(a.type))}</option>`).join('');
  const R = W.rules;
  main.innerHTML = `<h1>기록 — 계좌·보유·거래·원칙</h1><p class="sub">여기서 고친 보유는 Seok's Stock ‘내 자산’에도 같이 바뀌어요(같은 금고).</p>
  <section class="card" style="margin-top:14px"><div class="spread"><h2>계좌</h2><button class="btn small" id="addAcc" type="button">+ 계좌</button></div><div class="scroll"><table class="stack"><thead><tr><th>이름</th><th>종류</th><th>주인</th><th class="r">원화 현금</th><th class="r">달러 현금</th><th></th></tr></thead><tbody>
    ${H.accounts.map((a) => `<tr><td><input data-an="${esc(a.id)}" value="${esc(a.name || '')}" size="12"></td><td><select data-at="${esc(a.id)}">${ACCOUNT_TYPES.map(([k, l]) => `<option value="${k}" ${k === a.type ? 'selected' : ''}>${l}</option>`).join('')}</select></td><td><input data-ao="${esc(a.id)}" value="${esc(a.owner || '나')}" size="5"></td><td class="r"><input data-ck="${esc(a.id)}" value="${a.cash?.KRW || ''}" inputmode="decimal" size="9" class="money"></td><td class="r"><input data-cu="${esc(a.id)}" value="${a.cash?.USD || ''}" inputmode="decimal" size="7" class="money"></td><td>${H.holdings.some((h) => h.account === a.id) ? '' : `<button class="btn small" data-ad="${esc(a.id)}" type="button">지우기</button>`}</td></tr>`).join('') || '<tr><td colspan="6" class="sub">계좌가 없어요. 올리기에서 새 계좌로 넣거나 + 계좌.</td></tr>'}
  </tbody></table></div></section>
  <section class="card" style="margin-top:16px"><h2>보유</h2><div class="scroll"><table class="stack"><thead><tr><th>계좌</th><th>종목</th><th>축</th><th class="r">수량</th><th class="r">평균단가</th><th class="r">평가액</th><th></th></tr></thead><tbody>
    ${valuate(H, {}).rows.filter((r) => !r.isCash).map((r) => { const ax = axisOf(r.key, r.name); return `<tr><td>${esc(H.accounts.find((a) => a.id === r.account)?.name || '')}</td><td>${esc(r.name)} <span class="cap">${esc(r.key)}</span></td><td><select data-ax="${esc(r.key)}">${['ai', 'semi', 'cyber', 'other'].map((k) => `<option value="${k}" ${k === ax ? 'selected' : ''}>${AXN[k]}</option>`).join('')}</select></td><td class="r"><input data-q="${esc(r.id)}" value="${r.qty}" inputmode="decimal" size="7"></td><td class="r"><input data-v="${esc(r.id)}" value="${r.avg ?? ''}" inputmode="decimal" size="7" class="money"></td><td class="r">${won(r.value)}</td><td><button class="btn small" data-del="${esc(r.id)}" type="button">빼기</button></td></tr>`; }).join('') || '<tr><td colspan="7" class="sub">보유가 없어요.</td></tr>'}
  </tbody></table></div>
    <div class="row" style="margin-top:10px"><select id="nAcc">${accOpts()}</select><input id="nKey" placeholder="티커·이름" list="nList" size="10"><datalist id="nList"></datalist><input id="nQty" placeholder="수량" inputmode="decimal" size="6"><input id="nAvg" placeholder="평균단가" inputmode="decimal" size="7"><button class="btn small" id="nAdd" type="button">+ 넣기</button></div></section>
  <div class="grid half" style="margin-top:16px">
    <section class="card"><h2>원칙</h2><div class="row"><label class="f">개별주 상한 %<input id="rS" value="${R.single}" inputmode="decimal" size="4"></label><label class="f">상품 상한 %<input id="rP" value="${R.product}" inputmode="decimal" size="4"></label><label class="f">허용 폭 ±%p<input id="rB" value="${R.band}" inputmode="decimal" size="4"></label></div>
      <div class="row" style="margin-top:8px">${['ai', 'semi', 'cyber'].map((a) => `<label class="f">${AXN[a]} 최소 %<input data-amin="${a}" value="${R.axisMin?.[a] || ''}" inputmode="decimal" size="4"></label><label class="f">최대 %<input data-amax="${a}" value="${R.axisMax?.[a] || ''}" inputmode="decimal" size="4"></label>`).join('')}</div>
      <div class="row" style="margin-top:12px"><button class="btn primary" id="saveRules" type="button">원칙 저장</button><button class="btn" id="saveBase" type="button">지금 비중을 기준으로</button></div>
      <p class="cap">${W.base ? `기준 비중 ${esc(W.base.date)} 저장됨 — 이 비중에서 ±${R.band}%p 넘게 벗어나면 ‘한눈에’에서 알려요.` : '리밸런싱한 날 ‘지금 비중을 기준으로’를 누르면 그 뒤 벌어지는 것을 알려요.'}</p></section>
    <section class="card"><div class="spread"><h2>백업</h2></div><p class="sub">금고는 계정 비밀번호로 잠겨 있고 Stock 계정 저장소로 기기끼리 맞춰져요. 따로 한 벌 받아 두려면:</p><div class="row"><button class="btn" id="dl" type="button">이 앱 기록 내려받기(JSON)</button></div><p class="cap">내려받은 파일은 잠겨 있지 않아요. 드라이브 비공개 폴더에만 두세요.</p></section>
  </div>
  <section class="card" style="margin-top:16px"><div class="spread"><h2>거래 기록 ${W.tx.length}건</h2><input id="txQ" placeholder="종목으로 찾기" size="10"></div><div class="scroll" id="txBox"></div></section>`;
  const drawTx = () => {
    const q = ($('#txQ').value || '').trim().toUpperCase();
    const list = W.tx.filter((t) => !q || (t.key || '').toUpperCase().includes(q) || (t.name || '').toUpperCase().includes(q)).slice(0, 300);
    $('#txBox').innerHTML = list.length ? `<table class="stack"><thead><tr><th>날짜</th><th>계좌</th><th>구분</th><th>종목</th><th class="r">수량</th><th class="r">단가</th><th class="r">금액</th><th></th></tr></thead><tbody>${list.map((t) => `<tr><td class="num">${esc(t.date)}</td><td>${esc(H.accounts.find((a) => a.id === t.account)?.name || '')}</td><td>${SIDE_KO[t.side] || esc(t.side)}${t.applied ? '' : ' <span class="cap">기록만</span>'}</td><td>${esc(t.name)} <span class="cap">${esc(t.key || '')}</span></td><td class="r num">${t.qty ?? ''}</td><td class="r num">${t.price ?? ''}</td><td class="r money num">${t.amount == null ? '' : esc(fmtMoney(t.amount, t.cur))}</td><td><button class="btn small" data-tx="${esc(t.id)}" type="button">지우기</button></td></tr>`).join('')}</tbody></table><p class="cap">거래를 지워도 보유 수량은 그대로예요(보유는 위 표에서).</p>` : '<p class="sub">거래 기록이 없어요.</p>';
    $$('[data-tx]').forEach((b) => b.onclick = () => { W.tx = W.tx.filter((t) => t.id !== b.dataset.tx); saveW(); drawTx(); });
  };
  drawTx(); $('#txQ').oninput = drawTx;
  const acc = (id) => H.accounts.find((a) => a.id === id);
  $$('[data-an]').forEach((i) => i.onchange = () => { acc(i.dataset.an).name = i.value.trim(); commit('계좌 이름을 바꿨어요'); });
  $$('[data-at]').forEach((i) => i.onchange = () => { acc(i.dataset.at).type = i.value; commit(); });
  $$('[data-ao]').forEach((i) => i.onchange = () => { acc(i.dataset.ao).owner = i.value.trim() || '나'; commit(); });
  $$('[data-ck]').forEach((i) => i.onchange = () => { const a = acc(i.dataset.ck); a.cash ||= {}; a.cash.KRW = num(i.value) || 0; commit('현금을 고쳤어요'); });
  $$('[data-cu]').forEach((i) => i.onchange = () => { const a = acc(i.dataset.cu); a.cash ||= {}; a.cash.USD = num(i.value) || 0; commit('현금을 고쳤어요'); });
  $$('[data-ad]').forEach((b) => b.onclick = () => { H.accounts = H.accounts.filter((a) => a.id !== b.dataset.ad); commit('계좌를 지웠어요'); renderLedger(); });
  $('#addAcc').onclick = () => { H.accounts.push({ id: uid(), name: '새 계좌', type: 'general', owner: '나', cash: {} }); commit(); renderLedger(); };
  const hold = (id) => H.holdings.find((h) => h.id === id);
  $$('[data-q]').forEach((i) => i.onchange = () => { hold(i.dataset.q).qty = num(i.value) || 0; commit('수량을 고쳤어요'); });
  $$('[data-v]').forEach((i) => i.onchange = () => { hold(i.dataset.v).avg = num(i.value); commit('평균단가를 고쳤어요'); });
  $$('[data-del]').forEach((b) => b.onclick = () => { H.holdings = H.holdings.filter((h) => h.id !== b.dataset.del); commit('뺐어요'); renderLedger(); });
  $$('[data-ax]').forEach((s) => s.onchange = () => { W.axisMap[s.dataset.ax] = s.value; saveW(); toast(`${s.dataset.ax} → ${AXN[s.value]}`); });
  $('#nKey').oninput = (e) => { const q = e.target.value.trim(); $('#nList').innerHTML = q ? searchAssets(q, 8).map((h) => `<option value="${esc(h.k)}">${esc(h.n)}</option>`).join('') : ''; };
  $('#nAdd').onclick = () => {
    const q = $('#nKey').value.trim(), key = infoOf(q.toUpperCase()) ? q.toUpperCase() : resolveKey(q, null);
    if (!H.accounts.length) { toast('먼저 계좌를 만들어 주세요'); return; }
    if (!key) { toast('시세 목록에서 찾지 못했어요'); return; }
    H.holdings.push({ id: uid(), account: $('#nAcc').value, key, name: infoOf(key)?.n || q, qty: num($('#nQty').value) || 0, avg: num($('#nAvg').value), cur: infoOf(key)?.cur || 'KRW' });
    commit('넣었어요'); renderLedger();
  };
  $('#saveRules').onclick = () => {
    W.rules.single = num($('#rS').value) || DEF_RULES.single; W.rules.product = num($('#rP').value) || DEF_RULES.product; W.rules.band = num($('#rB').value) ?? DEF_RULES.band;
    $$('[data-amin]').forEach((i) => { W.rules.axisMin[i.dataset.amin] = num(i.value) || 0; });
    $$('[data-amax]').forEach((i) => { W.rules.axisMax[i.dataset.amax] = num(i.value) || 0; });
    saveW(); toast('원칙을 저장했어요');
  };
  $('#saveBase').onclick = () => { W.base = { date: today(), weights: V.rows.filter((r) => !r.isCash).map((r) => [r.key, +r.weight.toFixed(4)]) }; saveW(); toast('지금 비중을 기준으로 저장했어요'); renderLedger(); };
  $('#dl').onclick = () => { const b = new Blob([JSON.stringify({ app: 'seoks-wealth', at: new Date().toISOString(), holdings: H, wealth: W }, null, 1)], { type: 'application/json' }); const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `자산관리사-${today()}.json`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); };
}

// ------------------------------------------------------------------ 백테스트(전략 실험실 그대로)
function renderBacktest() {
  main.innerHTML = `<div class="spread"><div><h1>백테스트</h1><p class="sub">Seok's Stock ‘전략 실험실’을 그대로 씁니다. 아래 단추로 지금 포트를 바로 넣을 수 있어요.</p></div>
    <div class="row"><button class="btn gold" id="btMine" type="button">지금 포트 넣기</button><button class="btn" id="btRule" type="button">원칙대로 맞춘 비중과 비교</button><a class="btn" href="/stock/?only=lab#backtest" target="_blank" rel="noopener">새 창</a></div></div>
    <iframe class="lab" id="lab" src="/stock/?only=lab#backtest" title="전략 실험실"></iframe>`;
  const send = (state) => {
    sessionStorage.setItem('ss.pendingBt', JSON.stringify(state));
    const f = $('#lab');
    try { f.contentWindow.location.hash = '#backtest'; f.contentWindow.dispatchEvent(new Event('bt:pending')); } catch { f.src = '/stock/?only=lab#backtest'; }
    toast('실험실에 넣었어요 — 결과가 아래에 나와요');
  };
  const base = () => ({ period: { preset: 'max', start: null, end: null }, currency: 'KRW', initial: 10000000, flow: { type: 'none', amount: 0, freq: 'M', pct: 4, growth: 0 }, reinvest: true, feeBp: settings().feeBp ?? 10, benchmark: 'QQQ' });
  const pf = (name, assets) => ({ name, kind: 'static', assets: assets.slice(0, 20), rank: null, rebalance: 'band', band: { abs: W.rules.band, rel: 0, cap: W.rules.product } });
  $('#btMine').onclick = () => { const v = valuate(H, {}); const cur = toBacktestAssets(mergeByKey(v.rows)); if (!cur.assets.length) { toast('시세가 있는 보유가 없어요'); return; } if (cur.skipped.length) toast(`${cur.skipped.join(', ')}은 시세가 없어 빼요`); send({ ...base(), portfolios: [pf('지금 포트', cur.assets)] }); };
  $('#btRule').onclick = () => {
    const V = view(); const cur = toBacktestAssets(V.rows);
    if (!cur.assets.length) { toast('시세가 있는 보유가 없어요'); return; }
    const ruled = ruleWeights(V);
    send({ ...base(), portfolios: [pf('지금 포트', cur.assets), pf('원칙대로', toBacktestAssets(ruled).assets)] });
  };
}
/** 상한을 넘는 몫을 깎고, 최소 비율에 못 미치는 축은 같은 축 안에서 비율대로 채움(남는 몫은 나머지에서 비율대로 덜어 냄) */
function ruleWeights({ rows }) {
  let ws = rows.filter((r) => !r.isCash).map((r) => ({ ...r }));
  const tot = ws.reduce((t, r) => t + r.weight, 0) || 1; ws.forEach((r) => { r.weight /= tot; });
  for (const [a, m] of Object.entries(W.rules.axisMin || {})) {
    if (!m) continue; const inA = ws.filter((r) => r.axis === a), sA = inA.reduce((t, r) => t + r.weight, 0), need = m / 100 - sA;
    if (need <= 0 || !sA) continue; const rest = ws.filter((r) => r.axis !== a), sR = rest.reduce((t, r) => t + r.weight, 0) || 1;
    inA.forEach((r) => { r.weight += need * r.weight / sA; }); rest.forEach((r) => { r.weight -= need * r.weight / sR; });
  }
  for (let it = 0; it < 30; it++) {
    let ex = 0; ws.forEach((r) => { const cap = (r.exp?.cls === '개별주' ? W.rules.single : W.rules.product) / 100; if (r.weight > cap) { ex += r.weight - cap; r.weight = cap; r.capped = true; } });
    if (ex < 1e-9) break; const free = ws.filter((r) => !r.capped), sF = free.reduce((t, r) => t + r.weight, 0); if (!sF) break; free.forEach((r) => { r.weight += ex * r.weight / sF; });
  }
  return ws;
}

// ------------------------------------------------------------------ 판단 받기
const JUDGE_SYS = `너는 석스님 한 사람의 개인 자산 담당자다. 받은 자료(비중·원칙·위험 숫자·오늘 석스 브리프·논리 카드 상태·축 가격)만으로 '지금 상황 판단'을 정리한다.
석스님의 투자 원칙(이 틀 안에서 판단한다): 병목 투자 — AI 인프라·반도체·사이버보안 세 축 집중, 오래 일관되게. 기계적 손절보다 '처음 산 논리가 깨졌나'를 본다(가격은 깨짐 조건이 아니다). 실적 뒤 약세에 종목을 바꾸는 뇌동매매를 경계하고 비중 조정으로 대응. 작은 비중 분산·바벨은 권하지 않는다. 새 섹터는 세 축 중 하나를 물갈이할 확신이 설 때만 "무엇을 빼고 무엇을 넣자" + 그 안의 대장주로. 모두가 환희일 때는 비중 조금 줄이기, 공포일 때 팔지 않기.
규칙: 숫자는 받은 자료에 있는 것만 쓴다(새 숫자·가격·목표가를 지어내지 않는다). 한국어 한다체, 짧고 구체적으로. 사거나 팔라는 지시 대신 '원칙 기준 행동 후보'와 그 조건을 쓴다. 자료가 모자라면 모자란다고 쓴다. JSON 하나만 출력한다.
스키마: {"headline":"지금 판단 한 문장","weather":"시장 국면 1~2문장(브리프 근거)","axes":[{"axis":"ai|semi|cyber|other","my":"내 비중(받은 값)","market":"시장 쪽 판정 한 줄","logic":"유지|점검|깨짐 의심","why":"근거 한두 문장"}],"hits":[{"what":"내 종목·축에 닿는 오늘 소식","so":"내 포트에 뜻하는 것"}],"rules":[{"rule":"원칙","state":"지킴|어긋남","note":"한 줄"}],"candidates":[{"do":"행동 후보","when":"어떤 조건·숫자를 보면"}],"dont":["지금 하지 말 것"],"next":[{"date":"MM/DD","what":"확인할 일정"}],"confidence":0~100}`;
async function judgePayload() {
  const V = view(), { rows, ax } = V;
  let B = null; try { B = await loadBrief(); } catch { /* 없음 */ }
  const T = await loadThesis();
  const tr = Object.fromEntries(await Promise.all(['ai', 'semi', 'cyber'].map(async (a) => [a, await axisTrend(a)])));
  const nums = B?.nums || {};
  let risk = null; try { const rc = await riskCheck(V.v, { ...settings(), capSingle: W.rules.single, capProduct: W.rules.product }); risk = { effN: +rc.effN.toFixed(1), top3: +(rc.top3 * 100).toFixed(1), usd: +(rc.usd * 100).toFixed(1), avgCorr: rc.avgCorr && +rc.avgCorr.toFixed(2), stress: rc.stress.map((s) => [s.name, s.ret == null ? null : +(s.ret * 100).toFixed(1)]) }; } catch { /* 없음 */ }
  const since = new Date(Date.now() - 45 * 864e5).toISOString().slice(0, 10);
  return {
    today: today(),
    holdings: rows.map((r) => ({ key: r.isCash ? r.key : r.key, name: r.name, axis: r.axis, weight_pct: +(r.weight * 100).toFixed(1), day_pct: r.dayPct == null ? null : +(r.dayPct * 100).toFixed(2), pl_pct: r.cost && !r.isCash ? +((r.value / r.cost - 1) * 100).toFixed(1) : null })),
    axis_pct: Object.fromEntries(Object.entries(ax).map(([k, v]) => [k, +(v * 100).toFixed(1)])),
    rules: W.rules, rule_checks: ruleChecks(V).map((c) => c.text), base: W.base, risk,
    recent_trades: W.tx.filter((t) => t.date >= since).slice(0, 40).map((t) => ({ date: t.date, side: t.side, key: t.key, qty: t.qty })),
    thesis: Object.fromEntries(Object.entries(T.axes || {}).map(([a, t]) => [a, { thesis: t.thesis, made: t.made, indicators: t.indicators.map((i) => `${i.name}: ${i.status}`) }])),
    axis_price: Object.fromEntries(Object.entries(tr).map(([a, x]) => [a, x && { etf: x.key, m1_pct: +(x.m1 * 100).toFixed(1), m3_pct: +(x.m3 * 100).toFixed(1), vs_ma150_pct: +(x.vsMa * 100).toFixed(1), weeks_below_ma150: x.weeksBelow }])),
    brief: B && { edition: B.edition, asof: B.asof, regime: B.brief?.regime && { name: B.brief.regime.name, why: subN(B.brief.regime.why, nums) }, seats: (B.brief?.seats || []).map((s) => ({ seat: s.seat, line: subN(s.line, nums), conf: s.conf })),
      signals: (B.brief?.signals || []).map((s) => subN(`${s.what} — ${s.why}`, nums)), noise: (B.brief?.noise || []).map((s) => subN(s.what, nums)),
      ifthen: (B.brief?.ifthen || []).map((c) => `${c.if} → ${c.then} (~${c.by})`), hot: (B.front?.hot || []).map((h) => ({ title: h.title, axis: h.axis, meaning: subN(h.meaning, nums).slice(0, 500), wrong_if: subN(h.wrong_if || '', nums).slice(0, 300) })),
      calendar: B.front?.cal_look, contra: subN(B.front?.contra?.text || '', nums).slice(0, 900), debate: B.front?.debate?.q },
  };
}
function renderJudge() {
  const last = W.judgments[0];
  main.innerHTML = `<div class="spread"><div><h1>판단 받기</h1><p class="sub">지금 비중·원칙·위험 숫자와 오늘 브리프·논리 카드를 한데 넣어 Claude가 정리해요. 금액은 보내지 않고 비중만 보내요.</p></div>
    <div class="row"><button class="btn gold" id="judgeBtn" type="button">지금 판단 받기</button><span class="cap" id="jStep"></span></div></div>
    ${settings().apiKey ? '' : keyBox()}
    <div id="jOut">${last ? judgeHtml(last) : '<p class="sub" style="margin-top:20px">아직 받은 판단이 없어요.</p>'}</div>
    ${W.judgments.length > 1 ? `<details style="margin-top:16px"><summary>지난 판단 ${W.judgments.length - 1}개</summary>${W.judgments.slice(1).map((j) => `<div class="card" style="margin-top:10px"><b class="num">${esc(j.at.slice(0, 16).replace('T', ' '))}</b> ${esc(j.out.headline || '')}</div>`).join('')}</details>` : ''}`;
  bindKeyBox();
  $('#judgeBtn').onclick = async () => {
    if (!view().rows.length) { toast('보유를 먼저 넣어 주세요'); return; }
    if (!settings().apiKey) { toast('API 키를 먼저 넣어 주세요'); return; }
    const b = $('#judgeBtn'); b.disabled = true; $('#jStep').textContent = '자료 모으는 중…';
    try {
      const payload = await judgePayload();
      $('#jStep').textContent = 'Claude가 판단하는 중…(30초~1분)';
      const { out, model } = await claude({ system: JUDGE_SYS, content: `자료(JSON):\n${JSON.stringify(payload)}`, maxTokens: 5000, use: 'report' });
      const j = { at: new Date().toISOString(), model, brief: payload.brief?.edition || null, out };
      W.judgments.unshift(j); W.judgments = W.judgments.slice(0, 30); saveW();
      $('#jStep').textContent = ''; renderJudge();
    } catch (e) { $('#jStep').textContent = ''; $('#jOut').innerHTML = `<p class="note warn">${esc(e.message)}</p>`; }
    finally { b.disabled = false; }
  };
}
function judgeHtml(j) {
  const o = j.out || {};
  const lg = (l) => (l === '깨짐 의심' ? 'warn' : l === '점검' ? '' : 'ok');
  return `<section class="card judge" style="margin-top:16px"><span class="cap">${esc(j.at.slice(0, 16).replace('T', ' '))} · ${esc(j.model)}${j.brief ? ` · 브리프 ${esc(j.brief)}` : ''}${o.confidence != null ? ` · 확신 ${esc(o.confidence)}` : ''}</span>
    <h1 style="margin-top:6px">${esc(o.headline || '')}</h1><p class="regime">${esc(o.weather || '')}</p>
    <h3>축마다</h3><div class="scroll"><table class="stack"><thead><tr><th>축</th><th class="r">내 비중</th><th>시장</th><th>논리</th></tr></thead><tbody>${(o.axes || []).map((a) => `<tr><td class="ax-${esc(a.axis)}">${esc(AXN[a.axis] || a.axis)}</td><td class="r num">${esc(a.my)}</td><td>${esc(a.market)}</td><td><span class="pill ${lg(a.logic)}">${esc(a.logic)}</span><br><span class="sub">${esc(a.why)}</span></td></tr>`).join('')}</tbody></table></div>
    ${(o.hits || []).length ? `<h3>내 포트에 닿는 것</h3><ul class="list">${o.hits.map((h) => `<li class="hit"><b>${esc(h.what)}</b><br><span class="sub">${esc(h.so)}</span></li>`).join('')}</ul>` : ''}
    <div class="grid half"><div><h3>원칙 기준 행동 후보</h3><ul class="list">${(o.candidates || []).map((c) => `<li><b>${esc(c.do)}</b><br><span class="sub">${esc(c.when)}</span></li>`).join('') || '<li class="sub">없음 — 지금은 지켜보기</li>'}</ul></div>
      <div><h3>지금 하지 말 것</h3><ul class="list">${(o.dont || []).map((x) => `<li>${esc(x)}</li>`).join('')}</ul></div></div>
    ${(o.rules || []).length ? `<h3>원칙</h3><ul class="list">${o.rules.map((r) => `<li><span class="pill ${r.state === '어긋남' ? 'warn' : 'ok'}">${esc(r.state)}</span> ${esc(r.rule)} <span class="sub">${esc(r.note || '')}</span></li>`).join('')}</ul>` : ''}
    ${(o.next || []).length ? `<h3>다음에 볼 것</h3><ul class="list">${o.next.map((n) => `<li><b class="num">${esc(n.date)}</b> ${esc(n.what)}</li>`).join('')}</ul>` : ''}
    <p class="cap" style="margin-top:12px">투자 권유가 아니라 석스님 원칙과 받은 자료로 정리한 점검표예요.</p></section>`;
}

// ------------------------------------------------------------------ 로그인·탭
function renderLogin() {
  main.innerHTML = `<section class="card login"><h1>석스 자산관리사</h1><p class="sub">Seok's Stock과 같은 계정으로 들어가요. 개인 자료는 이 계정 비밀번호로 암호화돼 있어요.</p>
    <form id="lf"><label class="f">아이디<input id="lid" autocomplete="username"></label><label class="f" style="margin-top:8px">비밀번호<input id="lpw" type="password" autocomplete="current-password"></label>
    <p class="note warn" id="lerr" hidden></p><div class="row" style="margin-top:12px"><button class="btn gold" type="submit">들어가기</button><button class="btn" type="button" id="guest">둘러보기(저장 안 됨)</button></div></form></section>`;
  $('#lf').onsubmit = async (e) => {
    e.preventDefault(); const r = await login($('#lid').value, $('#lpw').value, true);
    if (!r.ok) { $('#lerr').hidden = false; $('#lerr').textContent = r.error; return; }
    start();
  };
  $('#guest').onclick = () => { document.body.dataset.guest = '1'; boot(); };
}
function go(t) { location.hash = `#${t}`; }
async function show(t) {
  tab = TABS.includes(t) ? t : 'overview';
  $$('.tabs button').forEach((b) => b.setAttribute('aria-selected', b.dataset.tab === tab));
  H = loadHoldings();
  try { await ({ overview: renderOverview, risk: renderRisk, direction: renderDirection, upload: renderUpload, ledger: renderLedger, backtest: renderBacktest, judge: renderJudge })[tab](); }
  catch (e) { console.error(e); main.innerHTML = `<p class="note warn">화면을 그리다 멈췄어요: ${esc(e.message)}</p>`; }
}
function applyMask() { const on = !!settings().hideAmounts; document.body.classList.toggle('mask', on); $('#hideBtn').setAttribute('aria-pressed', on); }
async function boot() {
  W = loadW(); applyMask();
  const u = currentUser();
  $('#userBtn').textContent = u ? u.name : (document.body.dataset.guest ? '둘러보는 중' : '로그인');
  $('#userBtn').onclick = () => { if (!u) { location.reload(); return; } if ($('#userBtn').dataset.sure) logout(true); else { $('#userBtn').dataset.sure = '1'; $('#userBtn').textContent = '한 번 더 누르면 로그아웃'; setTimeout(() => { delete $('#userBtn').dataset.sure; $('#userBtn').textContent = u.name; }, 3000); } };
  $('#hideBtn').onclick = () => { saveSettings({ hideAmounts: !settings().hideAmounts }); applyMask(); };
  $$('.tabs button').forEach((b) => b.onclick = () => go(b.dataset.tab));
  window.onhashchange = () => show(location.hash.slice(1));
  await show(location.hash.slice(1) || 'overview');
}
async function start() {
  main.innerHTML = '<p class="loading">시세와 금고를 여는 중…</p>';
  try { await loadUniverse(); } catch (e) { main.innerHTML = `<p class="note warn">시세 목록을 못 불러왔어요. 새로 고침해 주세요. (${esc(e.message)})</p>`; return; }
  try { AXES = await (await fetch('/core/thesis/axes.json', { cache: 'no-cache' })).json(); } catch { AXES = {}; }
  ensureKrAll().catch(() => {});
  refreshFx().catch(() => {});
  await boot();
}
(async () => {
  const u = await restoreSession();
  if (!u) { try { await loadUniverse(); AXES = await (await fetch('/core/thesis/axes.json')).json().catch(() => ({})); } catch { /* 아래 */ } renderLogin(); return; }
  start();
})();
