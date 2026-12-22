"""피보나치: 반년 최저에서 최고까지 오른 폭 가운데 얼마를 되돌렸나, 38.2~61.8% 되돌림에 가까운 정도"""
from kit import *


def calc(b):
    t, z = top(b.h, 126), low(b.l, 126)
    up = age(b.h, 126) < age(b.l, 126, -1)
    x = div(t - b.c, t - z)
    return dict(fib=np.where(up, x, 1.2), fib_near=np.where(up, np.abs(x - .5), .8))
