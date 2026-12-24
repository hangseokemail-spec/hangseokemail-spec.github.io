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

## robust.out
```
v2(지금)                      | 전체07~26 13.8/-30.2 | 10~26 14.3/-30.2 | 5년 18.2/-29.4 | 08위기 7.9/-25.8 | 20코로나 32.9/-30.2 | 22하락 3.1/-29.4
새안 지연0                      | 전체07~26 13.4/-36.5 | 10~26 15.7/-33.5 | 5년 15.6/-31.4 | 08위기 -4.3/-36.5 | 20코로나 27.9/-33.5 | 22하락 -5.0/-31.3
새안 지연3                      | 전체07~26 13.2/-36.5 | 10~26 15.4/-35.6 | 5년 15.6/-32.3 | 08위기 -4.3/-36.5 | 20코로나 21.3/-35.6 | 22하락 -4.8/-32.2
새안 지연5                      | 전체07~26 13.2/-37.1 | 10~26 15.5/-35.6 | 5년 16.2/-30.6 | 08위기 -4.7/-37.1 | 20코로나 21.3/-35.6 | 22하락 -3.3/-30.6
새안 지연10                     | 전체07~26 14.2/-35.9 | 10~26 16.5/-33.9 | 5년 15.6/-31.0 | 08위기 -3.8/-35.9 | 20코로나 43.7/-33.9 | 22하락 -4.9/-31.0
새안 지연20                     | 전체07~26 14.8/-33.9 | 10~26 17.0/-33.9 | 5년 16.3/-31.2 | 08위기 -2.3/-33.5 | 20코로나 50.2/-33.9 | 22하락 -2.9/-31.1
새안 지연40                     | 전체07~26 14.8/-35.6 | 10~26 17.2/-33.9 | 5년 17.1/-28.5 | 08위기 -3.7/-35.6 | 20코로나 49.7/-33.9 | 22하락 -0.6/-28.5
새안 지연60                     | 전체07~26 14.2/-47.5 | 10~26 17.0/-33.9 | 5년 16.3/-28.5 | 08위기 -6.6/-47.5 | 20코로나 49.4/-33.9 | 22하락 -2.9/-28.5
새안 진입-15 해제-5               | 전체07~26 12.6/-36.1 | 10~26 14.7/-33.5 | 5년 14.3/-32.5 | 08위기 -4.0/-36.1 | 20코로나 28.8/-33.5 | 22하락 -6.4/-32.4
새안 진입-15 해제-10              | 전체07~26 12.9/-37.0 | 10~26 15.2/-33.5 | 5년 14.8/-32.5 | 08위기 -4.6/-37.0 | 20코로나 27.9/-33.5 | 22하락 -6.5/-32.4
새안 진입-20 해제-5               | 전체07~26 13.4/-36.5 | 10~26 15.7/-33.5 | 5년 15.4/-31.4 | 08위기 -4.3/-36.5 | 20코로나 28.8/-33.5 | 22하락 -5.3/-31.3
새안 진입-20 해제-10              | 전체07~26 13.4/-36.5 | 10~26 15.7/-33.5 | 5년 15.6/-31.4 | 08위기 -4.3/-36.5 | 20코로나 27.9/-33.5 | 22하락 -5.0/-31.3
새안 진입-20 해제-15              | 전체07~26 13.4/-36.5 | 10~26 15.7/-33.5 | 5년 15.6/-31.4 | 08위기 -4.3/-36.5 | 20코로나 28.1/-33.5 | 22하락 -5.0/-31.3
새안 진입-25 해제-5               | 전체07~26 13.6/-40.0 | 10~26 16.2/-33.5 | 5년 17.2/-29.5 | 08위기 -6.6/-40.0 | 20코로나 28.8/-33.5 | 22하락 -0.5/-29.5
새안 진입-25 해제-10              | 전체07~26 13.5/-40.0 | 10~26 16.2/-33.5 | 5년 17.2/-29.5 | 08위기 -6.6/-40.0 | 20코로나 27.9/-33.5 | 22하락 -0.5/-29.5
새안 진입-25 해제-15              | 전체07~26 13.5/-40.0 | 10~26 16.2/-33.5 | 5년 17.2/-29.5 | 08위기 -6.6/-40.0 | 20코로나 28.1/-33.5 | 22하락 -0.5/-29.5
새안 채권만(TLT·IEF·LQD·TIP)     | 전체07~26 13.6/-33.5 | 10~26 15.6/-33.5 | 5년 15.6/-31.4 | 08위기 -2.2/-31.7 | 20코로나 26.0/-33.5 | 22하락 -5.0/-31.3
새안 국채만(TLT·IEF)             | 전체07~26 13.5/-34.7 | 10~26 15.6/-33.5 | 5년 15.6/-31.4 | 08위기 -3.3/-34.7 | 20코로나 26.4/-33.5 | 22하락 -5.0/-31.3
새안 금만                       | 전체07~26 12.4/-49.1 | 10~26 15.8/-32.9 | 5년 15.6/-31.4 | 08위기 -12.1/-49.1 | 20코로나 30.1/-32.9 | 22하락 -5.0/-31.3
새안 채권·금 없이 BIL만             | 전체07~26 12.7/-44.5 | 10~26 15.7/-33.0 | 5년 15.6/-31.4 | 08위기 -9.1/-44.5 | 20코로나 27.0/-33.0 | 22하락 -5.0/-31.3
```
## robust.py
```python
import os, sys, json, datetime as dt, numpy as np, itertools
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../criteria/engine'))
import port_v2 as P
import os; H=os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
cfg = json.load(open(H+'/core/criteria/current.json'))['portfolio_v2']
closed = set(json.load(open(H+'/projects.json'))['usMarketClosed'])
NONEQ = {'GLD','SLV','DBC','USO','TLT','IEF','LQD','TIP','HYG','BIL'}
FULL = list(cfg['rotation']['universe']); EQ = [t for t in FULL if t not in NONEQ]
SAFE = {'TLT','IEF','LQD','TIP','GLD'}   # 채권·금
class M(P.Model):
    def check(self, i, held):
        bear = self.BL[i]
        self.rot = (EQ + [t for t in FULL if t in self.safe]) if bear else EQ
        r = super().check(i, held); new = r[4]
        if not bear:
            b = new.pop('BIL', 0)
            if b > 1e-12: new['SPY'] = new.get('SPY', 0) + b
        self.W[i] = dict(new); return r
def mk(lag=0, bin=-0.20, bout=-0.10, safe=SAFE, base=False):
    P.BEAR_IN, P.BEAR_OUT = bin, bout
    m = (P.Model if base else M)(cfg, closed=closed); m.W = {}; m.safe = safe; m.bear()
    B = m.BEAR.copy(); m.BL = np.r_[np.zeros(lag, bool), B[:len(B)-lag]] if lag else B
    m.run(); P.BEAR_IN, P.BEAR_OUT = -0.20, -0.10; return m
def st(m, a, b=None):
    D = m.D; i0 = next(i for i, d in enumerate(D) if d >= a); i1 = len(D) if b is None else next(i for i, d in enumerate(D) if d > b)
    c = np.cumprod(1 + m.rets[i0:i1]); yrs = (D[i1-1] - D[i0]).days / 365.25
    dd = c / np.maximum.accumulate(c) - 1
    return (c[-1] ** (1 / yrs) - 1) * 100, dd.min() * 100
d=dt.date
W=[('전체07~26',d(2007,1,3),None),('10~26',d(2010,1,4),None),('5년',d(2021,12,22),None),
   ('08위기',d(2007,10,1),d(2009,12,31)),('20코로나',d(2020,1,2),d(2020,12,31)),('22하락',d(2022,1,3),d(2023,6,30))]
def row(n, m):
    print(f"{n:28s}|", ' | '.join(f"{w} {a:.1f}/{b:.1f}" for w,s,e in W for a,b in [st(m,s,e)]), flush=True)
row('v2(지금)', mk(base=True))
for lag in (0,3,5,10,20,40,60): row(f'새안 지연{lag}', mk(lag))
for bi,bo in itertools.product((-0.15,-0.20,-0.25),(-0.05,-0.10,-0.15)):
    if bo<=bi: continue
    row(f'새안 진입{int(bi*100)} 해제{int(bo*100)}', mk(0,bi,bo))
for nm,s in [('채권만(TLT·IEF·LQD·TIP)',{'TLT','IEF','LQD','TIP'}),('국채만(TLT·IEF)',{'TLT','IEF'}),('금만',{'GLD'}),('채권·금 없이 BIL만',set())]:
    row('새안 '+nm, mk(0,safe=s))
```
## port_v2.py Model (lines 97-257)
```python
    def __init__(self, cfg, asof=None, px=PX, closed=()):
        pv = cfg
        self.K = pv['rotation']['slots']['추천']
        self.keep_rank = pv['rotation']['keep_rank']['추천']
        self.axis = pv['core']['assets']
        self.axw = pv['core']['share_total']
        self.split = {t: 1 / len(self.axis) for t in self.axis}
        self.rot = pv['rotation']['universe']
        self.closed = set(closed)
        spy, _ = load('SPY', px)
        dates = [d for d in sorted(spy) if d >= dt.date(2005, 1, 3)]
        if asof:
            dates = [d for d in dates if d <= dt.date.fromisoformat(asof)]
        self.D = dates
        N = self.N = len(dates)
        ix = {d: i for i, d in enumerate(dates)}
        self.P, self.R, self.TR, self.missing = {}, {}, {}, []
        self.DIV = {}      # 배당 확인 때 넣어 볼 배당 크기 = 최근 5번 중 가장 큰 배당 ÷ 그날 종가 × 1.5, 적어도 2%
        for t in sorted(set(self.rot + self.axis + ['BIL', 'SPY'])):
            m, dv = load(t, px)
            p = np.full(N, np.nan)
            if m:
                for d, v in m.items():
                    if d in ix and v:
                        p[ix[d]] = v
            if m is None or np.isnan(p[-1]):
                self.missing.append(t)
            if np.isnan(p).all():
                self.P[t] = p
                self.R[t] = np.zeros(N)
                self.TR[t] = np.full(N, np.nan)
                self.DIV[t] = NEAR
                continue
            first = int(np.argmax(~np.isnan(p)))
            for i in range(first + 1, N):
                if np.isnan(p[i]):
                    p[i] = p[i - 1]
            div = np.zeros(N)
            for d, v in dv.items():
                j = bisect.bisect_left(dates, d)
                if j < N and d >= dates[0]:
                    div[j] += v
            js = [j for j in np.flatnonzero(div)[-5:] if p[j] > 0]
            self.DIV[t] = max([NEAR] + [1.5 * float(div[j] / p[j]) for j in js])
            r = np.zeros(N)
            r[1:] = (p[1:] + div[1:]) / p[:-1] - 1
            r[np.isnan(r)] = 0
            tr = np.cumprod(1 + r)
            tr[np.isnan(p)] = np.nan
            self.P[t], self.R[t], self.TR[t] = p, r, tr
        self.A200 = {t: self._sma(self.TR[t], 200) for t in self.TR}
        self.M = {n: {t: self._mom(self.TR[t], n) for t in self.TR} for n in (63, 126, 252)}
        self.FRI = [(dates[i + 1].isocalendar()[:2] != dates[i].isocalendar()[:2]) if i < N - 1 else is_week_last(dates[i], self.closed) for i in range(N)]

    def _sma(self, a, n):
        o = np.full(self.N, np.nan)
        if len(a) < n:
            return o
        c = np.cumsum(np.r_[0, np.nan_to_num(a)])
        bad = np.cumsum(np.r_[0, np.isnan(a).astype(int)])
        s = (c[n:] - c[:-n]) / n
        ok = (bad[n:] - bad[:-n]) == 0
        o[n - 1:][ok] = s[ok]
        return o

    def _mom(self, a, n):
        o = np.full(self.N, np.nan)
        o[n:] = a[n:] / a[:-n] - 1
        return o

    def check(self, i, held):
        """점검일 i 종가까지로 → (축 단계, 순위표, 200일선 위 집합, 새 회전 자리, 새 목표 몫)."""
        bil12 = self.M[252]['BIL'][i]
        bil12 = 0.0 if np.isnan(bil12) else bil12
        ax = {t: axis_level(self.TR[t][i], self.A200[t][i], self.M[252][t][i], bil12) for t in self.axis}
        elig = []
        for t in self.rot:
            m3, m6, m12, a = self.M[63][t][i], self.M[126][t][i], self.M[252][t][i], self.A200[t][i]
            if np.isnan(m12) or np.isnan(a) or np.isnan(m3) or np.isnan(m6):
                continue
            elig.append(((m3 + m6 + m12) / 3, t))
        elig.sort(reverse=True)
        ranked = [t for _, t in elig]
        up = {t for t in ranked if self.TR[t][i] > self.A200[t][i]}
        keep = pick_rotation(held, ranked, up, self.K, self.keep_rank)
        axs = sum(self.axw * self.split[t] * ax[t] for t in self.axis)
        slot = (1 - axs) / self.K
        new = {}
        for t in self.axis:
            if ax[t]:
                new[t] = self.axw * self.split[t] * ax[t]
        for t in keep:
            new[t] = new.get(t, 0) + slot
        if len(keep) < self.K:
            new['BIL'] = new.get('BIL', 0) + slot * (self.K - len(keep))
        return ax, elig, up, keep, new, bil12

    def run(self, cost=0.0005):
        """chair_verify.run(K, hold_rank, axw=.8, drift=True, fri=True, only_change=True) 그대로 + 권고 기록."""
        N, D = self.N, self.D
        i0 = next(i for i, d in enumerate(D) if d >= dt.date.fromisoformat(START))
        tgt = {'BIL': 1.0}
        cur = dict(tgt)
        held, W, pend = [], {}, None
        rets = np.zeros(N)
        n_chg = np.zeros(N)
        self.events = []      # (점검일 i, 바뀜 목록)
        self.boards = {}      # 점검일 → 그 점검 뒤 판(회전 자리·축 단계) — 기준 판 대조용
        self.last = None
        for i in range(i0, N):
            rr = sum(w * self.R[t][i] for t, w in cur.items())
            rets[i] = rr
            if rr > -1:
                cur = {t: w * (1 + self.R[t][i]) / (1 + rr) for t, w in cur.items()}
            if pend is not None:
                new, k = pend
                turn = sum(abs(new.get(t, 0) - cur.get(t, 0)) for t in set(new) | set(cur))
                rets[i] -= turn * cost
                cur = dict(new)
                n_chg[i] = k
                pend = None
            if not self.FRI[i]:
                continue
            ax, elig, up, keep, new, bil12 = self.check(i, held)
            k = max(len([t for t in keep if t not in held]), len([t for t in held if t not in keep]))
            k += sum(1 for t in self.axis if round(ax[t] * 2) != round(W.get(t, -1) * 2))
            ch = any(abs(new.get(t, 0) - tgt.get(t, 0)) > 1e-9 for t in set(new) | set(tgt))
            self.last = dict(i=i, ax=ax, ax_prev=dict(W), elig=elig, up=up, held_prev=list(held), keep=list(keep), new=new,
                             tgt_prev=dict(tgt), cur_before=dict(cur), changed=ch, bil12=bil12)
            W = dict(ax)
            self.boards[self.D[i].isoformat()] = {'held': list(keep), 'ax': {t: ax[t] for t in self.axis}}
            held = keep
            if ch:
                pend = (new, k)
                tgt = new
                self.events.append((i, k))
        self.rets, self.n_chg, self.cur, self.tgt, self.held, self.W = rets, n_chg, cur, tgt, held, W
        return self

    # ------------------------------------------------------------ 상태
    def bear(self):
        """대세 하락(사전 정의): SPY 총수익 252일 고점 대비 −20% 다음 날 진입, −10% 안으로 돌아오면 해제."""
        tr = self.TR['SPY']
        on = False
        self.BEAR = np.zeros(self.N, bool)   # 날마다의 국면 — 낙폭 한도 이력용
        for i in range(1, self.N):
            w = tr[max(0, i - 252):i]
            w = w[~np.isnan(w)]
            if not len(w) or np.isnan(tr[i - 1]):
                continue
            hi = max(w.max(), tr[i - 1])
            dd = tr[i - 1] / hi - 1      # 어제 종가로 오늘 판정(다음 날부터)
            if not on and dd <= BEAR_IN:
                on = True
            elif on and dd > BEAR_OUT:
                on = False
            self.BEAR[i] = on
        w = tr[max(0, self.N - 252):]
        dd_now = float(tr[-1] / np.nanmax(w) - 1)
        return on, dd_now

```
