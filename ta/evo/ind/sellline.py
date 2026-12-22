"""타점의 지금 기준: 파는 선(200일 평균의 97%)과의 거리, 선 아래에 머문 날, 네 조건의 수"""
from kit import *


def calc(b):
    s = sma(b.c, 200)
    k = (b.c > s) * 1. + (s > lag(s, 20)) + (lag(b.c, 21) > lag(b.c, 252)) + (b.c >= .85 * top(b.c, 252))
    k = np.where(np.isnan(s) | np.isnan(lag(b.c, 252)), np.nan, k)
    return dict(ta_gap=b.c / (.97 * s) - 1, ta_under=np.where(np.isnan(s), np.nan, np.minimum(since(~(b.c < .97 * s)), 120)), ta_checks=k)
