"""CCI(20일): 평균 가격에서 벗어난 정도"""
from kit import *


def calc(b):
    p = (b.h + b.l + b.c) / 3
    return dict(cci=div(p - sma(p, 20), std(p, 20)))
