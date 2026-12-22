"""바닥 되돌림: 석 달 최저에서 오른 폭을 흔들림으로 나눈 값, 급락 뒤 반등"""
from kit import *


def calc(b):
    z = low(b.c, 63)
    s = std(ret(b.c), 60)
    return dict(rebound=div(b.c / z - 1, s), drop10=div(ret(b.c, 10), s * 10 ** .5), drop3=div(ret(b.c, 3), s * 3 ** .5))
