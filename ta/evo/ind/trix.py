"""TRIX(15일)와 얼티밋 오실레이터"""
from kit import *


def calc(b):
    e = ema(ema(ema(np.log(b.c), 15), 15), 15)
    p = np.fmax(lag(b.c), 0)
    bp = b.c - np.fmin(b.l, np.where(np.isnan(p), b.l, p))
    u = [div(sma(bp, n), sma(tr(b), n)) for n in (7, 14, 28)]
    return dict(trix=e - lag(e), ultosc=(4 * u[0] + 2 * u[1] + u[2]) / 7)
