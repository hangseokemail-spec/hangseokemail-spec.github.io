"""하락장 베타: 시장이 내린 날만 골라 잰 민감도(아스트라 제안)"""
from kit import *


def calc(b):
    r, m = np.diff(np.log(b.c), prepend=np.log(b.c[0])), np.diff(np.log(b.m), prepend=np.log(b.m[0]))
    k = (m < 0) * 1.
    o = {}
    for n in (120, 252):
        w = sma(k, n)
        a, z = div(sma(r * k, n), w), div(sma(m * k, n), w)
        o[f'downbeta{n}'] = div(div(sma(r * m * k, n), w) - a * z, div(sma(m * m * k, n), w) - z * z)
    return o
