"""스토캐스틱과 윌리엄스 %R: 최근 가격 폭 안의 자리"""
from kit import *


def calc(b):
    k = lambda n: 100 * div(b.c - low(b.l, n), top(b.h, n) - low(b.l, n))
    a = sma(k(14), 3)
    return dict(sto_k=a, sto_x=a - sma(a, 3), willr=k(14), sto60=k(60))
