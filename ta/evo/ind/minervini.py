"""미너비니 추세 조건: 여덟 가운데 몇 개가 맞나(상대강도는 빼고 일곱)"""
from kit import *


def calc(b):
    a, m, z = sma(b.c, 50), sma(b.c, 150), sma(b.c, 200)
    k = [b.c > m, b.c > z, m > z, z > lag(z, 20), a > m, b.c > a, b.c > low(b.l, 252) * 1.3]
    n = sum(x.astype(float) for x in k) + (b.c > top(b.h, 252) * .75)
    return dict(minervini=np.where(np.isnan(low(b.l, 252)), np.nan, n))
