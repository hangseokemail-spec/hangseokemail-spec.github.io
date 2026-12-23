// 노후 계산 점검(2026-11-22): 연금 시작 연도(현행법), 해마다 매달 쓸 돈 표, 최대로 쓸 수 있는 생활비
import { computePlan, defaultPensionYear, pensionStartAge, yearlySpend, thisYear, legacyNominal, eventReps, retirementSchedule } from '../js/core/plan.js';

let ok = 0, bad = 0;
const t = (name, cond, info = '') => { if (cond) ok++; else { bad++; console.log('실패', name, info); } };
const Y = thisYear();

// 국민연금: 출생연도 구간(국민연금법 제61조)
for (const [birth, age] of [[1955, 61], [1958, 62], [1962, 63], [1966, 64], [1969, 65], [1981, 65], [1995, 65]]) {
  const d = defaultPensionYear('national', Y - birth, 60);
  t(`국민연금 ${birth}년생`, d.age === age && d.year === birth + age, JSON.stringify(d));
}
// 공무원연금: 퇴직 연도 구간(1996년 이후 임용)
for (const [retireYear, age] of [[2026, 62], [2028, 63], [2031, 64], [2033, 65], [2040, 65]]) {
  const birth = retireYear - 60, d = defaultPensionYear('civil', Y - birth, 60);
  t(`공무원연금 ${retireYear}년 퇴직`, d.age === age, JSON.stringify(d));
}
t('연도 → 나이', pensionStartAge({ startYear: Y + 20 }, 45) === 65);
t('예전 나이 값', pensionStartAge({ startAge: 63 }, 45) === 63);

const st = { age: 45, retireAge: 58, endAge: 90, inflation: 2.5, initial: 6e8, monthly: 3e6, monthlyGrowth: 0, accSegs: [{ from: 1, to: null, rate: 6 }], decSegs: [{ from: 1, to: null, rate: 4 }], expenseToday: 5e6, pensions: [{ kind: 'national', monthly: 1.2e6, startYear: Y + 20, indexed: true }], events: [], legacy: 0 };
const r = computePlan(st);
const rows = yearlySpend(st, r);
t('표 길이 = 쓰는 기간', rows.length === 32, rows.length);
t('첫 해 = 은퇴 연도', rows[0].year === Y + 13 && rows[0].age === 58);
t('첫 해 생활비 = 현재 가치 × 물가^13년', Math.abs(rows[0].expense - 5e6 * 1.025 ** 13) < 1);
t('해마다 물가만큼 오름', Math.abs(rows[5].expense / rows[4].expense - 1.025) < 1e-9);
const ps = rows.find((x) => x.pensionStart);
t('연금 시작 연도', ps && ps.year === Y + 20 && ps.age === 65, ps && ps.year);
t('연금도 물가만큼', ps && Math.abs(ps.pension - 1.2e6 * 1.025 ** 20) < 1);
t('꺼내 쓰는 돈 = 생활비 − 연금', Math.abs(ps.fromAssets - (ps.expense - ps.pension)) < 1);
t('마지막 해 말 잔액 = 끝 잔액', Math.abs(rows.at(-1).endBalance - r.lp.endBalance) < 1);

// 바닥나는 계획
const st2 = { ...st, initial: 5e7, monthly: 7.4e5 };
const r2 = computePlan(st2), rows2 = yearlySpend(st2, r2);
const d2 = rows2.findIndex((x) => x.depleted);
t('바닥난 해 표시', d2 >= 0 && r2.lp.depletionAge != null && rows2[d2].age === r2.lp.depletionAgeYears, `${d2} ${r2.lp.depletionAgeYears}`);
t('바닥난 뒤 꺼낼 돈 0', rows2.slice(d2 + 1).every((x) => x.fromAssets === 0 && x.endBalance === 0));
t('모자란 돈 표시', rows2.at(-1).short > 0);

// 최대로 쓸 수 있는 생활비: 남길 돈을 지킴
const st3 = { ...st, legacy: 1e8 };
const se = computePlan(st3).alts.find((a) => a.id === 'expense');
const r3 = computePlan({ ...st3, expenseToday: se.value, _noAlt: true });
t('최대 생활비 → 남길 돈만 남음', r3.lp.depletionAge == null && Math.abs(r3.lp.endBalance - 1e8) < 1e6, r3.lp.endBalance);

// 남길 돈을 현재 가치로: 기대 수명 해의 통장 숫자 = 현재 가치 × 물가^(기대 수명 − 나이)
const st4 = { ...st, legacyToday: 1e8 };
t('남길 돈 현재 가치 → 그해 숫자', Math.abs(legacyNominal(st4) - 1e8 * 1.025 ** 45) < 1);
const se4 = computePlan(st4).alts.find((a) => a.id === 'expense');
const r4 = computePlan({ ...st4, expenseToday: se4.value, _noAlt: true });
t('현재 가치 남길 돈 지키며 최대 생활비', r4.lp.depletionAge == null && Math.abs(r4.lp.endBalance - legacyNominal(st4)) < 2e6, r4.lp.endBalance);
t('남길 돈이 크면 생활비가 줄어듦', se4.value < computePlan(st).alts.find((a) => a.id === 'expense').value);

// 은퇴를 걸치는 해마다 반복 목돈(12/22 다3): 시작 나이와 상관없이 4번 다 한 번씩 빠져야 함
const sv = { ...st, age: 45, retireAge: 60, inflation: 0, monthly: 0, initial: 1e9, expenseToday: 0, pensions: [], accSegs: [{ from: 1, to: null, rate: 0 }], decSegs: [{ from: 1, to: null, rate: 0 }], _noAlt: true };
const endOf = (e, o = {}) => computePlan({ ...sv, ...o, events: e ? [{ amount: 2e7, years: 4, dir: 'out', inflate: true, ...e }] : [] }).lp.endBalance;
const base0 = endOf(null);
for (const age of [56, 57, 58, 59, 60]) t(`반복 목돈 ${age}세 시작 → 8,000만 원`, Math.abs(base0 - endOf({ age }) - 8e7) < 1, base0 - endOf({ age }));
t('은퇴 나이 당해 한 번짜리는 한 번만', Math.abs(base0 - endOf({ age: 60, years: 1 }) - 2e7) < 1);
const inA = computePlan({ ...sv, expenseToday: 1e7, events: [{ age: 58, amount: 2e7, years: 4, dir: 'in' }] }), inB = computePlan({ ...sv, expenseToday: 1e7, events: [{ age: 60, amount: 2e7, years: 4, dir: 'in' }] });
t('은퇴를 걸치는 수입도 네 번', Math.abs(inA.lp.endBalance - inB.lp.endBalance) < 1, `${inA.lp.endBalance} ${inB.lp.endBalance}`);
const infl = computePlan({ ...sv, inflation: 3, events: [{ age: 58, amount: 2e7, years: 4, dir: 'out' }] });
t('물가 기준 연도 그대로(지금 나이부터)', Math.abs(infl.lp.rows[0].event - 2e7 * 1.03 ** 15) < 1 && Math.abs(infl.lp.rows[12].event - 2e7 * 1.03 ** 16) < 1, infl.lp.rows[0].event);

// 반복 횟수는 양의 정수로, 적립기·은퇴기가 같은 수(12/22 다3 두 번째 — 아스트라·dot)
for (const [y, n] of [[3.8, 3], ['3.8', 3], [0.5, 1], [0, 1], [-1, 1], ['x', 1], [null, 1], [undefined, 1], ['2', 2], [4, 4], [1e9, 100], [Infinity, 100]]) t(`횟수 ${y} → ${n}`, eventReps(y) === n, eventReps(y));
const cnt = (e, o = {}) => Math.round((endOf(null, o) - endOf(e, o)) / 2e7 * 1000) / 1000;
for (const age of [50, 58, 62]) t(`횟수 3.8은 ${age}세 시작이어도 3번`, cnt({ age, years: 3.8 }) === 3, cnt({ age, years: 3.8 }));
for (const age of [50, 58, 62]) t(`횟수 0.5·0·-1은 ${age}세 시작이어도 1번`, [0.5, 0, -1].every((y) => cnt({ age, years: y }) === 1));
const t0 = Date.now();
t('금액을 횟수 칸에 넣어도 멈추지 않음(3천만 → 100번, 끝 나이까지만)', cnt({ age: 58, years: 3e7 }) === 32 && Date.now() - t0 < 2000, `${cnt({ age: 58, years: 3e7 })} ${Date.now() - t0}ms`);
t('끝 나이 당해는 안 들어감(89세까지)', cnt({ age: 88, years: 4 }) === 2 && cnt({ age: 90, years: 1 }) === 0 && cnt({ age: 89, years: 1 }) === 1);
t('지금 나이 당해 회차는 안 들어감(다음 해부터)', cnt({ age: 45, years: 1 }) === 0 && cnt({ age: 45, years: 2 }) === 1 && cnt({ age: 46, years: 1 }) === 1);
const i3 = { inflation: 3 }, got3 = endOf(null, i3) - endOf({ age: 58 }, i3), want3 = [58, 59, 60, 61].reduce((a, g) => a + 2e7 * 1.03 ** (g - 45), 0);
t('물가 3%에서 은퇴를 걸치는 네 번의 금액 합', Math.abs(got3 - want3) < 2, `${got3} ${want3}`);

// 은퇴기 표를 바로 부를 때 나이가 글자여도 같은 값(12/22 다3 세 번째 — 아스트라: '65' + 1 = '651')
const evOf = (age, o = {}) => retirementSchedule({ currentAge: 45, retireAge: 60, endAge: 90, monthlyExpenseToday: 0, inflation: 0.03, pensions: [], allowSurplus: true, events: [{ age, amount: 2e7, years: 2, dir: 'out', inflate: true, ...o }] }).rows.filter((x) => x.event).map((x) => [x.k, Math.round(x.event)]);
t("글자 나이 '65' = 숫자 65(월 위치·물가)", JSON.stringify(evOf('65')) === JSON.stringify(evOf(65)) && evOf('65').length === 2 && evOf('65')[0][0] === 60 && evOf('65')[1][0] === 72, JSON.stringify(evOf('65')));
t('글자 나이의 물가 = 지금 나이부터 20·21년', evOf('65')[0]?.[1] === Math.round(2e7 * 1.03 ** 20) && evOf('65')[1]?.[1] === Math.round(2e7 * 1.03 ** 21), JSON.stringify(evOf('65')));
t('물가 안 붙이는 목돈도 글자 나이로 두 번', JSON.stringify(evOf('65', { inflate: false })) === JSON.stringify([[60, 2e7], [72, 2e7]]), JSON.stringify(evOf('65', { inflate: false })));

console.log(`plan: 통과 ${ok} / 실패 ${bad}`);
if (bad) process.exit(1);
