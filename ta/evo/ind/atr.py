"""ATR(14일) 비율, 평소와 견준 폭, 하루 폭의 수축"""
from kit import *


def calc(b):
    a = atr(b)
    return dict(atr=a / b.c, atr_z=div(a, sma(a, 100)), tight=div(sma(b.h / b.l - 1, 5), sma(b.h / b.l - 1, 50)))
