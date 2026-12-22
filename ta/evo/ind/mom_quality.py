"""고르게 오른 정도: 오른 날 비율 − 내린 날 비율(개구리 삶기), 흔들림으로 나눈 1년 수익"""
from kit import *


def calc(b):
    r = np.diff(b.c, prepend=b.c[0])
    return dict(frog=sma(np.sign(r), 252) * np.sign(ret(b.c, 252)), mom_sharpe=div(ret(b.c, 252), std(ret(b.c), 252)))
