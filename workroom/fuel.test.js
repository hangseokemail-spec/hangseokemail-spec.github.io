// node workroom/fuel.test.js — 화면에 그리는 금액과 날짜는 지어낸 표본 값
const assert = require('node:assert/strict');
global.window = global;
global.addEventListener = () => {};
global.document = { querySelector: () => null, createElement: () => ({}), addEventListener };
require('./fuel.js');
const items = ['클로드 A', '클로드 B', '오픈AI', '구글'].map(name => ({ name, left: null, today: null, usable: true }));
const cr = { at: '2026-12-29T02:00:00+09:00', items };
assert.match(WRFuel.strip({ credits: cr }), /모름/);
assert.equal((WRFuel.wallet(cr).match(/>모름</g) || []).length, 12);
Object.assign(items[0], { left: 4.25, today: 0, expires: '2027-01-03', seen: '2026-12-28T16:00:00Z' });
Object.assign(items[1], { left: 0, today: .005, expires: '2027-02-02' });
Object.assign(items[2], { left: 123.45, today: 1.25 });
Object.assign(items[3], { left: 1234, cur: 'KRW', today: .35, usable: false, note: '<표본>' });
const rows = WRFuel.wallet(cr).split('<div class="fcr').slice(1);
assert.equal(rows.length, 4);
rows.forEach((row, i) => {
  for (const t of [items[i].name, '남은 돈', '사라지는 날', '오늘 쓴 돈']) assert.ok(row.includes(t));
});
assert.match(rows[0], /2026-12-29 확인[\s\S]*\$4.25.*2027-01-03.*\$0</);
assert.match(rows[1], /\$0<.*2027-02-02.*&lt;\$0.01/);
assert.match(rows[2], /\$123.45.*모름.*\$1.25/);
assert.match(rows[3], /1,234원.*\$0.35[\s\S]*&lt;표본&gt;/);
assert.equal((WRFuel.strip({ credits: cr }).match(/클로드 [AB]/g) || []).length, 2);
console.log('크레딧 표본 값 통과');
