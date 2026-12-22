"""추세가 이어지는 성질: 하루 수익의 자기상관과 분산비(5일 ÷ 하루)"""
from kit import *


def calc(b):
    r = np.diff(np.log(b.c), prepend=np.log(b.c[0]))
    v = std(r, 120)
    return dict(autocorr=div(sma(r * np.nan_to_num(lag(r)), 120), v * v), var_ratio=div(std(np.nan_to_num(np.log(b.c / lag(b.c, 5))), 120) ** 2, 5 * v * v))
