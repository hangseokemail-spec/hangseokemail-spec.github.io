"""매입원가 괴리: 오래된 거래일수록 가볍게 쳐서 잰 평균 매입가보다 얼마나 위인가(네온 제안)"""
from kit import *


def calc(b):
    p, d = (b.h + b.l + b.c) / 3, .99
    s = w = 0.
    r = np.empty(len(p))
    for i in range(len(p)):
        s, w = s * d + b.v[i] * p[i], w * d + b.v[i]
        r[i] = s / w
    r[:252] = np.nan
    return dict(cgo=b.c / r - 1)
