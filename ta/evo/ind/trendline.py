"""추세선: 최근 두 골(꼭지)을 이은 선과 지금 가격의 거리, 내림 추세선을 넘은 뒤 지난 날"""
from kit import *


def calc(b):
    P, PI, Q, QI = swings(b.h, b.l, b.c, 5)
    i = np.arange(len(b.c))
    f = lambda X, I: X[:, 0] + (X[:, 0] - X[:, 1]) / (I[:, 0] - I[:, 1]) * (i - I[:, 0])
    s, r = f(Q, QI), f(P, PI)
    r = np.where(P[:, 0] < P[:, 1], r, np.nan)
    return dict(tl_support=np.clip(b.c / np.where(s > 0, s, np.nan) - 1, -.5, .5), tl_brk=since((b.c > r) & (lag(b.c) <= lag(r)), 120))
