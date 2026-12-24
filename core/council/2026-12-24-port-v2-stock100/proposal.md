# v2.1 proposal — "equity 100% in normal times, step into bonds/gold by thirds in crashes"

Owner decided (12/24, twice): normal times 100% equity; accept bear drawdown up to −50% (charter bear limit −40% → −50%). Coordinator asked: choose bear-time details that depend least on any single choice; prefer staying inside −50% across many combinations over the best single number.

## Rule
- Universe: drop USO, DBC, SLV, HYG entirely.
- Every check day compute two boards with the unchanged v2 machinery (axis SMH/QQQ 40/40, 3 rotation slots, score mean(3,6,12m), 200d filter, keep within rank 6), each with its own held state:
  - Equity board: rotation = 24 equity ETFs; empty slot / freed axis share → SPY.
  - Defense board: rotation = 24 equity ETFs + TLT IEF LQD TIP GLD; empty slot → BIL.
- Stage k (0–3) = number of these that are on, from SPY total return vs its 252-day high (hysteresis): ≤−15% on / >−5% off; ≤−20% on / >−10% off; ≤−25% on / >−15% off.
- Target = (1 − k/3) × equity board + (k/3) × defense board. Stage 1 ≈ "raise defense to ~30% in a shock".
- Charter: normal −30% unchanged; bear −40% → −50%.

## Results (2007–26, CAGR % / MDD %; scripts staged/*.py, sleeves approximated as continuously-run boards, fill next close, 0.05% cost)
- v2 now: 13.8/−30.2, 5y 18.2/−29.4.
- v2.1 staged, Friday, bonds+gold: 13.6/−33.6, 5y 15.8/−29.9.
- Robustness, 45 combos (check weekday Mon–Fri × bear lag 0/10/20 days × all thresholds shifted −2/0/+2 pp):
  - staged bonds+gold: median −37.8, worst −44.0, beyond −40: 29%, beyond −50: 0%.
  - staged bonds only: median −37.6, worst −44.7, 0% beyond −50.
  - single switch at −20% (sleeve form): median −36.9, worst −51.0, 2% beyond −50.
  - 4 steps (−15/−20/−25/−30): worst −45.8~−47.2; two windows 252+126d: worst −47.4~−48.3; two steps −15/−25: worst −43.8~−44.2.
- Drop one defense asset (Friday): no TLT −39.7, no IEF −38.9, no LQD/TIP/GLD −33.5~−33.6.
- Normal-stage (k=0) worst drawdown by weekday: −24.8 to −27.4 (inside −30).
- Stage periods: −15%: 2008-01~2009-10, 2010-07~09, 2011-08~10, 2018-12~2019-02, 2020-03~06, 2022-05~2023-04, 2025-04~05. −20%: 2008-07~2009-09, 2020-03~05, 2022-06~08, 2022-09~2023-02. −25%: 2008-09~2009-09, 2020-03~04.

## Questions
1. Bugs or optimistic assumptions in the sleeve blend (blend.py run(): f applied from i+2 after a check day, blend cost 2×0.05%×|Δf|; boards run continuously instead of switching)?
2. Is "never beyond −50%" robust enough? Find the worst reasonable case (costs 0.15–0.3%, other start dates, larger lags).
3. Bonds+gold vs bonds only.
4. Implementation in the live engine (two boards, two held states, ledger/order sheet, transition from current v2 holdings, notifications).
Answer: verdict first, numbered findings with numbers.

## 페이블 review 2 (12/24, true single-portfolio engine in fable2/core.py)
Verdict: adopt with changes.
- Blend sound: true combined Friday 13.6/−33.5 vs sleeve 13.6/−33.6; no look-ahead.
- Calendar: live engine checks on week-last trading day → v2.1 13.2/−37.5 (bonds+gold), 13.2/−34.9 (bonds only). v2 13.8/−30.2.
- −50% robustness (6 calendars, bonds+gold): lag ≤20, shift ±3pp: worst −45.5 (cost 0.05%), −46.8 (0.15%), −48.8 (0.30%), 0% beyond −50. Lag 40: 5% beyond −50; lag 60: 12% (worst −52.8; with 0.30% cost −56.3).
- Holds if stage changes execute within ~4 weeks. Earlier thresholds (+3pp) trims worst to ~−41 for −0.4pp CAGR.
- Stage-0 worst DD −24.8~−27.4 (inside −30). 5y 15.5/−31.1 vs v2 18.2/−29.4. Turnover ~8.3×/yr.
- Bonds+gold vs bonds only: tie. Dependence is on Treasuries (no TLT and no IEF: −45.2/−47.4 live).
- Live traps: persist both boards' held lists + stage; defense board keeps running at k=0 (boards differ on 39% of check days); stage flags need own function on check-day close; DD_BEAR → −0.50; order sheet shows one net target; no transition trades today (boards identical at 12/18, stage 0, SPY −5.4% from high); show SPY distance to −15/−20/−25 and stage weekly; hard rule: stage change executes at the next close (checked daily, not weekly).

## Adopted changes to the proposal
- Stage is checked every trading day on the confirmed close and a stage change trades at the next close (only the boards' contents stay weekly).
- Keep bonds+gold (owner's words; tie with bonds only).
