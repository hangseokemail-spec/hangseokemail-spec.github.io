"""시장과 함께 움직이는 정도(베타, 1년)와 시장으로 설명되지 않는 흔들림"""
from kit import *


def calc(b):
    r, m = np.diff(np.log(b.c), prepend=np.log(b.c[0])), np.diff(np.log(b.m), prepend=np.log(b.m[0]))
    a, z = sma(r, 252), sma(m, 252)
    k = div(sma(r * m, 252) - a * z, sma(m * m, 252) - z * z)
    v = std(r, 252) ** 2 - k * k * std(m, 252) ** 2
    return dict(beta=k, idio=np.sqrt(np.maximum(v, 0)))
