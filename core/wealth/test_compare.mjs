/* 추천 수익률 비교 시험 — 가짜 종목(AAA·BBB)·가짜 숫자. node core/wealth/test_compare.mjs */
import assert from 'node:assert/strict';
import * as C from '../../wealth/compare.js';

const dates = ['2025-12-30', '2025-12-31', '2026-01-02', '2026-12-08', '2026-12-09', '2026-12-10', '2026-12-11', '2026-12-14'];
const doc = {
  asof: '2026-12-14', fresh: true, next_close: '2026-12-16T06:00+09:00', dates,
  items: [
    { id: 'blank-all-atk2', name: '공격', kind: 'port', start: '2026-12-10', i0: 5, v: [100, 104, 110], asof: '2026-12-14' },
    { id: 'AAA', name: 'AAA', kind: 'stock', start: '2026-12-11', i0: 6, v: [100, 95], asof: '2026-12-14' },
    { id: 'BBB', name: 'BBB', kind: 'stock', start: '2026-12-10', i0: 5, v: [100, 120, 120], asof: '2026-12-11' },
    { id: 'SPY', name: 'S&P500(SPY)', kind: 'bench', start: '2025-12-30', i0: 0, v: [100, 100, 101, 110, 110, 110, 111, 112.2], asof: '2026-12-14' },
    { id: 'QQQ', name: '나스닥100(QQQ)', kind: 'bench', start: '2025-12-30', i0: 0, v: [100, 100, 100, 120, 120, 120, 120, 126], asof: '2026-12-14' },
  ],
  missing: [{ id: 'CCC', name: 'CCC', kind: 'stock', why: '시세 없음(공동 풀·허브 px 둘 다 없음)' }],
};
const near = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} != ${b}`);

/* 수익률 값과 기준 맞추기 — 추천 뒤: 각자 체결일부터, SPY·QQQ도 같은 날부터 */
let T = C.table(doc, ['blank-all-atk2', 'SPY', 'QQQ'], 'since');
const atk = T.find((r) => r.id === 'blank-all-atk2');
near(atk.pct, 10); assert.equal(atk.from, '2026-12-10');
near(atk.spy, (112.2 / 110 - 1) * 100); near(atk.vsSPY, 10 - (112.2 / 110 - 1) * 100); near(atk.vsQQQ, 10 - 5);
assert.equal(T.find((r) => r.id === 'SPY').from, '2026-12-10');   /* 비교 지수 줄 = 켜진 추천 중 가장 이른 날부터 */

/* 1주(5거래일) — 기준일이 추천보다 앞이면 추천 체결일부터 + short */
assert.equal(C.periodBase(dates, '1w'), '2026-01-02');
T = C.table(doc, ['AAA'], '1w');
near(T[0].pct, -5); assert.equal(T[0].short, true); near(T[0].spy, (112.2 / 111 - 1) * 100);

/* 올해 — 작년 마지막 거래일 종가가 기준 */
assert.equal(C.periodBase(dates, 'ytd'), '2025-12-31');
T = C.table(doc, ['SPY'], 'ytd'); near(T[0].pct, 12.2);

/* 묵은 항목 — BBB 시세가 12/11에서 멈춤: 그 날까지만, 비교선도 같은 창, stale 표시 */
T = C.table(doc, ['BBB'], 'since');
near(T[0].pct, 20); assert.equal(T[0].to, '2026-12-11'); assert.equal(T[0].stale, true); near(T[0].spy, (111 / 110 - 1) * 100);

/* 선 — 같은 시작점 0% */
const L = C.lines(doc, ['blank-all-atk2', 'AAA', 'SPY'], 'since');
assert.deepEqual(L.map((l) => l.pts[0][1]), [0, 0, 0]);
assert.equal(L.find((l) => l.id === 'SPY').pts[0][0], '2026-12-10');
assert.equal(L.find((l) => l.id === 'AAA').pts[0][0], '2026-12-11');

/* 켜고 끄기·전부·모두 끄기·기본값·저장값 합치기 */
assert.deepEqual(C.defaultSel(doc), ['blank-all-atk2', 'SPY', 'QQQ']);
assert.deepEqual(C.toggle(['SPY'], 'AAA'), ['SPY', 'AAA']);
assert.deepEqual(C.toggle(['SPY', 'AAA'], 'SPY'), ['AAA']);
assert.deepEqual(C.allOn(doc), ['blank-all-atk2', 'AAA', 'BBB', 'SPY', 'QQQ']);
assert.deepEqual(C.allOff(), []);
assert.deepEqual(C.mergeSaved(doc, { sel: ['AAA'], known: ['blank-all-atk2', 'AAA', 'SPY'] }), ['AAA', 'QQQ']);   /* 처음 보는 QQQ·BBB는 기본값 */

/* 묵은 종가 — fresh=false, 또는 다음 마감 + 30분이 지남 */
assert.equal(C.isStale(doc, Date.parse('2026-12-15T12:00+09:00')), false);
assert.equal(C.isStale(doc, Date.parse('2026-12-16T07:00+09:00')), true);
assert.equal(C.isStale({ ...doc, fresh: false }, Date.parse('2026-12-15T12:00+09:00')), true);

/* 화면 글 — 시세 없음·종가 갱신 전·칩 상태 */
let h = C.compareHtml(doc, { sel: ['blank-all-atk2', 'SPY'], per: 'since' }, Date.parse('2026-12-15T12:00+09:00'));
assert.ok(h.includes('CCC(시세 없음'));
assert.ok(!h.includes('종가 갱신 전'));
assert.ok(h.includes('data-cmp="AAA" aria-pressed="false"') && h.includes('data-cmp="SPY" aria-pressed="true"'));
h = C.compareHtml(doc, { sel: ['blank-all-atk2'], per: 'since' }, Date.parse('2026-12-16T09:00+09:00'));
assert.ok(h.includes('종가 갱신 전'));
assert.ok(C.compareHtml(null, { sel: [], per: 'since' }).includes('07:50'));
assert.equal(C.colorOf('blank-all-atk2'), C.colorOf('blank-all-atk2'));
console.log('추천 수익률 비교 시험 통과');

/* 두 번째 시각 반영 — 묵은 종목의 기간 역전·비교선 늦음·빈 항목 */
T = C.table(doc, ['BBB'], '1w');   /* 기준일 1/2 < 시작 12/10 → 시작부터, to 12/11 */
near(T[0].pct, 20);
const late = { ...doc, items: doc.items.map((x) => (x.id === 'QQQ' ? { ...x, asof: '2026-12-11' } : x)) };
T = C.table(late, ['blank-all-atk2', 'QQQ'], 'since');
assert.equal(T.find((r) => r.id === 'blank-all-atk2').vsQQQ, null);
const q = T.find((r) => r.id === 'QQQ'); assert.equal(q.to, '2026-12-11'); assert.equal(q.stale, true);
assert.equal(C.benchRet(doc, 'SPY', '2026-12-14', '2026-12-11'), null);
assert.ok(C.compareHtml({ ...doc, items: [] }, { sel: [], per: 'since' }).includes('CCC(시세 없음'));
console.log('두 번째 시각 시험 통과');
