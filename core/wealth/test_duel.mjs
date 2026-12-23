/* 추천 포트와 내 계좌 비교 화면 계산 시험 — 가짜 자료로. 돌리기: node core/wealth/test_duel.mjs */
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const D = await import(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'wealth', 'duel.js'));
let n = 0;
const ok = (c, m) => { if (!c) { console.error('실패:', m); process.exit(1); } n += 1; };
const near = (a, b) => Math.abs(a - b) < 1e-6;
const day = (i) => new Date(Date.UTC(2026, 0, 1 + i)).toISOString().slice(0, 10);
const acc = (id, base, pnl, o = {}) => ({ id, base, pnl, lo: pnl.map(() => 0), hi: pnl.map(() => 0), by: { X: pnl }, ...o });
const doc = { days: [0, 1, 2, 3].map(day), cost: 0.001, ask: [],
  acc: [acc('a', [100, 110, 99], [10, -11, 0]), acc('b', [300, 300, 300], [0, 30, 0])],
  ports: [{ id: 'atk', name: '공격', i0: 0, v: [100, 105, 100, 110], by: { X: [0.05, -5 / 105, 0.1] }, chg: [] }, { id: 'def', name: '방어', i0: 1, v: [100, 101, 102], by: {}, chg: [] }],
  bench: [{ id: 'SPY', name: 'S&P500', i0: 0, v: [100, 100, 100, 100] }] };
const st = (o) => ({ ...D.defaults(doc), ...o });
let v = D.build(doc, st({ accs: ['a'], ports: ['atk'] }));
ok(near(v.me.pct, -1) && near(v.me.dd, -10) && v.n === 3, '계좌 하나 누적과 낙폭');
ok(near(v.ports[0].pct, 10) && near(v.ports[0].gap, 11), '추천과 차이');
ok(near(Object.values(v.ports[0].by).reduce((a, b) => a + b, 0), 10), '종목 몫 합 = 수익률');
v = D.build(doc, st({ ports: ['atk'] }));
ok(near(v.me.pct, ((1 + 10 / 400) * (1 + 19 / 410) - 1) * 100), '모아 보기는 돈의 크기대로(단순 평균 아님)');
v = D.build(doc, st({ accs: ['a'] }));
ok(v.n === 2 && v.days[0] === day(1) && near(v.me.pct, -10), '늦게 시작한 추천을 고르면 모두 그날부터');
ok(near(v.ports.find((p) => p.id === 'atk').pct, (110 / 105 - 1) * 100), '늦은 시작일에 맞춰 다시 0부터');
const cut = { ...doc, acc: [doc.acc[0], acc('b', [300, 300], [0, 30])] };
ok(D.build(cut, st({ ports: ['atk'] })).n === 2, '시세가 덜 온 계좌가 있으면 모두 같은 날에서 끝남');
ok(D.build(cut, st({ ports: ['atk'], accs: ['a'] })).n === 3, '그 계좌를 빼면 끝까지');
const un = { ...doc, acc: [acc('a', [100, 100, 100], [9, 0, 0], { lo: [-2, 0, 0], hi: [2, 0, 0] })] };
v = D.build(un, st({ ports: ['atk'] }));
ok(near(v.unsure[1], 2) && D.follow(v, v.ports[0]).win === false, '오차 폭 안에서 앞선 것은 앞섰다고 보지 않음');
ok(!D.follow(v, v.ports[0]).ok, '기록이 짧으면 따를 근거가 아님');
const L = 70, flat = (r) => Array.from({ length: L + 1 }, (_, i) => 100 * (1 + r) ** i);
const long = { ...doc, days: [...Array(L + 1).keys()].map(day), bench: [], acc: [acc('a', Array(L).fill(100), Array(L).fill(0.1))], ports: [{ id: 'atk', name: '공격', i0: 0, v: flat(0.002), by: {}, chg: [] }] };
v = D.build(long, D.defaults(long)); ok(D.follow(v, v.ports[0]).ok, '더 벌고 덜 떨어지고 석 달이면 근거가 됨');
v = D.build(long, { ...D.defaults(long), per: '1w' }); ok(v.n === 5 && near(v.me.pct, (1.001 ** 5 - 1) * 100) && !D.follow(v, v.ports[0]).ok, '1주 성적만으로는 근거가 안 됨');
ok(!D.isReady(doc, '1m') && D.isReady(long, '3m'), '기록보다 긴 기간은 잠김');
ok(/덜 벌었습니다/.test(D.headline(D.build(doc, st({ accs: ['b'], ports: ['def'] })))[0]), '덜 번 추천을 그대로 말함');
ok(D.restore(doc, { accs: ['zz'], ports: [], per: '3m' }).accs.length === 2 && D.restore(doc, { per: '3m' }).per === 'all', '저장해 둔 것이 낡았으면 처음 값으로');
const ch = { port: '공격', id: 'atk', at: '2026-01-05T14:28+09:00', close: '2026-01-06T06:00+09:00', day: '2026-01-06', moves: [{ t: 'A', a: 22, b: 16 }, { t: 'B', a: 5, b: 0 }], now: { A: 16, C: 84 }, why: '이유 글', check: '검증 중' };
const nc = (at) => D.changeHtml(doc, ch, (k) => k, Date.parse(at));
ok(/이유 글/.test(nc('2026-01-05T15:00+09:00')) && /바꾸기 전.*바꾼 뒤.*22%<.*16%</s.test(nc('2026-01-05T15:00+09:00')) && /5%<.*없음/s.test(nc('2026-01-05T15:00+09:00')) && /검증 중/.test(nc('2026-01-05T15:00+09:00')), '바뀐 추천의 전후 비중과 이유');
ok(/1월 6일 06:00에 나오는 미국 증시 종가부터/.test(nc('2026-01-05T15:00+09:00')) && /계산하고 있습니다/.test(nc('2026-01-06T06:10+09:00')), '수익률을 세기 시작하는 종가를 알림');
ok(!D.waiting({ days: ['2026-01-06'] }, ch) && D.waiting(doc, ch), '그 종가가 계산에 들어가면 기다림이 끝남');
const cx = { nameOf: (x) => x, nameK: (k) => k, groups: [], accounts: [] }, hw = D.duelHtml({ ...doc, next: [ch] }, st({}), cx);
ok(hw.indexOf('du-wait') > 0 && hw.indexOf('du-wait') < hw.indexOf('du-side'), '기다리는 변경은 맨 위에');
ok(D.duelHtml(null, null, {}).includes('만들고 있습니다'), '자료가 없을 때');
const mv = { ...doc, acc: [acc('a', [120, 0], [12, 0], { flow: [-132, 0] }), acc('b', [120, 252], [12, 0], { flow: [132, 0] })] };
ok(near(D.merge(mv.acc).r[0], 0.1), '계좌 사이로 옮긴 돈은 분모에 두 번 넣지 않음');
v = D.build(un, st({ ports: ['atk'] })); v.ports[0].gap = 1; ok(/가릴 수 없습니다/.test(D.headline(v)[0]), '오차 폭 안이면 머리글도 단정하지 않음');
console.log(`비교 화면 시험 ${n}개 통과`);
