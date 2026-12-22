"""정배열: 짧은 평균이 긴 평균 위에 차례로 놓인 정도(0~4)와 벌어진 폭, 골든크로스 뒤 지난 날"""
from kit import *


def calc(b):
    m = [sma(b.c, n) for n in (10, 20, 50, 100, 200)]
    up = sum((m[i] > m[i + 1]).astype(float) for i in range(4))
    up[np.isnan(m[4])] = np.nan
    x = m[2] > m[4]
    return dict(ma_stack=up, ma_50_200=m[2] / m[4] - 1, golden_days=since(x & ~np.r_[False, x[:-1]]))
