"""돌파 실패율: 20일 최고가를 넘은 뒤 닷새 안에 도로 내려온 비율(확인이 끝난 돌파만, 아스트라 제안)"""
from kit import *


def calc(b):
    k = lag(top(b.h, 20))
    x = (b.c > k) * 1.
    fail = (lag(x, 5) == 1) & (low(b.c, 5) < lag(k, 5))
    n = sma(np.nan_to_num(lag(x, 5)), 120)
    return dict(breakfail=np.where(n * 120 >= 2.5, div(sma(fail * 1., 120), n), np.nan))
