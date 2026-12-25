/* node core/ui/test_livequote.js — 지금 시세 공용 부품: 장 시간, 시각 표시, 부르는 때, 바뀐 값만 알리기 */
const assert = require('assert'), L = require('./livequote.js'), ms = s => Date.parse(s);
assert(L.open('NVDA', ms('2026-12-22T14:30:00Z')) && !L.open('NVDA', ms('2026-12-22T14:29:00Z')) && !L.open('NVDA', ms('2026-12-22T21:00:00Z')) && L.open('NVDA', ms('2026-12-22T21:10:00Z'), 20));
assert(L.open('005930.KS', ms('2026-12-23T00:00:00Z')) && !L.open('005930.KS', ms('2026-12-23T06:30:00Z')) && !L.open('NVDA', ms('2026-12-26T16:00:00Z')) && L.open('KRW=X', ms('2026-12-26T16:00:00Z')));
assert.equal(L.stamp({t: 'NVDA', at: ms('2026-12-22T20:31:00Z') / 1e3, open: true}), '05:31 시세');
assert.equal(L.stamp({t: 'NVDA', at: ms('2026-12-22T21:00:00Z') / 1e3, open: false}), '12월 22일 종가');
assert.equal(L.stamp(null), '');
(async () => {
  global.document = {hidden: false, addEventListener() {}, removeEventListener() {}}; let calls = 0, p = 100, ok = true; const at = Date.now() / 1e3 | 0;
  global.fetch = async () => { calls++; return {ok, json: async () => ({q: {'KRW=X': [p, 1, at, 99]}})} };
  const got = [], w = L.watch(() => ['KRW=X'], q => got.push(q['KRW=X'].p), .05), nap = t => new Promise(r => setTimeout(r, t));
  await nap(180); assert(calls >= 3 && got.length === 1, '값이 그대로면 다시 알리지 않는다'); p = 101; await nap(90); assert.deepEqual(got, [100, 101]);
  document.hidden = true; await nap(60); const c = calls; await nap(150); assert.equal(calls, c, '가려진 화면은 부르지 않는다');
  document.hidden = false; ok = false; await nap(400); assert(calls - c <= 4 && got.length === 2, '서버가 안 되면 뜸하게 부르고 값을 지우지 않는다'); w.stop(); console.log('통과');
})().catch(e => { console.error(e); process.exit(1) });
