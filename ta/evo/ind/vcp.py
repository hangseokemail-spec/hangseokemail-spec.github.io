"""VCP(미너비니): 눌림이 차례로 얕아지는 정도, 마지막 눌림의 깊이, 피벗까지의 거리"""
from kit import *


def calc(b):
    P, PI, Q, QI = swings(b.h, b.l, b.c, 5)
    d = [1 - Q[:, k] / P[:, k] for k in range(3)]
    k = sum((np.nan_to_num(d[j], nan=9.) < np.nan_to_num(d[j + 1], nan=-9.) * .8) * 1. for j in range(2))
    ok = (d[0] > 0) & (b.c > sma(b.c, 150))
    pv = b.c / P[:, 0] - 1
    return dict(vcp=np.where(ok, k, 0.), vcp_depth=d[0], pivot_gap=pv, vcp_brk=since(ok & (k >= 1) & (b.c > P[:, 0]) & (lag(b.c) <= P[:, 0]) & (b.v > 1.3 * lag(sma(b.v, 50))), 120))
