"""ADX와 DI: 추세의 세기와 방향(와일더)"""
from kit import *


def calc(b):
    u, d = np.diff(b.h, prepend=b.h[0]), -np.diff(b.l, prepend=b.l[0])
    a = atr(b)
    p, m = 100 * div(wilder(np.where((u > d) & (u > 0), u, 0.), 14), a), 100 * div(wilder(np.where((d > u) & (d > 0), d, 0.), 14), a)
    x = wilder(100 * div(np.abs(p - m), p + m), 14)
    return dict(adx=x, di=p - m, adx_dir=x * np.sign(p - m))
