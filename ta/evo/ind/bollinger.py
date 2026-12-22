"""볼린저 밴드(20일, 2배): 띠 안의 자리, 띠의 폭, 반년 가운데 가장 좁은 정도"""
from kit import *


def _lo(w, n):
    return low(np.where(np.isnan(w), 9., w), n)


def calc(b):
    m, s = sma(b.c, 20), std(b.c, 20)
    w = div(s, m)
    return dict(bb_pos=div(b.c - m, 2 * s), bb_width=w, bb_squeeze=div(w, _lo(w, 126)))
