"""윌리엄스 매집·분산: 어제 종가를 고려한 사고파는 힘(거래량을 쓰지 않음, 아스트라 제안)"""
from kit import *


def calc(b):
    p = lag(b.c)
    p[0] = b.c[0]
    hi, lo = np.maximum(b.h, p), np.minimum(b.l, p)
    a = np.where(b.c > p, b.c - lo, np.where(b.c < p, b.c - hi, 0.))
    return {f'wad{n}': div(sma(a, n), sma(hi - lo, n)) for n in (10, 20, 60)}
