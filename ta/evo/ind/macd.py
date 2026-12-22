"""MACD: 12일과 26일 지수평균의 차이와 신호선"""
from kit import *


def calc(b):
    m = ema(b.c, 12) - ema(b.c, 26)
    s = ema(m, 9)
    return dict(macd=m / b.c, macd_hist=(m - s) / b.c, macd_turn=(m - s - lag(m - s, 3)) / b.c)
