// node workroom/house1/garden.test.js — 정원 달력·배치 점검(브라우저 없이)
const G = require('./garden.js'), H = require('./house.js'), m = require('./house.json'), assert = require('assert');
const E = H.create(m, { top: 180, garden: G.footprints() });
let bad = 0;
for (const r of G.footprints()) for (let y = r[1]; y < r[3]; y += 2) for (let x = r[0]; x < r[2]; x += 2) { const k = E.key(x, y); if (E.MASK.person[k] || E.MASK.courier[k]) bad++; }
assert.strictEqual(bad, 0, '정원 칸이 걷기 도면에 열려 있음');
// 길(배달원 북쪽 길·현관 동쪽 길·발코니)과 겹치지 않음
const fl = id => m.floor.find(f => f[0] === id).slice(1), hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
for (const id of ['northPath', 'eastPath', 'deck']) for (const r of G.footprints()) assert(!hit(r, fl(id)), id + ' 겹침 ' + r);
// 계절: 꽃 없는 겨울엔 꽃 0, 봄 벚꽃·가을 단풍·겨울 열매
const at = d => Object.fromEntries(G.at(d).map(({ p, s }) => [p.id, s]));
for (const d of ['2026-12-20', '2027-01-20', '2027-02-10']) for (const [id, s] of Object.entries(at(d))) assert(s.fl < .02, d + ' ' + id + ' 꽃이 핌');
assert(at('2027-04-12').cherry.fl > .9 && at('2027-04-12').cherry.leaf < .2, '벚꽃은 잎보다 먼저 4/12 만개');
assert(at('2027-10-28').maple.stage === '단풍');
assert(at('2027-01-20').sansuyu.fr > .5 && at('2027-01-20').nak.fr > .5, '산수유·낙상홍 겨울 열매');
assert(at('2027-06-28').maesil.fr === 0, '매실은 6월 말 따고 없음');
assert(at('2027-05-30').peony.stage === '만개' && at('2027-07-12').hydrangea.stage === '만개');
// 같은 날 같은 모습(해마다)
assert.deepStrictEqual(G.at('2026-04-10'), G.at('2027-04-10'));
console.log('정원 점검 통과 — 정원 칸', G.footprints().length, '· 걷기 도면 열림 0 · 길 겹침 0');
