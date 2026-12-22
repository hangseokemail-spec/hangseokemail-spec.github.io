"""이동평균 이격: 종가가 평균보다 얼마나 위인가"""
from kit import *


def calc(b):
    return {f'ma_gap{n}': b.c / sma(b.c, n) - 1 for n in (10, 20, 50, 100, 150, 200)}
