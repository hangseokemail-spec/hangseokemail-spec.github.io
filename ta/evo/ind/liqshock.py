"""거래가 마르는 충격: 적은 거래대금에 값이 크게 밀리기 시작했나(네온 제안)"""
from kit import *


def calc(b):
    x = np.abs(np.diff(np.log(b.c), prepend=np.log(b.c[0]))) / (b.c * b.v)
    return dict(liqshock=np.log(div(sma(x, 10), sma(x, 60))))
