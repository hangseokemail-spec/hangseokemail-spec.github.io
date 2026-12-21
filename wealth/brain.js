// 자산관리사의 '머리' — 판단에 넣을 자료 모으기 + 단계 판단(오퍼스 → 협의체 → top)
// 2026-12-08 석스님: "이런 류의 판단은 최소 오퍼스급으로.. 오퍼스가 확실히 모르겠다고 하면 협의체.. 협의체가 답이 없다고 하면 fable까지"
// 모델 이름은 박지 않고 /core/models/roles.json 등급(judge·top)을 읽는다.
import { settings } from '../stock/js/ui/dom.js';
import { loadPx, assetInfo } from '../stock/js/core/data.js';

const DAY = 86400000;
const r1 = (x, d = 1) => (x == null || !isFinite(x) ? null : +x.toFixed(d));
const pctv = (x) => r1(x * 100);

// ------------------------------------------------------------------ 모델
let ROLES = null;
export async function roles() {
  if (ROLES) return ROLES;
  try { const j = await (await fetch('/core/models/roles.json', { cache: 'no-cache' })).json(); ROLES = { judge: j.tiers.judge.model, top: j.tiers.top.model, work: j.tiers.work.model }; }
  catch { ROLES = { judge: 'claude-opus-5-6', top: 'claude-fable-5-2', work: 'claude-sonnet-5-5' }; }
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
/* 12/17 석스님 "AI 키 공용 방식은 앞으로 만드는 모든 곳에 적용" — 먼저 서버 공용 키 길(/api/wealth/claude, 잠금 쿠키),
   서버가 잠겨 있거나 키가 없을 때만 이 기기에 넣어 둔 키로(있으면). 화면에서 키를 넣으라고 하지 않는다. */
async function viaServer(body, tries) {
  for (let n = 1; ; n++) {
    let r;
    try { r = await fetch('/api/wealth/claude', { method: 'POST', credentials: 'include', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }); }
    catch (e) { if (n < tries) { await sleep(2500 * n); continue; } throw new Error('Claude에 닿지 못했어요(인터넷·화면 꺼짐). 다시 눌러 주세요'); }
    if (r.ok) return r.json();
    const j = await r.json().catch(() => ({}));
    if (r.status === 401 || r.status === 404 || (r.status === 503 && /공용 키|코드/.test(j.error || ''))) return null; /* 이 길을 못 씀 → 기기 키 */
    if ([429, 500, 502, 503, 504, 529].includes(r.status) && n < tries) { await sleep(4000 * n); continue; }
    throw new Error(`${j.error || 'API 오류'} ${r.status} (${body.model})`);
  }
}
async function post(body, tries = 3) {
  const srv = await viaServer(body, tries);
  if (srv) return srv;
  const s = settings();
  if (!s.apiKey) throw new Error('이 기기는 자산관리사 잠금이 안 풀렸어요 — 비밀번호로 잠금을 풀면 서버가 읽어요');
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
  const ask = async (mt) => post({ model, max_tokens: mt, system: [{ type: 'text', text: `${system}\n\n답은 다른 말 없이 반드시 answer 도구를 한 번 불러, 위 스키마 칸 그대로 넣는다.`, cache_control: { type: 'ephemeral' } }], messages: [{ role: 'user', content }],
    tools: [{ name: 'answer', description: '결과(위 스키마의 JSON 객체)', input_schema: { type: 'object', additionalProperties: true } }], tool_choice: { type: 'auto' } }); /* 12/10 오퍼스 5.5·Fable 5.x는 도구 강제(type tool·any)를 400으로 막음 — auto로 두고 answer를 부르라고 글로 시킴, 안 부르면 글 답을 고쳐 읽기 */
  const mt0 = Math.max(maxTokens, 12000); /* 생각(adaptive thinking)도 이 한도 안에서 쓰므로 넉넉히 */
  let j = await ask(mt0);
  if (j.stop_reason === 'max_tokens') j = await ask(32000);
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
  ['쏠림·반론', '겹친 쏠림(같이 움직이는 종목·ETF)·과거 위기 낙폭·석스님 생각과의 거리, 그리고 가장 센 반론을 중심으로 본다. 뇌동매매를 부추기는 판단인지 먼저 의심한다.'],
];
const dir = (v) => (/^괜찮음/.test(v || '') ? '+' : /^(조심|손볼)/.test(v || '') ? '-' : '?');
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

// ------------------------------------------------------------------ 거의 같이 움직이는 짝(겹친 쏠림) — 같은 시장끼리, 최근 1년 날마다 수익률 상관
export async function twins(keys, min = 0.85) {
  const R = {};
  await Promise.all(keys.map(async (k) => { try { const p = await loadPx(k), m = new Map(); for (let i = Math.max(1, p.close.length - 252); i < p.close.length; i++) m.set(p.day[i], p.close[i] / p.close[i - 1] - 1); if (m.size > 60) R[k] = m; } catch { /* 시세 없음 */ } }));
  const ks = keys.filter((k) => R[k]), out = [];
  for (let a = 0; a < ks.length; a++) for (let b = a + 1; b < ks.length; b++) {
    if (assetInfo(ks[a])?.m !== assetInfo(ks[b])?.m) continue;
    const xs = [], ys = []; for (const [d, x] of R[ks[a]]) { const y = R[ks[b]].get(d); if (y != null) { xs.push(x); ys.push(y); } }
    const n = xs.length; if (n < 60) continue;
    const mx = xs.reduce((t, x) => t + x, 0) / n, my = ys.reduce((t, x) => t + x, 0) / n;
    let sxy = 0, sx = 0, sy = 0; for (let i = 0; i < n; i++) { const u = xs[i] - mx, v = ys[i] - my; sxy += u * v; sx += u * u; sy += v * v; }
    const c = sxy / Math.sqrt(sx * sy); if (c >= min) out.push([ks[a], ks[b], +c.toFixed(2)]);
  }
  return out.sort((x, y) => y[2] - x[2]).slice(0, 8);
}
