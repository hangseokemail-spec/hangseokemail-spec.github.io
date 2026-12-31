// node --test calc.test.cjs — 지어낸 자료만 쓴다
const test = require('node:test');
const assert = require('node:assert/strict');
const path = require('node:path');
const C = require(path.join(__dirname, 'calc.js'));
const { cases } = require(path.join(__dirname, 'cases.json'));

/* ---------- fitQuote ---------- */
// 씨앗 고정 난수
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32); }

// 작은 문제를 전부 세어 (남는 돈, 바꾼 줄, 수량 변화) 순 상위 3개 열쇠를 낸다
function brute(lines, target) {
  const dom = lines.map((l) => {
    if (l.lock || l.unit === 0) return [l.qty];
    const min = l.min ?? 0, max = l.max ?? Math.max(l.qty * 2, l.qty + 10), a = [];
    for (let v = min; v <= max; v++) a.push(v);
    return a;
  });
  const keys = [];
  const q = new Array(lines.length);
  (function go(i, total) {
    if (total > target) return;
    if (i === lines.length) {
      let c = 0, d = 0;
      lines.forEach((l, k) => { if (q[k] !== l.qty) c++; d += Math.abs(q[k] - l.qty); });
      keys.push([target - total, c, d]);
      return;
    }
    for (const v of dom[i]) { q[i] = v; go(i + 1, total + lines[i].unit * v); }
  })(0, 0);
  keys.sort((a, b) => a[0] - b[0] || a[1] - b[1] || a[2] - b[2]);
  return keys.slice(0, 3);
}

test('fitQuote: 무작위 작은 문제 200개를 전부 세어 본 답과 같다', () => {
  const r = rng(20261224);
  for (let t = 0; t < 200; t++) {
    const n = 1 + Math.floor(r() * 4);
    const lines = [];
    for (let i = 0; i < n; i++) {
      const qty = Math.floor(r() * 5);
      const ln = { id: 'L' + i, name: '물품' + i, unit: [0, 300, 1200, 2500, 4700, 9900][Math.floor(r() * 6)], qty };
      if (r() < 0.2) ln.lock = true;
      if (r() < 0.3) { ln.min = Math.max(0, qty - 2); ln.max = qty + 3; }
      lines.push(ln);
    }
    const now = lines.reduce((a, l) => a + l.unit * l.qty, 0);
    const target = Math.max(0, Math.round(now * (0.6 + r() * 0.9)));
    const res = C.fitQuote({ lines, target });
    const want = brute(lines, target);
    const got = res.options.map((o) => [o.left, o.changed, o.lines.reduce((a, x) => a + Math.abs(x.qty - x.was), 0)]);
    assert.deepEqual(got, want, `사례 ${t}: ${JSON.stringify({ lines, target })}`);
    assert.equal(res.partial, false);
    for (const o of res.options) {
      assert.ok(o.total <= target);
      assert.equal(o.exact, o.total === target);
      o.lines.forEach((x, i) => {
        assert.equal(x.sum, lines[i].unit * x.qty); // 단가는 그대로
        if (lines[i].lock) assert.equal(x.qty, lines[i].qty);
      });
    }
  }
});

test('fitQuote: 단가를 바꾸지 않고 정확히 맞춘다', () => {
  const res = C.fitQuote({ target: 100000, lines: [
    { id: 'a', name: '공책', unit: 1500, qty: 30 },
    { id: 'b', name: '연필', unit: 500, qty: 50, lock: true },
    { id: 'c', name: '지우개', unit: 700, qty: 20 },
  ] });
  assert.equal(res.now, 84000);
  assert.ok(res.options[0].exact);
  assert.equal(res.options[0].lines[1].qty, 50);
  assert.ok(res.options.length <= 3);
});

test('fitQuote: 잘못된 입력과 못 맞추는 경우는 why', () => {
  assert.match(C.fitQuote({ lines: [], target: 1000 }).why, /비어/);
  assert.match(C.fitQuote({ lines: [{ id: 'a', unit: -5, qty: 1 }], target: 10 }).why, /단가/);
  assert.match(C.fitQuote({ lines: [{ id: 'a', unit: 5, qty: 1.5 }], target: 10 }).why, /수량/);
  assert.match(C.fitQuote({ lines: [{ id: 'a', unit: 5, qty: 1 }], target: -1 }).why, /예산/);
  assert.match(C.fitQuote({ lines: [{ id: 'a', unit: 5, qty: 1 }], target: 10.5 }).why, /예산/);
  const over = C.fitQuote({ lines: [{ id: 'a', unit: 5000, qty: 3, lock: true }], target: 1000 });
  assert.equal(over.options.length, 0);
  assert.ok(over.why);
  // 단가 0원·수량 0
  const zero = C.fitQuote({ lines: [{ id: 'a', unit: 0, qty: 4 }, { id: 'b', unit: 1000, qty: 0 }], target: 3500 });
  assert.equal(zero.options[0].total, 3000);
  assert.equal(zero.options[0].lines[0].qty, 4);
  // 예산 0원
  const z = C.fitQuote({ lines: [{ id: 'a', unit: 100, qty: 3 }], target: 0 });
  assert.equal(z.options[0].total, 0);
});

test('fitQuote: 줄 40개·예산 1억 원도 1초 안', () => {
  const r = rng(7);
  const lines = [];
  for (let i = 0; i < 40; i++) lines.push({ id: 'x' + i, name: '품목' + i, unit: 1000 + Math.floor(r() * 400000), qty: 1 + Math.floor(r() * 30) });
  const t0 = Date.now();
  const res = C.fitQuote({ lines, target: 100000000 });
  const ms = Date.now() - t0;
  assert.ok(ms < 1000, `${ms}ms`);
  assert.ok(res.options.length >= 1);
  assert.equal(typeof res.partial, 'boolean');
  for (const o of res.options) assert.ok(o.total <= 100000000);
});

/* ---------- reconcile ---------- */
const plan = [{ item: '운영비', amount: 3000000 }, { item: '여비', amount: 500000 }, { item: '자산취득비', amount: 2000000 }];
const requests = [
  { id: 'R1', date: '2026-11-02', title: '독서 행사 간식 구입', item: '운영비', amount: 240000 },
  { id: 'R2', date: '2026-11-05', title: '과학실 실험 도구 구입', item: '운영비', amount: 600000 },
  { id: 'R3', date: '2026-11-10', title: '교원 출장 여비(가람교육청)', item: '여비', amount: 80000 },
  { id: 'R4', date: '2026-11-20', title: '도서관 책장 구입', item: '자산취득비', amount: 1500000 },
  { id: 'R5', date: '2026-12-01', title: '겨울 방학 캠프 버스 임차', item: '운영비', amount: 900000 },
];
const pays = [
  { id: 'P1', date: '2026-11-04', what: '독서행사 간식 구입 대금', item: '운영비', amount: 240000 },
  { id: 'P2', date: '2026-11-12', what: '과학실 실험도구 1차', item: '운영비', amount: 350000 },
  { id: 'P3', date: '2026-11-25', what: '과학실 실험도구 2차', item: '운영비', amount: 250000 },
  { id: 'P4', date: '2026-11-11', what: '출장 여비 지급', item: '여비', amount: 76500 },
  { id: 'P5', date: '2026-11-28', what: '도서관 책장 구입', item: '자산취득비', amount: 1500000 },
  { id: 'P6', date: '2026-12-02', what: '독서행사 간식 일부 환불', item: '운영비', amount: -30000 },
  { id: 'P7', date: '2026-12-03', what: '복사 용지 구입', item: '', amount: 45000 },
];

test('reconcile: 같은 금액·나눠 집행·금액 다름·환불·짝 없음', () => {
  const r = C.reconcile({ plan, requests, pays });
  const byReq = Object.fromEntries(r.pairs.map((p) => [p.request.id, p]));
  assert.deepEqual(byReq.R1.pays.map((p) => p.id), ['P1', 'P6']); // 환불이 붙는다
  assert.equal(byReq.R1.gap, -30000);
  assert.deepEqual(byReq.R2.pays.map((p) => p.id), ['P2', 'P3']); // 두 번에 나눠 집행
  assert.equal(byReq.R2.gap, 0);
  assert.equal(byReq.R3.gap, -3500);
  assert.equal(byReq.R3.sure, false); // 금액이 다르면 확실하지 않음
  assert.equal(byReq.R4.sure, true);
  assert.deepEqual(r.onlyRequest.map((x) => x.id), ['R5']);
  assert.deepEqual(r.onlyPay.map((x) => x.id), ['P7']);
  // 숫자는 바꾸지 않는다: 집행 합계 = 원래 집행의 합
  assert.equal(r.total.paid, pays.reduce((a, p) => a + p.amount, 0));
  assert.equal(r.total.plan, 5500000);
  assert.equal(r.total.left, r.total.plan - r.total.paid);
  const run = r.items.find((x) => x.item === '운영비');
  assert.equal(run.paid, 240000 + 350000 + 250000 - 30000);
  assert.ok(r.items.some((x) => x.item === '' && x.paid === 45000));
  assert.ok(r.notes.some((n) => /비목이 비어/.test(n)));
  assert.ok(r.notes.some((n) => /나눠 집행/.test(n)));
  assert.ok(r.notes.some((n) => /겨울 방학 캠프/.test(n)));
});

test('reconcile: 빈 입력과 계획 초과', () => {
  const e = C.reconcile({ plan: [], requests: [], pays: [] });
  assert.deepEqual(e.total, { plan: 0, paid: 0, left: 0 });
  const o = C.reconcile({ plan: [{ item: '운영비', amount: 1000 }], requests: [], pays: [{ id: 'P', date: '2026-12-01', what: '간식', item: '운영비', amount: 1500 }] });
  assert.equal(o.items[0].left, -500);
  assert.ok(o.notes.some((n) => /더 썼습니다/.test(n)));
});

/* ---------- findJobs ---------- */
test('findJobs: 지어낸 공문 20개·메신저 30개', () => {
  const miss = [];
  for (const c of cases) {
    const got = C.findJobs(c.text, c.base);
    let ok = got.length === c.expect.length;
    c.expect.forEach((e, i) => {
      if (!got[i]) { ok = false; return; }
      for (const k of Object.keys(e)) if (got[i][k] !== e[k]) ok = false;
    });
    if (!ok) miss.push(c.id + ' ' + JSON.stringify(got.map((g) => [g.due, g.time, g.act, g.to, g.how])));
  }
  assert.deepEqual(miss, []);
  assert.ok(cases.filter((c) => c.expect.length === 0).length >= 10);
});

test('findJobs: 경계 — 연도 넘김·요일 어긋남·지난 날·전화·금액', () => {
  const j = C.findJobs('1. 8.(금)까지 제출', '2026-12-24');
  assert.equal(j[0].due, '2027-01-08');
  assert.equal(j[0].sure, true);
  const w = C.findJobs('12.29.(월)까지 제출 바랍니다', '2026-12-24');
  assert.equal(w[0].sure, false);
  assert.equal(C.findJobs('12. 20.(일)까지 제출', '2026-12-24').length, 0);
  assert.equal(C.findJobs('연락처 010-1228-3344, 금액 12,280원', '2026-12-24').length, 0);
  assert.equal(C.findJobs('', '2026-12-24').length, 0);
  assert.equal(C.findJobs('내일까지 제출', 'bad-date').length, 0);
  const m = C.findJobs('월말까지 제출', '2027-02-10');
  assert.equal(m[0].due, '2027-02-28');
  const nx = C.findJobs('다음 주 월요일까지 회신', '2026-12-27'); // 일요일 기준
  assert.equal(nx[0].due, '2026-12-28');
  assert.equal(nx[0].calc, true);
});
