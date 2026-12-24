# Port v2 rule change review — "equity 100% in normal times, bonds/gold only in bear markets"

Owner decision (12/24): adopt "normal times 100% equity; in a bear market allow bonds and gold". Charter drawdown limits: normal −30%, bear −40%.

## Current v2 (live, engine core/criteria/engine/port_v2.py, config core/criteria/current.json portfolio_v2)
- Axis: SMH 40%, QQQ 40% (TR). Full if above 200d MA, half if 12m return > BIL's, else 0; freed share goes to rotation.
- Rotation: 3 slots from 33 non-AI ETFs, score = mean(3,6,12m return), must be above 200d MA, keep held while rank ≤ 6, empty slot → BIL.
- Bear flag (Model.bear): SPY TR −20% from 252d high → on next day; off when back inside −10%.
- Of the 33 rotation ETFs, 9 are non-equity: GLD SLV DBC USO TLT IEF LQD TIP HYG (+ BIL as filler).

## Proposed v2.1
- Not bear: rotation universe = the 24 equity ETFs only; any empty slot / freed axis share → SPY (not BIL).
- Bear: rotation universe = 24 equity ETFs + TLT IEF LQD TIP GLD; empty slot → BIL. USO DBC SLV HYG are removed from the universe entirely.
- Everything else unchanged (scores, 200d filter, keep-within-6, weekly timing, all safety holds).

## Results (annual return % / max drawdown %, robust.py → robust.out)
- v2 now: 2007–26 13.8/−30.2, 2010–26 14.3/−30.2, 5y 18.2/−29.4.
- v2.1 lag 0: 13.4/−36.5, 2010–26 15.7/−33.5, 5y 15.6/−31.4. Episodes: 2008 −36.5, 2020 −33.5, 2022 −31.3.
- Bear-flag lag 3/5/10/20/40 days: MDD −36.5/−37.1/−35.9/−33.9/−35.6; lag 60 → −47.5.
- Entry −15% → −36.1~−37.0; entry −25% → −40.0. Exit level barely matters.
- Safe set: bonds only (no gold) −33.5 (2008 −31.7); Treasuries only −34.7; gold only −49.1; BIL only −44.5.
- Excluding 2008 (2010–26) the MDD is −33.5 (2020), set-independent. In 2022 the safe set does not matter (bonds were below 200d / low momentum and were not picked).

## Questions for reviewers
1. Is v2.1 inside the −40% bear limit robustly, or is the 2008 result fitted (bonds saved 2008 only)? Is the mechanism (bonds only bought when in uptrend) sound?
2. Normal-time drawdown (2022 −31.3, 2020 −33.5 mostly before/at the bear flag) exceeds the −30% normal limit — v2 had −29.4/−30.2. Acceptable given the owner's choice? What should be reported?
3. Keep gold in the safe set (owner said "bonds and gold") or bonds only? Note gold-only is −49 in 2008, so its inclusion is not what saves 2008.
4. Any implementation trap: SPY as filler has no 200d filter (normal times can be 100% SPY); transition week from v2 to v2.1 (held non-equity assets in normal times must be sold); ledger/notify text.
5. Bugs in robust.py (overrides check() to swap self.rot per day using lagged bear flag; BEAR_IN/OUT module globals).
Answer: verdict (adopt / adopt with changes / do not adopt), numbered findings with evidence.
