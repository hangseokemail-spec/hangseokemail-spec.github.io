"""흔들림: 20·60·250일, 짧은 흔들림 ÷ 긴 흔들림, 내릴 때만의 흔들림, 비대칭"""
from kit import *


def calc(b):
    r = np.diff(np.log(b.c), prepend=np.log(b.c[0]))
    v = {n: std(r, n) for n in (20, 60, 250)}
    d = np.sqrt(sma(np.minimum(r, 0) ** 2, 60))
    return dict(**{f'vol{n}': x for n, x in v.items()}, vol_ratio=div(v[20], v[250]), downvol=d, downshare=div(d, v[60]), skew=div(sma((r - sma(r, 60)) ** 3, 60), v[60] ** 3))
