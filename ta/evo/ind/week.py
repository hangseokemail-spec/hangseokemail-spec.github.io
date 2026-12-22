"""주봉: 주봉 RSI, 주봉 MACD, 30주 평균(와인스타인)과의 거리와 기울기"""
from kit import *


def calc(b):
    m = sma(b.c, 150)
    f = lambda c: (lambda d: (d - ema(d, 9)) / c)(ema(c, 12) - ema(c, 26))
    return dict(w_rsi=by_week(b, lambda c: rsi(c, 14)), w_macd=by_week(b, f), w30_gap=b.c / m - 1, w30_slope=m / lag(m, 25) - 1)
