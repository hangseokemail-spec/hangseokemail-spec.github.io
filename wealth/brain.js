// 자산관리사의 '머리' — 판단에 넣을 자료 모으기 + 매매 습관 계산 + 단계 판단(오퍼스 → 협의체 → top)
// 2026-12-08 석스님: "이런 류의 판단은 최소 오퍼스급으로.. 오퍼스가 확실히 모르겠다고 하면 협의체.. 협의체가 답이 없다고 하면 fable까지"
// 모델 이름은 박지 않고 /core/models/roles.json 등급(judge·top)을 읽는다.
import { settings } from '../stock/js/ui/dom.js';
import { loadPx, assetInfo } from '../stock/js/core/data.js';

const DAY = 86400000;
const isoDay = (s) => Math.round(Date.parse(`${s}T00:00:00Z`) / DAY);
const r1 = (x, d = 1) => (x == null || !isFinite(x) ? null : +x.toFixed(d));
const pctv = (x) => r1(x * 100);

// ------------------------------------------------------------------ 모델
let ROLES = null;
export async function roles() {
  if (ROLES) return ROLES;
  try { const j = await (await fetch('/core/models/roles.json', { cache: 'no-cache' })).json(); ROLES = { judge: j.tiers.judge.model, top: j.tiers.top.model, work: j.tiers.work.model }; }
  catch { ROLES = { judge: 'claude-opus-5-5', top: 'claude-fable-5-2', work: 'claude-sonnet-5-5' }; }
  return ROLES;
}
// 12/9 석스님 "가족 전체 판단받기도 안되고 … 매매분석 받기도 잘 안되고" — 원인: 긴 한국어 JSON을 글로 받으면 따옴표 하나에 깨짐
// (Expected ',' after array element). 그래서 답을 '도구 입력'으로 받아(서버가 JSON을 맞춰 줌) 깨질 수 없게 하고,
// 붐빔(429·529)은 한 번 다시, 길이 끊김은 더 길게 한 번 다시. 글로 온 답은 고쳐 읽기 → 그래도 안 되면 '이 JSON 고쳐 줘' 한 번.
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
function parseLoose(txt) {
  const m = txt.match(/```(?:json)?\s*([\s\S]*?)```/) || [null, txt];
  const i = m[1].indexOf('{'), k = m[1].lastIndexOf('}');
  const raw = m[1].slice(i, k + 1);
  try { return JSON.parse(raw); } catch { /* 고쳐 읽기 */ }
  return JSON.parse(raw.replace(/,\s*([}\]])/g, '$1').replace(/[\u201c\u201d]/g, '"'));
}
async function post(body, tries = 3) {
  const s = settings();
  if (!s.apiKey) throw new Error('Claude API 키가 없어요');
  for (let n = 1; ; n++) {
    let r;
    try { r = await fetch('https://api.anthropic.com/v1/messages', { method: 'POST', headers: { 'x-api-key': s.apiKey, 'anthropic-version': '2023-06-01', 'content-type': 'application/json', 'anthropic-dangerous-direct-browser-access': 'true' }, body: JSON.stringify(body) }); }
    catch (e) { if (n < tries) { await sleep(2500 * n); continue; } throw new Error('Claude에 닿지 못했어요(인터넷·화면 꺼짐). 다시 눌러 주세요'); }
    if (r.ok) return r.json();
    const t = await r.text().catch(() => '');
    if (r.status === 401) throw new Error('API 키가 맞지 않아요');
    if ([429, 500, 502, 503, 529].includes(r.status) && n < tries) { await sleep(4000 * n); continue; }
    throw new Error(`API 오류 ${r.status} (${body.model}) ${t.slice(0, 140)}`);
  }
}
export async function callClaude({ model, system, content, maxTokens = 8000 }) {
  const ask = async (mt) => post({ model, max_tokens: mt, system: [{ type: 'text', text: `${system}\n\n답은 반드시 answer 도구 하나로, 위 스키마 칸 그대로 넣는다.`, cache_control: { type: 'ephemeral' } }], messages: [{ role: 'user', content }],
    tools: [{ name: 'answer', description: '결과(위 스키마의 JSON 객체)', input_schema: { type: 'object', additionalProperties: true } }], tool_choice: { type: 'tool', name: 'answer' } });
  let j = await ask(maxTokens);
  if (j.stop_reason === 'max_tokens') j = await ask(Math.min(16000, Math.round(maxTokens * 1.8)));
  const tu = (j.content || []).find((c) => c.type === 'tool_use');
  if (tu && tu.input && typeof tu.input === 'object' && Object.keys(tu.input).length) return { out: tu.input, model };
  const txt = (j.content || []).map((c) => c.text || '').join('');
  try { return { out: parseLoose(txt), model }; } catch { /* 한 번 고쳐 받기 */ }
  const fx = await post({ model, max_tokens: maxTokens, messages: [{ role: 'user', content: `아래 글을 같은 내용의 올바른 JSON 객체 하나로만 다시 써라(설명 없이).\n\n${txt.slice(0, 30000)}` }] });
  return { out: parseLoose((fx.content || []).map((c) => c.text || '').join('')), model };
}

// ------------------------------------------------------------------ 단계 판단
const LENSES = [
  ['차트·수급', '가격 추세(이동평균·상대강도·고점 대비)·변동성·공매도 비중·시장 폭과 심리 숫자를 중심으로 본다. 다른 쪽은 참고만.'],
  ['실적·밸류·소식', '분기 실적 흐름(매출·영업이익률·현금흐름·설비투자)·실적 일정·오늘 브리프 기사·논리 카드를 중심으로 본다.'],
  ['원칙·습관·반론', '석스님의 세 축 배분 원칙·매매 규칙·지금까지 매매 습관(실수 패턴)과 가장 센 반론을 중심으로 본다. 뇌동매매인지 먼저 의심한다.'],
];
const dir = (v) => (/^(한다|산다|조정|일부)/.test(v || '') ? '+' : /^(하지 않는다|사지 않는다|유지)/.test(v || '') ? '-' : '?');
/** 오퍼스 단독 → (모르면) 협의체 3명 + 의장 → (답이 없으면) top 등급. 각 단계 결과를 path로 남긴다. */
export async function escalate({ system, payload, onStep, minConf = 60 }) {
  const R = await roles();
  const data = `자료(JSON):\n${JSON.stringify(payload)}`;
  const sure = (o) => o && o.verdict && o.verdict !== '보류' && (o.confidence ?? 0) >= minConf;
  const path = [];
  onStep?.(`1단계 — ${R.judge} 단독 판단 중…`);
  const a = await callClaude({ model: R.judge, system, content: data });
  path.push({ stage: '오퍼스 단독', model: a.model, out: a.out });
  if (sure(a.out)) return { final: a.out, path, by: '오퍼스 단독' };
  onStep?.(`2단계 — 확신 ${a.out.confidence ?? '?'}·${a.out.verdict || '?'} → 협의체 3명이 나눠 보는 중…`);
  const settled = await Promise.allSettled(LENSES.map(async ([name, focus]) => {
    const v = await callClaude({ model: R.judge, system: `${system}\n\n너는 협의체 위원 '${name}'이다. ${focus} 결론과 확신은 네 관점에서 따로 낸다.`, content: `${data}\n\n1단계 단독 의견(참고, 따라가지 말 것):\n${JSON.stringify(a.out)}` });
    return { lens: name, out: v.out };
  }));
  const votes = settled.filter((x) => x.status === 'fulfilled').map((x) => x.value);
  if (!votes.length) throw new Error(`협의체 위원 모두 실패 — ${settled[0].reason?.message || ''}`);
  path.push({ stage: '협의체', model: R.judge, votes });
  onStep?.('2단계 — 의장이 세 의견을 모으는 중…');
  const c = await callClaude({ model: R.judge, system: `${system}\n\n너는 협의체 의장이다. 세 위원 의견의 맞는 근거만 모아 하나의 결론을 낸다. 위원끼리 갈린 지점과 그 이유를 'split' 칸에 한 줄로 쓴다(없으면 null).`, content: `${data}\n\n위원 의견:\n${JSON.stringify(votes)}` });
  path.push({ stage: '협의체 의장', model: c.model, out: c.out });
  const ds = votes.map((v) => dir(v.out.verdict)), agree = Math.max(ds.filter((d) => d === '+').length, ds.filter((d) => d === '-').length);
  if (sure(c.out) && agree >= 2) return { final: c.out, path, by: '협의체' };
  onStep?.(`3단계 — 협의체도 답이 갈림(의장 확신 ${c.out.confidence ?? '?'}) → ${R.top} 최종 판단 중…`);
  const f = await callClaude({ model: R.top, system: `${system}\n\n너는 최종 판단자다. 앞 단계(단독·협의체·의장)가 결론을 못 냈다. 모든 의견을 다시 따져 최종 결론을 낸다. 그래도 자료가 모자라면 verdict를 '보류'로 두고, 무엇이 확인되면 어느 쪽인지 'plan'에 조건으로 쓴다.`, content: `${data}\n\n앞 단계 의견:\n${JSON.stringify({ solo: a.out, council: votes, chair: c.out })}`, maxTokens: 6000 });
  path.push({ stage: '최종(top)', model: f.model, out: f.out });
  return { final: f.out, path, by: '최종(top)' };
}

// ------------------------------------------------------------------ 차트(공동 시세 DB)
const idxAt = (day, d) => { let lo = 0, hi = day.length - 1, ans = -1; while (lo <= hi) { const m = (lo + hi) >> 1; if (day[m] <= d) { ans = m; lo = m + 1; } else hi = m - 1; } return ans; };
const sma = (c, i, n) => { if (i < n - 1) return null; let s = 0; for (let j = i - n + 1; j <= i; j++) s += c[j]; return s / n; };
function rsi(c, i, n = 14) { if (i < n) return null; let g = 0, l = 0; for (let j = i - n + 1; j <= i; j++) { const d = c[j] - c[j - 1]; if (d > 0) g += d; else l -= d; } return l === 0 ? 100 : 100 - 100 / (1 + g / l); }
export async function tech(key) {
  let p; try { p = await loadPx(key); } catch { return null; }
  const c = p.close, n = c.length, i = n - 1;
  if (n < 30) return null;
  const back = (k) => c[Math.max(0, i - k)];
  let hi = 0, lo = Infinity; for (let j = Math.max(0, i - 251); j <= i; j++) { hi = Math.max(hi, c[j]); lo = Math.min(lo, c[j]); }
  let peak = 0, mdd = 0; for (let j = Math.max(0, i - 251); j <= i; j++) { peak = Math.max(peak, c[j]); mdd = Math.min(mdd, c[j] / peak - 1); }
  let v = 0; for (let j = i - 19; j <= i; j++) { const x = Math.log(c[j] / c[j - 1]); v += x * x; }
  const ma = (k) => { const m = sma(c, i, k); return m ? pctv(c[i] / m - 1) : null; };
  let qqq = null; try { const q = await loadPx('QQQ'); const qi = q.close.length - 1; qqq = q.close[qi] / q.close[Math.max(0, qi - 63)] - 1; } catch { /* 없음 */ }
  const m3 = c[i] / back(63) - 1;
  return { key, name: assetInfo(key)?.n || key, asof: new Date(p.day[i] * DAY).toISOString().slice(0, 10), last: r1(c[i], 2), ret_pct: { d1: pctv(c[i] / back(1) - 1), w1: pctv(c[i] / back(5) - 1), m1: pctv(c[i] / back(21) - 1), m3: pctv(m3), m6: pctv(c[i] / back(126) - 1), y1: pctv(c[i] / back(252) - 1) }, vs_ma_pct: { ma20: ma(20), ma50: ma(50), ma150: ma(150), ma200: ma(200) }, rsi14: r1(rsi(c, i)), from_52w_high_pct: pctv(c[i] / hi - 1), from_52w_low_pct: pctv(c[i] / lo - 1), mdd_1y_pct: pctv(mdd), vol20_ann_pct: pctv(Math.sqrt(v / 20 * 252)), rel_vs_qqq_3m_pp: qqq == null ? null : pctv(m3 - qqq) };
}

// ------------------------------------------------------------------ 실적(Stock 펀더멘털 — 미국 SEC 분기)
let FUND = null;
export async function fundamentals(key) {
  if (!/^[A-Z.\-]+$/.test(key)) return null;
  if (!FUND) { try { FUND = await (await fetch('/stock/data/fund/US_STOCK.json')).json(); } catch { FUND = { t: {} }; } }
  const x = FUND.t?.[key]; if (!x?.q?.length) return null;
  const F = FUND.fields; const col = (n) => F.indexOf(n);
  const q = x.q.slice(-9);
  const g = (row, n) => row[col(n)];
  const rows = q.map((r, j) => {
    const prev = j >= 4 ? q[j - 4] : null;
    const rev = g(r, 'rev'), oi = g(r, 'oi');
    return { end: String(g(r, 'end')).replace(/(\d{4})(\d\d)(\d\d)/, '$1-$2-$3'), rev_bn: rev == null ? null : r1(rev / 1e9, 2), rev_yoy_pct: prev && g(prev, 'rev') ? pctv(rev / g(prev, 'rev') - 1) : null, op_margin_pct: rev && oi != null ? pctv(oi / rev) : null, eps: g(r, 'eps'), cfo_bn: g(r, 'cfo') == null ? null : r1(g(r, 'cfo') / 1e9, 2), capex_bn: g(r, 'capex') == null ? null : r1(g(r, 'capex') / 1e9, 2) };
  });
  return { src: 'SEC 분기(Seok\'s Stock 펀더멘털)', updated: x.at, quarters: rows.slice(-5) };
}

// ------------------------------------------------------------------ 심리(공개 시리즈)
let SENT = null;
export async function sentiment(brief) {
  if (SENT) return SENT;
  const last = async (f) => { try { const j = await (await fetch(`/core/series/${f}.json`, { cache: 'no-cache' })).json(); const k = j.last || Object.keys(j.data || {}).sort().pop(); return { asof: k, v: j.data?.[k] }; } catch { return null; } };
  const [br, cb, sh] = await Promise.all([last('us_breadth'), last('us_cboe'), last('us_short')]);
  const vix = Object.values(brief?.nums || {}).find((n) => n.label === 'VIX');
  SENT = { vix: vix ? { v: vix.v, asof: vix.asof } : null, breadth: br && { asof: br.asof, spx_above200_pct: br.v?.spx?.a200, spx_above50_pct: br.v?.spx?.a50, spx_nh_minus_nl: br.v?.spx?.nhnl, ndx_above200_pct: br.v?.ndx?.a200, ndx_above50_pct: br.v?.ndx?.a50 }, putcall: cb && { asof: cb.asof, total: cb.v?.pc?.total, equity: cb.v?.pc?.equity, skew: cb.v?.skew }, short_mkt_pct: sh?.v?.mkt ?? null, _short: sh?.v?.top || {} };
  return SENT;
}

// ------------------------------------------------------------------ 매매 습관(거래 기록 → FIFO 짝짓기 + 앞뒤 가격)
export async function tradeStats(tx) {
  const list = tx.filter((t) => (t.side === 'buy' || t.side === 'sell') && t.key && t.qty > 0 && t.date).slice().sort((a, b) => a.date.localeCompare(b.date));
  if (!list.length) return null;
  const lots = {}, closed = [], ctxBuy = [], ctxSell = [];
  const pxCache = {};
  const px = async (k) => { if (!(k in pxCache)) { try { pxCache[k] = await loadPx(k); } catch { pxCache[k] = null; } } return pxCache[k]; };
  const keys = ['QQQ', ...new Set(list.map((t) => t.key))];
  for (let i = 0; i < keys.length; i += 8) await Promise.all(keys.slice(i, i + 8).map(px)); // 12/9 한 종목씩 받아 40초 걸리던 것
  const q = await px('QQQ');
  const around = (p, d, back, fwd) => { if (!p) return null; const i = idxAt(p.day, d); if (i < 0) return null; const c = p.close; const o = { pre1m: i >= 21 ? c[i] / c[i - 21] - 1 : null, ma50: sma(c, i, 50) ? c[i] / sma(c, i, 50) - 1 : null, hi52: (() => { let h = 0; for (let j = Math.max(0, i - 251); j <= i; j++) h = Math.max(h, c[j]); return c[i] / h - 1; })(), day: i ? c[i] / c[i - 1] - 1 : null }; if (fwd) { o.post1m = i + 21 < c.length ? c[i + 21] / c[i] - 1 : null; o.post3m = i + 63 < c.length ? c[i + 63] / c[i] - 1 : null; } return o; };
  for (const t of list) {
    const d = isoDay(t.date), p = await px(t.key), cx = around(p, d, true, true), qd = around(q, d, false, false);
    const price = t.price || (p ? p.close[Math.max(0, idxAt(p.day, d))] : null);
    if (t.side === 'buy') { (lots[t.key] ||= []).push({ date: t.date, d, px: price, qty: t.qty }); ctxBuy.push({ key: t.key, date: t.date, ...cx, qqqDay: qd?.day ?? null }); }
    else {
      ctxSell.push({ key: t.key, date: t.date, ...cx, qqqDay: qd?.day ?? null });
      let left = t.qty; const L = lots[t.key] || [];
      while (left > 1e-9 && L.length) { const lot = L[0], m = Math.min(left, lot.qty); if (lot.px && price) closed.push({ key: t.key, buy: lot.date, sell: t.date, ret: price / lot.px - 1, days: d - lot.d, qty: m }); lot.qty -= m; left -= m; if (lot.qty <= 1e-9) L.shift(); }
    }
  }
  const med = (a) => { if (!a.length) return null; const s = a.slice().sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
  const avg = (a) => (a.length ? a.reduce((s, x) => s + x, 0) / a.length : null);
  const wins = closed.filter((c) => c.ret > 0), loss = closed.filter((c) => c.ret <= 0);
  const span = (isoDay(list[list.length - 1].date) - isoDay(list[0].date)) / 30.4 || 1;
  const cnt = {}; list.forEach((t) => { cnt[t.key] = (cnt[t.key] || 0) + 1; });
  const share = (arr, f) => { const a = arr.filter((x) => f(x) != null); return a.length ? r1(a.filter((x) => f(x)).length / a.length * 100) : null; };
  const pick = (arr, k) => arr.map((x) => x[k]).filter((v) => v != null);
  return {
    period: `${list[0].date} ~ ${list[list.length - 1].date}`, months: r1(span), trades: list.length, buys: list.filter((t) => t.side === 'buy').length, sells: list.filter((t) => t.side === 'sell').length, per_month: r1(list.length / span),
    tickers: Object.keys(cnt).length, most_traded: Object.entries(cnt).sort((a, b) => b[1] - a[1]).slice(0, 8),
    realized: { n: closed.length, win_rate_pct: closed.length ? r1(wins.length / closed.length * 100) : null, avg_win_pct: pctv(avg(pick(wins, 'ret'))), avg_loss_pct: pctv(avg(pick(loss, 'ret'))), median_hold_days_win: med(pick(wins, 'days')), median_hold_days_loss: med(pick(loss, 'days')), best: closed.slice().sort((a, b) => b.ret - a.ret).slice(0, 3).map((c) => [c.key, pctv(c.ret), c.days]), worst: closed.slice().sort((a, b) => a.ret - b.ret).slice(0, 3).map((c) => [c.key, pctv(c.ret), c.days]) },
    buy_context: { n: ctxBuy.length, after_1m_rally_over10_pct: share(ctxBuy, (x) => (x.pre1m == null ? null : x.pre1m > 0.1)), after_1m_drop_over10_pct: share(ctxBuy, (x) => (x.pre1m == null ? null : x.pre1m < -0.1)), above_ma50_pct: share(ctxBuy, (x) => (x.ma50 == null ? null : x.ma50 > 0)), within5_of_52w_high_pct: share(ctxBuy, (x) => (x.hi52 == null ? null : x.hi52 > -0.05)), median_post1m_pct: pctv(med(pick(ctxBuy, 'post1m'))), median_post3m_pct: pctv(med(pick(ctxBuy, 'post3m'))) },
    sell_context: { n: ctxSell.length, on_qqq_down2_day_pct: share(ctxSell, (x) => (x.qqqDay == null ? null : x.qqqDay < -0.02)), after_1m_drop_over10_pct: share(ctxSell, (x) => (x.pre1m == null ? null : x.pre1m < -0.1)), below_ma50_pct: share(ctxSell, (x) => (x.ma50 == null ? null : x.ma50 < 0)), median_post1m_pct: pctv(med(pick(ctxSell, 'post1m'))), median_post3m_pct: pctv(med(pick(ctxSell, 'post3m'))), rose_10pct_within_3m_after_sell_pct: share(ctxSell, (x) => (x.post3m == null ? null : x.post3m > 0.1)) },
    _note: '수익률은 거래 단가(없으면 그날 종가) 기준 FIFO, 수수료·환율 제외. 앞뒤 가격은 공동 시세 DB.',
  };
}
