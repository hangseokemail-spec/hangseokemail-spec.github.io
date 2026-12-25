#!/usr/bin/env python3
"""포트 v2 판정 — A안 '축80·회전3'(석스님 12/20 11:16 확정, core/council/2026-12-20-port-v2/final.md 1절).

judge.py가 current.json에 portfolio_v2가 있으면 이 모듈을 부른다(RULES_V 2). 의장 엔진 bt/chair_verify.py run()과
같은 규칙을 2006-06-01부터 asof까지 그대로 돌려 '모델 판'(보유 아님)을 만든다 — 과거 시험과 실전 판정이 한 코드다.

- 점검: 그 주 마지막 거래일 종가(휴장 달력 projects.json usMarketClosed). 체결은 다음 거래일 종가.
- 축: SMH 40 · QQQ 40. 총수익 종가 > 총수익 200일선 → 전부, 아니고 12개월 총수익 > BIL 12개월 → 절반, 둘 다 아니면 0.
- 회전: AI 묶음 밖 ETF 33개, 점수 (3+6+12개월 총수익)/3. 200일선 위 + 점수 순으로 빈자리(3). 순위 6위 안·200일선 위면 유지,
  벗어나면 그 자리를 다음 순위로 전부 바꿈. 모자라면 BIL.
- 몫: 회전 한 자리 = (1 − 축 몫) ÷ 3. 권고가 나는 점검일에만 모든 자리를 규칙 몫으로 맞춤(A안). 그 밖의 주는 손대지 않음(몫 흘러감).
공개 허브 — 자산 수준 모델 판정만. 보유·수량·계좌 없음.
"""
import bisect
import datetime as dt
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
HUB = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PX = os.path.join(HUB, 'stock', 'data', 'px')
START = '2006-06-01'
BEAR_IN, BEAR_OUT = -0.20, -0.10   # final.md 0절 3번 — SPY 총수익 252일 고점 대비
LIVE_START = '2026-12-21'          # v2 첫 체결일(12/18 판정) — 이날 종가를 1로 두고 그 뒤 수익만 셈
NEAR = 0.02                        # 배당 확인이 보는 경계 폭(2%p)
DD_NORMAL, DD_BEAR = -0.30, -0.40  # 헌장 0절 낙폭 한도(평시·대세 하락)
EPS = 1e-9                         # 경계값 허용 오차 — 78/100−1이 −0.22보다 조금 커 −22% 진입을 놓치던 것(아스트라 12/24 2차)


def load(t, px=PX):
    f = os.path.join(px, f'{t}.json')
    if not os.path.exists(f):
        return None, {}
    d = json.load(open(f))
    s = str(d['d0'])
    day = dt.date(int(s[:4]), int(s[4:6]), int(s[6:]))
    ds = [day]
    for k in d['dd']:
        ds.append(ds[-1] + dt.timedelta(days=k))
    dv = {}
    for a, v in d.get('dv') or []:
        a = str(a)
        k = dt.date(int(a[:4]), int(a[4:6]), int(a[6:]))
        dv[k] = dv.get(k, 0) + v
    return dict(zip(ds, d['c'])), dv


def is_week_last(day, closed):
    """그 주 마지막 거래일인가 — 다음 거래일(주말·휴장 뺌)이 다른 주(ISO)면 참."""
    d = day + dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d += dt.timedelta(days=1)
    return d.isocalendar()[:2] != day.isocalendar()[:2]


def next_check(day, closed):
    """day 뒤의 첫 점검일과 거기까지 남은 거래일 수. 휴장 달력(closed)의 마지막 해를 넘으면 (None, None) — 날짜를 지어내지 않음."""
    if not closed:
        return None, None
    end = max(int(x[:4]) for x in closed)
    d, n = day, 0
    while True:
        d += dt.timedelta(days=1)
        if d.year > end:
            return None, None
        if d.weekday() >= 5 or d.isoformat() in closed:
            continue
        n += 1
        if is_week_last(d, closed):
            return d, n


def axis_level(tr, a200, m12, bil12):
    """축 한 자산의 몫 단계: 1.0 전부 · 0.5 절반 · 0.0. 자료 없으면 0(chair_verify와 같음). 등호는 아래 단계."""
    if np.isnan(a200) or np.isnan(m12) or np.isnan(tr):
        return 0.0
    if tr > a200:
        return 1.0
    return 0.5 if m12 > bil12 else 0.0


def pick_rotation(held, ranked, up, K, keep_rank):
    """held: 지금 회전 자리(순서 유지) · ranked: 점수 순 티커 · up: 200일선 위 집합 → 새 자리 목록.
    유지 = 순위 < keep_rank(0부터) 이고 200일선 위. 빈자리는 점수 순으로 200일선 위인 것."""
    rank = {t: k for k, t in enumerate(ranked)}
    keep = [t for t in held if t in rank and rank[t] < keep_rank and t in up]
    for t in ranked:
        if len(keep) >= K:
            break
        if t in up and t not in keep:
            keep.append(t)
    return keep


def stage_flags(tr, stages, win=252):
    """v2.1 단계(0~len(stages)): 날마다 그날 종가로 SPY 총수익 ÷ 오늘 포함 252개 고점 − 1. 단계마다 [켜는 값, 끄는 값] 따로 켜고 끔(EPS 허용 오차).
    research 엔진 core/council/2026-12-24-port-v2-stock100/astra-fix/eng2.py flag()와 같음."""
    N = len(tr)
    K = np.zeros(N, int)
    DDv = np.full(N, np.nan)
    on = [False] * len(stages)
    for i in range(N):
        w = tr[max(0, i - win + 1):i + 1]
        w = w[~np.isnan(w)]
        if not len(w) or np.isnan(tr[i]):
            K[i] = sum(on)
            continue
        dd = tr[i] / w.max() - 1
        DDv[i] = dd
        for j, (a, b) in enumerate(stages):
            if not on[j] and dd <= a + EPS:
                on[j] = True
            elif on[j] and dd > b + EPS:
                on[j] = False
        K[i] = sum(on)
    return K, DDv


def stage_on(tr, stages, i, win=252):
    """i일 끝에 단계마다 켜져 있나(stage_flags와 같은 길) → [bool]."""
    on = [False] * len(stages)
    for j in range(i + 1):
        w = tr[max(0, j - win + 1):j + 1]
        w = w[~np.isnan(w)]
        if not len(w) or np.isnan(tr[j]):
            continue
        dd = tr[j] / w.max() - 1
        for q, (a, b) in enumerate(stages):
            if not on[q] and dd <= a + EPS:
                on[q] = True
            elif on[q] and dd > b + EPS:
                on[q] = False
    return on


def blend(e, d, f):
    """(1 − f) × 주식판 + f × 방어판 → 몫 dict(1e-12 아래는 버림)."""
    out = {}
    for t, w in e.items():
        out[t] = out.get(t, 0) + (1 - f) * w
    for t, w in d.items():
        out[t] = out.get(t, 0) + f * w
    return {t: w for t, w in out.items() if w > 1e-12}


class Model:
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
        v21 = pv.get('v21')
        self.v21 = v21 if (v21 and dates and dates[-1] >= dt.date.fromisoformat(v21['on_from'])) else None
        if self.v21:   # 평소 주식판 + 하락 단계마다 방어판 1/3(석스님 12/24 카드 두 번, 협의체 12/24~25)
            gone = set(v21['removed']) | set(v21['defense'])
            self.EQ = [t for t in self.rot if t not in gone]
            self.DEF = self.EQ + [t for t in v21['defense']]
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

    def check(self, i, held, rot=None, filler='BIL'):
        """점검일 i 종가까지로 → (축 단계, 순위표, 200일선 위 집합, 새 회전 자리, 새 목표 몫). rot·filler는 v2.1 두 판용(주식판은 빈자리를 SPY로)."""
        bil12 = self.M[252]['BIL'][i]
        bil12 = 0.0 if np.isnan(bil12) else bil12
        ax = {t: axis_level(self.TR[t][i], self.A200[t][i], self.M[252][t][i], bil12) for t in self.axis}
        elig = []
        for t in (rot if rot is not None else self.rot):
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
            new[filler] = new.get(filler, 0) + slot * (self.K - len(keep))
        return ax, elig, up, keep, new, bil12

    def run(self, cost=0.0005):
        if self.v21:
            return self.run21(cost)
        return self.run2(cost)

    def run21(self, cost=0.0005):
        """v2.1 — 두 판(주식판·방어판)을 각자 자리 기억으로 매주 짜고, 단계 k는 날마다 확정 종가로 봄.
        목표 = (1 − k/n) × 주식판 + (k/n) × 방어판. 점검일(주 마지막 거래일)이나 단계가 바뀐 날 목표가 바뀌면 다음 거래일 종가에 맞춤.
        단계만 바뀐 날은 두 판을 다시 짜지 않고 지난 점검일 판으로 섞음. 비용은 그날 수익 뒤 자산에 매김(아스트라 12/24 2차)."""
        N, D = self.N, self.D
        st = self.v21['stages']
        n = len(st)
        self.STAGE, self.SDD = stage_flags(self.TR['SPY'], st)
        self.CHK = np.zeros(N, bool)
        i0 = next(i for i, d in enumerate(D) if d >= dt.date.fromisoformat(START))
        tgt = {'BIL': 1.0}
        cur = dict(tgt)
        hE, hD, W, pend = [], [], {}, None
        rets = np.zeros(N)
        n_chg = np.zeros(N)
        self.events, self.boards, self.last = [], {}, None
        E = Dd = None
        k_last = None
        fill = self.v21.get('equity_filler', 'SPY')
        for i in range(i0, N):
            rr = sum(w * self.R[t][i] for t, w in cur.items())
            rets[i] = rr
            if rr > -1:
                cur = {t: w * (1 + self.R[t][i]) / (1 + rr) for t, w in cur.items()}
            if pend is not None:
                new, k = pend
                turn = sum(abs(new.get(t, 0) - cur.get(t, 0)) for t in set(new) | set(cur))
                rets[i] = (1 + rr) * (1 - turn * cost) - 1
                cur = dict(new)
                n_chg[i] = k
                pend = None
            wk = bool(self.FRI[i])
            ks = int(self.STAGE[i])
            sday = (not wk) and E is not None and ks != k_last
            if not (wk or sday):
                continue
            prevE, prevD = list(hE), list(hD)
            if wk:
                E = self.check(i, hE, self.EQ, fill)
                Dd = self.check(i, hD, self.DEF, 'BIL')
            ax, elig, up, keepE, newE, bil12 = E
            _, eligD, upD, keepD, newD, _ = Dd
            new = blend(newE, newD, ks / n)
            ch = any(abs(new.get(t, 0) - tgt.get(t, 0)) > 1e-9 for t in set(new) | set(tgt))
            k = max(sum(1 for t in set(new) | set(tgt) if new.get(t, 0) > tgt.get(t, 0) + 1e-9),
                    sum(1 for t in set(new) | set(tgt) if new.get(t, 0) < tgt.get(t, 0) - 1e-9))   # 권고 수 = 늘리는 자산·줄이는 자산 중 많은 쪽(v2 자리 바꿈 세기와 맞춤)
            self.CHK[i] = True
            self.last = dict(i=i, ax=ax, ax_prev=dict(W), elig=elig, eligD=eligD, up=up, upD=upD, held_prev=prevE, held_prev_d=prevD,
                             keep=list(keepE), keep_d=list(keepD), new=new, newE=dict(newE), newD=dict(newD), stage=ks, stage_prev=k_last,
                             week=wk, tgt_prev=dict(tgt), cur_before=dict(cur), changed=ch, bil12=bil12)
            W = dict(ax)
            self.boards[self.D[i].isoformat()] = {'held': list(keepE), 'held_d': list(keepD), 'ax': {t: ax[t] for t in self.axis}, 'stage': ks}
            if wk:
                hE, hD = list(keepE), list(keepD)
            k_last = ks
            if ch:
                pend = (new, k)
                tgt = new
                self.events.append((i, k))
        self.rets, self.n_chg, self.cur, self.tgt, self.held, self.held_d, self.W = rets, n_chg, cur, tgt, hE, hD, W
        self.FRI_RAW = self.FRI
        return self

    def run2(self, cost=0.0005):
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

    def stats(self):
        """모델 전체 낙폭 · 12개월(252거래일) 모델/SPY 수익 · 그 구간 권고 수. 이력이 모자라면 12개월 칸은 None."""
        i = self.N - 1
        c = np.cumprod(1 + self.rets)
        dd = float(c[-1] / c.max() - 1)
        y1 = i - 252          # 종가 y1 → 종가 i = 252거래일
        if y1 < 0:
            return dd, None, None, None
        return dd, float(c[i] / c[y1] - 1), float(self.TR['SPY'][i] / self.TR['SPY'][y1] - 1), int(self.n_chg[y1 + 1:].sum())

    @staticmethod
    def _reached(dd, lim):
        """낙폭이 한도에 닿았나 — 계산 오차 안에서 같은 값도 닿음(0.8 × 0.875 − 1 = −0.29999999999999993). 새로 닿음과 '아직 닿아 있음'이 이 하나를 같이 씀(12/22 가3)."""
        return dd <= lim + 1e-9

    def live(self, start=LIVE_START):
        """실전 시작 뒤 '모델' 낙폭(계좌 아님) — 시작일 종가 = 1이 첫 고점, 시작일까지의 수익은 넣지 않음. bear() 뒤에 부름.
        → {낙폭, 고점일, 이력: 한도마다 새로 닿은 날들(국면이 바뀌어도 남음)}. 시작 전이거나 시작일 시세가 없으면 낙폭 None.
        새로 닿음 = 그날 국면의 한도를 넘었고, 낙폭이 그 한도 위로 돌아온 적 없이 이미 적은 한도가 아닐 때 —
        평시 −30%를 적은 뒤 대세 하락 −40%에 닿으면 따로 적음(12/22 가2 2번)."""
        i0 = bisect.bisect_left(self.D, dt.date.fromisoformat(start))
        if i0 >= self.N:
            return {'낙폭': None, '고점일': None, '이력': []}
        if self.D[i0] != dt.date.fromisoformat(start):   # 다음 거래일을 시작일로 조용히 바꾸지 않음
            return {'낙폭': None, '고점일': None, '이력': [], '결측': f'시작일({start}) 시세 없음'}
        r = self.rets[i0:].copy()
        r[0] = 0.0
        c = np.cumprod(1 + r)
        hi = np.maximum.accumulate(c)
        hist, hit = [], set()
        for k in range(len(c)):
            dd, b = float(c[k] / hi[k] - 1), bool(self.BEAR[i0 + k])
            lim = DD_BEAR if b else DD_NORMAL
            hit = {x for x in hit if self._reached(dd, x)}
            if self._reached(dd, lim) and lim not in hit:
                hist.append({'날': str(self.D[i0 + k]), '국면': '대세 하락' if b else '평시', '낙폭 %': round(dd * 100, 1), '한도 %': round(lim * 100)})
                hit.add(lim)
        return {'낙폭': dd, '고점일': str(self.D[i0 + int(np.argmax(c))]), '이력': hist}

    def price_line(self, t, i, tr_level):
        """총수익 값 → 그날 가격 환산(덜기선·다시 들 값 표시용, 배당 차이 ±1%)."""
        return float(self.P[t][i] / self.TR[t][i] * tr_level)


def state(cfg, asof=None, px=PX, closed=()):
    m = Model(cfg, asof, px, closed).run()
    i = m.N - 1
    day = m.D[i]
    v21 = m.v21
    week_last = bool(m.CHK[i]) if v21 else m.FRI[i]   # v2.1: 주 마지막 거래일이거나 단계가 바뀐 날
    L = m.last   # 마지막 점검(오늘이 점검일이면 오늘)
    # 오늘 종가 기준 판(점검일이 아니어도 참고로 계산 — 주문은 점검일에만)
    if v21:
        nst = len(v21['stages'])
        ks = int(m.STAGE[i])
        hE0 = L['held_prev'] if (week_last and L) else m.held
        hD0 = L['held_prev_d'] if (week_last and L) else m.held_d
        ax, elig, up, keep, newE, bil12 = m.check(i, hE0, m.EQ, v21.get('equity_filler', 'SPY'))
        _, eligD, upD, keepD, newD, _ = m.check(i, hD0, m.DEF, 'BIL')
        new = blend(newE, newD, ks / nst)
    else:
        ax, elig, up, keep, new, bil12 = m.check(i, m.held if not week_last else L['held_prev'])
    rank = {t: k + 1 for k, (_, t) in enumerate(elig)}
    score = {t: s for s, t in elig}
    axis = {}
    nx, n_left = next_check(day, m.closed)       # 다음 점검일(오늘이 점검일이면 그다음 것)과 남은 거래일
    for t in m.axis:
        tr, a200, m12 = m.TR[t][i], m.A200[t][i], m.M[252][t][i]
        lvl = m.W.get(t, 0.0)      # 모델 단계 = 마지막 점검 판정(주중엔 바뀌지 않음)
        lvl_now = ax[t]            # 오늘 종가로 다시 재면(참고)
        line200 = m.price_line(t, i, a200) if not np.isnan(a200) else None
        # 12개월 선: 다음 점검일의 252거래일 전 값과 견줌(이미 지난 날이라 미래 값 아님). 단기채 수익·가격 환산은 오늘 값이라 어림
        k12 = i + n_left - 252 if n_left else -1
        line12 = m.price_line(t, i, m.TR[t][k12] * (1 + bil12)) if 0 <= k12 <= i and not np.isnan(m.TR[t][k12]) else None
        axis[t] = {
            '종가': round(float(m.P[t][i]), 2), '단계': {1.0: '전부', 0.5: '절반', 0.0: '0'}[lvl], '오늘 종가로 재면': {1.0: '전부', 0.5: '절반', 0.0: '0'}[lvl_now], '몫 규칙': round(m.axw * m.split[t] * lvl, 4),
            '200일선(가격 환산)': round(line200, 2) if line200 else None, '200일선까지 %': round((tr / a200 - 1) * 100, 1) if not np.isnan(a200) else None,
            '12개월 총수익 %': round(float(m12) * 100, 1) if not np.isnan(m12) else None, '단기채 12개월 %': round(bil12 * 100, 1),
            '12개월−단기채 %p': round((float(m12) - bil12) * 100, 1) if not np.isnan(m12) else None,
            '다시 들 값(200일선)': round(line200, 2) if line200 and lvl < 1 else None,
            '다시 들 값(절반, 12개월 = 단기채)': round(line12, 2) if lvl == 0 and line12 else None,
            '덜기선': (round(line200, 2) if lvl == 1.0 and line200 else round(line12, 2) if lvl == 0.5 and line12 else None),
            '덜기선 뜻': f'{nx or "다음 점검일"} 종가가 200일선(오늘 값) 이하면 절반, 12개월 총수익도 단기채 이하면 0' if lvl == 1.0
                      else f'{nx or "다음 점검일"} 종가가 이 값 이하(12개월 ≤ 단기채)이고 200일선 이하면 0 — 단기채 수익은 오늘 값이라 어림' if lvl == 0.5 else '',
            '덜기선 점검일': str(nx) if nx else None,
            # news_bonus·옛 화면 호환(안전층 칸): 0이면 'out'
            '상태': 'out' if lvl == 0 else 'hold', '다음 장 덜기선': round(line200, 2) if lvl == 1.0 and line200 else (round(line12, 2) if lvl == 0.5 and line12 else None),
            '다음 장 다시 들 값': round(line200, 2) if lvl < 1 and line200 else None, '200일선 아래': bool(not np.isnan(a200) and tr <= a200),
        }
    slots = []
    for n, t in enumerate(m.held, 1):
        a = m.A200[t][i]
        slots.append({'자리': n, '자산': t, '규칙 몫': round(m.tgt.get(t, 0), 4), '흘러간 몫': round(m.cur.get(t, 0), 4),
                      '점수 %': round(score[t] * 100, 1) if t in score else None, '순위': rank.get(t),
                      '200일선까지 %': round((m.TR[t][i] / a - 1) * 100, 1) if not np.isnan(a) else None,
                      '200일선(가격 환산)': round(m.price_line(t, i, a), 2) if not np.isnan(a) else None,
                      '상태': '유지' if (t in keep) else '교체 임박', **({'판': '주식판'} if v21 else {})})
    if v21:
        rankD = {t: k + 1 for k, (_, t) in enumerate(eligD)}
        scoreD = {t: s_ for s_, t in eligD}
        for n_, t in enumerate(m.held_d, 1):
            a = m.A200[t][i]
            slots.append({'자리': n_, '자산': t, '판': '방어판', '규칙 몫': round(m.tgt.get(t, 0), 4), '흘러간 몫': round(m.cur.get(t, 0), 4),
                          '점수 %': round(scoreD[t] * 100, 1) if t in scoreD else None, '순위': rankD.get(t),
                          '200일선까지 %': round((m.TR[t][i] / a - 1) * 100, 1) if not np.isnan(a) else None,
                          '200일선(가격 환산)': round(m.price_line(t, i, a), 2) if not np.isnan(a) else None,
                          '상태': '유지' if (t in keepD) else '교체 임박'})
    wait = [{'자산': t, '점수 %': round(s * 100, 1), '순위': rank[t], '200일선 위': t in up,
             '까닭': '자리가 차 있음(유지 순위 버팀)' if t in up else '200일선 아래'} for s, t in elig if t not in m.held][:4]
    # 배당 확인이 볼 순위 경계(점수 %): 유지 = 6·7위 사이, 신규 = 유지 확정을 뺀 자격 후보의 빈자리 수째와 그다음 사이(12/22 B8 — 전엔 늘 3·4위)
    prev_held = L['held_prev'] if (week_last and L) else m.held
    kept = [t for t in prev_held if t in up and rank[t] <= m.keep_rank]
    free = m.K - len(kept)
    cands = [t for _, t in elig if t in up and t not in kept]
    edge = {'유지': (elig[m.keep_rank - 1][0] + elig[m.keep_rank][0]) * 50 if len(elig) > m.keep_rank else None,
            '신규': (score[cands[free - 1]] + score[cands[free]]) * 50 if 0 < free < len(cands) else None,
            '빈자리': free, '유지 확정': kept, '신규 상태': '빈자리 없음' if free == 0 else '있음' if free < len(cands) else '다음 후보 없음(후보 모자람)'}
    look = near_assets({t: (m.TR[t][i] / m.A200[t][i] - 1, m.M[252][t][i] - bil12) for t in m.axis}, elig, kept, cands, free, m.keep_rank)
    for t, k in div_moves({t: (m.TR[t][i], m.A200[t][i], m.M[252][t][i], bil12) for t in m.axis}, elig,
                          {t: m.TR[t][i] / m.A200[t][i] - 1 for _, t in elig}, prev_held, m.K, m.keep_rank, m.DIV).items():
        look[t] = look.get(t, []) + k
    if v21:   # 방어판 경계(단계 0이어도 자리 기억이 이어지므로 봄)와 단계 경계(SPY 배당이 단계를 바꿀 수 있음)
        prev_d = L['held_prev_d'] if (week_last and L) else m.held_d
        keptD = [t for t in prev_d if t in upD and rankD[t] <= m.keep_rank]
        freeD = m.K - len(keptD)
        candsD = [t for _, t in eligD if t in upD and t not in keptD]
        for t, k in near_assets({}, eligD, keptD, candsD, freeD, m.keep_rank).items():
            look[t] = look.get(t, []) + [x.replace('경계', '경계(방어판)') for x in k]
        for t, k in div_moves({}, eligD, {t: m.TR[t][i] / m.A200[t][i] - 1 for _, t in eligD}, prev_d, m.K, m.keep_rank, m.DIV).items():
            look[t] = look.get(t, []) + [x + '(방어판)' for x in k]
        sdd = float(m.SDD[i])
        on_now = stage_on(m.TR['SPY'], v21['stages'], i)
        on_prev = stage_on(m.TR['SPY'], v21['stages'], i - 1) if i > 0 else [False] * len(v21['stages'])
        # 켜진 단계는 끄는 값, 꺼진 단계는 켜는 값 — 오늘 판정 앞(어제 끝) 상태와 오늘 상태 둘 다로 봄: 배당이 빠져 막 넘은 선도 잡게(아스트라 12/25 ④)
        if any(abs(sdd - (b if on else a)) < NEAR for on_x in (on_prev, on_now) for (a, b), on in zip(v21['stages'], on_x)):
            look['SPY'] = look.get('SPY', []) + ['단계 경계']
    edge['가까운 자산'] = look
    orders = []
    if v21 and week_last and L and L['changed']:
        rk = {t: k + 1 for k, (_, t) in enumerate(L['elig'])}
        rkD = {t: k + 1 for k, (_, t) in enumerate(L['eligD'])}
        sp = L['stage_prev']
        for t in sorted(set(L['tgt_prev']) | set(L['new'])):
            a0, a1 = L['tgt_prev'].get(t, 0.0), L['new'].get(t, 0.0)
            if abs(a1 - a0) <= 1e-9:
                continue
            why = []
            if sp is not None and sp != L['stage']:
                why.append(f"단계 {sp}→{L['stage']}(SPY 252일 고점 대비 {m.SDD[L['i']] * 100:.1f}%)")
            if t in m.axis:
                why.append({1.0: '총수익 종가 > 200일선', 0.5: '200일선 아래 · 12개월 총수익 > 단기채', 0.0: '200일선 아래 · 12개월 총수익 ≤ 단기채'}[L['ax'][t]])
            else:
                why.append(f"주식판 순위 {rk.get(t, '밖')} · 방어판 순위 {rkD.get(t, '밖')}")
            orders.append({'prio': 1 if a1 < a0 else 2, 'kind': '몫', 'asset': t, 'act': '덜기' if a1 < a0 else '들기',
                           'from_w': round(a0, 4), 'to_w': round(a1, 4), 'size': round(abs(a1 - a0) / a0, 2) if a1 < a0 and a0 else round(a1 - a0, 4),
                           'why': ' · '.join(why)})
        orders.append({'prio': 3, 'kind': '맞춤', 'asset': '나머지 자리', 'act': '규칙 몫으로 맞춤', 'size': 1.0,
                       'why': 'v2.1 — 두 판을 단계 몫으로 섞은 한 장 주문표'})
    if (not v21) and week_last and L and L['changed']:
        prev, new_t = L['held_prev'], L['keep']
        outs = [t for t in prev if t not in new_t]
        ins = [t for t in new_t if t not in prev]
        for n, (a_, b_) in enumerate(zip(outs, ins), 1):
            orders.append({'prio': 1, 'kind': '바꿈', 'asset': a_, 'act': '덜기', 'size': 1.0, 'to': b_,
                           'why': f"{a_} 순위 {rank.get(a_, '밖')} · 200일선 {'위' if a_ in up else '아래'} → 순위 {m.keep_rank}위 밖이거나 200일선 아래"})
            orders.append({'prio': 2, 'kind': '바꿈', 'asset': b_, 'act': '들기', 'size': 1.0, 'from': a_,
                           'why': f"{b_} 순위 {rank.get(b_)} · 200일선 위"})
        for a_ in outs[len(ins):]:
            orders.append({'prio': 1, 'kind': '바꿈', 'asset': a_, 'act': '덜기', 'size': 1.0, 'to': 'BIL', 'why': '자격 있는 후보 모자람 → 단기채'})
        for b_ in ins[len(outs):]:
            orders.append({'prio': 2, 'kind': '바꿈', 'asset': b_, 'act': '들기', 'size': 1.0, 'from': 'BIL', 'why': f"{b_} 순위 {rank.get(b_)} · 빈자리"})
        for t in m.axis:
            a0, a1 = L['ax_prev'].get(t, 0.0), L['ax'][t]
            if round(a0 * 2) != round(a1 * 2):
                nm = {1.0: '전부', 0.5: '절반', 0.0: '0'}
                orders.append({'prio': 1 if a1 < a0 else 2, 'kind': '축', 'asset': t, 'act': '덜기' if a1 < a0 else '들기',
                               'size': round((a0 - a1) / a0, 2) if a1 < a0 else round(a1 - a0, 2),
                               'from_level': nm[a0], 'to_level': nm[a1],
                               'why': {1.0: '총수익 종가 > 200일선', 0.5: '200일선 아래 · 12개월 총수익 > 단기채', 0.0: '200일선 아래 · 12개월 총수익 ≤ 단기채'}[a1]})
        orders.append({'prio': 3, 'kind': '맞춤', 'asset': '나머지 자리', 'act': '규칙 몫으로 맞춤', 'size': 1.0,
                       'why': 'A안 — 권고가 나는 금요일에 모든 자리를 규칙 몫으로(한 장 주문표)'})
    bear_on, spy_dd = m.bear()
    dd, m12, spy12, n1y = m.stats()
    lv = m.live()
    dd1 = dd if lv['낙폭'] is None else lv['낙폭']   # ①은 실전 시작 뒤 고점부터(12/24 석스님). 시작 전·시작일 시세 결측이면 더 엄한 전체 고점으로
    trip = {
        '① 대세 하락 아닌데 −30% 이하': bool(m._reached(dd1, DD_NORMAL) and not bear_on),
        '② 12개월이 SPY보다 10%p 넘게 뒤짐': bool(m12 is not None and m12 - spy12 < -0.10),
        '③ 1년 권고 40번 초과': bool(n1y is not None and n1y > 40),
        '④ 대세 하락 중 −40% 이하': bool(m._reached(dd1, DD_BEAR) and bear_on),   # 헌장 대세 하락 한도(12/25 석스님 카드 '−40%로 두기') — 전엔 이력에만 적고 알리지 않음
    }
    p1 = lambda x: None if x is None else round(x * 100, 1)   # noqa: E731
    return {
        '관리 대상': sorted(set(m.axis) | set(m.rot) | {'BIL'}),   # 이 판정에 쓴 규칙 안 자산 — 계좌 표가 나중 기준판과 섞지 않게(12/22)
        'asof': str(day), '점검일': bool(week_last), '마지막 점검': str(m.D[L['i']]) if L else None,
        '결측': m.missing,
        '축': axis,
        '회전': slots,
        '대기 후보': wait,
        '순위표': [{'순위': k + 1, '자산': t, '점수 %': round(s * 100, 1), '200일선 위': t in up} for k, (s, t) in enumerate(elig[:10])],
        **({'방어판 순위표': [{'순위': k + 1, '자산': t, '점수 %': round(s * 100, 1), '200일선 위': t in upD} for k, (s, t) in enumerate(eligD[:10])]} if v21 else {}),
        '모델 몫': {'규칙': {t: round(w, 4) for t, w in m.tgt.items()}, '흘러간': {t: round(w, 4) for t, w in m.cur.items()},
                  '오늘 종가로 다시 재면': {t: round(w, 4) for t, w in new.items()},
                  '뜻': '규칙 = 마지막 권고 때 맞춘 몫 · 흘러간 = 그 뒤 값이 움직여 바뀐 몫 · 오늘 종가로 다시 재면 = 지금이 점검일이라면(참고, 주문 아님). 보유 아님'},
        '국면': {'대세 하락(사전 정의)': bear_on, 'SPY 252일 고점 대비 %': round(spy_dd * 100, 1), '낙폭 한도': '−40%' if bear_on else '−30%',
               **({'단계': ks, '단계 수': nst, '방어판 몫 %': round(ks / nst * 100, 1),
                   '단계 기준 %': [round(a * 100) for a, _ in v21['stages']], '해제 기준 %': [round(b * 100) for _, b in v21['stages']],
                   '단계 재는 값 %': round(float(m.SDD[i]) * 100, 1),
                   '비주식 몫 %': round(sum(w for t, w in m.tgt.items() if t in set(v21['defense']) | {'BIL'}) * 100, 1)} if v21 else {})},
        '규칙': 'v2.1' if v21 else 'v2',
        '틀릴 조건': {**trip, '실전 시작': LIVE_START, '실전 시작 뒤 모델 낙폭 %': p1(lv['낙폭']), '실전 시작 뒤 고점일': lv['고점일'], '한도 도달 이력': lv['이력'], **({'실전 시작 결측': lv['결측']} if lv.get('결측') else {}),
                  '모델 고점 대비 %': p1(dd), '모델 12개월 %': p1(m12), 'SPY 12개월 %': p1(spy12), '1년 권고 수': n1y,
                  '① 재는 기준': ('실전 시작 뒤 모델 고점(12/24 석스님)' if lv['낙폭'] is not None else '모델 전체 고점(실전 시작 뒤 값이 없어 대신 씀)') + ' — 모델 값, 실제 계좌 아님. 전체 고점 대비는 참고로 함께 실음'},
        '경계': edge,
        '주문': orders,
        '_sig': {'held': m.held, 'ax': {t: m.W.get(t) for t in m.axis}, 'tgt': {t: round(w, 4) for t, w in m.tgt.items()},
                 **({'held_d': m.held_d, 'stage': int(m.STAGE[L['i']]) if L else None} if v21 else {})},
        # 판 앞 = 오늘 판정 전 모델 판(점검일이면 지난 점검 뒤 판) — 지난 회차가 알린 '판'과 같아야 함(과거 자료가 바뀌면 길이 달라짐)
        '판 앞': {'held': list(L['held_prev']) if (week_last and L) else list(m.held),
                 'ax': {t: (L['ax_prev'] if (week_last and L) else m.W).get(t) for t in m.axis},
                 **({'held_d': list(L['held_prev_d']) if (week_last and L) else list(m.held_d),
                     'stage': (L['stage_prev'] if (week_last and L) else (L['stage'] if L else None))} if v21 else {})},
        '판': {'held': list(m.held), 'ax': {t: m.W.get(t) for t in m.axis},
               **({'held_d': list(m.held_d), 'stage': L['stage'] if L else None} if v21 else {})},
        '점검일 판': m.boards,
    }


def pct(w):
    x = w * 100
    return f"{x:.0f}" if abs(x - round(x)) < 0.05 else f"{x:.1f}"


def trips_on(v):
    return [k for k, x in v['틀릴 조건'].items() if x is True]


def dd_text(v):
    x = v['틀릴 조건']
    a = x.get('실전 시작 뒤 모델 낙폭 %')
    return f"모델 낙폭 실전 시작({x['실전 시작'][5:].replace('-', '/')}) 뒤 {x.get('실전 시작 결측') or '미정' if a is None else f'{a}%'} · 전체 고점 대비 {x['모델 고점 대비 %']}%"


def trip_line(v):
    """틀릴 조건이 켜져 있으면 한 줄 — 권고 있는 주·[유지] 주·전환 주 모두(12/22, 전엔 권고 있는 주에만 나감).
    자동으로 축을 낮추지 않음 — 낮출지는 주간 회의가 정함."""
    on = trips_on(v)
    return '틀릴 조건 켜짐: ' + ' · '.join(on) + ' → 주간 회의에서 다시 봄' if on else ''


def bil_line(v):
    """규칙이 낸 단기채 몫이 헌장 상한(평시 20%)을 넘는 주에만 한 줄 — 몫은 바꾸지 않음(상한은 이 몫에 적용 안 함, 12/24 석스님)."""
    w = v['모델 몫']['규칙'].get('BIL', 0)
    return f"단기채 {pct(w)}%는 v2 규칙이 낸 몫 — 헌장의 단기채 상한(20·30%)은 적용하지 않음(12/24 석스님)" if w > 0.20 + 1e-9 else ''


def stage_line(v):
    """v2.1 단계 한 줄 — 단계·방어판 몫·SPY 거리·다음 단계까지(규칙 v2면 빈 줄)."""
    g = v.get('국면') or {}
    if v.get('규칙') != 'v2.1' or '단계' not in g:
        return ''
    k, n, dd = g['단계'], g['단계 수'], g['단계 재는 값 %']
    nxt = g['단계 기준 %'][k] if k < n else None
    tail = f" · 다음 단계 {nxt}%까지 {dd - nxt:.1f}%p" if nxt is not None else ''
    off = f" · {g['해제 기준 %'][k - 1]}% 위로 오르면 {k}단계 풀림" if k > 0 else ''
    return f"[단계] {k}/{n} — 방어판 몫 {g['방어판 몫 %']:.0f}% · SPY 252일 고점 대비 {dd}%{tail}{off} · 비주식 {g['비주식 몫 %']:.0f}%"


def basis_line(v):
    if v.get('규칙') == 'v2.1':
        return '이 표는 확정 종가로 계산(주 마지막 거래일, 또는 단계가 바뀐 날) — 장중·주중 알림과 다를 수 있음.'
    return '이 표는 주간 규칙(주 마지막 거래일 종가)만으로 계산 — 이번 주에 받은 주중 알림과 다를 수 있음.'


def order_sheet(s, mode='일반'):
    """final.md 4절 — 권고 있는 주에만 한 장, 없는 주는 [유지] 한 줄. 전환 주는 권고가 없어도 맞출 몫 표를 냄."""
    v = s['v2']
    name = '포트 v2.1' if v.get('규칙') == 'v2.1' else '포트 v2'
    head = f"[{name}] {v['asof']} 종가 판정 → {s.get('체결일', '다음 장')} 종가 체결"
    if stage_line(v):
        head += '\n' + stage_line(v)
    if mode is True:
        mode = '전환'
    if mode in ('전환', '맞춤'):
        # 전환·맞춤 주는 늘 맞출 몫 표 한 장 — 새 규칙으로 다시 돌린 '지난 몫'은 사람이 받은 옛 목표가 아니라 증감이 거꾸로일 수 있어 내지 않음(아스트라 12/25 ⑤)
        L = [head, '계좌를 아래 규칙 몫으로 한 번에 맞춤 — 표에 없는 규칙 자산(옛 후보 포함)은 0',
             '맞출 몫(규칙 값, 매매 권유 아님):']
        L += [f"  {t} {pct(w)}" for t, w in sorted(v['모델 몫']['규칙'].items(), key=lambda x: (-x[1], x[0]))]
        if trip_line(v):
            L.append(trip_line(v))
        if bil_line(v):
            L.append(bil_line(v))
        L.append(basis_line(v))
        L.append('계좌별 수량은 비공개 장부 쪽에서(규칙 밖 종목은 석스님 판단). 과거 시험 숫자는 보장 아님.')
        return '\n'.join(L)
    if not v['주문']:
        return '\n'.join([head, f"[유지] 변경 없음 · {dd_text(v)}"] + [x for x in (trip_line(v), bil_line(v)) if x])
    L = [head]
    for o in v['주문']:
        if o['kind'] == '바꿈' and o['act'] == '덜기':
            L.append(f"[바꿈] {o['asset']} 전부 → {o['to']} | {o['why']}")
        elif o['kind'] == '바꿈' and o['act'] == '들기' and o.get('from') == 'BIL':
            L.append(f"[바꿈] 빈자리(BIL) → {o['asset']} | {o['why']}")
        elif o['kind'] == '축':
            L.append(f"[축] {o['asset']} {o['from_level']} → {o['to_level']} | {o['why']}")
        elif o['kind'] == '몫':
            L.append(f"[{o['act']}] {o['asset']} {pct(o['from_w'])} → {pct(o['to_w'])} | {o['why']}")
    L.append('맞춘 뒤 몫(규칙 값, 매매 권유 아님):')
    for t, w in sorted(v['모델 몫']['규칙'].items(), key=lambda x: (-x[1], x[0])):
        L.append(f"  {t} {pct(w)}")
    if trip_line(v):
        L.append(trip_line(v))
    if bil_line(v):
        L.append(bil_line(v))
    L.append(basis_line(v))
    L.append('계좌별 수량은 비공개 장부 쪽에서. 과거 시험 숫자는 보장 아님.')
    return '\n'.join(L)


# ------------------------------------------------------------ 주문표 내보내기 전 확인(12/22 석스님 "이거 실수 나면 절대로 안되")
ET_CLOSE_OK = (16, 15)    # 미국 동부 16:15 뒤에야 그날 종가를 확정으로 봄(조기 마감일 13:00도 이 시각이면 넉넉히 확정)


def et_now(now_utc):
    """미국 동부 시각(서머타임: 3월 둘째 일요일 2시 ~ 11월 첫 일요일 2시)."""
    y = now_utc.year

    def nth_sun(m, n):
        d = dt.date(y, m, 1)
        d += dt.timedelta(days=(6 - d.weekday()) % 7)
        return d + dt.timedelta(days=7 * (n - 1))
    a = dt.datetime.combine(nth_sun(3, 2), dt.time(7), tzinfo=dt.timezone.utc)     # 02:00 EST = 07:00 UTC
    b = dt.datetime.combine(nth_sun(11, 1), dt.time(6), tzinfo=dt.timezone.utc)    # 02:00 EDT = 06:00 UTC
    off = -4 if a <= now_utc < b else -5
    return (now_utc + dt.timedelta(hours=off)).replace(tzinfo=None)


def last_confirmed_day(now_utc, closed):
    """지금 시각에 종가가 확정된 마지막 미국 거래일."""
    e = et_now(now_utc)
    d = e.date()
    if (e.hour, e.minute) < ET_CLOSE_OK:
        d -= dt.timedelta(days=1)
    while d.weekday() >= 5 or d.isoformat() in closed:
        d -= dt.timedelta(days=1)
    return d


def px_last(px=PX):
    m, _ = load('SPY', px)
    return max(m) if m else None


def near_assets(axis, elig, kept, cands, free, keep_rank, near=NEAR):
    """판정 경계에서 near 안쪽인 자산 → {자산: [까닭]}. 값은 모두 반올림 전, 후보 전체를 봄(12/22 가2 3번).
    axis: {축: (200일선까지, 12개월 − 단기채)} · elig: [(점수, 자산)] 점수 순.
    경계 ① 축 ② 유지(6·7위 사이) ③ 신규(빈자리 수째 후보와 그다음 사이, 유지 확정 자산은 안 봄)."""
    out = {}
    add = lambda t, k: out.setdefault(t, []).append(k)   # noqa: E731
    for t, ds in axis.items():
        if any(np.isfinite(x) and abs(x) < near for x in ds):
            add(t, '축 경계')
    sc = {t: s for s, t in elig}
    keep_cut = (elig[keep_rank - 1][0] + elig[keep_rank][0]) / 2 if len(elig) > keep_rank else None
    new_cut = (sc[cands[free - 1]] + sc[cands[free]]) / 2 if 0 < free < len(cands) else None
    for s, t in elig:
        if keep_cut is not None and abs(s - keep_cut) < near:
            add(t, '유지 경계')
        if new_cut is not None and t not in kept and abs(s - new_cut) < near:
            add(t, '신규 경계')
    return out


def div_moves(axis, elig, over, held, K, keep_rank, size):
    """빠진 배당 하나가 들어왔다고 치고 다시 골라 판이 바뀌는 자산 → {자산: [까닭]}(12/22 가2 3번 — 200일선 바로 아래 후보·큰 배당·BIL).
    axis: {축: (총수익, 200일선, 12개월, 단기채 12개월)} · over: {자산: 200일선까지} · held: 점검 직전 자리 · size: {자산: 넣어 볼 배당 크기}.
    배당은 총수익 값을 (1 + 크기)배로 만드므로 기간 수익률은 (1 + 수익률)(1 + 크기) − 1. 점수는 세 기간 평균이라 같은 식이 그대로 성립한다(12/22 가3 — 전엔 크기를 그냥 더해 뒤집힘을 놓침).
    200일선이 조금 따라 오르는 것은 안 셈(막는 쪽)."""
    plus = lambda m, z: (1 + m) * (1 + z) - 1   # noqa: E731
    def board(x=None):
        up = {t for _, t in elig if (1 + over[t]) * (1 + (size[t] if t == x else 0)) > 1}
        rk = [t for _, t in sorted(((plus(s, size[t]) if t == x else s, t) for s, t in elig), reverse=True)]
        return pick_rotation(held, rk, up, K, keep_rank)
    base, out = board(), {}
    for _, t in elig:
        if set(board(t)) != set(base):
            out[t] = ['배당 넣으면 자리 바뀜']
    for t, (tr, a200, m12, bil12) in axis.items():
        now = axis_level(tr, a200, m12, bil12)
        if axis_level(tr * (1 + size[t]), a200, plus(m12, size[t]), bil12) != now:
            out.setdefault(t, []).append('배당 넣으면 축 바뀜')
        if axis_level(tr, a200, m12, plus(bil12, size['BIL'])) != now:
            out.setdefault('BIL', []).append(f'배당 넣으면 {t} 축 바뀜')
    return out


def trading_days_between(since, until, closed):
    """since 다음 날부터 until까지 거래일(주말·휴장 뺌)."""
    out, d = [], since + dt.timedelta(days=1)
    while d <= until:
        if d.weekday() < 5 and d.isoformat() not in closed:
            out.append(d)
        d += dt.timedelta(days=1)
    return out


def good_px(p):
    return isinstance(p, (int, float)) and np.isfinite(p) and p > 0


def hole_text(since, holes):
    return f"{since} 뒤 거래일 종가가 빠진 자산 {len(holes)}개: " + ' · '.join(holes[:5])


def holes(cfg, since, until, closed, px=PX):
    """지난 기준 판 뒤 until까지 거래일마다 원본 종가가 있나(앞 종가로 채운 값 말고) — v2.1은 날마다 봄(아스트라 12/25 ③).
    → 빠진 자산 목록(빈 목록이면 온전). until 날 자체가 아직 없는 것(늦음)은 따로 셈하지 않음."""
    names = sorted(set(cfg['rotation']['universe'] + cfg['core']['assets'] + ['BIL', 'SPY']))
    req = [d for d in trading_days_between(since, until, closed) if d < until]
    out = []
    for t in names:
        m, _ = load(t, px)
        gone = [d for d in req if not good_px((m or {}).get(d))]
        if gone:
            out.append(f"{t} {', '.join(str(x) for x in gone[:3])}")
    return out


def verify(cfg, s_v2, now_utc, closed, px=PX, cross=None, jump=0.20, tol=0.005, since=None):
    """주문표를 내보내도 되나 → (통과, 확인 목록, 막은 까닭 목록). 모르면 막는다.
    cross: {티커: {'d': 'YYYY-MM-DD', 'c': 종가}} 다른 원천(토스 일봉) — 같은 날짜가 있으면 0.5% 안이어야 함.
    since: 지난 기준 판 날짜 — 그 뒤 판정일까지 날마다 하루 20% 튐을 봄(없으면 판정일 하루만).
    판정일 아닌 날의 튐은 다른 원천이 없으니, 실제 움직임이면 core/criteria/jump_ok.json에 {티커: 그날}로 적어 풂."""
    bad, ok = [], []
    asof = dt.date.fromisoformat(s_v2['asof'])
    exp = last_confirmed_day(now_utc, closed)
    last = px_last(px)
    if last is None or last < exp:
        bad.append(f"종가 자료 늦음 — 확정된 마지막 거래일 {exp}, 자료는 {last}까지")
    else:
        ok.append(f"종가 날짜 {asof}(확정된 마지막 거래일 {exp})")
    if asof > exp:
        bad.append(f"{asof} 종가가 아직 확정 전(미국 동부 16:15 전)")
    names = sorted(set(cfg['rotation']['universe'] + cfg['core']['assets'] + ['BIL', 'SPY']))
    miss, jumps, diff, same, early = [], [], [], 0, []
    try:
        jok = json.load(open(os.path.join(HUB, 'core', 'criteria', 'jump_ok.json'), encoding='utf-8'))
    except (OSError, ValueError):
        jok = {}
    if not isinstance(jok, dict):
        jok = {}
    since = dt.date.fromisoformat(since) if isinstance(since, str) else since
    req = trading_days_between(since, asof, closed) if since else []
    holes = []
    for t in names:
        m, _ = load(t, px)
        if not m or asof not in m or not m[asof]:
            miss.append(t)
            continue
        gone = [d for d in req if not good_px(m.get(d))]
        if gone:
            holes.append(f"{t} {', '.join(str(x) for x in gone[:3])}")
        prev = [d for d in m if d < asof]
        if prev:
            p0 = m[max(prev)]
            if p0 and abs(m[asof] / p0 - 1) > jump:
                jumps.append(f"{t} {p0}→{m[asof]}")
        if since:   # 지난 기준 판 뒤 주중 날들(판정일 앞)
            ds = sorted(d for d in m if since - dt.timedelta(days=10) <= d < asof)
            for i in range(1, len(ds)):
                d0, d1 = ds[i - 1], ds[i]
                if d1 > since and m[d0] and m[d1] and abs(m[d1] / m[d0] - 1) > jump and jok.get(t) != d1.isoformat():
                    early.append(f"{t} {d1} {m[d0]}→{m[d1]}")
        x = (cross or {}).get(t)
        agreed = False
        if x and str(x.get('d')) == asof.isoformat():
            try:
                xc = float(x['c'])
            except (TypeError, ValueError, KeyError):
                xc = None
            if xc is None or xc <= 0:
                diff.append(f"{t} 다른 원천 값이 숫자가 아님")
            elif abs(xc / m[asof] - 1) > tol:
                diff.append(f"{t} 허브 {m[asof]} · 다른 원천 {x['c']}")
            else:
                same += 1
                agreed = True
        if agreed and jumps and jumps[-1].startswith(t + ' '):
            jumps.pop()   # 하루 20% 넘게 움직였어도 다른 원천과 같은 날 값이 맞으면 실제 움직임으로 봄
    dbad, dnote = div_check(cfg, s_v2, asof, px)
    bad += dbad
    ok.extend(dnote)
    if miss:
        bad.append(f"{asof} 종가 없는 자산 {len(miss)}개: {' '.join(miss[:8])}")
    else:
        ok.append(f"자산 {len(names)}개 모두 {asof} 종가 있음")
    if holes:
        bad.append(hole_text(since, holes))
    elif req:
        ok.append(f"{since} 뒤 거래일 {len(req)}일 모두 종가 있음")
    if jumps:
        bad.append('하루 20% 넘게 움직인 값(자료 오류 의심): ' + ' · '.join(jumps[:5]))
    if early:
        bad.append('지난 점검일 뒤 하루 20% 넘게 움직인 날(자료 오류 의심 — 실제면 core/criteria/jump_ok.json에 {티커: 그날}): ' + ' · '.join(early[:5]))
    elif since:
        ok.append(f"{since} 뒤 날마다 하루 20% 튐 없음")
    if diff:
        bad.append('다른 원천과 0.5% 넘게 다름: ' + ' · '.join(diff[:5]))
    ok.append(f"다른 원천(토스) 같은 날 대조 {same}개 일치" if same else '다른 원천 대조 자료 없음(허브 종가만)')
    if same:
        no = [t for t in names if str(((cross or {}).get(t) or {}).get('d')) != asof.isoformat()]
        if no:
            ok.append(f"다른 원천에 없어 대조 못 한 자산 {len(no)}개: {' '.join(no[:8])}")
    return not bad, ok, bad


def div_overdue(t, asof, px=PX, grace=3):
    """배당락이 이미 지났을 텐데 자료에 없나 — 지난 배당 간격 중앙값(짝수 개면 큰 쪽)으로 다음 배당락을 어림. → (늦음, 어림 날) / 배당 없는 자산은 (False, None)."""
    _, dv = load(t, px)
    ks = sorted(d for d in dv if d <= asof)
    if len(ks) < 3:
        return False, None
    w = ks[-5:]
    gaps = sorted((b - a).days for a, b in zip(w, w[1:]))   # 배당 3~4개일 때 자기 자신과 짝지어 간격 0이 되던 것(12/22)
    nxt = ks[-1] + dt.timedelta(days=gaps[len(gaps) // 2])
    if asof >= nxt + dt.timedelta(days=grace):
        return True, nxt
    # 지난해 같은 때(판정일 1년 전 앞 10일 안)에 배당락이 있었는데 올해 최근 30일엔 없으면 늦음(12/22 집 PC: VNQ처럼 어림이 늦게 잡히는 자산)
    ly = asof - dt.timedelta(days=365)
    last_year = [d for d in ks if ly - dt.timedelta(days=10) < d <= ly]
    if last_year and not any(d > asof - dt.timedelta(days=30) for d in ks):
        return True, last_year[-1] + dt.timedelta(days=365)
    return False, nxt


def div_check(cfg, s_v2, asof, px=PX):
    """점검일 배당 반영 확인(네온·자산관리사 스레드 12/22): 판정 경계 가까운 자산(축 200일선·12개월 선 ±2%p, 회전 유지 경계(6·7위) ±2%p,
    신규 경계(빈자리를 다투는 두 후보 사이, 유지 확정 자산은 안 봄) ±2%p — near_assets, 배당을 넣어 다시 고르면 판이 바뀌는 자산·BIL — div_moves)의 배당락이 지났을 텐데 자료에 없으면 막음. 경계에서 먼 자산은 적어만 둠."""
    bad, note = [], []
    nears = s_v2['경계']['가까운 자산']
    shown = [r['자산'] for r in (s_v2.get('회전') or []) + (s_v2.get('순위표') or [])]
    cand = {t: t in nears for t in {*nears, *(s_v2.get('축') or {}), *shown, 'BIL'}}
    try:   # 사람이 '이번엔 배당 없음'을 확인한 자산 {티커: 확인한 점검일}
        okd = json.load(open(os.path.join(HUB, 'core', 'criteria', 'div_ok.json'), encoding='utf-8'))
    except Exception:  # noqa: BLE001
        okd = {}
    if not isinstance(okd, dict):
        okd = {}   # 목록 등 다른 모양이면 아무것도 안 푼 것으로(적을 땐 {"DBC": "2026-12-24"})
    late_near, late_far = [], []
    for t, is_near in sorted(cand.items()):
        if okd.get(t) == asof.isoformat():
            continue
        late, nxt = div_overdue(t, asof, px)
        if late:
            (late_near if is_near else late_far).append(f"{t}(배당락 어림 {nxt})")
    if late_near:
        bad.append('배당 반영 확인 중 — 판정 경계 가까운 자산의 배당이 아직 자료에 없음: ' + ' · '.join(late_near)
                   + ' (배당이 정말 없었으면 core/criteria/div_ok.json에 {티커: 점검일}로 적어 풂)')
    if late_far:
        note.append('배당 자료 늦음(들어와도 판이 안 바뀜): ' + ' · '.join(late_far))
    if not late_near and not late_far:
        note.append('경계 자산 배당 반영 확인')
    return bad, note


def hold_sheet(asof, bad, nxt, name='포트 v2'):
    return (f"[{name}] {asof} 종가 판정 확인 중 — 아직 사고팔지 마세요\n"
            + '\n'.join(f"· {b}" for b in bad)
            + "\n확인이 끝나면 앞서 보낸 주문표가 아직 유효한지와 다음에 할 일을 다시 알립니다.")   # 지키지 못할 체결일 약속은 쓰지 않음(아스트라 4차 2-5)
