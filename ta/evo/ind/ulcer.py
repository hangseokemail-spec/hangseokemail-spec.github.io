"""울서 지수: 최근 최고가 아래로 얼마나 깊고 오래 내려가 있었나(아스트라 제안)"""
from kit import *


def calc(b):
    o = {}
    for n in (20, 60, 120):
        d = b.c / top(b.c, n) - 1
        o[f'ulcer{n}'] = np.sqrt(sma(d * d, n))
    return o
