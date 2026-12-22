"""카우프만 효율: 곧게 간 거리 ÷ 실제로 걸은 거리, 적응 평균과의 거리"""
from kit import *


def calc(b):
    e = div(np.abs(b.c - lag(b.c, 20)), sma(np.abs(np.diff(b.c, prepend=b.c[0])), 20) * 20)
    return dict(eff=e * np.sign(b.c - lag(b.c, 20)), eff60=div(b.c - lag(b.c, 60), sma(np.abs(np.diff(b.c, prepend=b.c[0])), 60) * 60))
