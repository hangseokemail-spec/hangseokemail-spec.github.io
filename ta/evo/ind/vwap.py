"""굴러가는 거래량 가중 평균가(20·60일)와 1년 최고·최저가에서 시작한 앵커 VWAP과의 거리"""
from kit import *


def calc(b):
    p = (b.h + b.l + b.c) / 3
    f = lambda n: b.c / div(sma(p * b.v, n), sma(b.v, n)) - 1
    s, t = np.r_[0, np.cumsum(p * b.v)], np.r_[0, np.cumsum(b.v)]
    i = np.arange(len(p))

    def anchor(a):
        k = np.where(np.isnan(a), 0, i - np.nan_to_num(a)).astype(int)
        return np.where(np.isnan(a), np.nan, b.c / div(s[i + 1] - s[k], t[i + 1] - t[k]) - 1)
    return dict(vwap20=f(20), vwap60=f(60), avwap_high=anchor(age(b.h, 252)), avwap_low=anchor(age(b.l, 252, -1)))
