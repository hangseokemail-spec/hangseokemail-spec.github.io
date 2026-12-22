"""밤과 낮: 갭으로 오른 몫과 장중에 오른 몫의 차이(5·20일)"""
from kit import *


def calc(b):
    p = lag(b.c)
    n_, d = np.nan_to_num(np.log(b.o / p)), np.log(b.c / b.o)
    return dict(night5=sma(n_, 5), night20=sma(n_, 20), day20=sma(d, 20), nightday60=sma(n_ - d, 60))
