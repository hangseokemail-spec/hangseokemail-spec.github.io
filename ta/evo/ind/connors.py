"""코너스 RSI: 짧은 RSI, 연속으로 오르내린 날, 하루 수익의 자리"""
from numba import njit

from kit import *


@njit(cache=True)
def _streak(c):
    o = np.zeros(len(c))
    for i in range(1, len(c)):
        o[i] = max(o[i - 1], 0) + 1 if c[i] > c[i - 1] else min(o[i - 1], 0) - 1 if c[i] < c[i - 1] else 0
    return o


@njit(cache=True)
def _pr(x, n):
    o = np.full(len(x), np.nan)
    for i in range(n, len(x)):
        o[i] = (x[i - n:i] < x[i]).mean()
    return o


def calc(b):
    s = _streak(b.c)
    r = ret(b.c)
    return dict(connors=(rsi(b.c, 3) + rsi(s, 2) + 100 * _pr(r, 100)) / 3, streak=s)
