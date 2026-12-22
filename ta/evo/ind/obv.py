"""OBV: 오른 날 거래량을 더하고 내린 날은 뺀 값의 방향"""
from kit import *


def calc(b):
    o = np.cumsum(np.sign(np.diff(b.c, prepend=b.c[0])) * b.v)
    a = sma(b.v, 50)
    return dict(obv20=div(o - lag(o, 20), a * 20), obv60=div(o - lag(o, 60), a * 60), obv_high=div(o - top(o, 126), a * 20))
