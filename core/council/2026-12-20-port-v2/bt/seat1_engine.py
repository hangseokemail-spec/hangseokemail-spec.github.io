# 연구석 1 — 회전 규칙 한 판을 돌리는 함수 (seat1_lib 위)
import numpy as np
from seat1_lib import *
U_LONG = ('SPY QQQ DIA IWM SMH SOXX IGV VGT IXN XLB XLE XLF XLI XLK XLP XLU XLV XLY EFA EEM VWO VNQ GLD SLV DBC USO ITA '
          'TLT IEF LQD TIP HYG AGG COPX URA USMV MTUM QUAL ARKK CIBR XLRE BOTZ XLC ICLN GDX VUG VTV RSP VIG VYM').split()
# 묶음 하나에 하나만(같은 것 두 번 사지 않기): 반도체 SMH(SOXX 뺌), 기술 XLK(VGT·IXN·VUG 뺌), 미국 대형 SPY(IVV·VTI 없음), 금 GLD
U_DEDUP = [t for t in U_LONG if t not in ('SOXX', 'VGT', 'IXN', 'VUG', 'AGG', 'VIG', 'VYM', 'RSP', 'VTV')]
CASH = 'BIL'
for t in set(U_LONG) | {'BIL', 'SHY', 'XLP', 'XLU', 'XLV', 'IDX_VIX', 'HYG', 'IEF'}: get(t)
TRI = {t: tri(t) for t in U_LONG}
SMA200 = {t: sma(TRI[t], 200) for t in U_LONG}
M = {n: {t: mom(TRI[t], n) for t in U_LONG} for n in (10, 21, 63, 126, 252)}
VOL = {t: vol(get(t)[1]) for t in U_LONG}
H20 = {t: rmax(TRI[t], 20) for t in U_LONG}
_cash12 = np.where(np.isnan(mom(tri('BIL'), 252)), mom(tri('SHY'), 252), mom(tri('BIL'), 252))
CASH12 = np.nan_to_num(_cash12)
R = {t: get(t)[1] for t in set(U_LONG) | {'BIL', 'SHY', 'XLP', 'XLU', 'XLV'}}
DEF = (R['XLP'] + R['XLU'] + R['XLV']) / 3; DEFI = np.cumprod(1 + DEF); DEF200 = sma(DEFI, 200)
spy = TRI['SPY']; s200 = SMA200['SPY']; slope = s200 - np.r_[np.full(20, np.nan), s200[:-20]]
VIX = PX['IDX_VIX']
BEAR = (spy < s200) & (slope < 0); CRISIS = BEAR & (VIX >= 30)
def score(kind, t, i):
    g = lambda n: M[n][t][i]
    if kind == 'k13612': v = (12 * g(21) + 4 * g(63) + 2 * g(126) + g(252)) / 19
    elif kind == 'a3612': v = (g(63) + g(126) + g(252)) / 3
    elif kind == 'a136': v = (g(21) + g(63) + g(126)) / 3
    elif kind == 'r126': v = g(126)
    elif kind == 'va': v = (g(63) + g(126) + g(252)) / 3 / max(VOL[t][i], .05)
    return v
_TWC = {}
def tw(t, cut, hw=20):
    k = (t, cut)
    if k in _TWC: return _TWC[k]
    a = TRI[t]; m = M[10][t]; h = H20[t] if hw == 20 else rmax(a, hw); w = np.zeros(N); on = True
    for i in range(1, N):
        if np.isnan(a[i]): continue
        if on and m[i] <= cut: on = False
        elif not on and a[i] >= h[i-1]: on = True
        w[i] = 1 if on else 0
    _TWC[k] = w; return w
def run(score_k='a3612', K=8, buf=2, filt='sma12', fast=None, fb='BIL', F=5, uni='long', capB=.2, capC=.3, cost=.0005, keep_fast_out=True):
    U = U_LONG if uni == 'long' else U_DEDUP
    T = list(U) + ['BIL', 'SHY', 'DEF']; ti = {t: j for j, t in enumerate(T)}
    Rm = np.vstack([R[t] for t in U] + [R['BIL'], R['SHY'], DEF])
    TWm = {t: tw(t, fast) for t in U} if fast is not None else None
    W = np.zeros((len(T), N)); sel = {}     # sel: 종목 → 몫(1 또는 .5)
    i0 = D('2006-06-01')
    for i in range(i0, N):
        if (i - i0) % F == 0:
            elig = []
            for t in U:
                if np.isnan(M[252][t][i]) or np.isnan(SMA200[t][i]): continue
                a = TRI[t][i] > SMA200[t][i]; b = M[252][t][i] > CASH12[i]
                if filt == 'sma': u = 1. if a else 0.
                elif filt == 'sma12': u = 1. if (a and b) else 0.
                elif filt == 'half': u = 1. if (a and b) else (.5 if (a or b) else 0.)
                else: u = 1.
                if fast is not None and keep_fast_out and TWm[t][i] == 0 and t not in sel: u = 0.
                if u > 0: elig.append((score(score_k, t, i), t, u))
            elig.sort(reverse=True); rank = {t: k for k, (_, t, _) in enumerate(elig)}; uu = {t: u for _, t, u in elig}
            new = {t: uu[t] for t in sel if t in rank and rank[t] < K + buf}
            for _, t, u in elig:
                if len(new) >= K: break
                if t not in new: new[t] = u
            # 들고 있던 몫 크기 변화(1↔.5)는 반영
            sel = new
        w = np.zeros(len(T))
        for t, u in sel.items():
            if fast is not None and TWm[t][i] == 0: continue
            w[ti[t]] = u / K
        free = max(0., 1 - w.sum())
        if free > 1e-9:
            if fb == 'BIL': w[ti['BIL']] += free
            elif fb == 'SHY': w[ti['SHY']] += free
            elif fb == 'DEFX':   # 방어주 바구니, 그 바구니가 200일선 아래면 단기채
                w[ti['DEF'] if DEFI[i] >= DEF200[i] else ti['SHY']] += free
            elif fb == 'DEFC':   # 방어주 바구니, 대세 하락이면 단기채 capB, 위기면 capC까지
                cap = capC if CRISIS[i] else (capB if BEAR[i] else 0.)
                b = min(free, cap); w[ti['SHY']] += b; w[ti['DEF']] += free - b
        W[:, i] = w
    Wl = np.c_[np.zeros((len(T), 2)), W[:, :-2]]   # i일 종가 신호 → i+1 종가 체결 → i+2 수익
    dW = np.abs(np.diff(np.c_[np.zeros((len(T), 1)), Wl], axis=1))
    r = (Wl * Rm).sum(0) - dW.sum(0) * cost
    dn = (np.diff(np.c_[np.zeros((len(T), 1)), Wl], axis=1) < -1e-9).sum(0); up = (np.diff(np.c_[np.zeros((len(T), 1)), Wl], axis=1) > 1e-9).sum(0)
    cnt = np.maximum(dn, up).astype(float); cnt[:i0 + 3] = 0
    return r, cnt, W, T
