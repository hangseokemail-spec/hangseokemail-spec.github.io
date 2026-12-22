"""파라볼릭 SAR(0.02, 0.2): 추적점과의 거리"""
from numba import njit

from kit import *


@njit(cache=True)
def _sar(h, l):
    n = len(h)
    o = np.full(n, np.nan)
    up, af, ep, s = True, .02, h[0], l[0]
    for i in range(1, n):
        s += af * (ep - s)
        if up:
            s = min(s, l[i - 1], l[max(i - 2, 0)])
            if l[i] < s:
                up, s, ep, af = False, ep, l[i], .02
            elif h[i] > ep:
                ep, af = h[i], min(af + .02, .2)
        else:
            s = max(s, h[i - 1], h[max(i - 2, 0)])
            if h[i] > s:
                up, s, ep, af = True, ep, h[i], .02
            elif l[i] < ep:
                ep, af = l[i], min(af + .02, .2)
        o[i] = s
    return o


def calc(b):
    return dict(sar_gap=b.c / _sar(b.h, b.l) - 1)
