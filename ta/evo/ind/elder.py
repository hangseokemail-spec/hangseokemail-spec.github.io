"""엘더: 황소와 곰의 힘, 강도 지수(13일)"""
from kit import *


def calc(b):
    e, a = ema(b.c, 13), atr(b)
    return dict(bull=div(b.h - e, a), bear=div(b.l - e, a), force=div(ema(np.diff(b.c, prepend=b.c[0]) * b.v, 13), a * sma(b.v, 50)))
