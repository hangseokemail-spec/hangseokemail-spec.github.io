/* 자산관리사 첫 화면 안전 규칙 시험 — 옛 정리로 '할 일 없음'이라고 말하지 않는지. 돌리기: node core/wealth/test_today.mjs */
import { fileURLToPath } from 'node:url';
import path from 'node:path';

globalThis.location = { origin: 'test' };
globalThis.localStorage = globalThis.sessionStorage = { getItem: () => null, setItem() {}, removeItem() {} };
globalThis.document = { documentElement: { dataset: {} }, addEventListener() {}, querySelector: () => null };
globalThis.window = globalThis; globalThis.addEventListener = () => {};
const T = await import(path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'wealth', 'today.js'));
let n = 0;
const ok = (c, m) => { if (!c) { console.error('실패:', m); process.exit(1); } n += 1; };
const now = Date.parse('2026-12-22T12:00:00Z'), late = Date.parse('2026-12-24T00:00:00Z');
const S = { until: '2026-12-23T22:30+09:00', at: '2026-12-22T22:00+09:00', next: '다음', accounts: { a1: { jid: 'a1/20261214-1100.json', fp: 'F', date: '2026-12-14', tag: '조심', line: '줄', now: '지금', next: ['AAA 사기'], no: ['BBB'] } } };
const J = (id, fp = 'F') => ({ a1: { latest: { id, fp, headline: '새 결론', do_now: ['CCC'] } } });
const a = { id: 'a1', fp: 'F' }, old = J('a1/20261214-1100.json');
const s = T.accState(a, S, old, now);
ok(s.kind === 'ok' && s.next[0] === 'AAA 사기' && s.old === 8, '그대로');
ok(T.accState(a, S, J('a1/20261223-0900.json'), now).kind === 'newer', '새 판단이 나오면 옛 글을 쓰지 않음');
for (const [x, w] of [[{ id: 'a1', fp: 'G' }, '보유가 바뀜'], [{ id: 'a1', fp: '' }, '지문 없음']]) { const m = T.accState(x, S, old, now); ok(m.kind === 'moved' && !m.next.length, w); }
const E = { ...S, accounts: { a1: { ...S.accounts.a1, fp: '', empty: true } } };
ok(T.accState({ id: 'a1', fp: '', holdings: [] }, E, old, now).kind === 'ok', '모두 판 계좌');
for (const x of [{ id: 'a1', fp: '', holdings: [{}] }, { id: 'a1', fp: '' }, { id: 'a1', fp: 'G', holdings: [{}] }]) ok(T.accState(x, E, old, now).kind === 'moved', '모두 판 정리인데 보유가 생김');
ok(T.accState({ id: 'a1', fp: '', holdings: [] }, { ...S, accounts: { a1: { ...S.accounts.a1, fp: '' } } }, old, now).kind === 'moved', 'empty 표시 없음');
ok(T.accState({ id: 'a9', fp: 'F' }, S, {}, now).kind === 'moved', '정리에 없는 계좌');
const l = T.accState(a, S, old, late); ok(l.kind === 'late' && !l.next.length, '기한이 지나면 할 일을 숨김');
ok(T.accState(a, { ...S, until: undefined }, old, now).kind === 'late', '기한이 없으면 지난 것');
ok(T.sayOfScreen([s], S, [{ state: '대기' }, { state: '보류' }], now).cls === '', '할 일 없음');
for (const st of ['발동', '확인 필요', '충돌 — 협의체 중', '모르는 말']) ok(T.sayOfScreen([s], S, [{ state: st }], now).k === '확인 중', st);
ok(T.sayOfScreen([s], S, [], late).cls === 'check', '기한 지남');
const W = (...c) => T.sayOfScreen([s], { ...S, wait: [{ n: 'x', c: c.map((k) => [k, '', '']) }] }, [], now).k;
ok(W('y', 'q') === '확인 중' && W('y') === '확인 중' && W('y', 'n') === '매매할 일 없음' && W('n', 'q') === '매매할 일 없음', '기다리던 조건이 찼으면 할 일 없음이라고 하지 않음');
ok(T.sayOfScreen([s, { kind: 'moved' }], S, [], now).cls === 'check', '바뀐 계좌');
const Q = T.askItems([{ id: 'q2', q: '금리는?', at: '2026-12-22T01:00:00Z' }, { id: 'q1', q: 'x' }], { qa: [{ ids: ['q1'], q: 'x', g: 2 }] });
ok(Q.length === 2 && Q[0].id === 'q2' && Q[0].fresh && Q[0].g === 1 && Q[1].raws.length === 1, '새 질문이 앞에');
const X = (who, on = 'AAA') => ({ jid: 'a1/20261214-1100.json', who, on, ours: '유지', say: '팔자', why: '근거', not_taken: '이유' });
const B = { screen: { ...S, split: [X('아스트라'), X('오퍼스 1'), { ...X('아스트라'), jid: 'a1/20261201-0000.json' }] }, judgments: old, port_split: [{ port: '공격', ...X('아스트라', 'BBB') }] };
const F = T.frontSplits([a], B); ok(F.top.length === 2 && F.rest === 1 && /공격/.test(F.top[1].on), '첫 화면엔 아스트라와 추천 포트의 반대, 지난 판단의 의견은 빼고');
ok(!T.frontSplits([a], { ...B, judgments: J('a1/20261223-0900.json') }).top.some((x) => /AAA/.test(x.on)), '새 판단이 나오면 옛 반대 의견을 쓰지 않음');
ok(T.frontSplits([a], { ...B, judgments: { a1: { latest: { id: 'z', split: [X('아스트라', 'CCC')] } } } }).top[0].on.includes('CCC'), '판단 파일의 split이 먼저');
{ /* 내 계좌: 비교 화면과 같은 틀, 판단 글과 의견이 갈린 곳을 빠뜨리지 않는다 */
  const fs = await import('node:fs'), W = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'wealth'), q = /book\.js\?v=[^']+/.exec(fs.readFileSync(path.join(W, 'today.js'), 'utf8'))[0];
  const { BOOK } = await import(`${path.join(W, q)}`), was = BOOK.data;
  BOOK.data = { screen: { until: '2099-01-01', axes: Array(7).fill('묶음'), axis: { A: 1 }, accounts: { x: { who: '일반', tag: '조심', now: '결론 글', next: ['할 일'], no: ['안 할 일'], fp: 'f' } } }, judgments: { x: { latest: { split: [{ on: '갈린 것', ours: '결정', who: '위원', say: '의견', why: '근거', not_taken: '이유' }] } } } };
  const h = T.mineScreen({ accounts: [{ id: 'x', name: '계좌', fp: 'f', holdings: [{}] }], rowsOf: () => [{ key: 'A', name: '가', weight: 1, plPct: 0.1 }] }), at = ['td-pick', 'du-say', '결론 글', 'du-body', '100.0%', '할 일', '안 할 일', 'du-foot', '의견이 갈린 곳 1건', '근거', '이유', 'data-full="x"'].map((s) => h.indexOf(s));
  ok(at.every((v, i) => v > 0 && (!i || v > at[i - 1])), `내 계좌 화면의 순서 ${at}`);
  BOOK.data = was;
}
{ /* 모두 판 계좌: 살 종목 표가 보이고, 기한이 지나면 주식 수를 숨긴다 */
  const fs = await import('node:fs'), W = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..', 'wealth'), q = /book\.js\?v=[^']+/.exec(fs.readFileSync(path.join(W, 'today.js'), 'utf8'))[0];
  const { BOOK } = await import(`${path.join(W, q)}`), was = BOOK.data;
  const plan = { title: '살 종목', rows: [{ t: 'AAA', n: 12, usd: 1234.5, w: 19.8 }], left: 56.7, note: '기준', stepTitle: '사는 날', steps: [['09:20', '다시 계산']] };
  const D = (until) => ({ screen: { until, axes: Array(7).fill('묶음'), axis: {}, names: { AAA: '가 (AAA)' }, accounts: { x: { who: '일반', tag: '손볼 것', now: '결론', next: [], no: [], fp: '', empty: true, plan } } }, judgments: {} });
  const draw = (until) => { BOOK.data = D(until); return T.mineScreen({ accounts: [{ id: 'x', name: '계좌', fp: '', holdings: [] }], rowsOf: () => [] }); };
  const h = draw('2099-01-01'), o = draw('2020-01-01');
  ok(['가 (AAA)', '12주', '19.8%', '1,235달러', '57달러', '다시 계산'].every((v) => h.includes(v)), '살 종목 표');
  ok(!o.includes('12주'), '기한이 지나면 주식 수를 숨김');
  BOOK.data = was;
}
console.log(`첫 화면 시험 ${n}개 통과`);
process.exit(0);
