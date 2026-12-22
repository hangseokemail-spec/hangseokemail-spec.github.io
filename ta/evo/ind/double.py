"""쌍바닥과 쌍봉: 두 골(꼭지)이 3% 안에서 나란한 뒤 목선을 넘은 지 며칠인가, 뒤쪽 골이 높아지는 정도"""
from kit import *


def calc(b):
    P, PI, Q, QI = swings(b.h, b.l, b.c, 5)
    near = lambda X, I: (np.abs(X[:, 0] / X[:, 1] - 1) < .03) & (I[:, 0] - I[:, 1] > 15) & (I[:, 0] - I[:, 1] < 130)
    neck = np.where(PI[:, 0] > QI[:, 1], P[:, 0], np.nan)
    base = np.where(QI[:, 0] > PI[:, 1], Q[:, 0], np.nan)
    return dict(dbl_bot=since(near(Q, QI) & (b.c > neck) & (lag(b.c) <= neck), 120), dbl_top=since(near(P, PI) & (b.c < base) & (lag(b.c) >= base), 120), higher_low=Q[:, 0] / Q[:, 1] - 1, higher_high=P[:, 0] / P[:, 1] - 1)
