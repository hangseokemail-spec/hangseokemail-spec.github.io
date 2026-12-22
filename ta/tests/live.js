/* 장중 계산 확인: node ta/tests/live.js
   ① 티커 파일로 만든 합계가 석스 콜의 재료(pb/live.json)와 같은가 ② 여러 값으로 흔들어도 '이대로 마감하면'의 답이 석스 콜과 같은가
   ③ 확정된 답과 점수는 그대로인가. 시세는 지어낸 값이고 화면이나 자료에 쓰지 않는다. */
const fs = require('fs'), path = require('path'), R = f => JSON.parse(fs.readFileSync(path.join(__dirname, '..', '..', f), 'utf8'));
const PB = require('../../pb/live.js'); global.window = {PBLive: PB}; const T = require('../live.js'), J = R('pb/live.json'), IX = R('ta/data/index.json');
const at = Date.parse(J.next + 'T15:00:00Z') / 1000; let bad = 0, n = 0, own = 0, same = 0, skip = 0; const no = (...x) => { if (bad++ < 12) console.log('틀림', ...x) };
for (const [t] of IX.rows) {
  if (/\.K[SQ]$/.test(t)) continue; const o = R(`ta/data/t/${t}.json`); if (o.inputs[0].as_of !== J.asof) { skip++; continue }
  const S = T.sums(o), q = J.q[t]?.[0]; if (!S) { skip++; continue } if (!q) own++;
  if (q) S.forEach((v, i) => { if (typeof v === 'string' ? v !== q[i] : Math.abs(v - q[i]) > Math.max(1e-4, Math.abs(q[i]) * 5e-5)) no(t, i, v, q[i]) });
  for (const k of [.7, .85, .93, .97, .99, 1, 1.01, 1.04, 1.1, 1.3]) {
    const c = (q || S)[0], p = c * k, v = T.view(o, [p, 0, at, c, c, Math.max(p, c), Math.min(p, c)], J); n++; if (!v) { no(t, k, '화면 자료 없음'); continue }
    const a = PB.tech(q || S, p, J.ta), b = PB.tech(S, p, J.ta), x = v.live.state;
    if (a.state !== b.state || (x === 'edge' ? 'wait' : x) !== a.state) no(t, k, a.state, b.state, x);
    if (v.scores !== o.scores || v.detail !== o.detail || v.verdict !== o.verdict) no(t, k, '확정된 답이나 점수가 바뀜');
    if ((x === 'avoid') !== (p < o.detail.numbers.sell) && Math.abs(p / o.detail.numbers.sell - 1) > 1e-4) no(t, k, '파는 선과 답이 어긋남'); if (k === 1 && x !== o.detail.numbers.state) same++;
  }
}
console.log(`${n}번 견줌, 틀림 ${bad}. 어제 값 그대로인데 답이 달라지는 종목 ${same}. 석스 콜 재료에 없어 스스로 만든 종목 ${own}, 1년치가 없어 건너뛴 종목 ${skip}`); process.exit(bad ? 1 : 0);
