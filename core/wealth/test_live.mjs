/* 자산관리사 지금 값 시험(12/15) — wealth/live.js의 단계·말이 서버 trigger_watch.py와 같은지, liveDoc이 오늘 점을 바르게 얹는지.
   돌리기: node --experimental-default-type=module core/wealth/test_live.mjs (서버 Node 20)  (python3가 있으면 서버 쪽 답을 바로 뽑아 대조) */
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

globalThis.location = { origin: 'test' };
const HERE = path.dirname(fileURLToPath(import.meta.url));
const L = await import(path.join(HERE, '..', '..', 'wealth', 'live.js'));
const C = await import(path.join(HERE, '..', '..', 'wealth', 'compare.js'));
let n = 0;
const ok = (c, m) => { if (!c) { console.error('실패:', m); process.exit(1); } n += 1; };

const F = [
  [{ cond: { type: 'price_below', value: 90 }, action: 'AAA 5% 담기', state: '대기' }, { kind: 'price', now: 100, level: 90, dist_pct: -10 }],
  [{ cond: { type: 'price_below', value: 90 }, action: 'AAA 5% 담기', state: '대기' }, { kind: 'price', now: 92, level: 90, dist_pct: -2.2 }],
  [{ cond: { type: 'price_below', value: 90 }, action: 'AAA 5% 담기', state: '대기' }, { kind: 'price', now: 89, level: 90, dist_pct: 1.1 }],
  [{ cond: { type: 'price_below', value: 90 }, action: 'AAA 5% 담기', state: '발동' }, { kind: 'price', now: 84, level: 90, dist_pct: 7.1 }],
  [{ cond: { type: 'price_below', value: 90 }, action: 'AAA 5% 담기', state: '발동' }, { kind: 'price', now: 97, level: 90, dist_pct: -7.2 }],
  [{ cond: { type: 'price_above', value: 1500 }, action: '줄이기 10%→5%', state: '대기', say: { near: '거의 — {d}% 남음, {lv}' } }, { kind: 'price', now: 1470, level: 1500, dist_pct: 2.0 }],
  [{ cond: { type: 'price_range', lo: 100, hi: 110 }, action: '담기', state: '대기' }, { kind: 'price', now: 120, level: 110, lo: 100, hi: 110, dist_pct: -8.3 }],
  [{ cond: { type: 'ma_gap', ma: 200, op: '<=', value: -10 }, action: 'z', state: '대기' }, { kind: 'price', now: 88, level: 90, dist_pct: 2.3 }],
  [{ cond: { type: 'manual', text: 'x' }, action: 'm', state: '대기' }, { kind: 'manual' }],
  [{ cond: { type: 'price_below', value: 90 }, action: 'A 담기', state: '대기', account: 'a2', from_pct: 2.5, to_pct: 7 }, { kind: 'price', now: 91, level: 90, dist_pct: -1.1 }],
];
let PY = null;
try {
  const code = `import sys,json\nsys.path.insert(0,${JSON.stringify(HERE)})\nimport trigger_watch as TW\nF=json.loads(sys.stdin.read())\nout=[]\nfor x,m in F:\n    st,d=TW.stage_of(x,m)\n    out.append([st,TW.say_of(x,m,st,d)])\nprint(json.dumps(out,ensure_ascii=False))`;
  PY = JSON.parse(execFileSync('python3', ['-c', code], { input: JSON.stringify(F), encoding: 'utf-8' }));
} catch (e) { console.log('python3 없음 — 서버 대조는 건너뜀'); }
F.forEach(([t, m], i) => {
  const [st, d] = L.stageOf(t, m);
  const say = L.sayOf(t, m, st, d);
  if (PY) ok(PY[i][0] === st && PY[i][1] === say, `서버와 같은 단계·말 #${i}: 화면 ${st} "${say}" / 서버 ${PY[i][0]} "${PY[i][1]}"`);
});
ok(L.stageOf(F[0][0], F[0][1])[0] === 'far' && L.stageOf(F[1][0], F[1][1])[0] === 'near' && L.stageOf(F[2][0], F[2][1])[0] === 'near' && L.sayOf(F[2][0], F[2][1]).includes('아직 할 일 아님') && L.stageOf({ ...F[2][0], state: '발동' }, F[2][1])[0] === 'hit', '기다림 → 준비 → 선만 닿음은 준비 → 발동하면 지금');

/* liveMeasure — 서버 문턱에 지금 값 */
const t1 = { target: 'AAA', cond: { type: 'price_below', value: 90 }, measure: { kind: 'price', now: 100, level: 90, dist_pct: -10, vol: 2 } };
const m1 = L.liveMeasure(t1, { p: 91, at: 1 });
ok(m1.now === 91 && m1.dist_pct === -1.1 && m1.live && m1.vol_x === 0.55, `지금 값으로 거리 다시 (${JSON.stringify(m1)})`);
const tr = { target: 'B', cond: { type: 'price_range', lo: 100, hi: 110 }, measure: { kind: 'price', now: 120, level: 110, lo: 100, hi: 110, dist_pct: -8.3 } };
ok(L.liveMeasure(tr, { p: 105 }).dist_pct === 0, '가격대 안이면 거리 0');
ok(L.liveMeasure({ measure: { kind: 'indicator', now: 20 } }, { p: 5 }).now === 20, '지표 조건은 지금 값을 얹지 않음');

/* liveDoc — 서버 비교에 오늘 점 */
const doc = {
  asof: '2026-12-14', dates: ['2026-12-10', '2026-12-11', '2026-12-14'], fresh: false,
  items: [
    { id: 'blank-all-atk2', name: '공격', kind: 'port', start: '2026-12-10', i0: 0, v: [100, 101, 102], asof: '2026-12-14', lw: { AAA: 0.5, BBB: 0.3 }, lp: { AAA: 10, BBB: 20 } },
    { id: 'SPY', name: 'S&P500(SPY)', kind: 'bench', start: '2026-12-10', i0: 0, v: [100, 100, 101], asof: '2026-12-14', lw: { SPY: 1 }, lp: { SPY: 500 } },
    { id: 'QQQ', name: '나스닥100(QQQ)', kind: 'bench', start: '2026-12-10', i0: 0, v: [100, 100, 100], asof: '2026-12-14', lw: { QQQ: 1 }, lp: { QQQ: 400 } },
  ],
};
const Q = { AAA: { p: 11, d: '2026-12-15', at: 100 }, BBB: { p: 20, d: '2026-12-15', at: 90 }, SPY: { p: 505, d: '2026-12-15', at: 99 } };
const D = L.liveDoc(doc, (k) => Q[k] || null);
const P = D.items.find((x) => x.id === 'blank-all-atk2');
ok(D.asof === '2026-12-15' && D.dates.at(-1) === '2026-12-15' && D.live && D.fresh, '새 거래일 점이 붙음');
ok(Math.abs(P.v.at(-1) - 102 * (0.5 * 1.1 + 0.3 + 0.2)) < 1e-6, `포트 = 끝값 × (현금 + Σ 비중 × 지금/종가) (${P.v.at(-1)})`);
ok(D.items.find((x) => x.id === 'QQQ').asof === '2026-12-14', '지금 값이 없는 항목은 그대로(마지막 종가)');
const rows = C.table(D, ['blank-all-atk2', 'SPY'], 'since');
ok(Math.abs(rows[0].pct - (P.v.at(-1) - 100)) < 1e-6 && rows[0].spy != null, '표 수익률·SPY 대비가 오늘 점까지');
ok(L.liveDoc(doc, (k) => (k === 'AAA' ? Q.AAA : null)) === doc || !L.liveDoc(doc, (k) => (k === 'AAA' ? Q.AAA : null)).items[0].live, '비중 10% 넘게 지금 값이 없으면 포트는 안 얹음');
ok(L.liveDoc(doc, (k) => ({ p: 1, d: '2026-12-14', at: 1 })) === doc, '지금 값이 기준일과 같은 날이면 그대로');
ok(C.compareHtml(D, { sel: ['blank-all-atk2', 'SPY'], per: 'since' }).includes('실시간'), '비교 카드 머리에 실시간 표시');
ok(L.ysym('069500') === '069500.KS' && L.ysym('BRK.B') === 'BRK-B' && L.ysym('X', { y: 'x.ks' }) === 'X.KS', '야후 기호');
console.log(`지금 값 시험 ${n}개 통과`);
