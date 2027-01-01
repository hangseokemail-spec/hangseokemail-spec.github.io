// node workroom/fuel.test.js — 화면에 그리는 금액과 날짜는 지어낸 표본 값
const assert = require('node:assert/strict');
global.window = global;
global.addEventListener = () => {};
global.document = { querySelector: () => null, createElement: () => ({}), addEventListener };
require('./fuel.js');
Date.now = () => Date.parse('2026-12-31T15:00:00Z');   // 한국은 새해 첫날 자정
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
const row = name => rows.find(r => r.includes('<b>' + name));
items.forEach(x => { for (const t of ['남은 돈', '사라지는 날', '오늘 쓴 돈']) assert.ok(row(x.name).includes(t)); });
assert.match(row('클로드 A'), /12월 29일 확인[\s\S]*\$4.25.*1월 3일.*\$0</);
assert.match(row('클로드 B'), /\$0<.*2월 2일.*&lt;\$0.01/);
assert.match(row('오픈AI'), /\$123.45.*모름.*\$1.25/);
assert.match(row('구글'), /1,234원.*\$0.35[\s\S]*&lt;표본&gt;/);
assert.equal((WRFuel.strip({ credits: cr }).match(/클로드 [AB]/g) || []).length, 2);
// 먼저 사라지는 키가 맨 앞, 다 쓴 키는 맨 뒤. 지난 날과 못 쓰는 키에는 '먼저 쓰기'를 붙이지 않는다
const day = n => new Date(Date.now() + n * 864e5).toISOString();
const S = [{ name: '가', left: 0, expires: day(1) }, { name: '나', left: 5, expires: day(20) }, { name: '다', left: 5, expires: day(3) }, { name: '라', left: 5, expires: day(2), usable: false }, { name: '마', left: null }];
const names = h => [...h.matchAll(/<p><b>(.)/g)].map(m => m[1]).join('');
assert.equal(names(WRFuel.wallet({ items: S })), '다나라마가');
assert.equal((WRFuel.wallet({ items: S }).match(/먼저 쓰기/g) || []).length, 1);
assert.match(WRFuel.strip({ credits: { items: S } }), /3일 안에 먼저 쓰기/);
assert.match(WRFuel.wallet({ items: S }), /일까지 다 쓰려면 하루 \$1\.25씩/);
// 사라지는 날은 마지막으로 쓸 수 있는 날. 오늘과 그날을 모두 센다.
for (const [expires, till, why] of [
  ['2027-01-01', '오늘 안에', '오늘 안에 다 써야 함'],
  ['2027-01-02', '내일까지', '내일까지 다 쓰려면 하루 $5씩'],
  ['2027-01-05', '4일 안에', '1월 5일까지 다 쓰려면 하루 $2씩'],
]) {
  const credits = { items: [{ name: '표본', left: 10, expires }] };
  assert.ok(WRFuel.strip({ credits }).includes(till + ' 먼저 쓰기'));
  assert.ok(WRFuel.wallet(credits).includes(why));
}
assert.doesNotMatch(WRFuel.strip({ credits: { items: [{ name: '바', left: 5, expires: day(-2) }] } }), /먼저 쓰기/);
console.log('크레딧 표본 값 통과');
