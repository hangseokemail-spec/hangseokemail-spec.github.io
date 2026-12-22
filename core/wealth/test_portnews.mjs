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
await N.loadNews([], async (f) => { if (f === 'track') throw new Error('404'); return {}; });
assert.ok(N.newsStrip().includes('확인하지 못했습니다') && !N.newsStrip().includes('바뀐 것이 없습니다'), '못 읽으면 없다고 말하지 않음');
await N.loadNews([], async (f) => ({ track: { ...T, asof: '2020-01-01', ports: { 공격: { changes: [] } } }, council: null, words: W })[f]);
assert.ok(N.newsStrip().includes('확인하지 못했습니다'), '오래된 자료도');
// 방금 정해진 변경 — 바로 뜨고, 체결되면 같은 소식으로 이어진다(두 번 새 소식이 되지 않음)
globalThis.innerWidth = 1366;
const nx = [{ port: '공격', from: '20261222-0900.json', d: '2026-12-22', at: '2026-12-22T09:00+09:00', moves: [{ t: 'AAA', a: 50, b: 0 }, { t: 'DDD', a: 0, b: 50 }] }];
const P = N.newsOf(T, W, nx);
assert.ok(P[0].soon && P[0].head === '가나가 빠지고 DDD가 들어왔습니다' && P.length === 4);
const T2 = structuredClone(T); T2.asof = '2026-12-22'; T2.ports.공격.changes[3].from = '20261222-0900.json';
const Q = N.newsOf(T2, W, nx);
assert.ok(Q.length === 4 && !Q[0].soon && Q[0].id === P[0].id);
await N.loadNews([], async (f) => ({ track: { ...T, asof: new Date().toISOString().slice(0, 10), ports: { 공격: { changes: T.ports.공격.changes.slice(0, 1) } } }, council: null, words: W })[f]);
assert.ok(N.setNext(nx) && !N.setNext(nx) && N.newsStrip().includes('바꾸기로 함 · 12월 22일 미국 종가부터 적용'));
console.log('추천 포트 소식 시험 통과');
