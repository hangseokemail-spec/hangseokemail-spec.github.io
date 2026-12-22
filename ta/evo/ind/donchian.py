"""돌파: 20·55·252일 최고가를 넘은 뒤 지난 날(터틀), 거래량을 실은 돌파"""
from kit import *


def calc(b):
    f = lambda n: b.c > lag(top(b.h, n))
    a = lag(sma(b.v, 50))
    return dict(brk20=since(f(20), 60), brk55=since(f(55), 120), brk252=since(f(252)), brk_vol=since(f(55) & (b.v > 1.5 * a), 120), brkdn20=since(b.c < lag(low(b.l, 20)), 60))
