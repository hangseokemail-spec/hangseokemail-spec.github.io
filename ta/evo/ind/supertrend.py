"""슈퍼트렌드(10일, 3배): 추적선 위·아래로 지낸 날과 거리"""
from numba import njit

from kit import *


@njit(cache=True)
def _st(c, mid, a, k):
    n = len(c)
    d, s = np.full(n, np.nan), np.full(n, np.nan)
    up, dn, side, run, on = 0., 0., 1, 0, False
    for i in range(n):
        if np.isnan(a[i]):
            continue
        u, w = mid[i] + k * a[i], mid[i] - k * a[i]
        if on:
            up = u if u < up or c[i - 1] > up else up
            dn = w if w > dn or c[i - 1] < dn else dn
            new = 1 if c[i] > up else -1 if c[i] < dn else side
            run = run + 1 if new == side else 1
            side = new
        else:
            up, dn, on, run = u, w, True, 1
        d[i], s[i] = side * min(run, 120), dn if side > 0 else up
    return d, s


def calc(b):
    d, s = _st(b.c, (b.h + b.l) / 2, atr(b, 10), 3.)
    return dict(st_days=d, st_gap=b.c / s - 1)
