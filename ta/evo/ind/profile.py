"""매물대(120일): 지금 가격 위에 쌓인 거래량의 비율, 가장 두꺼운 가격과의 거리"""
from numba import njit

from kit import *


@njit(cache=True)
def _vp(h, l, c, v, n, m):
    a, g = np.full(len(c), np.nan), np.full(len(c), np.nan)
    for i in range(n - 1, len(c)):
        lo, hi = l[i - n + 1:i + 1].min(), h[i - n + 1:i + 1].max()
        w = (hi - lo) / m
        if w <= 0:
            continue
        q, over, tot = np.zeros(m), 0., 0.
        for k in range(i - n + 1, i + 1):
            p = (h[k] + l[k] + c[k]) / 3
            q[min(m - 1, int((p - lo) / w))] += v[k]
            tot += v[k]
            if p > c[i]:
                over += v[k]
        if tot > 0:
            a[i], g[i] = over / tot, c[i] / (lo + (q.argmax() + .5) * w) - 1
    return a, g


def calc(b):
    a, p = _vp(b.h, b.l, b.c, b.v, 120, 24)
    return dict(overhead=a, poc_gap=p)
