"""켈트너 조임: 볼린저 띠가 켈트너 띠(20일, 1.5 ATR) 안에 든 날 수와 풀린 뒤 방향"""
from kit import *


def calc(b):
    a = atr(b, 20)
    on = 2 * std(b.c, 20) < 1.5 * a
    x = b.c - ((top(b.h, 20) + low(b.l, 20)) / 2 + sma(b.c, 20)) / 2
    return dict(squeeze=sma(on * 1., 10), squeeze_mom=div(x, a), kelt_pos=div(b.c - ema(b.c, 20), a))
