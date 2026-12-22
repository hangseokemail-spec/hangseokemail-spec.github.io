"""머리어깨와 거꾸로 머리어깨: 가운데가 가장 높고(낮고) 양쪽이 5% 안에서 나란한 뒤 목선을 깬(넘은) 지 며칠인가"""
from kit import *


def calc(b):
    P, PI, Q, QI = swings(b.h, b.l, b.c, 5)
    hs = (P[:, 1] > P[:, 0] * 1.03) & (P[:, 1] > P[:, 2] * 1.03) & (np.abs(P[:, 0] / P[:, 2] - 1) < .05)
    ih = (Q[:, 1] < Q[:, 0] * .97) & (Q[:, 1] < Q[:, 2] * .97) & (np.abs(Q[:, 0] / Q[:, 2] - 1) < .05)
    a, z = (Q[:, 0] + Q[:, 1]) / 2, (P[:, 0] + P[:, 1]) / 2
    return dict(hs_top=since(hs & (b.c < a) & (lag(b.c) >= lag(a)), 120), hs_bot=since(ih & (b.c > z) & (lag(b.c) <= lag(z)), 120))
