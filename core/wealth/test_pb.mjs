/* 자산관리사 첫 화면 넷의 안전 규칙 시험 — 자료가 늦거나, 멈춤 표시가 있거나, 장이 끝나면 사라는 안내가 남지 않는지.
   모두 가짜 값이다(AAA, BBB). 돌리기: node core/wealth/test_pb.mjs */
import { fileURLToPath } from 'node:url';
import path from 'node:path';

globalThis.location = { origin: 'test' };
globalThis.localStorage = globalThis.sessionStorage = { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.document = { documentElement: { dataset: {} }, addEventListener() {}, querySelector: () => null };
globalThis.window = globalThis; globalThis.addEventListener = () => {}; globalThis.innerWidth = 1376; globalThis.innerHeight = 1000;
const P = await import(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'wealth', 'pb.js'));
let n = 0;
const ok = (c, m) => { if (!c) { console.error('실패:', m); process.exit(1); } n += 1; };
const H = 36e5, T = (s) => Date.parse(`${s}+09:00`), night = T('2027-03-02T00:30'), eve = T('2027-03-01T21:00');
const iso = (t) => new Date(t).toISOString();

const rec = (o = {}) => ({ id: 'r1', state: '추천', stop: false, stop_why: '', buy_day: '2027-02-26', order_day: '2027-03-01', order_close: '2027-03-02T06:00:00+09:00', rows: [{ t: 'AAA', w: 60, name: '가' }, { t: 'BBB', w: 40, name: '나' }], ...o });
const book = (now, { r = {}, p = {}, s = {}, raw, fills } = {}) => ({
  screen: { at: '2027-03-01T09:20+09:00', until: '2027-03-05T07:00+09:00', accounts: { a1: { jid: 'j1', fp: '', empty: true, date: '2027-02-26', tag: '예정', line: 'AAA를 삽니다.', now: 'AAA를 삽니다', next: ['AAA를 삽니다'], no: [], plan: { rows: [{ t: 'AAA', w: 60, n: 6, cap: 10 }, { t: 'BBB', w: 40, n: 4, cap: 10 }] } }, ...(s.accounts || {}) }, ...s.top },
  judgments: { a1: { latest: { id: 'j1', fp: '' } } }, fills,
  perf: { acct: raw === undefined ? { made: iso(now - H), accounts: { a1: { rec: rec(r) } }, ...p } : raw },
});
const a = { id: 'a1', fp: '', holdings: [] }, own = { ...a, id: 'a2', fp: 'F', holdings: [{}] };
const O = (now, o, x = a) => P.orderOf(x, book(now, o), now), say = (now, o) => P.sayToday([a], book(now, o), now);
const shut = (now, o, m) => { const x = O(now, o); ok(!x.show && !x.open && !P.buyingNow(x, now) && !say(now, o).buy, `${m}: 주문표와 매수 안내`); return x; };
const quiet = (x, m) => ok(![x.st.now, x.st.line, ...x.st.next].join(' ').includes('삽니다'), `${m}: 전에 써 둔 사라는 문장`);

/* 살 수 있는 때 */
let x = O(eve); ok(x.show && !x.open && P.buyingNow(x, eve) && say(eve).buy, '사는 날 저녁에는 주문표를 보이고 아직 누를 수 없음');
x = O(night, { fills: { a1: { rec: 'r1', paid: true, fx: true, done: {} } } }); ok(x.show && x.open, '0시가 지나고 입금과 환전을 마치면 누를 수 있음');
ok(!O(night, { fills: { a1: { rec: 'r1', paid: true, done: {} } } }).open, '환전 전');
ok(!O(night, { fills: { a1: { rec: 'r0', paid: true, fx: true, done: { AAA: 6 } } } }).fill.done.AAA, '지난 추천의 기록은 쓰지 않음');
ok(!O(night, { s: { top: { at: '2027-02-28T09:20+09:00' } }, fills: { a1: { rec: 'r1', paid: true, fx: true, done: {} } } }).open, '새 종가로 다시 계산하기 전');

/* 멈춘 계좌에는 장부의 지난 이유와 갈린 의견을 되살리지 않는다 */
{ const S = { why: { tickers: { AAA: { change: '옛 이유' } } } }, sp = [{ who: '아스트라', on: 'AAA', say: '반대', ours: '담음' }];
  ok(P.whyFrom({ stop: true }, S, 'AAA') === null && P.whyFrom({ stop: false }, S, 'AAA').change === '옛 이유', '멈춘 계좌의 옛 이유');
  ok(!P.splitsFrom({ stop: true, split: sp }, { split: sp }, S).length && P.splitsFrom({ stop: false, split: sp }, null, S).length, '멈춘 계좌의 갈린 의견');
  const E = { state: '잠정', stop: true, split: sp, why: { tickers: { NEW: { change: '새 이유' } } } };
  ok(P.whyFrom(E, S, 'NEW').change === '새 이유' && P.whyFrom(E, S, 'AAA') === null, '잠정 추천은 이번 이유만');
  ok(P.splitsFrom(E, { split: [...sp, ...sp] }, S).length === sp.length, '잠정 추천은 이번 갈린 의견만'); }

/* 1. 자료가 다섯 시간 넘게 늦음 */
ok(O(night, { p: { made: iso(night - 4.9 * H) } }).show, '네 시간 54분 전 자료');
for (const [k, made] of [['여섯 시간 전 자료', iso(night - 6 * H)], ['만든 때가 없음', undefined], ['읽을 수 없는 때', '어제'], ['앞날의 자료', iso(night + 3 * H)]]) {
  x = shut(night, { p: { made } }, k); quiet(x, k); ok(x.r.line === '자료를 새로 받지 못하고 있습니다.' && say(night, { p: { made } }).h.startsWith('자료를 새로 받지 못하고'), k);
  const y = P.orderOf(own, book(night, { p: { made } }), night); ok(!y.show && !y.st.next.length, `${k}: 보유가 있는 계좌`);
}
/* 화면을 열어 둔 사이에 늦어짐 */
const open = book(eve); ok(P.orderOf(a, open, eve).show && !P.orderOf(a, open, eve + 5 * H).show, '열어 둔 동안 다시 따짐');
/* 2. 멈춤 표시와 상태 */
for (const r of [{ stop: true, stop_why: '다시 봅니다' }, { stop: undefined }, { state: '보류' }, { state: '조건 기다림' }, { state: '잠정', stop: true, stop_why: '확정 전입니다' }, { state: '잠정' }, { state: undefined }]) shut(night, { r }, JSON.stringify(r));
ok(O(night, { r: { stop: true, stop_why: '다시 봅니다' } }).r.line === '다시 봅니다.', '멈춘 이유 그대로');
/* 3. 장이 끝남 */
ok(O(T('2027-03-02T05:59'), {}).show, '끝나기 1분 전'); x = shut(T('2027-03-02T06:00'), {}, '장이 끝남'); quiet(x, '장이 끝남');
for (const r of [{ order_day: null }, { order_close: null }, { order_day: undefined, order_close: undefined }]) shut(night, { r }, '주문할 장을 모름');
/* 4. 서버 고장: 칸이 셋뿐 */
for (const p of [{}, { broken: '서버를 확인합니다' }]) shut(night, { raw: { made: iso(night), ...p, accounts: { a1: { rec: { state: '보류', stop: true, stop_why: '확인합니다' } } } } }, '칸이 셋뿐인 자료');
/* 5. broken과 wrong */
x = shut(night, { p: { broken: '서버를 확인합니다' } }, 'broken'); quiet(x, 'broken'); ok(say(night, { p: { broken: '서버를 확인합니다' } }).h.includes('서버를 확인합니다'), 'broken 문장을 보임');
x = shut(night, { p: { wrong: ['a1: KeyError'] } }, 'wrong'); quiet(x, 'wrong'); ok(O(night, { p: { wrong: ['a10: KeyError'] } }).show, '다른 계좌의 오류');
/* 6. 자료가 아직 없음 */
for (const raw of [null, {}, { made: iso(night), accounts: {} }]) { x = shut(night, { raw }, '자료 없음'); quiet(x, '자료 없음'); ok(x.r.line === '자료를 준비하고 있습니다.', '준비 중 문장'); }
/* 7. 주문표가 추천과 다름 */
shut(night, { r: { tentative: true } }, '비중 미확정'); shut(night, { r: { rows: [{ t: 'AAA', w: 100 }] } }, '종목이 다름'); shut(night, { r: { rows: [{ t: 'AAA', w: 50 }, { t: 'BBB', w: 50 }] } }, '비중이 다름');
ok(!O(T('2027-03-01T10:00'), { r: { order_close: '2027-03-01T15:30:00+09:00' } }).show, '한국 장 계좌에는 달러 주문표를 내지 않음');
/* 8. 목적의 값을 바꾸면 곧바로 멈추고, 그대로 저장하면 멈추지 않음 */
const goal = (v) => { const B = book(eve); B.perf.acct.accounts.a1.purpose = { items: [{ k: 'fall', v: '50% 안', asked: false }] }; B.answers = [{ k: 'fall', v, at: iso(eve), accounts: ['a1'] }]; return B; };
x = P.orderOf(a, goal('30% 안'), eve); ok(!x.show && x.r.state === '다시 보는 중' && !P.sayToday([a], goal('30% 안'), eve).buy, '값을 바꿈'); ok(P.orderOf(a, goal('50% 안'), eve).show, '그대로 맞음');
/* 9. 잠정안을 확정한 줄 */
ok(P.settled({ status: '잠정안을 확정함' }) && !P.settled({ status: '반영함' }) && !P.settled(null), '잠정안을 확정한 줄을 가림');
console.log('통과', n); process.exit(0);
