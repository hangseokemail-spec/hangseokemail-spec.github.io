"""꼬리 위험: 1년 안의 가장 큰 하루 낙폭과 상승, 1년 최대 낙폭"""
from kit import *


def _pk(c, n):
    return np.where(np.isnan(p := top(c, n)), np.maximum.accumulate(c), p)


def calc(b):
    r = ret(b.c)
    r[0] = 0
    return dict(worst=low(r, 252), best=top(r, 252), best21=top(r, 21), dd252=low(np.nan_to_num(b.c / _pk(b.c, 252) - 1), 252))
