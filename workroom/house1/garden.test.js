// node workroom/house1/garden.test.js — 정원 달력·배치 점검(브라우저 없이)
const G = require('./garden.js'), H = require('./house.js'), m = require('./house.json'), assert = require('assert');
const E = H.create(m, { top: 180, garden: G.footprints() });
let bad = 0;
for (const r of G.footprints()) for (let y = r[1]; y < r[3]; y += 2) for (let x = r[0]; x < r[2]; x += 2) { const k = E.key(x, y); if (E.MASK.person[k] || E.MASK.courier[k]) bad++; }
assert.strictEqual(bad, 0, '정원 칸이 걷기 도면에 열려 있음');
// 길(배달원 북쪽 길·현관 동쪽 길·발코니)과 겹치지 않음
const fl = id => m.floor.find(f => f[0] === id).slice(1), hit = (a, b) => a[0] < b[2] && b[0] < a[2] && a[1] < b[3] && b[1] < a[3];
for (const id of ['northPath', 'eastPath', 'deck']) for (const r of G.footprints()) assert(!hit(r, fl(id)), id + ' 겹침 ' + r);
// 계절(12/20 11:00 석스님 "나무는 없애자 … 계절에 맞는 꽃으로.. 다양한 색의 꽃으로"): 나무 0, 화단마다 철 따라 갈아 심어 늘 그 철 꽃
assert(G.PLANTS.every(p => p.kind === 'bed'), '나무·떨기나무가 남아 있음');
assert(Object.values(G.CROPS).every(c => c.fcs && c.fcs.length >= 3), '꽃마다 여러 색');
const on = d => G.at(d).map(({ p, s }) => [p.id, s]);
const want = { '2026-12-20': ['kale'], '2027-01-10': ['kale'], '2027-04-25': ['pansy', 'tulip'], '2027-04-15': ['daffodil'], '2027-07-25': ['petunia', 'zinnia', 'marigold'], '2027-09-25': ['cosmos'], '2027-10-15': ['mum'] };
assert(on('2027-02-15').every(([, s]) => s.fl < .02), '원주 2월 한겨울엔 노지 꽃 없음(네온 검토)');
for (const [d, ids] of Object.entries(want)) { const L = on(d), shown = new Set(L.filter(([, s]) => s.fl > .5).map(([id]) => id));
  for (const id of ids) assert(shown.has(id), d + ' ' + id + ' 안 핌');
}
for (let m = 1; m <= 12; m++) { const d = '2027-' + String(m).padStart(2, '0') + '-15', n = on(d).filter(([, s]) => s.fl > .3).length; console.log(d, '꽃 핀 화단', n + '/' + G.PLANTS.length, [...new Set(on(d).map(([id]) => G.CROPS[id].ko))].join('·')); }
// 같은 날 같은 모습(해마다)
assert.deepStrictEqual(G.at('2026-04-10'), G.at('2027-04-10'));
console.log('정원 점검 통과 — 정원 칸', G.footprints().length, '· 걷기 도면 열림 0 · 길 겹침 0');
