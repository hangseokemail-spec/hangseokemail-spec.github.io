/* 자산관리사 다섯 화면의 셈과 자료 모으기 — node core/wealth/test_look.mjs. 종목은 지어낸 이름만 쓴다 */
import fs from 'fs';
import { series, onto, table, run, inside, plan } from '../../wealth/look/calc.js';
import { famOf, sameHeld, collect, retOf, perfOf } from '../../wealth/look/data.js';
let n = 0, bad = 0; const ok = (t, c) => { n++; if (!c) { bad++; console.log('틀림:', t); } }, near = (a, b, e = 1e-6) => Math.abs(a - b) < e;

const F = (d0, c, dv = []) => ({ d0, dd: c.slice(1).map(() => 1), c, dv });
ok('배당을 다시 넣음', near(series(F(20260101, [100, 100, 110], [[20260102, 10]])).v[2], 1.1 * 1.1));
ok('시작 전은 빈 값', JSON.stringify(onto({ d: [20260102], v: [1] }, [20260101, 20260102, 20260103])) === '[null,1,1]');
ok('하루 늦춤', onto({ d: [20260101, 20260102], v: [1, 2] }, [20260102], 1)[0] === 1);

const N = 400, C = (f) => Array.from({ length: N }, (_, i) => f(i)), up = F(20250101, C((i) => 100 * 1.001 ** i)), wob = F(20250101, C((i) => 100 * (1 + .1 * Math.sin(i / 3)))), flat = F(20250101, C(() => 1300));
const files = { AAA: up, BBB: wob, QQQ: up, SPY: wob }, cal = { us: up, kr: up }, P = table(files, flat, cal, ['AAA', 'BBB']), r = run(P, { AAA: 60, BBB: 40 });
ok('흔들림 몫의 합은 100', near(Object.values(r.risk).reduce((a, b) => a + b), 100));
ok('흔들리는 종목의 몫이 큼', r.risk.BBB > 90);
ok('혼자 담으면 그 종목과 같음', near(run(P, { AAA: 100 }).R[1].st.cum, r.R[1].bench.QQQ.st.cum));
ok('시세 없는 종목은 빼고 이름을 남김', run(P, { AAA: 50, ZZZ: 50 }).miss[0] === 'ZZZ' && near(run(P, { AAA: 50, ZZZ: 50 }).R[1].offw, 50));
ok('아무 시세도 없으면 셈하지 않음', run(P, { ZZZ: 100 }) === null);

const I = inside([{ id: 'E1', w: 50, nm: '가', etf: true }, { id: 'AAA', w: 20, nm: '나' }, { id: 'E2', w: 30, nm: '다', etf: true }], { E1: { rows: [{ k: 'AAA', n: 'a', w: 10 }, { k: '채권', n: 'b', w: 90 }] } });
ok('직접과 ETF 속을 더함', I.length === 1 && near(I[0].w, 25) && near(I[0].d, 20));
const b = { need: 800, add: 100, rate: 8, months: 120, from: 0, spans: [48, 20], div: .05, net: .8, infl: 1.025 }, q = plan(b, { pool: 50000, segments: [{ pension: 0 }, { pension: 100 }, { pension: 200 }] });
ok('모은 돈과 쓸 돈은 서로 거꾸로', near(q.spendOf(q.target(700)), 700, .01));
ok('필요 수익률로 굴리면 목표에 닿음', near(q.real(q.grow(q.needRate(100000, 100, 120), 100)[120], 120), 100000, 1));

ok('계열: 장부가 먼저', famOf('123456', '무엇', { 123456: '반도체' }) === '반도체' && famOf('123456', '좋은 반도체') === '반도체' && famOf('AAA', '회사 이름') === '회사' && famOf('123456', '나스닥 채권혼합') === '채권혼합');
ok('보유 견주기', sameHeld({ A: 1 }, { A: 1 }) && !sameHeld({ A: 1 }, { A: 2 }) && !sameHeld({ A: 1 }, { A: 1, B: 1 }));
const ctx = (qty) => ({ accounts: [{ id: 'x1', name: '가계좌', holdings: [{ key: 'AAA', qty }] }, { id: 'x2', name: '나계좌', holdings: [] }], nameK: (t) => t, rowsOf: (id) => (id === 'x1' ? [{ key: 'AAA', value: 100, cost: 80, price: 11, prev: 10 }] : [{ key: 'CASH_KRW', value: 50, isCash: true }]), asset: (id) => ({ total: id === 'all' ? 150 : id === 'x1' ? 100 : 50, day: 1, dayPct: .01, byFx: 0, byStock: 1, stamp: '', fx: { now: 1300 } }) });
const now = Date.parse('2026-12-25T12:00+09:00'), book = (at) => ({ look: { at, acc: { x1: { title: '글', held: { AAA: 3 } } }, goals: {}, now: [{ go: 'x1' }], hold: [{ t: ['AAA'], nm: '가' }], well: [{ go: 'x1' }] } }), at = '2026-12-25T09:00+09:00';
let D = collect(ctx(3), book(at), null, null, now);
ok('보유가 같으면 글을 씀', D.A[0].title === '글' && !D.A[0].stale && D.hold.length === 1);
ok('비중과 수익률', near(D.A[0].s[0].w, 100) && near(D.A[0].pl, 25) && near(D.hold[0].day, 10) && near(D.hold[0].big, 100 / 150 * 100));
ok('현금 계좌', D.A[1].s[0].fam === '현금' && D.A[1].pl === null && !D.A[1].stale);
D = collect(ctx(4), book(at), null, null, now);
ok('보유가 바뀌면 그 계좌의 글을 내림', !D.A[0].title && D.A[0].stale && D.well.length === 0);
D = collect(ctx(3), book('2026-12-18T09:00+09:00'), null, null, now);
ok('오래된 글은 내림', !D.A[0].title && D.old && !D.now.length && !D.hold.length);
ok('글이 없어도 숫자는 나옴', collect(ctx(3), {}, null, null, now).A[0].won === 100);

/* 12/30: 국내 종가가 멈춘 계좌의 빈 날을 0%로 이어 '공격형보다 더 벌었다'고 적었다 */
{ const acc = (n) => ({ id: 'x1', base: Array(n).fill(100), flow: Array(n).fill(0), pnl: Array(n).fill(1), lo: Array(n).fill(0), hi: Array(n).fill(0), by: {} });
  const doc = (n) => ({ days: ['d0', 'd1', 'd2', 'd3', 'd4'], acc: [acc(n)], ports: [], bench: [{ id: 'SPY', name: 'S', i0: 0, v: [100, 101, 102, 103, 50] }] }), a = perfOf(doc(2), [{ id: 'x1', name: '가' }]), b = perfOf(doc(4), [{ id: 'x1', name: '가' }]);
  ok('늦은 계좌가 있으면 모두 그날까지만', a.days.length === 3 && a.late && a.l.every((l) => l.line.length === 3) && near(a.l.at(-1).pct, 2, 1e-6));
  ok('다 있으면 끝까지', b.days.length === 5 && !b.late); }

/* 12/30 고장: 서버가 은퇴 총액을 못 셈해 {reason}만 보내자 오늘·추천·목표·성적 화면이 통째로 비었다 */
const sg = [{ pension: 0 }, { pension: 1 }, { pension: 2 }], W = [{ id: 'x1', won: 3e6 }, { id: 'x2', won: 1e6 }];
ok('이유만 오면 은퇴 칸만 비움', retOf({ reason: '모름', gone: ['x1'] }, W) === null && retOf(null, W) === null);
ok('총액이 없으면 지금 값으로 합함', retOf({ reason: '모름', segments: sg, accounts: ['x1', 'x2'] }, W).pool === 400);
ok('한 계좌라도 모르면 합하지 않음', retOf({ segments: sg, accounts: ['x1', 'x9'] }, W) === null && retOf({ segments: sg }, W) === null);
D = collect(ctx(3), { ...book(at), perf: { acct: { goals: { retire: { reason: '모름' }, kids: { x1: { reason: '모름' } } } } } }, null, null, now);
ok('이유만 온 목표로도 화면 자료가 만들어짐', D.goals.ret === null && !Object.keys(D.goals.kid).length);

/* 공개 저장소: 장부에서 와야 할 말이 코드에 없어야 함 */
const src = ['look.js', 'look/view.js', 'look/data.js', 'look/calc.js', 'look/round.js'].map((f) => fs.readFileSync(new URL(`../../wealth/${f}`, import.meta.url), 'utf8')).join('\n');
ok('금액·가족·종목이 코드에 없음', !/\d{3,}만 원|공무원연금|스무 살|앤트로픽|엔비디아|'(ANT|GOOGL|META|AVGO|SMH|QQQM|SPCX)'/.test(src));
console.log(bad ? `${bad}/${n} 틀림` : `자산관리사 새 화면 시험 ${n}개 통과`); process.exit(bad ? 1 : 0);
