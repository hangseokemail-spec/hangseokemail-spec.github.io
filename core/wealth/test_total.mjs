/* 자산관리사 총자산 시험(12/25) — 합계·환율 몫·장 열림·휴장일·시각 한 줄. 모두 가짜 값이다.  돌리기: node core/wealth/test_total.mjs */
import { fileURLToPath } from 'node:url';
import path from 'node:path';
globalThis.location = { origin: 'https://seoks.app' };
const W = (f) => path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'wealth', f);
const T = await import(W('total.js')), L = await import(W('live.js'));
let n = 0;
const ok = (c, m) => { if (!c) { console.error('실패:', m); process.exit(1); } n += 1; };
const near = (a, b, m) => ok(Math.abs(a - b) < 1e-6, `${m}: ${a} / ${b}`);
const at = (s) => Date.parse(`${s}+09:00`), S = (s) => at(s) / 1000;

/* 합계와 두 몫 — 달러 주식 10주(100→110), 달러 현금 500, 원화 주식 20주(1000→990), 환율 1300→1320 */
const fx = { now: 1320, prev: 1300 }, row = (o) => ({ ...o, dayChange: o.isCash ? (o.cur === 'USD' ? o.qty * 20 : 0) : o.qty * (o.price * (o.cur === 'USD' ? 1320 : 1) - o.prev * (o.cur === 'USD' ? 1300 : 1)) });
const rows = [row({ cur: 'USD', qty: 10, price: 110, prev: 100 }), row({ cur: 'USD', qty: 500, price: 1, isCash: true }), row({ cur: 'KRW', qty: 20, price: 990, prev: 1000 })];
const total = 10 * 110 * 1320 + 500 * 1320 + 20 * 990, usdWon = 1600 * 1320;
const x = T.assetOf({ rows, total, fx, byCur: { KRW: 19800, USD: 1600, USDinKRW: usdWon } });
near(x.total, total, '원화 합계'); near(x.krw + x.usdWon, x.total, '원화와 달러를 더하면 합계'); near(x.byStock + x.byFx, x.day, '두 몫의 합');
near(x.byFx, (10 * 100 + 500) * 20, '환율 몫'); near(x.byStock, 10 * 10 * 1320 - 200, '주가 몫'); near(x.dayPct, x.day / (total - x.day), '비율');
const flat = T.assetOf({ rows: rows.map((r) => ({ ...r, prev: r.price, dayChange: 0 })), total, fx: { now: 1320, prev: 1320 }, byCur: { KRW: 19800, USD: 1600, USDinKRW: usdWon } }); near(flat.day, 0, '그대로'); near(flat.byFx, 0, '환율 그대로');

/* 장 열림 — 시계와 새 체결을 함께 */
const o = (mk, t, last) => T.isOpen(mk, at(t), last ? S(last) : null);
ok(o('us', '2026-12-24T23:40', '2026-12-24T23:39'), '미국 장중'); ok(!o('us', '2026-12-25T06:30', '2026-12-25T03:00'), '미국 마감 뒤');
ok(!o('us', '2026-12-26T01:00', '2026-12-25T03:00'), '성탄절 휴장'); ok(!o('us', '2026-12-25T04:30', '2026-12-25T03:00'), '반일장 마감 뒤');
ok(o('us', '2026-12-28T23:35', '2026-12-25T03:00'), '막 열려 아직 체결을 못 받음'); ok(!o('kr', '2026-12-25T10:00', '2026-12-24T15:30'), '국내 성탄절'); ok(o('kr', '2026-12-28T10:00', '2026-12-28T09:59'), '국내 장중');
ok(!o('kr', '2026-12-27T10:00', null), '일요일'); ok(T.mkOf('005930.KS') === 'kr' && T.mkOf('AAA') === 'us', '시장 나누기');
ok(T.fxOpen(at('2026-12-26T06:50')) && !T.fxOpen(at('2026-12-26T07:10')) && !T.fxOpen(at('2026-12-28T06:50')) && T.fxOpen(at('2026-12-28T07:10')), '외환 시장 주말');
ok(T.every(at('2026-12-28T23:40'), true) === 5000 && T.every(at('2026-12-25T10:00'), false) === 60000 && T.every(at('2026-12-27T10:00'), false) === 300000, '다시 묻는 간격');

/* 환율 고르기 */
const now = at('2026-12-25T10:00'), q = (p, t) => ({ p, at: S(t) });
ok(T.goodFx(q(1335, '2026-12-25T09:59'), 1333, now), '정상'); ok(!T.goodFx(q(13.35, '2026-12-25T09:59'), 1333, now), '자릿수가 틀린 값'); ok(!T.goodFx(q(1335, '2026-12-20T09:59'), 1333, now), '묵은 값'); ok(!T.goodFx(null, 1333, now), '없음');
ok(T.prevDay([20261222, 20261223, 20261224], 20261224) === 20261223 && T.prevDay([20261224, 20261228], 20261228) === 20261224, '직전 거래일(휴장일 건너뜀)');
ok(T.closeOn([[20261223, 1330], [20261224, 1333], [20261225, 1335]], 20261224) === 1333 && T.closeOn([[20261223, 1330]], 20261224) === 1330, '그날의 환율');

/* 시각 한 줄 */
const M = (mk, open, t, day) => ({ mk, open, at: t ? S(t) : null, day });
ok(T.stampOf([M('us', false, '2026-12-25T03:00', 20261224), M('kr', false, '2026-12-24T15:30', 20261224)], { now: 1333, at: S('2026-12-25T08:25') }, at('2026-12-25T08:26')) === '미국·국내 12월 24일 종가 · 환율 1,333.0원(08:25)', '둘 다 닫힘');
ok(T.stampOf([M('us', true, '2026-12-28T23:41', 20261228), M('kr', false, '2026-12-28T15:30', 20261228)], { now: 1333.25, at: S('2026-12-28T23:40') }, at('2026-12-28T23:41')) === '미국 23:41 가격 · 국내 12월 28일 종가 · 환율 1,333.3원(23:40)', '미국만 열림');
ok(T.stampOf([M('us', false, null, 20261224)], { now: 1333, at: null, date: 20261224 }, at('2026-12-27T10:00')) === '미국 12월 24일 종가 · 환율 1,333.0원(12월 24일)', '지금 값을 못 받았을 때');
ok(T.stampOf([], { now: 1333, at: S('2026-12-26T06:59') }, at('2026-12-27T10:00')) === '환율 1,333.0원(12월 26일 06:59)', '주말의 환율은 날짜까지');

/* live.js — 묶음을 나란히 받고, 더 오래된 값으로 덮지 않고, 환율 키를 야후 기호로 묻는다 */
let calls = 0, busy = 0, most = 0, price = 100, t0 = 2000; const asked = [];
globalThis.fetch = async (u) => { calls++; busy++; most = Math.max(most, busy); await new Promise((r) => setTimeout(r, 20)); busy--; const t = decodeURIComponent(u.split('t=')[1]).split(','); asked.push(...t); return { json: async () => ({ q: Object.fromEntries(t.map((k) => [k, [price, 1, t0, 99]])) }) }; };
ok(await L.pull([...Array(150)].map((_, i) => `T${i}`)) === 150 && calls === 2 && most === 2, '두 묶음을 나란히');
await L.pull(['FX_USDKRW'], () => ({ y: 'KRW=X' })); ok(asked.includes('KRW=X') && L.live('FX_USDKRW').p === 100, '환율 키');
price = 90; t0 = 1000; await L.pull(['T1']); ok(L.live('T1').p === 100, '오래된 값으로 덮지 않음');
console.log(`통과 ${n}`);
