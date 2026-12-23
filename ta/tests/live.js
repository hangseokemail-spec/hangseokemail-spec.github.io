/* 장중 계산 확인: node ta/tests/live.js
   ① 여러 값으로 흔든 답이 석스 콜과 같은 계산(PBLive.tech)과 같은가 ② 화면에 적는 사는 값(gate)을 넘으면 정말 "사기"가 되고, 못 넘으면 안 되는가
   ③ 파는 값 아래면 정말 "모두 팔기"인가 ④ 값 자의 바늘 아래 칸이 답과 같은가. 시세는 지어낸 값이고 화면이나 자료에 쓰지 않는다. */
const fs = require('fs'), path = require('path'), R = f => JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', f), 'utf8'));
const PB = require('../../pb/live.js'); global.window = {PBLive: PB};
const T = require('../live.js'), D = R('ta/data/live.json'), IX0 = R('ta/data/index.json'), A = require('../act.js')({usd: v => v.toFixed(2), sgn: String, esc: String}); T.use(D);
const at = Date.parse(D.next + 'T18:00:00Z') / 1000, ci = Object.fromEntries(D.col.map((c, i) => [c, i])), IX = T.dress(IX0); let n = 0, bad = 0; const no = (...x) => { if (bad++ < 12) console.log('틀림', ...x) };
const q = (c, p) => [p, 0, at, c, c, Math.max(p, c), Math.min(p, c)], ok = (x, ...m) => { n++; if (!x) no(...m) };
for (const t in D.q) {
  if (/\.K[SQ]$/.test(t)) continue; const r = D.q[t], c = r[ci.close];
  for (const k of [.7, .85, .93, .97, .99, 1, 1.01, 1.04, 1.1, 1.3]) { const s = T.step(r, q(c, c * k), true), b = PB.tech(r, c * k, D.ta); ok(s && (s.state === 'edge' ? 'wait' : s.state) === b.state, t, k, s?.state, b.state); ok(s && (s.state === 'avoid') === (c * k < s.sell), t, k, '파는 값') }
  const g = T.gate(t, c); if (g.door) for (const [k, w] of [[1.0008, true], [.9992, false]]) { const s = T.step(r, q(c, g.gate * k), true); ok(s && (s.state === 'buy') === w, t, '사는 값', g.gate, k, s?.state) }
}
const O = o => Object.fromEntries(IX.cols.map((c, i) => [c, o[i]])), WORD = {buy: ['BUY'], avoid: ['SELL'], wait: ['HOLD', '반년'], edge: ['HOLD', '반년']};
for (const k of [0, .96, .99, 1.01, 1.04]) { const Q = {}; if (k) for (const t in D.q) Q[t] = q(D.q[t][ci.close], D.q[t][ci.close] * k); const B = k ? T.board(IX, Q) : IX;
  for (const r of B.rows) { if (/\.K[SQ]$/.test(r[0])) continue; const z = O(r), a = A.zones(z, false), b = A.zones(z, true), x = a.Z[a.at], y = b.Z[b.at], e = k ? 1e-4 : 2e-3, /* 종가의 답은 그날의 선으로 냈고, 화면의 선은 하루 옮겨 간 다음 날 것이다 */ hit = v => !((v.lo && z.close < v.lo * (1 - e)) || (v.hi && z.close > v.hi * (1 + e)));
    ok(WORD[z.state].some(w => x.w.startsWith(w) || /^\d+일 더 HOLD/.test(x.w)), z.t, k, z.state, x.w); ok((y.w === 'SELL') === (z.state === 'avoid'), z.t, k, z.state, y.w); ok(hit(x), z.t, k, '없는 사람 바늘', z.close, x); ok(hit(y), z.t, k, '가진 사람 바늘', z.close, y, z.stage) } }
console.log(`${n}번 견줌, 틀림 ${bad}`); process.exit(bad ? 1 : 0);
