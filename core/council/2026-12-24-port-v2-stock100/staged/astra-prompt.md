You are 아스트라, a critical quant reviewer. Review this portfolio rule change. Answer in English: verdict first (adopt / adopt with changes / do not adopt), then numbered findings with evidence, then any objection you'd keep even if overruled, with its reason. Everything you need is pasted below; you do not need repo or web access.

## Background: first proposal (single switch) was rejected
## 새 안(평소 주식 100%, 대세 하락 때 채권·금)
- 기본(−20% 진입, 금요일 점검): 2007~26 13.4% / −36.5%, 5년 15.6% / −31.4% (v2 13.8 / −30.2, 18.2 / −29.4)
- 진입 −22%: 지연 0일 −34.4, 10일 −40.0, 20일 −47.5. 진입 −25%: −40.0 / −47.5 / −50.2
- 점검 요일만 바꿔도(지연 0): 월 −38.4, 화 −33.4, 수 −39.6, 목 −39.3. v2는 −29.1 ~ −33.7
- 페이블 135가지 조합: 중앙값 −39.1, 41%가 −40% 이상, 최악 −51.9
- 2008년은 국채(TLT·IEF) 덕에 버팀: TLT를 빼면 −42.7, IEF를 빼면 −42.2. 금은 오히려 2008년을 3%p 나쁘게 함
- 채권만(금 뺌): 기본 −33.5지만 진입 −22% 지연 10일 −40.8, 20일 −47.5 — 마찬가지로 취약
- 평시 한도 −30%: 금요일 기준 평시 최악 −28.0(2%p 여유), 다른 요일이면 −33.7까지

## 왜 v2는 튼튼한가
v2는 비주식 편입이 대세 하락 판정과 상관없이 모멘텀·200일선으로만 정해진다. 그래서 판정이 늦거나 기준이 달라도 결과가 같다. 새 안은 판정이 켜지는 날에 모든 것이 걸려 있다(2008년은 7/15에 −20%가 켜져 폭락 직전에 국채로 옮겨 간 운이 컸다).

## 참고: v2에서 원자재·하이일드(USO·DBC·SLV·HYG)만 빼면
11.9% / −33.3%, 5년 14.2 / −32.5 — v2보다 수익도 낙폭도 나쁨.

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

## blend.py (sleeve blending + robustness grid)
```python
import pickle, numpy as np, itertools, datetime as dt
S=pickle.load(open('/tmp/st/sl.pkl','rb')); D=S['D']; tr=S['TR']; N=len(D)
def flag(win, bin, bout):
    on=False; F=np.zeros(N,bool)
    for i in range(N):
        w=tr[max(0,i-win):i+1]; w=w[~np.isnan(w)]
        if not len(w) or np.isnan(tr[i]): F[i]=on; continue
        dd=tr[i]/w.max()-1
        if not on and dd<=bin: on=True
        elif on and dd>bout: on=False
        F[i]=on
    return F   # 종가 i 기준
cache={}
def fl(win,bin,bout):
    k=(win,round(bin,3),round(bout,3))
    if k not in cache: cache[k]=flag(win,bin,bout)
    return cache[k]
def run(sigs, wd, safe, lag, shift):
    Fs=[fl(w,b+shift,o+shift) for w,b,o in sigs]
    f_now=np.mean(Fs,axis=0)
    if lag: f_now=np.r_[np.zeros(lag),f_now[:-lag]]
    fri=S['FRI'][wd]; E=S[('E',wd)]; B=S[(safe,wd)]
    f=np.zeros(N); cur=0.0; pend=None
    r=np.zeros(N)
    for i in range(N):
        if pend is not None and i==pend[0]: 
            r_cost=abs(pend[1]-cur)*2*0.0005; cur=pend[1]; pend=None
        else: r_cost=0
        r[i]=(1-cur)*E[i]+cur*B[i]-r_cost
        if fri[i]: pend=(i+2,f_now[i]) if i+2<N else None
    return r
def mdd(r,a=dt.date(2007,1,3)):
    i0=next(i for i,x in enumerate(D) if x>=a); c=np.cumprod(1+r[i0:]); yrs=(D[-1]-D[i0]).days/365.25
    return (c[-1]**(1/yrs)-1)*100,(c/np.maximum.accumulate(c)-1).min()*100
def fiveyr(r): return mdd(r,dt.date(2021,12,22))
designs={
 '한 번에(−20)':[(252,-0.20,-0.10)],
 '세 단계(−15·−20·−25)':[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15)],
 '네 단계(−15·−20·−25·−30)':[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15),(252,-0.30,-0.20)],
 '두 창 세 단계(252·126일)':[(252,-0.15,-0.05),(252,-0.20,-0.10),(252,-0.25,-0.15),(126,-0.15,-0.05),(126,-0.20,-0.10),(126,-0.25,-0.15)],
 '두 단계(−15·−25)':[(252,-0.15,-0.05),(252,-0.25,-0.15)],
}
print('v2', *[f"{x:.1f}" for x in mdd(S['v2'])], '5y', *[f"{x:.1f}" for x in fiveyr(S['v2'])])
for nm,sg in designs.items():
    for safe in ('BO','BG'):
        res=[]
        for wd,lag,sh in itertools.product(range(5),(0,10,20),(-0.02,0,0.02)):
            r=run(sg,wd,safe,lag,sh); res.append(mdd(r)[1])
        r0=run(sg,4,safe,0,0); c,m=mdd(r0); c5,m5=fiveyr(r0)
        res=np.array(res)
        print(f"{nm:24s} {safe} | 기본 {c:.1f}/{m:.1f} 5y {c5:.1f}/{m5:.1f} | 45조합 중앙 {np.median(res):.1f} 최악 {res.min():.1f} −40넘음 {np.mean(res<-40)*100:.0f}% −50넘음 {np.mean(res<-50)*100:.0f}%",flush=True)
```
## lib.py (board runs)
```python
import os, sys, json, datetime as dt, numpy as np, copy, time
H='/home/claude/hangseokemail-spec.github.io'
sys.path.insert(0, H+'/core/criteria/engine')
import port_v2 as P
cfg = json.load(open(H+'/core/criteria/current.json'))['portfolio_v2']
closed = set(json.load(open(H+'/projects.json'))['usMarketClosed'])
NONEQ = {'GLD','SLV','DBC','USO','TLT','IEF','LQD','TIP','HYG','BIL'}
FULL = list(cfg['rotation']['universe']); EQ = [t for t in FULL if t not in NONEQ]
SAFE = {'TLT','IEF','LQD','TIP','GLD'}
d=dt.date
class M(P.Model):
    filler='SPY'; spyfilter=False; samebar=False
    def check(self, i, held):
        bear = self.BL[i]
        self.rot = (EQ + [t for t in FULL if t in self.safe]) if bear else EQ
        r = super().check(i, held); new = r[4]
        if not bear and self.filler!='BIL':
            ok = (not self.spyfilter) or self.TR['SPY'][i] > self.A200['SPY'][i]
            if ok:
                b = new.pop('BIL', 0)
                if b > 1e-12: new[self.filler] = new.get(self.filler, 0) + b
        self.LOG[i] = dict(new); return r
_base=None
def fresh(cls):
    global _base
    if _base is None: _base = P.Model(cfg, closed=closed)
    m = copy.copy(_base); m.__class__ = cls; m.rot=list(_base.rot); return m
def bearflag(m, bin=-0.20, bout=-0.10):
    P.BEAR_IN, P.BEAR_OUT = bin, bout
    m.bear(); P.BEAR_IN, P.BEAR_OUT = -0.20, -0.10
    return m.BEAR.copy()
def mk(lag=0, bin=-0.20, bout=-0.10, safe=SAFE, base=False, cost=0.0005, start=None, wd=None, B=None, **kw):
    m = fresh(P.Model if base else M); m.LOG = {}; m.safe = safe
    for k,v in kw.items(): setattr(m,k,v)
    Bf = bearflag(m, bin, bout) if B is None else B
    m.BEAR = Bf
    m.BL = np.r_[np.zeros(lag, bool), Bf[:len(Bf)-lag]] if lag else Bf
    if wd is not None:
        m.FRI = [dd.weekday()==wd for dd in m.D]
    old=P.START
    if start: P.START=start
    m.run(cost=cost); P.START=old
    return m
def st(m, a, b=None):
    D = m.D; i0 = next(i for i, x in enumerate(D) if x >= a); i1 = len(D) if b is None else next(i for i, x in enumerate(D) if x > b)
    c = np.cumprod(1 + m.rets[i0:i1]); yrs = (D[i1-1] - D[i0]).days / 365.25
    dd = c / np.maximum.accumulate(c) - 1
    return (c[-1] ** (1 / yrs) - 1) * 100, dd.min() * 100
W=[('07-26',d(2007,1,3),None),('10-26',d(2010,1,4),None),('5y',d(2021,12,22),None),
   ('08',d(2007,10,1),d(2009,12,31)),('20',d(2020,1,2),d(2020,12,31)),('22',d(2022,1,3),d(2023,6,30))]
def row(n, m):
    print(f"{n:30s}|", ' | '.join(f"{w} {a:.1f}/{b:.1f}" for w,s,e in W for a,b in [st(m,s,e)]), flush=True)
```
## Engine port_v2.py Model (unchanged v2 machinery)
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

## Extra result: stage checked daily (trade next close) vs weekly
bonds+gold weekly: base 13.6/-33.6, 45-combo median -38.4 worst -45.5, beyond -40 31%. daily: base 13.9/-32.6, median -38.3, worst -46.2, beyond -40 24%. bonds-only daily: 13.8/-32.5, worst -46.4, 18%.
