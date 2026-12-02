// 시세 데이터 읽기: data/universe.json, data/px/<키>.json, data/monthly_<그룹>.json
import { ymdToDay } from './dates.js';

// ---- 브라우저 캐시: 데이터 버전(meta.updated)이 같으면 IndexedDB에서 즉시 꺼내고, 바뀌었을 때만 내려받음
let dataVersion = null;
const IDB = (() => {
  if (typeof indexedDB === 'undefined') return null;
  let dbp = null;
  const open = () => dbp || (dbp = new Promise((res, rej) => { const r = indexedDB.open('ss-cache', 1); r.onupgradeneeded = () => r.result.createObjectStore('files'); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); }).catch(() => null));
  const tx = async (mode, fn) => { const db = await open(); if (!db) return null; return new Promise((res) => { try { const t = db.transaction('files', mode); const q = fn(t.objectStore('files')); t.oncomplete = () => res(q?.result ?? null); t.onerror = () => res(null); } catch { res(null); } }); };
  return { get: (k) => tx('readonly', (s) => s.get(k)), put: (k, v) => tx('readwrite', (s) => s.put(v, k)), clear: () => tx('readwrite', (s) => s.clear()) };
})();
async function fetchJson(path, bust) {
  const url = new URL(`../../data/${path}`, import.meta.url);
  if (bust) url.searchParams.set('v', bust);
  const r = await fetch(url, { cache: bust ? 'default' : 'no-cache' });
  if (!r.ok) throw new Error(`${path}: ${r.status}`);
  return r.json();
}
let loader = async (path) => {
  if (path === 'meta.json' || !IDB) return fetchJson(path, null);
  if (!dataVersion) { try { dataVersion = (await fetchJson('meta.json', null)).updated || String(Date.now()); } catch { dataVersion = 'x'; } }
  const hit = await IDB.get(path);
  if (hit && hit.v === dataVersion) return hit.d;
  const d = await fetchJson(path, dataVersion);
  IDB.put(path, { v: dataVersion, d });
  return d;
};
export function clearDataCache() { return IDB?.clear(); }
export function setDataVersion(v) { dataVersion = v; }
/** Node 테스트 등에서 파일 읽는 방법을 바꿀 때 사용 */
export function setLoader(fn) { loader = fn; }

let universe = null;
const pxCache = new Map();
const monthlyCache = new Map();

export async function loadUniverse() {
  if (universe) return universe;
  const j = await loader('universe.json');
  const byKey = new Map();
  for (const it of j.items) byKey.set(it.k, it);
  universe = { updated: j.updated, items: j.items, byKey };
  await mergeKrStocks(universe);
  return universe;
}

/* ---- 국내 개별 종목 전체(O-stock-국내개별주 12/3, 선생님 "백테스트에 한국 개별주식도"): 목록은 허브 core/data/kr_universe.json(키움 ka10099),
   시세는 data/kr/h·y/<코드>.json(키움 ka10081 수정주가 — 분할·증자 반영, 현금 배당은 빠짐). 이미 목록에 있는 국내 종목(야후, 배당 포함)은 그대로 둔다.
   브라우저에서만 읽고(테스트·Node는 건너뜀), 못 읽으면 예전 목록 그대로. 아직 안 채운 종목은 ready 0 → 고르면 '준비 중'. */
let krVersion = '';
const KR_UNI_URL = () => new URL('../../../core/data/kr_universe.json', import.meta.url);
async function mergeKrStocks(U) {
  if (typeof window === 'undefined' || typeof fetch === 'undefined') return;
  try {
    const r = await fetch(KR_UNI_URL(), { cache: 'no-cache' });
    if (!r.ok) return;
    const j = await r.json();
    krVersion = j.updated || '';
    const ci = Object.fromEntries((j.cols || []).map((c, i) => [c, i]));
    for (const row of j.rows || []) {
      const k = row[ci.k];
      if (!k || U.byKey.has(k)) continue;
      const m = row[ci.m] === 'KQ' ? 'KQ' : 'KS';
      const f = row[ci.f] || '';
      const it = { k, y: `${k}.${m}`, n: row[ci.n] || k, m: 'KR', t: 'stock', g: m === 'KQ' ? '코스닥' : '코스피', sec: row[ci.g] || '', cur: 'KRW', al: [],
        kr: 1, ready: row[ci.ready] ? 1 : 0, s: row[ci.d0] || row[ci.s] || 0, e: row[ci.e] || 0, del: row[ci.del] || 0, f, rk: 0 };
      U.items.push(it); U.byKey.set(k, it);
    }
  } catch { /* 목록 없음 — 예전 그대로 */ }
}
async function krPiece(part, key) {
  const url = new URL(`../../data/kr/${part}/${encodeURIComponent(key)}.json`, import.meta.url);
  if (krVersion) url.searchParams.set('v', krVersion);
  const r = await fetch(url, { cache: krVersion ? 'default' : 'no-cache' });
  if (r.status === 404) return null;
  if (!r.ok) throw new Error(`kr/${part}/${key}: ${r.status}`);
  return r.json();
}
/** 국내 개별 종목(키움) 시세: 작년 말까지(h) + 올해(y)를 이어 Stock px 모양으로 */
async function loadKrRaw(it) {
  if (!it.ready) throw new Error(`${it.n}(${it.k})은(는) 시세를 채우는 중이에요(준비 중). 며칠 안에 고를 수 있어요.`);
  const [h, y] = await Promise.all([krPiece('h', it.k), krPiece('y', it.k)]);
  const parts = [h, y].filter((o) => o && o.c && o.c.length);
  if (!parts.length) throw new Error(`${it.n}(${it.k}) 시세가 아직 올라오지 않았어요(준비 중).`);
  const o = { k: it.k, d0: parts[0].d0, dd: [], c: [], dv: [], src: 'kiwoom' };
  let prev = null;
  for (const p of parts) {
    let d = ymdToDay(p.d0);
    for (let i = 0; i < p.c.length; i++) {
      if (i) d += p.dd[i - 1];
      if (prev !== null && d <= prev) continue;
      if (prev !== null) o.dd.push(d - prev);
      o.c.push(p.c[i]); prev = d;
    }
  }
  return o;
}
export function getUniverse() { return universe; }
export function assetInfo(key) { return universe?.byKey.get(key) || null; }

/* ---- 지금 가격(12/01 선생님 "토큰 안 드는 실시간에 가까운 시세, 백테스트도"): Picker 서버 GET /quote가 야후를 1분 묶어 대신 받아 줌.
   seoks.app에서 열었을 때만(서버 CORS). 저장된 마지막 날보다 새 날이면 오늘 값을 한 칸 붙이고, 같은 날이면 그 날 종가를 지금 값으로.
   서버가 안 되면 아무것도 안 바꿈 — 저장된 시세(하루 몇 번 갱신) 그대로. 배당·분할은 다음 정기 갱신이 바로잡는다. */
const QSRV = 'https://picker-api.3-34-169-45.sslip.io';
const LIVE_ON = typeof location !== 'undefined' && location.origin === 'https://seoks.app';
const liveCache = new Map();   // 야후 기호 → {at, v:[가격, 등락%, 시각초, 전일종가]}
let qPending = new Map(), qTimer = null;
function quote(sym) {
  const c = liveCache.get(sym);
  if (c && Date.now() - c.at < 60000) return Promise.resolve(c.v);
  return new Promise((res) => {
    (qPending.get(sym) || qPending.set(sym, []).get(sym)).push(res);
    if (qTimer) return;
    qTimer = setTimeout(async () => {
      const batch = qPending; qPending = new Map(); qTimer = null;
      const syms = [...batch.keys()];
      for (let i = 0; i < syms.length; i += 120) {
        const part = syms.slice(i, i + 120); let q = {};
        try { const r = await fetch(`${QSRV}/quote?t=${encodeURIComponent(part.join(','))}`, { cache: 'no-store' }); if (r.ok) q = (await r.json()).q || {}; } catch {}
        for (const s of part) { const v = q[s.toUpperCase()] || null; if (v) liveCache.set(s, { at: Date.now(), v }); (batch.get(s) || []).forEach((f) => f(v)); }
      }
    }, 40);
  });
}
const ymdIn = (ts, tz) => +new Date(ts * 1000).toLocaleDateString('en-CA', { timeZone: tz }).replaceAll('-', '');
async function withLive(key, o) {
  const it = assetInfo(key) || (await loadUniverse()).byKey.get(key);
  if (!LIVE_ON || !it?.y || !o?.c?.length) return o;
  const v = await quote(it.y);
  if (!v || !(v[0] > 0)) return o;
  const tz = it.m === 'KR' || /\.(KS|KQ)$|^\^K|KRW/.test(it.y) ? 'Asia/Seoul' : 'America/New_York';
  const ymd = ymdIn(v[2], tz);
  const day0 = ymdToDay(o.d0); let lastDay = day0; for (const d of o.dd) lastDay += d;
  const today = ymdToDay(ymd);
  if (today < lastDay) return o;
  // 장중 값은 표시만(liveOf), 백테스트 시세 배열에는 붙이지 않는다(2026-12-01 O-hq-시세판정점검).
  // 시세 날짜가 그 시장의 오늘이고 지금이 정규장 마감 + 15분 전이면 장중으로 본다(국내 15:45, 미국 16:15 현지 — 5분봉 시각은 마감 전에 끝나기도 해서 지금 시각으로 판단).
  // 환율(24시간)은 마감이 없어 지금처럼 붙인다. 반일장(13:00 마감)은 16:15까지 저장된 종가를 쓴다.
  if (!/KRW/.test(it.y)) {
    const nowS = Date.now() / 1000;
    const hm = +new Date(nowS * 1000).toLocaleTimeString('en-GB', { timeZone: tz, hour: '2-digit', minute: '2-digit', hourCycle: 'h23' }).replace(':', '');
    if (ymd === ymdIn(nowS, tz) && hm < (tz === 'Asia/Seoul' ? 1545 : 1615)) return { ...o, live: { ts: v[2], chg: v[1], ymd, intraday: true } };
  }
  const c = o.c.slice(), dd = o.dd.slice();
  if (today === lastDay) c[c.length - 1] = v[0]; else { c.push(v[0]); dd.push(today - lastDay); }
  return { ...o, c, dd, live: { ts: v[2], chg: v[1], ymd } };
}
export function liveOf(key) { const it = assetInfo(key); const c = it?.y && liveCache.get(it.y); return c ? { p: c.v[0], chg: c.v[1], ts: c.v[2] } : null; }

/** 종목 일별 시세 → {key, day: Int32Array, close, tr(총수익지수), pr(가격지수=close)} */
export async function loadPx(key) {
  if (pxCache.has(key)) return pxCache.get(key);
  const kr = assetInfo(key);
  const raw = kr?.kr ? loadKrRaw(kr) : loader(`px/${encodeURIComponent(key)}.json`);
  const p = raw.then((o) => withLive(key, o)).then((o) => { const d = decodePx(o); if (o.live) d.live = o.live; return d; });
  pxCache.set(key, p);
  try { return await p; } catch (e) { pxCache.delete(key); throw e; }
}

export function decodePx(o) {
  const n = o.c.length;
  const day = new Int32Array(n);
  day[0] = ymdToDay(o.d0);
  for (let i = 1; i < n; i++) day[i] = day[i - 1] + o.dd[i - 1];
  const close = Float64Array.from(o.c);
  const div = new Float64Array(n);
  if (o.dv && o.dv.length) {
    const pos = new Map();
    for (let i = 0; i < n; i++) pos.set(day[i], i);
    for (const [d, a] of o.dv) {
      const i = pos.get(ymdToDay(d));
      if (i !== undefined) div[i] += a;
    }
  }
  // 총수익지수: 야후 adjclose와 같은 방식 — 배당락일 수익 = 종가 / (전일 종가 − 분배금)
  const tr = new Float64Array(n);
  tr[0] = close[0];
  for (let i = 1; i < n; i++) {
    const base = close[i - 1] > div[i] ? close[i - 1] - div[i] : close[i - 1];
    tr[i] = tr[i - 1] * close[i] / base;
  }
  const shares = (o.sh || []).map(([d, v]) => [ymdToDay(d), v]);
  return { key: o.k, day, close, tr, div, shares, src: o.src || 'yahoo' };
}

export async function loadMonthly(group) {
  if (monthlyCache.has(group)) return monthlyCache.get(group);
  const p = loader(`monthly_${group}.json`);
  monthlyCache.set(group, p);
  return p;
}

/** 실적(펀더멘털) DB: data/fund/<그룹>.json(없으면 null) */
const fundCache = new Map();
export async function loadFund(group) {
  if (!fundCache.has(group)) fundCache.set(group, loader(`fund/${group}.json`).catch(() => null));
  return fundCache.get(group);
}

export async function loadKrAll() { return loader('kr_all.json'); }
export async function loadMeta() { const m = await loader('meta.json'); if (m?.updated) dataVersion = m.updated; return m; }

/** 자주 쓰는 종목을 한가할 때 미리 받아 둠(다음 실행이 즉시 시작되게) */
export function prefetch(keys) {
  const go = () => keys.reduce((p, k) => p.then(() => loadPx(k).catch(() => null)), Promise.resolve());
  if (typeof requestIdleCallback !== 'undefined') requestIdleCallback(go, { timeout: 4000 }); else setTimeout(go, 1500);
}

/** 종목 분류(제외 조건·전략 찾기용): lev 레버리지, inv 인버스, bond 채권, cash 현금성, cmdty 원자재·금, single 단일종목 */
const LEV_US = new Set(['TQQQ', 'SOXL', 'UPRO', 'SPXL', 'SSO', 'QLD', 'TECL', 'FNGU', 'LABU', 'TNA', 'NVDL', 'TSLL', 'CONL', 'MSTU', 'USD', 'ROM', 'UDOW', 'TMF', 'UGL', 'BITX']);
const INV_US = new Set(['SQQQ', 'SOXS', 'SPXU', 'SDS', 'SH', 'PSQ', 'SPXS', 'TZA', 'TMV', 'TBT', 'SDOW', 'DOG', 'QID']);
export function assetCats(it) {
  if (!it) return new Set();
  const out = new Set();
  const n = `${it.n || ''} ${(it.al || []).join(' ')}`;
  const g = it.g || '';
  if (g === '레버리지' || LEV_US.has(it.k) || /레버리지|2X|3X|2배|3배|울트라|ultra/i.test(n)) out.add('lev');
  if (g === '인버스' || INV_US.has(it.k) || /인버스|inverse|곰|bear/i.test(n)) out.add('inv');
  if (g === '채권' || /채권|국고채|국채|회사채|크레딧|통안채|bond|treasury/i.test(n)) out.add('bond');
  if (g === '현금성' || /머니마켓|CD금리|KOFR|단기채|초단기|단기통안|SOFR/i.test(n) || ['BIL', 'SGOV', 'SHV'].includes(it.k)) out.add('cash');
  if (g === '원자재' || /금현물|골드|금선물|은선물|원유|구리|원자재|gold|silver|oil/i.test(n) || ['GLD', 'IAU', 'SLV', 'USO', 'DBC'].includes(it.k)) out.add('cmdty');
  if (/단일종목/.test(n)) out.add('single');
  if (/커버드콜|타겟.*프리미엄|covered/i.test(n) || g === '커버드콜') out.add('cc');
  return out;
}
export const CAT_LABEL = { lev: '레버리지', inv: '인버스', bond: '채권', cash: '현금성', cmdty: '원자재·금', single: '단일종목', cc: '커버드콜' };

/** 일별 시세 → 월말 총수익지수 {yms:[YYYYMM], v:[...]}(진행 중인 달 포함) */
export function monthEndSeries(px, useTR = true) {
  const yms = [], v = [];
  const src = useTR ? px.tr : px.close;
  for (let i = 0; i < px.day.length; i++) {
    const t = new Date(px.day[i] * 864e5); const ym = t.getUTCFullYear() * 100 + t.getUTCMonth() + 1;
    if (yms.length && yms[yms.length - 1] === ym) v[v.length - 1] = src[i]; else { yms.push(ym); v.push(src[i]); }
  }
  return { yms, v };
}

/** 이름·티커·별칭 검색 (자동완성/자연어 해석용) */
export function searchAssets(q, limit = 12, filter = null) {
  if (!universe) return [];
  const s = norm(q);
  if (!s) return [];
  const out = [];
  for (const it of universe.items) {
    if (filter && !filter(it)) continue;
    const k = it.k.toLowerCase();
    const n = norm(it.n);
    let score = 0;
    if (k === s) score = 100;
    else if ((it.al || []).some((a) => norm(a) === s)) score = 95;
    else if (n === s) score = 90;
    else if (k.startsWith(s)) score = 70;
    else if (n.startsWith(s)) score = 60;
    else if (n.includes(s)) score = 40;
    else if ((it.al || []).some((a) => norm(a).includes(s))) score = 35;
    if (score) out.push([score - (it.t === 'index' ? 5 : 0), it]);
  }
  out.sort((a, b) => b[0] - a[0] || (b[1].e || 0) - (a[1].e || 0));
  return out.slice(0, limit).map((x) => x[1]);
}
export function norm(s) { return String(s || '').toLowerCase().replace(/[\s·()&\-_.]/g, ''); }
