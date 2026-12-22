"""눌릴 때 마르는 거래량: 오른 날과 내린 날의 거래량 비교(아스트라 제안)"""
from kit import *


def calc(b):
    v = np.log(div(b.v, lag(sma(b.v, 50))))
    v = np.nan_to_num(v)
    u, d = np.r_[False, b.c[1:] > b.c[:-1]] * 1., np.r_[False, b.c[1:] < b.c[:-1]] * 1.
    o = {f'dryup{n}': div(sma(v * u, n), sma(u, n)) - div(sma(v * d, n), sma(d, n)) for n in (10, 20, 40)}
    x = 1 - b.c / top(b.h, 20)
    o['dryup_pull'] = np.where((b.c > sma(b.c, 50)) & (x >= .03) & (x <= .15), o['dryup20'], 0.)
    return o
