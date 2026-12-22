"""지지와 저항: 가장 가까운 아래 골과 위 꼭지까지의 거리, 손익 비율"""
from kit import *


def calc(b):
    P, PI, Q, QI = swings(b.h, b.l, b.c, 5)
    c = b.c[:, None]
    A = np.concatenate([P, Q], 1)
    up = np.nanmin(np.where(A > c * 1.002, A, np.inf), 1) / b.c - 1
    dn = 1 - np.nanmax(np.where(A < c * .998, A, 0.), 1) / b.c
    up, dn = np.minimum(up, .5), np.minimum(dn, .5)
    return dict(resist=up, support=dn, rr=up / (dn + .01))
