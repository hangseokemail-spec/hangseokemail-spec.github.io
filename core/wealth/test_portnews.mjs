// 추천 포트 소식 시험 — node core/wealth/test_portnews.mjs (가짜 종목만)
import assert from 'node:assert';
const N = await import('../../wealth/portnews.js');
const T = { asof: '2026-12-21', ports: { 공격: { changes: [
  { d: '2026-12-10', kind: 'start', w: { AAA: 60, BBB: 40 } },
  { d: '2026-12-18', kind: 'change', moves: [{ t: 'BBB', a: 40, b: 0, why: '뺀 이유' }, { t: 'CCC', a: 0, b: 40 }] },
  { d: '2026-12-21', kind: 'change', moves: [{ t: 'AAA', a: 60, b: 50 }, { t: 'CCC', a: 40, b: 50 }] },
  { d: '2026-12-22', kind: 'change', moves: [{ t: 'AAA', a: 50, b: 0 }, { t: 'DDD', a: 0, b: 50 }] }] } } };
const W = { names: { AAA: '가나', BBB: '다람', CCC: 'TSMC' } };
const L = N.newsOf(T, W);
assert.deepEqual(L.map((x) => x.d), ['2026-12-21', '2026-12-18', '2026-12-10'], '체결 전 변경은 안 보임');
assert.equal(L[0].head, '가나를 줄이고 TSMC를 늘렸습니다');
assert.equal(L[1].head, '다람이 빠지고 TSMC가 들어왔습니다');
assert.deepEqual(N.nowOf(T, '공격', W).map((x) => [x.t, x.v]), [['AAA', 50], ['CCC', 50]]);
assert.deepEqual(N.nowOf(T, '공격', W, '2026-12-18').map((x) => [x.t, x.v]), [['AAA', 60], ['CCC', 40]]);
const st = { v: null, getItem() { return this.v; }, setItem(k, v) { this.v = v; } };
assert.equal(N.freshOf(L, N.seenSet(st)).length, 2, '처음 구성은 소식이 아님');
N.markSeen([L[0].id], st);
assert.deepEqual(N.freshOf(L, N.seenSet(st)).map((x) => x.id), [L[1].id]);
assert.equal(N.seenSet({ getItem() { throw new Error(); } }).size, 0);
assert.ok(N.staleOf(null) && N.staleOf(T, Date.parse('2026-12-30T00:00Z')) && !N.staleOf(T, Date.parse('2026-12-23T00:00Z')));
await N.loadNews(async (f) => { if (f === 'track') throw new Error('404'); return {}; });
assert.ok(N.newsStrip().includes('확인하지 못했습니다') && !N.newsStrip().includes('바뀐 것이 없습니다'), '못 읽으면 없다고 말하지 않음');
await N.loadNews(async (f) => ({ track: { ...T, asof: '2020-01-01', ports: { 공격: { changes: [] } } }, council: null, words: W })[f]);
assert.ok(N.newsStrip().includes('확인하지 못했습니다'), '오래된 자료도');
console.log('추천 포트 소식 시험 통과');
