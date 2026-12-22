"""갭: 최근 큰 위쪽 갭(3% 넘고 거래량 2배) 뒤 지난 날, 그 갭을 지킨 정도, 갭이 잦은 정도, 밤과 낮의 수익"""
from kit import *


def calc(b):
    p = lag(b.c)
    g = np.nan_to_num(b.o / p - 1)
    a = lag(sma(b.v, 50))
    d = since((g > .03) & (b.v > 2 * a))
    i = np.arange(len(g))
    k = np.maximum(i - d.astype(int), 0)
    n = np.nan_to_num(np.log(b.o / np.where(np.isnan(p), b.o, p)))
    return dict(gap_days=d, gap_hold=np.where(d < 60, b.c / b.o[k] - 1, 0.), gap_dn=since((g < -.03) & (b.v > 2 * a)), gap_freq=sma((np.abs(g) > .02) * 1., 250), night=sma(n, 60), day=sma(np.log(b.c / b.o), 60))
