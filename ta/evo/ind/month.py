"""월봉: 10개월 평균(파버)과의 거리, 월봉 RSI"""
from kit import *


def calc(b):
    return dict(m10_gap=by_week(b, lambda c: c / sma(c, 10) - 1, 21), m_rsi=by_week(b, lambda c: rsi(c, 6), 21))
