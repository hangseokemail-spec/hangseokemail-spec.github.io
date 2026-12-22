"""MFI(14일): 거래대금을 실은 RSI"""
from kit import *


def calc(b):
    p = (b.h + b.l + b.c) / 3
    d, m = np.diff(p, prepend=p[0]), p * b.v
    u, w = sma(np.where(d > 0, m, 0.), 14), sma(np.where(d < 0, m, 0.), 14)
    return dict(mfi=100 * div(u, u + w))
