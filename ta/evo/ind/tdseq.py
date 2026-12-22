"""TD 카운트(디마크): 나흘 전 종가보다 낮은(높은) 날이 이어진 수"""
from kit import *


def calc(b):
    a, z = b.c < lag(b.c, 4), b.c > lag(b.c, 4)
    return dict(td_buy=np.minimum(since(~a), 13.), td_sell=np.minimum(since(~z), 13.))
