"""볼텍스(14일): 위로 도는 힘과 아래로 도는 힘"""
from kit import *


def calc(b):
    t = sma(tr(b), 14)
    return dict(vortex=div(sma(np.abs(b.h - lag(b.l)), 14) - sma(np.abs(b.l - lag(b.h)), 14), t))
