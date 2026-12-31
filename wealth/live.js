/* 자산관리사 지금 값(12/15 석스님 06:27 "추천 수익률, 시세, 행동요령 모두 시세 빠르게 반영하는 걸로 교체").
   우리 서버 시세(picker-api /quote — 야후 1분 묶음, 장중이면 토스 웹소켓 값이 먼저 들어간 공동 시세 풀과 같은 길)를 1분마다 받아
   보유·걸어 둔 트리거 대상·추천 포트·비교 지수 모두 한 곳(LQ)에 둔다. 다른 모듈을 import하지 않는다(모듈 두 벌 막기).
   줄 중간 // 주석 금지(지침). 종목·숫자를 이 파일에 적지 않는다. */

export const QSRV = 'https://picker-api.3-34-169-45.sslip.io';
export const LQ = new Map();
let lastAt = 0;
const KR = /^\d[0-9A-Z]{5}$/;

/* 화면 키 → 야후 기호: Stock 시세 목록 y가 있으면 그것, 국내 6자리는 .KS, 미국 점(BRK.B)은 줄표 */
export function ysym(k, info) {
  const s = String(k || '').trim().toUpperCase();
  if (info?.y) return String(info.y).toUpperCase();
  if (KR.test(s)) return `${s}.KS`;
  return s.replace(/\./g, '-');
}
const ymd = (sec, tz) => {
  const o = Object.fromEntries(new Intl.DateTimeFormat('en-US', { timeZone: tz, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date(sec * 1000)).map((x) => [x.type, x.value]));
  return `${o.year}-${o.month}-${o.day}`;
};

/* keys 받기 — info(k)는 Stock 시세 목록 항목(없으면 null). 서버가 안 되면 있던 값 그대로. 묶음은 나란히 받고, 8초 안에 답이 없으면 이번은 접는다(다음 차례를 막지 않게) */
export async function pull(keys, info = () => null) {
  if (location.origin !== 'https://seoks.app') return 0;
  const want = [...new Set(keys.filter(Boolean).map((k) => String(k).trim()).filter((k) => /^[A-Za-z0-9][A-Za-z0-9._\-^=]{0,14}$/.test(k) && !/^CASH/i.test(k)))];
  const Y = new Map(want.map((k) => [k, ysym(k, info(k))])), part = [];
  for (let i = 0; i < want.length; i += 100) part.push(want.slice(i, i + 100));
  let n = 0;
  await Promise.all(part.map(async (L) => {
    try {
      const q = (await (await fetch(`${QSRV}/quote?t=${encodeURIComponent([...new Set(L.map((k) => Y.get(k)))].join(','))}`, { cache: 'no-store', signal: AbortSignal.timeout(8000) })).json()).q || {};
      for (const k of L) {
        const y = Y.get(k), v = q[y], K = k.toUpperCase();
        if (!v || !(v[0] > 0) || !v[2] || (LQ.get(K)?.at || 0) > v[2]) continue;
        const tz = /\.(KS|KQ)$/.test(y) ? 'Asia/Seoul' : 'America/New_York';
        LQ.set(K, { p: +v[0], pc: v[3] > 0 ? +v[3] : null, at: +v[2], d: ymd(+v[2], tz), y });
        n += 1;
      }
    } catch (e) { /* 서버가 안 되면 저장된 값 */ }
  }));
  if (n) lastAt = Date.now();
  return n;
}
export const live = (k) => LQ.get(String(k || '').trim().toUpperCase()) || null;
export const liveAt = () => lastAt;
export function hm(sec) {
  if (!sec) return '';
  return new Intl.DateTimeFormat('ko-KR', { timeZone: 'Asia/Seoul', hour: '2-digit', minute: '2-digit', hour12: false }).format(new Date(sec * 1000));
}

/* ------------------------------------------------------------------ 행동 요령 — 지금 값으로 다시 잰 거리·단계·말
   서버 core/wealth/trigger_watch.py measure·stage_of·say_of와 같은 규칙(시험 core/wealth/test_live.mjs). */
export const NEAR_PCT = 3, PAST_PCT = 5;
export const STAGE_KO = { far: '기다림', near: '준비', hit: '지금', past: '지나침', back: '되돌아옴', watch: '직접 확인' };
export const SAY_DEFAULT = {
  far: '{lv}까지 {d}% {way} — 지금은 아무것도 안 함. 닿으면: {action}',
  near: '선까지 {d}%({lv}) — 주문을 미리 준비{plan}. 닿으면 바로: {action}',
  hit: '선에 닿음({now}) — 지금 할 일: {action}',
  past: '선({lv})은 이미 지났고 지금 {now} — 안 했으면 지금: {action}. 했으면 더 하지 않음(더 하려면 새 판단)',   // 12/18 쉬운 말(선과 지금 값을 나란히)
  back: '발동 뒤 선 밖으로 {d}% 되돌아옴({now}) — 했으면 그대로, 안 했으면 다시 닿을 때: {action}',
  watch: '코드로 확인할 수 없는 조건 — 숫자가 나오면 판단 쪽에서 기록함. 그때 할 일: {action}',
};
const g = (v) => String(+(+v).toPrecision(12));
export function planOf(t) {
  const f = t.from_pct, to = t.to_pct;
  if (f == null || to == null || !isFinite(+f) || !isFinite(+to)) return '';
  return `(${t.account ? `${t.account} ` : ''}${g(f)}%→${g(to)}%)`;
}
/* 서버 measure에 지금 값을 얹음 — 가격 문턱(level)은 서버 것(이동평균·고점 선은 하루 한 번 바뀜), 가격대는 lo·hi로 다시 */
export function liveMeasure(t, q) {
  const m = t?.measure || {};
  if (!q || !(q.p > 0) || m.kind !== 'price') return m;
  const ty = t.cond?.type, p = q.p;
  let lv = m.level;
  if (ty === 'price_range' && m.lo != null && m.hi != null) lv = p > m.hi ? m.hi : p < m.lo ? m.lo : p;
  if (lv == null) return m;
  const dist = Math.round((lv / p - 1) * 1000) / 10;
  return { ...m, now: p, level: lv, dist_pct: dist, vol_x: m.vol ? Math.round((Math.abs(dist) / m.vol) * 100) / 100 : m.vol_x, live: true, at: q.at };
}
export function reached(cond, m) {
  if (!cond || typeof cond !== 'object' || m?.kind !== 'price' || m.now == null) return null;
  const p = +m.now, ty = cond.type;
  if (ty === 'price_range' && m.lo != null && m.hi != null) return m.lo <= p && p <= m.hi;
  if (m.level == null) return null;
  if (ty === 'price_above' || (ty === 'ma_gap' && ['>=', '>', 'ge', '이상'].includes(cond.op || '>='))) return p >= +m.level;
  return p <= +m.level;
}
export function stageOf(t, m) {
  if (!m || m.kind !== 'price' || m.now == null || m.dist_pct == null) return ['watch', null];
  const d = +m.dist_pct, r = reached(t.cond, m), fired = /발동/.test(t.state || '');
  if (fired && t.fired_say) return ['past', r && m.level ? Math.round(Math.abs((m.now / m.level - 1) * 100) * 10) / 10 : 0];
  if (r) {
    const over = t.cond?.type === 'price_range' || !m.level ? 0 : Math.round(Math.abs((m.now / m.level - 1) * 100) * 1e9) / 1e9;
    const pp = +(t.past_pct || PAST_PCT) || PAST_PCT;
    if (!fired) return ['near', Math.round(over * 10) / 10];
    return [over >= pp ? 'past' : 'hit', Math.round(over * 10) / 10];
  }
  if (fired) return ['back', Math.abs(d)];
  return [Math.abs(d) <= NEAR_PCT ? 'near' : 'far', Math.abs(d)];
}
const fmt = (v) => {
  if (v == null || !isFinite(+v)) return '?';
  const x = +v;
  return Math.abs(x) >= 1000 ? x.toLocaleString('en-US', { maximumFractionDigits: 0 }) : x.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
};
/* 선에는 닿았지만 아직 발동이 아님 = 약속한 조건이 남음 — '지금 할 일'이라고 하지 않음(서버 trigger_watch.touch_say와 같게, 12/22) */
const touchSay = (t, m) => {
  const left = (Array.isArray(t.checks) ? t.checks : []).filter((c) => c && c.ok !== true).map((c) => String(c.text || ''));
  return `선에는 닿음(${fmt(m?.now)}) — 아직 할 일 아님.${left.length ? ` 남은 확인: ${left.slice(0, 3).join(' / ')}` : ''}`;
};
export function sayOf(t, m, st, d) {
  if (t.state === '확인 필요') return t.check_why || '선에 닿았지만 약속한 조건을 모두 확인하지 못함 — 아직 사고팔지 마세요';
  if (t.fired_say && /발동/.test(t.state || '')) return t.fired_say;   // '지나침' 말로 울린 것은 값이 되돌아와도 그 말 그대로(서버와 같게)
  if (st == null) [st, d] = stageOf(t, m);
  if (!/발동/.test(t.state || '') && m?.kind === 'price' && m.now != null && reached(t.cond, m)) return touchSay(t, m);
  if (/발동/.test(t.state || '') && st === 'watch') { st = 'hit'; d = 0; }
  let tpl = (t.say && typeof t.say === 'object' && t.say[st]) || SAY_DEFAULT[st] || '';
  if (st === 'hit') tpl = SAY_DEFAULT.hit;   // 닿았을 때의 할 일은 action 하나(서버 say_of와 같게)
  const lv = m?.lo != null && m?.hi != null ? `${fmt(m.lo)}~${fmt(m.hi)}` : m?.level != null ? fmt(m.level) : '?';
  const way = m?.dist_pct != null && m.dist_pct > 0 ? '더 올라야' : '더 내려야';
  const V = { d: (d || 0).toFixed(1), lv, now: fmt(m?.now), action: String(t.action || '(할 일 칸 비어 있음)'), way, plan: planOf(t) };
  return tpl.replace(/\{(d|lv|now|action|way|plan)\}/g, (_, k) => V[k]);
}

/* ------------------------------------------------------------------ 추천 수익률 — 서버 비교(perf.model.compare)에 오늘 점을 얹음
   항목마다 lw(기준일 종가 기준 비중, 현금 몫 = 1 − 합)·lp(기준일 종가)가 있으면: 끝값 × (현금 몫 + Σ lw × 지금 값/lp).
   지금 값이 기준일보다 새 거래일 것일 때만. 비중 10% 넘게 지금 값이 없으면 그 항목은 얹지 않음(반쪽 수익률 막기). */
export function liveDoc(doc, q = live) {
  if (!doc || !Array.isArray(doc.items) || !doc.items.length || !doc.asof) return doc;
  let day = null, at = 0;
  const add = new Map();
  for (const it of doc.items) {
    if (!it.lw || !it.lp || (it.asof && it.asof !== doc.asof) || !Array.isArray(it.v) || !it.v.length) continue;
    let f = 0, miss = 0, sw = 0, dd = null;
    for (const [k, w] of Object.entries(it.lw)) {
      sw += w;
      const x = q(k), p0 = it.lp[k];
      if (x && x.d > doc.asof && p0 > 0) { f += w * (x.p / p0); dd = dd && dd > x.d ? dd : x.d; at = Math.max(at, x.at || 0); } else { f += w; miss += w; }
    }
    if (!dd || miss > 0.1 * Math.max(sw, 1e-9)) continue;
    f += Math.max(0, 1 - sw);
    add.set(it.id, { v: Math.round(it.v.at(-1) * f * 1000) / 1000, d: dd });
    day = day && day > dd ? day : dd;
  }
  if (!add.size) return doc;
  const items = doc.items.map((it) => {
    const a = add.get(it.id);
    return a && a.d === day ? { ...it, v: [...it.v, a.v], asof: day, live: true } : it;
  });
  return { ...doc, dates: [...doc.dates, day], asof: day, items, fresh: true, next_close: null, live: { at, day, base: doc.asof, n: [...add.values()].filter((a) => a.d === day).length } };
}
