"""이동평균 기울기: 평균이 한 달 동안 얼마나 올랐나"""
from kit import *


def calc(b):
    return {f'ma_slope{n}': (m := sma(b.c, n)) / lag(m, 20) - 1 for n in (20, 50, 100, 200)}
