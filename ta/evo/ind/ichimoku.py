"""일목균형표: 구름 위 거리, 전환선과 기준선, 후행스팬, 앞 구름의 색"""
from kit import *


def calc(b):
    f = lambda n: (top(b.h, n) + low(b.l, n)) / 2
    t, k, w = f(9), f(26), f(52)
    a, z = lag((t + k) / 2, 25), lag(w, 25)
    return dict(ich_cloud=(b.c - (a + z) / 2) / b.c, ich_tk=(t - k) / b.c, ich_lag=b.c / lag(b.c, 25) - 1, ich_next=((t + k) / 2 - w) / b.c, ich_pos=np.where(np.isnan(z), np.nan, (b.c > np.fmax(a, z)) * 1. - (b.c < np.fmin(a, z))))
