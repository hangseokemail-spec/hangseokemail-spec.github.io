"""오른 날과 내린 날의 거래량 비율(50일), 큰 거래로 오른 날 − 내린 날(25일, 매집일과 분산일)"""
from kit import *


def calc(b):
    u = np.r_[False, b.c[1:] > b.c[:-1]]
    big = b.v > lag(sma(b.v, 50))
    r = ret(b.c)
    return dict(updown=div(sma(np.where(u, b.v, 0.), 50), sma(b.v, 50)), accum=sma((big & (r > .002)) * 1. - (big & (r < -.002)), 25), pocket=since((r > 0) & (b.v > top(np.where(lag(r) < 0, lag(b.v), 0.), 10))))
