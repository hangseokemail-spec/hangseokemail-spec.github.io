/* 장중 계산 확인: node ta/tests/live.js
   ① 티커 파일로 만든 합계가 석스 콜의 재료(pb/live.json)와 같은가 ② 여러 값으로 흔들어도 답·점수가 석스 콜과 같고 점수의 속이 합과 맞는가
   ③ 어제 종가 그대로면 답이 뒤집히지 않는가. 시세는 지어낸 값이고 화면이나 자료에 쓰지 않는다. */
const fs = require('fs'), path = require('path'), R = f => JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', f), 'utf8'));
const PB = require('../../pb/live.js'); global.window = {PBLive: PB}; const T = require('../live.js'), J = R('pb/live.json'), IX = R('ta/data/index.json');
const at = Date.parse(J.next + 'T15:00:00Z') / 1000; let bad = 0, n = 0, own = 0, skip = 0; const no = (...x) => { if (bad++ < 12) console.log('틀림', ...x) };
for (const [t] of IX.rows) {
  if (/\.K[SQ]$/.test(t)) continue; const o = R(`ta/data/t/${t}.json`); if (o.inputs[0].as_of !== J.asof) { skip++; continue }
  const S = T.sums(o), q = J.q[t]?.[0]; if (!S) { skip++; continue } if (!q) own++;
  if (q) S.forEach((v, i) => { if (typeof v === 'string' ? v !== q[i] : Math.abs(v - q[i]) > Math.max(1e-4, Math.abs(q[i]) * 5e-5)) no(t, i, v, q[i]) });
  for (const k of [.7, .85, .93, .97, .99, 1, 1.01, 1.04, 1.1, 1.3]) {
    const c = (q || S)[0], p = c * k, v = T.view(o, [p, 0, at, c, c, Math.max(p, c), Math.min(p, c)], J); n++; if (!v) { no(t, k, '화면 자료 없음'); continue }
    const a = PB.tech(q || S, p, J.ta), b = PB.tech(S, p, J.ta), N = v.detail.numbers;
    if (a.state !== b.state || Math.abs(a.buy - b.buy) > .11 || Math.abs(a.sell - b.sell) > .11) no(t, k, a.state, b.state, a.buy, b.buy, a.sell, b.sell);
    if ((N.state === 'edge' ? 'wait' : N.state) !== a.state || v.scores.buy.value !== a.buy || v.scores.sell.value !== a.sell) no(t, k, '석스 콜과 다름');
    for (const s of ['buy', 'sell']) if (Math.abs(v.scores[s].parts.reduce((x, y) => x + y.points, 0) - v.scores[s].value) > .051) no(t, k, s, '합이 다름');
    if (N.state !== 'buy' && N.state !== 'avoid' && !(N.need > 0)) no(t, k, '살 가격 없음'); if ((N.state === 'avoid') !== (p < N.sell) && Math.abs(p / N.sell - 1) > 1e-4) no(t, k, '파는 선과 답이 어긋남', p, N.sell);
  }
}
console.log(`${n}번 견줌, 틀림 ${bad}. 석스 콜 재료에 없어 스스로 만든 종목 ${own}, 1년치가 없어 건너뛴 종목 ${skip}`); process.exit(bad ? 1 : 0);
