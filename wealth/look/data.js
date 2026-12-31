/* 자산관리사 새 화면의 자료 모으기 — 장부 거울(BOOK.data)·지금 값(ctx.asset)·허브 공개 시세를 화면이 읽는 한 묶음 D로 바꾼다.
   종목 이름, 금액, 가족의 목표, 글은 모두 비공개 장부에서 온다(글은 장부 wealth/acct/look.json → 거울 look). 이 파일에 적지 않는다.
   글은 쓸 때의 보유(held)와 지금 보유가 같을 때만 쓴다. 다르면 그 계좌는 숫자만 다시 계산해 보인다. */
import { merge, steps, run as runPf } from '../duel.js?v=20261224f';
import { table, inside } from './calc.js?v=2';
import { build } from './cos.js?v=3';

const arr = (x) => (Array.isArray(x) ? x : []), CASH = 'CASH', DAY = 864e5;
const ORDER = ['회사', 'AI·보안', '반도체', '바이오', '채권혼합', '지수', '현금'];
/** 계열: 장부가 적어 준 것이 먼저, 없으면 이름으로 */
export function famOf(t, name, map = {}) {
  if (map[t]) return map[t]; const n = String(name || '');
  if (!/^\d/.test(t) && !/ETF|나스닥|S&P/i.test(n)) return '회사';
  return /채권|국채/.test(n) ? '채권혼합' : /반도체|semi/i.test(n) ? '반도체' : /바이오|헬스/.test(n) ? '바이오' : /AI|보안|LLM/i.test(n) ? 'AI·보안' : '지수';
}
const bare = (n) => String(n || '').replace(/\s*\([^)]*\)\s*$/, '');
const qtyOf = (a) => { const m = {}; for (const h of a.holdings || []) if (+h.qty) m[h.key] = +((m[h.key] || 0) + +h.qty).toFixed(6); return m; };
export const sameHeld = (a, b) => { const k = Object.keys(a || {}), l = Object.keys(b || {}); return k.length === l.length && k.every((t) => Math.abs(a[t] - b[t]) < 1e-6); };
const md = (s) => { const m = /(\d{4})-(\d{2})-(\d{2})/.exec(String(s || '')); return m ? `${+m[2]}월 ${+m[3]}일` : ''; };
export { md as mdOf };

/** 지금 값으로 한 묶음. px = {files, fx, cal} 또는 null(아직 못 받음), ports = 공개 모델 포트 비중, src = 회사 자료 셋(loadCosSrc) */
export function collect(ctx, B, px, ports, now = Date.now(), src = null) {
  const L = B?.look || {}, T = L.acc || {}, nmOf = L.names || {}, full = L.full || {}, view = B?.perf?.acct || {}, etf = B?.etf_look?.etfs || {}, all = ctx.asset('all');
  const old = L.at ? now - Date.parse(L.at) > 4.5 * DAY : true;
  const A = ctx.accounts.map((a) => {
    const rows = arr(ctx.rowsOf(a.id)).filter((r) => r.value > 0), v = ctx.asset(a.id), sum = rows.reduce((s, r) => s + r.value, 0) || 1, cashW = rows.filter((r) => r.isCash).reduce((s, r) => s + r.value, 0), own = rows.filter((r) => !r.isCash);
    const s = own.map((r) => { const n = nmOf[r.key] || bare(ctx.nameK?.(r.key) || r.name); return { id: r.key, w: r.value / sum * 100, fam: famOf(r.key, n, L.fam), nm: n, full: full[r.key] || r.key, etf: !!etf[r.key], day: r.price > 0 && r.prev > 0 ? (r.price / r.prev - 1) * 100 : null }; }).sort((x, y) => ORDER.indexOf(x.fam) - ORDER.indexOf(y.fam) || y.w - x.w);
    if (cashW > 0) s.push({ id: CASH, w: cashW / sum * 100, fam: '현금', nm: '현금', full: '' });
    if (!s.length) s.push({ id: CASH, w: 100, fam: '현금', nm: '현금', full: '' });
    const t = T[a.id] || {}, same = own.length && sameHeld(t.held, qtyOf(a)), kc = own.filter((r) => r.cost > 0), c = kc.reduce((x, r) => x + r.cost, 0), g = kc.reduce((x, r) => x + r.value, 0);
    const o = { id: a.id, raw: a, name: B?.screen?.accounts?.[a.id]?.name || a.name, won: v.total, pl: c ? (g / c - 1) * 100 : null, gain: g - c, dayp: own.length && v.dayPct != null ? v.dayPct * 100 : null, s, co: inside(s, etf, L.same).map((x) => ({ ...x, n: nmOf[x.t] || x.n })), ap: view.accounts?.[a.id] || null };
    return same && !old ? { ...t, ...o } : { ...o, stale: own.length ? (t.held && !same ? '보유가 바뀜' : '글을 새로 씀') : null, why0: same ? 'old' : 'held' };
  });
  const S = all.total || 1, share = (f) => A.reduce((x, a) => x + f(a) * a.won / S, 0), co = {};
  for (const a of A) for (const x of a.co) { const o = (co[x.t] ||= { t: x.t, n: x.n, w: 0, d: 0 }); o.w += x.w * a.won / S; o.d += x.d * a.won / S; }
  const list = Object.values(co).sort((a, b) => b.w - a.w), dayOf = Object.fromEntries(A.flatMap((a) => a.s.map((s) => [s.id, s.day])));
  /* 담은 것마다: 비중과 하루 등락은 지금 값, 글은 장부 */
  const hold = old ? [] : arr(L.hold).map((h) => { const big = share((a) => a.s.filter((s) => h.t.includes(s.id)).reduce((x, s) => x + s.w, 0)), ws = h.t.map((t) => [t, share((a) => a.s.find((s) => s.id === t)?.w || 0)]).filter(([t, w]) => w && dayOf[t] != null), wt = ws.reduce((x, y) => x + y[1], 0); return { ...h, big, w: h.co ? co[h.co]?.w || 0 : big, day: wt ? ws.reduce((x, [t, w]) => x + w * dayOf[t], 0) / wt : null }; }).filter((h) => h.big > 0 || h.w > .5);
  const pfx = perfOf(B?.perf?.duel, A), G = L.goals || {}, V = view.goals || {};
  return { L, old, watch: old && src ? build(list, src, now, dayOf) : null, watching: old && !src, asof: all.stamp, S, A, pl: A.reduce((x, a) => x + (a.gain || 0), 0), all: { co: list.slice(0, 14) }, names: { ...Object.fromEntries(list.map((x) => [x.t, x.n])), ...nmOf },
    day: { won: all.day, pct: all.dayPct == null ? null : all.dayPct * 100, fx: all.byFx, stock: all.byStock, rate: all.fx?.now }, now: old ? [] : arr(L.now), hold, well: old ? [] : arr(L.well).filter((w) => !w.go || !A.find((a) => a.id === w.go)?.stale), src: L.src || {}, goals: { ...G, guess: arr(V.guess), ret: retOf(V.retire, A), kid: Object.fromEntries(Object.entries(V.kids || {}).filter(([, k]) => k && k.at && k.pool != null)) }, perf: pfx, model: modelOf(ports, L), px: px ? Object.fromEntries(A.map((a) => { const k = a.s.filter((s) => s.id !== CASH).map((s) => s.id); return [a.id, k.some((t) => px.files[t]) ? px : null]; })) : null };
}
/** 은퇴 셈의 바탕. 서버가 총액을 못 셈한 날(시세가 빠진 계좌 있음)에는 화면의 지금 값으로 합계를 낸다. 연금 칸(segments)까지 없으면 null: 그 칸만 비우고 나머지 화면은 그대로 */
export function retOf(r, A) {
  if (!Array.isArray(r?.segments) || r.segments.length !== 3) return null;
  if (r.pool > 0) return r;
  const my = arr(r.accounts).map((id) => A.find((a) => a.id === id)?.won);
  return my.length && my.every((v) => v > 0) ? { ...r, pool: my.reduce((x, y) => x + y, 0) / 1e4 } : null;
}
/** 시세표 하나(계좌의 종목 + 견줄 구성의 종목). 같은 종목들이면 다시 만들지 않는다 */
export function tableOf(px, ids) { const k = [...ids].sort().join(), m = (px.memo ||= {}); return (m[k] ||= table(px.files, px.fx, px.cal, ids)); }

/** 성적: 추천 포트 비교 자료(wealth-duel)를 그대로 쓴다. 내 계좌 합과 계좌마다, 모델 포트 넷, 지수 */
export function perfOf(doc, A) {
  const acc = arr(doc?.acc).filter((a) => arr(a.pnl).length), all = arr(doc?.days).length;
  /* 종가가 늦은 계좌가 있으면 모두 그날까지만 견준다. 빈 날을 0%로 이으면 멈춘 계좌가 안 떨어진 것처럼 보인다 */
  const n = Math.min(all, ...acc.map((a) => a.pnl.length + 1), ...[...arr(doc?.ports), ...arr(doc?.bench)].map((p) => p.i0 + p.v.length)); if (n < 2) return null; const one = (s) => { const r = runPf(s, 0, n - 1); return { pct: r.pct, dd: r.dd, line: r.line }; }, nm = (id) => A.find((a) => a.id === id)?.name || id;
  return { days: doc.days.slice(0, n), late: all - n > 1, n: acc.length, out: A.filter((a) => !acc.some((x) => x.id === a.id)).length, l: [{ id: 'all', n: '내 계좌', k: 'me', ...one(merge(acc)) }, ...acc.map((a) => ({ id: a.id, n: nm(a.id), k: 'acc', ...one(merge([a])) })), ...arr(doc.ports).map((p) => ({ id: p.id === 'all' ? 'alr' : p.id, n: `${p.name}형 포트`.replace('올라운드형', '올라운드'), k: 'port', ...one(steps(p)) })), ...arr(doc.bench).map((p) => ({ id: p.id, n: `${p.name} (${p.id})`, k: 'bench', ...one(steps(p)) }))] };
}
const PORT = { atk: '공격', def: '방어', ret: '노후', alr: '올라운드' };
/* 비교 자료에서 올라운드의 이름표는 'all'이라 내 계좌 전체와 겹친다. perfOf에서 'alr'로 바꾼다 */
function modelOf(ports, L) {
  const P = Object.fromEntries(arr(ports?.j?.picks).map((x) => [x.title, x])), o = {}, at = md(ports?.j?.at || ports?.made);
  for (const [id, t] of Object.entries(PORT)) if (P[t]?.weights) o[id] = { name: `${t}${t === '올라운드' ? '' : '형'} 포트`, at: at ? `${at} 기준 비중` : '지금 비중', d: L.model?.[id] || '', s: Object.entries(P[t].weights).sort((a, b) => b[1] - a[1]).map(([k, w]) => ({ t: k, n: L.names?.[k] || k, w })) };
  return o;
}

/* 공개 시세 파일. 한 번 받은 것은 다시 받지 않는다 */
const got = new Map(), getJ = (u) => { if (!got.has(u)) got.set(u, fetch(u, { cache: 'no-cache' }).then((r) => (r.ok ? r.json() : null)).catch(() => null)); return got.get(u); };
export const loadPorts = () => getJ('/core/wealth/ports/picks.json');
/** 담은 회사 자료: 실적 레이더, 발표 달력 둘, 기술적 분석. 다른 앱이 날마다 새로 만드는 것을 읽기만 한다 */
export const loadCosSrc = async () => { const [radar, near, ahead, tech] = await Promise.all(['/radar/latest.json', '/core/data/earnings_cal.json', '/core/data/earnings_cal_ahead.json', '/tech/data/index.json'].map(getJ)); return { radar, cal: [near, ahead], tech }; };
let PXM = null;
export async function loadPx(ids) {
  const T = [...new Set([...ids, 'QQQ', 'SPY'])].filter((t) => t && t !== CASH && !/^CASH/.test(t)), P = (PXM ||= { files: {}, fx: null, cal: {} }), miss = T.filter((t) => !(t in P.files));
  const [fx, us, kr, ...F] = await Promise.all([getJ('/stock/data/px/FX_USDKRW.json'), getJ('/stock/data/px/QQQ.json'), getJ('/stock/data/px/069500.json'), ...miss.map((t) => getJ(`/stock/data/px/${encodeURIComponent(t)}.json`))]);
  miss.forEach((t, i) => { if (F[i]?.c?.length > 1) P.files[t] = F[i]; });
  P.fx = fx; P.cal = { us, kr }; return fx && us && kr && P.files.QQQ && P.files.SPY ? P : null;
}
