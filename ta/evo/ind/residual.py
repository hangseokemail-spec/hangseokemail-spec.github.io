"""시장과 업종을 뺀 그 회사만의 힘: 직전 126일로 잰 민감도로 하루치를 빼고 쌓는다(아스트라 제안)"""
from kit import *


def calc(b):
    r, m, g = (np.diff(np.log(x), prepend=np.log(x[0])) for x in (b.c, b.m, b.g))
    h = g - m
    f = lambda x, y: sma(x * y, 126) - sma(x, 126) * sma(y, 126)
    vm, vh, c = f(m, m), f(h, h), f(m, h)
    t = vm * vh - c * c
    bm, bh = div(f(r, m) * vh - f(r, h) * c, t), div(f(r, h) * vm - f(r, m) * c, t)
    a = sma(r, 126) - bm * sma(m, 126) - bh * sma(h, 126)
    e = r - (lag(a) + lag(bm) * m + lag(bh) * h)
    return {f'resid{n}': div(sma(e, n), std(e, n)) for n in (20, 60, 120)}
