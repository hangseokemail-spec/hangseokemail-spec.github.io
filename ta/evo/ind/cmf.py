"""차이킨 자금 흐름(21일)과 누적분산선의 방향"""
from kit import *


def calc(b):
    m = np.nan_to_num(div((b.c - b.l) - (b.h - b.c), b.h - b.l)) * b.v
    s = np.cumsum(m)
    return dict(cmf=div(sma(m, 21), sma(b.v, 21)), adl60=div(s - lag(s, 60), sma(b.v, 60) * 60))
